"""Das Kundendokument: die Liste seiner Kennungen, der Abgleich mit den Kundenkennungen der Anforderungen und das
Ergebnis je Kennung (Konventionen, Abschnitt 13).

Die Liste ist eine CSV-Datei in UTF-8, mit oder ohne Byte-Order-Mark, mit Semikolon und Kopfzeile
``Kennung;Titel;Entfällt`` – so speichert Excel in deutscher Einstellung „CSV UTF-8“. Die Spalten zählen nach ihrem
Namen, nicht nach ihrer Position; ``Titel`` und ``Entfällt`` sind freiwillig, weitere Spalten werden übergangen. Ein
Text unter ``Entfällt`` ist der Grund, aus dem die Kennung bewusst nicht umgesetzt wird.

Eine Kennung der Liste, die weder entfällt noch von einer Anforderung aufgegriffen ist, ist ein offener Punkt: Die
Prüfung nennt sie als Hinweis, das Urteil „abgeschlossen“ zählt sie wie eine offene Anforderung.

Wahlweise nennt ``nicht_uebernommen`` eine zweite CSV-Datei im selben Format mit der Kopfzeile
``Kennung;Vorgabe;Grund``: Vorgaben des Kundendokuments, die bewusst keine Anforderung werden, etwa weil der
Auftraggeber sie einer späteren Phase zuordnet. Das Freigabedokument führt sie unter „Bewusst nicht übernommen“.
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from . import kennungen, matrix

if TYPE_CHECKING:
    from .matrix import Zeile

ABSCHNITT = "kundendokument"
SPALTE_KENNUNG, SPALTE_TITEL, SPALTE_ENTFAELLT = "Kennung", "Titel", "Entfällt"
SPALTE_VORGABE, SPALTE_GRUND = "Vorgabe", "Grund"
ENTFAELLT = "entfällt"
NICHT_AUFGEGRIFFEN = "nicht aufgegriffen"
# Ergebnisse der Matrix, das ungünstigste zuerst: Eine Kundenanforderung ist erst erfüllt, wenn alles erfüllt ist,
# was sie aufgreift.
RANG = (matrix.NICHT_ERFUELLT, matrix.NICHT_GEPRUEFT, matrix.BEGRUENDET, matrix.OPTIONAL, matrix.ERFUELLT)
OHNE_UTF8 = "ist nicht in UTF-8 gespeichert – in Excel als „CSV UTF-8 (durch Trennzeichen getrennt)“ speichern"


@dataclass(frozen=True)
class Einstellung:
    """Der Abschnitt ``[kundendokument]`` aus ``nachweis.toml``."""

    name: str
    liste: str  # Pfad der CSV-Datei, relativ zum Projektordner
    nicht_uebernommen: str = ""  # Pfad der CSV-Datei mit den bewusst nicht übernommenen Vorgaben; leer ohne Schlüssel


@dataclass(frozen=True)
class Vorgabe:
    """Eine Vorgabe des Kundendokuments, die bewusst keine Anforderung wird."""

    kennung: str  # leer, wenn die Vorgabe keine eigene Kennung hat
    vorgabe: str
    grund: str
    zeile: int = 0


@dataclass(frozen=True)
class Eintrag:
    kennung: str
    titel: str = ""
    entfaellt: str = ""  # Grund; leer, wenn die Kennung nicht entfällt
    zeile: int = 0  # Zeile in der CSV-Datei


@dataclass(frozen=True)
class Kundendokument:
    name: str
    datei: Path
    eintraege: tuple[Eintrag, ...]
    nicht_uebernommen: tuple[Vorgabe, ...] | None = None  # None ohne Schlüssel nicht_uebernommen

    def eintrag(self, kennung: str) -> Eintrag | None:
        return next((e for e in self.eintraege if e.kennung == kennung), None)


@dataclass(frozen=True)
class Zuordnung:
    """Eine Kennung des Kundendokuments mit den Anforderungen, die sie aufgreifen, und ihrem Ergebnis."""

    eintrag: Eintrag
    anforderungen: tuple[str, ...]  # Kennungen mit Revision, etwa ``req~SAF-0001~1``
    ergebnis: str  # ENTFAELLT, NICHT_AUFGEGRIFFEN, ein Ergebnis der Matrix oder leer (Freigabe: noch kein Ergebnis)

    @property
    def offen(self) -> bool:
        return self.ergebnis == NICHT_AUFGEGRIFFEN


@dataclass(frozen=True)
class Abdeckung:
    """Das Kundendokument und je Kennung, in der Reihenfolge der Liste, ihre Zuordnung."""

    name: str
    zeilen: tuple[Zuordnung, ...]
    nicht_uebernommen: tuple[Vorgabe, ...] | None = None  # None ohne Schlüssel nicht_uebernommen

    def nicht_aufgegriffen(self) -> list[Zuordnung]:
        return [z for z in self.zeilen if z.offen]

    def entfallen(self) -> list[Zuordnung]:
        return [z for z in self.zeilen if z.ergebnis == ENTFAELLT]


def aus_toml(inhalt: dict) -> Einstellung | None:
    """Der Abschnitt ``[kundendokument]``; None ohne Abschnitt."""
    abschnitt = inhalt.get(ABSCHNITT)
    if abschnitt is None:
        return None
    if not isinstance(abschnitt, dict):
        return Einstellung("", "")
    return Einstellung(
        name=str(abschnitt.get("name", "")).strip(),
        liste=str(abschnitt.get("liste", "")).strip(),
        nicht_uebernommen=str(abschnitt.get("nicht_uebernommen", "")).strip(),
    )


Zeilen = list[tuple[int, list[str]]]


def lies_csv(datei: Path, was: str, verlangt: tuple[str, ...], kopf_text: str) -> tuple[dict[str, int], Zeilen] | kennungen.Befund:
    """Kopf und Zeilen einer CSV-Datei in UTF-8 mit Semikolon; Spalten nach Namen. Leere Zeilen und „;;“, wie Excel
    sie am Ende schreibt, fallen weg. Ein Fehler der Datei oder eine fehlende verlangte Spalte ist ein Befund."""
    try:
        roh = datei.read_bytes()
    except OSError:
        return kennungen.Befund(datei, 0, f"{was} nicht gefunden")
    try:
        text = roh.decode("utf-8-sig")
    except UnicodeDecodeError as fehler:
        return kennungen.Befund(datei, roh[: fehler.start].count(b"\n") + 1, f"{was} {OHNE_UTF8}")
    leser = csv.reader(io.StringIO(text, newline=""), delimiter=";")
    try:
        kopf = [s.strip() for s in next(leser, [])]
        fehlend = [name for name in verlangt if name not in kopf]
        if fehlend:
            gefunden = ", ".join(f"„{s}“" for s in kopf if s) or "keine"
            spalten = " und ".join(f"„{s}“" for s in fehlend)
            return kennungen.Befund(
                datei, 1, f"Kopfzeile ohne Spalte {spalten} (gefunden: {gefunden}); erwartet ist {kopf_text} mit Semikolon"
            )
        spalte = {name: i for i, name in enumerate(kopf) if name}
        zeilen = [(leser.line_num, werte) for werte in leser if any(w.strip() for w in werte)]
    except csv.Error as fehler:
        return kennungen.Befund(datei, leser.line_num, f"keine gültige CSV-Datei ({fehler})")
    return spalte, zeilen


def spaltenwert(spalte: dict[str, int], werte: list[str], name: str) -> str:
    i = spalte.get(name)
    return " ".join(werte[i].split()) if i is not None and i < len(werte) else ""


# [impl->req~KUN-0002~1]
# [impl->req~KUN-0008~1]
def lies(einstellung: Einstellung, wurzel: Path, konfigdatei: Path) -> tuple[Kundendokument | None, list[kennungen.Befund]]:
    """Liest die Liste und, wenn eingestellt, die nicht übernommenen Vorgaben. Mit einem Befund gibt es kein
    Kundendokument: Ein Abgleich mit einer fehlerhaften Liste würde Lücken melden, die es nicht gibt, oder echte
    übersehen."""
    befunde: list[kennungen.Befund] = []
    if not einstellung.name:
        befunde.append(kennungen.Befund(konfigdatei, 0, "[kundendokument] nennt keinen Namen (name = \"…\")"))
    if not einstellung.liste:
        grund = (
            "[kundendokument] nennt nicht_uebernommen, aber keine Liste (liste = \"…\"); ohne Liste lassen sich die "
            "Kennungen nicht prüfen" if einstellung.nicht_uebernommen else "[kundendokument] nennt keine Liste (liste = \"…\")"
        )
        befunde.append(kennungen.Befund(konfigdatei, 0, grund))
        return None, befunde
    datei = wurzel / einstellung.liste
    gelesen = lies_csv(
        datei, "Liste des Kundendokuments", (SPALTE_KENNUNG,), f"{SPALTE_KENNUNG};{SPALTE_TITEL};{SPALTE_ENTFAELLT}"
    )
    if isinstance(gelesen, kennungen.Befund):
        return None, [*befunde, gelesen]
    spalte, zeilen = gelesen
    eintraege: list[Eintrag] = []
    erste_zeile: dict[str, int] = {}
    for zeile, werte in zeilen:
        kennung = spaltenwert(spalte, werte, SPALTE_KENNUNG)
        if not kennung:
            befunde.append(kennungen.Befund(datei, zeile, "leere Kennung"))
            continue
        if kennung in erste_zeile:
            befunde.append(kennungen.Befund(datei, zeile, f"Kennung {kennung} doppelt (zuerst in Zeile {erste_zeile[kennung]})"))
            continue
        erste_zeile[kennung] = zeile
        eintraege.append(Eintrag(kennung, spaltenwert(spalte, werte, SPALTE_TITEL), spaltenwert(spalte, werte, SPALTE_ENTFAELLT), zeile))
    vorgaben: tuple[Vorgabe, ...] | None = None
    if einstellung.nicht_uebernommen:
        vorgaben, weitere = lies_nicht_uebernommen(wurzel / einstellung.nicht_uebernommen, set(erste_zeile))
        befunde += weitere
    if befunde:
        return None, befunde
    return Kundendokument(einstellung.name, datei, tuple(eintraege), vorgaben), []


# [impl->req~KUN-0008~1]
def lies_nicht_uebernommen(datei: Path, kennungen_der_liste: set[str]) -> tuple[tuple[Vorgabe, ...], list[kennungen.Befund]]:
    """Die bewusst nicht übernommenen Vorgaben. Vorgabe und Grund sind Pflicht; eine Kennung darf fehlen, steht sie
    da, muss sie in der Liste des Kundendokuments stehen."""
    gelesen = lies_csv(
        datei, "Datei der nicht übernommenen Vorgaben", (SPALTE_VORGABE, SPALTE_GRUND),
        f"{SPALTE_KENNUNG};{SPALTE_VORGABE};{SPALTE_GRUND}",
    )
    if isinstance(gelesen, kennungen.Befund):
        return (), [gelesen]
    spalte, zeilen = gelesen
    befunde: list[kennungen.Befund] = []
    vorgaben: list[Vorgabe] = []
    for zeile, werte in zeilen:
        v = Vorgabe(*(spaltenwert(spalte, werte, s) for s in (SPALTE_KENNUNG, SPALTE_VORGABE, SPALTE_GRUND)), zeile)
        if not v.vorgabe:
            befunde.append(kennungen.Befund(datei, zeile, "leere Vorgabe"))
        if not v.grund:
            befunde.append(kennungen.Befund(datei, zeile, "kein Grund – ohne Grund ist es keine Entscheidung, sondern eine Lücke"))
        if v.kennung and v.kennung not in kennungen_der_liste:
            befunde.append(kennungen.Befund(datei, zeile, f"Kennung {v.kennung} steht nicht in der Liste des Kundendokuments"))
        vorgaben.append(v)
    return tuple(vorgaben), befunde


def _name(a: kennungen.Anforderung) -> str:
    return a.kennungen[0].removeprefix("req~") if len(a.kennungen) == 1 else f"„{a.titel}“"


# [impl->req~KUN-0003~1]
def abgleich(dokument: Kundendokument, anforderungen: list[kennungen.Anforderung]) -> tuple[list[kennungen.Befund], list[Eintrag]]:
    """Befunde für Kundenkennungen, die nicht in der Liste stehen oder dort entfallen, und die Einträge der Liste,
    die weder entfallen noch von einer Anforderung aufgegriffen sind."""
    befunde: list[kennungen.Befund] = []
    aufgegriffen: set[str] = set()
    for a in anforderungen:
        for k in a.kundenkennungen:
            eintrag = dokument.eintrag(k)
            if eintrag is None:
                befunde.append(kennungen.Befund(
                    a.datei, a.zeile,
                    f"Anforderung {_name(a)}: Kundenkennung {k} steht nicht im Kundendokument „{dokument.name}“ "
                    f"({dokument.datei.name})",
                ))
            elif eintrag.entfaellt:
                befunde.append(kennungen.Befund(
                    a.datei, a.zeile,
                    f"Anforderung {_name(a)}: Kundenkennung {k} entfällt laut Kundendokument „{dokument.name}“ "
                    f"(Grund: {eintrag.entfaellt}) – Zeile Kundenkennung oder Liste anpassen",
                ))
            else:
                aufgegriffen.add(k)
    offen = [e for e in dokument.eintraege if not e.entfaellt and e.kennung not in aufgegriffen]
    return befunde, offen


def eintrag_text(e: Eintrag) -> str:
    return f"{e.kennung} ({e.titel})" if e.titel else e.kennung


# [impl->req~KUN-0003~1]
def hinweis(dokument: Kundendokument, offen: list[Eintrag]) -> str:
    """Der Hinweis der Prüfung zu nicht aufgegriffenen Kennungen; er ändert ihr Ergebnis nicht."""
    anzahl = "1 Kennung" if len(offen) == 1 else f"{len(offen)} Kennungen"
    return (
        f"Kundendokument „{dokument.name}“: {anzahl} von keiner Anforderung aufgegriffen – "
        + ", ".join(eintrag_text(e) for e in offen)
        + ". Bis zur Abnahme aufgreifen oder in der Liste mit Grund als entfallen markieren."
    )


# [impl->req~KUN-0006~1]
def ergebnis(eintrag: Eintrag, ergebnisse: list[str]) -> str:
    """„entfällt“, „nicht aufgegriffen“ oder das ungünstigste Ergebnis der aufgreifenden Anforderungen. Ein
    unbekanntes Ergebnis gilt als das ungünstigste."""
    if eintrag.entfaellt:
        return ENTFAELLT
    if not ergebnisse:
        return NICHT_AUFGEGRIFFEN
    return min(ergebnisse, key=lambda e: RANG.index(e) if e in RANG else -1)


# [impl->req~KUN-0004~1]
# [impl->req~KUN-0006~1]
def abdeckung(dokument: Kundendokument, zeilen: list[Zeile]) -> Abdeckung:
    """Die Zuordnung aus den Zeilen der Matrix, also mit dem Ergebnis desselben Laufs."""
    eintraege = []
    for e in dokument.eintraege:
        greifen = [z for z in zeilen if e.kennung in z.kundenkennungen] if not e.entfaellt else []
        eintraege.append(Zuordnung(
            e, tuple(f"{z.kennung}~{z.revision}" for z in greifen), ergebnis(e, [z.ergebnis for z in greifen])
        ))
    return Abdeckung(dokument.name, tuple(eintraege))


# [impl->req~KUN-0007~1]
# [impl->req~KUN-0009~1]
def abdeckung_der_freigabe(dokument: Kundendokument, anforderungen: list[kennungen.Anforderung]) -> Abdeckung:
    """Die Zuordnung für das Freigabedokument: ohne Ergebnis, nur entfallen und nicht aufgegriffen stehen fest."""
    eintraege = []
    for e in dokument.eintraege:
        greifen = [a.kennungen[0] for a in anforderungen if len(a.kennungen) == 1 and e.kennung in a.kundenkennungen]
        if e.entfaellt:
            eintraege.append(Zuordnung(e, (), ENTFAELLT))
        else:
            eintraege.append(Zuordnung(e, tuple(greifen), "" if greifen else NICHT_AUFGEGRIFFEN))
    return Abdeckung(dokument.name, tuple(eintraege), dokument.nicht_uebernommen)
