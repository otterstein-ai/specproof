"""Die Prüfung eines Projekts: Kennungen, Vollständigkeit des Einlesens, Lücken."""

from __future__ import annotations

import datetime as dt
import re
import subprocess
import tempfile
import tomllib
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator

from . import (
    freigaben, gestaltung, grundausstattung, kennungen, klaerungen, kuerzel, kundendokument, manuell, matrix, oft, stand,
)
from .dokumente import Projekt

KONFIGDATEI = "nachweis.toml"
VORGABEN = {
    "spezifikationen": "openspec/specs",
    "quellen": ["openspec/specs", "src", "tests"],
}
MATRIX_VORGABEN = {
    "junit": ["ausgabe/junit.xml"],
    "nachweise": "nachweise",
    "ausgabe": "ausgabe",
    "titel": "Nachweismatrix",
}
PROJEKT_VORGABEN = {"name": "", "auftraggeber": "", "auftragnehmer": "", "freigaben": "freigaben"}
MUTATION_VORGABEN = {"berichte": [], "mutmut": [], "vermerk": "nachweise/mutation.json"}
ZUSAMMENFASSUNG = re.compile(r"^(not ok|ok) - \d+ total")
DEFEKTE = re.compile(r"^not ok - \d+ total, (\d+) direct, (\d+) transitive defects")
# Dateien, aus denen OpenFastTrace 4.12.1 keine Verweise liest (Probe vom 06.12.2026). .txt, .md und .rst fehlen
# absichtlich: Dokumentation enthält Verweise als Beispiele. Projekte ergänzen in nachweis.toml [trace]
# weitere_dateitypen = [".vhi", "README.txt"] – mit Punkt eine Endung, sonst ein Dateiname.
WEITERE_ENDUNGEN = (".s", ".S", ".asm", ".vhd", ".vhdl", ".ino", ".ld", ".cmake", ".mk", ".ps1")
WEITERE_NAMEN = ("Makefile", "CMakeLists.txt")
UEBERSPRINGEN = {".git", ".cache", ".venv", "venv", "node_modules", "__pycache__"}
VERWEIS = re.compile(
    r"\[\s*([a-z][a-z0-9]*)(?:~([A-Za-z0-9][A-Za-z0-9_.-]*)~(\d+))?\s*->\s*([a-z][a-z0-9]*~[A-Za-z0-9][A-Za-z0-9_.-]*~\d+)\s*\]"
)

OftLauf = Callable[[list[str]], subprocess.CompletedProcess[str]]


@dataclass(frozen=True)
class Konfiguration:
    spezifikationen: str
    quellen: tuple[str, ...]
    junit: tuple[str, ...] = tuple(MATRIX_VORGABEN["junit"])
    nachweise: str = MATRIX_VORGABEN["nachweise"]
    ausgabe: str = MATRIX_VORGABEN["ausgabe"]
    titel: str = MATRIX_VORGABEN["titel"]
    projekt: Projekt = Projekt()
    freigaben: str = PROJEKT_VORGABEN["freigaben"]
    weitere_dateitypen: tuple[str, ...] = ()
    mutation_berichte: tuple[str, ...] = ()
    mutation_mutmut: tuple[str, ...] = ()
    mutation_vermerk: str = MUTATION_VORGABEN["vermerk"]
    legende: kuerzel.Legende | None = None  # Abschnitt [kuerzel]; None ohne Abschnitt
    gestaltung: gestaltung.Einstellungen = gestaltung.Einstellungen()  # Logos und [pruefzeugnis]
    kundendokument: kundendokument.Einstellung | None = None  # Abschnitt [kundendokument]; None ohne Abschnitt
    klaerungen: klaerungen.Einstellung | None = None  # Abschnitt [klaerungen]; None ohne Abschnitt


