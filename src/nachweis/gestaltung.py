"""Gestaltung der Dokumente als PDF aus ``nachweis.toml``: Logos und eigene Kopf- und Fußzeile für alle Dokumente,
drei Schalter für das Prüfzeugnis.

    [projekt]
    logo_auftraggeber  = "nachweis/logos/muster-gmbh.png"   # PNG oder JPG, Pfad ab der Wurzel
    logo_auftragnehmer = "nachweis/logos/beispiel.png"
    kopfzeile          = ""   # eine Zeile Klartext auf jeder Seite jedes Dokuments, höchstens 100 Zeichen
    fusszeile          = ""

    [pruefzeugnis]
    nach_bereich = true    # Übersicht nach Bereich gruppieren; wirkt nur mit Legende [kuerzel]
    einzelheiten = true    # Teil „Anforderungen im Einzelnen“
    interne      = true    # false: Auszug ohne Anforderungen mit „Sichtbarkeit: intern“ (Bericht und PDF)

Bis auf ``interne`` steht nichts davon im Bericht: Mit und ohne Gestaltung hat er dieselbe Prüfsumme. ``pruefe`` liefert die Befunde
für ``python -m nachweis pruefen``; ``anwenden`` liefert die Gestaltung für die PDF ohne fehlerhafte Angaben und
nennt dazu die Gründe – eine fehlerhafte Einstellung lässt die Abnahme nicht scheitern.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path

from .kennungen import Befund

ABSCHNITT = "pruefzeugnis"
LOGOS = ("logo_auftraggeber", "logo_auftragnehmer")  # im Abschnitt [projekt]
ZEILEN = ("kopfzeile", "fusszeile")  # im Abschnitt [projekt]
SCHALTER = ("nach_bereich", "einzelheiten", "interne")
SCHLUESSEL = SCHALTER  # die Schlüssel von [pruefzeugnis]
HOECHSTENS_ZEICHEN = 100
# Kennung am Dateianfang: PNG nach ISO/IEC 15948, JPEG (JFIF, Exif und roh) mit dem Marker SOI und einem weiteren.
PNG = b"\x89PNG\r\n\x1a\n"
JPG = b"\xff\xd8\xff"


@dataclass(frozen=True)
class Einstellungen:
    """Die Werte, wie sie in ``nachweis.toml`` stehen – auch falsche, die ``pruefe`` meldet."""

    logo_auftraggeber: object = ""
    logo_auftragnehmer: object = ""
    kopfzeile: object = ""
    fusszeile: object = ""
    nach_bereich: object = True
    einzelheiten: object = True
    interne: object = True
    tabelle: bool = True  # False, wenn ``pruefzeugnis`` in der Datei keine Tabelle ist
    unbekannt: tuple[str, ...] = ()  # Schlüssel in [pruefzeugnis], die es nicht gibt


@dataclass(frozen=True)
class Gestaltung:
    """Geprüfte Gestaltung der Dokumente; ``None`` heißt: kein Logo."""

    logo_auftraggeber: Path | None = None
    logo_auftragnehmer: Path | None = None
    kopfzeile: str = ""
    fusszeile: str = ""
    nach_bereich: bool = True
    einzelheiten: bool = True
    interne: bool = True


def aus_toml(inhalt: dict) -> Einstellungen:
    """Die Einstellungen aus dem gelesenen Inhalt von ``nachweis.toml``; Vorgaben für alles, was fehlt."""
    projekt = inhalt.get("projekt", {})
    projekt = projekt if isinstance(projekt, dict) else {}
    roh = inhalt.get(ABSCHNITT, {})
    tabelle = isinstance(roh, dict)
    roh = roh if tabelle else {}
    vorgabe = Einstellungen()
    return Einstellungen(
        **{s: projekt.get(s, getattr(vorgabe, s)) for s in (*LOGOS, *ZEILEN)},
        **{s: roh.get(s, getattr(vorgabe, s)) for s in SCHLUESSEL},
        tabelle=tabelle,
        unbekannt=tuple(sorted(str(k) for k in roh if k not in SCHLUESSEL)),
    )


def _logo(wert: object, wurzel: Path) -> tuple[Path | None, str | None]:
    """(Pfad, None) bei einem brauchbaren Logo; (None, Grund) bei einem Fehler; (None, None) ohne Logo."""
    if not isinstance(wert, str):
        return None, "muss ein Pfad als Text sein"
    if not wert.strip():
        return None, None
    datei = wurzel / wert.strip()
    if not datei.is_file():
        return None, f"Logo „{wert}“ nicht gefunden"
    with datei.open("rb") as f:
        anfang = f.read(len(PNG))
    if not (anfang.startswith(PNG) or anfang.startswith(JPG)):
        return None, f"Logo „{wert}“ ist kein PNG oder JPG"
    return datei, None


def _zeile_text(wert: object) -> tuple[str, str | None]:
    if not isinstance(wert, str):
        return "", "muss Text sein"
    if "\n" in wert or "\r" in wert:
        return "", "enthält einen Zeilenumbruch; erlaubt ist eine Zeile"
    if len(wert) > HOECHSTENS_ZEICHEN:
        return "", f"hat {len(wert)} Zeichen, höchstens {HOECHSTENS_ZEICHEN}"
    return wert.strip(), None


def _bewerte(e: Einstellungen, wurzel: Path) -> tuple[Gestaltung, list[tuple[str, str, str]]]:
    """Die Gestaltung ohne fehlerhafte Angaben und je Fehler (Abschnitt, Schlüssel, Grund)."""
    fehler: list[tuple[str, str, str]] = []
    if not e.tabelle:
        fehler.append((ABSCHNITT, "", f"„{ABSCHNITT}“ muss ein Abschnitt [{ABSCHNITT}] sein"))
    werte: dict[str, object] = {}
    for s in LOGOS:
        werte[s], grund = _logo(getattr(e, s), wurzel)
        if grund:
            fehler.append(("projekt", s, f"„{s}“: {grund}"))
    for s in ZEILEN:
        werte[s], grund = _zeile_text(getattr(e, s))
        if grund:
            fehler.append(("projekt", s, f"„{s}“ {grund}"))
    for s in SCHALTER:
        wert = getattr(e, s)
        if isinstance(wert, bool):
            werte[s] = wert
        else:
            werte[s] = getattr(Gestaltung(), s)
            fehler.append((ABSCHNITT, s, f"„{s}“ muss true oder false sein, ist {wert!r}"))
    return Gestaltung(**werte), fehler


def _zeile(text: str, abschnitt: str, schluessel: str) -> int:
    """Zeile des Schlüssels im Abschnitt, sonst die Zeile des Abschnitts, sonst 1 – ``tomllib`` nennt keine Zeilen."""
    zeilen = text.splitlines()
    kopf_muster = re.compile(rf"^\s*\[\s*{re.escape(abschnitt)}\s*\]\s*(#.*)?$")
    kopf = next((i for i, z in enumerate(zeilen, start=1) if kopf_muster.match(z)), None)
    if kopf is None:
        return 1
    if schluessel:
        eintrag = re.compile(rf"^\s*[\"']?{re.escape(schluessel)}[\"']?\s*=")
        for nummer in range(kopf + 1, len(zeilen) + 1):
            if re.match(r"^\s*\[", zeilen[nummer - 1]):
                break
            if eintrag.match(zeilen[nummer - 1]):
                return nummer
    return kopf


# [impl->req~PRZ-0009~2]
def pruefe(e: Einstellungen, wurzel: Path, datei: Path) -> list[Befund]:
    """Befunde zu den Einstellungen der Dokumente, mit Datei und Zeile."""
    _, fehler = _bewerte(e, wurzel)
    text = datei.read_text(encoding="utf-8") if datei.is_file() else ""
    return [Befund(datei, _zeile(text, abschnitt, s), grund) for abschnitt, s, grund in fehler]


def hinweise(e: Einstellungen) -> list[str]:
    """Unbekannte Schlüssel in [pruefzeugnis] – vermutlich vertippt; sie ändern das Ergebnis nicht."""
    return [
        f"Unbekannte Einstellung „{s}“ in [{ABSCHNITT}]; bekannt sind {', '.join(SCHLUESSEL)}" for s in e.unbekannt
    ]


# [impl->req~PRZ-0009~2]
def anwenden(e: Einstellungen, wurzel: Path) -> tuple[Gestaltung, list[str]]:
    """Die Gestaltung der Dokumente; fehlerhafte Angaben fallen weg, die Gründe stehen in der Liste."""
    gestaltung, fehler = _bewerte(e, wurzel)
    gruende = [grund for _, _, grund in fehler]
    for s in LOGOS:  # Die Kennung am Anfang passt; ob sich das Bild lesen lässt, zeigt erst ReportLab.
        datei = getattr(gestaltung, s)
        if datei is not None and not _lesbar(datei):
            gestaltung = replace(gestaltung, **{s: None})
            gruende.append(f"„{s}“: Logo „{getattr(e, s)}“ lässt sich nicht lesen")
    return gestaltung, [f"{grund} – die Dokumente entstehen ohne diese Angabe" for grund in gruende]


def _lesbar(datei: Path) -> bool:
    from reportlab.lib.utils import ImageReader

    try:
        breite, hoehe = ImageReader(str(datei)).getSize()
    except Exception:  # ReportLab und Pillow werfen je nach Schaden verschiedene Fehler
        return False
    return breite > 0 and hoehe > 0
