"""Fehler und offene Anforderungen getrennt (KET-0017), fehlerhafte Verweise mit Fundstelle (KET-0018), ab 1.18.0."""

import os
import subprocess
from pathlib import Path

import pytest

from hilfen import anforderung_neu, echtes_oft, messprotokoll, spec_md
from nachweis import kennungen, manuell, oft, pruefung
from nachweis.__main__ import main

CACHE = Path(__file__).resolve().parents[1] / ".cache"
SPEZIFIKATION = "openspec/specs/x/spec.md"
KLAERUNG_OHNE_ART = "| Nr | Art | Punkt | Zuständig | Status |\n|---|---|---|---|---|\n| K-1 | Idee | Wer? | Wir | offen |\n"


def verweis(inhalt: str) -> str:
    """Ein Verweis als Testdatum, nie wörtlich mit Klammern: OpenFastTrace liest auch diesen Quelltext."""
    return "[" + inhalt + "]"


def projekt(wurzel: Path, *bloecke: str, **dateien: str) -> Path:
    """Ein Projekt mit Umsetzung in ``src/a.py`` und Tests in ``tests/t.py``; ein Verweis je Zeile, ohne Klammern."""
    inhalte = {SPEZIFIKATION: spec_md(*bloecke), "src/a.py": "", "tests/t.py": ""}
    for pfad, text in dateien.items():
        pfad = {"src": "src/a.py", "tests": "tests/t.py"}.get(pfad, pfad)
        als_verweise = pfad.endswith((".py", ".s", ".vhi"))
        inhalte[pfad] = "".join(f"# {verweis(z)}\n" if z else "\n" for z in text.split("\n")) if als_verweise else text
    for pfad, text in inhalte.items():
        (wurzel / pfad).parent.mkdir(parents=True, exist_ok=True)
        (wurzel / pfad).write_text(text, encoding="utf-8")
    return wurzel


def geprueft(wurzel: Path, oft_lauf=None) -> pruefung.Ergebnis:
    kein_tag = subprocess.CompletedProcess([], 0, "", "")
    return pruefung.pruefe_projekt(wurzel, oft_lauf or echtes_oft(wurzel), lambda args: kein_tag)


def ausgabe(wurzel: Path) -> list[str]:
    """Die Ausgabe Zeile für Zeile, Pfade ohne den Ordner des Projekts."""
    return geprueft(wurzel).ausgabe().replace(wurzel.as_posix() + "/", "").split("\n")


def anf(name: str, needs: str = "impl, utest", stufe: str = "MUST", revision: int = 1, teil_von: str = "") -> str:
    return anforderung_neu(f"req~{name}~{revision}", name, stufe, needs=needs, teil_von=teil_von)


# ---------------------------------------------------------------- Das Projekt aus dem Ticket (#75)

VIELE = [f"FNC-{n:04}" for n in range(1, 67)]
ZWEI_UMGESETZT = {"src": "impl->req~FNC-0065~1, req~FNC-0066~1", "tests": "utest~test_a~1->req~FNC-0065~1, req~FNC-0066~1"}


# [itest~test_nur_umsetzung_fehlt~1->req~KET-0017~1]
def test_nur_umsetzung_fehlt(git_repo, monkeypatch, capsys):
    monkeypatch.setenv("NACHWEIS_CACHE", os.environ.get("NACHWEIS_CACHE", str(CACHE)))
    wurzel = projekt(git_repo.wurzel, *map(anf, VIELE), **ZWEI_UMGESETZT)
    git_repo.commit()
    assert main(["pruefen", "--wurzel", str(wurzel)]) == 1
    text = capsys.readouterr().out
    assert text.endswith("\n\nErgebnis: kein Fehler, 64 Anforderungen offen\n") and "Fehler (" not in text
    gruppe = text.split("Offen (64 von 66 Anforderungen):\n")[1].split("\n\nErgebnis")[0]
    assert gruppe.startswith("  - ohne impl, utest (64): FNC-0001, FNC-0002, ")
    assert gruppe.split("): ")[1].replace("\n", " ").replace(",", "").split() == VIELE[:64]
    assert all(z.startswith("    FNC-") and len(z) <= 118 for z in gruppe.split("\n")[1:]) and gruppe.count("\n") > 3


