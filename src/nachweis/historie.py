"""Historie je Anforderung, abgeleitet aus Git: wer hat wann was geändert, warum, und was wurde freigegeben.

- **Stand:** jeder Commit der ersten Elternkette, der Spezifikationen berührt – ein übernommener Pull Request oder ein
  direkter Commit –, verglichen mit seinem ersten Elternteil. Es gilt die ``nachweis.toml`` dieses Stands.
- **Eintrag:** Es zählt die Kennung ohne Revision, nicht die Datei; je Stand und Kennung höchstens einer.
- **Wer:** Autoren und Mitautoren der Commits des Stands und wer übernommen hat, immer ohne Mailadresse.
- **Warum:** der Änderungsvorschlag, den der Stand archiviert und dessen Deltas die Anforderung nennen.
- **Freigaben:** jede Baseline mit gültigem Freigabedatensatz an ihrer Stelle.

Nur lesende Aufrufe von Git, und ihre Zahl hängt nicht von der Zahl der Stände ab. Ausgegeben wird die Historie auf der
Konsole (``__main__``), als PDF (``dokumente``) und als CSV (``ausgabe``).
"""

from __future__ import annotations

import datetime as dt
import posixpath
import re
from collections.abc import Iterable
from dataclasses import dataclass, field, replace
from functools import cached_property
from pathlib import Path

from . import ablauf, fassungen, freigaben, kennungen, kundendokument, staende, stand

ABSCHNITT = "historie"
SPEZIFIKATION = "spec.md"
VORGABE = "HEAD"

NEU = "neu"
WIEDER = "wieder aufgenommen"
REVISION = "Revision"
TEXT = "Text"
FELDZEILE = "Feldzeile"
ENTFALLEN = "entfallen"
UMGESTELLT = "umgestellt"
FREIGEGEBEN = "freigegeben"

OHNE_VORSCHLAG = "ohne Änderungsvorschlag"
MEHRFACH = "Kennung in diesem Stand mehrfach; verglichen ist der erste Block"
NUR_AUSZEICHNUNG = "Wortlaut gleich; geändert haben sich nur Reihenfolge oder Auszeichnung."
NUR_REVISION = "Wortlaut gleich; geändert hat sich nur die Revision."
KEIN_GIT = (
    "Hier gibt es kein Git-Repository, und die Historie entsteht aus Git. Abhilfe: den Befehl im Repository des Projekts "
    "aufrufen oder dessen Ordner mit --wurzel nennen."
)
KEIN_COMMIT = "Das Repository hat noch keinen Commit, also auch keine Historie. Abhilfe: den Stand einchecken."


class HistorieFehler(ValueError):
    """Die Historie ist nicht bestimmbar: kein Git, flacher Klon, unbekannter Stand, fehlerhafte Umstellungsdatei."""


# ------------------------------------------------------------------------------------------------ Angaben


@dataclass(frozen=True)
class Einstellung:
    """Der Abschnitt ``[historie]`` aus ``nachweis.toml``."""

    umstellungen: tuple[str, ...] = ()  # CSV-Dateien mit den Spalten alt und neu, relativ zum Projektordner
    fehler: str = ""


@dataclass(frozen=True)
class Uebernahme:
    """Ein Stand der ersten Elternkette: was im Hauptzweig ankam, wann und durch wen."""

    commit: str
    datum: str  # ISO 8601 mit Zeitzone
    zeit: int  # dasselbe in Sekunden, zum Ordnen
    autoren: tuple[str, ...] = ()
    uebernommen: str = ""  # Autor des Merge-Commits; leer bei einem direkten Commit
    pr: str = ""  # Nummer ohne #
    zweig: str = ""


@dataclass(frozen=True)
class Vorschlag:
    """Ein archivierter Änderungsvorschlag und welche Anforderungen seine Deltas nennen."""

    name: str
    datum: str  # JJJJ-MM-TT
    warum: str  # erster Absatz unter ## Why
    kennungen: frozenset[str] = frozenset()
    titel: frozenset[tuple[str, str]] = frozenset()  # (Fähigkeit, Titel), wo das Delta keine Kennung nennt


