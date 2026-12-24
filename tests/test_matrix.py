from pathlib import Path

import pytest

from nachweis import junit, kennungen, kundendokument, manuell, matrix, oft
from nachweis.stand import Stand

STAND = Stand("baseline/1.0", "abc123", "2026-12-04T18:00:00+01:00", False)


def anforderung(kennung: str, titel: str = "Titel") -> kennungen.Anforderung:
    return kennungen.Anforderung(Path("spec.md"), 1, titel, (kennung,), True)


def element(kennung: str, needs: tuple[str, ...], *abdeckungen: oft.Abdeckung) -> oft.Element:
    return oft.Element(kennung, "openspec/specs/x/spec.md", True, (), needs, abdeckungen)


def abdeckung(name: str, passend: bool = True, art: str = "utest") -> oft.Abdeckung:
    return oft.Abdeckung(art, name, "1", passend)


def ergebnis(name: str, status: str) -> junit.TestErgebnis:
    return junit.TestErgebnis(name, status, "2026-12-04", "tests.x")


def nachweis(kennung: str, urteil: str = "bestanden", art: str = "meas") -> manuell.ManuellerNachweis:
    return manuell.ManuellerNachweis(
        Path("nachweise/mp-01.toml"), kennung, art, "messung", "v1.1", "2026-12-03", "M. Muster", urteil
    )


def eine_zeile(anf, elem, ergebnisse=None, nachweise=()) -> matrix.Zeile:
    m = matrix.erzeuge([anf], [elem], junit.Testergebnisse((ergebnisse or {}).values()), list(nachweise), STAND)
    (zeile,) = m.zeilen
    return zeile


def test_alles_bestanden_ist_erfuellt():
    z = eine_zeile(
        anforderung("req~a~1"),
        element("req~a~1", ("impl", "utest"), abdeckung("test_a")),
        {"test_a": ergebnis("test_a", junit.BESTANDEN)},
    )
    assert z.ergebnis == matrix.ERFUELLT and z.methoden == ("Test",)
    assert z.belege == (matrix.Beleg("utest", "test_a", matrix.B_BESTANDEN, "abc123", "2026-12-04"),)


# [utest~test_ein_test_von_zweien_schlaegt_fehl~1->req~MAT-0001~1]
def test_ein_test_von_zweien_schlaegt_fehl():
    z = eine_zeile(
        anforderung("req~a~1"),
        element("req~a~1", ("utest",), abdeckung("test_gut"), abdeckung("test_rot")),
        {"test_gut": ergebnis("test_gut", junit.BESTANDEN), "test_rot": ergebnis("test_rot", junit.FEHLGESCHLAGEN)},
    )
    assert z.ergebnis == matrix.NICHT_ERFUELLT
    assert matrix.Beleg("utest", "test_rot", matrix.B_DURCHGEFALLEN, "abc123", "2026-12-04") in z.belege


# [utest~test_fehler_im_test_zaehlt_als_durchgefallen~1->req~MAT-0001~1]
def test_fehler_im_test_zaehlt_als_durchgefallen():
    z = eine_zeile(
        anforderung("req~a~1"),
        element("req~a~1", ("utest",), abdeckung("test_a")),
        {"test_a": ergebnis("test_a", junit.FEHLER)},
    )
    assert z.ergebnis == matrix.NICHT_ERFUELLT


# [utest~test_test_ohne_ergebnis_ist_nicht_geprueft~1->req~MAT-0002~1]
def test_test_ohne_ergebnis_ist_nicht_geprueft():
    z = eine_zeile(anforderung("req~a~1"), element("req~a~1", ("utest",), abdeckung("test_a")), {})
    assert z.ergebnis == matrix.NICHT_GEPRUEFT
    assert z.belege[0].ergebnis == matrix.B_KEIN_ERGEBNIS


# [utest~test_ein_test_ohne_ergebnis_neben_bestandenem_ist_nicht_geprueft~1->req~MAT-0002~1]
def test_ein_test_ohne_ergebnis_neben_bestandenem_ist_nicht_geprueft():
    # Ein zweiter, bestandener Test darf ein fehlendes Ergebnis nicht verdecken.
    z = eine_zeile(
        anforderung("req~a~1"),
        element("req~a~1", ("utest",), abdeckung("test_gut"), abdeckung("test_fehlt")),
        {"test_gut": ergebnis("test_gut", junit.BESTANDEN)},
    )
    assert z.ergebnis == matrix.NICHT_GEPRUEFT


