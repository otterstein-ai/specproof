"""Was nach der Übernahme eines offenen Änderungsvorschlags gälte, ohne eine Datei zu ändern.

Ein Vorschlag nennt unter ``openspec/changes/<name>/specs/**/spec.md`` neue, geänderte, entfernte und umbenannte
Anforderungen. Angewandt werden sie wie von ``openspec archive`` in der festgelegten Version: erst umbenennen, dann
entfernen, ersetzen und anhängen; zusammen gehören sie über die Überschrift. Was nicht passt, bricht ab: Ein Vergleich,
in dem eine Änderung fehlt, wäre schlimmer als keiner.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from . import bilder, kennungen
from .kennungen import SZENARIO, ZAUN, Anforderung
from .stand import GitLauf

ARCHIV = "archive"
_ABSCHNITT = re.compile(r"^##\s+(.+)$")
_ANFORDERUNG = re.compile(r"^###\s*Requirement:\s*(.+)\s*$", re.IGNORECASE)
_LISTE = re.compile(r"^\s*[-*+]\s*`?###\s*Requirement:\s*(.+?)`?\s*$")
_VON_NACH = re.compile(r"^\s*[-*+]?\s*(FROM|TO):\s*`?###\s*Requirement:\s*(.+?)`?\s*$")
_SCHLUSS = re.compile(r"[ \t]+#+[ \t]*$")  # „## Titel ##“ heißt „Titel“
NEU, GEAENDERT, ENTFERNT, UMBENANNT = "added", "modified", "removed", "renamed"


class VorschlagFehler(ValueError):
    """Der Vorschlag fehlt oder passt nicht zu den gültigen Anforderungen."""


def ordner_der_vorschlaege(spezifikationen: Path) -> Path:
    return spezifikationen.parent / "changes"


def offene(spezifikationen: Path) -> list[str]:
    """Die Namen der offenen Vorschläge, alphabetisch."""
    ordner = ordner_der_vorschlaege(spezifikationen)
    if not ordner.is_dir():
        return []
    return sorted(x.name for x in ordner.iterdir() if x.is_dir() and x.name != ARCHIV and not x.name.startswith("."))


# ------------------------------------------------------------------------------------------------ Text zerlegen


@dataclass(frozen=True)
class _Block:
    name: str
    text: str  # mit Überschrift

    @property
    def rumpf(self) -> str:
        return re.sub(r"\s+", " ", "\n".join(self.text.split("\n")[1:])).strip()


def _titel(text: str) -> str:
    return _SCHLUSS.sub("", text).strip()


def _gefaltet(name: str) -> str:
    return " ".join(name.lower().split())


def _zeilen(text: str) -> tuple[list[str], list[bool]]:
    """Die Zeilen und ob jede davon in einem Codeblock steht."""
    zeilen = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    verdeckt, offen = [], False
    for zeile in zeilen:
        zaun = bool(ZAUN.match(zeile))
        verdeckt.append(zaun or offen)
        offen = offen != zaun
    return zeilen, verdeckt


def _abschnitte(text: str) -> list[tuple[str, list[str], list[bool]]]:
    """[(Überschrift, Zeilen, im Codeblock)]; der Teil vor der ersten Überschrift heißt „“."""
    ergebnis: list[tuple[str, list[str], list[bool]]] = [("", [], [])]
    for zeile, verdeckt in zip(*_zeilen(text)):
        treffer = None if verdeckt else _ABSCHNITT.match(zeile)
        if treffer:
            ergebnis.append((_titel(treffer.group(1)), [], []))
        else:
            ergebnis[-1][1].append(zeile)
            ergebnis[-1][2].append(verdeckt)
    return ergebnis


def _bloecke(zeilen: list[str], verdeckt: list[bool]) -> list[_Block]:
    ergebnis: list[_Block] = []
    name, rumpf = None, []
    for zeile, im_code in [*zip(zeilen, verdeckt), ("### Requirement: Ende", False)]:
        treffer = None if im_code else _ANFORDERUNG.match(zeile)
        if treffer:
            if name is not None:
                ergebnis.append(_Block(name, "\n".join(rumpf).rstrip()))
            name, rumpf = _titel(treffer.group(1)), []
        rumpf.append(zeile)
    return ergebnis


@dataclass(frozen=True)
class Delta:
    """Was ein Vorschlag an einer Spezifikation ändert."""

    neu: tuple[_Block, ...]
    geaendert: tuple[_Block, ...]
    entfernt: tuple[str, ...]
    umbenannt: tuple[tuple[str, str], ...]


def lies_delta(text: str, ort: str) -> Delta:
    bloecke: dict[str, list[_Block]] = {NEU: [], GEAENDERT: []}
    entfernt: list[str] = []
    umbenannt: list[tuple[str, str]] = []
    for titel, zeilen, verdeckt in _abschnitte(text):
        art = titel.lower().removesuffix(" requirements")
        if titel.lower() != f"{art} requirements" or art not in (NEU, GEAENDERT, ENTFERNT, UMBENANNT):
            verirrt = _bloecke(zeilen, verdeckt)
            if verirrt:
                raise VorschlagFehler(
                    f"{ort}: „{verirrt[0].name}“ steht nicht unter ADDED, MODIFIED, REMOVED oder RENAMED Requirements und "
                    "würde nicht übernommen"
                )
        elif art in bloecke:
            bloecke[art] += _bloecke(zeilen, verdeckt)
        else:
            sichtbar = [z for z, im_code in zip(zeilen, verdeckt) if not im_code]
            if art == ENTFERNT:
                entfernt += [_titel(t.group(1)) for t in (_ANFORDERUNG.match(z) or _LISTE.match(z) for z in sichtbar) if t]
            else:
                umbenannt += _umbenennungen([t for t in map(_VON_NACH.match, sichtbar) if t], ort)
    delta = Delta(tuple(bloecke[NEU]), tuple(bloecke[GEAENDERT]), tuple(entfernt), tuple(umbenannt))
    _pruefe(delta, ort)
    return delta


def _umbenennungen(zeilen: list[re.Match[str]], ort: str) -> list[tuple[str, str]]:
    """Auf jedes FROM folgt sein TO; alles andere benennte womöglich die falsche Anforderung um."""
    namen = [(z.group(1), _titel(z.group(2))) for z in zeilen]
    paare = list(zip(namen[::2], namen[1::2]))
    if len(namen) % 2 or any((a[0], b[0]) != ("FROM", "TO") for a, b in paare):
        raise VorschlagFehler(f"{ort}: unter RENAMED Requirements gehört zu jedem FROM: unmittelbar danach ein TO:")
    return [(a[1], b[1]) for a, b in paare]


def _pruefe(delta: Delta, ort: str) -> None:
    """Widersprüche im Vorschlag selbst."""
    if not (delta.neu or delta.geaendert or delta.entfernt or delta.umbenannt):
        raise VorschlagFehler(f"{ort} nennt keine Anforderung unter ADDED, MODIFIED, REMOVED oder RENAMED Requirements")
    genannt = Counter([*(b.name for b in delta.neu), *(b.name for b in delta.geaendert), *delta.entfernt])
    mehrfach = [n for n, zahl in genannt.items() if zahl > 1]
    mehrfach += [von for von, _ in delta.umbenannt if von in genannt]
    mehrfach += [nach for _, nach in delta.umbenannt if nach in {b.name for b in delta.neu}]
    if mehrfach:
        raise VorschlagFehler(f"{ort}: „{mehrfach[0]}“ ist mehrfach genannt; der Vorschlag widerspricht sich")


# ------------------------------------------------------------------------------------------------ Anwenden


def _szenarien(block: _Block) -> Counter[str]:
    zeilen, verdeckt = _zeilen(block.text)
    return Counter(t.group(1) for z, im_code in zip(zeilen, verdeckt) if not im_code and (t := SZENARIO.match(z)))


# [impl->req~VGL-0002~1]
def wende_an(text: str, delta: Delta, ort: str, melde: Callable[[str], None] = lambda _: None) -> str:
    """Der Text der Spezifikation nach der Übernahme; ohne bisherige Spezifikation ist ``text`` leer."""
    zeilen, verdeckt = _zeilen(text)
    anfang = next((i for i, z in enumerate(zeilen) if not verdeckt[i] and _ist_abschnitt(z, "requirements")), len(zeilen))
    ende = next((i for i in range(anfang + 1, len(zeilen)) if not verdeckt[i] and _ABSCHNITT.match(zeilen[i])), len(zeilen))
    alle = _bloecke(zeilen[anfang + 1:ende], verdeckt[anfang + 1:ende])
    stelle = {b.name: i for i, b in enumerate(alle)}
    bestand: dict[str, _Block] = {b.name: b for b in alle}

    def nicht_da(name: str, was: str) -> VorschlagFehler:
        aehnlich = next((n for n in bestand if _gefaltet(n) == _gefaltet(name)), None)
        hinweis = f"; gemeint ist wohl „{aehnlich}“" if aehnlich else ""
        return VorschlagFehler(f"{ort}: „{name}“ soll {was} werden, gehört aber nicht zu den gültigen Anforderungen{hinweis}")

    for von, nach in delta.umbenannt:
        if von not in bestand:
            if nach in bestand:
                continue  # schon übernommen
            raise nicht_da(von, "umbenannt")
        if nach in bestand:
            raise VorschlagFehler(f"{ort}: „{von}“ soll „{nach}“ heißen, die Anforderung gibt es aber schon")
        alt = bestand.pop(von)
        bestand[nach] = _Block(nach, "\n".join([f"### Requirement: {nach}", *alt.text.split("\n")[1:]]))
        stelle[nach] = stelle.pop(von)
    for name in delta.entfernt:
        if name in bestand:
            del bestand[name]
        elif any(_gefaltet(n) == _gefaltet(name) for n in bestand):
            raise nicht_da(name, "entfernt")
        else:
            melde(f"{ort}: „{name}“ soll entfernt werden, gehört aber schon nicht mehr zu den gültigen Anforderungen")
    for block in delta.geaendert:
        if block.name not in bestand:
            raise nicht_da(block.name, "geändert")
        fehlt = _szenarien(bestand[block.name]) - _szenarien(block)
        if fehlt:
            melde(
                f"{ort}: In „{block.name}“ fehlen bisherige Szenarien ({', '.join(f'„{s}“' for s in fehlt)}); openspec archive "
                "lehnt das ab. Der Vergleich zeigt sie als entfernt"
            )
        bestand[block.name] = block
    for block in delta.neu:
        gleich = next((b for n, b in bestand.items() if _gefaltet(n) == _gefaltet(block.name)), None)
        if gleich is None:
            bestand[block.name] = block
        elif (gleich.name, gleich.rumpf) != (block.name, block.rumpf):
            raise VorschlagFehler(f"{ort}: „{block.name}“ soll neu sein, die Anforderung gibt es aber schon")
    reihe = sorted(bestand.values(), key=lambda b: stelle.get(b.name, len(alle)))
    davor, danach = zeilen[:anfang], zeilen[ende:]
    return "\n".join([*davor, "## Requirements", "", "\n\n".join(b.text for b in reihe), "", *danach])


def _ist_abschnitt(zeile: str, titel: str) -> bool:
    treffer = _ABSCHNITT.match(zeile)
    return treffer is not None and _titel(treffer.group(1)).lower() == titel


# [impl->req~VGL-0002~1]
def anforderungen_danach(
    spezifikationen: Path, name: str, melde: Callable[[str], None] = lambda _: None
) -> list[Anforderung]:
    """Alle Anforderungen, wie sie nach der Übernahme des Vorschlags gälten, in der Reihenfolge der Dateien."""
    bekannt = offene(spezifikationen)
    if name not in bekannt:
        genannt = f"Offen sind: {', '.join(bekannt)}" if bekannt else "Es gibt keinen offenen Vorschlag"
        raise VorschlagFehler(f"Den Vorschlag {name} gibt es nicht. {genannt}")
    ordner = ordner_der_vorschlaege(spezifikationen) / name / "specs"
    deltas = {d.relative_to(ordner): d for d in ordner.rglob("spec.md")} if ordner.is_dir() else {}
    if not deltas:
        raise VorschlagFehler(f"Der Vorschlag {name} ändert keine Anforderung: Unter specs/ liegt keine spec.md")
    ergebnis: list[Anforderung] = []
    vorhanden = {d.relative_to(spezifikationen) for d in spezifikationen.rglob("spec.md")}
    for pfad in sorted(vorhanden | deltas.keys(), key=lambda p: spezifikationen / p):
        ziel = spezifikationen / pfad
        text = ziel.read_text(encoding="utf-8") if pfad in vorhanden else ""
        if pfad in deltas:
            ort = f"{name}/specs/{pfad.as_posix()}"
            text = wende_an(text, lies_delta(deltas[pfad].read_text(encoding="utf-8"), ort), ort, melde)
        ergebnis += kennungen.lies_anforderungen(text, ziel)
    return ergebnis


# [impl->req~VGL-0002~1]
def mit_bildern(
    anforderungen: list[Anforderung], wurzel: Path, spezifikationen: Path, name: str, git: GitLauf
) -> tuple[list[Anforderung], dict[str, bytes]]:
    """Die Anforderungen mit den Objektkennungen ihrer Bilder und deren Inhalt. Ein Bild liegt bis zur Übernahme neben dem
    Vorschlag, unter demselben Pfad ab dem Ordner ``specs``; sonst gilt das bisherige."""
    im_vorschlag = ordner_der_vorschlaege(spezifikationen) / name / "specs"

    def datei(pfad: str) -> Path:
        ziel = wurzel / pfad
        if ziel.is_relative_to(spezifikationen):
            neu = im_vorschlag / ziel.relative_to(spezifikationen)
            return neu if neu.is_file() else ziel
        return ziel

    inhalte: dict[str, bytes] = {}

    def kennung(pfade: list[str]) -> dict[str, str]:
        orte = {p: datei(p) for p in pfade if datei(p).is_file()}
        relativ = {p: d.relative_to(wurzel).as_posix() for p, d in orte.items()}
        bekannt = bilder.objektkennungen(git, wurzel, list(relativ.values()))
        inhalte.update({bekannt[relativ[p]]: orte[p].read_bytes() for p in orte})
        return {p: bekannt[relativ[p]] for p in orte}

    return bilder.mit_bildkennungen([replace(a, bildkennungen=()) for a in anforderungen], wurzel, kennung), inhalte