@dataclass(frozen=True)
class Eintrag:
    """Was ein Stand an einer Anforderung geändert hat."""

    art: str
    uebernahme: Uebernahme
    vorher: kennungen.Anforderung | None = None
    nachher: kennungen.Anforderung | None = None
    vorschlaege: tuple[Vorschlag, ...] = ()
    mehrfach: bool = False

    @property
    def titel(self) -> str:
        return (self.nachher or self.vorher).titel

    @property
    def revision_vorher(self) -> str:
        return _revision(self.vorher)

    @property
    def revision_nachher(self) -> str:
        return _revision(self.nachher)

    # [impl->req~HIS-0002~1]
    # [impl->req~HIS-0009~1]
    @property
    def art_text(self) -> str:
        """Die Art als Satzteil: „Revision 1 → 2“, „Feldzeile geändert“, „Kennung umgestellt: req~alt → req~NEU-0001“."""
        revision = f"Revision {self.revision_vorher} → {self.revision_nachher}"
        if self.art == UMGESTELLT:
            text = f"Kennung umgestellt: {' → '.join(_kennung(a) for a in (self.vorher, self.nachher))}"
            return text if self.revision_vorher == self.revision_nachher else f"{text}, {revision}"
        return {
            NEU: f"neu, Revision {self.revision_nachher}",
            WIEDER: f"wieder aufgenommen, Revision {self.revision_nachher}",
            REVISION: revision,
            TEXT: "Text geändert, Revision gleich",
            FELDZEILE: "Feldzeile geändert",
            ENTFALLEN: "entfallen",
        }[self.art]

    @property
    def beide(self) -> bool:
        return self.vorher is not None and self.nachher is not None

    # [impl->req~HIS-0002~1]
    @cached_property
    def felder(self) -> list[tuple[str, str, str]]:
        """Jede geänderte Feldzeile: (Name, alter Wert, neuer Wert); „–“, wo es sie nicht gibt."""
        if not self.beide:
            return []
        davor, danach = feldzeilen(self.vorher), feldzeilen(self.nachher)
        return [(name, davor[name] or "–", danach[name] or "–") for name in danach if davor[name] != danach[name]]

    # [impl->req~HIS-0002~1]
    @cached_property
    def unterschied(self) -> list[tuple[str, str]]:
        """Die geänderten Teile des Wortlauts, Entferntes und Neues markiert (``satz.ENTFERNT``, ``satz.NEU``)."""
        if not self.beide:
            return []
        return fassungen.unterschied(fassungen.fassung(self.vorher), fassungen.fassung(self.nachher))

    @property
    def hinweise(self) -> list[str]:
        ergebnis = [MEHRFACH] if self.mehrfach else []
        if self.beide and not self.unterschied:
            if _rumpf(self.vorher) != _rumpf(self.nachher):
                ergebnis.append(NUR_AUSZEICHNUNG)
            elif self.art == REVISION and not self.felder:
                ergebnis.append(NUR_REVISION)
        return ergebnis


@dataclass(frozen=True)
class Freigabezeile:
    """Eine Baseline mit gültigem Freigabedatensatz, in deren Stand die Anforderung vorkommt."""

    baseline: str
    commit: str
    datum: str  # JJJJ-MM-TT aus dem Freigabedatensatz
    von: str
    fassung: kennungen.Anforderung

    @property
    def titel(self) -> str:
        return self.fassung.titel

    @property
    def revision(self) -> str:
        return _revision(self.fassung)

    # [impl->req~HIS-0005~1]
    @property
    def text(self) -> str:
        am = f"{dt.date.fromisoformat(self.datum):%d.%m.%Y}"
        return f"freigegeben in {self.baseline} am {am} von {self.von}, Revision {self.revision}"


@dataclass
class Verlauf:
    """Die Geschichte einer Anforderung, älteste Einträge zuerst."""

    kennung: str  # ohne Revision, heute gültig
    zeilen: list[tuple[int, Eintrag | Freigabezeile]] = field(default_factory=list)  # mit der Stelle in der Zeitleiste
    aktuell: kennungen.Anforderung | None = None  # None: entfallen

    @property
    def ereignisse(self) -> list[Eintrag | Freigabezeile]:
        return [e for _, e in self.zeilen]

    @property
    def eintraege(self) -> list[Eintrag]:
        return [e for e in self.ereignisse if isinstance(e, Eintrag)]

    @property
    def letzte(self) -> kennungen.Anforderung:
        """Die aktuelle Fassung, bei einer entfallenen die letzte."""
        return self.aktuell or self.eintraege[-1].vorher

    @property
    def zustand(self) -> str:
        return f"Revision {_revision(self.aktuell)}" if self.aktuell is not None else ENTFALLEN


@dataclass(frozen=True)
class Historie:
    verlaeufe: tuple[Verlauf, ...]  # nach Kennung geordnet
    stand: stand.Stand
    zweig: str  # Zweig oder der genannte Stand; leer, wenn kein Zweig ausgecheckt ist
    umgestellt: dict[str, str] = field(default_factory=dict)  # alte Kennung → neue, soweit in einem Stand geschehen
    hinweise: tuple[str, ...] = ()
    auswahl: tuple[str, ...] = ()  # genannte Kennungen; leer: alle


def _revision(a: kennungen.Anforderung | None) -> str:
    return a.kennungen[0].rsplit("~", 1)[1] if a is not None else ""


def _kennung(a: kennungen.Anforderung) -> str:
    return kennungen.ohne_revision(a.kennungen[0])


# ``Covers:`` gehört nicht in eine Anforderung und bleibt deshalb Teil des Texts.
_FELDER = tuple(f for f in kennungen.FELDER if f is not kennungen.FELD_COVERS)


# [impl->req~HIS-0002~1]
def feldzeilen(a: kennungen.Anforderung) -> dict[str, str]:
    """Jede Feldzeile, die eine Anforderung haben kann, mit ihrem Wert; leer, wo sie fehlt."""
    t = a.teile
    werte = {
        "Verbindlichkeit": t.verbindlichkeit, "Sichtbarkeit": t.sichtbarkeit, "Kundenkennung": t.kundenkennung,
        "Teil von": t.teil_von, "Änderungsgrund": t.aenderungsgrund, "Needs": t.needs,
    }
    return {name: fassungen.ohne_markdown(", ".join(w)) for name, w in werte.items()}