def test_altes_messprotokoll_neben_neuem_blockiert_nicht():
    z = eine_zeile(
        anforderung("req~m~2"),
        element("req~m~2", ("meas",)),
        nachweise=[nachweis("req~m~1", "nicht bestanden"), nachweis("req~m~2")],
    )
    assert z.ergebnis == matrix.ERFUELLT


# [utest~test_uebersprungener_test_ist_nicht_geprueft~1->req~MAT-0002~1]
def test_uebersprungener_test_ist_nicht_geprueft():
    z = eine_zeile(
        anforderung("req~a~1"),
        element("req~a~1", ("utest",), abdeckung("test_a")),
        {"test_a": ergebnis("test_a", junit.UEBERSPRUNGEN)},
    )
    assert z.ergebnis == matrix.NICHT_GEPRUEFT


# [utest~test_verlangte_art_ohne_beleg_ist_nicht_geprueft~1->req~MAT-0002~1]
def test_verlangte_art_ohne_beleg_ist_nicht_geprueft():
    z = eine_zeile(
        anforderung("req~a~1"),
        element("req~a~1", ("utest", "meas"), abdeckung("test_a")),
        {"test_a": ergebnis("test_a", junit.BESTANDEN)},
    )
    assert z.ergebnis == matrix.NICHT_GEPRUEFT and z.methoden == ("Test", "Messung")


def test_ohne_verlangte_nachweisart_ist_nicht_geprueft():
    z = eine_zeile(anforderung("req~a~1"), element("req~a~1", ("impl",)))
    assert z.ergebnis == matrix.NICHT_GEPRUEFT and z.hinweis == "keine Nachweisart verlangt"


def test_vollstaendiges_messprotokoll_erfuellt():
    z = eine_zeile(anforderung("req~m~1"), element("req~m~1", ("meas",)), nachweise=[nachweis("req~m~1")])
    assert z.ergebnis == matrix.ERFUELLT
    assert z.belege == (matrix.Beleg("meas", "mp-01.toml", matrix.B_BESTANDEN, "v1.1", "2026-12-03", "M. Muster"),)


def test_messung_nicht_bestanden():
    z = eine_zeile(anforderung("req~m~1"), element("req~m~1", ("meas",)), nachweise=[nachweis("req~m~1", "nicht bestanden")])
    assert z.ergebnis == matrix.NICHT_ERFUELLT


# [utest~test_messprotokoll_zur_alten_revision_ist_veraltet~1->req~MAT-0004~1]
def test_messprotokoll_zur_alten_revision_ist_veraltet():
    z = eine_zeile(anforderung("req~m~2"), element("req~m~2", ("meas",)), nachweise=[nachweis("req~m~1")])
    assert z.ergebnis == matrix.NICHT_GEPRUEFT
    assert z.belege[0].ergebnis == matrix.B_VERALTET


# [utest~test_durchgefallener_beleg_zur_alten_revision_zaehlt_nicht~1->req~MAT-0004~1]
def test_durchgefallener_beleg_zur_alten_revision_zaehlt_nicht():
    z = eine_zeile(
        anforderung("req~m~2"), element("req~m~2", ("meas",)), nachweise=[nachweis("req~m~1", "nicht bestanden")]
    )
    assert z.ergebnis == matrix.NICHT_GEPRUEFT


# [utest~test_test_zur_alten_revision_ist_veraltet~1->req~MAT-0004~1]
def test_test_zur_alten_revision_ist_veraltet():
    z = eine_zeile(
        anforderung("req~a~2"),
        element("req~a~2", ("utest",), abdeckung("test_a", passend=False)),
        {"test_a": ergebnis("test_a", junit.BESTANDEN)},
    )
    assert z.ergebnis == matrix.NICHT_GEPRUEFT and z.belege[0].ergebnis == matrix.B_VERALTET


def test_nicht_eingelesene_anforderung_ist_nicht_geprueft():
    m = matrix.erzeuge([anforderung("req~a~1")], [], {}, [], STAND)
    assert m.zeilen[0].ergebnis == matrix.NICHT_GEPRUEFT and "nicht eingelesen" in m.zeilen[0].hinweis


