"""Liest Testergebnisse aus JUnit-XML (pytest, Unity/Ceedling, GoogleTest, cargo-nextest, …) und ordnet sie Verweisen zu.

Jeder Testfall hat eine Gruppe (``testcase/@classname``) und einen Namen (``testcase/@name``). Ein Verweis
nennt entweder den Namen (``test_alarm``) oder Gruppe und Namen (``Zaehler.Init``). Gleichnamige Tests
stören nur, wenn ein Verweis auf sie zielt; dann ist der Beleg „mehrdeutig“ (siehe ``Testergebnisse.finde``).

Varianten eines Tests werden zusammengefasst, das schlechteste Ergebnis zählt:
- im Namen ein Parameterteil in eckigen Klammern am Ende (pytest: ``test_x[a-b]`` → ``test_x``) und alles ab
  dem ersten Schrägstrich (GoogleTest: ``DoesBlah/0`` → ``DoesBlah``);
- in der Gruppe der letzte durch Schrägstrich abgetrennte Teil, der nicht nur aus Ziffern besteht
  (GoogleTest: ``Inst/FooTest``, ``FooTest/0`` und ``Prefix/FooTest/0`` → ``FooTest``);
- bei Rust der Variantenteil von rstest am Ende (``tests::grenze::case_2_kalt`` → ``tests::grenze``).

In Rust stehen Tests in Modulen, getrennt mit ``::``. Dort ist der letzte Teil der Name, und alles davor zählt zur
Gruppe, mit Punkten verbunden: ``tests::alarm`` in ``beispiel::start`` → ``alarm`` in ``beispiel.start.tests``. Ein
Verweis nennt davon so viel, wie zur Eindeutigkeit nötig ist (``tests.alarm``).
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
# Variante von rstest: ``f::case_2``, ``f::case_02_kalt``, mit Werten auch ``f::case_2::grad_1_27``. Nur aus Werten
# (``f::grad_1_27``) ist keine erkennbar: So kann auch eine gewöhnliche Funktion heißen.
RSTEST = re.compile(r"(.+?)::case_(\d+)(?:_\w+)?(?:::\w+?_\d+_\w*)*")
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
    herkunft: str | None = None  # classname, wie er im Bericht steht; nur bei Tests mit ``::``


@dataclass(frozen=True)
class Mehrdeutig:
    """Ein Verweis passt auf Tests in mehreren Gruppen."""

    gruppen: tuple[str, ...]


# [impl->req~MAT-0008~2]
def basisname(name: str) -> str:
    return PARAMETER.sub("", name.strip()).partition("/")[0]


# [impl->req~MAT-0008~2]
def basisgruppe(gruppe: str) -> str:
    teile = [t for t in gruppe.strip().split("/") if t and not t.isdigit()]
    return teile[-1] if teile else gruppe.strip()


# [impl->req~MAT-0017~1]
def ohne_variante(name: str) -> tuple[str, int | None]:
    """Name ohne den Variantenteil von rstest und die Nummer der Variante; None, wenn es keine ist."""
    variante = RSTEST.fullmatch(name)
    return (variante[1], int(variante[2])) if variante else (name, None)


# [impl->req~MAT-0008~2]
# [impl->req~MAT-0016~1]
def _weg(klasse: str, name: str) -> tuple[str, str]:
    """Gruppe und Name eines Tests mit ``::``: Seine Module zählen zur Gruppe. Der Schrägstrich in
    ``beispiel::bin/beispiel`` trennt nur; er zeigt keine Variante an wie in ``Inst/FooTest``."""
    *module, funktion = name.split("::")
    gruppe = re.split("::|/", klasse) if "::" in klasse else [basisgruppe(klasse)]
    return ".".join(t for t in (*gruppe, *module) if t), funktion


# [impl->req~KET-0015~1]
def als_verweis(name: str) -> str:
    """Schreibweise für den Verweis auf einen Rust-Test: ``tests::grenze::case_1`` → ``tests.grenze``."""
    return re.sub("::|/", ".", ohne_variante(name)[0]).strip(".")


def _schlechter(a: TestErgebnis, b: TestErgebnis) -> TestErgebnis:
    return b if RANG.index(b.status) > RANG.index(a.status) else a


class Testergebnisse:
    """Alle Testfälle eines Laufs, je Gruppe und Name zusammengefasst."""

    # [impl->req~MAT-0008~2]
    def __init__(self, faelle: Iterable[TestErgebnis] = (), uebergangen: int = 0):
        self.uebergangen = uebergangen  # Testfälle aus Arbeitskopien von Mutationswerkzeugen
        self._faelle: dict[tuple[str, str, str | None], TestErgebnis] = {}
        for fall in faelle:
            schluessel = (fall.gruppe, fall.name, fall.herkunft)
            alt = self._faelle.get(schluessel)
            self._faelle[schluessel] = fall if alt is None else _schlechter(alt, fall)
        self._nach_name: dict[str, list[TestErgebnis]] = {}
        self._nach_voller_kennung: dict[str, list[TestErgebnis]] = {}
        for fall in self._faelle.values():
            self._nach_name.setdefault(fall.name, []).append(fall)
            if fall.gruppe:
                self._nach_voller_kennung.setdefault(f"{fall.gruppe}.{fall.name}", []).append(fall)

    def __len__(self) -> int:
        return len(self._faelle)

    def __iter__(self):
        return iter(self._faelle.values())

    # [impl->req~MAT-0007~1]
    # [impl->req~MAT-0016~1]
    def finde(self, verweis: str) -> TestErgebnis | Mehrdeutig | None:
        """Ergebnis zum Namensteil eines Verweises: erst ``Gruppe.Name``, sonst ``Name``, sonst bei Tests in Modulen das
        Ende der Gruppe und der Name."""
        kandidaten = (
            self._nach_voller_kennung.get(verweis) or self._nach_name.get(verweis) or self._nach_ende_der_gruppe(verweis)
        )
        if not kandidaten:
            return None
        if len(kandidaten) > 1:
            gruppen = [f.gruppe for f in kandidaten]
            if len(set(gruppen)) < len(gruppen):  # derselbe Weg: Nur der Name im Bericht unterscheidet die Tests
                gruppen = [f"{f.gruppe} ({f.herkunft})" for f in kandidaten]
            return Mehrdeutig(tuple(sorted(gruppen)))
        return kandidaten[0]

    # [impl->req~MAT-0016~1]
    def _nach_ende_der_gruppe(self, verweis: str) -> list[TestErgebnis]:
        ende, _, name = verweis.rpartition(".")
        faelle = self._nach_name.get(name, []) if ende else []
        return [f for f in faelle if f.herkunft is not None and f.gruppe.endswith(f".{ende}")]


def _status(testfall: ET.Element) -> str:
    if testfall.find("error") is not None:
        return FEHLER
    if testfall.find("failure") is not None:
        return FEHLGESCHLAGEN
    if testfall.find("skipped") is not None:
        return UEBERSPRUNGEN
    return BESTANDEN


# [impl->req~MAT-0017~1]
def _ausgelassene(varianten: dict[tuple[str, str, str], dict[int, str]]) -> list[TestErgebnis]:
    """Ein übersprungenes Ergebnis je Test von rstest, dem eine Nummer fehlt: cargo-nextest lässt Varianten mit
    ``#[ignore]`` im Bericht weg. Eine fehlende letzte ist nicht zu erkennen."""
    return [
        TestErgebnis(name, UEBERSPRUNGEN, max(nummern.values()), gruppe, klasse)
        for (name, gruppe, klasse), nummern in varianten.items()
        if len(nummern) < max(nummern)
    ]


