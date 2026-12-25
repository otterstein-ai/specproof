"""Die Prüfung eines Projekts: Kennungen, Vollständigkeit des Einlesens, offene Anforderungen und Fehler."""

from __future__ import annotations

import datetime as dt
import os
import posixpath
import re
import shutil
import subprocess
import tempfile
import textwrap
import tomllib
import unicodedata
from collections import Counter, defaultdict
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable, Iterable, Iterator

from . import (
    aenderungen, bilder, freigaben, gestaltung, glossar, grundausstattung, historie, junit, kennungen, klaerungen,
    kuerzel, kundendokument, manuell, matrix, oft, pfade, staende, stand,
)
from .dokumente import Projekt

KONFIGDATEI = pfade.KONFIGDATEI
VORGABEN = {
    "spezifikationen": "openspec/specs",
    "quellen": ["openspec/specs", "src", "tests"],
}
MATRIX_VORGABEN = {
    "junit": ["ausgabe/junit.xml"],
    "ausgabe": "ausgabe",
    "titel": "Nachweismatrix",
}
PROJEKT_VORGABEN = {"name": "", "auftraggeber": "", "auftragnehmer": ""}
MUTATION_VORGABEN = {"berichte": [], "mutmut": [], "vermerk": "nachweise/mutation.json"}
ZUSAMMENFASSUNG = re.compile(r"^(not ok|ok) - \d+ total")
DEFEKTE = re.compile(r"^not ok - \d+ total, (\d+) direct, (\d+) transitive defects")
# Dateien, aus denen OpenFastTrace 4.12.1 keine Verweise liest (Probe vom 06.12.2026). .txt, .md und .rst fehlen
# absichtlich: Dokumentation enthält Verweise als Beispiele. Projekte ergänzen in nachweis.toml [trace]
# weitere_dateitypen = [".vhi", "README.txt"] – mit Punkt eine Endung, sonst ein Dateiname.
WEITERE_ENDUNGEN = (".s", ".S", ".asm", ".vhd", ".vhdl", ".ino", ".ld", ".cmake", ".mk", ".ps1")
WEITERE_NAMEN = ("Makefile", "CMakeLists.txt")
DOKUMENTATION = (".md", ".txt", ".rst")
UEBERSPRINGEN = {".git", ".cache", ".venv", "venv", "node_modules", "__pycache__"}
# Was OpenFastTrace als Namen annimmt: Buchstaben jeder Sprache, auch aus Grundzeichen und Akzent zusammengesetzt.
_ZEICHEN = r"[\w\u0300-\u036f-]"
_NAME = rf"[^\W\d_]{_ZEICHEN}*(?:\.{_ZEICHEN}+)*"
_LEER = r"[ \t\f\v]*"  # Einen geschützten Leerraum nimmt OpenFastTrace nicht an.
_ZIEL = rf"[a-z][a-z0-9]*~{_NAME}~\d+"
VERWEIS = re.compile(
    rf"\[{_LEER}([a-z][a-z0-9]*)(?:~({_NAME})~(\d+))?{_LEER}->{_LEER}({_ZIEL}(?:{_LEER},{_LEER}{_ZIEL})*){_LEER}\]"
)
# Ein Verweis mit ``::`` im Namen, wie ein Test in Rust heißt. OpenFastTrace übergeht ihn ohne Meldung.
VERWEIS_MIT_DOPPELPUNKTEN = re.compile(r"\[\s*[a-z][a-z0-9]*~([^\s~\[\]]*::[^\s~\[\]]*)~\d+\s*->")

# Ein gemeinter Verweis: Klammer und Nachweisart, dahinter ein Pfeil in irgendeiner Schreibweise und ein Ziel. Ob es das Ziel
# gibt, entscheidet ``_kurzname``. Vor ``(``, ``[`` und ``::`` steht kein Ziel, sondern Code wie ``(impl->start())``.
ARTEN = ("impl", *(art for art in matrix.METHODEN if art != kennungen.NEEDS_TEILE))
# Der Leerraum nach der Klammer ist begrenzt, damit Klammer und Nachweisart immer in ``_HOECHSTLAENGE`` passen.
_BEGINN = re.compile(rf"[\[(]\s{{0,900}}({'|'.join(ARTEN)})(?![^\W_])", re.IGNORECASE)
_WORT = r"((?:req\s*~\s*)?[A-Za-z0-9][A-Za-z0-9_.-]*+)(?![(\[]|::)"
_PFEIL_UND_ZIEL = re.compile(rf"(?:[-=–—]+>+|[→⇒⟶⟹➔➜])\s*{_WORT}", re.IGNORECASE)
# Ohne Pfeil nur, wenn das Ziel mit ``req~`` gleich nach Art und Name steht; sonst wäre „(itest für req~…)“ ein Verweis.
_NUR_ZIEL = re.compile(rf"(?:[~-]\S*?)?[^\w\[\]()]*(?<![^\W_])(?=req\s*~){_WORT}", re.IGNORECASE)
_WEITERES_ZIEL = re.compile(rf"\s*[,;/&+|]\s*{_WORT}", re.IGNORECASE)
_REVISION = re.compile(r"(?:\s*~\s*\w+)?")
# Die Stelle endet mit ihrer schließenden Klammer, wenn Leerraum folgt, spätestens vor dem nächsten Verweis:
# ``[utest~alarm~1] belegt …`` ist nur eine Erwähnung, die Klammer in ``[utest~alarm[a]~1->…]`` gehört zum Namen.
_ENDE = {
    auf: re.compile(rf"\{zu}(?=\s|$)|(?=\[\s*(?:{'|'.join(ARTEN)})\s*[~-])", re.IGNORECASE) for auf, zu in ("[]", "()")
}
_KLAMMER_ZU = re.compile(r"(?:\s*[\])])?")
_HOECHSTLAENGE = 1000  # Zeichen je Stelle; hält die Suche in sehr langen Zeilen kurz, etwa in erzeugtem JavaScript
_KOMMENTARZEICHEN = re.compile(r"\s*(?:/[/*]+!?|\*+/?|#+|;+|--+(?!>)|%+|'+)?\s*")

