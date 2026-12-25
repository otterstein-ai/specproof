from pathlib import Path

import pytest

from nachweis import junit


def schreibe(tmp_path, inhalt, name="junit.xml"):
    datei = tmp_path / name
    datei.write_text(inhalt, encoding="utf-8")
    return datei


def suite(*faelle: str) -> str:
    return "<testsuites><testsuite>" + "".join(faelle) + "</testsuite></testsuites>"


def fall(gruppe: str, name: str, ergebnis: str = "") -> str:
    return f'<testcase classname="{gruppe}" name="{name}">{ergebnis}</testcase>'


PYTEST_XML = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest" timestamp="2026-12-04T17:31:00.123456+01:00">
  <testcase classname="tests.test_a" name="test_gut" time="0.01"/>
  <testcase classname="tests.test_a" name="test_rot" time="0.01"><failure message="assert"/></testcase>
  <testcase classname="tests.test_a" name="test_kaputt" time="0.01"><error message="boom"/></testcase>
  <testcase classname="tests.test_a" name="test_aus" time="0.01"><skipped message="später"/></testcase>
  <testcase classname="tests.test_a" name="test_param[a]" time="0.01"/>
  <testcase classname="tests.test_a" name="test_param[b/c]" time="0.01"><failure/></testcase>
</testsuite></testsuites>"""


def test_status_je_test(tmp_path):
    ergebnisse = junit.lies([schreibe(tmp_path, PYTEST_XML)])
    assert {e.name: e.status for e in ergebnisse} == {
        "test_gut": junit.BESTANDEN,
        "test_rot": junit.FEHLGESCHLAGEN,
        "test_kaputt": junit.FEHLER,
        "test_aus": junit.UEBERSPRUNGEN,
        "test_param": junit.FEHLGESCHLAGEN,
    }
    assert ergebnisse.finde("test_gut").datum == "2026-12-04"


# [utest~test_pytest_varianten_das_schlechteste_zaehlt~1->req~MAT-0008~2]
def test_pytest_varianten_das_schlechteste_zaehlt(tmp_path):
    assert junit.lies([schreibe(tmp_path, PYTEST_XML)]).finde("test_param").status == junit.FEHLGESCHLAGEN


# [utest~test_parametrisierter_googletest_zaehlt_als_ein_test~1->req~MAT-0008~2]
def test_parametrisierter_googletest_zaehlt_als_ein_test(tmp_path):
    xml = suite(fall("Inst/FooTest", "DoesBlah/0"), fall("Inst/FooTest", "DoesBlah/kalt/1"))
    ergebnisse = junit.lies([schreibe(tmp_path, xml)])
    assert len(ergebnisse) == 1
    assert ergebnisse.finde("DoesBlah").status == junit.BESTANDEN
    assert ergebnisse.finde("FooTest.DoesBlah").status == junit.BESTANDEN


# [utest~test_parametrisierter_googletest_eine_variante_rot~1->req~MAT-0008~2]
def test_parametrisierter_googletest_eine_variante_rot(tmp_path):
    xml = suite(fall("Inst/FooTest", "DoesBlah/0"), fall("Inst/FooTest", "DoesBlah/1", "<failure/>"))
    assert junit.lies([schreibe(tmp_path, xml)]).finde("DoesBlah").status == junit.FEHLGESCHLAGEN


# [utest~test_typisierter_googletest_ist_nicht_mehrdeutig~1->req~MAT-0008~2]
def test_typisierter_googletest_ist_nicht_mehrdeutig(tmp_path):
    xml = suite(fall("FooTest/0", "Init"), fall("FooTest/1", "Init"), fall("Prefix/FooTest/2", "Init"))
    treffer = junit.lies([schreibe(tmp_path, xml)]).finde("Init")
    assert isinstance(treffer, junit.TestErgebnis) and treffer.gruppe == "FooTest"


@pytest.mark.parametrize(
    "gruppe, erwartet",
    [("Inst/FooTest", "FooTest"), ("FooTest/0", "FooTest"), ("Prefix/FooTest/0", "FooTest"), ("tests.test_a", "tests.test_a"), ("", ""),
     (" 0/1 ", "0/1")],
)
def test_basisgruppe(gruppe, erwartet):
    assert junit.basisgruppe(gruppe) == erwartet


def test_einzelne_testsuite_ohne_huelle(tmp_path):
    xml = '<testsuite name="unity"><testcase classname="test_temp" name="test_alarm"/></testsuite>'
    assert junit.lies([schreibe(tmp_path, xml)]).finde("test_alarm").status == junit.BESTANDEN


# [utest~test_geschachtelte_suiten~1->req~MAT-0007~1]
@pytest.mark.parametrize("huelle", ["testsuite", "testsuites"])
def test_geschachtelte_suiten(tmp_path, huelle):
    """Jeder Testfall zählt, gleich wie tief er steht, und keiner doppelt. Ohne eigenes Datum gilt das der Suite darüber."""
    xml = (
        f'<{huelle} timestamp="2026-12-01T08:00:00"><properties/>{fall("a", "test_aussen")}'
        f'<testsuite>{fall("b", "test_innen")}<testsuite>{fall("c", "test_tief", "<failure/>")}</testsuite></testsuite>'
        f'<testsuite timestamp="2026-12-03T08:00:00"><testsuite>{fall("d", "test_neben")}</testsuite></testsuite></{huelle}>'
    )
    assert list(junit.lies([schreibe(tmp_path, xml)])) == [
        junit.TestErgebnis("test_aussen", junit.BESTANDEN, "2026-12-01", "a"),
        junit.TestErgebnis("test_innen", junit.BESTANDEN, "2026-12-01", "b"),
        junit.TestErgebnis("test_tief", junit.FEHLGESCHLAGEN, "2026-12-01", "c"),
        junit.TestErgebnis("test_neben", junit.BESTANDEN, "2026-12-03", "d"),
    ]


# [utest~test_geschachtelte_kopien_zaehlen_einmal~1->req~MAT-0014~1]
def test_geschachtelte_kopien_zaehlen_einmal(tmp_path):
    innen = fall("mutants/tests/test_a.py", "test_x")
    xml = f"<testsuite><testsuite><testsuite>{innen}</testsuite></testsuite></testsuite>"
    ergebnisse = junit.lies([schreibe(tmp_path, xml)])
    assert (len(ergebnisse), ergebnisse.uebergangen) == (0, 1)


# [utest~test_gleichnamige_tests_ohne_verweis_sind_kein_fehler~1->req~MAT-0007~1]
def test_gleichnamige_tests_ohne_verweis_sind_kein_fehler(tmp_path):
    xml = suite(fall("tests.a", "test_init"), fall("tests.b", "test_init"), fall("tests.a", "test_alarm"))
    ergebnisse = junit.lies([schreibe(tmp_path, xml)])
    assert len(ergebnisse) == 3
    assert ergebnisse.finde("test_alarm").status == junit.BESTANDEN


# [utest~test_verweis_auf_gleichnamige_tests_ist_mehrdeutig~1->req~MAT-0007~1]
def test_verweis_auf_gleichnamige_tests_ist_mehrdeutig(tmp_path):
    xml = suite(fall("tests.b", "test_init"), fall("tests.a", "test_init"))
    assert junit.lies([schreibe(tmp_path, xml)]).finde("test_init") == junit.Mehrdeutig(("tests.a", "tests.b"))


# [utest~test_verweis_mit_gruppe_waehlt_den_test~1->req~MAT-0007~1]
def test_verweis_mit_gruppe_waehlt_den_test(tmp_path):
    xml = suite(fall("Zaehler", "Init"), fall("Alarm", "Init", "<failure/>"))
    ergebnisse = junit.lies([schreibe(tmp_path, xml)])
    assert ergebnisse.finde("Zaehler.Init").status == junit.BESTANDEN
    assert ergebnisse.finde("Alarm.Init").status == junit.FEHLGESCHLAGEN


# [utest~test_verweis_mit_gruppe_ueber_instanzteil~1->req~MAT-0007~1]
def test_verweis_mit_gruppe_ueber_instanzteil(tmp_path):
    xml = suite(fall("Inst/FooTest", "DoesBlah/0"), fall("Anders", "DoesBlah"))
    ergebnisse = junit.lies([schreibe(tmp_path, xml)])
    assert ergebnisse.finde("FooTest.DoesBlah").gruppe == "FooTest"
    assert isinstance(ergebnisse.finde("DoesBlah"), junit.Mehrdeutig)


def test_unbekannter_verweis(tmp_path):
    assert junit.lies([schreibe(tmp_path, suite(fall("a", "test_x")))]).finde("test_y") is None


def test_mehrere_dateien(tmp_path):
    a = schreibe(tmp_path, '<testsuite><testcase classname="a" name="test_eins"/></testsuite>', "a.xml")
    b = schreibe(tmp_path, '<testsuite><testcase classname="b" name="test_zwei"><failure/></testcase></testsuite>', "b.xml")
    ergebnisse = junit.lies([a, b])
    assert ergebnisse.finde("test_eins").status == junit.BESTANDEN
    assert ergebnisse.finde("test_zwei").status == junit.FEHLGESCHLAGEN


# [utest~test_faelle_ohne_angaben_und_ohne_datum~1->req~MAT-0007~1]
def test_faelle_ohne_angaben_und_ohne_datum(tmp_path):
    leer = junit.lies([schreibe(tmp_path, suite("<testcase/>"))])
    assert list(leer) == [junit.TestErgebnis("", junit.BESTANDEN, "", "")] and leer.uebergangen == 0
    assert junit.Testergebnisse().uebergangen == 0


# [utest~test_arbeitskopie_mit_umgekehrtem_schraegstrich~1->req~MAT-0014~1]
def test_arbeitskopie_mit_umgekehrtem_schraegstrich(tmp_path):
    kopie = ".stryker-tmp\\sandbox-1\\test\\a.test.js"
    xml = suite(fall(kopie, "meldet"), fall(kopie, "schweigt"), fall("test/a.test.js", "meldet"))
    ergebnisse = junit.lies([schreibe(tmp_path, xml)])
    assert (len(ergebnisse), ergebnisse.uebergangen) == (1, 2)


# [utest~test_reihenfolge_der_varianten~1->req~MAT-0008~2]
def test_reihenfolge_der_varianten():
    """Das schlechteste Ergebnis zählt, wo es auch steht; bei gleichem Ergebnis bleibt das zuerst gelesene."""
    def e(status: str, datum: str) -> junit.TestErgebnis:
        return junit.TestErgebnis("t", status, datum, "g")

    rot, gruen, spaeter = e(junit.FEHLGESCHLAGEN, "2026-01-01"), e(junit.BESTANDEN, "2026-01-02"), e(junit.BESTANDEN, "2026-01-03")
    assert list(junit.Testergebnisse([rot, gruen])) == [rot]
    assert list(junit.Testergebnisse([gruen, spaeter])) == [gruen]
    assert list(junit.Testergebnisse([gruen, rot, spaeter])) == [rot]


# ---------------------------------------------------------------- Rust: Tests in Modulen (1.17.0)

NEXTEST = Path(__file__).parent / "daten" / "nextest-0.9.154.xml"


def rust(tmp_path, *faelle: str) -> junit.Testergebnisse:
    return junit.lies([schreibe(tmp_path, suite(*faelle))])


def treffer(ergebnisse: junit.Testergebnisse, verweis: str) -> tuple[str, str]:
    ergebnis = ergebnisse.finde(verweis)
    assert isinstance(ergebnis, junit.TestErgebnis), (verweis, ergebnis)
    return ergebnis.gruppe, ergebnis.status


# [utest~test_rust_test_im_modul~1->req~MAT-0016~1]
def test_rust_test_im_modul():
    ergebnisse = junit.lies([NEXTEST])
    assert treffer(ergebnisse, "alarm_ueber_28_grad") == ("beispiel.tests", junit.FEHLGESCHLAGEN)
    assert treffer(ergebnisse, "tests.alarm_ueber_28_grad") == ("beispiel.tests", junit.FEHLGESCHLAGEN)
    assert ergebnisse.finde("ausgelassen") is None  # #[ignore] steht nicht im Bericht


# [utest~test_rust_gleicher_name_in_zwei_dateien~1->req~MAT-0016~1]
def test_rust_gleicher_name_in_zwei_dateien():
    ergebnisse = junit.lies([NEXTEST])
    assert ergebnisse.finde("gleicher_name") == junit.Mehrdeutig(("beispiel.betrieb", "beispiel.start"))
    assert treffer(ergebnisse, "start.gleicher_name") == ("beispiel.start", junit.BESTANDEN)
    assert treffer(ergebnisse, "betrieb.gleicher_name") == ("beispiel.betrieb", junit.FEHLGESCHLAGEN)


# [utest~test_rust_bibliothek_und_programm~1->req~MAT-0016~1, req~MAT-0008~2]
def test_rust_bibliothek_und_programm():
    """Zwei verschiedene Tests, keine Varianten wie ``Inst/FooTest``. Der ganze Weg geht vor, sonst wäre der Test der
    Bibliothek nie eindeutig: Der Weg des anderen endet genauso."""
    ergebnisse = junit.lies([NEXTEST])
    assert ergebnisse.finde("tests.alarm") == junit.Mehrdeutig(("beispiel.bin.beispiel.tests", "beispiel.tests"))
    assert treffer(ergebnisse, "beispiel.tests.alarm") == ("beispiel.tests", junit.BESTANDEN)
    assert treffer(ergebnisse, "bin.beispiel.tests.alarm") == ("beispiel.bin.beispiel.tests", junit.FEHLGESCHLAGEN)


# [utest~test_rust_nur_ganze_teile~1->req~MAT-0016~1]
def test_rust_nur_ganze_teile():
    ergebnisse = junit.lies([NEXTEST])
    for verweis in ("spiel.tests.alarm", ".alarm", "tests..alarm", "tests.alarm_ueber", "tests::alarm", "tests"):
        assert ergebnisse.finde(verweis) is None, verweis


# [utest~test_rust_zwei_tests_mit_demselben_weg~1->req~MAT-0016~1]
def test_rust_zwei_tests_mit_demselben_weg():
    """``mod start`` in der Bibliothek und die Datei ``tests/start.rs``: Nur der Name im Bericht unterscheidet sie."""
    ergebnisse = junit.lies([NEXTEST])
    for verweis in ("init", "start.init", "beispiel.start.init"):
        gruppen = ("beispiel.start (beispiel)", "beispiel.start (beispiel::start)")
        assert ergebnisse.finde(verweis) == junit.Mehrdeutig(gruppen), verweis


# [utest~test_ende_der_gruppe_nur_mit_doppelpunkten~1->req~MAT-0016~1]
def test_ende_der_gruppe_nur_mit_doppelpunkten(tmp_path):
    """Bei pytest bleibt es beim ganzen Modulpfad. Der Modulpfad reicht auch ohne Gruppe im Bericht."""
    ergebnisse = rust(tmp_path, fall("tests.test_a", "test_x"), fall("", "aussen::innen::pruefe"), fall("a::b", "c"))
    assert ergebnisse.finde("test_a.test_x") is None
    assert treffer(ergebnisse, "tests.test_a.test_x") == ("tests.test_a", junit.BESTANDEN)
    assert treffer(ergebnisse, "innen.pruefe") == ("aussen.innen", junit.BESTANDEN)
    assert treffer(ergebnisse, "b.c") == ("a.b", junit.BESTANDEN)


# [utest~test_gruppe_mit_schraegstrich_und_modul~1->req~MAT-0008~2, req~MAT-0016~1]
def test_gruppe_mit_schraegstrich_und_modul(tmp_path):
    """Ohne ``::`` in der Gruppe gilt ihre bisherige Kurzform, auch wenn der Name eines hat."""
    assert treffer(rust(tmp_path, fall("Inst/FooTest", "modul::pruefe/0")), "pruefe") == ("FooTest.modul", junit.BESTANDEN)


# [utest~test_rstest_varianten~1->req~MAT-0017~1]
def test_rstest_varianten():
    ergebnisse = junit.lies([NEXTEST])
    assert treffer(ergebnisse, "grenze") == ("beispiel.tests", junit.FEHLGESCHLAGEN)  # case_1 bestanden, case_2_kalt nicht
    assert treffer(ergebnisse, "verlauf") == ("beispiel.tests", junit.BESTANDEN)  # case_1 mit zwei Werten
    assert treffer(ergebnisse, "tests.verlauf")[1] == junit.BESTANDEN


# [utest~test_rstest_ausgelassene_variante~1->req~MAT-0017~1]
def test_rstest_ausgelassene_variante():
    """cargo-nextest lässt ``case_2`` mit ``#[ignore]`` einfach weg."""
    luecke = junit.lies([NEXTEST]).finde("luecke")
    assert luecke == junit.TestErgebnis("luecke", junit.UEBERSPRUNGEN, "2026-12-24", "beispiel.tests", "beispiel")