# [utest~test_alle_angaben_einer_zeile~1->req~MAT-0001~1, req~MAT-0002~1, req~MAT-0007~1, req~MAT-0013~1]
def test_alle_angaben_einer_zeile():
    """Zwei Zeilen im Ganzen; ein Block ohne eindeutige Kennung davor fehlt, die folgenden nicht."""
    text = "Verbindlichkeit: SHOULD\n\nSichtbarkeit: intern\n\nTeil von: `req~o~4`\n\nKundenkennung: K-1, K-2\n\nA."
    zwei = kennungen.Anforderung(Path("spec.md"), 1, "Zwei", ("req~x~1", "req~y~1"), True)
    a = kennungen.Anforderung(Path("spec.md"), 9, "Alarm", ("req~a~3",), True, text)
    arten = ("impl", "utest", "meas", "eigene")
    verweise = [abdeckung(n) for n in ("test_gut", "test_fehlt", "Init")] + [abdeckung("test_alt", False, "itest"), abdeckung("i", art="impl")]
    tests = junit.Testergebnisse([ergebnis("test_gut", junit.BESTANDEN), ergebnis("test_alt", junit.BESTANDEN), *(
        junit.TestErgebnis("Init", junit.BESTANDEN, "2026-12-04", g) for g in ("tests.a", "tests.b")
    )])
    protokolle = [
        datensatz("req~a~3", "nicht bestanden", "2026-12-01", "mp-01.toml"), datensatz("req~a~3", datei="mp-02.toml"),
        datensatz("req~a~2", datei="mp-00.toml"),
    ]
    m = matrix.erzeuge([zwei, a, anforderung("req~b~1", "B")], [element("req~a~3", arten, *verweise)], tests, protokolle, STAND)
    b = matrix.Beleg
    assert m == matrix.Matrix(STAND, [
        matrix.Zeile(
            "req~a", "3", "Alarm", ("Test", "Messung", "eigene"),
            (
                b("utest", "test_gut", matrix.B_BESTANDEN, "abc123", "2026-12-04"), b("utest", "test_fehlt", matrix.B_KEIN_ERGEBNIS),
                b("utest", "Init (Gruppen: tests.a, tests.b)", matrix.B_MEHRDEUTIG), b("itest", "test_alt", matrix.B_VERALTET),
                b("meas", "mp-02.toml", matrix.B_BESTANDEN, "v1.1", "2026-12-03", "M. Muster"),
                b("meas", "mp-00.toml", matrix.B_VERALTET, "v1.1", "2026-12-03", "M. Muster"),
            ),
            matrix.NICHT_GEPRUEFT, "", "SHOULD",
            (b("meas", "mp-01.toml", matrix.B_DURCHGEFALLEN, "v1.1", "2026-12-01", "M. Muster"),),
            intern=True, kundenkennungen=("K-1", "K-2"), teil_von="req~o~4",
        ),
        matrix.Zeile("req~b", "1", "B", (), (), matrix.NICHT_GEPRUEFT, matrix.NICHT_EINGELESEN),
    ])


# [utest~test_wann_eine_anforderung_umgesetzt_ist~1->req~MAT-0010~2, req~MAT-0011~1]
def test_wann_eine_anforderung_umgesetzt_ist():
    def umgesetzt(*arten: str, nachweise=()) -> bool:
        return matrix.ist_umgesetzt(element("req~a~1", (), *(abdeckung("x", False, a) for a in arten)), list(nachweise))

    assert [umgesetzt(a) for a in ("impl", "utest", "itest", "negtest", "req")] == [True] * 4 + [False]
    assert not umgesetzt() and umgesetzt("req", "utest")
    assert not umgesetzt(nachweise=[BEGRUENDUNG]) and umgesetzt(nachweise=[BEGRUENDUNG, nachweis("req~a~1", "nicht bestanden")])
    assert not matrix.ist_umgesetzt(None, []) and matrix.ist_umgesetzt(None, [nachweis("req~a~1")])


# [utest~test_offene_kennungen_des_kundendokuments~1->req~KUN-0004~1]
def test_offene_kennungen_des_kundendokuments():
    datei = kundendokument.Kundendokument("Lastenheft", Path("lh.csv"), (kundendokument.Eintrag("1", "Farben", zeile=2),))
    m = matrix.Matrix(STAND)
    assert m.nicht_aufgegriffen() == [] and not m.nicht_abgeschlossen()
    m.kundendokument = kundendokument.abdeckung(datei, [])
    assert [x.eintrag.kennung for x in m.nicht_aufgegriffen()] == ["1"] and m.nicht_abgeschlossen()


def test_teile_in_worten():
    assert matrix.teile_text(["req~A-1", "req~A-2~3"]) == "Teile A-1, A-2" and matrix.teile_text(["req~A-1"]) == "Teil A-1"