OftLauf = Callable[[list[str]], subprocess.CompletedProcess[str]]


@dataclass(frozen=True)
class Konfiguration:
    spezifikationen: str
    quellen: tuple[str, ...]
    junit: tuple[str, ...] = tuple(MATRIX_VORGABEN["junit"])
    pfade: pfade.Pfade = pfade.VORGABE  # Nachweise, Freigaben, Konventionen
    ausgabe: str = MATRIX_VORGABEN["ausgabe"]
    titel: str = MATRIX_VORGABEN["titel"]
    projekt: Projekt = Projekt()
    weitere_dateitypen: tuple[str, ...] = ()
    mutation_berichte: tuple[str, ...] = ()
    mutation_mutmut: tuple[str, ...] = ()
    mutation_vermerk: str = MUTATION_VORGABEN["vermerk"]
    legende: kuerzel.Legende | None = None  # Abschnitt [kuerzel]; None ohne Abschnitt
    gestaltung: gestaltung.Einstellungen = gestaltung.Einstellungen()  # Logos und [pruefzeugnis]
    kundendokument: kundendokument.Einstellung | None = None  # Abschnitt [kundendokument]; None ohne Abschnitt
    klaerungen: klaerungen.Einstellung | None = None  # Abschnitt [klaerungen]; None ohne Abschnitt
    historie: historie.Einstellung = historie.Einstellung()  # Abschnitt [historie]
    glossar: glossar.Einstellung | None = None  # Abschnitt [glossar]; None ohne Abschnitt

    @property
    def nachweise(self) -> str:
        return self.pfade.nachweise

    @property
    def freigaben(self) -> str:
        return self.pfade.freigaben


def lies_konfiguration(wurzel: Path) -> Konfiguration:
    werte = dict(VORGABEN)
    matrix = dict(MATRIX_VORGABEN)
    projekt = dict(PROJEKT_VORGABEN)
    mutation = dict(MUTATION_VORGABEN)
    legende = None
    einstellungen = gestaltung.Einstellungen()
    kunde = None
    klaerung = None
    begriffe = None
    verlauf = historie.Einstellung()
    orte = pfade.VORGABE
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
        begriffe = glossar.aus_toml(inhalt)
        verlauf = historie.aus_toml(inhalt)
        orte = pfade.aus_toml(inhalt)
    return Konfiguration(
        spezifikationen=werte["spezifikationen"],
        quellen=tuple(werte["quellen"]),
        junit=tuple(matrix["junit"]),
        pfade=orte,
        ausgabe=matrix["ausgabe"],
        titel=matrix["titel"],
        projekt=Projekt(
            name=str(projekt["name"]), auftraggeber=str(projekt["auftraggeber"]), auftragnehmer=str(projekt["auftragnehmer"])
        ),
        weitere_dateitypen=tuple(str(t) for t in werte.get("weitere_dateitypen", ())),
        mutation_berichte=tuple(str(b) for b in mutation["berichte"]),
        mutation_mutmut=tuple(str(m) for m in mutation["mutmut"]),
        mutation_vermerk=str(mutation["vermerk"]),
        legende=legende,
        gestaltung=einstellungen,
        kundendokument=kunde,
        klaerungen=klaerung,
        glossar=begriffe,
        historie=verlauf,
    )


def vorhandene_quellen(wurzel: Path, konfig: Konfiguration) -> list[str]:
    return [q for q in konfig.quellen if (wurzel / q).exists()]


BREITE = 118  # der Ausgabe, für lange Listen von Kennungen


# [impl->req~KET-0017~1]
@dataclass(frozen=True)
class Offen:
    """Anforderungen, denen eine verlangte Nachweisart oder ein vollständiger Teil fehlt. Sie stehen nach dem gruppiert,
    was fehlt; eine Oberanforderung hat ihre eigene Zeile mit Fundstelle und offenen Teilen."""

    gruppen: tuple[tuple[str, tuple[str, ...]], ...] = ()  # (was fehlt, Kurznamen)
    oberanforderungen: tuple[kennungen.Befund, ...] = ()

    @property
    def anzahl(self) -> int:
        return sum(len(namen) for _, namen in self.gruppen) + len(self.oberanforderungen)

    def zeilen(self) -> list[str]:
        gruppen = [
            textwrap.fill(
                f"{was} ({len(namen)}): {', '.join(namen)}", BREITE, subsequent_indent="    ", break_on_hyphens=False,
                break_long_words=False,
            )
            for was, namen in self.gruppen
        ]
        return gruppen + [str(b) for b in self.oberanforderungen]


@dataclass
class Ergebnis:
    anforderungen: int = 0
    fehler: list[str] = field(default_factory=list)
    oft_bericht: str = ""
    ausnahmen: list[tuple[str, str]] = field(default_factory=list)  # (Kennung, begründet nicht umgesetzt | optional)
    hinweise: list[str] = field(default_factory=list)  # ändern das Ergebnis nicht
    offen: Offen = Offen()

    @property
    def befunde(self) -> list[str]:
        """Alles, was die Prüfung scheitern lässt."""
        return self.fehler + self.offen.zeilen()

    @property
    def ok(self) -> bool:
        return not self.befunde

    # [impl->req~KET-0017~1]
    def ausgabe(self) -> str:
        """Fehler und offene Anforderungen in zwei Gruppen; die letzte Zeile fasst zusammen."""
        if self.ok:
            return "Nachweiskette in Ordnung."
        gruppen: list[str] = []
        if self.fehler:
            gruppen += [f"Fehler ({len(self.fehler)}):", *(f"  - {x}" for x in self.fehler), ""]
        offen = "keine Anforderung"
        if self.offen.anzahl:
            offen = kennungen.anzahl_text(self.offen.anzahl)
            gruppen += [f"Offen ({self.offen.anzahl} von {kennungen.anzahl_text(self.anforderungen)}):"]
            gruppen += [*(f"  - {x}" for x in self.offen.zeilen()), ""]
        return "\n".join([*gruppen, f"Ergebnis: {len(self.fehler) or 'kein'} Fehler, {offen} offen"])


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


