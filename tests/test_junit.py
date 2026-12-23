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


# [utest~test_pytest_varianten_das_schlechteste_zaehlt~1->req~MAT-0008~1]
def test_pytest_varianten_das_schlechteste_zaehlt(tmp_path):
    assert junit.lies([schreibe(tmp_path, PYTEST_XML)]).finde("test_param").status == junit.FEHLGESCHLAGEN


# [utest~test_parametrisierter_googletest_zaehlt_als_ein_test~1->req~MAT-0008~1]
def test_parametrisierter_googletest_zaehlt_als_ein_test(tmp_path):
    xml = suite(fall("Inst/FooTest", "DoesBlah/0"), fall("Inst/FooTest", "DoesBlah/kalt/1"))
    ergebnisse = junit.lies([schreibe(tmp_path, xml)])
    assert len(ergebnisse) == 1
    assert ergebnisse.finde("DoesBlah").status == junit.BESTANDEN
    assert ergebnisse.finde("FooTest.DoesBlah").status == junit.BESTANDEN


# [utest~test_parametrisierter_googletest_eine_variante_rot~1->req~MAT-0008~1]
def test_parametrisierter_googletest_eine_variante_rot(tmp_path):
    xml = suite(fall("Inst/FooTest", "DoesBlah/0"), fall("Inst/FooTest", "DoesBlah/1", "<failure/>"))
    assert junit.lies([schreibe(tmp_path, xml)]).finde("DoesBlah").status == junit.FEHLGESCHLAGEN


# [utest~test_typisierter_googletest_ist_nicht_mehrdeutig~1->req~MAT-0008~1]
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


# [utest~test_reihenfolge_der_varianten~1->req~MAT-0008~1]
def test_reihenfolge_der_varianten():
    """Das schlechteste Ergebnis zählt, wo es auch steht; bei gleichem Ergebnis bleibt das zuerst gelesene."""
    def e(status: str, datum: str) -> junit.TestErgebnis:
        return junit.TestErgebnis("t", status, datum, "g")

    rot, gruen, spaeter = e(junit.FEHLGESCHLAGEN, "2026-01-01"), e(junit.BESTANDEN, "2026-01-02"), e(junit.BESTANDEN, "2026-01-03")
    assert list(junit.Testergebnisse([rot, gruen])) == [rot]
    assert list(junit.Testergebnisse([gruen, spaeter])) == [gruen]
    assert list(junit.Testergebnisse([gruen, rot, spaeter])) == [rot]


def test_unlesbare_datei(tmp_path):
    with pytest.raises(junit.JunitFehler, match="nicht lesbar"):
        junit.lies([schreibe(tmp_path, "kein xml")])