def test_nachweis_zu_unbekannter_anforderung_ist_hinweis():
    m = matrix.erzeuge([anforderung("req~a~1")], [element("req~a~1", ("utest",))], {}, [nachweis("req~gibts-nicht~1")], STAND)
    assert m.hinweise == ["mp-01.toml: Nachweis zu unbekannter Anforderung req~gibts-nicht~1"]


def test_anzahl_je_ergebnis():
    m = matrix.Matrix(
        STAND,
        [
            matrix.Zeile("req~a", "1", "A", (), (), matrix.ERFUELLT),
            matrix.Zeile("req~b", "1", "B", (), (), matrix.NICHT_GEPRUEFT),
        ],
    )
    assert m.anzahl() == {
        matrix.ERFUELLT: 1, matrix.NICHT_ERFUELLT: 0, matrix.NICHT_GEPRUEFT: 1, matrix.BEGRUENDET: 0, matrix.OPTIONAL: 0
    }
    assert [z.kennung for z in m.offene()] == ["req~b"]


# [utest~test_mehrdeutiger_verweis_ist_nicht_geprueft~1->req~MAT-0007~1]
def test_mehrdeutiger_verweis_ist_nicht_geprueft():
    ergebnisse = junit.Testergebnisse(
        [junit.TestErgebnis("test_init", junit.BESTANDEN, "2026-12-04", "tests.a"),
         junit.TestErgebnis("test_init", junit.BESTANDEN, "2026-12-04", "tests.b")]
    )
    m = matrix.erzeuge(
        [anforderung("req~a~1")], [element("req~a~1", ("impl", "utest"), abdeckung("test_init"))], ergebnisse, [], STAND
    )
    (z,) = m.zeilen
    assert z.ergebnis == matrix.NICHT_GEPRUEFT
    (b,) = z.belege
    assert b.ergebnis == matrix.B_MEHRDEUTIG and "tests.a" in b.bezeichnung and "tests.b" in b.bezeichnung


# [utest~test_verweis_mit_gruppe_belegt_die_anforderung~1->req~MAT-0007~1]
def test_verweis_mit_gruppe_belegt_die_anforderung():
    ergebnisse = junit.Testergebnisse(
        [junit.TestErgebnis("Init", junit.BESTANDEN, "2026-12-04", "Zaehler"),
         junit.TestErgebnis("Init", junit.FEHLGESCHLAGEN, "2026-12-04", "Alarm")]
    )
    m = matrix.erzeuge(
        [anforderung("req~a~1")], [element("req~a~1", ("impl", "utest"), abdeckung("Zaehler.Init"))], ergebnisse, [], STAND
    )
    assert m.zeilen[0].ergebnis == matrix.ERFUELLT


# [utest~test_durchgefallener_rust_test_im_modul~1->req~MAT-0016~1]
@pytest.mark.parametrize(
    "verweis, erwartet",
    [("alarm_ueber_28_grad", matrix.NICHT_ERFUELLT), ("start.gleicher_name", matrix.ERFUELLT), ("luecke", matrix.NICHT_GEPRUEFT),
     ("gleicher_name", matrix.NICHT_GEPRUEFT), ("spiel.tests.alarm", matrix.NICHT_GEPRUEFT)],
)
def test_durchgefallener_rust_test_im_modul(verweis, erwartet):
    ergebnisse = junit.lies([Path(__file__).parent / "daten" / "nextest-0.9.154.xml"])
    m = matrix.erzeuge(
        [anforderung("req~a~1")], [element("req~a~1", ("impl", "utest"), abdeckung(verweis))], ergebnisse, [], STAND
    )
    assert m.zeilen[0].ergebnis == erwartet


# ---------------------------------------------------------------- Stufen und Verlauf (1.1.0)

METHODE = {"meas": "messung", "anal": "analyse", "insp": "inspektion"}


def anforderung_stufe(kennung: str, stufe: str) -> kennungen.Anforderung:
    text = f"Verbindlichkeit: {stufe}\n\nAussage.\n\nNeeds: impl, utest"
    return kennungen.Anforderung(Path("spec.md"), 1, "Titel", (kennung,), True, text)


def datensatz(
    kennung: str, urteil: str = "bestanden", datum: str = "2026-12-03", datei: str = "mp-01.toml", art: str = "meas",
    begruendung: str = "",
) -> manuell.ManuellerNachweis:
    return manuell.ManuellerNachweis(
        Path("nachweise") / datei, kennung, art, METHODE[art], "v1.1", datum, "M. Muster", urteil, "", begruendung
    )


