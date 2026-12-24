"""Umzug eines bestehenden Projekts unter einen Ordner: ``python -m nachweis umziehen [--ordner nachweis]``.

Verschoben wird mit ``git mv``, was ``nachweis.toml`` nennt: Nachweise, Freigaben, Konventionen, Kundendokument,
Klärungsliste, Glossar, Umstellungslisten der Historie und Logos. Danach nennen ``nachweis.toml``,
``openspec/config.yaml``, der Abschnitt in ``AGENTS.md`` und der Skill die neuen Pfade. Committet wird nicht: Den Umzug gibt ein Mensch frei.

Erst entsteht der ganze Plan und wird geprüft (``plane``), dann ändert sich etwas (``ziehe_um``). Scheitert ein
``git mv`` trotzdem, nimmt der Befehl die schon verschobenen Dateien zurück. Ein halber Umzug bleibt so nicht stehen.
"""

from __future__ import annotations

import copy
import json
import os
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath, PureWindowsPath

from . import grundausstattung, pfade, stand
from .stand import GitLauf

ORDNER = "nachweis"
OPENSPEC = "openspec"
OPENSPEC_CONFIG = "openspec/config.yaml"
ARCHIV = "openspec/changes/archive/"  # beschreibt vergangene Stände; alte Pfade sind dort richtig
ZEILENLAENGE = 160

TEXT = r"""(?:"(?:[^"\\]|\\.)*"|'[^']*')"""
KOPF = re.compile(r"^\s*\[\s*([A-Za-z0-9_-]+)\s*\]\s*(?:#.*)?$")
ANFANG_KLAMMER = re.compile(r"^\s*\[")
VOR_KOMMENTAR = re.compile(rf"""^((?:[^"'#]|{TEXT})*)(#.*)$""", re.DOTALL)


class UmzugFehler(ValueError):
    """Der Umzug ist so nicht möglich; es hat sich nichts geändert."""


@dataclass(frozen=True)
class Verschiebung:
    quelle: str
    ziel: str
    ordner: bool = False

    @property
    def anzeige(self) -> str:
        strich = "/" if self.ordner else ""
        return f"{self.quelle}{strich} → {self.ziel}{strich}"


@dataclass
class Plan:
    ordner: str
    verschiebungen: list[Verschiebung] = field(default_factory=list)
    werte: dict[tuple[str, str], str | list[str]] = field(default_factory=dict)  # neue Werte in nachweis.toml
    bleibt: list[str] = field(default_factory=list)  # Pfad und Grund
    daneben: list[str] = field(default_factory=list)  # neben der Liste des Kundendokuments
    alte_pfade: list[str] = field(default_factory=list)  # Ordner mit Schrägstrich am Ende
    toml: str = ""


@dataclass
class Ergebnis:
    verschoben: list[str] = field(default_factory=list)
    geaendert: list[str] = field(default_factory=list)
    bleibt: list[str] = field(default_factory=list)
    daneben: list[str] = field(default_factory=list)
    erwaehnungen: list[str] = field(default_factory=list)


def _unter(pfad: str, ordner: str) -> bool:
    return pfad.startswith(f"{ordner}/")


def _aussen(wert: str) -> bool:
    """Liegt der Pfad außerhalb des Projektordners, oder ist er der Projektordner selbst?"""
    pfad = pfade.posix(wert)
    return pfad in (".", "..") or pfad.startswith(("../", "/")) or PureWindowsPath(wert.strip()).drive != ""


# ---------------------------------------------------------------- nachweis.toml zeilenweise ändern


def _toml_wert(wert: str | list[str]) -> str:
    if isinstance(wert, list):
        return "[" + ", ".join(_toml_wert(w) for w in wert) + "]"
    return json.dumps(wert, ensure_ascii=False)


