"""Liest Testergebnisse aus JUnit-XML (pytest, Unity/Ceedling, GoogleTest, JUnit, …) und ordnet sie Verweisen zu.

Jeder Testfall hat eine Gruppe (``testcase/@classname``) und einen Namen (``testcase/@name``). Ein Verweis
nennt entweder den Namen (``test_alarm``) oder Gruppe und Namen (``Zaehler.Init``). Gleichnamige Tests
stören nur, wenn ein Verweis auf sie zielt; dann ist der Beleg „mehrdeutig“ (siehe ``Testergebnisse.finde``).

Varianten eines Tests werden zusammengefasst, das schlechteste Ergebnis zählt:
- im Namen ein Parameterteil in eckigen Klammern am Ende (pytest: ``test_x[a-b]`` → ``test_x``) und alles ab
  dem ersten Schrägstrich (GoogleTest: ``DoesBlah/0`` → ``DoesBlah``);
- in der Gruppe der letzte durch Schrägstrich abgetrennte Teil, der nicht nur aus Ziffern besteht
  (GoogleTest: ``Inst/FooTest``, ``FooTest/0`` und ``Prefix/FooTest/0`` → ``FooTest``).
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

BESTANDEN = "bestanden"
FEHLGESCHLAGEN = "fehlgeschlagen"
FEHLER = "fehler"
UEBERSPRUNGEN = "übersprungen"

# Rangfolge: Je weiter hinten, desto schlechter. Das schlechteste Ergebnis einer Variante zählt.
RANG = [BESTANDEN, UEBERSPRUNGEN, FEHLGESCHLAGEN, FEHLER]
PARAMETER = re.compile(r"\[.*\]$")
# Gruppen aus Arbeitskopien von Mutationswerkzeugen (StrykerJS, mutmut): gleiche Tests wie im Projekt. Bleibt eine
# solche Kopie liegen, sammeln vitest oder pytest sie mit, und gleichnamige Tests machen Verweise mehrdeutig.
ARBEITSKOPIEN = (".stryker-tmp/", "mutants/", "mutants.")


class JunitFehler(ValueError):
    """Testergebnisse sind nicht lesbar."""


@dataclass(frozen=True)
class TestErgebnis:
    name: str
    status: str
    datum: str  # JJJJ-MM-TT, leer wenn unbekannt
    gruppe: str  # classname ohne Variantenteile


@dataclass(frozen=True)
class Mehrdeutig:
    """Ein Verweis passt auf Tests in mehreren Gruppen."""

    gruppen: tuple[str, ...]


# [impl->req~MAT-0008~1]
def basisname(name: str) -> str:
    return PARAMETER.sub("", name.strip()).partition("/")[0]


# [impl->req~MAT-0008~1]
def basisgruppe(gruppe: str) -> str:
    teile = [t for t in gruppe.strip().split("/") if t and not t.isdigit()]
    return teile[-1] if teile else gruppe.strip()


def _schlechter(a: TestErgebnis, b: TestErgebnis) -> TestErgebnis:
    return b if RANG.index(b.status) > RANG.index(a.status) else a


class Testergebnisse:
    """Alle Testfälle eines Laufs, je Gruppe und Name zusammengefasst."""

    # [impl->req~MAT-0008~1]
    def __init__(self, faelle: Iterable[TestErgebnis] = (), uebergangen: int = 0):
        self.uebergangen = uebergangen  # Testfälle aus Arbeitskopien von Mutationswerkzeugen
        self._faelle: dict[tuple[str, str], TestErgebnis] = {}
        for fall in faelle:
            schluessel = (fall.gruppe, fall.name)
            alt = self._faelle.get(schluessel)
            self._faelle[schluessel] = fall if alt is None else _schlechter(alt, fall)
        self._nach_name: dict[str, list[TestErgebnis]] = {}
        self._nach_voller_kennung: dict[str, TestErgebnis] = {}
        for fall in self._faelle.values():
            self._nach_name.setdefault(fall.name, []).append(fall)
            if fall.gruppe:
                self._nach_voller_kennung[f"{fall.gruppe}.{fall.name}"] = fall

    def __len__(self) -> int:
        return len(self._faelle)

    def __iter__(self):
        return iter(self._faelle.values())

    # [impl->req~MAT-0007~1]
    def finde(self, verweis: str) -> TestErgebnis | Mehrdeutig | None:
        """Ergebnis zum Namensteil eines Verweises: erst ``Gruppe.Name``, sonst ``Name``."""
        voll = self._nach_voller_kennung.get(verweis)
        if voll is not None:
            return voll
        kandidaten = self._nach_name.get(verweis)
        if not kandidaten:
            return None
        if len(kandidaten) > 1:
            return Mehrdeutig(tuple(sorted(f.gruppe for f in kandidaten)))
        return kandidaten[0]


def _status(testfall: ET.Element) -> str:
    if testfall.find("error") is not None:
        return FEHLER
    if testfall.find("failure") is not None:
        return FEHLGESCHLAGEN
    if testfall.find("skipped") is not None:
        return UEBERSPRUNGEN
    return BESTANDEN


# [impl->req~MAT-0007~1]
# [impl->req~MAT-0014~1]
def lies(dateien: list[Path]) -> Testergebnisse:
    """Liest alle Testfälle, mit dem Datum ihrer Suite oder der nächsten darüber, die eines nennt. Gleiche Namen in
    verschiedenen Gruppen sind kein Fehler. Testfälle aus Arbeitskopien von Mutationswerkzeugen zählen nicht, nur ihre
    Anzahl."""
    faelle: list[TestErgebnis] = []
    uebergangen = 0
    for datei in dateien:
        try:
            wurzel = ET.parse(datei).getroot()
        except (ET.ParseError, OSError) as fehler:
            raise JunitFehler(f"{datei}: Testergebnis nicht lesbar: {fehler}") from None
        geerbt: dict[ET.Element, str] = {}
        for suite in wurzel.iter():  # von außen nach innen: Suiten dürfen geschachtelt sein, auch unter <testsuite>
            datum = suite.get("timestamp", "")[:10] or geerbt.get(suite, "")
            geerbt.update(dict.fromkeys(suite, datum))
            for testfall in suite.findall("testcase"):
                klasse = testfall.get("classname", "")
                if klasse.replace("\\", "/").startswith(ARBEITSKOPIEN):
                    uebergangen += 1
                    continue
                faelle.append(
                    TestErgebnis(
                        name=basisname(testfall.get("name", "")),
                        status=_status(testfall),
                        datum=datum,
                        gruppe=basisgruppe(klasse),
                    )
                )
    return Testergebnisse(faelle, uebergangen)