# [utest~test_rstest_luecke_genau~1->req~MAT-0017~1]
@pytest.mark.parametrize(
    "varianten, erwartet",
    [
        (["case_1", "case_2"], junit.BESTANDEN),
        (["case_2"], junit.UEBERSPRUNGEN),
        (["case_01", "case_02", "case_03_kalt"], junit.BESTANDEN),
        (["case_1::a_1_x", "case_1::a_2_y", "case_2::a_1_x"], junit.BESTANDEN),
        (["case_1::a_1_x", "case_3::a_1_x"], junit.UEBERSPRUNGEN),
    ],
)
def test_rstest_luecke_genau(tmp_path, varianten, erwartet):
    assert rust(tmp_path, *(fall("b", f"tests::f::{v}") for v in varianten)).finde("f").status == erwartet


# [utest~test_rstest_luecke_verdeckt_keinen_fehlschlag~1->req~MAT-0017~1]
def test_rstest_luecke_verdeckt_keinen_fehlschlag(tmp_path):
    ergebnisse = rust(tmp_path, fall("b", "t::f::case_1", "<failure/>"), fall("b", "t::f::case_3"))
    assert ergebnisse.finde("f").status == junit.FEHLGESCHLAGEN


# [utest~test_rstest_zaehlt_ueber_alle_berichte_und_je_funktion~1->req~MAT-0017~1]
def test_rstest_zaehlt_ueber_alle_berichte_und_je_funktion(tmp_path):
    """Ein Lauf in Teilen schreibt mehrere Berichte. Gleichnamige Funktionen füllen einander keine Lücke."""
    a = schreibe(tmp_path, suite(fall("b", "t::f::case_1"), fall("b", "t::g::case_1"), fall("b", "t::h::case_1")), "a.xml")
    b = schreibe(tmp_path, suite(fall("b", "t::f::case_2"), fall("b", "u::g::case_2"), fall("b::x", "t::h::case_2")), "b.xml")
    ergebnisse = junit.lies([a, b])
    assert ergebnisse.finde("f").status == junit.BESTANDEN
    assert (ergebnisse.finde("t.g").status, ergebnisse.finde("u.g").status) == (junit.BESTANDEN, junit.UEBERSPRUNGEN)
    assert (ergebnisse.finde("b.t.h").status, ergebnisse.finde("x.t.h").status) == (junit.BESTANDEN, junit.UEBERSPRUNGEN)


