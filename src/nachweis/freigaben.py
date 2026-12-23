"""Freigabedatensätze und Baselines: Ein Tag ``baseline/*`` gilt nur mit belegter Freigabe.

Beispiel ``freigaben/baseline-1.0.toml``::

    baseline        = "baseline/1.0"
    commit          = "a3f9c2e81b07"                     # mindestens 7 Zeichen
    datum           = 2026-12-10
    freigegeben_von = "M. Muster, Muster GmbH"
    dokument        = "baseline-1.0-unterschrieben.pdf"  # liegt neben dem Datensatz
"""

from __future__ import annotations

import datetime as dt
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .stand import BASELINE_PRAEFIX, GitLauf

PFLICHT = ("baseline", "commit", "datum", "freigegeben_von", "dokument")
COMMIT = re.compile(r"^[0-9a-f]{7,40}$")
PRAEFIX = BASELINE_PRAEFIX


class FreigabeFehler(ValueError):
    """Ein Freigabedatensatz ist unvollständig oder ungültig."""


@dataclass(frozen=True)
class Freigabe:
    datei: Path
    baseline: str
    commit: str
    datum: str
    freigegeben_von: str
    dokument: str

    @property
    def anzeige(self) -> str:
        return f"{self.datei.parent.name}/{self.datei.name}"


@dataclass(frozen=True)
class Baseline:
    name: str  # z. B. baseline/1.0
    commit: str  # volle Commit-Kennung, auf die der Tag zeigt


def lies_datei(datei: Path) -> Freigabe:
    try:
        with datei.open("rb") as f:
            werte = tomllib.load(f)
    except tomllib.TOMLDecodeError as fehler:
        raise FreigabeFehler(f"{datei}: kein gültiges TOML: {fehler}") from None
    for angabe in PFLICHT:
        wert = werte.get(angabe)
        if wert is None or (isinstance(wert, str) and not wert.strip()):
            raise FreigabeFehler(f"{datei}: Pflichtangabe „{angabe}“ fehlt")
    baseline = str(werte["baseline"]).strip()
    if not baseline.startswith(PRAEFIX):
        raise FreigabeFehler(f"{datei}: „baseline“ muss mit {PRAEFIX} beginnen: {baseline!r}")
    commit = str(werte["commit"]).strip().lower()
    if not COMMIT.match(commit):
        raise FreigabeFehler(f"{datei}: „commit“ muss eine Commit-Kennung mit mindestens 7 Zeichen sein: {commit!r}")
    datum = werte["datum"]
    if isinstance(datum, dt.date):
        datum = datum.isoformat()[:10]
    else:
        try:
            datum = dt.date.fromisoformat(str(datum).strip()).isoformat()
        except ValueError:
            raise FreigabeFehler(f"{datei}: „datum“ ist kein Datum (JJJJ-MM-TT): {datum!r}") from None
    return Freigabe(
        datei=datei,
        baseline=baseline,
        commit=commit,
        datum=datum,
        freigegeben_von=str(werte["freigegeben_von"]).strip(),
        dokument=str(werte["dokument"]).strip(),
    )


def lies(ordner: Path) -> list[Freigabe]:
    if not ordner.is_dir():
        return []
    return [lies_datei(d) for d in sorted(ordner.rglob("*.toml"))]


def baselines(git: GitLauf) -> list[Baseline]:
    """Alle Tags ``baseline/*``, die jüngste zuerst. Ohne Git-Repository: keine."""
    lauf = git(
        [
            "for-each-ref",
            "--sort=-creatordate",
            # Nicht :short: Heißt ein Branch genauso, schreibt Git dort „tags/baseline/1.0“.
            "--format=%(refname:strip=2)%09%(objectname)%09%(*objectname)",
            "refs/tags/baseline",
        ]
    )
    if lauf.returncode != 0:
        return []
    ergebnis = []
    for zeile in lauf.stdout.splitlines():
        name, objekt, ziel = zeile.split("\t")
        if name.startswith(PRAEFIX):  # das Muster trifft auch ein Tag, das nur „baseline“ heißt
            # Annotiertes Tag: %(*objectname) ist der Commit, %(objectname) das Tag-Objekt.
            ergebnis.append(Baseline(name=name, commit=(ziel or objekt).lower()))
    return ergebnis


# [impl->req~ABN-0002~1]
def pruefe(alle_baselines: list[Baseline], freigaben: list[Freigabe]) -> list[str]:
    befunde: list[str] = []
    nach_name: dict[str, list[Freigabe]] = {}
    for f in freigaben:
        nach_name.setdefault(f.baseline, []).append(f)
    for b in alle_baselines:
        datensaetze = nach_name.get(b.name)
        if not datensaetze:
            befunde.append(f"Baseline-Tag {b.name} hat keinen Freigabedatensatz – ein Tag ohne Freigabe ist keine Baseline")
            continue
        if len(datensaetze) > 1:
            liste = ", ".join(f.anzeige for f in datensaetze)
            befunde.append(f"Baseline {b.name} hat mehrere Freigabedatensätze: {liste}")
        for f in datensaetze:
            if not b.commit.startswith(f.commit):
                befunde.append(
                    f"{f.anzeige}: Tag {b.name} zeigt auf Commit {b.commit[:12]}, freigegeben wurde Commit {f.commit}"
                )
            if not (f.datei.parent / f.dokument).is_file():
                befunde.append(f"{f.anzeige}: Freigabedokument {f.dokument} fehlt neben dem Datensatz")
    return befunde


def gueltige(alle_baselines: list[Baseline], freigaben: list[Freigabe]) -> list[Baseline]:
    """Baselines, zu denen die Prüfung nichts meldet – in derselben Reihenfolge (jüngste zuerst)."""
    return [b for b in alle_baselines if not pruefe([b], freigaben)]
