"""Bilder in Anforderungen: wo die Datei liegt, ob das Freigabedokument sie zeigen kann und welchen Inhalt sie hat.

Eine Anforderung nennt ein Bild wie in Markdown, ``![Beschreibung](Pfad)``, der Pfad gilt ab dem Ordner der
Spezifikation (``kennungen.Bild``). Ob zwei Bilder gleich sind, entscheidet die Objektkennung von Git über den Inhalt.
"""

from __future__ import annotations

import hashlib
import posixpath
import re
from collections.abc import Callable, Iterable
from dataclasses import replace
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import unquote

from .gestaltung import JPG, PNG
from .kennungen import Anforderung, Befund, Bild, bilder_in
from .stand import GitLauf, lies_objekte_roh

if TYPE_CHECKING:
    from reportlab.lib.utils import ImageReader

ADRESSE = re.compile(r"[A-Za-z][A-Za-z0-9+.-]+:|//")  # ein einzelner Buchstabe wäre ein Laufwerk
AUSRICHTUNG = 0x0112  # EXIF-Angabe: 1 ist aufrecht, 2 bis 8 gedreht oder gespiegelt
JE_AUFRUF = 100  # Pfade je Git-Aufruf; Windows begrenzt die Länge einer Befehlszeile


def ort(a: Anforderung, bild: Bild, wurzel: Path) -> str | None:
    """Die Datei des Bilds als Pfad im Repository, mit „/“. None: Sie läge außerhalb, oder es ist eine Webadresse."""
    if ADRESSE.match(bild.pfad):
        return None
    ordner = a.datei.parent
    if ordner.is_relative_to(wurzel):  # im Arbeitsverzeichnis; aus einem Git-Stand gelesen ist der Pfad schon relativ
        ordner = ordner.relative_to(wurzel)
    pfad = posixpath.normpath(posixpath.join(ordner.as_posix(), unquote(bild.pfad)))
    return None if pfad == ".." or pfad.startswith(("../", "/")) else pfad


def orte(a: Anforderung, wurzel: Path) -> list[str | None]:
    return [ort(a, b, wurzel) for b in a.teile.bilder]


# [impl->req~ABN-0022~1]
def lies(daten: bytes) -> ImageReader | None:
    """Das Bild, wie es ein Betrachter zeigt: gedreht nach der Angabe der Kamera, Durchsichtiges weiß. None, wenn es kein
    lesbares PNG oder JPG ist."""
    if not daten.startswith((PNG, JPG)):
        return None
    from PIL import Image, ImageOps
    from reportlab.lib.utils import ImageReader

    try:
        bild = Image.open(BytesIO(daten))
        bild.load()  # erst hier fällt eine abgeschnittene Datei auf
        if bild.getexif().get(AUSRICHTUNG, 1) in range(2, 9):
            bild = ImageOps.exif_transpose(bild)
            if daten.startswith(JPG):
                gedreht = BytesIO()
                bild.save(gedreht, "JPEG", quality=95)
                daten = gedreht.getvalue()
        if daten.startswith(JPG):
            return ImageReader(BytesIO(daten))  # so bettet ReportLab die Datei ein, ohne sie neu zu packen
        if bild.mode.startswith("I"):  # 16 Bit je Bildpunkt; ohne Umrechnung würde alles Hellere als 255 weiß
            bild = bild.point(lambda wert: wert * (1 / 256)).convert("L")
        if bild.has_transparency_data:
            farbig = bild.convert("RGBA")
            bild = Image.alpha_composite(Image.new("RGBA", farbig.size, "white"), farbig).convert("RGB")
        return ImageReader(bild)
    except Exception:  # ReportLab und Pillow werfen je nach Schaden verschiedene Fehler
        return None


# ------------------------------------------------------------------------------------------------ Prüfung

EIGENE_ZEILE = "ein Bild steht in einer eigenen Zeile der Aussage, vor dem ersten Szenario: ![Beschreibung](Pfad)"


def _ignoriert(git: GitLauf, pfade: Iterable[str]) -> set[str]:
    """Welche der Dateien Git ignoriert; was schon eingecheckt ist, zählt nicht. Ohne Git-Repository keine."""
    alle = list(dict.fromkeys(pfade))
    treffer: set[str] = set()
    for i in range(0, len(alle), JE_AUFRUF):
        lauf = git(["-c", "core.quotePath=false", "check-ignore", "--", *alle[i:i + JE_AUFRUF]])
        treffer |= set(lauf.stdout.splitlines()) if lauf.returncode == 0 else set()
    return treffer


def _mangel(bild: Bild, pfad: str | None, wurzel: Path) -> str | None:
    """Warum das Freigabedokument dieses Bild nicht zeigen kann; None, wenn nichts dagegen spricht."""
    if ADRESSE.match(bild.pfad):
        return f"„{bild.pfad}“ ist eine Webadresse; das Bild muss als Datei im Repository liegen"
    datei = wurzel / pfad if pfad is not None else None
    if datei is None or not datei.resolve().is_relative_to(wurzel.resolve()):
        return f"„{bild.pfad}“ liegt außerhalb des Repositorys"
    if "\\" in bild.pfad or not datei.is_file():
        return f"„{bild.pfad}“ nicht gefunden; der Pfad gilt ab dem Ordner der Spezifikation und trennt mit „/“"
    if lies(datei.read_bytes()) is None:
        return f"„{bild.pfad}“ ist kein lesbares Bild; erlaubt sind PNG und JPG"
    return None