def _rumpf(a: kennungen.Anforderung) -> str:
    """Titel, Aussage und Szenarien ohne Feldzeilen; Leerraum vereinheitlicht wie beim Vergleich mit einer Baseline."""
    return " ".join(f"{a.titel}\n{kennungen.ohne_felder(a.text, _FELDER)}".split())


# ------------------------------------------------------------------------------------------------ Umstellungen


def aus_toml(inhalt: dict) -> Einstellung:
    """Der Abschnitt ``[historie]``; ohne ihn gibt es keine Umstellungen."""
    abschnitt = inhalt.get(ABSCHNITT, {})
    if not isinstance(abschnitt, dict):
        return Einstellung(fehler=f"[{ABSCHNITT}] ist kein Abschnitt")
    wert = abschnitt.get("umstellungen", [])
    if not isinstance(wert, list) or not all(isinstance(x, str) and x.strip() for x in wert):
        return Einstellung(fehler=f'[{ABSCHNITT}] umstellungen ist keine Liste von Dateien (umstellungen = ["umstellung.csv"])')
    return Einstellung(tuple(wert))


def normiere(angabe: str) -> str:
    """``SAF-0001``, ``req~SAF-0001`` oder ``req~SAF-0001~2`` → ``req~SAF-0001``."""
    teile = angabe.strip().strip("`").split("~")
    if len(teile) > 1 and teile[-1].isdigit():
        teile = teile[:-1]
    return "~".join(teile) if len(teile) > 1 or not teile[0] else f"req~{teile[0]}"


# [impl->req~HIS-0009~1]
def lies_umstellungen(wurzel: Path, einstellung: Einstellung) -> dict[str, str]:
    """Alte → neue Kennung aus allen Umstellungsdateien. Jeder Fehler bricht ab: Eine still übergangene Zuordnung
    ergäbe eine falsche Historie."""
    if einstellung.fehler:
        raise HistorieFehler(einstellung.fehler)
    zuordnung: dict[str, str] = {}
    ziele: set[str] = set()
    for name in einstellung.umstellungen:
        gelesen = kundendokument.lies_csv(wurzel / name, "Umstellungsdatei aus [historie]", ("alt", "neu"), "alt;neu")
        if isinstance(gelesen, kennungen.Befund):
            raise HistorieFehler(str(gelesen))
        spalte, zeilen = gelesen
        for zeile, werte in zeilen:
            alt, neu = (normiere(kundendokument.spaltenwert(spalte, werte, s)) for s in ("alt", "neu"))
            if not alt or not neu:
                raise HistorieFehler(f"{name}:{zeile}: alte und neue Kennung müssen beide dastehen")
            if alt in zuordnung or neu in ziele:
                raise HistorieFehler(f"{name}:{zeile}: {alt if alt in zuordnung else neu} ist schon einmal zugeordnet")
            zuordnung[alt] = neu
            ziele.add(neu)
    return zuordnung


# ------------------------------------------------------------------------------------------------ Git lesen

# Einstellungen des Nutzers dürfen die Ausgabe nicht verändern.
_LOG = ["-c", "log.follow=false", "-c", "log.showroot=true", "log", "--no-color", "--no-show-signature", "--encoding=UTF-8"]
_TRENNER = "\x1f"


def _git(git: stand.GitLauf, args: list[str]) -> str:
    lauf = git(args)
    if lauf.returncode != 0:
        raise HistorieFehler(f"Git kann die Historie nicht lesen: {lauf.stderr.strip()}")
    return lauf.stdout


def _bestimme_commit(git: stand.GitLauf, bis: str) -> tuple[str, str]:
    """(Commit von ``bis``, Commit von HEAD); bricht ab, wo es keine vollständige Historie gibt."""
    if git(["rev-parse", "--git-dir"]).returncode != 0:
        raise HistorieFehler(KEIN_GIT)
    flach = ablauf.pruefe_klon(git)
    if flach:
        raise HistorieFehler(flach)
    kopf = git(["rev-parse", "--verify", "--quiet", "HEAD^{commit}"])
    if kopf.returncode != 0:
        raise HistorieFehler(KEIN_COMMIT)
    ziel = git(["rev-parse", "--verify", "--quiet", f"{bis}^{{commit}}"])
    if ziel.returncode != 0:
        raise HistorieFehler(f"Den Stand {bis} aus --bis gibt es im Repository nicht")
    return ziel.stdout.strip(), kopf.stdout.strip()


def _pfadangaben(pfade: Iterable[str]) -> list[str]:
    """Pfade ab der Wurzel des Repositorys, wörtlich genommen."""
    return ["--", *(f":(top,literal){p}" if p != "." else ":(top)" for p in pfade)]


@dataclass(frozen=True)
class _Datei:
    """Eine Datei, die ein Stand angelegt oder geändert (``objekt``) oder gelöscht hat (``objekt`` leer)."""

    pfad: str
    objekt: str


