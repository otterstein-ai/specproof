"""Das Glossar: Begriffe, unter denen Auftraggeber und Auftragnehmer dasselbe verstehen und die der Auftraggeber mit
der Freigabe bestätigt (Konventionen, Abschnitt 18).

Der Abschnitt ``[glossar]`` in ``nachweis.toml`` nennt mit ``datei`` eine Markdown-Datei; gelesen wird ihre erste
Tabelle mit den Pflichtspalten ``Begriff`` und ``Bedeutung``, dazu wahlweise ``Kundenwort`` und ``Bezug``.

    | Begriff | Bedeutung | Kundenwort | Bezug |
    |---|---|---|---|
    | Alarm | Die Statusleuchte ist rot, bis die Temperatur wieder unter der Grenze liegt. | Warnung | SAF-0001 |

Der Begriff selbst ist der Schlüssel; Groß- und Kleinschreibung und mehrfache Leerzeichen zählen dabei nicht.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from pathlib import Path

from . import kennungen, tabellen
from .stand import GitLauf

ABSCHNITT = "glossar"
SPALTE_BEGRIFF, SPALTE_BEDEUTUNG, SPALTE_KUNDENWORT, SPALTE_BEZUG = "Begriff", "Bedeutung", "Kundenwort", "Bezug"
PFLICHT = (SPALTE_BEGRIFF, SPALTE_BEDEUTUNG)
REVISION_GLEICH, NEUE_ANFORDERUNG = "Revision gleich", "neu"


class GlossarFehler(ValueError):
    """Das Glossar hat Befunde; ein Freigabedokument entsteht damit nicht."""

    def __init__(self, befunde: list[kennungen.Befund]):
        super().__init__("; ".join(str(b) for b in befunde))
        self.befunde = befunde


@dataclass(frozen=True)
class Einstellung:
    """Der Abschnitt ``[glossar]`` aus ``nachweis.toml``."""

    datei: str  # Pfad der Markdown-Datei, relativ zum Projektordner; leer, wenn er fehlt
    fehler: str = ""


@dataclass(frozen=True)
class Begriff:
    begriff: str
    bedeutung: str
    kundenwort: str = ""  # wie der Auftraggeber dazu sagt; leer, wenn er es auch so nennt
    bezug: tuple[str, ...] = ()  # leer heißt: gilt allgemein
    zeile: int = 0

    @property
    def schluessel(self) -> str:
        return self.begriff.casefold()


@dataclass(frozen=True)
class Glossar:
    datei: Path
    begriffe: tuple[Begriff, ...]

    def sortiert(self) -> list[Begriff]:
        return sorted(self.begriffe, key=lambda b: ordnung(b.begriff))


def ordnung(begriff: str) -> tuple[str, str]:
    """Alphabetisch wie im Wörterbuch: Umlaute wie der Grundbuchstabe, ß wie ss."""
    klein = begriff.casefold()
    return "".join(z for z in unicodedata.normalize("NFKD", klein) if not unicodedata.combining(z)), klein


# [impl->req~GLO-0001~1]
def aus_toml(inhalt: dict) -> Einstellung | None:
    """Der Abschnitt ``[glossar]``; None ohne Abschnitt."""
    abschnitt = inhalt.get(ABSCHNITT)
    if abschnitt is None:
        return None
    if not isinstance(abschnitt, dict):
        return Einstellung("", "[glossar] ist kein Abschnitt")
    return Einstellung(str(abschnitt.get("datei", "")).strip())


# ---------------------------------------------------------------- Lesen und prüfen


# [impl->req~GLO-0001~1]
# [impl->req~GLO-0002~1]
def lies_text(text: str, datei: Path) -> tuple[Glossar | None, list[kennungen.Befund]]:
    """Die Begriffe der ersten Tabelle mit beiden Pflichtspalten und die Befunde zu ihren Einträgen."""
    zeilen, befunde = tabellen.lies_zeilen(text, datei, PFLICHT)
    if zeilen is None:
        return None, befunde
    begriffe: list[Begriff] = []
    erste_zeile: dict[str, int] = {}
    for z in zeilen:
        b = Begriff(z[SPALTE_BEGRIFF], z[SPALTE_BEDEUTUNG], z[SPALTE_KUNDENWORT], z.liste(SPALTE_BEZUG), z.nummer)
        if not b.begriff:
            befunde.append(kennungen.Befund(datei, z.nummer, "leerer Begriff"))
        elif b.schluessel in erste_zeile:
            befunde.append(kennungen.Befund(
                datei, z.nummer, f"Begriff „{b.begriff}“ doppelt (zuerst in Zeile {erste_zeile[b.schluessel]})"
            ))
        else:
            erste_zeile[b.schluessel] = z.nummer
        if not b.bedeutung:
            befunde.append(kennungen.Befund(datei, z.nummer, f"{b.begriff or f'Zeile {z.nummer}'}: leere Bedeutung"))
        begriffe.append(b)
    return Glossar(datei, tuple(begriffe)), befunde


# [impl->req~GLO-0002~1]
def lies_und_pruefe(
    einstellung: Einstellung, wurzel: Path, konfigdatei: Path, anforderungen: list[kennungen.Anforderung],
    kunden: set[str] | None,
) -> tuple[Glossar | None, list[kennungen.Befund]]:
    """Das Glossar mit allen Befunden: Abschnitt, Datei, Einträge und Bezüge. ``kunden`` wie in der Klärungsliste."""
    if not einstellung.datei:
        grund = einstellung.fehler or '[glossar] nennt keine Datei (datei = "…")'
        return None, [kennungen.Befund(konfigdatei, 0, grund)]
    datei = wurzel / einstellung.datei
    text = tabellen.lies_datei(datei, "Glossar")
    if isinstance(text, kennungen.Befund):
        return None, [text]
    glossar, befunde = lies_text(text, datei)
    if glossar is not None:
        eintraege = [(b.begriff, b.zeile, b.bezug) for b in glossar.begriffe]
        befunde += tabellen.pruefe_bezuege(datei, eintraege, tabellen.titel_der_anforderungen(anforderungen), kunden)
    return glossar, befunde


# [impl->req~GLO-0004~1]
def glossar_im_stand(git: GitLauf, stand: str) -> Glossar | None:
    """Das Glossar im Git-Stand ``stand``; None, wenn es dort keines gab oder es nicht lesbar ist."""

    def datei(inhalt: dict) -> str:
        einstellung = aus_toml(inhalt)
        return einstellung.datei if einstellung is not None else ""

    gelesen = tabellen.text_im_stand(git, stand, datei)
    return lies_text(*gelesen)[0] if gelesen is not None else None


# ---------------------------------------------------------------- Freigabedokument


@dataclass(frozen=True)
class Betroffen:
    """Ein Bezug eines geänderten Begriffs."""

    bezug: str
    revision: str  # „Rev. 1 → Rev. 2“, „Revision gleich“ oder „neu“; leer bei einer Kennung des Kundendokuments


@dataclass(frozen=True)
class Geaendert:
    alt: Begriff
    neu: Begriff
    betroffen: tuple[Betroffen, ...] = ()  # leer heißt: gilt allgemein


@dataclass(frozen=True)
class Aenderungen:
    von: str
    neu: tuple[Begriff, ...] = ()
    geaendert: tuple[Geaendert, ...] = ()
    entfallen: tuple[Begriff, ...] = ()
    unveraendert: int = 0
    ohne_glossar: bool = False  # In der vorigen Baseline gab es noch keines: Alle Begriffe sind neu.

    @property
    def leer(self) -> bool:
        return not (self.neu or self.geaendert or self.entfallen or self.ohne_glossar)


@dataclass(frozen=True)
class Freigabeteil:
    """Was das Freigabedokument aus dem Glossar zeigt."""

    begriffe: tuple[Begriff, ...]  # alphabetisch
    aenderungen: Aenderungen | None = None  # None beim ersten Freigabedokument


def _revisionen(anforderungen: list[kennungen.Anforderung]) -> dict[str, str]:
    """Kurzname → Revision jeder gültigen Anforderung."""
    einzeln = [a.kennungen[0] for a in anforderungen if len(a.kennungen) == 1]
    return {kennungen.kurzname(k): k.rsplit("~", 1)[1] for k in einzeln}


def _betroffen(bezug: str, vorher: dict[str, str], jetzt: dict[str, str]) -> Betroffen:
    if bezug not in jetzt:
        return Betroffen(bezug, "")
    if bezug not in vorher:
        return Betroffen(bezug, NEUE_ANFORDERUNG)
    if vorher[bezug] == jetzt[bezug]:
        return Betroffen(bezug, REVISION_GLEICH)
    return Betroffen(bezug, f"Rev. {vorher[bezug]} → Rev. {jetzt[bezug]}")


# [impl->req~GLO-0004~1]
def vergleiche(
    alt: Glossar | None, neu: Glossar, von: str, frueher: list[kennungen.Anforderung], anforderungen: list[kennungen.Anforderung]
) -> Aenderungen:
    """Neue, geänderte und entfallene Begriffe gegenüber der Baseline ``von``, je alphabetisch. Geändert heißt: andere
    Bedeutung oder anderes Kundenwort; die Spalte ``Bezug`` zählt nicht. ``frueher`` sind die Anforderungen der
    Baseline, aus denen die alten Revisionen kommen."""
    if alt is None:
        return Aenderungen(von, ohne_glossar=bool(neu.begriffe))
    davor = {b.schluessel: b for b in alt.begriffe}
    danach = {b.schluessel: b for b in neu.begriffe}
    vorher, jetzt = _revisionen(frueher), _revisionen(anforderungen)
    gemeinsam = [(davor[b.schluessel], b) for b in neu.sortiert() if b.schluessel in davor]
    geaendert = [(a, b) for a, b in gemeinsam if (a.bedeutung, a.kundenwort) != (b.bedeutung, b.kundenwort)]
    return Aenderungen(
        von,
        neu=tuple(b for b in neu.sortiert() if b.schluessel not in davor),
        geaendert=tuple(Geaendert(a, b, tuple(_betroffen(x, vorher, jetzt) for x in b.bezug)) for a, b in geaendert),
        entfallen=tuple(b for b in alt.sortiert() if b.schluessel not in danach),
        unveraendert=len(gemeinsam) - len(geaendert),
    )


# [impl->req~GLO-0003~1]
def satz_der_ersten_seite(anzahl: int) -> str:
    """„12 Begriffe gelten mit dieser Freigabe als bestätigt.“"""
    if anzahl == 1:
        return "1 Begriff gilt mit dieser Freigabe als bestätigt."
    return f"{anzahl} Begriffe gelten mit dieser Freigabe als bestätigt."


def aenderungen_text(a: Aenderungen) -> str:
    """„1 neu, 1 geändert, 0 entfallen, 3 unverändert“."""
    return f"{len(a.neu)} neu, {len(a.geaendert)} geändert, {len(a.entfallen)} entfallen, {a.unveraendert} unverändert"


def ohne_glossar_text(a: Aenderungen) -> str:
    return f"In {a.von} gab es noch kein Glossar; alle Begriffe sind neu."