def _setze(zeilen: list[str], abschnitt: str, schluessel: str, wert: str | list[str], vorhanden: bool) -> list[str]:
    """Setzt einen Wert in seiner Zeile oder ergänzt den Schlüssel am Ende seines Abschnitts. Alles andere bleibt."""
    muster = re.compile(
        rf"^(\s*{schluessel}\s*=\s*)({TEXT}|\[\s*(?:{TEXT}\s*(?:,\s*{TEXT}\s*)*,?)?\s*\])(\s*(?:#.*)?)$", re.DOTALL
    )
    ende = "\r" if any(z.endswith("\r") for z in zeilen) else ""
    neu = f"{schluessel} = {_toml_wert(wert)}{ende}"
    aktuell, stelle = "", None
    for i, zeile in enumerate(zeilen):
        kopf = KOPF.match(zeile)
        if kopf or ANFANG_KLAMMER.match(zeile):
            aktuell = kopf.group(1) if kopf else ""
        if aktuell != abschnitt:
            continue
        treffer = muster.match(zeile)
        if treffer:
            return [*zeilen[:i], treffer.group(1) + _toml_wert(wert) + treffer.group(3), *zeilen[i + 1 :]]
        if zeile.strip() and not zeile.lstrip().startswith("#"):
            stelle = i + 1
    if vorhanden:
        raise UmzugFehler(
            f"{pfade.KONFIGDATEI}: [{abschnitt}] {schluessel} ist anders geschrieben als in einer Zeile "
            f'`{schluessel} = "…"`. Bitte so umschreiben und committen, dann erneut aufrufen.'
        )
    if stelle is not None:
        return [*zeilen[:stelle], neu, *zeilen[stelle:]]
    if zeilen and not zeilen[-1].strip():
        zeilen = zeilen[:-1]
    return [*zeilen, ende, f"[{abschnitt}]{ende}", neu, ""]


def _ersetze_pfad(text: str, alt: str, neu: str) -> str:
    """Ersetzt einen Pfad, auch mit ``../`` davor, aber nicht als Teil eines längeren oder einer Adresse."""
    return re.sub(rf"(?<![\w./-])((?:\.{{1,2}}/)*){re.escape(alt)}(?![\w-])", lambda m: m.group(1) + neu, text)


# [impl->req~EIN-0018~1]
def stelle_um(
    text: str, werte: dict[tuple[str, str], str | list[str]], konventionen: tuple[str, str] | None = None
) -> str:
    """Der Text von ``nachweis.toml`` mit neuen Werten. Kommentare bleiben, nur der alte Pfad der Konventionen wird
    darin ersetzt. Zum Schluss liest tomllib das Ergebnis: Ändert sich mehr als die verlangten Werte, bricht der
    Umzug ab."""
    erwartet = copy.deepcopy(tomllib.loads(text))
    zeilen = text.split("\n")
    for (abschnitt, schluessel), wert in werte.items():
        vorhanden = schluessel in erwartet.get(abschnitt, {})
        zeilen = _setze(zeilen, abschnitt, schluessel, wert, vorhanden)
        erwartet.setdefault(abschnitt, {})[schluessel] = wert
    if konventionen is not None:
        for i, zeile in enumerate(zeilen):
            treffer = VOR_KOMMENTAR.match(zeile)
            if treffer:
                zeilen[i] = treffer.group(1) + _ersetze_pfad(treffer.group(2), *konventionen)
    neu = "\n".join(zeilen)
    try:
        passt = tomllib.loads(neu) == erwartet
    except tomllib.TOMLDecodeError:
        passt = False
    if not passt:
        raise UmzugFehler(
            f"{pfade.KONFIGDATEI} ist ungewöhnlich aufgebaut und lässt sich nicht sicher umstellen. Bitte die "
            f"Abschnitte wie in der Vorlage schreiben ([{'], ['.join(sorted({a for a, _ in werte}))}]) und erneut aufrufen."
        )
    return neu


# ---------------------------------------------------------------- Plan


# [impl->req~GLO-0006~1]
def _dateien(inhalt: dict) -> list[tuple[str, str, str, str]]:
    """(Abschnitt, Schlüssel, Wert, Unterordner) je einzelner Datei aus ``nachweis.toml``, die umziehen soll."""
    gefunden = []
    for abschnitt, schluessel, unterordner in (
        ("kundendokument", "liste", "kundendokument/"),
        ("kundendokument", "nicht_uebernommen", "kundendokument/"),
        ("klaerungen", "datei", ""),
        ("glossar", "datei", ""),
        ("historie", "umstellungen", ""),
        ("projekt", "logo_auftraggeber", "logos/"),
        ("projekt", "logo_auftragnehmer", "logos/"),
    ):
        wert = inhalt.get(abschnitt, {}).get(schluessel, "")
        for w in wert if isinstance(wert, list) else [wert]:
            if isinstance(w, str) and w.strip():
                gefunden.append((abschnitt, schluessel, w, unterordner))
    return gefunden