# [utest~test_keine_variante_von_rstest~1->req~MAT-0017~1]
def test_keine_variante_von_rstest(tmp_path):
    """Eine Funktion mit Zahl im Namen, ein Modul ``case_1_modul``, Werte ohne ``#[case]`` und eine Funktion ``case_1``
    ohne Modul davor bleiben, was sie sind."""
    ergebnisse = junit.lies([NEXTEST])
    assert ergebnisse.finde("tests") is None and ergebnisse.finde("start") is None
    assert treffer(ergebnisse, "innen") == ("beispiel.start.case_1_modul", junit.BESTANDEN)
    assert ergebnisse.finde("stufen") is None
    ergebnisse = rust(tmp_path, fall("b::start", "case_1"), fall("b", "t::case_1x"), fall("b", "t::f::case_1::nachsatz"))
    assert treffer(ergebnisse, "case_1") == ("b.start", junit.BESTANDEN)
    assert treffer(ergebnisse, "case_1x") == ("b.t", junit.BESTANDEN)
    assert treffer(ergebnisse, "nachsatz") == ("b.t.f.case_1", junit.BESTANDEN)


# [utest~test_schreibweise_fuer_den_verweis~1->req~KET-0015~2]
def test_schreibweise_fuer_den_verweis():
    """Punkte am Rand sind im Verweis nicht erlaubt; ein X am Ende gehört zum Namen."""
    assert [junit.als_verweis(n) for n in ("tests::grenze::case_1", "::tests::X::", "a/b::c")] == ["tests.grenze", "tests.X", "a.b.c"]