# [itest~test_fehler_neben_offenen_anforderungen~1->req~KET-0017~1, req~KET-0018~1]
def test_fehler_neben_offenen_anforderungen(tmp_path):
    src = ZWEI_UMGESETZT["src"] + "\n" * 13 + "impl->req~FNC-0190~1"
    zeilen = ausgabe(projekt(tmp_path, *map(anf, VIELE), **{**ZWEI_UMGESETZT, "src": src}))
    assert zeilen[:4] == [
        "Fehler (1):", "  - src/a.py:14: Verweis auf req~FNC-0190~1 – diese Anforderung gibt es nicht", "",
        "Offen (64 von 66 Anforderungen):",
    ]
    assert zeilen[-2:] == ["", "Ergebnis: 1 Fehler, 64 Anforderungen offen"]


# ---------------------------------------------------------------- Zwei Gruppen


# [itest~test_nur_ein_fehler~1->req~KET-0017~1]
def test_nur_ein_fehler(tmp_path):
    wurzel = projekt(tmp_path, anf("a", "impl"), src="impl->req~a~1", **{
        "nachweis.toml": '[klaerungen]\ndatei = "k.md"\n', "k.md": KLAERUNG_OHNE_ART,
    })
    ergebnis = geprueft(wurzel)
    zeilen = ausgabe(wurzel)
    assert zeilen[0] == "Fehler (1):" and zeilen[1].startswith("  - k.md:3: ") and "Idee" in zeilen[1]
    assert zeilen[2:] == ["", "Ergebnis: 1 Fehler, keine Anforderung offen"] and not ergebnis.ok


# [itest~test_offen_nach_dem_was_fehlt~1->req~KET-0017~1]
def test_offen_nach_dem_was_fehlt(tmp_path):
    """In der Reihenfolge der Needs-Zeile, auch wenn OpenFastTrace eine andere nennt."""
    bloecke = [anf("SAF-0001"), anf("SAF-0002"), anf("SAF-0003", "utest, impl"), anf("SAF-0004"), anf("SAF-0005", "meas")]
    zeilen = ausgabe(projekt(tmp_path, *bloecke, src="impl->req~SAF-0002~1"))
    assert zeilen == [
        "Offen (5 von 5 Anforderungen):", "  - ohne impl, utest (2): SAF-0001, SAF-0004", "  - ohne utest (1): SAF-0002",
        "  - ohne utest, impl (1): SAF-0003", "  - ohne meas (1): SAF-0005", "", "Ergebnis: kein Fehler, 5 Anforderungen offen",
    ]


# [itest~test_oberanforderung_mit_offenem_teil~1->req~KET-0017~1]
def test_oberanforderung_mit_offenem_teil(tmp_path):
    bloecke = [anf("o", "req"), anf("t-1", "utest", teil_von="req~o~1"), anf("t-2", "utest", teil_von="req~o~1")]
    assert ausgabe(projekt(tmp_path, *bloecke, tests="utest~test_a~1->req~t-1~1")) == [
        "Offen (2 von 3 Anforderungen):", "  - ohne utest (1): t-2",
        f"  - {SPEZIFIKATION}:9: Oberanforderung o ist nicht vollständig belegt; offen: Teil t-2 (ohne utest)", "",
        "Ergebnis: kein Fehler, 2 Anforderungen offen",
    ]


# [itest~test_ausgenommene_ist_nicht_offen~1->req~KET-0017~1]
def test_ausgenommene_ist_nicht_offen(tmp_path):
    bloecke = [anf("a", "impl"), anf("b", stufe="MAY")]
    assert ausgabe(projekt(tmp_path, *bloecke, src="impl->req~a~1")) == ["Nachweiskette in Ordnung."]
    # Gegenprobe: Fehlt daneben eine verlangte Umsetzung, ist nur diese offen.
    assert ausgabe(projekt(tmp_path / "ohne", *bloecke)) == [
        "Offen (1 von 2 Anforderungen):", "  - ohne impl (1): a", "", "Ergebnis: kein Fehler, 1 Anforderung offen",
    ]


# [itest~test_beleg_der_selbst_einen_beleg_verlangt~1->req~KET-0017~1]
def test_beleg_der_selbst_einen_beleg_verlangt(tmp_path):
    """OpenFastTrace kennt Verweise, die ihrerseits etwas verlangen. Fehlt es, ist die Anforderung offen."""
    assert ausgabe(projekt(tmp_path, anf("a", "impl"), src="impl~x~1->req~a~1>>itest")) == [
        "Offen (1 von 1 Anforderung):", "  - mit unvollständigem Beleg (1): a", "", "Ergebnis: kein Fehler, 1 Anforderung offen",
    ]