def _geaenderte_dateien(git: stand.GitLauf, bis: str, pfade: Iterable[str]) -> list[tuple[str, list[_Datei]]]:
    """Je Stand der ersten Elternkette, der einen der Pfade berührt, die geänderten Dateien; ältester zuerst."""
    text = _git(git, [
        *_LOG, "--first-parent", "--diff-merges=first-parent", "--raw", "-z", "--no-abbrev", "--no-renames", "--no-relative",
        "--format=%x1e%H", bis, *_pfadangaben(pfade),
    ])
    ergebnis: list[tuple[str, list[_Datei]]] = []
    teile = iter(text.split("\0"))
    for teil in teile:
        if teil.startswith("\x1e"):
            ergebnis.append((teil[1:], []))
        elif teil.strip():
            _, art, _, objekt, status = teil.strip().split()
            pfad = next(teile)
            ergebnis[-1][1].append(_Datei(pfad, objekt if status != "D" and art.startswith("100") else ""))
    return ergebnis[::-1]


def _saeubere_ordner(ordner: str) -> str:
    """Der Ordner ab der Wurzel des Repositorys; leer, wenn er außerhalb läge."""
    ordner = posixpath.normpath(ordner.replace("\\", "/").strip("/") or ".")
    return "" if ordner.startswith("..") or ":" in ordner else ordner


def _archiv(ordner: str) -> str:
    return posixpath.join(posixpath.dirname(ordner), "changes/archive")


def _in(pfad: str, ordner: str) -> bool:
    return ordner == "." or (bool(ordner) and pfad.startswith(ordner + "/"))


class _Kette:
    """Die erste Elternkette bis zu einem Commit und welcher Commit mit welchem Stand übernommen wurde."""

    def __init__(self, git: stand.GitLauf, bis: str) -> None:
        eltern = {c: e for c, *e in (z.split() for z in _git(git, ["rev-list", "--parents", bis]).splitlines())}
        kette = [bis]
        while eltern[kette[-1]]:
            kette.append(eltern[kette[-1]][0])
        self.stelle = {c: i for i, c in enumerate(reversed(kette))}
        self.mit: dict[str, str] = {}  # Commit → Stand, mit dem er in der Kette ankam
        for commit in reversed(kette):
            offen = [commit]
            while offen:
                c = offen.pop()
                if c not in self.mit:
                    self.mit[c] = commit
                    offen += eltern[c]


# ------------------------------------------------------------------------------------------------ Wer und wann

_MITAUTOR = re.compile(r"^\s*Co-Authored-By:(.*)$", re.IGNORECASE | re.MULTILINE)
_MERGE_PR = re.compile(r"^Merge pull request #(\d+) from (\S+)")
_SQUASH_PR = re.compile(r"\(#(\d+)\)$")


# [impl->req~HIS-0003~1]
def _name(angabe: str) -> str:
    """Der Name ohne Mailadresse; ist er selbst eine, bleibt der Teil vor dem @."""
    return " ".join(re.sub(r"@\S+", "", re.sub(r"<[^>]*>?", "", angabe)).split())


def _betreff(nachricht: str) -> str:
    return " ".join(re.split(r"\n\s*\n", nachricht.strip(), maxsplit=1)[0].split())


# [impl->req~HIS-0003~1]
def _pull_request(betreff: str) -> tuple[str, str]:
    """(Nummer, Zweig) aus der Betreffzeile, wie GitHub sie schreibt: „Merge pull request #7 from org/zweig“ oder
    „Alarm schärfer (#12)“."""
    merge = _MERGE_PR.match(betreff)
    if merge:
        return merge.group(1), merge.group(2).split("/", 1)[-1]
    squash = _SQUASH_PR.search(betreff)
    return (squash.group(1), "") if squash else ("", "")


def _namen(autor: str, nachricht: str) -> list[str]:
    return [n for n in map(_name, [autor, *_MITAUTOR.findall(nachricht)]) if n]


# [impl->req~HIS-0003~1]
def _uebernahmen(git: stand.GitLauf, bis: str, kette: _Kette, ordner: list[str], pfade: list[str]) -> dict[str, Uebernahme]:
    """Wer und wann zu jedem Stand. Autoren sind die der Commits, die Spezifikationen berühren; ein Merge schreibt
    nichts, er übernimmt – außer, er brachte die Änderung selbst mit."""
    autoren: dict[str, dict[str, None]] = {}
    commits = _git(git, [
        *_LOG, "-z", "--full-history", "--no-merges", "--format=%H%x1f%an%x1f%B", bis, *_pfadangaben(ordner),
    ])
    for zeile in reversed(commits.split("\0")):
        if zeile.strip():
            commit, autor, nachricht = zeile.split(_TRENNER, 2)
            autoren.setdefault(kette.mit[commit.strip()], {}).update(dict.fromkeys(_namen(autor, nachricht)))
    ergebnis = {}
    staende_ = _git(git, [
        *_LOG, "-z", "--first-parent", "--diff-merges=first-parent", "--no-patch",
        "--format=%H%x1f%P%x1f%cI%x1f%ct%x1f%an%x1f%B", bis, *_pfadangaben(pfade),
    ])
    for zeile in staende_.split("\0"):
        if zeile.strip():
            commit, eltern, datum, zeit, autor, nachricht = zeile.strip().split(_TRENNER, 5)
            pr, zweig = _pull_request(_betreff(nachricht))
            ergebnis[commit] = Uebernahme(
                commit=commit, datum=datum, zeit=int(zeit),
                autoren=tuple(autoren.get(commit) or dict.fromkeys(_namen(autor, nachricht))),
                uebernommen=_name(autor) if len(eltern.split()) > 1 else "", pr=pr, zweig=zweig,
            )
    return ergebnis