BEGRUENDUNG = datensatz(
    "req~a~1", "nicht umsetzbar", datei="an-01.toml", art="anal", begruendung="Funktion X gibt es auf dem iPhone 11 nicht"
)


# [utest~test_should_technisch_nicht_moeglich_ist_begruendet~1->req~MAT-0010~2]
def test_should_technisch_nicht_moeglich_ist_begruendet():
    z = eine_zeile(anforderung_stufe("req~a~1", "SHOULD"), element("req~a~1", ("impl", "utest")), {}, [BEGRUENDUNG])
    assert z.ergebnis == matrix.BEGRUENDET and not z.offen and z.stufe == "SHOULD"
    (b,) = z.begruendungen
    assert (b.begruendung, b.pruefer, b.datum, b.art) == (
        "Funktion X gibt es auf dem iPhone 11 nicht", "M. Muster", "2026-12-03", "anal"
    )


# [utest~test_should_umgesetzt_test_rot_trotz_begruendung~1->req~MAT-0010~2]
def test_should_umgesetzt_test_rot_trotz_begruendung():
    z = eine_zeile(
        anforderung_stufe("req~a~1", "SHOULD"),
        element("req~a~1", ("impl", "utest"), abdeckung("impl-a", art="impl"), abdeckung("test_a")),
        {"test_a": ergebnis("test_a", junit.FEHLGESCHLAGEN)},
        [BEGRUENDUNG],
    )
    assert z.ergebnis == matrix.NICHT_ERFUELLT and z.begruendungen


# [utest~test_should_umgesetzt_und_bestanden_ignoriert_begruendung~1->req~MAT-0010~2]
def test_should_umgesetzt_und_bestanden_ignoriert_begruendung():
    z = eine_zeile(
        anforderung_stufe("req~a~1", "SHOULD"),
        element("req~a~1", ("impl", "utest"), abdeckung("impl-a", art="impl"), abdeckung("test_a")),
        {"test_a": ergebnis("test_a", junit.BESTANDEN)},
        [BEGRUENDUNG],
    )
    assert z.ergebnis == matrix.ERFUELLT


# [utest~test_should_ohne_alles_ist_nicht_geprueft~1->req~MAT-0010~2]
def test_should_ohne_alles_ist_nicht_geprueft():
    z = eine_zeile(anforderung_stufe("req~a~1", "SHOULD"), element("req~a~1", ("impl", "utest")))
    assert z.ergebnis == matrix.NICHT_GEPRUEFT and z.offen


# [utest~test_should_not_eingehalten_ist_erfuellt~1->req~MAT-0010~2]
def test_should_not_eingehalten_ist_erfuellt():
    z = eine_zeile(
        anforderung_stufe("req~a~1", "SHOULD"),
        element("req~a~1", ("impl", "utest"), abdeckung("impl-a", art="impl"), abdeckung("test_ladezeit")),
        {"test_ladezeit": ergebnis("test_ladezeit", junit.BESTANDEN)},
    )
    assert z.ergebnis == matrix.ERFUELLT and z.stufe == "SHOULD"


# [utest~test_begruendung_bei_frueherer_stufe~1->req~KET-0013~1]
@pytest.mark.parametrize("stufe, ergebnis", [("SHOULD NOT", matrix.BEGRUENDET), ("MUST NOT", matrix.NICHT_ERFUELLT)])
def test_begruendung_bei_frueherer_stufe(stufe, ergebnis):
    z = eine_zeile(anforderung_stufe("req~a~1", stufe), element("req~a~1", ("impl", "utest")), {}, [BEGRUENDUNG])
    assert z.ergebnis == ergebnis and z.stufe == stufe


# [utest~test_may_ohne_umsetzung_ist_optional~1->req~MAT-0011~1]
def test_may_ohne_umsetzung_ist_optional():
    m = matrix.erzeuge(
        [anforderung_stufe("req~a~1", "MAY")], [element("req~a~1", ("impl", "utest"))], junit.Testergebnisse(), [], STAND
    )
    (z,) = m.zeilen
    assert z.ergebnis == matrix.OPTIONAL and m.offene() == []


