"""Liest die Anforderungen eines beliebigen Git-Stands, ohne das Arbeitsverzeichnis anzufassen."""

from __future__ import annotations

import tomllib
from pathlib import PurePosixPath, Path

from . import kennungen
from .stand import GitLauf

KONFIGDATEI = "nachweis.toml"
SPEZIFIKATIONEN = "openspec/specs"


class StandFehler(ValueError):
    """Ein Git-Stand ist nicht vorhanden oder nicht lesbar."""


def ordner_aus(konfig: str) -> str:
    """Ordner der Spezifikationen nach dem Text einer ``nachweis.toml``; ohne lesbare Angabe die Vorgabe."""
    try:
        return str(tomllib.loads(konfig).get("trace", {}).get("spezifikationen", SPEZIFIKATIONEN))
    except (tomllib.TOMLDecodeError, AttributeError):
        return SPEZIFIKATIONEN


def _spezifikationen(git: GitLauf, stand: str) -> str:
    # Der Ordner kommt aus der nachweis.toml DIESES Stands, damit ein Umzug nicht alles als „entfallen“ zeigt.
    konfig = git(["show", f"{stand}:{KONFIGDATEI}"])
    return ordner_aus(konfig.stdout) if konfig.returncode == 0 else SPEZIFIKATIONEN


# [impl->req~ABN-0003~2]
def lies_stand(git: GitLauf, stand: str) -> list[kennungen.Anforderung]:
    """Alle Anforderungen aus ``<spezifikationen>/**/spec.md`` im Stand ``stand`` (Tag, Branch, Commit)."""
    if git(["rev-parse", "--verify", "--quiet", f"{stand}^{{commit}}"]).returncode != 0:
        raise StandFehler(f"Stand {stand} gibt es im Repository nicht")
    ordner = _spezifikationen(git, stand).strip("/")
    liste = git(["ls-tree", "-r", "--name-only", stand, "--", ordner])
    if liste.returncode != 0:
        raise StandFehler(f"Spezifikationen im Stand {stand} nicht lesbar: {liste.stderr.strip()}")
    dateien = sorted(d for d in liste.stdout.splitlines() if PurePosixPath(d).name == "spec.md")
    anforderungen: list[kennungen.Anforderung] = []
    for datei in dateien:
        inhalt = git(["show", f"{stand}:{datei}"])
        if inhalt.returncode != 0:
            raise StandFehler(f"{datei} im Stand {stand} nicht lesbar: {inhalt.stderr.strip()}")
        anforderungen += kennungen.lies_anforderungen(inhalt.stdout, Path(datei))
    return anforderungen