# [impl->req~KET-0014~1]
def pruefe(anforderungen: list[Anforderung], wurzel: Path, git: GitLauf) -> list[Befund]:
    """Jedes Bild, das im Freigabedokument fehlen würde. Eine Webadresse wird nicht abgerufen."""
    befunde: list[Befund] = []
    vorhanden: list[tuple[Anforderung, Bild, str]] = []
    for a in anforderungen:
        def melde(text: str, a: Anforderung = a) -> None:
            befunde.append(Befund(a.datei, a.zeile, f"{a.bezeichnung}: {text}"))

        for fund in (*bilder_in(a.titel)[1], *a.teile.bilder_woanders):
            melde(f"{fund} – {EIGENE_ZEILE}")
        for bild in a.teile.bilder:
            if not bild.beschreibung:
                melde(f"Bild „{bild.pfad}“ hat keine Beschreibung; sie steht im Dokument unter dem Bild")
            pfad = ort(a, bild, wurzel)
            mangel = _mangel(bild, pfad, wurzel)
            if mangel:
                melde(f"Bild {mangel}")
            elif pfad is not None:
                vorhanden.append((a, bild, pfad))
    ignoriert = _ignoriert(git, (pfad for _, _, pfad in vorhanden)) if vorhanden else set()
    befunde += [
        Befund(a.datei, a.zeile, f"{a.bezeichnung}: Bild „{bild.pfad}“ wird von Git ignoriert und fehlte in der Baseline")
        for a, bild, pfad in vorhanden if pfad in ignoriert
    ]
    return befunde


# ------------------------------------------------------------------------------------------------ Vergleich und Inhalt


def _objektkennungen(git: GitLauf, wurzel: Path, pfade: list[str]) -> dict[str, str]:
    """Die Kennung, unter der Git den Inhalt jeder Datei führte, mit den Umwandlungen aus ``.gitattributes``."""
    ergebnis: dict[str, str] = {}
    for i in range(0, len(pfade), JE_AUFRUF):
        teil = pfade[i:i + JE_AUFRUF]
        lauf = git(["hash-object", "--", *teil])
        kennungen = lauf.stdout.split()
        if lauf.returncode != 0 or len(kennungen) != len(teil):  # etwa ohne das Programm für Git LFS
            inhalte_ = [(wurzel / pfad).read_bytes() for pfad in teil]
            kennungen = [hashlib.sha1(b"blob %d\0" % len(x) + x).hexdigest() for x in inhalte_]
        ergebnis |= zip(teil, kennungen)
    return ergebnis


def mit_bildkennungen(
    anforderungen: list[Anforderung], wurzel: Path, kennung: Callable[[list[str]], dict[str, str]]
) -> list[Anforderung]:
    """Dieselben Anforderungen, jede mit den Objektkennungen ihrer Bilder; eine fehlende Datei hat eine leere.
    ``kennung`` ermittelt sie zu den Pfaden im Repository."""
    je_anforderung = [orte(a, wurzel) for a in anforderungen]
    pfade = list(dict.fromkeys(pfad for liste in je_anforderung for pfad in liste if pfad is not None))
    bekannt = kennung(pfade) if pfade else {}
    return [
        replace(a, bildkennungen=tuple(bekannt.get(pfad or "", "") for pfad in liste)) if liste else a
        for a, liste in zip(anforderungen, je_anforderung)
    ]


# [impl->req~ABN-0004~4]
def im_arbeitsverzeichnis(anforderungen: list[Anforderung], wurzel: Path, git: GitLauf) -> list[Anforderung]:
    """Mit den Objektkennungen der Bilder, wie sie jetzt im Arbeitsverzeichnis liegen."""
    return mit_bildkennungen(
        anforderungen, wurzel, lambda pfade: _objektkennungen(git, wurzel, [x for x in pfade if (wurzel / x).is_file()])
    )


# [impl->req~ABN-0023~1]
def inhalte(wurzel: Path, neu: list[Anforderung], alt: list[Anforderung]) -> dict[str, bytes]:
    """Inhalt jedes Bilds beider Stände nach seiner Objektkennung: der aktuelle aus dem Arbeitsverzeichnis, der frühere
    aus Git, wenn er ein anderer ist."""
    ergebnis: dict[str, bytes] = {}
    for a in neu:
        for pfad, kennung in zip(orte(a, wurzel), a.bildkennungen):
            if pfad is not None and kennung and kennung not in ergebnis:
                ergebnis[kennung] = (wurzel / pfad).read_bytes()
    fehlt = (k for a in alt for k in a.bildkennungen if k and k not in ergebnis)
    return ergebnis | lies_objekte_roh(wurzel, fehlt)
