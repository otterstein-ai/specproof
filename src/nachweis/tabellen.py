"""Von Hand gepflegte Listen als Markdown-Tabelle: Klärungsliste und Glossar (Konventionen, Abschnitte 14 und 18).

Gelesen wird die erste Tabelle, deren Kopfzeile alle Pflichtspalten enthält. Spalten zählen nach ihrem Namen, weitere
werden übergangen, Text davor und danach ist erlaubt. Ein senkrechter Strich im Text steht als ``\\|``.
"""

from __future__ import annotations

import re
import tomllib
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from . import kennungen
from .stand import GitLauf

KOPFZEILE = re.compile(r"^\s*\|")
TRENNZEILE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$")
STRICH = re.compile(r"(?<!\\)\|")
VOLLE_KENNUNG = re.compile(r"^req~(.+)~\d+$")


def einfach(text: str) -> str:
    """Leerraum zusammengefasst."""
    return " ".join(text.split())


# ---------------------------------------------------------------- Tabelle lesen


def zellen(zeile: str) -> list[str]:
    """Die Zellen einer Tabellenzeile; ``\\|`` ist ein Strich im Text."""
    text = zeile.strip()
    teile = STRICH.split(text)
    if text.startswith("|"):
        teile = teile[1:]
    if len(teile) > 1 and re.search(r"(?<!\\)\|$", text):
        teile = teile[:-1]
    return [einfach(t.replace("\\|", "|")) for t in teile]


@dataclass
class Tabelle:
    kopf: list[str]
    kopfzeile: int
    zeilen: list[tuple[int, list[str]]] = field(default_factory=list)


def tabellen(text: str) -> list[Tabelle]:
    """Alle Markdown-Tabellen mit Kopfzeile, Trennzeile und Zeilen, in der Reihenfolge der Datei."""
    zeilen = text.splitlines()
    gefunden: list[Tabelle] = []
    i = 0
    while i < len(zeilen):
        if KOPFZEILE.match(zeilen[i]) and i + 1 < len(zeilen) and TRENNZEILE.match(zeilen[i + 1]):
            tabelle = Tabelle(zellen(zeilen[i]), i + 1)
            i += 2
            while i < len(zeilen) and KOPFZEILE.match(zeilen[i]):
                tabelle.zeilen.append((i + 1, zellen(zeilen[i])))
                i += 1
            gefunden.append(tabelle)
            continue
        i += 1
    return gefunden


@dataclass(frozen=True)
class Zeile:
    """Eine Zeile der Tabelle mit ihren Angaben nach Spaltennamen."""

    nummer: int  # Zeile der Datei
    angaben: dict[str, str]

    def __getitem__(self, spalte: str) -> str:
        """Die Angabe; leer, wenn Spalte oder Zelle fehlt."""
        return self.angaben.get(spalte, "")

    def liste(self, spalte: str) -> tuple[str, ...]:
        """Durch Kommas getrennte Angaben ohne leere."""
        return tuple(x for x in (einfach(t) for t in self[spalte].split(",")) if x)


def lies_zeilen(text: str, datei: Path, pflicht: tuple[str, ...]) -> tuple[list[Zeile] | None, list[kennungen.Befund]]:
    """Die nicht leeren Zeilen der ersten Tabelle mit allen Pflichtspalten; ohne eine solche None und der Befund."""
    alle = tabellen(text)
    tabelle = next((t for t in alle if all(s in t.kopf for s in pflicht)), None)
    if tabelle is None:
        spalten = ", ".join(pflicht[:-1]) + f" und {pflicht[-1]}"
        if not alle:
            return None, [kennungen.Befund(datei, 0, f"keine Tabelle gefunden – erwartet ist eine Tabelle mit den Spalten {spalten}")]
        fehlend = " und ".join(f"„{s}“" for s in pflicht if s not in alle[0].kopf)
        return None, [kennungen.Befund(
            datei, alle[0].kopfzeile, f"Tabelle ohne Spalte {fehlend} – erwartet sind die Spalten {spalten}"
        )]
    return [
        Zeile(nummer, {name: werte[i] if i < len(werte) else "" for i, name in enumerate(tabelle.kopf) if name})
        for nummer, werte in tabelle.zeilen
        if any(werte)
    ], []


def lies_datei(datei: Path, name: str) -> str | kennungen.Befund:
    """Der Text der Datei oder der Befund, warum er sich nicht lesen lässt. ``name`` ist, was die Datei sein soll."""
    try:
        roh = datei.read_bytes()
    except OSError:
        return kennungen.Befund(datei, 0, f"{name} nicht gefunden")
    try:
        return roh.decode("utf-8-sig")
    except UnicodeDecodeError as fehler:
        return kennungen.Befund(datei, roh[: fehler.start].count(b"\n") + 1, f"{name} ist nicht in UTF-8 gespeichert")


# ---------------------------------------------------------------- Bezüge


def titel_der_anforderungen(anforderungen: list[kennungen.Anforderung]) -> dict[str, str]:
    """Kurzname → Titel jeder gültigen Anforderung."""
    return {kennungen.kurzname(a.kennungen[0]): a.titel for a in anforderungen if len(a.kennungen) == 1}


# [impl->req~KLA-0003~1]
def pruefe_bezuege(
    datei: Path, eintraege: Iterable[tuple[str, int, tuple[str, ...]]], anforderungen: dict[str, str], kunden: set[str] | None
) -> list[kennungen.Befund]:
    """Jeder Bezug ist der Kurzname einer gültigen Anforderung oder eine Kennung des Kundendokuments. ``eintraege`` ist
    (Name, Zeile, Bezüge). ``kunden=None`` heißt: Die Liste des Kundendokuments ist fehlerhaft, Bezüge darauf lassen
    sich nicht prüfen."""
    befunde = []
    for name, zeile, bezuege in eintraege:
        for b in bezuege:
            if b in anforderungen or (kunden is None or b in kunden):
                continue
            treffer = VOLLE_KENNUNG.match(b)
            if treffer and treffer.group(1) in anforderungen:
                grund = f"Bezug {b} ohne req~ und Revision schreiben: {treffer.group(1)}"
            elif kunden:
                grund = f"Bezug {b} ist weder eine Anforderung noch eine Kennung des Kundendokuments"
            else:
                grund = f"Bezug {b} ist keine Anforderung; ohne Kundendokument gelten nur Kurznamen wie SAF-0001"
            befunde.append(kennungen.Befund(datei, zeile, f"{name or f'Zeile {zeile}'}: {grund}"))
    return befunde


# ---------------------------------------------------------------- Stand zum Tag einer Baseline


def text_im_stand(
    git: GitLauf, stand: str, datei_aus: Callable[[dict], str], konfigdatei: str = "nachweis.toml"
) -> tuple[str, Path] | None:
    """(Text, Pfad) der Liste im Git-Stand ``stand`` nach der ``nachweis.toml`` dieses Stands, aus der ``datei_aus`` den
    Pfad nimmt; None, wenn es dort keine gab oder sie nicht lesbar ist. Das Arbeitsverzeichnis bleibt unberührt."""
    konfig = git(["show", f"{stand}:{konfigdatei}"])
    if konfig.returncode != 0:
        return None
    try:
        angabe = datei_aus(tomllib.loads(konfig.stdout))
    except tomllib.TOMLDecodeError:
        return None
    if not angabe:
        return None
    pfad = PurePosixPath(angabe.replace("\\", "/")).as_posix()
    inhalt = git(["show", f"{stand}:{pfad}"])
    return (inhalt.stdout, Path(pfad)) if inhalt.returncode == 0 else None
