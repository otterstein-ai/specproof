"""Bereichskürzel: Legende in ``nachweis.toml``, Prüfung der Kurznamen, nächste freie Kennung.

Mit dem Abschnitt ``[kuerzel]`` heißt jede Anforderung ``<KÜRZEL>-<NNNN>``, etwa ``req~SEC-0001~1``: ein Kürzel
der Legende aus drei Großbuchstaben, ein Bindestrich, eine vierstellige Nummer ab ``0001``, fortlaufend je
Kürzel. Ohne den Abschnitt gelten frei gewählte Kurznamen (Konventionen, Abschnitt 2).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .kennungen import Anforderung, Befund, kurzname

ABSCHNITT = "kuerzel"
FORMAT = "<KÜRZEL>-<NNNN>"
FORM_KUERZEL = re.compile(r"[A-Z]{3}")
KURZNAME = re.compile(r"([A-Z]{3})-([0-9]{4})")
HOECHSTE_NUMMER = 9999
# Jede Nennung zählt, mit oder ohne Backticks und Revision: Eine Nummer wird nie wiederverwendet.
NENNUNG = re.compile(r"\breq~([A-Z]{3})-([0-9]{4})(?![0-9A-Za-z_.-])")
KOPF = re.compile(r"^\s*\[\s*kuerzel\s*\]\s*(#.*)?$")
ABSCHNITTSKOPF = re.compile(r"^\s*\[")


class KuerzelFehler(ValueError):
    """Ohne Legende, mit unbekanntem Kürzel oder ohne freie Nummer gibt es keine nächste Kennung."""


@dataclass(frozen=True)
class Legende:
    """Der Abschnitt ``[kuerzel]`` so, wie er in der Datei steht – auch mit ungültigen Einträgen, die die
    Prüfung meldet. ``eintraege`` behält die Reihenfolge der Datei."""

    eintraege: tuple[tuple[str, object], ...]
    tabelle: bool = True  # False, wenn ``kuerzel`` in der Datei keine Tabelle ist

    @property
    def bereiche(self) -> dict[str, str]:
        """Nur die gültigen Einträge: Kürzel → Bereich."""
        return {
            k: v.strip()
            for k, v in self.eintraege
            if FORM_KUERZEL.fullmatch(k) and isinstance(v, str) and v.strip()
        }


def aus_toml(inhalt: dict) -> Legende | None:
    """Die Legende aus dem gelesenen Inhalt von ``nachweis.toml``; ``None`` ohne Abschnitt ``[kuerzel]``."""
    if ABSCHNITT not in inhalt:
        return None
    roh = inhalt[ABSCHNITT]
    if not isinstance(roh, dict):
        return Legende((), tabelle=False)
    return Legende(tuple((str(k), v) for k, v in roh.items()))


def _zeile(text: str, kuerzel: str | None) -> int:
    """Zeile des Eintrags in der Datei, sonst die Zeile von ``[kuerzel]``, sonst 1 – ``tomllib`` nennt keine Zeilen."""
    zeilen = text.splitlines()
    kopf = next((i for i, z in enumerate(zeilen, start=1) if KOPF.match(z)), None)
    if kopf is None:
        return 1
    if kuerzel is not None:
        eintrag = re.compile(rf"^\s*[\"']?{re.escape(kuerzel)}[\"']?\s*=")
        for nummer in range(kopf + 1, len(zeilen) + 1):
            zeile = zeilen[nummer - 1]
            if ABSCHNITTSKOPF.match(zeile):
                break
            if eintrag.match(zeile):
                return nummer
    return kopf


# [impl->req~KET-0010~1]
def pruefe_legende(legende: Legende, datei: Path) -> list[Befund]:
    """Befunde zur Legende selbst: falsch geformtes Kürzel, fehlender Bereich, leerer Abschnitt."""
    text = datei.read_text(encoding="utf-8") if datei.is_file() else ""
    if not legende.tabelle:
        return [Befund(datei, _zeile(text, None), f"„{ABSCHNITT}“ ist kein Abschnitt [{ABSCHNITT}] mit Einträgen")]
    if not legende.eintraege:
        return [Befund(datei, _zeile(text, None), f"Abschnitt [{ABSCHNITT}] hat keinen Eintrag")]
    befunde: list[Befund] = []
    for k, v in legende.eintraege:
        if not FORM_KUERZEL.fullmatch(k):
            befunde.append(
                Befund(datei, _zeile(text, k), f"Kürzel „{k}“ in [{ABSCHNITT}] hat nicht die Form aus drei Großbuchstaben (A–Z)")
            )
        if not isinstance(v, str) or not v.strip():
            befunde.append(Befund(datei, _zeile(text, k), f"Kürzel „{k}“ in [{ABSCHNITT}] nennt keinen Bereich"))
    return befunde


def bereich(kennung: str, bereiche: dict[str, str]) -> str:
    """Bereich zur Kennung aus der Legende; leer, wenn der Kurzname kein Kürzel der Legende trägt."""
    treffer = KURZNAME.fullmatch(kurzname(kennung))
    return bereiche.get(treffer.group(1), "") if treffer else ""


# [impl->req~KET-0011~1]
def pruefe_kurznamen(anforderungen: list[Anforderung], legende: Legende) -> list[Befund]:
    """Befunde zu jeder Kennung, deren Kurzname nicht ``<KÜRZEL>-<NNNN>`` mit einem Kürzel der Legende ist."""
    bereiche = legende.bereiche
    liste = ", ".join(bereiche) or "keine gültigen"
    beispiel = f"req~{next(iter(bereiche), 'FNC')}-0001~1"
    befunde: list[Befund] = []
    for a in anforderungen:
        for kennung in a.kennungen:
            treffer = KURZNAME.fullmatch(kurzname(kennung))
            if treffer is None:
                text = f"Kennung {kennung} hat nicht das Format {FORMAT} der Legende, etwa {beispiel}"
            elif treffer.group(1) not in bereiche:
                text = f"Kennung {kennung}: Kürzel {treffer.group(1)} steht nicht in der Legende ({liste})"
            elif int(treffer.group(2)) == 0:
                text = f"Kennung {kennung}: die Nummer beginnt bei 0001"
            else:
                continue
            befunde.append(Befund(a.datei, a.zeile, text))
    return befunde


def suchorte(spezifikationen: Path) -> list[Path]:
    """Die Spezifikationen und der Ordner ``changes`` daneben – bei OpenSpec ``openspec/changes`` mit Archiv."""
    return [spezifikationen, spezifikationen.parent / "changes"]


# [impl->req~KET-0012~1]
def naechste(kuerzel: str, legende: Legende | None, orte: list[Path]) -> str:
    """Die Kennung mit der nächsten freien Nummer des Kürzels, gezählt über jede ``.md``-Datei unter ``orte``."""
    if legende is None:
        raise KuerzelFehler(
            f"nachweis.toml hat keinen Abschnitt [{ABSCHNITT}] – ohne Legende gibt es keine Kürzel "
            "(Konventionen, Abschnitt 2)"
        )
    kuerzel = kuerzel.upper()
    bereiche = legende.bereiche
    if kuerzel not in bereiche:
        raise KuerzelFehler(f"Kürzel {kuerzel} steht nicht in der Legende ({', '.join(bereiche) or 'keine gültigen'})")
    hoechste = 0
    for ort in orte:
        if not ort.is_dir():
            continue
        for datei in sorted(ort.rglob("*.md")):
            for gefunden, nummer in NENNUNG.findall(datei.read_text(encoding="utf-8", errors="replace")):
                if gefunden == kuerzel:
                    hoechste = max(hoechste, int(nummer))
    if hoechste >= HOECHSTE_NUMMER:
        raise KuerzelFehler(f"Kürzel {kuerzel}: die Nummer {HOECHSTE_NUMMER} ist schon vergeben, es gibt keine freie mehr")
    return f"req~{kuerzel}-{hoechste + 1:04d}~1"