# [impl->req~MAT-0007~1]
# [impl->req~MAT-0014~1]
# [impl->req~MAT-0016~1]
# [impl->req~MAT-0018~1]
def lies(dateien: list[Path]) -> Testergebnisse:
    """Liest alle Testfälle, mit ihrem Datum oder dem der nächsten Suite darüber, die eines nennt. Gleiche Namen in
    verschiedenen Gruppen sind kein Fehler. Testfälle aus Arbeitskopien von Mutationswerkzeugen zählen nicht, nur ihre
    Anzahl."""
    faelle: list[TestErgebnis] = []
    varianten: dict[tuple[str, str, str], dict[int, str]] = {}  # Test von rstest → Nummer und Datum seiner Varianten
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
                name, status = basisname(testfall.get("name", "")), _status(testfall)
                tag = testfall.get("timestamp", "")[:10] or datum
                if "::" not in klasse and "::" not in name:
                    faelle.append(TestErgebnis(name, status, tag, basisgruppe(klasse)))
                    continue
                name, nummer = ohne_variante(name)
                gruppe, name = _weg(klasse, name)
                faelle.append(TestErgebnis(name, status, tag, gruppe, klasse))
                if nummer is not None:
                    varianten.setdefault((name, gruppe, klasse), {})[nummer] = tag
    return Testergebnisse(faelle + _ausgelassene(varianten), uebergangen)