# ---------------------------------------------------------------- Fehlerhafte Verweise

UMGESETZT = {"src": "impl->req~SAF-0002~2", "tests": "utest~test_a~1->req~SAF-0002~2"}


# [itest~test_jeder_fehlerhafte_verweis_mit_fundstelle~1->req~KET-0018~1]
@pytest.mark.parametrize("dateien, fehler, offen", [
    ({"src": "impl->req~SAF-0002~2\n\nimpl->req~SAF-9~1"}, ["src/a.py:3: Verweis auf req~SAF-9~1 – diese Anforderung gibt es nicht"], 0),
    ({"src": "impl->req~SAF-0002~1"}, ["src/a.py:1: Verweis auf req~SAF-0002~1 – gültig ist Revision 2"], 1),
    ({"src": "impl->req~SAF-0002~2, req~SAF-0002~3"}, ["src/a.py:1: Verweis auf req~SAF-0002~3 – gültig ist Revision 2"], 0),
    ({"tests": "utest~test_a~1->req~SAF-0002~2\nitest~test_b~1->req~SAF-0002~2"},
     ["tests/t.py:2: Verweis auf req~SAF-0002~2 – die Anforderung verlangt „itest“ nicht"], 0),
    ({"tests/u.py": "\nutest~test_a~1->req~SAF-0002~2"}, [
        "tests/t.py:1: Der Name „test_a“ steht in mehreren Verweisen, auch in tests/u.py:2",
        "tests/u.py:2: Der Name „test_a“ steht in mehreren Verweisen, auch in tests/t.py:1",
    ], 0),
    ({"src/start.s": "\n\nimpl->req~SAF-9~1"}, ["src/start.s:3: Verweis auf req~SAF-9~1 – diese Anforderung gibt es nicht"], 0),
    ({"nachweise/a/mp-01.toml": "# Protokoll\n" + messprotokoll("req~SAF-0002~2")},
     ["nachweise/a/mp-01.toml:2: Verweis auf req~SAF-0002~2 – die Anforderung verlangt „meas“ nicht"], 0),
    ({"src/doku.md": "# Titel\n\n`req~fremd~1`\n\nText.\n\nNeeds: impl\n"},
     ["src/doku.md:3: Kennung req~fremd~1 steht in keiner Spezifikation und ist nicht vollständig belegt"], 0),
])
def test_jeder_fehlerhafte_verweis_mit_fundstelle(tmp_path, dateien, fehler, offen):
    ergebnis = geprueft(projekt(tmp_path, anf("SAF-0002", revision=2), **{**UMGESETZT, **dateien}))
    assert (ergebnis.fehler, ergebnis.offen.anzahl) == (fehler, offen) and not ergebnis.ok


# [itest~test_selbst_gelesene_mit_kopie_der_spezifikation~1->req~KET-0018~1]
def test_selbst_gelesene_mit_kopie_der_spezifikation(tmp_path):
    """Mit Teilanforderungen liegen Kopie und erzeugte Verweise nebeneinander; genannt wird das Projekt."""
    bloecke = [anf("o", "req"), anf("t", "impl", teil_von="req~o~1")]
    wurzel = projekt(tmp_path, *bloecke, **{
        "src/start.s": "impl->req~t~1\nimpl->req~weg~1", "nachweise/mp-01.toml": messprotokoll("req~t~1"),
    })
    assert geprueft(wurzel).fehler == [
        "nachweise/mp-01.toml:1: Verweis auf req~t~1 – die Anforderung verlangt „meas“ nicht",
        "src/start.s:2: Verweis auf req~weg~1 – diese Anforderung gibt es nicht",
    ]


# [itest~test_was_die_spezifikation_betrifft_steht_nur_einmal_da~1->req~KET-0018~1]
@pytest.mark.parametrize("bloecke, text", [
    ([anf("SAF-0002", revision=2), anf("SAF-0002", revision=2)], "ist mehrfach vergeben"),
    ([anf("SAF-0002", revision=2, teil_von="req~weg~1")], "gibt es nicht"),
    ([anf("SAF-0002", revision=2, teil_von="req~o~1"), anf("o", "req", revision=2)], "gültig ist Revision 2"),
    ([anf("SAF-0002", revision=2, teil_von="req~o~1"), anf("o", "impl", stufe="MAY")], "nennt „req“ nicht"),
])
def test_was_die_spezifikation_betrifft_steht_nur_einmal_da(tmp_path, bloecke, text):
    (fehler,) = geprueft(projekt(tmp_path, *bloecke, **UMGESETZT)).fehler
    assert text in fehler and SPEZIFIKATION in fehler