# [utest~test_datum_vom_testfall~1->req~MAT-0018~1]
def test_datum_vom_testfall(tmp_path):
    """Ein Lauf über Mitternacht: Das Datum am Testfall geht vor, ohne Umrechnung der Zeitzone."""
    xml = (
        '<testsuites timestamp="2026-12-22T23:59:58+01:00"><testsuite>'
        '<testcase classname="b" name="t::spaet" timestamp="2026-12-23T00:00:03+01:00"/>'
        '<testcase classname="b" name="ohne_modul" timestamp="2026-12-23T00:00:04+01:00"/>'
        '<testcase classname="b" name="t::ohne_eigenes"/></testsuite></testsuites>'
    )
    ergebnisse = junit.lies([schreibe(tmp_path, xml)])
    assert [ergebnisse.finde(n).datum for n in ("spaet", "ohne_modul", "ohne_eigenes")] == ["2026-12-23", "2026-12-23", "2026-12-22"]


# [utest~test_datum_der_suite_oder_keines~1->req~MAT-0018~1]
def test_datum_der_suite_oder_keines(tmp_path):
    assert {e.datum for e in junit.lies([schreibe(tmp_path, PYTEST_XML)])} == {"2026-12-04"}
    assert rust(tmp_path, fall("b", "t::ohne")).finde("ohne").datum == ""


def test_unlesbare_datei(tmp_path):
    with pytest.raises(junit.JunitFehler, match="nicht lesbar"):
        junit.lies([schreibe(tmp_path, "kein xml")])
