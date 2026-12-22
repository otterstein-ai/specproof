"""Wo im Projekt liegt, was ein Mensch oder ``nachweis`` anlegt: Nachweise, Freigaben und Konventionen.

``nachweis.toml`` nennt die Pfade. Ohne die Schlüssel gelten die Vorgaben von vor 1.12.0; sie bleiben, damit ein
bestehendes Projekt seine Ordner behält. Neue Projekte bekommen mit der Vorlage alles unter ``nachweis/`` (``NEU``).
"""

from __future__ import annotations

import posixpath
import tomllib
from dataclasses import dataclass
from pathlib import Path

KONFIGDATEI = "nachweis.toml"


class PfadFehler(ValueError):
    """``nachweis.toml`` ist nicht lesbar; die Pfade sind dann unbekannt."""


def posix(pfad: str) -> str:
    """Ein Pfad aus ``nachweis.toml`` in einheitlicher Form: Schrägstriche, ohne ``./`` und ohne Strich am Ende."""
    return posixpath.normpath(pfad.strip().replace("\\", "/"))


@dataclass(frozen=True)
class Pfade:
    nachweise: str = "nachweise"
    freigaben: str = "freigaben"
    konventionen: str = "docs/konventionen.md"

    @property
    def ordner(self) -> str:
        """Der Ordner der Konventionen mit Schrägstrich, etwa ``nachweis/``; leer im Wurzelordner. Dort schlagen Skill
        und Meldungen weitere Dateien vor, etwa die Klärungsliste. Teilt das Projekt seine Konventionen mit anderen und
        liegen sie deshalb außerhalb, zählt der Ordner über den Nachweisen."""
        eltern = posixpath.dirname(self.konventionen)
        if posixpath.isabs(eltern) or eltern.split("/")[0] == ".." or ":" in eltern:
            eltern = posixpath.dirname(self.nachweise)
        return f"{eltern}/" if eltern else ""

    def setze_ein(self, text: str) -> str:
        """Ersetzt die Platzhalter einer Vorlage; Ordner enden mit einem Schrägstrich."""
        for platzhalter, wert in (
            ("{{NACHWEISE}}", f"{self.nachweise}/"),
            ("{{FREIGABEN}}", f"{self.freigaben}/"),
            ("{{KONVENTIONEN}}", self.konventionen),
            ("{{ORDNER}}", self.ordner),
        ):
            text = text.replace(platzhalter, wert)
        return text


VORGABE = Pfade()
NEU = Pfade("nachweis/nachweise", "nachweis/freigaben", "nachweis/konventionen.md")


def _wert(inhalt: dict, abschnitt: str, schluessel: str, vorgabe: str) -> str:
    wert = str(inhalt.get(abschnitt, {}).get(schluessel, "")).strip()
    return posix(wert) if wert else vorgabe


# [impl->req~EIN-0005~5]
def aus_toml(inhalt: dict) -> Pfade:
    return Pfade(
        nachweise=_wert(inhalt, "matrix", "nachweise", VORGABE.nachweise),
        freigaben=_wert(inhalt, "projekt", "freigaben", VORGABE.freigaben),
        konventionen=_wert(inhalt, "projekt", "konventionen", VORGABE.konventionen),
    )


def lies(wurzel: Path) -> Pfade:
    """Die Pfade eines Projekts; ohne ``nachweis.toml`` die Vorgaben."""
    datei = wurzel / KONFIGDATEI
    if not datei.is_file():
        return VORGABE
    try:
        return aus_toml(tomllib.loads(datei.read_bytes().decode("utf-8-sig")))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as fehler:
        raise PfadFehler(f"{KONFIGDATEI} ist nicht lesbar: {fehler}") from None