# [utest~test_mangel_ohne_zuordnung~1->req~KET-0018~1]
def test_mangel_ohne_zuordnung(tmp_path):
    """Zählt OpenFastTrace anders als die Prüfung, ist das ein Fehler, nach oben wie nach unten."""
    wurzel = projekt(tmp_path, anf("a", "impl"))
    aspec = (
        f'<specdocument><specobjects doctype="req"><specobject><id>a</id><version>1</version><sourcefile>{SPEZIFIKATION}</sourcefile>'
        "<coverage><needscoverage><needsobj>impl</needsobj></needscoverage><deepCoverageStatus>UNCOVERED</deepCoverageStatus>"
        "<uncoveredTypes><uncoveredType>impl</uncoveredType></uncoveredTypes></coverage></specobject></specobjects></specdocument>"
    )

    def fehler(urteil: str, code: int = 1) -> list[str]:
        ergebnis = geprueft(wurzel, lambda args: subprocess.CompletedProcess([], code, aspec if "aspec" in args else urteil, ""))
        assert ergebnis.offen == pruefung.Offen((("ohne impl", ("a",)),))
        return ergebnis.fehler

    assert fehler("not ok - 1 total, 1 direct, 0 transitive defects") == []
    assert fehler("not ok - 1 total, 1 direct, 1 transitive defects") == [
        "Von OpenFastTrace gemeldete Mängel: 2, davon zugeordnet: 1 (Bericht siehe oben)"
    ]
    assert fehler("ok - 1 total", 0) == ["Von OpenFastTrace gemeldete Mängel: 0, davon zugeordnet: 1 (Bericht siehe oben)"]
    unklar = ["OpenFastTrace meldet kein eindeutiges Ergebnis (Bericht siehe oben)"]
    assert fehler("ok - 1 total", 1) == fehler("not ok - 1 total") == unklar


def element(kennung: str, datei: str, *ziele: str, zeile: int = 4) -> oft.Element:
    return oft.Element(kennung, datei, True, (), ("impl",), (), zeile, ziele)


# [utest~test_mehrere_revisionen_nennen_die_neueste~1->req~KET-0018~1]
def test_mehrere_revisionen_nennen_die_neueste():
    """Als Zahl verglichen, und jedes beteiligte Element zählt einmal, auch bei zwei Fehlern in einem Verweis."""

    neun, zehn = (element(f"req~a~{n}", "openspec/specs/x/spec.md") for n in (9, 10))
    falsch = element("impl~x~0", "./src//a.py", "req~a~10", "req~a~8", "req~weg~1")
    assert pruefung.fehlerhafte_verweise([neun, falsch, zehn], [], "openspec/specs") == ([
        "src/a.py:4: Verweis auf req~a~8 – gültig ist Revision 10", "src/a.py:4: Verweis auf req~weg~1 – diese Anforderung gibt es nicht",
    ], 3)


# [utest~test_fehler_nach_datei_und_zeile_sortiert~1->req~KET-0018~1]
def test_fehler_nach_datei_und_zeile_sortiert():
    """Nach der Zeile als Zahl: 9 steht vor 10."""
    verweise = [element(f"impl~{i}~0", datei, "req~weg~1", zeile=zeile) for i, (datei, zeile) in enumerate([("b.py", 1), ("a.py", 10), ("a.py", 9)])]
    fehler, _ = pruefung.fehlerhafte_verweise(verweise, [], "openspec/specs")
    assert [f.split(": ")[0] for f in fehler] == ["a.py:9", "a.py:10", "b.py:1"]


# [utest~test_doppelter_name_nennt_jede_andere_stelle~1->req~KET-0018~1]
def test_doppelter_name_nennt_jede_andere_stelle():
    drei = [element("utest~t~1", "t.py", zeile=zeile) for zeile in (1, 5, 9)]
    fehler, zahl = pruefung.fehlerhafte_verweise(drei, [], "openspec/specs")
    assert fehler[1] == "t.py:5: Der Name „t“ steht in mehreren Verweisen, auch in t.py:1, t.py:9" and (len(fehler), zahl) == (3, 3)


