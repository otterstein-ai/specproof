"""Mutationsvermerk: Bemerken die Tests einer Anforderung, wenn man ihren Code kaputt macht?

Liest die Ergebnisse von Mutationswerkzeugen, ordnet jeden Mutanten dem Code einer Anforderung zu und schreibt
einen Vermerk ohne mutierten Code (Vorgabe ``nachweise/mutation.json``). Die Werkzeuge startet das Projekt selbst.

Eingaben:
- Berichte im offenen Format ``mutation-testing-report-schema`` (Schemaversion 1.x), wie StrykerJS und Mull sie
  schreiben;
- der Arbeitsordner von mutmut 3.10 (``mutants/``). mutmut kennt das offene Format nicht; seine Ergebnisdateien
  sind keine dokumentierte Schnittstelle, deshalb gilt der Leser nur für den Aufbau von 3.10.

Zum Code einer Anforderung gehört je Umsetzungsverweis der Block, der in der Zeile des Verweises oder danach
beginnt (``umfang``). Erkannt ist ein Mutant, wenn ein Test der Anforderung ihn erkennt. Welche Tests das sind,
sagt nur ein Bericht, der zu jedem Mutanten alle erkennenden Tests nennt (StrykerJS mit ``disableBail``); sonst
zählt die gesamte Testsuite, und der Vermerk sagt das.

Der Vermerk gilt, solange Revision, Verweise und Inhalt der Stellen gleich sind. Verglichen werden Prüfsummen über
den Inhalt, nicht Zeilen: Verschobener Code bleibt gültig. Die Namen, die OpenFastTrace kurzen Verweisen gibt,
hängen an der Zeile und taugen dafür nicht (Probe vom 06.12.2026).
"""

from __future__ import annotations

import ast
import difflib
import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from . import junit, kennungen, oft
from .matrix import AUTOMATISCH

# Status aus dem offenen Format
KILLED = "Killed"
SURVIVED = "Survived"
NO_COVERAGE = "NoCoverage"
TIMEOUT = "Timeout"
COMPILE_ERROR = "CompileError"
RUNTIME_ERROR = "RuntimeError"
IGNORED = "Ignored"
PENDING = "Pending"
GUELTIG = (KILLED, SURVIVED, NO_COVERAGE, TIMEOUT)
STATUS = (*GUELTIG, COMPILE_ERROR, RUNTIME_ERROR, IGNORED, PENDING)

# Gründe, warum ein gültiger Mutant bei einer Anforderung nicht erkannt ist
UEBERLEBT = "überlebt"
UNERREICHT = "von keinem Test erreicht"
FREMD = "nur von anderen Tests erkannt"

TESTS_DER_ANFORDERUNG = "Tests der Anforderung"
TESTSUITE = "gesamte Testsuite"