def lies_konfiguration(wurzel: Path) -> Konfiguration:
    werte = dict(VORGABEN)
    matrix = dict(MATRIX_VORGABEN)
    projekt = dict(PROJEKT_VORGABEN)
    mutation = dict(MUTATION_VORGABEN)
    legende = None
    einstellungen = gestaltung.Einstellungen()
    kunde = None
    klaerung = None
    datei = wurzel / KONFIGDATEI
    if datei.is_file():
        with datei.open("rb") as f:
            inhalt = tomllib.load(f)
        werte.update(inhalt.get("trace", {}))
        matrix.update(inhalt.get("matrix", {}))
        projekt.update(inhalt.get("projekt", {}))
        mutation.update(inhalt.get("mutation", {}))
        legende = kuerzel.aus_toml(inhalt)
        einstellungen = gestaltung.aus_toml(inhalt)
        kunde = kundendokument.aus_toml(inhalt)
        klaerung = klaerungen.aus_toml(inhalt)
    return Konfiguration(
        spezifikationen=werte["spezifikationen"],
        quellen=tuple(werte["quellen"]),
        junit=tuple(matrix["junit"]),
        nachweise=matrix["nachweise"],
        ausgabe=matrix["ausgabe"],
        titel=matrix["titel"],
        projekt=Projekt(
            name=str(projekt["name"]), auftraggeber=str(projekt["auftraggeber"]), auftragnehmer=str(projekt["auftragnehmer"])
        ),
        freigaben=str(projekt["freigaben"]),
        weitere_dateitypen=tuple(str(t) for t in werte.get("weitere_dateitypen", ())),
        mutation_berichte=tuple(str(b) for b in mutation["berichte"]),
        mutation_mutmut=tuple(str(m) for m in mutation["mutmut"]),
        mutation_vermerk=str(mutation["vermerk"]),
        legende=legende,
        gestaltung=einstellungen,
        kundendokument=kunde,
        klaerungen=klaerung,
    )


def vorhandene_quellen(wurzel: Path, konfig: Konfiguration) -> list[str]:
    return [q for q in konfig.quellen if (wurzel / q).exists()]


@dataclass
class Ergebnis:
    anforderungen: int = 0
    befunde: list[str] = field(default_factory=list)
    oft_bericht: str = ""
    ausnahmen: list[tuple[str, str]] = field(default_factory=list)  # (Kennung, begründet nicht umgesetzt | optional)
    hinweise: list[str] = field(default_factory=list)  # ändern das Ergebnis nicht

    @property
    def ok(self) -> bool:
        return not self.befunde


def _unter(pfad: str, ordner: str) -> bool:
    ordner = ordner.strip("/").replace("\\", "/")
    return pfad.replace("\\", "/").lstrip("./").startswith(ordner + "/")


# [impl->req~KET-0005~1]
def vergleiche_eingelesen(erwartet: set[str], elemente: list[oft.Element], spezifikationen: str) -> list[str]:
    gelesen = {e.kennung for e in elemente if _unter(e.quelldatei, spezifikationen)}
    befunde = [
        f"OpenFastTrace hat die Anforderung {k} nicht eingelesen (Format in der Spezifikation prüfen)"
        for k in sorted(erwartet - gelesen)
    ]
    befunde += [
        f"OpenFastTrace hat die Kennung {k} eingelesen, die in keinem Requirement-Block steht" for k in sorted(gelesen - erwartet)
    ]
    return befunde


# [impl->req~KET-0006~2]
def bewerte_trace(lauf: subprocess.CompletedProcess[str], ausgenommen: int = 0) -> tuple[bool, str]:
    """Liefert (ok, Bericht). Wirft OftFehler, wenn OpenFastTrace kein Urteil abgegeben hat.

    ``ausgenommen``: Anzahl der Anforderungen, deren fehlende Abdeckung kein Fehler ist (begründet oder optional).
    Sind alle Mängel genau diese, gilt die Kette als in Ordnung; jeder weitere Mangel zählt.
    """
    zeilen = [z for z in lauf.stdout.splitlines() if z.strip()]
    urteil = next((z for z in reversed(zeilen) if ZUSAMMENFASSUNG.match(z)), None)
    if urteil is None:
        raise oft.OftFehler(f"OpenFastTrace hat kein Ergebnis gemeldet (Rückgabewert {lauf.returncode}): {lauf.stderr.strip()}")
    bericht = "\n".join(zeilen)
    if ZUSAMMENFASSUNG.match(urteil).group(1) == "ok":
        return lauf.returncode == 0, bericht
    defekte = DEFEKTE.match(urteil)
    if ausgenommen and defekte and int(defekte.group(1)) + int(defekte.group(2)) == ausgenommen:
        return True, bericht
    return False, bericht


