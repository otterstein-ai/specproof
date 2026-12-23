import subprocess
from pathlib import Path

import pytest

from hilfen import echtes_oft, messprotokoll
from nachweis import manuell, pruefung

BEISPIEL = Path(__file__).parent / "daten" / "mp-01-messgenauigkeit.toml"

VOLLSTAENDIG = """kennung = "req~x~2"
methode = "inspektion"
version = "v2.0"
datum = 2026-12-01
pruefer = "M. Muster"
urteil = "nicht bestanden"
"""


# [utest~test_vollstaendiges_messprotokoll_wird_gelesen~1->req~MAT-0003~1]
def test_vollstaendiges_messprotokoll_wird_gelesen():
    n = manuell.lies_datei(BEISPIEL)
    assert (n.kennung, n.art, n.version, n.datum, n.pruefer, n.urteil) == (
        "req~messgenauigkeit~1",
        "meas",
        "v1.1 (a3f9c2e)",
        "2026-12-03",
        "M. Muster",
        "bestanden",
    )


@pytest.mark.parametrize("angabe", manuell.PFLICHT)
# [utest~test_fehlende_pflichtangabe_nennt_datei_und_angabe~1->req~MAT-0003~1]
def test_fehlende_pflichtangabe_nennt_datei_und_angabe(tmp_path, angabe):
    datei = tmp_path / "unvollstaendig.toml"
    datei.write_text("\n".join(z for z in VOLLSTAENDIG.splitlines() if not z.startswith(angabe)), encoding="utf-8")
    with pytest.raises(manuell.ManuellFehler) as fehler:
        manuell.lies_datei(datei)
    assert "unvollstaendig.toml" in str(fehler.value) and f"„{angabe}“" in str(fehler.value)


# [utest~test_ungueltige_methode_wird_abgelehnt~1->req~MAT-0003~1]
def test_ungueltige_methode_wird_abgelehnt(tmp_path):
    datei = tmp_path / "m.toml"
    datei.write_text(VOLLSTAENDIG.replace("inspektion", "bauchgefuehl"), encoding="utf-8")
    with pytest.raises(manuell.ManuellFehler, match="methode"):
        manuell.lies_datei(datei)


def protokoll(ordner: Path, **angaben: str) -> Path:
    """Ein Nachweisdatensatz, die genannten Angaben im TOML-Wortlaut ersetzt oder ergänzt."""
    werte = {
        "kennung": '"req~x~2"', "methode": '"inspektion"', "version": '"v2.0"', "datum": "2026-12-01", "pruefer": '"M. Muster"',
        "urteil": '"bestanden"', **angaben,
    }
    datei = ordner / "p.toml"
    datei.write_text("".join(f"{k} = {v}\n" for k, v in werte.items()), encoding="utf-8")
    return datei


# [utest~test_ungueltige_angaben_im_wortlaut~1->req~MAT-0003~1, req~MAT-0009~1]
@pytest.mark.parametrize(
    "angaben, text",
    [
        ({"datum": '"1.12.2026"'}, "Angabe „datum“ ist kein Datum (JJJJ-MM-TT): '1.12.2026'"),
        ({"datum": "5"}, "Angabe „datum“ ist kein Datum (JJJJ-MM-TT): 5"),
        ({"kennung": '"req-x-2"'}, "„kennung“ muss die Form typ~name~revision haben: 'req-x-2'"),
        ({"methode": '"Gefühl"'}, "„methode“ muss eine von inspektion, messung, demonstration, analyse sein: 'Gefühl'"),
        ({"urteil": '"gut"'}, "„urteil“ muss eines von „bestanden“, „nicht bestanden“, „nicht umsetzbar“ sein: 'gut'"),
        ({"urteil": '"nicht umsetzbar"'}, "Pflichtangabe „begruendung“ fehlt (Urteil „nicht umsetzbar“)"),
        ({"pruefer": '" "'}, "Pflichtangabe „pruefer“ fehlt"),
        ({"pruefer": "M. Muster"}, "kein gültiges TOML: Invalid value (at line 5, column 11)"),
    ],
)
def test_ungueltige_angaben_im_wortlaut(tmp_path, angaben, text):
    datei = protokoll(tmp_path, **angaben)
    with pytest.raises(manuell.ManuellFehler) as fehler:
        manuell.lies_datei(datei)
    assert str(fehler.value) == f"{datei}: {text}"