def _pruefe_ordner(ordner: str) -> str:
    if not ordner.strip() or _aussen(ordner):
        raise UmzugFehler(f"--ordner {ordner!r}: Gebraucht wird ein Ordner innerhalb des Projekts, etwa {ORDNER}")
    sauber = pfade.posix(ordner)
    if sauber == OPENSPEC or _unter(sauber, OPENSPEC):
        raise UmzugFehler(f"--ordner {ordner!r}: Der Ordner {OPENSPEC}/ gehört OpenSpec")
    return sauber


def _pruefe_voraussetzungen(wurzel: Path, git: GitLauf) -> None:
    if git(["rev-parse", "--is-inside-work-tree"]).stdout.strip() != "true":
        raise UmzugFehler(f"{wurzel} liegt in keinem Git-Repository. Der Umzug braucht Git, damit die Geschichte der Dateien bleibt")
    if not (wurzel / pfade.KONFIGDATEI).is_file():
        raise UmzugFehler(f"Kein {pfade.KONFIGDATEI} in {wurzel}. Ein neues Projekt richtet `python -m nachweis init` ein")
    lage = stand.ermittle(git)
    if lage.aenderungen:
        rest = len(lage.aenderungen) - stand.HOECHSTENS_GENANNT
        genannt = ", ".join(lage.aenderungen[: stand.HOECHSTENS_GENANNT]) + (f" und {rest} weitere" if rest > 0 else "")
        raise UmzugFehler(
            f"Es gibt nicht committete Änderungen: {genannt}. Bitte erst committen oder beiseitelegen; "
            "der Umzug soll eine eigene Änderung sein"
        )
    if lage.entwurf:
        raise UmzugFehler("Der Stand ist nicht bestimmbar: kein Commit oder kein lesbarer Git-Status")


# [impl->req~EIN-0018~1]
def plane(wurzel: Path, git: GitLauf, ordner: str = ORDNER) -> Plan:
    """Der ganze Umzug, geprüft, ohne etwas zu ändern."""
    ordner = _pruefe_ordner(ordner)
    _pruefe_voraussetzungen(wurzel, git)
    orte = pfade.lies(wurzel)
    text = grundausstattung.lies_datei(wurzel / pfade.KONFIGDATEI)
    try:
        inhalt = tomllib.loads(text)
    except tomllib.TOMLDecodeError as fehler:
        raise UmzugFehler(f"{pfade.KONFIGDATEI} ist nicht lesbar: {fehler}") from None
    eingecheckt = [p for p in git(["ls-files", "-z"]).stdout.split("\0") if p]
    plan = Plan(ordner)
    ziele: dict[str, str] = {}  # Quelle → Ziel
    fehlt = set()  # Quellen, die es nicht gibt

    def bleibt(pfad: str, wert: str) -> bool:
        if _aussen(wert):
            plan.bleibt.append(f"{wert} (nicht innerhalb des Projektordners)")
        elif _unter(pfad, OPENSPEC):
            plan.bleibt.append(f"{pfad} (gehört zu {OPENSPEC}/)")
        elif not _unter(pfad, ordner):  # liegt noch nicht unter dem Ordner
            return False
        return True

    fest = (
        ("matrix", "nachweise", orte.nachweise, f"{ordner}/nachweise", True),
        ("projekt", "freigaben", orte.freigaben, f"{ordner}/freigaben", True),
        ("projekt", "konventionen", orte.konventionen, f"{ordner}/konventionen.md", False),
    )
    for abschnitt, schluessel, quelle, ziel, ist_ordner in fest:
        if bleibt(quelle, quelle):
            continue
        anzeige = f"{quelle}/" if ist_ordner else quelle
        if not (any((wurzel / quelle).rglob("*")) if ist_ordner else (wurzel / quelle).is_file()):
            plan.bleibt.append(f"{anzeige} (nicht gefunden, die Einstellung bleibt)")
            continue
        ziele[quelle] = ziel
        plan.verschiebungen.append(Verschiebung(quelle, ziel, ist_ordner))
        plan.werte[abschnitt, schluessel] = ziel
        plan.alte_pfade.append(anzeige)
    for abschnitt, schluessel, wert, unterordner in _dateien(inhalt):
        quelle = pfade.posix(wert)
        if bleibt(quelle, wert):
            continue
        if not (wurzel / quelle).is_file():
            if quelle not in fehlt:
                plan.bleibt.append(f"{quelle} (nicht gefunden, die Einstellung bleibt)")
            fehlt.add(quelle)
            continue
        if quelle not in ziele:
            ziele[quelle] = f"{ordner}/{unterordner}{PurePosixPath(quelle).name}"
            plan.verschiebungen.append(Verschiebung(quelle, ziele[quelle]))
            plan.alte_pfade.append(quelle)
        bisher = inhalt[abschnitt][schluessel]
        if isinstance(bisher, list):
            liste = plan.werte.get((abschnitt, schluessel), bisher)
            plan.werte[abschnitt, schluessel] = [ziele[quelle] if w == wert else w for w in liste]
        else:
            plan.werte[abschnitt, schluessel] = ziele[quelle]
    vermerk = pfade.posix(str(inhalt.get("mutation", {}).get("vermerk") or f"{pfade.VORGABE.nachweise}/mutation.json"))
    if ("matrix", "nachweise") in plan.werte and _unter(vermerk, orte.nachweise):
        plan.werte["mutation", "vermerk"] = f"{ordner}/nachweise{vermerk[len(orte.nachweise):]}"

    _pruefe_verschiebungen(wurzel, plan, set(eingecheckt))
    liste = pfade.posix(str(inhalt.get("kundendokument", {}).get("liste", "")))
    if liste in ziele and "/" in liste:  # im Wurzelordner läge alles „daneben“
        ihr_ordner = liste.rpartition("/")[0]
        plan.daneben = [
            p for p in eingecheckt
            if _unter(p, ihr_ordner) and p not in ziele and not any(v.ordner and _unter(p, v.quelle) for v in plan.verschiebungen)
        ]
    if plan.werte:
        konventionen = plan.werte.get(("projekt", "konventionen"))
        plan.toml = stelle_um(text, plan.werte, (orte.konventionen, str(konventionen)) if konventionen else None)
    return plan