# [utest~test_fundstelle_mit_umgekehrtem_schraegstrich~1->req~KET-0018~1]
def test_fundstelle_mit_umgekehrtem_schraegstrich():
    quellen = pruefung.Quellen(["src"], None, "openspec/specs", Path("tmp/abc/verweise"), [("src/a.s", 3), ("src/b.s", 8)])
    assert quellen.fundstelle("C:\\tmp\\abc\\verweise\\manuell.py", 3) == ("src/b.s", 8)
    assert quellen.fundstelle("src\\c.py", 3) == ("src\\c.py", 3)


# ---------------------------------------------------------------- Bausteine


# [utest~test_umbruch_nur_zwischen_den_kennungen~1->req~KET-0017~1]
def test_umbruch_nur_zwischen_den_kennungen():
    """Eine Kennung bleibt ganz, damit man sie suchen kann: kein Umbruch am Bindestrich, auch nicht bei einer überlangen."""
    namen = (*(f"alarm-grenze-{'x' * n}" for n in range(1, 40)), "lang-" * 30 + "ende")
    zeilen = pruefung.Offen((("ohne impl", namen),)).zeilen()[0].split("\n")
    assert zeilen[0].startswith("ohne impl (40): alarm-grenze-x, ") and len(zeilen) > 5
    assert [n for z in zeilen for n in z.removeprefix("ohne impl (40): ").strip().rstrip(",").split(", ")] == list(namen)
    assert 100 < max(map(len, zeilen[:-1])) <= pruefung.BREITE < len(zeilen[-1])


# [utest~test_ziele_eines_verweises_aus_dem_bericht~1->req~KET-0018~1]
def test_ziele_eines_verweises_aus_dem_bericht():
    ziel = "<coveredType><id>{}</id><version>{}</version><doctype>req</doctype></coveredType>"
    (element, ohne) = oft.lies_aspec(
        '<specdocument><specobjects doctype="utest"><specobject><id>t</id><version>1</version><sourcefile>a.py</sourcefile><covering>'
        + ziel.format("a", 1) + ziel.format("ü.b", 12) + "</covering></specobject><specobject><id>u</id></specobject></specobjects></specdocument>"
    )
    assert element.ziele == ("req~a~1", "req~ü.b~12") and ohne.ziele == ()


# [utest~test_zeile_der_kennung_im_datensatz~1->req~KET-0018~1]
@pytest.mark.parametrize("kopf, zeile", [("", 1), ("# kennung fehlt oft\r\n\r\n", 3)])
def test_zeile_der_kennung_im_datensatz(tmp_path, kopf, zeile):
    for schluessel in ("kennung", '"kennung"'):
        (tmp_path / "m.toml").write_bytes((kopf + messprotokoll("req~a~1").replace("kennung", schluessel)).encode())
        (nachweis,) = manuell.lies(tmp_path)
        (text,) = manuell.verweise([nachweis], {"req~a~1"}, tmp_path)
        assert (text.datei, text.zeile, str(text)) == (tmp_path / "m.toml", zeile, "# " + verweis("meas~m~1->req~a~1"))
    # TOML erlaubt Schreibweisen, die niemand sucht. Dann zählt der Anfang der Datei.
    (tmp_path / "m.toml").write_text(messprotokoll("req~a~1").replace("kennung", '"kennun\\u0067"'), encoding="utf-8")
    assert [n.zeile for n in manuell.lies(tmp_path)] == [1]


# [utest~test_nicht_eingelesene_ist_nicht_offen~1->req~KET-0017~1, req~KET-0005~1]
def test_nicht_eingelesene_ist_nicht_offen():
    anforderungen = kennungen.lies_anforderungen(spec_md(anf("a"), anf("b")), Path(SPEZIFIKATION))
    b = oft.Element("req~b~1", SPEZIFIKATION, False, ("utest", "impl"), ("impl", "utest"))
    assert pruefung.offene_anforderungen(anforderungen, [b], set()) == pruefung.Offen((("ohne impl, utest", ("b",)),))
    assert pruefung.offene_anforderungen(anforderungen, [b], {"req~b~1"}) == pruefung.Offen()