# ------------------------------------------------------------------------------------------------ Warum

_ARCHIVIERT = re.compile(r"(\d{4}-\d{2}-\d{2})-(.+)")
_DELTA_TEIL = re.compile(r"^##[ \t]+(\w+)[ \t]+Requirements[ \t]*$", re.MULTILINE | re.IGNORECASE)
# Umbenanntes und Entferntes kann in einer Aufzählung stehen: „- FROM: `### Requirement: Alter Name`“.
_GENANNT = re.compile(r"^\s*[-*]\s*(?:(?:FROM|TO):\s*)?`?###\s*Requirement:\s*(.+?)`?\s*$", re.MULTILINE)
_WHY = re.compile(r"^##[ \t]+Why[ \t]*$(.*?)(?=^##?[ \t]|\Z)", re.MULTILINE | re.DOTALL | re.IGNORECASE)


# [impl->req~HIS-0004~1]
def _delta(text: str, faehigkeit: str) -> tuple[set[str], set[tuple[str, str]]]:
    """(Kennungen, Titel) der Anforderungen, die ein Delta nennt. Der Titel zählt, wo keine Kennung steht, und bei
    Entferntem: Eine Kennung im Text ist dort meist die des Nachfolgers."""
    genannt: set[str] = set()
    titel: set[tuple[str, str]] = set()
    teile = _DELTA_TEIL.split(text)
    for art, block in zip(teile[1::2], teile[2::2]):
        for a in kennungen.lies_anforderungen(block, Path(SPEZIFIKATION)):
            if len(a.kennungen) == 1:
                genannt.add(_kennung(a))
            if len(a.kennungen) != 1 or art.upper() == "REMOVED":
                titel.add((faehigkeit, a.titel))
        titel |= {(faehigkeit, t) for t in _GENANNT.findall(block)}
    return genannt, titel


# [impl->req~HIS-0004~1]
def _erster_absatz(vorschlag: str) -> str:
    """Der erste Absatz unter ``## Why``, ohne Markdown und in einer Zeile."""
    treffer = _WHY.search(vorschlag)
    absaetze = re.split(r"\n\s*\n", treffer.group(1)) if treffer else []
    text = next((a for a in absaetze if a.strip() and not a.strip().startswith("#")), "")
    return " ".join(fassungen.ohne_markdown(text).split())


# [impl->req~HIS-0004~1]
def _vorschlaege(dateien: list[_Datei], archiv: str, bekannt: set[str], objekte: dict[str, str]) -> list[Vorschlag]:
    """Die Vorschläge, die dieser Stand archiviert. Was in ``bekannt`` steht, ist es schon: Eine spätere Änderung daran
    oder ein Umzug des Archivs archiviert nichts."""
    je_ordner: dict[str, dict[str, str]] = {}
    for d in dateien:
        if _in(d.pfad, archiv):
            name, _, rest = d.pfad[len(archiv) + 1:].partition("/")
            je_ordner.setdefault(name, {})[rest] = objekte.get(d.objekt, "")
    ergebnis = []
    for ordner, texte in je_ordner.items():
        treffer = _ARCHIVIERT.fullmatch(ordner)
        if treffer is None or ordner in bekannt:
            continue
        genannt: set[str] = set()
        titel: set[tuple[str, str]] = set()
        for pfad, text in texte.items():
            if pfad.startswith("specs/") and posixpath.basename(pfad) == SPEZIFIKATION:
                k, t = _delta(text, posixpath.basename(posixpath.dirname(pfad)))
                genannt |= k
                titel |= t
        ergebnis.append(Vorschlag(
            treffer.group(2), treffer.group(1), _erster_absatz(texte.get("proposal.md", "")), frozenset(genannt), frozenset(titel)
        ))
    bekannt.update(je_ordner)
    return ergebnis


# ------------------------------------------------------------------------------------------------ Zeitleiste

Fassungen = dict[str, kennungen.Anforderung]  # Kennung ohne Revision → Anforderung in einem Stand


def _verzeichnis(anforderungen: Iterable[kennungen.Anforderung]) -> tuple[Fassungen, set[str]]:
    """Die Anforderungen eines Stands und welche Kennungen darin mehrfach stehen; dann zählt der erste Block. Blöcke
    ohne genau eine Kennung meldet die Prüfung."""
    ergebnis: Fassungen = {}
    mehrfach = set()
    for a in anforderungen:
        if len(a.kennungen) == 1:
            kennung = _kennung(a)
            if ergebnis.setdefault(kennung, a) is not a:
                mehrfach.add(kennung)
    return ergebnis, mehrfach