# [impl->req~KET-0006~3]
def bewerte_trace(lauf: subprocess.CompletedProcess[str]) -> tuple[int | None, str]:
    """Liefert (Zahl der Mängel, Bericht). Wirft OftFehler, wenn OpenFastTrace kein Urteil abgegeben hat. Die Zahl ist
    None, wenn das Urteil keine nennt oder dem Rückgabewert widerspricht; dann ist die Kette nicht in Ordnung."""
    zeilen = [z for z in lauf.stdout.splitlines() if z.strip()]
    urteil = next((z for z in reversed(zeilen) if ZUSAMMENFASSUNG.match(z)), None)
    if urteil is None:
        raise oft.OftFehler(f"OpenFastTrace hat kein Ergebnis gemeldet (Rückgabewert {lauf.returncode}): {lauf.stderr.strip()}")
    bericht = "\n".join(zeilen)
    if ZUSAMMENFASSUNG.match(urteil).group(1) == "ok":
        return 0 if lauf.returncode == 0 else None, bericht
    defekte = DEFEKTE.match(urteil)
    return int(defekte.group(1)) + int(defekte.group(2)) if defekte else None, bericht


# [impl->req~KET-0018~1]
def fehlerhafte_verweise(
    elemente: list[oft.Element], anforderungen: list[kennungen.Anforderung], spezifikationen: str
) -> tuple[list[str], int]:
    """(Fehler mit Fundstelle, Zahl der zugeordneten Mängel). OpenFastTrace zählt jedes Element einmal, an dem etwas
    nicht stimmt: den Verweis, sein Ziel und jede Anforderung ohne vollständigen Beleg.

    Was in einer Spezifikation steht, melden schon ``kennungen.pruefe`` und ``vergleiche_eingelesen``: doppelte und
    unbekannte Kennungen und die Zeile ``Teil von:``. Es zählt mit, wird aber nicht noch einmal genannt."""
    je_kennung: dict[str, list[int]] = defaultdict(list)
    je_name: dict[str, list[int]] = defaultdict(list)
    for i, e in enumerate(elemente):
        je_kennung[e.kennung].append(i)
        je_name[kennungen.ohne_revision(e.kennung)].append(i)
    bekannte = kennungen.erwartete_kennungen(anforderungen)
    maengel: set[int] = set()
    fehler: list[tuple[str, int, str]] = []

    def ort(e: oft.Element) -> tuple[str, int]:
        return posixpath.normpath(e.quelldatei), e.quellzeile

    for i, e in enumerate(elemente):
        texte: list[str] = []
        for ziel in e.ziele:
            treffer = je_kennung.get(ziel, [])
            andere = je_name.get(kennungen.ohne_revision(ziel), [])
            art = e.kennung.split("~")[0]
            if len(treffer) == 1 and art in elemente[treffer[0]].needs:
                continue
            maengel |= {i, *(treffer or andere)}
            if not andere:
                texte.append(f"Verweis auf {ziel} – diese Anforderung gibt es nicht")
            elif not treffer:
                gueltig = max(int(elemente[j].kennung.rsplit("~", 1)[1]) for j in andere)
                texte.append(f"Verweis auf {ziel} – gültig ist Revision {gueltig}")
            elif len(treffer) == 1:
                texte.append(f"Verweis auf {ziel} – die Anforderung verlangt „{art}“ nicht")
        gleiche = [ort(elemente[j]) for j in je_kennung[e.kennung] if j != i]
        if gleiche:
            texte.append(
                f"Der Name „{kennungen.kurzname(e.kennung)}“ steht in mehreren Verweisen, auch in "
                + ", ".join(f"{pfad}:{zeile}" for pfad, zeile in gleiche)
            )
        if gleiche or not e.abgedeckt:
            maengel.add(i)
        if not e.abgedeckt and e.needs and not e.ziele and e.kennung not in bekannte:
            texte.append(f"Kennung {e.kennung} steht in keiner Spezifikation und ist nicht vollständig belegt")
        if not _unter(e.quelldatei, spezifikationen):
            fehler += [(*ort(e), text) for text in texte]
    return [f"{pfad}:{zeile}: {text}" for pfad, zeile, text in sorted(fehler)], len(maengel)


# [impl->req~KET-0018~1]
def gegenprobe(gezaehlt: int | None, zugeordnet: int) -> list[str]:
    """Ein Fehler, wenn OpenFastTrace eine andere Zahl von Mängeln meldet, als die Prüfung zuordnen kann. So geht auch ein
    Mangel nicht unter, den die Zuordnung nicht kennt."""
    if gezaehlt == zugeordnet:
        return []
    if gezaehlt is None:
        return ["OpenFastTrace meldet kein eindeutiges Ergebnis (Bericht siehe oben)"]
    return [f"Von OpenFastTrace gemeldete Mängel: {gezaehlt}, davon zugeordnet: {zugeordnet} (Bericht siehe oben)"]


def _dateien(wurzel: Path, quellen: Iterable[str]) -> Iterator[Path]:
    """Jede Datei unter den Quellen einmal, ohne die Ordner aus ``UEBERSPRINGEN``."""
    gesehen: set[Path] = set()
    for quelle in quellen:
        basis = wurzel / quelle
        for datei in [basis] if basis.is_file() else sorted(p for p in basis.rglob("*") if p.is_file()):
            if datei not in gesehen and not any(teil in UEBERSPRINGEN for teil in datei.relative_to(wurzel).parts[:-1]):
                gesehen.add(datei)
                yield datei


def _zeilen(text: str) -> list[str]:
    """Zeilen, wie OpenFastTrace sie zählt. ``splitlines`` trennt auch an einem Seitenvorschub."""
    return re.split(r"\r\n|\r|\n", text)


