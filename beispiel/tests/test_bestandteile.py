"""Bestandteile aus anderen Repositorys: Code, Stückliste und jüngste Inspektion nennen dieselbe Version.

Ohne Verweis auf eine Kennung: Belegt wird der Bestandteil durch die Inspektion seines Prüfzeugnisses. Diese
Tests fallen auf, wenn die Version gewechselt wird, ohne dass Stückliste und Inspektion nachziehen.
"""

import tomllib
from pathlib import Path

from temperaturlogger import SENSORMODUL

PROJEKT = Path(__file__).resolve().parents[1]


def stueckliste() -> dict[str, dict]:
    with (PROJEKT / "bestandteile.toml").open("rb") as f:
        return {b["name"]: b for b in tomllib.load(f)["bestandteil"]}


def test_eingebundene_version_steht_in_der_stueckliste():
    assert stueckliste()["sensormodul"]["version"] == SENSORMODUL


def test_stueckliste_wie_juengste_inspektion():
    inspektionen = []
    for datei in sorted((PROJEKT / "nachweis/nachweise").glob("*.toml")):
        with datei.open("rb") as f:
            datensatz = tomllib.load(f)
        if datensatz.get("kennung", "").startswith("req~INF-0001~") and datensatz.get("methode") == "inspektion":
            inspektionen.append(datensatz)
    assert inspektionen, "keine Inspektion zu req~INF-0001 unter nachweis/nachweise/"
    juengste = max(inspektionen, key=lambda d: d["datum"])
    assert juengste["version"] == f"sensormodul {stueckliste()['sensormodul']['version']}"