# [impl->req~HIS-0002~1]
def _art(alt: kennungen.Anforderung, neu: kennungen.Anforderung) -> str:
    """Die stärkste zutreffende Art; leer, wenn sich nur Datei, Reihenfolge oder Leerraum geändert haben."""
    if alt is neu:
        return ""
    if _revision(alt) != _revision(neu):
        return REVISION
    if alt.titel == neu.titel and alt.text == neu.text:
        return ""
    if _rumpf(alt) != _rumpf(neu):
        return TEXT
    return FELDZEILE if feldzeilen(alt) != feldzeilen(neu) else ""


class _Zeitleiste:
    """Nimmt Stände und Freigaben in zeitlicher Folge auf und führt je Kennung ihren Verlauf."""

    def __init__(self, zuordnung: dict[str, str]) -> None:
        self.zuordnung = zuordnung
        self.umgestellt: dict[str, str] = {}
        self.verlaeufe: dict[str, Verlauf] = {}
        self.fassungen: Fassungen = {}
        self._stelle = 0

    def heute(self, kennung: str) -> str:
        """Die Kennung, unter der eine früher umgestellte weitergeführt wird."""
        while kennung in self.umgestellt and kennung not in self.verlaeufe:
            kennung = self.umgestellt[kennung]
        return kennung

    def _zu(self, kennung: str) -> Verlauf:
        return self.verlaeufe.setdefault(kennung, Verlauf(kennung))

    # [impl->req~HIS-0002~1]
    # [impl->req~HIS-0009~1]
    def stand(self, neu: Fassungen, mehrfach: set[str], uebernahme: Uebernahme, vorschlaege: list[Vorschlag]) -> None:
        alt, self.fassungen = self.fassungen, neu
        self._stelle += 1
        nach_titel = _nach_titel(alt, neu) if any(v.titel for v in vorschlaege) else {}

        def trage_ein(kennung: str, art: str, vorher=None, nachher=None) -> None:
            namen = {_kennung(a) for a in (vorher, nachher) if a is not None}
            gruende = tuple(v for v in vorschlaege if namen & (v.kennungen | _aufgeloest(v, nach_titel)))
            self._zu(kennung).zeilen.append(
                (self._stelle, Eintrag(art, uebernahme, vorher, nachher, gruende, bool(namen & mehrfach)))
            )

        fuer = {self.zuordnung[k]: k for k in alt if k not in neu and k in self.zuordnung}
        fuer = {ziel: k for ziel, k in fuer.items() if ziel in neu and ziel not in alt}
        for kennung, a in neu.items():
            if kennung in alt:
                art = _art(alt[kennung], a)
                if art:
                    trage_ein(kennung, art, alt[kennung], a)
            elif kennung in fuer:
                self._stelle_um(fuer[kennung], kennung)
                trage_ein(kennung, UMGESTELLT, alt[fuer[kennung]], a)
            elif frueher := (self.verlaeufe[kennung].eintraege if kennung in self.verlaeufe else []):
                trage_ein(kennung, WIEDER, frueher[-1].vorher, a)
            else:
                trage_ein(kennung, NEU, None, a)
        for kennung, a in alt.items():
            if kennung not in neu and kennung not in fuer.values():
                trage_ein(kennung, ENTFALLEN, a, None)

    # [impl->req~HIS-0009~1]
    def _stelle_um(self, alt: str, neu: str) -> None:
        """Führt den Verlauf der alten Kennung unter der neuen fort."""
        self.umgestellt[alt] = neu
        ziel = self._zu(neu)
        ziel.zeilen = sorted(ziel.zeilen + self.verlaeufe.pop(alt).zeilen, key=lambda z: z[0])

    # [impl->req~HIS-0005~1]
    def freigabe(self, satz: freigaben.Freigabe, commit: str, fassungen_: Fassungen) -> None:
        for kennung, a in fassungen_.items():
            zeile = Freigabezeile(satz.baseline, commit, satz.datum, satz.freigegeben_von, a)
            self._zu(self.heute(kennung)).zeilen.append((self._stelle, zeile))


def _nach_titel(*staende_: Fassungen) -> dict[str, list[tuple[str, str]]]:
    """Titel → [(Fähigkeit, Kennung)] in den Ständen vor und nach der Änderung."""
    ergebnis: dict[str, list[tuple[str, str]]] = {}
    for fassungen_ in staende_:
        for kennung, a in fassungen_.items():
            ergebnis.setdefault(a.titel, []).append((a.faehigkeit, kennung))
    return ergebnis


# [impl->req~HIS-0004~1]
def _aufgeloest(v: Vorschlag, nach_titel: dict[str, list[tuple[str, str]]]) -> set[str]:
    """Kennungen zu den Titeln, die ein Vorschlag ohne Kennung nennt, zuerst in derselben Fähigkeit."""
    ergebnis: set[str] = set()
    for faehigkeit, titel in v.titel:
        treffer = nach_titel.get(titel, [])
        ergebnis |= {k for f, k in treffer if f == faehigkeit} or {k for _, k in treffer}
    return ergebnis