def _liest_nachweis(datei: Path, zusaetzlich: tuple[str, ...]) -> bool:
    """Ob ``nachweis`` die Verweise dieser Datei selbst liest, weil OpenFastTrace es nicht tut."""
    return datei.suffix in {*WEITERE_ENDUNGEN, *(z for z in zusaetzlich if z.startswith("."))} or datei.name in {
        *WEITERE_NAMEN, *(z for z in zusaetzlich if not z.startswith("."))
    }


@dataclass(frozen=True)
class GemeinterVerweis:
    text: str
    art: str  # wie geschrieben
    name: str  # leer bei der Kurzform
    ziele: tuple[str, ...]  # Kurznamen von Anforderungen des Projekts
    richtig: bool  # so geschrieben, wie OpenFastTrace es liest

    # [impl->req~KET-0015~2]
    def schreibweise(self, gueltige: dict[str, str]) -> str:
        """Die richtige Schreibweise. Welcher Test gemeint war, weiß nur, wer ihn geschrieben hat."""
        art = self.art.lower()
        name = "~<testname>~1" if art in matrix.AUTOMATISCH else ""
        return f"[{art}{name}->{', '.join(gueltige[z] for z in self.ziele)}]"


def _kurzname(wort: str, bekannte: Iterable[str]) -> str | None:
    """Der Kurzname einer Anforderung in ``req~SAF-0001``, ``SAF-0001.`` oder ``req-SAF-0001-1``."""
    wort = re.sub(r"^req\s*~\s*", "", wort, flags=re.IGNORECASE).rstrip(".")
    ohne_tilden = re.sub(r"^req[-_]|-\d+$", "", wort, flags=re.IGNORECASE)
    return next((k for k in (wort, ohne_tilden) if k in bekannte), None)


# [impl->req~KET-0015~2]
def _lies_stelle(text: str, bekannte: Iterable[str]) -> tuple[GemeinterVerweis | None, bool]:
    """(der gemeinte Verweis, mit dem der Text beginnt; ob die Stelle in diesem Text endet)."""
    beginn = _BEGINN.match(text)
    ende = _ENDE[text[0]].search(text, beginn.end())
    text = text[:ende.end()] if ende else text
    ohne_pfeil = _NUR_ZIEL.match(text, beginn.end())
    for fund in (*_PFEIL_UND_ZIEL.finditer(text, beginn.end()), *([ohne_pfeil] if ohne_pfeil else [])):
        ziele: list[str] = []
        weiteres: re.Match[str] | None = fund
        while weiteres and (ziel := _kurzname(weiteres[1], bekannte)):
            ziele.append(ziel)
            stelle = _REVISION.match(text, weiteres.end()).end()
            weiteres = _WEITERES_ZIEL.match(text, stelle)
        if ziele:
            geschrieben = " ".join(text[:_KLAMMER_ZU.match(text, stelle).end()].split())
            name = text[beginn.end():fund.start()].strip().removeprefix("~").rpartition("~")[0]
            return GemeinterVerweis(geschrieben, beginn[1], name, tuple(ziele), VERWEIS.match(text) is not None), True
    return None, ende is not None


# [impl->req~KET-0015~2]
def gemeinte_verweise(zeile: str, naechste: str, bekannte: Iterable[str]) -> dict[int, GemeinterVerweis]:
    """Stelle in der Zeile → Verweis, mit dem jemand eine Anforderung des Projekts gemeint hat. Endet eine Stelle nicht in
    ihrer Zeile, zählt die nächste ohne ihr Kommentarzeichen mit; richtig geschrieben ist sie dann nicht."""
    gefunden: dict[int, GemeinterVerweis] = {}
    for beginn in _BEGINN.finditer(zeile):
        text = zeile[beginn.start():beginn.start() + _HOECHSTLAENGE]
        verweis, zu_ende = _lies_stelle(text, bekannte)
        if verweis is None and not zu_ende and len(text) < _HOECHSTLAENGE:
            fortsetzung = _KOMMENTARZEICHEN.sub("", naechste[:_HOECHSTLAENGE], count=1)
            verweis = _lies_stelle(f"{text} {fortsetzung}", bekannte)[0]
            verweis = replace(verweis, richtig=False) if verweis else None
        if verweis is not None:
            gefunden[beginn.start()] = verweis
    return gefunden


def _ort(wurzel: Path, pfad: str | Path) -> str:
    """Ein Weg in einer Schreibweise: OpenFastTrace nennt ihn wie die Quelle, etwa mit ``./``, und unter macOS mit anders
    zusammengesetzten Umlauten."""
    return unicodedata.normalize("NFC", os.path.normpath(wurzel / pfad))


