"""Grundausstattung für ein Projekt: ``python -m nachweis init [--ohne-code]``.

Legt nur an, was fehlt, und verändert keine vorhandene Datei – außer veralteten Anweisungen für
KI-Assistenten: Den Skill ``nachweis`` und in ``AGENTS.md`` den Text zwischen den Marken des Abschnitts
ersetzt ``init``, wenn sie von einer älteren Version stammen oder andere Pfade nennen als ``nachweis.toml``. Neue
Projekte bekommen alles unter ``nachweis/``; gibt es ``nachweis.toml`` schon, gelten ihre Pfade.
Die Vorlagen liegen im Paket (``vorlagen/*.vorlage``; die Endung hält OpenFastTrace davon ab, sie als Anforderungen
zu lesen) und stehen unter CC0-1.0 (``vorlagen/LICENSE``).
Empfohlene Reihenfolge im Projekt: erst ``python -m nachweis init``, dann
``openspec init --tools <assistent> --scope project`` ohne ``--language``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path

from . import __version__, pfade
from .ablauf import OPENSPEC_VERSION
from .pfade import Pfade

REPOSITORY = "https://github.com/otterstein-ai/specproof"
RELATIVER_LINK = re.compile(r"\]\(\.\./([^)]+)\)")
AGENTS = "AGENTS.md"
CLAUDE = "CLAUDE.md"
EINBINDUNG = "@AGENTS.md"
SKILL_ORTE = (".claude/skills/nachweis/SKILL.md", ".agents/skills/nachweis/SKILL.md")
ANFANG = re.compile(r"<!-- nachweis:anfang (\d+(?:\.\d+)*)[^\n]*?-->")
ENDE = "<!-- nachweis:ende -->"
SKILL_VERSION = re.compile(r'^\s+version:\s*"?(\d+(?:\.\d+)*)"?\s*$', re.MULTILINE)
OPENSPEC_INIT = f"npx --yes @fission-ai/openspec@{OPENSPEC_VERSION} init --tools claude --scope project"
GITIGNORE_PFLICHT = ("ausgabe/", ".cache/")  # ohne sie gilt jeder Stand nach einem Lauf als Entwurf


@dataclass
class Ergebnis:
    angelegt: list[str] = field(default_factory=list)
    vorhanden: list[str] = field(default_factory=list)
    hinweise: list[str] = field(default_factory=list)
    aktualisiert: list[str] = field(default_factory=list)


def vorlage(name: str) -> str:
    return (resources.files("nachweis") / "vorlagen" / f"{name}.vorlage").read_text(encoding="utf-8")


# [impl->req~EIN-0013~1]
def konventionen() -> str:
    """Konventionen mit Versionsangabe; Verweise in dieses Repository zeigen auf die passende Version."""
    text = RELATIVER_LINK.sub(lambda m: f"]({REPOSITORY}/blob/v{__version__}/{m.group(1)})", vorlage("konventionen.md"))
    kopf = (
        f"<!-- Stand: nachweis {__version__}. Quelle: {REPOSITORY}/blob/v{__version__}/docs/konventionen.md\n"
        "     Mit `python -m nachweis init` angelegt; bei einem Versionswechsel bewusst aktualisieren.\n"
        "     Lizenz: CC0-1.0 – frei verwendbar und veränderbar, ohne Bedingungen. -->\n\n"
    )
    return kopf + text


# [impl->req~EIN-0009~2]
# [impl->req~EIN-0013~1]
def agents_abschnitt(orte: Pfade = pfade.NEU) -> str:
    """Der Abschnitt zu nachweis in AGENTS.md, mit Marken; nur der Text dazwischen gehört dem Werkzeug."""
    anfang = (
        f"<!-- nachweis:anfang {__version__} · CC0-1.0 · gepflegt von `python -m nachweis init`, "
        "Änderungen hier gehen verloren -->\n"
    )
    return anfang + orte.setze_ein(vorlage("agents-abschnitt.md")) + ENDE + "\n"


# [impl->req~EIN-0009~2]
# [impl->req~EIN-0010~1]
# [impl->req~EIN-0015~2]
# [impl->req~EIN-0017~1]
# [impl->req~EIN-0020~1]
# [impl->req~EIN-0013~1]
# [impl->req~KLA-0009~1]
# [impl->req~GLO-0007~1]
# [impl->req~TEI-0009~1]
# [impl->req~ABN-0019~1]
# [impl->req~VGL-0009~1]
def skill(orte: Pfade = pfade.NEU) -> str:
    text = vorlage("skill.md").replace("{{VERSION}}", __version__).replace("{{OPENSPEC}}", OPENSPEC_VERSION)
    return orte.setze_ein(text)


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(teil) for teil in text.split("."))


INSTALLIERT = _version(__version__)


@dataclass(frozen=True)
class Lage:
    """Ort des Abschnitts in AGENTS.md; ``ende`` ist None, wenn die Endmarke fehlt."""

    anfang: int
    ende: int | None
    version: tuple[int, ...]


def abschnitt_in(text: str) -> Lage | None:
    treffer = ANFANG.search(text)
    if treffer is None:
        return None
    ende = text.find(ENDE, treffer.end())
    return Lage(treffer.start(), None if ende < 0 else ende + len(ENDE), _version(treffer.group(1)))


def skill_version(text: str) -> tuple[int, ...] | None:
    """Version aus dem YAML-Kopf (``metadata.version``); None, wenn es keinen lesbaren Kopf gibt."""
    if not text.startswith("---"):
        return None
    kopf = text.split("\n---", 1)[0]
    treffer = SKILL_VERSION.search(kopf)
    return _version(treffer.group(1)) if treffer else None


def lies_datei(datei: Path) -> str:
    # newline="" und surrogateescape: Zeilenenden und Bytes außerhalb von UTF-8 bleiben, wie sie sind – der Text
    # um den Abschnitt herum ändert sich nicht.
    with datei.open(encoding="utf-8", errors="surrogateescape", newline="") as f:
        return f.read()


def schreibe_datei(datei: Path, text: str) -> None:
    datei.parent.mkdir(parents=True, exist_ok=True)
    with datei.open("w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write(text)


def _mit_lf(text: str) -> str:
    return text.replace("\r\n", "\n")


# [impl->req~EIN-0009~2]
# [impl->req~EIN-0011~2]
def _neuer_abschnitt(text: str, orte: Pfade) -> str | None:
    """Der Text von AGENTS.md mit erneuertem Abschnitt; None, wenn nichts zu erneuern ist: kein Abschnitt, keine
    Endmarke, schon aktuell oder von einer neueren Version."""
    lage = abschnitt_in(text)
    if lage is None or lage.ende is None or lage.version > INSTALLIERT:
        return None
    neu = agents_abschnitt(orte).rstrip("\n")
    if _mit_lf(text[lage.anfang : lage.ende]) == neu:
        return None
    if "\r\n" in text:
        neu = neu.replace("\n", "\r\n")
    return text[: lage.anfang] + neu + text[lage.ende :]


# [impl->req~EIN-0011~2]
def _skill_abweichend(text: str, orte: Pfade) -> bool:
    """Stammt der Skill von einer älteren Version, oder weicht er vom Text dieser Version mit diesen Pfaden ab?"""
    version = skill_version(text)
    return version is not None and version <= INSTALLIERT and _mit_lf(text) != skill(orte)


# [impl->req~EIN-0009~2]
# [impl->req~EIN-0011~2]
def erneuere_anweisungen(wurzel: Path, orte: Pfade) -> list[str]:
    """Erneuert den Abschnitt in AGENTS.md und den Skill, wo es sie gibt; nennt die geänderten Dateien."""
    geaendert = []
    agents = wurzel / AGENTS
    neu = _neuer_abschnitt(lies_datei(agents), orte) if agents.is_file() else None
    if neu is not None:
        schreibe_datei(agents, neu)
        geaendert.append(AGENTS)
    for ort in SKILL_ORTE:
        datei = wurzel / ort
        if datei.is_file() and _skill_abweichend(lies_datei(datei), orte):
            schreibe_datei(datei, skill(orte))
            geaendert.append(ort)
    return geaendert


# [impl->req~EIN-0009~2]
def _agents(wurzel: Path, orte: Pfade, ergebnis: Ergebnis) -> None:
    datei = wurzel / AGENTS
    if not datei.exists():
        schreibe_datei(datei, agents_abschnitt(orte))
        ergebnis.angelegt.append(AGENTS)
        return
    if AGENTS in ergebnis.aktualisiert:
        return
    ergebnis.vorhanden.append(AGENTS)
    lage = abschnitt_in(lies_datei(datei))
    if lage is None:
        ergebnis.hinweise.append(
            "AGENTS.md gibt es schon und bleibt unverändert. Diesen Abschnitt bitte mit den Marken übernehmen; "
            "dann hält `python -m nachweis init` ihn aktuell:\n\n" + agents_abschnitt(orte).rstrip("\n")
        )
    elif lage.ende is None:
        ergebnis.hinweise.append(
            f"AGENTS.md: Dem Abschnitt zu nachweis fehlt die Endmarke {ENDE}. Er gilt als vom Projekt geändert, "
            "die Datei bleibt unverändert."
        )


# [impl->req~EIN-0009~2]
def _claude(wurzel: Path, ergebnis: Ergebnis) -> None:
    datei = wurzel / CLAUDE
    if not datei.exists():
        schreibe_datei(datei, EINBINDUNG + "\n")
        ergebnis.angelegt.append(CLAUDE)
        return
    ergebnis.vorhanden.append(CLAUDE)
    if not any(zeile.strip() == EINBINDUNG for zeile in lies_datei(datei).splitlines()):
        ergebnis.hinweise.append(
            f"CLAUDE.md gibt es schon und bleibt unverändert. Bitte die Zeile {EINBINDUNG} aufnehmen; "
            "dann liest Claude Code die Regeln aus AGENTS.md."
        )


# [impl->req~EIN-0009~2]
def _skills(wurzel: Path, orte: Pfade, ergebnis: Ergebnis) -> None:
    for ort in SKILL_ORTE:
        datei = wurzel / ort
        if not datei.exists():
            schreibe_datei(datei, skill(orte))
            ergebnis.angelegt.append(ort)
            continue
        if ort in ergebnis.aktualisiert:
            continue
        ergebnis.vorhanden.append(ort)
        if skill_version(lies_datei(datei)) is None:
            ergebnis.hinweise.append(
                f"{ort}: Die Version im Kopf ist nicht lesbar; die Datei bleibt unverändert. Zum Aktualisieren "
                "löschen und `python -m nachweis init` erneut aufrufen."
            )


# [impl->req~EIN-0011~2]
def veraltete_anweisungen(wurzel: Path, orte: Pfade | None = None) -> list[str]:
    """Hinweise für die Prüfung, wenn Skill oder Abschnitt von einer älteren Version stammen oder vom Text dieser
    Version abweichen, etwa weil sie andere Pfade nennen als ``nachweis.toml``."""
    orte = orte or pfade.lies(wurzel)
    veraltet, abweichend = [], []
    for ort in SKILL_ORTE:
        datei = wurzel / ort
        text = lies_datei(datei) if datei.is_file() else ""
        if _skill_abweichend(text, orte):
            version = skill_version(text)
            if version < INSTALLIERT:
                veraltet.append(f"{ort} ({'.'.join(map(str, version))})")
            else:
                abweichend.append(ort)
    agents = wurzel / AGENTS
    text = lies_datei(agents) if agents.is_file() else ""
    if _neuer_abschnitt(text, orte) is not None:
        version = abschnitt_in(text).version
        if version < INSTALLIERT:
            veraltet.append(f"Abschnitt in AGENTS.md ({'.'.join(map(str, version))})")
        else:
            abweichend.append("Abschnitt in AGENTS.md")
    hinweise = []
    if veraltet:
        hinweise.append(
            f"Die Anweisungen für KI-Assistenten stammen von einer älteren Version: {', '.join(veraltet)}. "
            f"`python -m nachweis init` aktualisiert sie auf nachweis {__version__}."
        )
    if abweichend:
        hinweise.append(
            f"Die Anweisungen für KI-Assistenten nennen andere Pfade als {pfade.KONFIGDATEI} oder wurden von Hand "
            f"geändert: {', '.join(abweichend)}. `python -m nachweis init` erneuert sie."
        )
    return hinweise


def _openspec_regeln() -> str:
    text = vorlage("openspec-config.yaml")
    return text[text.index("rules:"):].rstrip()


# [impl->req~EIN-0005~5]
def fehlende_zeilen(text: str, verlangt: list[str] | tuple[str, ...], einrueckung_zaehlt: bool = False) -> list[str]:
    """Die verlangten Zeilen, die in ``text`` nicht als eigene Zeile stehen, in der verlangten Reihenfolge.
    Zeilenende und Leerzeichen am Ende zählen nie, die Einrückung nur mit ``einrueckung_zaehlt`` – Git liest
    führende Leerzeichen in ``.gitignore`` als Teil des Musters, YAML nicht als Teil des Werts."""
    gleich = str.rstrip if einrueckung_zaehlt else str.strip
    vorhanden = {gleich(zeile) for zeile in text.splitlines()}
    return [zeile for zeile in verlangt if gleich(zeile) not in vorhanden]


def _regelzeilen() -> list[str]:
    return [zeile.strip() for zeile in _openspec_regeln().splitlines() if zeile.strip()]


# [impl->req~EIN-0005~5]
def lege_an(wurzel: Path, ohne_code: bool = False) -> Ergebnis:
    ergebnis = Ergebnis()
    # Die Pfade eines bestehenden Projekts gelten; ohne nachweis.toml die der Vorlage.
    orte = pfade.lies(wurzel) if (wurzel / pfade.KONFIGDATEI).exists() else pfade.NEU
    dateien = {
        pfade.KONFIGDATEI: vorlage("nachweis-ohne-code.toml" if ohne_code else "nachweis.toml"),
        orte.konventionen: konventionen(),
        f"{orte.nachweise}/README.md": orte.setze_ein(vorlage("nachweise-README.md")),
        f"{orte.freigaben}/README.md": orte.setze_ein(vorlage("freigaben-README.md")),
        "openspec/config.yaml": orte.setze_ein(vorlage("openspec-config.yaml")),
        ".gitignore": vorlage("gitignore"),
    }
    if ohne_code:
        dateien["openspec/specs/beispiel/spec.md"] = vorlage("beispiel-spec.md")

    for pfad, inhalt in dateien.items():
        ziel = wurzel / pfad
        if ziel.exists():
            ergebnis.vorhanden.append(pfad)
            continue
        ziel.parent.mkdir(parents=True, exist_ok=True)
        ziel.write_text(inhalt, encoding="utf-8", newline="\n")
        ergebnis.angelegt.append(pfad)
    ergebnis.aktualisiert += erneuere_anweisungen(wurzel, orte)
    _agents(wurzel, orte, ergebnis)
    _claude(wurzel, ergebnis)
    _skills(wurzel, orte, ergebnis)

    # Hinweise nur, wenn in der vorhandenen Datei etwas fehlt – nach einem früheren init steht schon alles darin.
    config = "openspec/config.yaml"
    if config in ergebnis.vorhanden and fehlende_zeilen(lies_datei(wurzel / config), _regelzeilen()):
        ergebnis.hinweise.append(
            "openspec/config.yaml gibt es schon und bleibt unverändert. Diese Regeln bitte übernehmen "
            f"(und im Abschnitt context auf {orte.konventionen} verweisen):\n\n" + _openspec_regeln()
        )
    if ".gitignore" in ergebnis.vorhanden:
        fehlend = fehlende_zeilen(lies_datei(wurzel / ".gitignore"), GITIGNORE_PFLICHT, einrueckung_zaehlt=True)
        if fehlend:
            ergebnis.hinweise.append(
                ".gitignore gibt es schon und bleibt unverändert. Bitte "
                + " und ".join(f"`{zeile}`" for zeile in fehlend)
                + " aufnehmen, sonst gilt jeder Stand nach einem Lauf als Entwurf."
            )
    schritte = [
        "Nächste Schritte:",
        "  1. Angaben unter [projekt] in nachweis.toml ausfüllen.",
        "  2. OpenSpec einrichten, mit seinen Skills für den KI-Assistenten im Projekt (mit DO_NOT_TRACK=1, sonst "
        "sendet OpenSpec Nutzungsdaten):",
        f"       {OPENSPEC_INIT}",
        "     Ohne --language: Die Sprache steht schon in openspec/config.yaml, und mit --language bricht OpenSpec "
        "ab, wenn die Datei existiert. Statt claude geht jeder Assistent, den `openspec init --help` nennt.",
        f"  3. Anforderungen über einen OpenSpec-Änderungsvorschlag anlegen (Regeln: {orte.konventionen}; "
        "Abläufe für KI-Assistenten: Skill nachweis).",
    ]
    if ohne_code:
        schritte.append(
            "  4. Die Beispielanforderung (openspec/specs/beispiel/) ersetzen; sie ist unbelegt, bis ein echtes "
            f"Messprotokoll unter {orte.nachweise}/ liegt."
        )
    schritte.append("  Prüfen: python -m nachweis ci (braucht volle Git-Historie und Node.js).")
    ergebnis.hinweise.append("\n".join(schritte))
    return ergebnis