# [impl->req~KET-0009~1]
def weitere_verweise(wurzel: Path, quellen: list[str], zusaetzlich: tuple[str, ...] = ()) -> list[str]:
    """Verweise aus Dateien, die OpenFastTrace nicht liest, als Zeilen für die erzeugte Verweisdatei.

    Kurzformen bekommen Pfad und Zeile als Namen (``impl~firmware-start.s-12~1``), damit der Bericht
    von OpenFastTrace die Fundstelle zeigt; Langformen bleiben, wie sie sind.
    """
    endungen = set(WEITERE_ENDUNGEN) | {z for z in zusaetzlich if z.startswith(".")}
    namen = set(WEITERE_NAMEN) | {z for z in zusaetzlich if not z.startswith(".")}
    zeilen: list[str] = []
    gesehen: set[Path] = set()
    for quelle in quellen:
        basis = wurzel / quelle
        kandidaten = [basis] if basis.is_file() else sorted(p for p in basis.rglob("*") if p.is_file())
        for datei in kandidaten:
            relativ = datei.relative_to(wurzel)
            if datei in gesehen or any(teil in UEBERSPRINGEN for teil in relativ.parts[:-1]):
                continue
            if datei.suffix not in endungen and datei.name not in namen:
                continue
            gesehen.add(datei)
            for nummer, zeile in enumerate(datei.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
                for i, (art, name, revision, ziel) in enumerate(VERWEIS.findall(zeile)):
                    if not name:
                        name = manuell.gueltiger_name(f"{relativ.as_posix()}-{nummer}" + (f"-{i + 1}" if i else ""))
                        revision = "1"
                    zeilen.append(f"# [{art}~{name}~{revision}->{ziel}]")
    return zeilen


@contextmanager
def trace_quellen(
    wurzel: Path, konfig: Konfiguration, anforderungen: list[kennungen.Anforderung], nachweise: list[manuell.ManuellerNachweis]
) -> Iterator[list[str]]:
    """Quellen für OpenFastTrace: die konfigurierten plus eine erzeugte Datei mit den Verweisen aus manuellen
    Nachweisen und aus Dateitypen, die OpenFastTrace selbst nicht liest."""
    quellen = vorhandene_quellen(wurzel, konfig)
    zeilen = manuell.verweise(nachweise, kennungen.erwartete_kennungen(anforderungen), wurzel / konfig.nachweise)
    zeilen += weitere_verweise(wurzel, quellen, konfig.weitere_dateitypen)
    with tempfile.TemporaryDirectory(prefix="nachweis-trace-") as verweisordner:
        if zeilen:
            (Path(verweisordner) / "manuell.py").write_text(
                "# Von python -m nachweis erzeugt: Verweise aus manuellen Nachweisen und weiteren Dateitypen.\n"
                + "\n".join(zeilen)
                + "\n",
                encoding="utf-8",
            )
            quellen = [*quellen, verweisordner]
        yield quellen


# [impl->req~KET-0006~2]
def ausnahmen(
    anforderungen: list[kennungen.Anforderung], elemente: list[oft.Element], nachweise: list[manuell.ManuellerNachweis]
) -> list[tuple[str, str]]:
    """(Kennung, Ergebnis) der Anforderungen, deren fehlende Abdeckung kein Fehler ist: ``SHOULD``/``SHOULD NOT``
    begründet nicht umgesetzt, ``MAY`` ohne Umsetzung. Ein Verweis auf eine falsche Revision hebt die Ausnahme auf."""
    nach_kennung = {e.kennung: e for e in elemente}
    ergebnis: list[tuple[str, str]] = []
    for a in anforderungen:
        if len(a.kennungen) != 1:
            continue
        kennung = a.kennungen[0]
        element = nach_kennung.get(kennung)
        if element is None or element.abgedeckt or any(not ab.passende_revision for ab in element.abdeckungen):
            continue
        aktuell, _ = manuell.juengste([n for n in nachweise if n.kennung == kennung])
        begruendet = any(n.urteil == manuell.NICHT_UMSETZBAR for n in aktuell)
        art = matrix.ausnahme(a.stufe, matrix.ist_umgesetzt(element, aktuell), begruendet)
        if art:
            ergebnis.append((kennung, art))
    return ergebnis


def kunden_der_liste(dokument: kundendokument.Kundendokument | None, konfig: Konfiguration) -> set[str] | None:
    """Die Kennungen des Kundendokuments für die Bezüge der Klärungsliste: ohne Abschnitt keine, mit fehlerhafter
    Liste None (nicht prüfbar)."""
    if konfig.kundendokument is None:
        return set()
    return {e.kennung for e in dokument.eintraege} if dokument is not None else None


# [impl->req~KLA-0002~1]
# [impl->req~KLA-0005~1]
# [impl->req~KLA-0010~1]
def pruefe_klaerungen(
    wurzel: Path, konfig: Konfiguration, anforderungen: list[kennungen.Anforderung], kunden: set[str] | None,
    git: stand.GitLauf, freigaben_: list[freigaben.Freigabe], heute: dt.date,
) -> tuple[list[str], list[str]]:
    """Befunde und Hinweise zur Klärungsliste; ohne Abschnitt [klaerungen] keine."""
    if konfig.klaerungen is None:
        return [], []
    liste, befunde = klaerungen.lies_und_pruefe(konfig.klaerungen, wurzel, wurzel / KONFIGDATEI, anforderungen, kunden)
    if liste is None:
        return [str(b) for b in befunde], []
    hinweise = klaerungen.hinweise_zu_fristen(liste, heute, {f.baseline for f in freigaben_})
    frueher = [
        (b.name, alt)
        for b in reversed(freigaben.gueltige(freigaben.baselines(git), freigaben_))
        for alt in [klaerungen.liste_im_stand(git, b.name)]
        if alt is not None
    ]
    hinweise += klaerungen.hinweise_zu_annahmen(liste, frueher)
    return [str(b) for b in befunde], hinweise


def pruefe_projekt(
    wurzel: Path, oft_lauf: OftLauf, git: stand.GitLauf | None = None, heute: dt.date | None = None
) -> Ergebnis:
    konfig = lies_konfiguration(wurzel)
    ergebnis = Ergebnis()
    # [impl->req~EIN-0011~1]
    ergebnis.hinweise += grundausstattung.veraltete_anweisungen(wurzel)
    git = git or stand.git_lauf(wurzel)
    # Keine Baseline ohne belegte Freigabe (docs/konventionen.md Abschnitt 7).
    freigaben_ = freigaben.lies(wurzel / konfig.freigaben)
    ergebnis.befunde += freigaben.pruefe(freigaben.baselines(git), freigaben_)

    anforderungen = kennungen.sammle(wurzel / konfig.spezifikationen)
    ergebnis.anforderungen = len(anforderungen)
    ergebnis.befunde += [str(b) for b in kennungen.pruefe(anforderungen)]
    if konfig.legende is not None:  # Kürzel sind freiwillig: ohne Legende keine Prüfung des Formats
        ergebnis.befunde += [str(b) for b in kuerzel.pruefe_legende(konfig.legende, wurzel / KONFIGDATEI)]
        ergebnis.befunde += [str(b) for b in kuerzel.pruefe_kurznamen(anforderungen, konfig.legende)]
    # [impl->req~KUN-0002~1]
    # [impl->req~KUN-0003~1]
    dokument = None
    if konfig.kundendokument is not None:  # ohne Abschnitt kein Abgleich, nur die Zeilen selbst (kennungen)
        dokument, befunde = kundendokument.lies(konfig.kundendokument, wurzel, wurzel / KONFIGDATEI)
        ergebnis.befunde += [str(b) for b in befunde]
        if dokument is not None:
            befunde, offen = kundendokument.abgleich(dokument, anforderungen)
            ergebnis.befunde += [str(b) for b in befunde]
            if offen:
                ergebnis.hinweise.append(kundendokument.hinweis(dokument, offen))
    befunde_, hinweise_ = pruefe_klaerungen(
        wurzel, konfig, anforderungen, kunden_der_liste(dokument, konfig), git, freigaben_, heute or dt.date.today()
    )
    ergebnis.befunde += befunde_
    ergebnis.hinweise += hinweise_
    # [impl->req~PRZ-0009~2]
    ergebnis.befunde += [str(b) for b in gestaltung.pruefe(konfig.gestaltung, wurzel, wurzel / KONFIGDATEI)]
    ergebnis.hinweise += gestaltung.hinweise(konfig.gestaltung)
    nachweise = manuell.lies(wurzel / konfig.nachweise)

    with trace_quellen(wurzel, konfig, anforderungen, nachweise) as quellen:
        aspec = oft_lauf(["trace", "-o", "aspec", *quellen])
        elemente = oft.lies_aspec(aspec.stdout)
        ergebnis.befunde += vergleiche_eingelesen(
            kennungen.erwartete_kennungen(anforderungen), elemente, konfig.spezifikationen
        )
        ergebnis.ausnahmen = ausnahmen(anforderungen, elemente, nachweise)

        klartext = oft_lauf(["trace", "-c", "BLACK_AND_WHITE", "-v", "FAILURE_DETAILS", *quellen])
        ok, bericht = bewerte_trace(klartext, len(ergebnis.ausnahmen))
        ergebnis.oft_bericht = bericht
        if not ok:
            ergebnis.befunde.append("OpenFastTrace meldet Lücken in der Nachweiskette (Bericht siehe oben)")
    return ergebnis