# [impl->req~KET-0015~2]
def ungelesene_verweise(
    wurzel: Path, quellen: Iterable[str], anforderungen: list[kennungen.Anforderung], elemente: list[oft.Element],
    zusaetzlich: tuple[str, ...] = (),
) -> list[kennungen.Befund]:
    """Gemeinte Verweise, die niemand liest. Maßgeblich ist, was OpenFastTrace gelesen hat (``elemente``), in den eigenen
    Dateitypen die Schreibweise. Dokumentation bleibt außen vor: Dort stehen Verweise als Beispiele."""
    gueltige = {kennungen.kurzname(k): k for k in sorted(kennungen.erwartete_kennungen(anforderungen))}
    gelesen: dict[tuple[str, int], Counter[tuple[str, str]]] = {}
    orte = {pfad: _ort(wurzel, pfad) for pfad in {e.quelldatei for e in elemente}}
    for e in elemente:
        art, name, _ = e.kennung.split("~")
        gelesen.setdefault((orte[e.quelldatei], e.quellzeile), Counter())[art, name] += 1

    def ist_gelesen(verweis: GemeinterVerweis, hier: Counter[tuple[str, str]]) -> bool:
        """Jeder Beleg im Bericht steht für einen Verweis. Bei der Kurzform vergibt OpenFastTrace den Namen selbst, aus dem
        Kurznamen und einer Prüfsumme."""
        kurzform = re.compile(rf"{re.escape(verweis.ziele[0])}(?:-\d+)?")
        for art, name in hier:
            if art == verweis.art and hier[art, name] and (name == verweis.name if verweis.name else kurzform.fullmatch(name)):
                hier[art, name] -= 1
                return True
        return False

    befunde: list[kennungen.Befund] = []
    for datei in _dateien(wurzel, quellen):
        eigene = _liest_nachweis(datei, zusaetzlich)
        if datei.suffix.lower() in DOKUMENTATION and not eigene:
            continue
        with datei.open("rb") as offen:
            anfang = offen.read(8192)
            if b"\0" in anfang:  # keine Textdatei, etwa ein übersetztes Programm
                continue
            text = (anfang + offen.read()).decode("utf-8", errors="replace")
        if not _BEGINN.search(text) and "::" not in text:
            continue
        ort, zeilen = _ort(wurzel, datei), _zeilen(text)
        for nummer, (zeile, naechste) in enumerate(zip(zeilen, [*zeilen[1:], ""]), start=1):
            texte: dict[int, str] = {}  # Stelle in der Zeile → Befund
            for fund in VERWEIS_MIT_DOPPELPUNKTEN.finditer(zeile):
                texte[fund.start()] = (
                    f"Verweis „{fund[1]}“ wird nicht gelesen, „::“ ist darin nicht erlaubt. Mit Punkten schreiben: "
                    f"{junit.als_verweis(fund[1])}"
                )
            hier = gelesen.get((ort, nummer), Counter())
            # Richtig geschriebene zuerst: Ein falscher mit demselben Testnamen daneben gilt sonst als gelesen.
            gemeint = gemeinte_verweise(zeile, naechste, gueltige)
            for stelle, verweis in sorted(gemeint.items(), key=lambda g: not g[1].richtig):
                if stelle in texte or (verweis.richtig if eigene else ist_gelesen(verweis, hier)):
                    continue
                texte[stelle] = f"Verweis „{verweis.text}“ wird nicht gelesen" + (
                    _ungelesener_typ(datei) if verweis.richtig else f". Richtig: {verweis.schreibweise(gueltige)}"
                )
            befunde += [kennungen.Befund(datei.relative_to(wurzel), nummer, texte[stelle]) for stelle in sorted(texte)]
    return befunde


def _ungelesener_typ(datei: Path) -> str:
    typ = datei.suffix or datei.name
    weg = (
        f'In nachweis.toml unter [trace] weitere_dateitypen = ["{typ}"] ergänzen'
        if datei.suffix or not typ.startswith(".") else "In eine Datei setzen, die gelesen wird"
    )
    return f", weil „{typ}“ kein bekannter Dateityp ist. {weg}"


# [impl->req~KET-0009~1]
# [impl->req~KET-0016~1]
def weitere_verweise(
    wurzel: Path, quellen: list[str], zusaetzlich: tuple[str, ...] = ()
) -> list[manuell.Verweiszeile]:
    """Verweise aus Dateien, die OpenFastTrace nicht liest, als Zeilen für die erzeugte Verweisdatei.

    Kurzformen bekommen Pfad und Zeile als Namen (``impl~firmware-start.s-12~1``), damit der Bericht
    von OpenFastTrace die Fundstelle zeigt, und je Ziel eine Zeile. Langformen bleiben mit allen Zielen
    in einer Zeile: Zweimal derselbe Testname wäre ein Duplikat.
    """
    zeilen: list[manuell.Verweiszeile] = []
    for datei in _dateien(wurzel, quellen):
        if not _liest_nachweis(datei, zusaetzlich):
            continue
        relativ = datei.relative_to(wurzel)
        for nummer, zeile in enumerate(_zeilen(datei.read_text(encoding="utf-8", errors="replace")), start=1):
            stelle = 0
            for art, name, revision, liste in VERWEIS.findall(zeile):
                ziele = re.split(rf"{_LEER},{_LEER}", liste)
                for ziel in [", ".join(ziele)] if name else ziele:
                    stelle += 1
                    kurz = manuell.gueltiger_name(f"{relativ.as_posix()}-{nummer}" + (f"-{stelle}" if stelle > 1 else ""))
                    zeilen.append(manuell.Verweiszeile(f"# [{art}~{name or kurz}~{revision or 1}->{ziel}]", relativ, nummer))
    return zeilen


class Quellen(list[str]):
    """Quellen für OpenFastTrace. Mit Teilanforderungen oder Änderungsgründen steht statt der Spezifikationen eine
    Kopie darin (``kopie``); ``im_projekt`` führt einen Pfad darin auf die Spezifikation im Projekt zurück und
    ``fundstelle`` eine Zeile der erzeugten Verweisdatei auf die Stelle, von der sie stammt (``herkunft``)."""

    def __init__(
        self, pfade: Iterable[str], kopie: Path | None, spezifikationen: str, verweisordner: Path | None = None,
        herkunft: Iterable[tuple[str, int]] = (),
    ):
        super().__init__(pfade)
        # Der Name des temporären Ordners ist eindeutig. Der Weg dorthin nicht: OpenFastTrace kann ihn anders
        # schreiben (Verknüpfung, Umlaut im Benutzernamen), deshalb zählt nur, was nach diesem Namen kommt.
        self._marke = f"{kopie.parent.name}/{kopie.name}/" if kopie is not None else None
        self._spezifikationen = spezifikationen.replace("\\", "/").rstrip("/")
        self._verweise = f"{verweisordner.parent.name}/{verweisordner.name}/" if verweisordner is not None else None
        self._herkunft = tuple(herkunft)

    def im_projekt(self, pfad: str) -> str:
        if self._marke is None:
            return pfad
        _, marke, rest = pfad.replace("\\", "/").partition(self._marke)
        return f"{self._spezifikationen}/{rest}" if marke else pfad

    # [impl->req~KET-0018~1]
    def fundstelle(self, pfad: str, zeile: int) -> tuple[str, int]:
        if self._verweise is not None and self._verweise in pfad.replace("\\", "/"):
            return self._herkunft[zeile - 2]  # Die erste Zeile der Datei sagt, woher sie kommt.
        return self.im_projekt(pfad), zeile