# [utest~test_alle_angaben_eines_nachweises~1->req~MAT-0003~1]
def test_alle_angaben_eines_nachweises(tmp_path):
    datei = protokoll(tmp_path, datum="2026-12-01T09:30:00", methode='" Messung "', urteil='" Bestanden "', version='" v2 "')
    n = manuell.ManuellerNachweis(datei, "req~x~2", "meas", "messung", "v2", "2026-12-01", "M. Muster", "bestanden")
    assert manuell.lies_datei(datei) == n
    datei = protokoll(tmp_path, beschreibung='" drei Punkte "', begruendung='" weil "', pruefer='" A. Beispiel "')
    n = manuell.ManuellerNachweis(
        datei, "req~x~2", "insp", "inspektion", "v2.0", "2026-12-01", "A. Beispiel", "bestanden", "drei Punkte", "weil"
    )
    assert manuell.lies_datei(datei) == n


def test_datum_als_text_und_urteil_nicht_bestanden(tmp_path):
    datei = tmp_path / "m.toml"
    datei.write_text(VOLLSTAENDIG.replace("2026-12-01", '"2026-12-01"'), encoding="utf-8")
    n = manuell.lies_datei(datei)
    assert n.datum == "2026-12-01" and n.urteil == "nicht bestanden" and n.art == "insp"


def test_ordner_ohne_nachweise(tmp_path):
    assert manuell.lies(tmp_path / "gibt-es-nicht") == []


def nachweis_mit(kennung: str, art: str = "meas", datei: str = "mp-01.toml") -> manuell.ManuellerNachweis:
    ordner = Path("nachweise")
    return manuell.ManuellerNachweis(ordner / datei, kennung, art, "messung", "v1", "2026-12-04", "M. Muster", "bestanden")


# [utest~test_verweise_nur_zur_aktuellen_revision~1->req~EIN-0001~2]
def test_verweise_nur_zur_aktuellen_revision():
    zeilen = manuell.verweise(
        [nachweis_mit("req~a~2"), nachweis_mit("req~a~1", datei="mp-alt.toml"), nachweis_mit("req~b~1", "insp", "insp-01.toml")],
        {"req~a~2", "req~b~1"},
        Path("nachweise"),
    )
    assert len(zeilen) == 2
    assert zeilen[0].startswith("# [meas~mp-01~1") and zeilen[0].endswith("req~a~2]")
    assert zeilen[1].startswith("# [insp~insp-01~1") and zeilen[1].endswith("req~b~1]")


def test_elementname_aus_dem_pfad():
    ordner = Path("nachweise")
    assert manuell.element_name(nachweis_mit("req~a~1", datei="labor/MP 01.toml"), ordner) == "labor-MP-01"
    assert manuell.element_name(nachweis_mit("req~a~1", datei="01-messung.toml"), ordner) == "n-01-messung"
    assert manuell.element_name(nachweis_mit("req~a~1", datei="_X1 größe_.toml"), ordner) == "X1-gr-e"
    assert manuell.element_name(nachweis_mit("req~a~1", datei="labor/mp-02.toml"), Path("anderswo")) == "mp-02"


SPEC_MESSUNG = """# x Specification

## Purpose
Zweck.

## Requirements

### Requirement: Genauigkeit
Das Gerät SHALL genau messen.

`req~genau~{rev}`

Needs: meas

#### Scenario: S
- **WHEN** a
- **THEN** b
"""


def projekt_mit_messung(wurzel: Path, revision: int, protokolle: dict[str, int]) -> Path:
    (wurzel / "openspec/specs/x").mkdir(parents=True)
    (wurzel / "openspec/specs/x/spec.md").write_text(SPEC_MESSUNG.format(rev=revision), encoding="utf-8")
    (wurzel / "nachweise").mkdir()
    for name, rev in protokolle.items():
        (wurzel / "nachweise" / name).write_text(messprotokoll(f"req~genau~{rev}"), encoding="utf-8")
    return wurzel


# [utest~test_pruefung_gibt_openfasttrace_die_verweise_mit~1->req~EIN-0001~2]
def test_pruefung_gibt_openfasttrace_die_verweise_mit(tmp_path):
    projekt = projekt_mit_messung(tmp_path, 1, {"mp-01.toml": 1})
    gesehen: list[str] = []

    def oft_lauf(args):
        for arg in args:
            datei = Path(arg) / "manuell.py"
            if datei.is_file():
                gesehen.append(datei.read_text(encoding="utf-8"))
        aspec = (
            '<specdocument><specobjects doctype="req"><specobject><id>genau</id><version>1</version>'
            "<sourcefile>openspec/specs/x/spec.md</sourcefile><coverage/></specobject></specobjects></specdocument>"
        )
        return subprocess.CompletedProcess(args, 0, aspec if "aspec" in args else "ok - 2 total", "")

    assert pruefung.pruefe_projekt(projekt, oft_lauf).ok
    assert len(gesehen) == 2 and all("[meas~mp-01~1" in g and "req~genau~1]" in g for g in gesehen)