# [impl->req~HIS-0005~1]
def _freigaben_je_stelle(
    git: stand.GitLauf, ordner: Path, bis: str, ist_head: bool, kette: _Kette, uebernahmen: list[Uebernahme]
) -> dict[int, list[tuple[freigaben.Freigabe, freigaben.Baseline]]]:
    """Baselines mit gültigem Freigabedatensatz nach der Zahl der Stände, die vor ihnen liegen: auf der Kette nach ihrer
    Stelle, sonst nach dem Datum ihres Commits. Was nach ``bis`` kam, gehört nicht dazu."""
    saetze = freigaben.lies(ordner)
    gueltig = freigaben.gueltige(freigaben.baselines(git), saetze)[::-1]  # älteste zuerst
    abseits = [b for b in gueltig if b.commit not in kette.stelle]
    zeiten: dict[str, int] = {}
    if abseits:
        spaeter = set(_git(git, ["tag", "--list", f"{stand.BASELINE_PRAEFIX}*", "--contains", bis]).split())
        abseits = [b for b in abseits if b.name not in spaeter]
    if abseits:
        text = _git(git, [*_LOG, "--no-walk", "--format=%H %ct", *sorted({b.commit for b in abseits}), bis])
        zeiten = {c: int(t) for c, t in (z.split() for z in text.splitlines())}
        abseits = [b for b in abseits if ist_head or zeiten[b.commit] <= zeiten[bis]]
    stellen = [kette.stelle[u.commit] for u in uebernahmen]
    ergebnis: dict[int, list] = {}
    for b in gueltig:
        if b.commit in kette.stelle:
            davor = sum(s <= kette.stelle[b.commit] for s in stellen)
        elif b in abseits:
            davor = max((i for i, u in enumerate(uebernahmen, start=1) if u.zeit <= zeiten[b.commit]), default=0)
        else:
            continue
        satz = next(f for f in saetze if f.baseline == b.name)
        ergebnis.setdefault(davor, []).append((satz, b))
    return ergebnis


# [impl->req~HIS-0001~1]
def _ordner_der_kette(wurzel: Path, git: stand.GitLauf, bis: str) -> list[str]:
    """Jeder Ordner, in dem Spezifikationen je lagen: die Vorgabe und jede Angabe einer ``nachweis.toml`` der Kette."""
    objekte = [d.objekt for _, dateien in _geaenderte_dateien(git, bis, [staende.KONFIGDATEI]) for d in dateien if d.objekt]
    angaben = [staende.SPEZIFIKATIONEN, *map(staende.ordner_aus, stand.lies_objekte(wurzel, objekte).values())]
    return [o for o in dict.fromkeys(map(_saeubere_ordner, angaben)) if o]


# [impl->req~HIS-0001~1]
def _verfolge(
    wurzel: Path, git: stand.GitLauf, bis: str, ist_head: bool, freigabeordner: Path, zuordnung: dict[str, str]
) -> _Zeitleiste:
    """Geht die erste Elternkette vom ältesten Stand an durch und trägt je Stand die Änderungen ein."""
    ordner = _ordner_der_kette(wurzel, git, bis)
    pfade = list(dict.fromkeys([staende.KONFIGDATEI, *ordner, *map(_archiv, ordner)]))
    kette = _Kette(git, bis)
    geaendert = _geaenderte_dateien(git, bis, pfade)
    uebernahmen = _uebernahmen(git, bis, kette, ordner, pfade)
    gebraucht = (SPEZIFIKATION, "proposal.md", staende.KONFIGDATEI)
    objekte = stand.lies_objekte(
        wurzel, (d.objekt for _, dateien in geaendert for d in dateien if d.objekt and posixpath.basename(d.pfad) in gebraucht)
    )
    je_stelle = _freigaben_je_stelle(
        git, freigabeordner, bis, ist_head, kette, [uebernahmen[commit] for commit, _ in geaendert]
    )
    zeitleiste = _Zeitleiste(zuordnung)

    def trage_freigaben_ein(davor: int) -> None:
        for satz, b in je_stelle.get(davor, []):
            auf_der_kette = b.commit in kette.stelle
            fassungen_ = zeitleiste.fassungen if auf_der_kette else _verzeichnis(staende.lies_stand(git, b.name))[0]
            zeitleiste.freigabe(satz, b.commit, fassungen_)

    gelesen: dict[tuple[str, str], list[kennungen.Anforderung]] = {}  # je Datei und Inhalt einmal
    dateien_im_stand: dict[str, str] = {}
    archive: set[str] = set()
    trage_freigaben_ein(0)
    for davor, (commit, dateien) in enumerate(geaendert, start=1):
        for d in dateien:
            dateien_im_stand.pop(d.pfad, None)
            if d.objekt:
                dateien_im_stand[d.pfad] = d.objekt
        aktuell = _saeubere_ordner(staende.ordner_aus(objekte.get(dateien_im_stand.get(staende.KONFIGDATEI, ""), "")))
        anforderungen: list[kennungen.Anforderung] = []
        for pfad in sorted(dateien_im_stand):
            if _in(pfad, aktuell) and posixpath.basename(pfad) == SPEZIFIKATION:
                schluessel = (pfad, dateien_im_stand[pfad])
                if schluessel not in gelesen:
                    gelesen[schluessel] = kennungen.lies_anforderungen(objekte.get(schluessel[1], ""), Path(pfad))
                anforderungen += gelesen[schluessel]
        vorschlaege = _vorschlaege(dateien, _archiv(aktuell), archive, objekte)
        zeitleiste.stand(*_verzeichnis(anforderungen), uebernahmen[commit], vorschlaege)
        trage_freigaben_ein(davor)
    return zeitleiste