# [impl->req~TEI-0005~1]
# [impl->req~ABN-0014~1]
def _kopiere_spezifikationen(ordner: Path, kopie: Path, anforderungen: list[kennungen.Anforderung]) -> None:
    """Die Spezifikationen mit ``Covers:`` statt ``Teil von:`` – so versteht OpenFastTrace die Teilanforderung als
    Abdeckung ihrer Oberanforderung – und mit leeren Zeilen statt eines Änderungsgrunds: Eine Kennung darin hielte es
    am Zeilenanfang für eine eigene Anforderung. Jede Zeile bleibt an ihrer Stelle, die Zeilennummern stimmen weiter."""
    shutil.copytree(ordner, kopie)
    ersetzen: dict[Path, dict[int, str]] = {}
    for a in anforderungen:
        if a.teil_von and a.zeilen_teil_von:
            ersetzen.setdefault(a.datei, {})[a.zeilen_teil_von[0]] = f"Covers: `{a.teil_von}`"
        for nummer in (n for feld in a.zeilen_grund for n in feld):
            ersetzen.setdefault(a.datei, {})[nummer] = ""
    for datei, neu in ersetzen.items():
        ziel = kopie / datei.resolve().relative_to(ordner)
        zeilen = ziel.read_bytes().decode("utf-8").splitlines(keepends=True)
        for nummer, text in neu.items():
            alt = zeilen[nummer - 1]
            zeilen[nummer - 1] = text + alt[len(alt.rstrip("\r\n")):]
        ziel.write_bytes("".join(zeilen).encode("utf-8"))


def _mit_kopie(wurzel: Path, quellen: Iterable[str], ordner: Path, kopie: Path) -> list[str]:
    """Die Quellen mit der Kopie statt des Ordners der Spezifikationen; eine Quelle, die ihn enthält, wird durch
    ihren übrigen Inhalt ersetzt."""
    ergebnis: list[str] = []
    for quelle in quellen:
        pfad = (wurzel / quelle).resolve()
        if pfad == ordner or ordner in pfad.parents:
            ergebnis.append(str(kopie / pfad.relative_to(ordner)))
        elif pfad in ordner.parents:
            ergebnis += _mit_kopie(wurzel, [(Path(quelle) / k.name).as_posix() for k in sorted(pfad.iterdir())], ordner, kopie)
        else:
            ergebnis.append(quelle)
    return ergebnis


def lies_elemente(oft_lauf: OftLauf, quellen: Quellen) -> list[oft.Element]:
    """Was OpenFastTrace aus den Quellen liest, mit Fundstellen im Projekt."""
    elemente = oft.lies_aspec(oft_lauf(["trace", "-o", "aspec", *quellen]).stdout)
    orte = [quellen.fundstelle(e.quelldatei, e.quellzeile) for e in elemente]
    return [replace(e, quelldatei=pfad, quellzeile=zeile) for e, (pfad, zeile) in zip(elemente, orte)]


# [impl->req~TEI-0005~1]
@contextmanager
def trace_quellen(
    wurzel: Path, konfig: Konfiguration, anforderungen: list[kennungen.Anforderung], nachweise: list[manuell.ManuellerNachweis]
) -> Iterator[Quellen]:
    """Quellen für OpenFastTrace: die konfigurierten plus eine erzeugte Datei mit den Verweisen aus manuellen
    Nachweisen und aus Dateitypen, die OpenFastTrace selbst nicht liest. Mit Teilanforderungen oder Änderungsgründen
    steht statt der Spezifikationen eine temporäre Kopie darin; das Arbeitsverzeichnis bleibt unberührt."""
    quellen = vorhandene_quellen(wurzel, konfig)
    zeilen = manuell.verweise(nachweise, kennungen.erwartete_kennungen(anforderungen), wurzel / konfig.nachweise)
    zeilen += weitere_verweise(wurzel, quellen, konfig.weitere_dateitypen)
    with tempfile.TemporaryDirectory(prefix="nachweis-trace-") as temporaer:
        verweisordner = Path(temporaer) / "verweise"
        kopie = None
        if any(a.teil_von or a.zeilen_grund for a in anforderungen):
            kopie = Path(temporaer) / "spezifikationen"
            ordner = (wurzel / konfig.spezifikationen).resolve()
            _kopiere_spezifikationen(ordner, kopie, anforderungen)
            quellen = _mit_kopie(wurzel, quellen, ordner, kopie)
        if zeilen:
            verweisordner.mkdir()
            (verweisordner / "manuell.py").write_text(
                "# Von python -m nachweis erzeugt: Verweise aus manuellen Nachweisen und weiteren Dateitypen.\n"
                + "\n".join(zeilen)
                + "\n",
                encoding="utf-8",
            )
            quellen = [*quellen, str(verweisordner)]
        herkunft = [((wurzel / z.datei).relative_to(wurzel).as_posix(), z.zeile) for z in zeilen]
        yield Quellen(quellen, kopie, konfig.spezifikationen, verweisordner, herkunft)


NUR_AUSGENOMMENE_TEILE = "nur ausgenommene Teile offen"


