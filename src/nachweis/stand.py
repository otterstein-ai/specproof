"""Ermittelt den Stand, für den eine Nachweismatrix gilt: Baseline, Commit mit Tags, Zeitpunkt, Entwurf."""

from __future__ import annotations

import datetime as dt
import io
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Iterator

GitLauf = Callable[[list[str]], subprocess.CompletedProcess[str]]
KEINE_BASELINE = "keine Baseline"
BASELINE_PRAEFIX = "baseline/"  # Baselines benennen das Soll; sie zählen nicht als Tag des Stands
HOECHSTENS_GENANNT = 10


@dataclass(frozen=True)
class Stand:
    baseline: str
    commit: str
    zeitpunkt: str
    entwurf: bool
    aenderungen: tuple[str, ...] = ()  # Pfade aus `git status`, sortiert; leer bei sauberem Stand
    tags: tuple[str, ...] = ()  # Tags am geprüften Commit ohne Baselines, sortiert


def git_lauf(wurzel: Path) -> GitLauf:
    def lauf(args: list[str]) -> subprocess.CompletedProcess[str]:
        try:
            return subprocess.run(
                ["git", *args], cwd=wurzel, capture_output=True, encoding="utf-8", errors="replace"
            )
        except FileNotFoundError:
            return subprocess.CompletedProcess(["git", *args], 127, "", "git ist nicht installiert")

    return lauf


def lies_objekte(wurzel: Path, kennungen: Iterable[str]) -> dict[str, str]:
    """Wie ``lies_objekte_roh``, als Text."""
    return {k: inhalt.decode("utf-8", "replace") for k, inhalt in lies_objekte_roh(wurzel, kennungen).items()}


def lies_objekte_roh(wurzel: Path, kennungen: Iterable[str]) -> dict[str, bytes]:
    """Inhalt vieler Dateien nach ihrer Objektkennung, in einem einzigen Git-Prozess. Was es nicht gibt, fehlt."""
    gesucht = list(dict.fromkeys(kennungen))
    if not gesucht:
        return {}
    eingabe = "".join(f"{k}\n" for k in gesucht).encode()
    lauf = subprocess.run(["git", "cat-file", "--batch"], cwd=wurzel, input=eingabe, capture_output=True)
    ausgabe = io.BytesIO(lauf.stdout)
    ergebnis: dict[str, bytes] = {}
    for kennung in gesucht:
        kopf = ausgabe.readline().split()  # „<Objekt> blob <Länge>“ oder „<Objekt> missing“
        if len(kopf) != 3:
            continue
        inhalt = ausgabe.read(int(kopf[2]))
        ausgabe.readline()  # das Zeilenende hinter dem Inhalt
        if kopf[1] == b"blob":
            ergebnis[kennung] = inhalt
    return ergebnis


def _pfade(ausgabe: str) -> Iterator[str]:
    """Pfade aus `git status --porcelain -z`: Dort stehen sie, wie sie heißen, ohne Anführungszeichen und Umschreibung."""
    eintraege = iter(ausgabe.split("\0"))
    for eintrag in eintraege:
        if eintrag:
            yield eintrag[3:]
            if "R" in eintrag[:2] or "C" in eintrag[:2]:
                next(eintraege)  # Umbenannt oder kopiert: Der alte Name folgt als eigener Eintrag und zählt nicht.


# [impl->req~MAT-0005~3]
# [impl->req~ABN-0007~1]
# [impl->req~PRZ-0001~5]
def ermittle(git: GitLauf, baseline: str | None = None, jetzt: dt.datetime | None = None) -> Stand:
    commit_lauf = git(["rev-parse", "--short=12", "HEAD"])
    commit = commit_lauf.stdout.strip() if commit_lauf.returncode == 0 else "unbekannt"
    status = git(["status", "--porcelain", "-z"])
    aenderungen = tuple(sorted(_pfade(status.stdout)))
    # Ohne lesbaren Git-Status lässt sich ein sauberer Stand nicht belegen: dann Entwurf.
    entwurf = status.returncode != 0 or bool(aenderungen) or commit == "unbekannt"
    if baseline is None:
        tag = git(["describe", "--tags", "--abbrev=0", "--match", "baseline/*"])
        baseline = tag.stdout.strip() or KEINE_BASELINE
    zeitpunkt = (jetzt or dt.datetime.now().astimezone()).isoformat(timespec="seconds")
    return Stand(
        baseline=baseline, commit=commit, zeitpunkt=zeitpunkt, entwurf=entwurf, aenderungen=aenderungen, tags=tags_am(git)
    )


def tags_am(git: GitLauf, commit: str = "HEAD") -> tuple[str, ...]:
    """Tags am geprüften Commit, etwa `v1.0.0`; Baselines zählen nicht, sie benennen das Soll."""
    lauf = git(["tag", "--points-at", commit])
    if lauf.returncode != 0:
        return ()
    return tuple(sorted(t.strip() for t in lauf.stdout.splitlines() if t.strip() and not t.strip().startswith(BASELINE_PRAEFIX)))


def baseline_in_worten(baseline: str) -> str:
    """„Baseline baseline/1.0“ oder „keine Baseline“."""
    return baseline if baseline == KEINE_BASELINE else f"Baseline {baseline}"


def commit_mit_tags(s: Stand) -> str:
    """„4c1da1885630 (v1.0.0)“ – Tags in Klammern hinter dem Commit, ohne Tag nur der Commit."""
    return f"{s.commit} ({', '.join(s.tags)})" if s.tags else s.commit


# [impl->req~ABN-0007~1]
def entwurfsgrund(s: Stand) -> str:
    """Satz für Dokument und Konsole: warum der Stand ein Entwurf ist, mit bis zu zehn Pfaden."""
    if not s.aenderungen:
        if s.commit == "unbekannt":
            return "Der Stand ist nicht bestimmbar: kein Commit oder kein lesbarer Git-Status."
        return "Das Arbeitsverzeichnis enthält nicht committete Änderungen."
    genannt = ", ".join(s.aenderungen[:HOECHSTENS_GENANNT])
    rest = len(s.aenderungen) - HOECHSTENS_GENANNT
    if rest > 0:
        genannt += f" und {rest} weitere"
    return (
        f"Das Arbeitsverzeichnis enthält nicht committete Änderungen: {genannt}. "
        "Abhilfe: committen oder, wenn es Erzeugnisse des Testlaufs sind, in die .gitignore aufnehmen."
    )
