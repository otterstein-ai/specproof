"""Der feste Ablauf für jede CI: ``python -m nachweis ci``.

Reihenfolge: flacher Klon? → OpenSpec validieren → Nachweiskette prüfen → Abnahmeprotokoll, Matrix und Prüfzeugnis.
Alle Schritte laufen auch nach einem Fehlschlag weiter, damit die Dokumente zur Fehlersuche vorliegen;
der Rückgabewert ist der schlechteste.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import kennungen
from .stand import GitLauf

OPENSPEC_VERSION = "2.3.0"
OHNE_NUTZUNGSDATEN = {"DO_NOT_TRACK": "1", "OPENSPEC_TELEMETRY": "0"}
FLACHER_KLON = (
    "Das Repository ist flach geklont (ohne vollständige Historie). Ohne Historie und Tags sieht die Prüfung "
    "keine Baselines. Abhilfe in GitHub Actions: actions/checkout mit `fetch-depth: 0`; sonst `git fetch --unshallow --tags`."
)
OHNE_NPX = (
    "npx (Node.js) wurde nicht gefunden; es wird für die OpenSpec-Validierung gebraucht. "
    "Abhilfe: Node.js installieren (in GitHub Actions: actions/setup-node)."
)

Lauf = Callable[..., subprocess.CompletedProcess]
# OpenSpec 2.3.0 verlangt SHALL oder MUST im Anforderungstext. Bei SHOULD und MAY steht das
# Schlüsselwort aber nur in der Zeile „Verbindlichkeit:“; genau diese Warnung übergeht nachweis.
OHNE_SHALL = re.compile(r'"(.+?)" should contain SHALL or MUST')
# [impl->req~KET-0013~1]
STUFEN_OHNE_SHALL = (*kennungen.SOLL_STUFEN, kennungen.DARF_STUFE)


@dataclass(frozen=True)
class Schritt:
    name: str
    ausfuehren: Callable[[], int]


# [impl->req~EIN-0003~1]
def pruefe_klon(git: GitLauf) -> str | None:
    """Meldung, wenn das Repository flach geklont ist; sonst None (auch ohne Git-Repository)."""
    lauf = git(["rev-parse", "--is-shallow-repository"])
    if lauf.returncode == 0 and lauf.stdout.strip() == "true":
        return FLACHER_KLON
    return None


def _anforderungen_des_eintrags(openspec: Path, eintrag: dict, pfad: str) -> list[kennungen.Anforderung]:
    """Anforderungen der Datei, zu der OpenSpec einen Befund meldet: Spezifikation ``specs/<id>/spec.md`` oder die
    Deltas eines Änderungsvorschlags ``changes/<id>/specs/**/spec.md`` (bei bekanntem Pfad nur diese Datei)."""
    if eintrag.get("type") == "spec":
        dateien = [openspec / "specs" / str(eintrag.get("id")) / "spec.md"]
    else:
        ordner = openspec / "changes" / str(eintrag.get("id")) / "specs"
        genau = ordner / pfad
        dateien = [genau] if pfad.endswith("spec.md") and genau.is_file() else sorted(ordner.rglob("spec.md"))
    ergebnis: list[kennungen.Anforderung] = []
    for datei in dateien:
        if datei.is_file():
            ergebnis += kennungen.lies_anforderungen(datei.read_text(encoding="utf-8"), datei)
    return ergebnis


def _uebergehbar(openspec: Path, eintrag: dict, befund: dict) -> bool:
    if befund.get("level") != "WARNING":
        return False
    treffer = OHNE_SHALL.search(str(befund.get("message", "")))
    if treffer is None:
        return False
    gleichnamig = [
        a for a in _anforderungen_des_eintrags(openspec, eintrag, str(befund.get("path", ""))) if a.titel == treffer.group(1)
    ]
    return bool(gleichnamig) and all(a.stufe in STUFEN_OHNE_SHALL for a in gleichnamig)


# [impl->req~EIN-0008~2]
def bewerte_openspec(wurzel: Path, ausgabe: str, rueckgabe: int) -> int:
    """Wertet die JSON-Ausgabe von ``openspec validate --json`` aus und gibt den Rückgabewert zurück.

    Übergangen wird nur die Warnung „should contain SHALL or MUST“, und nur, wenn jede Anforderung dieses Titels im
    gemeldeten Eintrag die Stufe SHOULD oder MAY hat (oder die frühere SHOULD NOT). Ist die Ausgabe kein JSON, gilt der
    Rückgabewert von OpenSpec unverändert.
    """
    try:
        daten = json.loads(ausgabe)
        eintraege = list(daten["items"])
    except (ValueError, KeyError, TypeError):
        if ausgabe.strip():
            print(ausgabe.strip())
        return rueckgabe
    openspec = wurzel / "openspec"
    befunde: list[str] = []
    uebergangen = 0
    for eintrag in eintraege:
        offen = 0
        for befund in eintrag.get("issues", []):
            if befund.get("level") not in ("ERROR", "WARNING"):
                continue
            if _uebergehbar(openspec, eintrag, befund):
                uebergangen += 1
                continue
            offen += 1
            befunde.append(
                f"  {befund.get('level')} [{eintrag.get('type')} {eintrag.get('id')}] {befund.get('path', '')}: {befund.get('message', '')}"
            )
        if not eintrag.get("valid", True) and offen == 0 and not eintrag.get("issues"):
            befunde.append(f"  [{eintrag.get('type')} {eintrag.get('id')}] ungültig ohne Befund")
    print(f"OpenSpec {OPENSPEC_VERSION}: {len(eintraege)} Einträge geprüft.")
    if uebergangen:
        print(f"Übergangen: {uebergangen} Warnung(en) „SHALL or MUST“ zu Anforderungen der Stufen SHOULD und MAY.")
    if befunde:
        print("Befunde:")
        for befund in befunde:
            print(befund)
        return rueckgabe or 1
    if rueckgabe != 0 and not uebergangen:
        return rueckgabe  # OpenSpec ist ohne erkennbaren Befund gescheitert: nicht schönreden.
    print("In Ordnung.")
    return 0


# [impl->req~EIN-0002~2]
# [impl->req~EIN-0008~2]
def validiere_openspec(wurzel: Path, lauf: Lauf = subprocess.run, finde: Callable[[str], str | None] = shutil.which) -> int:
    npx = finde("npx")
    if npx is None:
        print(f"Fehler: {OHNE_NPX}")
        return 2
    befehl = [
        npx, "--yes", f"@fission-ai/openspec@{OPENSPEC_VERSION}", "validate", "--all", "--strict", "--json", "--no-interactive",
    ]
    ergebnis = lauf(
        befehl, cwd=wurzel, env={**os.environ, **OHNE_NUTZUNGSDATEN}, capture_output=True, text=True, encoding="utf-8"
    )
    if ergebnis.stderr and ergebnis.stderr.strip():
        print(ergebnis.stderr.strip())
    return bewerte_openspec(wurzel, ergebnis.stdout or "", ergebnis.returncode)


# [impl->req~EIN-0002~2]
def fuehre_aus(
    schritte: list[Schritt], fehler: tuple[type[BaseException], ...] = (), ergebnisse: list[tuple[str, int]] | None = None
) -> int:
    """Führt alle Schritte aus und gibt den schlechtesten Rückgabewert zurück; ``ergebnisse`` nimmt je Schritt
    Name und Rückgabewert auf."""
    ergebnisse = [] if ergebnisse is None else ergebnisse
    for schritt in schritte:
        print(f"\n== {schritt.name} ==", flush=True)
        try:
            code = schritt.ausfuehren()
        except fehler as ausnahme:
            print(f"Fehler: {ausnahme}")
            code = 2
        ergebnisse.append((schritt.name, code))
    print("\n== Zusammenfassung ==")
    for name, code in ergebnisse:
        print(f"  {name}: {'in Ordnung' if code == 0 else f'fehlgeschlagen (Rückgabewert {code})'}")
    return max((code for _, code in ergebnisse), default=0)
