"""Liest die Anforderungen eines beliebigen Git-Stands, ohne das Arbeitsverzeichnis anzufassen."""

from __future__ import annotations

import tomllib
from pathlib import PurePosixPath, Path

from . import bilder, kennungen
from .stand import GitLauf

KONFIGDATEI = "nachweis.toml"
SPEZIFIKATIONEN = "openspec/specs"


class StandFehler(ValueError):
    """Ein Git-Stand ist nicht vorhanden oder nicht lesbar."""


def ordner_aus(konfig: str) -> str:
    """Ordner der Spezifikationen nach dem Text einer ``nachweis.toml``; ohne lesbare Angabe die Vorgabe."""
    try:
        return str(tomllib.loads(konfig)["trace"]["spezifikationen"])
    except (tomllib.TOMLDecodeError, KeyError, TypeError):
        return SPEZIFIKATIONEN


def _spezifikationen(git: GitLauf, stand: str) -> str:
    # Der Ordner kommt aus der nachweis.toml DIESES Stands, damit ein Umzug nicht alles als „entfallen“ zeigt.
    # Gibt es dort keine, ist die Ausgabe leer.
    return ordner_aus(git(["show", f"{stand}:{KONFIGDATEI}"]).stdout)


def _bildkennungen(git: GitLauf, stand: str, pfade: list[str]) -> dict[str, str]:
    """Die Objektkennung jeder Datei, die es in diesem Stand gibt."""
    ergebnis: dict[str, str] = {}
    for i in range(0, len(pfade), bilder.JE_AUFRUF):
        # -z: Pfade mit Umlaut stehen sonst umschrieben und in Anführungszeichen.
        for zeile in git(["ls-tree", "-z", stand, "--", *pfade[i:i + bilder.JE_AUFRUF]]).stdout.split("\0"):
            angaben, _, pfad = zeile.partition("\t")
            if angaben:
                ergebnis[pfad] = angaben.split()[2]  # „100644 blob <Objekt>“
    return ergebnis


# [impl->req~ABN-0003~2]
# [impl->req~ABN-0004~4]
def lies_stand(git: GitLauf, stand: str) -> list[kennungen.Anforderung]:
    """Alle Anforderungen aus ``<spezifikationen>/**/spec.md`` im Stand ``stand`` (Tag, Branch, Commit), mit den
    Objektkennungen ihrer Bilder."""
    if git(["rev-parse", "--verify", f"{stand}^{{commit}}"]).returncode != 0:
        raise StandFehler(f"Stand {stand} gibt es im Repository nicht")
    ordner = _spezifikationen(git, stand)
    liste = git(["ls-tree", "-r", "-z", "--name-only", stand, "--", ordner])  # -z: siehe _bildkennungen
    if liste.returncode != 0:
        raise StandFehler(f"Spezifikationen im Stand {stand} nicht lesbar: {liste.stderr.strip()}")
    dateien = sorted(d for d in liste.stdout.split("\0") if PurePosixPath(d).name == "spec.md")
    anforderungen: list[kennungen.Anforderung] = []
    for datei in dateien:
        inhalt = git(["show", f"{stand}:{datei}"])
        if inhalt.returncode != 0:
            raise StandFehler(f"{datei} im Stand {stand} nicht lesbar: {inhalt.stderr.strip()}")
        anforderungen += kennungen.lies_anforderungen(inhalt.stdout, Path(datei))
    return bilder.mit_bildkennungen(anforderungen, Path(), lambda pfade: _bildkennungen(git, stand, pfade))