# [impl->req~EIN-0018~1]
def _pruefe_verschiebungen(wurzel: Path, plan: Plan, eingecheckt: set[str]) -> None:
    """Sammelt alles, was dem Umzug im Weg steht, damit ein Aufruf alle Gründe nennt."""
    im_weg = []
    je_ziel: dict[str, str] = {}
    for v in plan.verschiebungen:
        anderer = je_ziel.setdefault(v.ziel.casefold(), v.quelle)  # Windows und macOS unterscheiden Groß und Klein nicht
        if anderer != v.quelle:
            im_weg.append(f"{anderer} und {v.quelle} hätten beide das Ziel {v.ziel}; bitte eine der Dateien umbenennen")
        elif os.path.lexists(wurzel / v.ziel):
            im_weg.append(f"{v.quelle} kann nicht umziehen: {v.ziel} gibt es schon")
        for w in plan.verschiebungen:
            if w.ordner and (_unter(v.ziel, w.quelle)):
                im_weg.append(f"{v.ziel} läge im Ordner {w.quelle}/, der selbst umzieht; bitte --ordner mit einem anderen Namen aufrufen")
        for eltern in PurePosixPath(v.ziel).parents:
            if (wurzel / eltern).is_file():
                im_weg.append(f"{eltern} ist eine Datei, gebraucht wird ein Ordner")
        if not (any(_unter(p, v.quelle) for p in eingecheckt) if v.ordner else v.quelle in eingecheckt):
            im_weg.append(
                f"{v.quelle} ist nicht eingecheckt oder in Git anders geschrieben (Groß- und Kleinschreibung); "
                "Git kann nur eingecheckte Dateien verschieben"
            )
    if im_weg:
        raise UmzugFehler("; ".join(dict.fromkeys(im_weg)))


# ---------------------------------------------------------------- Ausführung


def _raeume_leere_ordner(wurzel: Path, ordner: Path) -> None:
    while ordner != wurzel and ordner.is_dir() and not any(ordner.iterdir()):
        ordner.rmdir()
        ordner = ordner.parent


# [impl->req~EIN-0018~1]
def _verschiebe(wurzel: Path, git: GitLauf, verschiebungen: list[Verschiebung]) -> None:
    """Tiefer liegende zuerst: Eine Datei in einem Ordner, der selbst umzieht, muss vor ihm weg."""
    erledigt: list[Verschiebung] = []
    for v in sorted(verschiebungen, key=lambda v: -v.quelle.count("/")):
        (wurzel / v.ziel).parent.mkdir(parents=True, exist_ok=True)
        lauf = git(["mv", "--", v.quelle, v.ziel])
        if lauf.returncode == 0:
            erledigt.append(v)
            continue
        zurueck = [git(["mv", "--", e.ziel, e.quelle]).returncode for e in reversed(erledigt)]
        for x in verschiebungen:
            _raeume_leere_ordner(wurzel, (wurzel / x.ziel).parent)
        lage = "Bitte mit `git status` nachsehen, was schon verschoben ist" if any(zurueck) else "Es hat sich nichts geändert"
        raise UmzugFehler(f"git mv {v.quelle} {v.ziel} scheitert: {lauf.stderr.strip()}. {lage}")
    for v in verschiebungen:
        _raeume_leere_ordner(wurzel, (wurzel / v.quelle).parent)