def _nicht_angewandt(zeitleiste: _Zeitleiste) -> tuple[str, ...]:
    """Umstellungen, die kein Stand vollzieht, obwohl es beide Kennungen gab: Die Historie der neuen beginnt dann zu
    spät. Eine alte Kennung, die nie im Hauptzweig stand, fehlt niemandem."""
    offen = [f"{alt} → {neu}" for alt, neu in zeitleiste.zuordnung.items()
             if alt in zeitleiste.verlaeufe and neu in zeitleiste.verlaeufe]
    if not offen:
        return ()
    rest = f" und {len(offen) - 5} weitere" if len(offen) > 5 else ""
    return (f"Kein Stand ersetzt die alte Kennung durch die neue: {', '.join(offen[:5])}{rest}. Zuordnung in "
            f"[{ABSCHNITT}] umstellungen prüfen.",)


def _unterordner(git: stand.GitLauf) -> tuple[str, ...]:
    """Git kennt nur Pfade ab der Wurzel des Repositorys. Liegt das Projekt darunter, ist es deshalb nicht das, dessen
    Anforderungen hier stehen."""
    ordner = git(["rev-parse", "--show-prefix"]).stdout.strip()
    if not ordner:
        return ()
    return (f"Das Projekt liegt im Unterordner {ordner} des Repositorys. Die Historie liest Anforderungen und "
            f"{staende.KONFIGDATEI} aber ab der Wurzel des Repositorys, nicht aus diesem Ordner.",)


def _zweig(git: stand.GitLauf, bis: str, ist_head: bool) -> str:
    if not ist_head:
        return bis
    lauf = git(["symbolic-ref", "--quiet", "HEAD"])  # ohne --short: Heißt ein Tag genauso, stünde dort „heads/…“
    return lauf.stdout.strip().removeprefix("refs/heads/") if lauf.returncode == 0 else ""


# [impl->req~HIS-0001~1]
# [impl->req~HIS-0006~1]
def erstelle(
    wurzel: Path,
    git: stand.GitLauf,
    einstellung: Einstellung,
    freigabeordner: Path,
    bis: str = VORGABE,
    jetzt: dt.datetime | None = None,
) -> Historie:
    """Die Historie jeder Anforderung, die in einem Stand bis ``bis`` vorkam, auch der entfallenen."""
    commit, kopf = _bestimme_commit(git, bis)
    zuordnung = lies_umstellungen(wurzel, einstellung)
    zeitleiste = _verfolge(wurzel, git, commit, commit == kopf, freigabeordner, zuordnung)
    for kennung, verlauf in zeitleiste.verlaeufe.items():
        verlauf.aktuell = zeitleiste.fassungen.get(kennung)
    s = stand.ermittle(git, None, jetzt)
    if commit != kopf:  # Ein früherer Stand ist eingecheckt; das Arbeitsverzeichnis spielt keine Rolle.
        s = replace(s, commit=commit[:12], entwurf=False, aenderungen=(), tags=stand.tags_am(git, commit))
    return Historie(
        verlaeufe=tuple(sorted((v for v in zeitleiste.verlaeufe.values() if v.eintraege), key=lambda v: v.kennung)),
        stand=s, zweig=_zweig(git, bis, commit == kopf), umgestellt=zeitleiste.umgestellt,
        hinweise=_unterordner(git) + _nicht_angewandt(zeitleiste),
    )


# [impl->req~HIS-0006~1]
def waehle(h: Historie, angaben: Iterable[str]) -> tuple[Historie, list[str]]:
    """(Historie nur dieser Anforderungen, Angaben, die in keinem Stand vorkamen); ohne Angabe alle. Eine alte Kennung
    meint nach ihrer Umstellung die neue."""
    vorhanden = {v.kennung: v for v in h.verlaeufe}
    gewaehlt: dict[str, Verlauf] = {}
    unbekannt = []
    for angabe in angaben:
        kennung = normiere(angabe)
        while kennung in h.umgestellt and kennung not in vorhanden:
            kennung = h.umgestellt[kennung]
        if kennung in vorhanden:
            gewaehlt[kennung] = vorhanden[kennung]
        else:
            unbekannt.append(angabe)
    if not gewaehlt:
        return h, unbekannt
    return replace(h, verlaeufe=tuple(gewaehlt.values()), auswahl=tuple(map(kennungen.kurzname, gewaehlt))), unbekannt