# [itest~test_messprotokoll_belegt_anforderung_mit_echtem_openfasttrace~1->req~EIN-0001~2]
def test_messprotokoll_belegt_anforderung_mit_echtem_openfasttrace(tmp_path):
    projekt = projekt_mit_messung(tmp_path, 1, {"mp-01.toml": 1})
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert ergebnis.ok, ergebnis.befunde


# [itest~test_revisionssprung_ohne_neues_protokoll_ist_luecke~1->req~EIN-0001~2]
def test_revisionssprung_ohne_neues_protokoll_ist_luecke(tmp_path):
    projekt = projekt_mit_messung(tmp_path, 2, {"mp-01.toml": 1})
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert not ergebnis.ok and "req~genau~2" in ergebnis.oft_bericht


# [itest~test_altes_protokoll_neben_neuem_ohne_befund~1->req~EIN-0001~2]
def test_altes_protokoll_neben_neuem_ohne_befund(tmp_path):
    projekt = projekt_mit_messung(tmp_path, 2, {"mp-01.toml": 1, "mp-02.toml": 2})
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert ergebnis.ok, ergebnis.befunde


BEGRUENDUNG = """kennung = "req~iphone~1"
methode = "analyse"
version = "v1.0"
datum = 2026-12-06
pruefer = "M. Muster"
urteil = "nicht umsetzbar"
"""


# [utest~test_unumsetzbar_ohne_begruendung_wird_abgelehnt~1->req~MAT-0009~1]
def test_unumsetzbar_ohne_begruendung_wird_abgelehnt(tmp_path):
    datei = tmp_path / "an-01.toml"
    datei.write_text(BEGRUENDUNG + 'begruendung = "  "\n', encoding="utf-8")
    with pytest.raises(manuell.ManuellFehler) as fehler:
        manuell.lies_datei(datei)
    assert "an-01.toml" in str(fehler.value) and "„begruendung“" in str(fehler.value)


# [utest~test_unumsetzbar_mit_begruendung_wird_angenommen~1->req~MAT-0009~1]
def test_unumsetzbar_mit_begruendung_wird_angenommen(tmp_path):
    datei = tmp_path / "an-01.toml"
    datei.write_text(BEGRUENDUNG + 'begruendung = "iOS 19 fehlt auf dem iPhone 11"\n', encoding="utf-8")
    n = manuell.lies_datei(datei)
    assert (n.urteil, n.art, n.begruendung) == ("nicht umsetzbar", "anal", "iOS 19 fehlt auf dem iPhone 11")


def test_unbekanntes_urteil_nennt_die_erlaubten(tmp_path):
    datei = tmp_path / "x.toml"
    datei.write_text(VOLLSTAENDIG.replace("nicht bestanden", "vielleicht"), encoding="utf-8")
    with pytest.raises(manuell.ManuellFehler, match="nicht umsetzbar"):
        manuell.lies_datei(datei)


# [utest~test_begruendung_geht_nicht_an_openfasttrace~1->req~EIN-0001~2]
def test_begruendung_geht_nicht_an_openfasttrace():
    ordner = Path("nachweise")
    begruendung = manuell.ManuellerNachweis(
        ordner / "an-01.toml", "req~a~1", "anal", "analyse", "v1", "2026-12-04", "M. Muster", "nicht umsetzbar", "", "Grund"
    )
    zeilen = manuell.verweise([begruendung, nachweis_mit("req~a~1")], {"req~a~1"}, ordner)
    assert len(zeilen) == 1 and zeilen[0].startswith("# [meas~mp-01~1") and zeilen[0].endswith("req~a~1]")


def test_juengste_je_kennung_und_methode():
    ordner = Path("nachweise")

    def n(datei, art, datum, urteil="bestanden"):
        return manuell.ManuellerNachweis(ordner / datei, "req~a~1", art, "x", "v1", datum, "P", urteil)

    a, b, c = n("a.toml", "meas", "2026-01-01"), n("b.toml", "meas", "2026-02-01"), n("c.toml", "insp", "2026-01-01")
    zaehlend, verlauf = manuell.juengste([a, b, c])
    assert zaehlend == [b, c] and verlauf == [a]
    d, e = n("d.toml", "meas", "2026-02-01", "nicht bestanden"), n("e.toml", "meas", "2026-02-01", "nicht umsetzbar")
    f = n("f.toml", "insp", "2025-01-01")
    assert manuell.juengste([b, e, d, c, a, f]) == ([d, c], [f, a, b, e]), "am selben Tag zählt das schlechteste Urteil"