# [impl->req~KET-0006~3]
# [impl->req~TEI-0006~1]
def ausnahmen(
    anforderungen: list[kennungen.Anforderung], elemente: list[oft.Element], nachweise: list[manuell.ManuellerNachweis]
) -> list[tuple[str, str]]:
    """(Kennung, Ergebnis) der Anforderungen, deren fehlende Abdeckung kein Fehler ist: ``SHOULD``
    begründet nicht umgesetzt, ``MAY`` ohne Umsetzung und eine Oberanforderung, der nur ausgenommene Teile fehlen –
    OpenFastTrace zählt sie als eigenen Mangel. Ein Verweis auf eine falsche Revision hebt die Ausnahme auf."""
    nach_kennung = {e.kennung: e for e in elemente}
    eindeutige = {a.kennungen[0]: a for a in anforderungen if len(a.kennungen) == 1}
    arten: dict[str, str | None] = {}

    def aktuelle(kennung: str) -> list[manuell.ManuellerNachweis]:
        return manuell.juengste([n for n in nachweise if n.kennung == kennung])[0]

    def teile(element: oft.Element) -> list[str]:
        return [ab.kennung for ab in element.abdeckungen if ab.kennung in eindeutige]

    def umgesetzt(kennung: str, gesehen: frozenset[str] = frozenset()) -> bool:
        """Selbst umgesetzt oder über einen Teil; ein Kreis endet, statt endlos zu laufen."""
        if kennung in gesehen:
            return False
        element = nach_kennung.get(kennung)
        if matrix.ist_umgesetzt(element, aktuelle(kennung)):
            return True
        return element is not None and any(umgesetzt(k, gesehen | {kennung}) for k in teile(element))

    def art(kennung: str) -> str | None:
        if kennung not in arten:
            arten[kennung] = None  # gilt, solange gerechnet wird: In einem Kreis ist nichts ausgenommen.
            arten[kennung] = _art(kennung)
        return arten[kennung]

    def _art(kennung: str) -> str | None:
        element = nach_kennung.get(kennung)
        if element is None or element.abgedeckt or any(not ab.passende_revision for ab in element.abdeckungen):
            return None
        ausgenommen = {k for k in teile(element) if art(k)}
        offen = [ab.kennung for ab in element.abdeckungen if not ab.abgedeckt]
        if any(k not in ausgenommen for k in offen):
            return None
        begruendet = any(n.urteil == manuell.NICHT_UMSETZBAR for n in aktuelle(kennung))
        eigene = matrix.ausnahme(eindeutige[kennung].stufe, umgesetzt(kennung), begruendet)
        if eigene:
            return eigene
        return NUR_AUSGENOMMENE_TEILE if offen and not element.fehlende_arten else None

    return [(k, a) for k in eindeutige for a in [art(k)] if a]


# [impl->req~TEI-0005~1]
def luecken_der_oberanforderungen(
    anforderungen: list[kennungen.Anforderung], elemente: list[oft.Element], ausgenommen: set[str]
) -> list[kennungen.Befund]:
    """Je Oberanforderung mit Lücke die Stelle im Projekt und was fehlt: eigene Nachweisarten und offene Teile."""
    nach_kennung = {e.kennung: e for e in elemente}
    dateien = {k: a.datei for a in anforderungen for k in a.kennungen}
    befunde: list[kennungen.Befund] = []
    for ober in dict.fromkeys(a.teil_von for a in anforderungen if a.teil_von):
        element = nach_kennung.get(ober)
        if element is None or element.abgedeckt or ober in ausgenommen or ober not in dateien:
            continue
        fehlt = [f"Nachweisart {art}" for art in element.fehlende_arten]
        for ab in element.abdeckungen:
            if ab.kennung in dateien and not ab.abgedeckt and ab.kennung not in ausgenommen:
                arten = nach_kennung[ab.kennung].fehlende_arten if ab.kennung in nach_kennung else ()
                fehlt.append(f"Teil {ab.name}" + (f" (ohne {', '.join(arten)})" if arten else ""))
        befunde.append(kennungen.Befund(
            dateien[ober], element.quellzeile,
            f"Oberanforderung {kennungen.kurzname(ober)} ist nicht vollständig belegt"
            + (f"; offen: {', '.join(fehlt)}" if fehlt else ""),
        ))
    return befunde


# [impl->req~KET-0017~1]
def offene_anforderungen(
    anforderungen: list[kennungen.Anforderung], elemente: list[oft.Element], ausgenommen: set[str]
) -> Offen:
    """Die Anforderungen ohne vollständigen Beleg, außer den ausgenommenen. Eine nicht eingelesene ist ein Fehler, nicht
    offen."""
    nach_kennung = {e.kennung: e for e in elemente}
    obere = {a.teil_von for a in anforderungen}
    gruppen: dict[str, list[str]] = {}
    for kennung in dict.fromkeys(k for a in anforderungen for k in a.kennungen):
        element = nach_kennung.get(kennung)
        if element is None or element.abgedeckt or kennung in ausgenommen or kennung in obere:
            continue
        fehlt = sorted(element.fehlende_arten, key=lambda art: (*element.needs, art).index(art))  # wie in der Needs-Zeile
        was = f"ohne {', '.join(fehlt)}" if fehlt else "mit unvollständigem Beleg"
        gruppen.setdefault(was, []).append(kennungen.kurzname(kennung))
    return Offen(
        tuple((was, tuple(namen)) for was, namen in gruppen.items()),
        tuple(luecken_der_oberanforderungen(anforderungen, elemente, ausgenommen)),
    )


