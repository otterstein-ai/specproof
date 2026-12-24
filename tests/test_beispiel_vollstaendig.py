"""Das Beispielprojekt zeigt jede Möglichkeit des Werkzeugs (EIN-0019).

Was möglich ist, liest der Test aus dem Werkzeug: Kommt dort etwas hinzu, schlägt er fehl, bis das Beispiel es zeigt.
Schnelle Prüfung der Dateien; den Ablauf des Beispiels spielt test_beispiel.py durch."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest
from hilfen import befehle_der_kommandozeile, schluessel_der_vorlage
from nachweis import glossar, kennungen, klaerungen, manuell, matrix

BEISPIEL = Path(__file__).resolve().parents[1] / "beispiel"
ANLEITUNG = (BEISPIEL / "README.md").read_text(encoding="utf-8")
EINSTELLUNGEN = (BEISPIEL / "nachweis.toml").read_text(encoding="utf-8")


def _teil(ueberschrift: str) -> str:
    """Abschnitt der Anleitung von dieser Überschrift bis zur nächsten."""
    rest = ANLEITUNG[ANLEITUNG.index(f"## {ueberschrift}\n") + 3:]
    return rest.split("\n## ", 1)[0]


def _feldzeilen() -> set[str]:
    """Bezeichnungen aller Feldzeilen, aus den Mustern ``FELD_…``. ``Covers:`` ist nur als Befund bekannt."""
    muster = [m.pattern for name, m in vars(kennungen).items() if name.startswith("FELD_")]
    return {re.match(r"\^([^:]+):", m).group(1) for m in muster} - {"Covers"}


def _punkte() -> tuple[klaerungen.Punkt, ...]:
    datei = BEISPIEL / "nachweis/klaerungen.md"
    liste, befunde = klaerungen.lies_text(datei.read_text(encoding="utf-8"), datei)
    assert liste is not None and befunde == []
    return liste.punkte


def _befehle_der_anleitung() -> dict[str, str]:
    """Befehl → Zweck aus der Tabelle „Befehle“."""
    zeilen = [z.split("|") for z in _teil("Befehle").splitlines() if z.startswith("| `python -m nachweis ")]
    return {z[1].strip().strip("`").split()[3]: z[2].strip() for z in zeilen}


def bekannt() -> dict[str, set[str]]:
    """Alle Möglichkeiten, die das Werkzeug kennt."""
    vorlagen = schluessel_der_vorlage("nachweis.toml") | schluessel_der_vorlage("nachweis-ohne-code.toml")
    return {
        "Stufe": set(kennungen.STUFEN),
        "Nachweisart": set(matrix.METHODEN) | set(matrix.OHNE_BELEG),
        "Feldzeile": _feldzeilen(),
        "Methode": set(manuell.METHODEN),
        "Urteil": set(manuell.URTEILE),
        "Ergebnis": set(matrix.ERGEBNISSE),
        "Art einer Klärung": set(klaerungen.ARTEN),
        "Status einer Klärung": set(klaerungen.STATUS),
        "Einstellung": {f"[{abschnitt}] {schluessel}".strip() for abschnitt, schluessel in vorlagen},
        "Befehl": set(befehle_der_kommandozeile()),
    }


def gezeigt() -> dict[str, set[str]]:
    """Alle Möglichkeiten, die in den Dateien des Beispiels vorkommen."""
    anforderungen = kennungen.sammle(BEISPIEL / "openspec/specs")
    spezifikation = (BEISPIEL / "openspec/specs/temperaturlogger/spec.md").read_text(encoding="utf-8")
    datensaetze = manuell.lies(BEISPIEL / "nachweis/nachweise")
    versuche = _teil("Ausprobieren")
    schritt_2 = ANLEITUNG[ANLEITUNG.index("**2. Tests und Nachweis.**"):ANLEITUNG.index("**3. Freigabe.**")]
    einstellungen = {
        f"[{abschnitt}]" if abschnitt == "kuerzel" else f"[{abschnitt}] {schluessel}"
        for abschnitt, werte in tomllib.loads(EINSTELLUNGEN).items() for schluessel in werte
    }
    return {
        "Stufe": {a.stufe for a in anforderungen},
        "Nachweisart": {n for a in anforderungen for n in a.teile.needs},
        "Feldzeile": set(re.findall(r"^([A-ZÄÖÜ][^:`\n]*):", spezifikation, re.MULTILINE))
        | set(re.findall(r"`([A-ZÄÖÜ][^:`\n]*):", versuche)),
        "Methode": {n.methode for n in datensaetze},
        "Urteil": {n.urteil for n in datensaetze},
        "Ergebnis": {e for e in matrix.ABGESCHLOSSEN if re.search(rf"\b{e}\b", schritt_2)}
        | {e for e in matrix.ERGEBNISSE if e not in matrix.ABGESCHLOSSEN and f"„{e}“" in versuche},
        "Art einer Klärung": {p.art for p in _punkte()},
        "Status einer Klärung": {p.status for p in _punkte()},
        "Einstellung": einstellungen,
        "Befehl": set(_befehle_der_anleitung()),
    }


def fehlende(moeglich: dict[str, set[str]], vorhanden: dict[str, set[str]]) -> list[str]:
    return [f"{was} fehlt im Beispiel: {wert}" for was, werte in moeglich.items() for wert in sorted(werte - vorhanden[was])]


# [utest~test_beispiel_zeigt_jede_moeglichkeit~1->req~EIN-0019~1]
def test_beispiel_zeigt_jede_moeglichkeit():
    assert fehlende(bekannt(), gezeigt()) == []


# [utest~test_neue_moeglichkeit_faellt_auf~1->req~EIN-0019~1]
@pytest.mark.parametrize("was", list(bekannt()))
def test_neue_moeglichkeit_faellt_auf(was):
    moeglich = bekannt()
    assert moeglich[was], "leere Quelle: Der Test prüfte nichts"
    moeglich[was] = moeglich[was] | {"erfunden"}
    assert fehlende(moeglich, gezeigt()) == [f"{was} fehlt im Beispiel: erfunden"]


# [utest~test_neue_feldzeile_wird_erkannt~1->req~EIN-0019~1]
def test_neue_feldzeile_wird_erkannt(monkeypatch):
    assert {"Verbindlichkeit", "Sichtbarkeit", "Kundenkennung", "Teil von", "Needs"} <= _feldzeilen()
    monkeypatch.setattr(kennungen, "FELD_ERFUNDEN", re.compile(r"^Erfunden:(.*)$"), raising=False)
    assert "Feldzeile fehlt im Beispiel: Erfunden" in fehlende(bekannt(), gezeigt())


# [utest~test_anforderungen_des_beispiels~1->req~EIN-0019~1]
def test_anforderungen_des_beispiels():
    """Was schon vor der ersten Baseline wirkt, steht in der Spezifikation und nicht nur unter „Ausprobieren“."""
    anforderungen = kennungen.sammle(BEISPIEL / "openspec/specs")
    assert {a.stufe for a in anforderungen} == set(kennungen.STUFEN)
    assert {n for a in anforderungen for n in a.teile.needs} == set(matrix.METHODEN) | set(matrix.OHNE_BELEG)
    assert any(a.intern for a in anforderungen) and any(a.teil_von for a in anforderungen)
    assert any(a.kundenkennungen for a in anforderungen)


# [utest~test_nachbesserung_loest_nicht_bestandene_messung_ab~1->req~EIN-0019~1]
def test_nachbesserung_loest_nicht_bestandene_messung_ab():
    datensaetze = manuell.lies(BEISPIEL / "nachweis/nachweise")
    durchgefallen = [n for n in datensaetze if n.urteil == manuell.NICHT_BESTANDEN]
    assert durchgefallen
    for alt in durchgefallen:
        neuer = [n for n in datensaetze if (n.kennung, n.methode) == (alt.kennung, alt.methode) and n.datum > alt.datum]
        assert [n.urteil for n in neuer] == [manuell.BESTANDEN], alt


# [utest~test_klaerungen_ohne_datum_als_frist~1->req~EIN-0019~1]
def test_klaerungen_ohne_datum_als_frist():
    """Ein Datum wäre irgendwann überfällig; das Beispiel sähe dann je nach Kalender anders aus."""
    punkte = _punkte()
    assert {p.art for p in punkte} == set(klaerungen.ARTEN) and {p.status for p in punkte} == set(klaerungen.STATUS)
    assert all(p.frist.datum is None for p in punkte)


# [utest~test_glossar_des_beispiels~1->req~EIN-0019~1]
def test_glossar_des_beispiels():
    """Drei Begriffe: mit und ohne Kundenwort, mit und ohne Bezug; die Anleitung erklärt sie."""
    datei = BEISPIEL / "nachweis/glossar.md"
    gelesen, befunde = glossar.lies_text(datei.read_text(encoding="utf-8"), datei)
    assert befunde == [] and len(gelesen.begriffe) == 3
    assert {bool(b.kundenwort) for b in gelesen.begriffe} == {bool(b.bezug) for b in gelesen.begriffe} == {True, False}
    anforderungen = (BEISPIEL / "openspec/specs/temperaturlogger/spec.md").read_text(encoding="utf-8")
    assert all(b.begriff in anforderungen for b in gelesen.begriffe)
    assert "**Glossar.**" in ANLEITUNG and all(f"„{b.begriff}“" in ANLEITUNG for b in gelesen.begriffe if b.kundenwort or not b.bezug)


def leere_ohne_kommentar(text: str) -> list[str]:
    zeilen = text.splitlines()
    leer = [i for i, z in enumerate(zeilen) if re.match(r"""\w+\s*=\s*(\[\s*\]|""|'')\s*$""", z)]
    return [zeilen[i] for i in leer if not zeilen[i - 1].startswith("# ")]


# [utest~test_leere_einstellung_mit_kommentar~1->req~EIN-0019~1]
def test_leere_einstellung_mit_kommentar():
    assert "berichte = []" in EINSTELLUNGEN and leere_ohne_kommentar(EINSTELLUNGEN) == []
    assert leere_ohne_kommentar('[a]\n# wofür\nx = []\ny = ""\n') == ['y = ""']  # Gegenprobe


# [utest~test_anleitung_nennt_jeden_befehl_mit_zweck~1->req~EIN-0019~1]
def test_anleitung_nennt_jeden_befehl_mit_zweck():
    befehle = _befehle_der_anleitung()
    assert set(befehle) == set(befehle_der_kommandozeile())
    assert all(len(zweck) > 15 for zweck in befehle.values()), befehle


# [utest~test_was_den_stand_offen_liesse_steht_unter_ausprobieren~1->req~EIN-0019~1]
def test_was_den_stand_offen_liesse_steht_unter_ausprobieren():
    versuche = _teil("Ausprobieren")
    assert f"„{matrix.NICHT_ERFUELLT}“" in versuche and f"„{matrix.NICHT_GEPRUEFT}“" in versuche
    assert "`interne = false`" in versuche