# [impl->req~EIN-0018~1]
def _erwaehnungen(wurzel: Path, git: GitLauf, plan: Plan) -> list[str]:
    """Zeilen eingecheckter Textdateien, die einen alten Pfad noch nennen, ohne archivierte Vorschläge. Dazu zählt auch
    ein Ordner, den es nach dem Umzug seiner Dateien nicht mehr gibt, etwa ``docs/logos/``."""
    weg = sorted({
        f"{eltern}/" for v in plan.verschiebungen for eltern in PurePosixPath(v.quelle).parents
        if not (wurzel / eltern).exists()
    })
    suche = [teil for alt in [*plan.alte_pfade, *weg] for teil in ("-e", alt)]
    lauf = git(["-c", "grep.fullName=false", "-c", "submodule.recurse=false", "grep", "-l", "-z", "-I", "-F", *suche])
    neue = [v.ziel for v in plan.verschiebungen] + [w for w in plan.werte.values() if isinstance(w, str)]
    neu = re.compile("|".join([re.escape(grundausstattung.REPOSITORY) + r"\S*", *(re.escape(n) for n in neue)]))
    alt = "|".join([
        *(re.escape(a) + ("" if a.endswith("/") else r"(?![\w-])") for a in plan.alte_pfade),
        *(re.escape(o) + r"(?![\w.-])" for o in weg),  # nur der Ordner selbst, nicht jeder Pfad darunter
    ])
    muster = re.compile(rf"(?<![\w.-])(?:{alt})")
    in_toml = re.compile("|".join(rf"""["']{re.escape(a.rstrip('/'))}["'/]""" for a in plan.alte_pfade))
    gefunden = []
    dateien = [d for d in lauf.stdout.split("\0") if d and not d.startswith(ARCHIV)]
    konventionen = pfade.lies(wurzel).konventionen
    for datei in dict.fromkeys([*dateien, pfade.KONFIGDATEI]):
        text = grundausstattung.lies_datei(wurzel / datei).replace("\r\n", "\n")
        if datei == konventionen and text == grundausstattung.konventionen():
            continue  # beschreibt in Abschnitt 17 beide Aufbauten
        for nr, zeile in enumerate(text.split("\n"), 1):
            rest = neu.sub("", zeile)
            if muster.search(rest) or (datei == pfade.KONFIGDATEI and in_toml.search(rest)):
                gefunden.append(f"{datei}:{nr}: {zeile.strip()[:ZEILENLAENGE]}")
    return gefunden


# [impl->req~EIN-0018~1]
def ziehe_um(wurzel: Path, git: GitLauf, ordner: str = ORDNER) -> Ergebnis:
    plan = plane(wurzel, git, ordner)
    ergebnis = Ergebnis(bleibt=plan.bleibt, daneben=plan.daneben)
    if not plan.werte:
        return ergebnis
    alt = pfade.lies(wurzel).konventionen
    _verschiebe(wurzel, git, plan.verschiebungen)
    ergebnis.verschoben = [v.anzeige for v in plan.verschiebungen]
    grundausstattung.schreibe_datei(wurzel / pfade.KONFIGDATEI, plan.toml)
    ergebnis.geaendert.append(pfade.KONFIGDATEI)
    orte = pfade.lies(wurzel)
    config = wurzel / OPENSPEC_CONFIG
    if config.is_file():
        davor = grundausstattung.lies_datei(config)
        danach = _ersetze_pfad(davor, alt, orte.konventionen)
        if danach != davor:
            grundausstattung.schreibe_datei(config, danach)
            ergebnis.geaendert.append(OPENSPEC_CONFIG)
    ergebnis.geaendert += grundausstattung.erneuere_anweisungen(wurzel, orte)
    # Auch die geänderten Dateien vormerken: Ein `git commit` ohne -a nähme sonst nur die Umbenennungen mit.
    git(["add", "--update", "--", "."])
    ergebnis.erwaehnungen = _erwaehnungen(wurzel, git, plan)
    return ergebnis