def kunden_der_liste(dokument: kundendokument.Kundendokument | None, konfig: Konfiguration) -> set[str] | None:
    """Die Kennungen des Kundendokuments für die Bezüge von Klärungsliste und Glossar: ohne Abschnitt keine, mit fehlerhafter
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


# [impl->req~GLO-0002~1]
def pruefe_glossar(
    wurzel: Path, konfig: Konfiguration, anforderungen: list[kennungen.Anforderung], kunden: set[str] | None
) -> tuple[glossar.Glossar | None, list[kennungen.Befund]]:
    """Das Glossar mit allen Befunden; ohne Abschnitt [glossar] (None, [])."""
    if konfig.glossar is None:
        return None, []
    return glossar.lies_und_pruefe(konfig.glossar, wurzel, wurzel / KONFIGDATEI, anforderungen, kunden)


HOECHSTENS_GENANNT = 10


# [impl->req~ABN-0018~1]
def hinweis_ohne_grund(
    git: stand.GitLauf, freigaben_: list[freigaben.Freigabe], anforderungen: list[kennungen.Anforderung]
) -> str | None:
    """Welche Anforderungen das nächste Freigabedokument mit „kein Grund angegeben“ zeigte. Verglichen wird wie dort
    mit der jüngsten Baseline mit gültigem Freigabedatensatz; ohne eine solche gibt es nichts zu sagen."""
    baseline = next(iter(freigaben.gueltige(freigaben.baselines(git), freigaben_)), None)
    if baseline is None:
        return None
    try:
        a = aenderungen.vergleiche(staende.lies_stand(git, baseline.name), anforderungen, baseline.name, "")
    except staende.StandFehler as fehler:
        return f"Änderungsgründe nicht geprüft: {fehler}"
    ohne = sorted(kennungen.kurzname(x.kennung) for x in (*a.geaendert, *a.text_geaendert) if x.ohne_grund)
    if not ohne:
        return None
    genannt = ", ".join(ohne[:HOECHSTENS_GENANNT])
    weitere = f" und {len(ohne) - HOECHSTENS_GENANNT} weitere" if len(ohne) > HOECHSTENS_GENANNT else ""
    return (
        f"{kennungen.anzahl_text(len(ohne))} seit {baseline.name} geändert, ohne neuen Änderungsgrund: {genannt}{weitere} – "
        "das Freigabedokument zeigt dort „kein Grund angegeben“"
    )


def pruefe_projekt(
    wurzel: Path, oft_lauf: OftLauf, git: stand.GitLauf | None = None, heute: dt.date | None = None
) -> Ergebnis:
    konfig = lies_konfiguration(wurzel)
    git = git or stand.git_lauf(wurzel)
    # Keine Baseline ohne belegte Freigabe (docs/konventionen.md Abschnitt 7).
    freigaben_ = freigaben.lies(wurzel / konfig.freigaben)
    befunde = freigaben.pruefe(freigaben.baselines(git), freigaben_)

    anforderungen = kennungen.sammle(wurzel / konfig.spezifikationen)
    # [impl->req~EIN-0011~2]
    ergebnis = Ergebnis(len(anforderungen), befunde, hinweise=grundausstattung.veraltete_anweisungen(wurzel, konfig.pfade))
    ergebnis.fehler += [str(b) for b in kennungen.pruefe(anforderungen)]
    # [impl->req~KET-0014~1]
    ergebnis.fehler += [str(b) for b in bilder.pruefe(anforderungen, wurzel, git)]
    if konfig.legende is not None:  # Kürzel sind freiwillig: ohne Legende keine Prüfung des Formats
        ergebnis.fehler += [str(b) for b in kuerzel.pruefe_legende(konfig.legende, wurzel / KONFIGDATEI)]
        ergebnis.fehler += [str(b) for b in kuerzel.pruefe_kurznamen(anforderungen, konfig.legende)]
    ohne_grund = hinweis_ohne_grund(git, freigaben_, bilder.im_arbeitsverzeichnis(anforderungen, wurzel, git))
    if ohne_grund:
        ergebnis.hinweise.append(ohne_grund)
    # [impl->req~KUN-0002~1]
    # [impl->req~KUN-0003~1]
    dokument = None
    if konfig.kundendokument is not None:  # ohne Abschnitt kein Abgleich, nur die Zeilen selbst (kennungen)
        dokument, befunde = kundendokument.lies(konfig.kundendokument, wurzel, wurzel / KONFIGDATEI)
        ergebnis.fehler += [str(b) for b in befunde]
        if dokument is not None:
            befunde, offen = kundendokument.abgleich(dokument, anforderungen)
            ergebnis.fehler += [str(b) for b in befunde]
            if offen:
                ergebnis.hinweise.append(kundendokument.hinweis(dokument, offen))
    kunden = kunden_der_liste(dokument, konfig)
    befunde_, hinweise_ = pruefe_klaerungen(
        wurzel, konfig, anforderungen, kunden, git, freigaben_, heute or dt.date.today()
    )
    ergebnis.fehler += befunde_
    ergebnis.hinweise += hinweise_
    ergebnis.fehler += [str(b) for b in pruefe_glossar(wurzel, konfig, anforderungen, kunden)[1]]
    # [impl->req~PRZ-0009~2]
    ergebnis.fehler += [str(b) for b in gestaltung.pruefe(konfig.gestaltung, wurzel, wurzel / KONFIGDATEI)]
    ergebnis.hinweise += gestaltung.hinweise(konfig.gestaltung)
    nachweise = manuell.lies(wurzel / konfig.nachweise)

    with trace_quellen(wurzel, konfig, anforderungen, nachweise) as quellen:
        elemente = lies_elemente(oft_lauf, quellen)
        ergebnis.fehler += [str(b) for b in ungelesene_verweise(
            wurzel, vorhandene_quellen(wurzel, konfig), anforderungen, elemente, konfig.weitere_dateitypen
        )]
        ergebnis.fehler += vergleiche_eingelesen(
            kennungen.erwartete_kennungen(anforderungen), elemente, konfig.spezifikationen
        )
        ergebnis.ausnahmen = ausnahmen(anforderungen, elemente, nachweise)

        klartext = oft_lauf(["trace", "-c", "BLACK_AND_WHITE", "-v", "FAILURE_DETAILS", *quellen])
        gezaehlt, ergebnis.oft_bericht = bewerte_trace(klartext)
        fehler, zugeordnet = fehlerhafte_verweise(elemente, anforderungen, konfig.spezifikationen)
        ergebnis.fehler += fehler + gegenprobe(gezaehlt, zugeordnet)
        ergebnis.offen = offene_anforderungen(anforderungen, elemente, {k for k, _ in ergebnis.ausnahmen})
    return ergebnis