# [utest~test_may_umgesetzt_test_rot_ist_nicht_erfuellt~1->req~MAT-0011~1]
def test_may_umgesetzt_test_rot_ist_nicht_erfuellt():
    z = eine_zeile(
        anforderung_stufe("req~a~1", "MAY"),
        element("req~a~1", ("impl", "utest"), abdeckung("impl-a", art="impl"), abdeckung("test_a")),
        {"test_a": ergebnis("test_a", junit.FEHLGESCHLAGEN)},
    )
    assert z.ergebnis == matrix.NICHT_ERFUELLT


# [utest~test_may_umgesetzt_ohne_test_ist_nicht_geprueft~1->req~MAT-0011~1]
def test_may_umgesetzt_ohne_test_ist_nicht_geprueft():
    z = eine_zeile(anforderung_stufe("req~a~1", "MAY"), element("req~a~1", ("impl", "utest"), abdeckung("impl-a", art="impl")))
    assert z.ergebnis == matrix.NICHT_GEPRUEFT


# [utest~test_must_mit_begruendung_ist_nicht_erfuellt~1->req~MAT-0012~2]
def test_must_mit_begruendung_ist_nicht_erfuellt():
    for anf in (anforderung_stufe("req~a~1", "MUST"), anforderung("req~a~1")):  # neue und alte Schreibweise
        z = eine_zeile(anf, element("req~a~1", ("impl", "utest")), {}, [BEGRUENDUNG])
        assert z.ergebnis == matrix.NICHT_ERFUELLT and z.begruendungen and z.stufe == "MUST"


# [utest~test_nachbesserung_juengstes_protokoll_zaehlt~1->req~MAT-0013~1]
def test_nachbesserung_juengstes_protokoll_zaehlt():
    alt = datensatz("req~a~1", "nicht bestanden", "2026-03-01", "mp-01.toml")
    neu = datensatz("req~a~1", "bestanden", "2026-03-15", "mp-02.toml")
    z = eine_zeile(anforderung("req~a~1"), element("req~a~1", ("meas",)), {}, [alt, neu])
    assert z.ergebnis == matrix.ERFUELLT
    assert [(b.bezeichnung, b.datum, b.ergebnis) for b in z.verlauf] == [("mp-01.toml", "2026-03-01", matrix.B_DURCHGEFALLEN)]


# [utest~test_rueckfall_juengstes_protokoll_zaehlt~1->req~MAT-0013~1]
def test_rueckfall_juengstes_protokoll_zaehlt():
    alt = datensatz("req~a~1", "bestanden", "2026-03-01", "mp-01.toml")
    neu = datensatz("req~a~1", "nicht bestanden", "2026-03-15", "mp-02.toml")
    z = eine_zeile(anforderung("req~a~1"), element("req~a~1", ("meas",)), {}, [neu, alt])
    assert z.ergebnis == matrix.NICHT_ERFUELLT and [b.bezeichnung for b in z.verlauf] == ["mp-01.toml"]


# [utest~test_gleicher_tag_schlechtestes_urteil_zaehlt~1->req~MAT-0013~1]
def test_gleicher_tag_schlechtestes_urteil_zaehlt():
    gut = datensatz("req~a~1", "bestanden", "2026-03-15", "mp-01.toml")
    rot = datensatz("req~a~1", "nicht bestanden", "2026-03-15", "mp-02.toml")
    z = eine_zeile(anforderung("req~a~1"), element("req~a~1", ("meas",)), {}, [gut, rot])
    assert z.ergebnis == matrix.NICHT_ERFUELLT and [b.bezeichnung for b in z.verlauf] == ["mp-01.toml"]


# [utest~test_verschiedene_methoden_zaehlen_beide~1->req~MAT-0013~1]
def test_verschiedene_methoden_zaehlen_beide():
    messung = datensatz("req~a~1", "bestanden", "2026-03-01", "mp-01.toml", "meas")
    inspektion = datensatz("req~a~1", "nicht bestanden", "2026-03-15", "in-01.toml", "insp")
    z = eine_zeile(anforderung("req~a~1"), element("req~a~1", ("meas", "insp")), {}, [messung, inspektion])
    assert z.ergebnis == matrix.NICHT_ERFUELLT and z.verlauf == () and len(z.belege) == 2


def test_veralteter_datensatz_bleibt_beleg_und_nicht_im_verlauf():
    alt = datensatz("req~a~1", "bestanden", "2026-03-01", "mp-01.toml")
    z = eine_zeile(anforderung("req~a~2"), element("req~a~2", ("meas",)), {}, [alt])
    assert [b.ergebnis for b in z.belege] == [matrix.B_VERALTET] and z.verlauf == ()
