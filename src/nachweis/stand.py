"""Ermittelt den Stand, für den eine Nachweismatrix gilt: Baseline, Commit mit Tags, Zeitpunkt, Entwurf."""

from __future__ import annotations

import codecs
import datetime as dt
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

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
                ["git", *args], cwd=wurzel, capture_output=True, text=True, encoding="utf-8", errors="replace"
            )
        except FileNotFoundError:
            return subprocess.CompletedProcess(["git", *args], 127, "", "git ist nicht installiert")

    return lauf


def lies_objekte(wurzel: Path, kennungen: Iterable[str]) -> dict[str, str]:
    """Inhalt vieler Dateien nach ihrer Objektkennung, in einem einzigen Git-Prozess. Was es nicht gibt, fehlt."""
    gesucht = list(dict.fromkeys(kennungen))
    if not gesucht:
        return {}
    eingabe = "".join(f"{k}\n" for k in gesucht).encode("ascii")
    roh = subprocess.run(["git", "cat-file", "--batch"], cwd=wurzel, input=eingabe, capture_output=True).stdout
    ergebnis: dict[str, str] = {}
    stelle = 0
    for kennung in gesucht:
        ende = roh.find(b"\n", stelle)
        kopf = roh[stelle:ende].split()  # „<Objekt> blob <Länge>“ oder „<Objekt> missing“
        stelle = ende + 1
        if len(kopf) != 3:
            continue
        laenge = int(kopf[2])
        if kopf[1] == b"blob":
            ergebnis[kennung] = roh[stelle:stelle + laenge].decode("utf-8", "replace")
        stelle += laenge + 1
    return ergebnis


def _pfad(zeile: str) -> str:
    """Pfad aus einer Zeile von `git status --porcelain`; bei Umbenennung der neue Name."""
    pfad = zeile[3:].split(" -> ")[-1].strip()
    if len(pfad) >= 2 and pfad.startswith('"') and pfad.endswith('"'):
        # Git setzt Pfade mit Sonderzeichen in Anführungszeichen, Bytes als Oktal-Escapes.
        pfad = codecs.escape_decode(pfad[1:-1].encode("latin-1", "backslashreplace"))[0].decode("utf-8", "replace")
    return pfad


# [impl->req~MAT-0005~3]
# [impl->req~ABN-0007~1]
# [impl->req~PRZ-0001~5]
def ermittle(git: GitLauf, baseline: str | None = None, jetzt: dt.datetime | None = None) -> Stand:
    commit_lauf = git(["rev-parse", "--short=12", "HEAD"])
    commit = commit_lauf.stdout.strip() if commit_lauf.returncode == 0 else "unbekannt"
    status = git(["status", "--porcelain"])
    aenderungen = tuple(sorted(_pfad(z) for z in status.stdout.splitlines() if z.strip())) if status.returncode == 0 else ()
    # Ohne lesbaren Git-Status lässt sich ein sauberer Stand nicht belegen: dann Entwurf.
    entwurf = status.returncode != 0 or bool(aenderungen) or commit == "unbekannt"
    if baseline is None:
        tag = git(["describe", "--tags", "--abbrev=0", "--match", "baseline/*"])
        baseline = tag.stdout.strip() if tag.returncode == 0 and tag.stdout.strip() else KEINE_BASELINE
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