BESCHREIBUNG_MAX = 120
# Die Matrix zeigt je Anforderung nur einen Auszug der nicht erkannten Mutanten; vollständig sind sie im Vermerk.
MATRIX_HOECHSTENS = 5
_RANG = {UNERREICHT: 0, UEBERLEBT: 1, FREMD: 2}
VERMERK_FORMAT = 1
MUTMUT_VERSION = "3.10"
PYTHON = {".py"}
KLAMMERSPRACHEN = {".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".hxx"}
SKRIPTSPRACHEN = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx"}
# Ordner, die bei der Suche nach einer Datei im Repository nicht zählen
UEBERSPRINGEN = {".git", ".cache", ".venv", "venv", "node_modules", "__pycache__", ".stryker-tmp", "mutants"}

# mutmut 3.10, stats.py: Exit-Code des Testlaufs je Mutant → Status
_MUTMUT_STATUS = {1: KILLED, 3: KILLED, 0: SURVIVED, 5: NO_COVERAGE, 33: NO_COVERAGE, 34: IGNORED, 37: COMPILE_ERROR}
_MUTMUT_TIMEOUT = {24, 36, 255}
_LAUFWERK = re.compile(r"^[A-Za-z]:/")


class MutationFehler(ValueError):
    """Ein Mutationsbericht ist nicht brauchbar oder nicht eindeutig zuzuordnen."""


Test = tuple[str, str]  # (Gruppe, Name) nach den Regeln der Testzuordnung


@dataclass(frozen=True)
class Mutant:
    datei: str  # relativ zum Projekt, mit /
    zeile: int
    beschreibung: str
    status: str
    erkannt_von: tuple[Test, ...] | None = None  # None: Der Bericht nennt die erkennenden Tests nicht vollständig.
    erreicht_von: tuple[Test, ...] | None = None


@dataclass
class Bericht:
    quelle: str
    werkzeug: str
    testgenau: bool
    untersucht: set[str] = field(default_factory=set)
    mutanten: list[Mutant] = field(default_factory=list)
    verworfen: list[str] = field(default_factory=list)
    tests: junit.Testergebnisse = field(default_factory=junit.Testergebnisse)


@dataclass(frozen=True)
class Stelle:
    """Ein Umsetzungs- oder Testverweis im Code."""

    art: str
    name: str
    datei: str
    zeile: int


# --- Pfade ---------------------------------------------------------------------------------------------------


class Dateien:
    """Die Dateien des Projekts, für die Zuordnung von Pfaden aus anderen Umgebungen (einmal gelesen)."""

    def __init__(self, wurzel: Path):
        self.wurzel = wurzel
        self._liste: list[str] | None = None

    def liste(self) -> list[str]:
        if self._liste is None:
            self._liste = sorted(
                p.relative_to(self.wurzel).as_posix()
                for p in self.wurzel.rglob("*")
                if p.is_file() and not any(t in UEBERSPRINGEN for t in p.relative_to(self.wurzel).parts[:-1])
            )
        return self._liste


def _absolut(pfad: str) -> bool:
    return pfad.startswith("/") or bool(_LAUFWERK.match(pfad))


# [impl->req~MUT-0004~1]
def ordne_pfad(pfad: str, dateien: Dateien, wurzel_im_bericht: str = "") -> str:
    """Pfad aus einem Bericht → Pfad relativ zum Projekt. Liegt er nicht unter dem Projektordner, zählt die Datei,
    deren Pfad mit dem längsten Endstück übereinstimmt."""
    wurzel = dateien.wurzel
    pfad = pfad.replace("\\", "/")
    basis = wurzel_im_bericht.replace("\\", "/").rstrip("/")
    voll = pfad if _absolut(pfad) or not basis else f"{basis}/{pfad}"
    if _absolut(voll):
        try:
            relativ = Path(voll).resolve().relative_to(wurzel.resolve()).as_posix()
            if (wurzel / relativ).is_file():
                return relativ
        except (ValueError, OSError):
            pass
    elif (wurzel / voll).is_file():
        return PurePosixPath(voll).as_posix()
    teile = [t for t in voll.split("/") if t]
    for laenge in range(len(teile), 0, -1):
        endstueck = "/".join(teile[-laenge:])
        treffer = [d for d in dateien.liste() if d == endstueck or d.endswith("/" + endstueck)]
        if len(treffer) == 1:
            return treffer[0]
        if treffer:
            raise MutationFehler(f"Pfad {pfad} ist nicht eindeutig: {', '.join(treffer)}")
    raise MutationFehler(f"Pfad {pfad} passt zu keiner Datei im Repository")


def _einheitlich(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _lies_text(datei: Path) -> str:
    return datei.read_text(encoding="utf-8", errors="replace")  # read_text vereinheitlicht die Zeilenenden


# --- Berichte im offenen Format --------------------------------------------------------------------------------


def _kurz(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= BESCHREIBUNG_MAX else text[: BESCHREIBUNG_MAX - 1] + "…"


def _objekt(wert: object) -> dict:
    """Der Wert, wenn er ein JSON-Objekt ist, sonst ein leeres."""
    return wert if isinstance(wert, dict) else {}


# [impl->req~MUT-0001~1]
# [impl->req~MUT-0002~1]
# [impl->req~MUT-0005~1]
# [impl->req~MUT-0011~1]
def lies_bericht(datei: Path, dateien: Dateien) -> Bericht:
    try:
        daten = json.loads(datei.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as fehler:
        raise MutationFehler(f"{datei}: Bericht nicht lesbar: {fehler}") from None
    if not isinstance(_objekt(daten).get("files"), dict):
        raise MutationFehler(f"{datei}: kein Bericht im Format mutation-testing-report-schema (files fehlt)")
    version = str(daten.get("schemaVersion", ""))
    if version.split(".")[0] != "1":
        raise MutationFehler(f"{datei}: Schemaversion {version or '(keine)'} – unterstützt ist Hauptversion 1")
    rahmen = _objekt(daten.get("framework"))
    werkzeug = " ".join(str(rahmen.get(k, "")) for k in ("name", "version")).strip() or "unbekanntes Werkzeug"
    einstellungen = _objekt(daten.get("config"))
    testdateien = daten.get("testFiles") if isinstance(daten.get("testFiles"), dict) else None
    testgenau = testdateien is not None and einstellungen.get("disableBail") is True
    wurzel_im_bericht = str(daten.get("projectRoot") or "")

    tests: dict[str, Test] = {}
    faelle: list[junit.TestErgebnis] = []
    for pfad, inhalt in (testdateien or {}).items():
        genannt = _objekt(inhalt).get("tests")
        for t in genannt if isinstance(genannt, list) else []:
            if not isinstance(t, dict):
                continue
            fall = junit.TestErgebnis(
                name=junit.basisname(str(t.get("name", ""))), status=junit.BESTANDEN, datum="",
                gruppe=junit.basisgruppe(pfad.replace("\\", "/")),
            )
            tests[str(t.get("id"))] = (fall.gruppe, fall.name)
            faelle.append(fall)

    bericht = Bericht(str(datei), werkzeug, testgenau, tests=junit.Testergebnisse(faelle))
    for pfad, eintrag in daten["files"].items():
        mutanten = eintrag.get("mutants", []) if isinstance(eintrag, dict) else None
        if not isinstance(mutanten, list):
            raise MutationFehler(f"{datei}: Bericht nicht lesbar: Der Eintrag zu {pfad} hat nicht den erwarteten Aufbau")
        for m in mutanten:
            kennung = _objekt(m).get("id", "?")
            start = _objekt(_objekt(_objekt(m).get("location")).get("start"))
            if not isinstance(start.get("line"), int) or not m.get("status"):
                raise MutationFehler(f"{datei}: Mutant {kennung} in {pfad}: Ort oder Status fehlt")
            if m["status"] == PENDING:
                raise MutationFehler(f"{datei}: Mutant {kennung} in {pfad} hat den Status Pending – der Lauf ist unvollständig")
            if m["status"] not in STATUS:
                raise MutationFehler(f"{datei}: Mutant {kennung} in {pfad}: unbekannter Status {m['status']}")
        relativ = ordne_pfad(pfad, dateien, wurzel_im_bericht)
        quelltext = eintrag.get("source")
        if isinstance(quelltext, str) and _einheitlich(quelltext) != _lies_text(dateien.wurzel / relativ):
            bericht.verworfen.append(relativ)
            continue
        bericht.untersucht.add(relativ)
        for m in mutanten:
            art, ersetzung = str(m.get("mutatorName", "")), m.get("replacement")
            beschreibung = f"{art}: {ersetzung}" if isinstance(ersetzung, str) and ersetzung else art

            def aufgeloest(schluessel: str) -> tuple[Test, ...] | None:
                if not testgenau or not isinstance(m.get(schluessel, []), list):
                    return None
                return tuple(tests[str(i)] for i in m.get(schluessel, []) if str(i) in tests)

            bericht.mutanten.append(
                Mutant(relativ, m["location"]["start"]["line"], _kurz(beschreibung), m["status"],
                       aufgeloest("killedBy"), aufgeloest("coveredBy"))
            )
    return bericht


# --- mutmut ------------------------------------------------------------------------------------------------------


def _mutmut_fehler(ordner: Path, was: str) -> MutationFehler:
    return MutationFehler(f"{ordner}: {was} – unterstützt ist der Aufbau von mutmut {MUTMUT_VERSION}")


def _json(datei: Path, ordner: Path) -> dict:
    try:
        daten = json.loads(datei.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as fehler:
        raise _mutmut_fehler(ordner, f"{datei.name} nicht lesbar ({fehler})") from None
    if not isinstance(daten, dict):
        raise _mutmut_fehler(ordner, f"{datei.name} hat einen unbekannten Aufbau")
    return daten


def _mutmut_status(code: object) -> str:
    if code is None:
        return PENDING
    if not isinstance(code, int):
        return RUNTIME_ERROR
    if code in _MUTMUT_TIMEOUT:
        return TIMEOUT
    return _MUTMUT_STATUS.get(code, RUNTIME_ERROR)  # Absturz (-9, -11) und „suspicious“ zählen nicht


def _aenderung(zeilen: list[str], spannen: dict, name: str) -> str:
    """Erste geänderte Zeile der Mutante gegenüber dem Original, beide aus der mutierten Kopie."""
    original = name.rpartition("__mutmut_")[0] + "__mutmut_orig"
    if name not in spannen or original not in spannen:
        return "Änderung unbekannt"
    alt = [z.replace(original, name) for z in zeilen[spannen[original][0] - 1 : spannen[original][1]]]
    neu = zeilen[spannen[name][0] - 1 : spannen[name][1]]
    for op, a1, a2, n1, n2 in difflib.SequenceMatcher(a=alt, b=neu, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        vorher = alt[a1].strip() if a2 > a1 else ""
        nachher = neu[n1].strip() if n2 > n1 else "(entfernt)"
        return f"{vorher} → {nachher}" if vorher else f"eingefügt: {nachher}"
    return "Änderung unbekannt"


# [impl->req~MUT-0003~1]
# [impl->req~MUT-0011~1]
def lies_mutmut(ordner: Path, wurzel: Path) -> Bericht:
    """Liest ``mutants/`` von mutmut 3.10. Die Pfade darin spiegeln den Ordner, in dem mutmut lief (``ordner.parent``)."""
    statistik = ordner / "mutmut-stats.json"
    metas = sorted(ordner.rglob("*.py.meta"))
    if not statistik.is_file() or not metas:
        raise _mutmut_fehler(ordner, "keine Ergebnisse gefunden (erwartet mutmut-stats.json und *.py.meta)")
    if not isinstance(_json(statistik, ordner).get("tests_by_mangled_function_name"), dict):
        raise _mutmut_fehler(ordner, "mutmut-stats.json ohne tests_by_mangled_function_name")
    bericht = Bericht(str(ordner), "mutmut", testgenau=False)
    for meta in metas:
        daten = _json(meta, ordner)
        codes, orte = daten.get("exit_code_by_key"), daten.get("source_span_by_key")
        if not isinstance(codes, dict) or not isinstance(orte, dict):
            raise _mutmut_fehler(ordner, f"{meta.name} ohne exit_code_by_key oder source_span_by_key")
        spannen_datei = meta.with_name(meta.name[: -len(".meta")] + ".spans")
        spannen = _json(spannen_datei, ordner) if spannen_datei.is_file() else {}
        if spannen and (spannen.get("version") != 1 or not isinstance(spannen.get("spans"), dict)):
            raise _mutmut_fehler(ordner, f"{spannen_datei.name} mit unbekanntem Aufbau")
        mutiert = meta.with_name(meta.name[: -len(".meta")])
        zeilen = _lies_text(mutiert).split("\n") if mutiert.is_file() else []
        original = (ordner.parent / mutiert.relative_to(ordner)).resolve()
        try:
            relativ = original.relative_to(wurzel.resolve()).as_posix()
        except ValueError:
            raise _mutmut_fehler(ordner, f"{original} liegt nicht im Projekt") from None
        if not original.is_file():
            bericht.verworfen.append(relativ)
            continue
        bericht.untersucht.add(relativ)
        for schluessel in sorted(orte):
            ort = orte[schluessel]
            if not (isinstance(ort, list) and ort and isinstance(ort[0], int)):
                raise _mutmut_fehler(ordner, f"{meta.name}: Ort von {schluessel} unbekannt")
            status = _mutmut_status(codes.get(schluessel))
            if status == PENDING:
                raise MutationFehler(f"{ordner}: Mutant {schluessel} in {relativ} ist nicht geprüft – der Lauf ist unvollständig")
            name = schluessel.rpartition(".")[2]
            beschreibung = _aenderung(zeilen, spannen.get("spans", {}), name)
            bericht.mutanten.append(Mutant(relativ, ort[0], _kurz(beschreibung), status))
    return bericht


# --- Umfang ------------------------------------------------------------------------------------------------------


def _umfang_python(text: str, zeile: int) -> tuple[int, int] | None:
    try:
        baum = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    bloecke: list[tuple[int, int]] = []
    for knoten in ast.walk(baum):
        if not isinstance(knoten, ast.stmt):
            continue
        anfang = min([knoten.lineno, *(d.lineno for d in getattr(knoten, "decorator_list", []))])
        if anfang >= zeile:
            bloecke.append((anfang, knoten.end_lineno or anfang))
    # der früheste Block; beginnen mehrere in derselben Zeile, der längste
    return min(bloecke, key=lambda b: (b[0], -b[1]), default=None)


def _umfang_klammern(text: str, zeile: int, ohne_semikolon: bool) -> tuple[int, int] | None:
    """Ab der ersten Codezeile bis zur passenden ``}`` oder bis ``;`` auf oberster Ebene. Kommentare, Zeichenketten
    und Zeichenkonstanten zählen nicht. ``ohne_semikolon`` (JavaScript, TypeScript): Eine Zeile, die auf oberster
    Ebene mit ``}`` oder ``)`` endet, beendet die Anweisung auch ohne Semikolon. Fehlt es am Dateiende, ist nur eine
    einzelne Zeile sicher eine einzige Anweisung; bei mehreren bleibt der Umfang unbestimmt."""
    zeilen = text.split("\n")
    if not 1 <= zeile <= len(zeilen):
        return None
    text += "\n"  # Die letzte Zeile endet auch ohne Zeilenende.
    i, n, nr = sum(len(z) + 1 for z in zeilen[: zeile - 1]), len(text), zeile
    anfang: int | None = None
    geschweift = rund = letzte = 0
    letztes = ""
    while i < n:
        c = text[i]
        if c == "\n":
            if ohne_semikolon and anfang is not None and geschweift == 0 and rund == 0 and letztes == ")":
                return anfang, nr
            nr += 1
            i += 1
            continue
        if text.startswith("//", i):
            i = text.index("\n", i)
            continue
        if text.startswith("/*", i):
            ende = text.find("*/", i + 2)
            if ende == -1:
                return None
            nr += text.count("\n", i, ende)
            i = ende + 2
            continue
        if c.isspace():
            i += 1
            continue
        if anfang is None:
            anfang = nr
            if c == "#":  # Präprozessor: die Zeile samt Fortsetzungszeilen
                ende_nr = nr
                while ende_nr < len(zeilen) and zeilen[ende_nr - 1].rstrip().endswith("\\"):
                    ende_nr += 1
                return anfang, ende_nr
        if c in "\"'`":
            j = i + 1
            while j < n and text[j] != c and (c == "`" or text[j] != "\n"):
                j += 2 if text[j] == "\\" else 1
            if text.startswith(c, j):  # sonst steht es allein, etwa in /'/ oder 1'000, und zählt wie jedes Zeichen
                nr += text.count("\n", i, j)
                i = j
        elif c == "(":
            rund += 1
        elif c == ")":
            rund -= 1
        elif c == "{":
            geschweift += 1
        elif c == "}":
            geschweift -= 1
            if geschweift < 0:
                return None
            if geschweift == 0 and rund <= 0:
                return anfang, nr
        elif c == ";" and geschweift == 0 and rund <= 0:
            return anfang, nr
        letztes, letzte = c, nr
        i += 1
    return (anfang, letzte) if anfang == letzte and geschweift == 0 and rund == 0 else None


# [impl->req~MUT-0006~1]
# [impl->req~MUT-0007~1]
def umfang(text: str, endung: str, zeile: int) -> tuple[int, int] | None:
    """Erste und letzte Zeile (ab 1) des Blocks, der in ``zeile`` oder danach beginnt; None: nicht bestimmt."""
    text = _einheitlich(text)
    if endung in PYTHON:
        return _umfang_python(text, zeile)
    if endung in KLAMMERSPRACHEN or endung in SKRIPTSPRACHEN:
        return _umfang_klammern(text, zeile, ohne_semikolon=endung in SKRIPTSPRACHEN)
    return None


class Quelltexte:
    """Liest jede Datei einmal und bestimmt Umfang und Prüfsumme einer Stelle."""

    def __init__(self, wurzel: Path):
        self.wurzel = wurzel
        self._texte: dict[str, str | None] = {}

    def text(self, datei: str) -> str | None:
        if datei not in self._texte:
            pfad = self.wurzel / datei
            self._texte[datei] = _lies_text(pfad) if not _absolut(datei) and pfad.is_file() else None
        return self._texte[datei]

    def umfang(self, s: Stelle) -> tuple[int, int] | None:
        text = self.text(s.datei)
        return None if text is None else umfang(text, PurePosixPath(s.datei).suffix, s.zeile)

    def pruefsumme(self, s: Stelle) -> str:
        bereich, text = self.umfang(s), self.text(s.datei)
        if bereich is None or text is None:
            return ""
        inhalt = "\n".join(text.split("\n")[bereich[0] - 1 : bereich[1]])
        return hashlib.sha256(inhalt.encode("utf-8")).hexdigest()


# --- Zuordnung und Zählung ---------------------------------------------------------------------------------------


def _relativ(datei: str, wurzel: Path) -> str:
    datei = datei.replace("\\", "/")
    if _absolut(datei):
        try:
            return Path(datei).resolve().relative_to(wurzel.resolve()).as_posix()
        except (ValueError, OSError):
            return datei  # z. B. die erzeugte Datei mit Verweisen aus weiteren Dateitypen
    return datei


def stellen(elemente: list[oft.Element], wurzel: Path) -> dict[str, list[Stelle]]:
    """Je Anforderung (Kennung mit Revision) ihre Umsetzungs- und Testverweise zur passenden Revision."""
    nach_kennung = {e.kennung: e for e in elemente}
    ergebnis: dict[str, list[Stelle]] = {}
    for e in elemente:
        if not e.kennung.startswith("req~"):
            continue
        liste = []
        for ab in e.abdeckungen:
            if not ab.passende_revision or (ab.art != "impl" and ab.art not in AUTOMATISCH):
                continue
            quelle = nach_kennung.get(f"{ab.art}~{ab.name}~{ab.revision}")
            if quelle is not None:
                liste.append(Stelle(ab.art, ab.name, _relativ(quelle.quelldatei, wurzel), quelle.quellzeile))
        ergebnis[e.kennung] = sorted(set(liste), key=lambda s: (s.art != "impl", s.datei, s.zeile, s.name))
    return ergebnis


def fingerabdruck(liste: list[Stelle], quellen: Quelltexte) -> list[list[str]]:
    """Art, Datei und Prüfsumme je Stelle, ohne Zeile: Verschobener Code ändert ihn nicht."""
    return sorted([s.art, s.datei, quellen.pruefsumme(s)] for s in liste)


@dataclass
class Auswertung:
    kennung: str  # mit Revision
    zuordnung: str
    gueltig: int = 0
    erkannt: int = 0
    nicht_erkannt: list[dict] = field(default_factory=list)
    ohne_mutanten: list[Stelle] = field(default_factory=list)
    nicht_bestimmt: list[Stelle] = field(default_factory=list)
    nicht_untersucht: list[Stelle] = field(default_factory=list)
    fingerabdruck: list[list[str]] = field(default_factory=list)


def _tests_der_anforderung(bericht: Bericht, namen: list[str]) -> set[Test]:
    gefunden: set[Test] = set()
    for name in namen:
        treffer = bericht.tests.finde(name)
        if isinstance(treffer, junit.TestErgebnis):
            gefunden.add((treffer.gruppe, treffer.name))
    return gefunden


# [impl->req~MUT-0008~1]
def bewerte_mutant(m: Mutant, eigene: set[Test] | None) -> str | None:
    """None: erkannt; sonst der Grund. ``eigene`` None: gesamte Testsuite."""
    if m.status == NO_COVERAGE:
        return UNERREICHT
    if m.status == SURVIVED:
        return UEBERLEBT
    if eigene is None:
        return None
    if m.status == KILLED:
        return None if m.erkannt_von is None or set(m.erkannt_von) & eigene else FREMD
    # Timeout: erkannt, wenn ein Test der Anforderung den Mutanten erreicht
    if m.erreicht_von is None or set(m.erreicht_von) & eigene:
        return None
    return FREMD if m.erreicht_von else UNERREICHT


# [impl->req~MUT-0008~1]
# [impl->req~MUT-0009~1]
# [impl->req~MUT-0014~1]
def werte_aus(berichte: list[Bericht], je_anforderung: dict[str, list[Stelle]], quellen: Quelltexte) -> list[Auswertung]:
    """Je Anforderung mit mindestens einer Umsetzungsstelle in einer untersuchten Datei."""
    untersucht = set().union(*(b.untersucht for b in berichte))
    ergebnis = []
    for kennung, liste in sorted(je_anforderung.items()):
        umsetzungen = [s for s in liste if s.art == "impl"]
        if not any(s.datei in untersucht for s in umsetzungen):
            continue
        testnamen = [s.name for s in liste if s.art in AUTOMATISCH]
        a = Auswertung(kennung, TESTS_DER_ANFORDERUNG, fingerabdruck=fingerabdruck(liste, quellen))
        # je Bericht die Tests der Anforderung; None: Der Bericht nennt sie nicht, es zählt die gesamte Testsuite
        eigene = [_tests_der_anforderung(b, testnamen) if b.testgenau else None for b in berichte]
        gezaehlt: set[tuple[int, int]] = set()
        for s in umsetzungen:
            bereich = quellen.umfang(s)
            if bereich is None:
                a.nicht_bestimmt.append(s)
                continue
            if s.datei not in untersucht:
                a.nicht_untersucht.append(s)
                continue
            getroffen = [
                (bi, mi) for bi, b in enumerate(berichte) for mi, m in enumerate(b.mutanten)
                if m.datei == s.datei and bereich[0] <= m.zeile <= bereich[1]
            ]
            if not getroffen:
                a.ohne_mutanten.append(s)
            for bi, mi in getroffen:
                m = berichte[bi].mutanten[mi]
                if (bi, mi) in gezaehlt or m.status not in GUELTIG:
                    continue  # gezählt: liegt auch im Umfang einer anderen Stelle derselben Anforderung
                gezaehlt.add((bi, mi))
                if eigene[bi] is None:
                    a.zuordnung = TESTSUITE
                a.gueltig += 1
                grund = bewerte_mutant(m, eigene[bi])
                if grund is None:
                    a.erkannt += 1
                else:
                    a.nicht_erkannt.append(
                        {"datei": m.datei, "zeile": m.zeile, "beschreibung": m.beschreibung, "grund": grund}
                    )
        ergebnis.append(a)
    return ergebnis


# --- Vermerk -----------------------------------------------------------------------------------------------------


def _ort(s: Stelle) -> dict:
    return {"datei": s.datei, "zeile": s.zeile}


# [impl->req~MUT-0010~1]
# [impl->req~MUT-0011~1]
def vermerk(auswertungen: list[Auswertung], werkzeuge: list[str], commit: str, zeitpunkt: str, version: str) -> dict:
    return {
        "format": VERMERK_FORMAT,
        "erzeugt_mit": f"nachweis {version}",
        "zeitpunkt": zeitpunkt,
        "commit": commit,
        "werkzeuge": sorted(set(werkzeuge)),
        "anforderungen": {
            a.kennung: {
                "zuordnung": a.zuordnung,
                "gueltig": a.gueltig,
                "erkannt": a.erkannt,
                "nicht_erkannt": sorted(a.nicht_erkannt, key=lambda x: (x["datei"], x["zeile"], x["beschreibung"])),
                "ohne_mutanten": [_ort(s) for s in a.ohne_mutanten],
                "nicht_bestimmt": [_ort(s) for s in a.nicht_bestimmt],
                "nicht_untersucht": [_ort(s) for s in a.nicht_untersucht],
                "pruefsummen": a.fingerabdruck,
            }
            for a in auswertungen
        },
    }


def schreibe_vermerk(daten: dict, datei: Path) -> None:
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps(daten, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def lies_vermerk(datei: Path) -> dict | None:
    if not datei.is_file():
        return None
    try:
        daten = json.loads(datei.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as fehler:
        raise MutationFehler(f"{datei}: Vermerk nicht lesbar: {fehler}") from None
    if not isinstance(daten, dict) or daten.get("format") != VERMERK_FORMAT or not isinstance(daten.get("anforderungen"), dict):
        raise MutationFehler(f"{datei}: kein Mutationsvermerk im Format {VERMERK_FORMAT}")
    return daten


def _orte(eintraege: list[dict]) -> str:
    return ", ".join(f"{e['datei']}:{e['zeile']}" for e in eintraege)


# [impl->req~MUT-0012~2]
def auszug(nicht_erkannt: list[dict]) -> tuple[list[dict], int]:
    """Die ersten nicht erkannten Mutanten für Matrix und Konsole und die Zahl der übrigen: zuerst die von keinem
    Test erreichten, dann die überlebenden, dann die nur von anderen Tests erkannten, jeweils nach Datei und Zeile."""
    geordnet = sorted(nicht_erkannt, key=lambda n: (_RANG.get(n["grund"], len(_RANG)), n["datei"], n["zeile"], n["beschreibung"]))
    return geordnet[:MATRIX_HOECHSTENS], max(0, len(geordnet) - MATRIX_HOECHSTENS)


def nicht_erkannt_text(n: dict) -> str:
    return f"nicht erkannt: {n['datei']}:{n['zeile']} {n['beschreibung']} – {n['grund']}"


def weitere_text(anzahl: int, vermerk: str) -> str:
    return f"… und {anzahl} weitere nicht erkannt, vollständig in {vermerk}"


# [impl->req~MUT-0012~2]
# [impl->req~MUT-0013~1]
# [impl->req~MUT-0014~1]
# [impl->req~MUT-0006~1]
def matrixtext(
    daten: dict, kennung: str, liste: list[Stelle], quellen: Quelltexte, vermerk: str
) -> str:
    """Text der Spalte Mutation für eine Anforderung (Kennung mit Revision). Leer ohne Umsetzungsstelle.
    ``vermerk`` ist der Pfad der Vermerkdatei, wie ihn die Matrix nennt."""
    umsetzungen = [s for s in liste if s.art == "impl"]
    if not umsetzungen:
        return ""
    eintraege = daten["anforderungen"]
    datum = str(daten.get("zeitpunkt", ""))[:10]
    eintrag = eintraege.get(kennung)
    if eintrag is None:
        ohne_rev = kennungen.ohne_revision(kennung)
        frueher = sorted(k for k in eintraege if kennungen.ohne_revision(k) == ohne_rev)
        if frueher:
            alt = frueher[-1].rsplit("~", 1)[1]
            return f"veraltet: Lauf vom {datum} galt Revision {alt}"
        teile = []
        offen = [s for s in umsetzungen if quellen.umfang(s) is None]
        if offen:
            teile.append("Umfang nicht bestimmt: " + _orte([_ort(s) for s in offen]))
        rest = [s for s in umsetzungen if s not in offen]
        if rest:
            teile.append("nicht untersucht" + (": " + _orte([_ort(s) for s in rest]) if offen else ""))
        return " | ".join(teile)

    if eintrag["gueltig"]:
        kopf = f"{eintrag['erkannt']} von {eintrag['gueltig']} erkannt ({eintrag['zuordnung']}, Lauf vom {datum})"
    else:
        kopf = f"keine Mutanten (Lauf vom {datum})"
    if fingerabdruck(liste, quellen) != eintrag.get("pruefsummen"):
        kopf = "veraltet: Code oder Tests geändert seit dem Lauf – " + kopf
    teile = [kopf]
    erste, weitere = auszug(eintrag["nicht_erkannt"])
    teile += [nicht_erkannt_text(n) for n in erste]
    if weitere:
        teile.append(weitere_text(weitere, vermerk))
    for schluessel, text in (("ohne_mutanten", "keine Mutanten"), ("nicht_bestimmt", "Umfang nicht bestimmt"), ("nicht_untersucht", "nicht untersucht")):
        if eintrag.get(schluessel):
            teile.append(f"{text}: {_orte(eintrag[schluessel])}")
    return " | ".join(teile)
