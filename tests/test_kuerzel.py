import subprocess
from pathlib import Path

import pytest

from hilfen import anforderung_neu, spec_md
from nachweis import __main__, kennungen, kuerzel, pruefung

LEGENDE = '[kuerzel]\nSEC = "Security"\nSAF = "Safety"\n'


def projekt(wurzel: Path, toml: str, *bloecke: str) -> Path:
    (wurzel / "openspec" / "specs" / "x").mkdir(parents=True)
    (wurzel / "openspec" / "specs" / "x" / "spec.md").write_text(spec_md(*bloecke), encoding="utf-8")
    (wurzel / "nachweis.toml").write_text(toml, encoding="utf-8")
    return wurzel


def oft_ohne_maengel(wurzel: Path):
    """OpenFastTrace-Ersatz: liest jede Kennung der Spezifikation ein und meldet keine Lücke."""
    erwartet = kennungen.erwartete_kennungen(kennungen.sammle(wurzel / "openspec" / "specs"))
    objekte = "".join(
        f"<specobject><id>{k.split('~')[1]}</id><version>{k.split('~')[2]}</version>"
        "<sourcefile>openspec/specs/x/spec.md</sourcefile><coverage/></specobject>"
        for k in sorted(erwartet)
    )
    aspec = f'<specdocument><specobjects doctype="req">{objekte}</specobjects></specdocument>'

    def lauf(args):
        text = aspec if "aspec" in args else f"ok - {len(erwartet)} total"
        return subprocess.CompletedProcess(args=args, returncode=0, stdout=text, stderr="")

    return lauf


def befunde(wurzel: Path) -> list[str]:
    return pruefung.pruefe_projekt(wurzel, oft_ohne_maengel(wurzel)).befunde


def legende(toml: str, tmp_path: Path) -> tuple[kuerzel.Legende, Path]:
    datei = tmp_path / "nachweis.toml"
    datei.write_text(toml, encoding="utf-8")
    return pruefung.lies_konfiguration(tmp_path).legende, datei


# --- Legende -------------------------------------------------------------------------------------------------------


def test_ohne_abschnitt_keine_legende(tmp_path):
    assert legende('[projekt]\nname = "x"\n', tmp_path)[0] is None


# [utest~test_gueltige_legende_ohne_befund~1->req~KET-0010~1]
def test_gueltige_legende_ohne_befund(tmp_path):
    wurzel = projekt(tmp_path, LEGENDE, anforderung_neu("req~SEC-0001~1", "A"))
    assert befunde(wurzel) == []
    assert pruefung.lies_konfiguration(wurzel).legende.bereiche == {"SEC": "Security", "SAF": "Safety"}


# [utest~test_kuerzel_anders_geformt~1->req~KET-0010~1]
@pytest.mark.parametrize("falsch", ["SECU", "sec", "S1C"])
def test_kuerzel_anders_geformt(tmp_path, falsch):
    leg, datei = legende(f'[projekt]\nname = "x"\n\n[kuerzel]\nSEC = "Security"\n{falsch} = "Anders"\n', tmp_path)
    (befund,) = kuerzel.pruefe_legende(leg, datei)
    assert str(befund) == (
        f"{datei.as_posix()}:6: Kürzel „{falsch}“ in [kuerzel] hat nicht die Form aus drei Großbuchstaben (A–Z)"
    )
    assert falsch not in leg.bereiche


# [utest~test_bereich_fehlt~1->req~KET-0010~1]
@pytest.mark.parametrize("wert", ['""', '"  "', "3", "[]"])
def test_bereich_fehlt(tmp_path, wert):
    leg, datei = legende(f"[kuerzel]\nSEC = {wert}\n", tmp_path)
    (befund,) = kuerzel.pruefe_legende(leg, datei)
    assert str(befund) == f"{datei.as_posix()}:2: Kürzel „SEC“ in [kuerzel] nennt keinen Bereich"
    assert leg.bereiche == {}


# [utest~test_legende_ohne_eintrag~1->req~KET-0010~1]
def test_legende_ohne_eintrag(tmp_path):
    leg, datei = legende('[kuerzel]\n\n[projekt]\nname = "x"\n', tmp_path)
    (befund,) = kuerzel.pruefe_legende(leg, datei)
    assert str(befund) == f"{datei.as_posix()}:1: Abschnitt [kuerzel] hat keinen Eintrag"


# [utest~test_kuerzel_ohne_tabelle~1->req~KET-0010~1]
def test_kuerzel_ohne_tabelle(tmp_path):
    leg, datei = legende('kuerzel = "SEC"\n', tmp_path)
    assert leg == kuerzel.Legende((), tabelle=False)
    (befund,) = kuerzel.pruefe_legende(leg, datei)
    assert str(befund) == f"{datei.as_posix()}:1: „kuerzel“ ist kein Abschnitt [kuerzel] mit Einträgen"


# [utest~test_eintrag_ohne_eigene_zeile~1->req~KET-0010~1]
@pytest.mark.parametrize("danach", ["", '\n[projekt]\nSEC = "anderes"\n'])
def test_eintrag_ohne_eigene_zeile(tmp_path, danach):
    """Ein Eintrag in anderer Schreibweise hat keine erkennbare Zeile; der Befund nennt dann die des Abschnitts."""
    leg, datei = legende(f'# Bereiche\n[kuerzel]\nSEC.name = "Security"\n{danach}', tmp_path)
    (befund,) = kuerzel.pruefe_legende(leg, datei)
    assert str(befund) == f"{datei.as_posix()}:2: Kürzel „SEC“ in [kuerzel] nennt keinen Bereich"


def test_befund_zur_legende_in_der_pruefung(tmp_path):
    wurzel = projekt(tmp_path, '[kuerzel]\nSEC = ""\n', anforderung_neu("req~SEC-0001~1", "A"))
    (befund_legende, befund_kennung) = befunde(wurzel)
    assert befund_legende.endswith("nachweis.toml:2: Kürzel „SEC“ in [kuerzel] nennt keinen Bereich")
    # Ein Kürzel ohne Bereich zählt nicht als gültig – die Kennung damit meldet die Prüfung zusätzlich.
    assert "Kürzel SEC steht nicht in der Legende (keine gültigen)" in befund_kennung


# --- Kurznamen -----------------------------------------------------------------------------------------------------


# [utest~test_passende_kennung~1->req~KET-0011~1]
def test_passende_kennung(tmp_path):
    wurzel = projekt(
        tmp_path, LEGENDE, anforderung_neu("req~SEC-0001~1", "A"), anforderung_neu("req~SAF-0012~3", "B")
    )
    assert befunde(wurzel) == []
    assert kuerzel.bereich("req~SAF-0012", pruefung.lies_konfiguration(wurzel).legende.bereiche) == "Safety"


# [utest~test_kuerzel_nicht_in_der_legende~1->req~KET-0011~1]
def test_kuerzel_nicht_in_der_legende(tmp_path):
    wurzel = projekt(tmp_path, LEGENDE, anforderung_neu("req~XYZ-0001~1", "A"))
    (befund,) = befunde(wurzel)
    datei = (wurzel / "openspec" / "specs" / "x" / "spec.md").as_posix()
    assert befund == f"{datei}:8: Kennung req~XYZ-0001~1: Kürzel XYZ steht nicht in der Legende (SEC, SAF)"


# [utest~test_sprechender_kurzname_neben_der_legende~1->req~KET-0011~1]
def test_sprechender_kurzname_neben_der_legende(tmp_path):
    wurzel = projekt(tmp_path, LEGENDE, anforderung_neu("req~SEC-0001~1", "A"), anforderung_neu("req~alarm~1", "B"))
    (befund,) = befunde(wurzel)
    assert befund.endswith("Kennung req~alarm~1 hat nicht das Format <KÜRZEL>-<NNNN> der Legende, etwa req~SEC-0001~1")


# [utest~test_nummer_anders_geformt~1->req~KET-0011~1]
@pytest.mark.parametrize("name", ["SEC-1", "SEC-00001", "SEC0001", "SEC-000A", "Sec-0001"])
def test_nummer_anders_geformt(tmp_path, name):
    wurzel = projekt(tmp_path, LEGENDE, anforderung_neu(f"req~{name}~1", "A"))
    (befund,) = befunde(wurzel)
    assert f"Kennung req~{name}~1 hat nicht das Format <KÜRZEL>-<NNNN>" in befund


# [utest~test_nummer_null~1->req~KET-0011~1]
def test_nummer_null(tmp_path):
    wurzel = projekt(tmp_path, LEGENDE, anforderung_neu("req~SEC-0000~1", "A"))
    (befund,) = befunde(wurzel)
    assert befund.endswith("Kennung req~SEC-0000~1: die Nummer beginnt bei 0001")


# [utest~test_jede_kennung_wird_geprueft~1->req~KET-0011~1]
def test_jede_kennung_wird_geprueft():
    block = anforderung_neu("req~SEC-0001~1", "A").replace("`req~SEC-0001~1`", "`req~SEC-0001~1`\n\n`req~alarm~1`")
    anforderungen = kennungen.lies_anforderungen(spec_md(block), Path("spec.md"))
    ohne_bereich, mit_bereich = kuerzel.Legende((("SEC", ""),)), kuerzel.Legende((("SEC", "Security"),))
    (befund,) = kuerzel.pruefe_kurznamen(anforderungen, mit_bereich)
    assert befund.text == "Kennung req~alarm~1 hat nicht das Format <KÜRZEL>-<NNNN> der Legende, etwa req~SEC-0001~1"
    assert [b.text for b in kuerzel.pruefe_kurznamen(anforderungen, ohne_bereich)] == [
        "Kennung req~SEC-0001~1: Kürzel SEC steht nicht in der Legende (keine gültigen)",
        "Kennung req~alarm~1 hat nicht das Format <KÜRZEL>-<NNNN> der Legende, etwa req~FNC-0001~1",
    ]


# [utest~test_ohne_legende_kein_formatbefund~1->req~KET-0011~1]
def test_ohne_legende_kein_formatbefund(tmp_path):
    wurzel = projekt(
        tmp_path, '[projekt]\nname = "x"\n', anforderung_neu("req~alarm~1", "A"), anforderung_neu("req~SEC-0001~1", "B")
    )
    assert befunde(wurzel) == []


def test_bereich_ohne_kuerzel_ist_leer():
    bereiche = {"SEC": "Security"}
    assert kuerzel.bereich("req~alarm", bereiche) == ""
    assert kuerzel.bereich("req~XYZ-0001", bereiche) == ""
    assert kuerzel.bereich("req~SEC-0001~2", bereiche) == "Security"


# --- Nächste freie Kennung -----------------------------------------------------------------------------------------


def kennung(wurzel: Path, *argumente: str, capsys) -> tuple[int, str, str]:
    rueckgabe = __main__.main(["kennung", *argumente, "--wurzel", str(wurzel)])
    ausgabe = capsys.readouterr()
    return rueckgabe, ausgabe.out, ausgabe.err


# [utest~test_nummer_aus_dem_archiv_zaehlt~1->req~KET-0012~1]
def test_nummer_aus_dem_archiv_zaehlt(tmp_path, capsys):
    wurzel = projekt(tmp_path, LEGENDE, anforderung_neu("req~SEC-0001~1", "A"), anforderung_neu("req~SAF-0007~1", "B"))
    archiv = wurzel / "openspec" / "changes" / "archive" / "2026-01-01-alt" / "specs" / "x"
    archiv.mkdir(parents=True)
    (archiv / "spec.md").write_text("## REMOVED Requirements\n\n### Requirement: Alt\nreq~SEC-0003\n", encoding="utf-8")
    offen = wurzel / "openspec" / "changes" / "neu"
    offen.mkdir(parents=True)
    (offen / "design.md").write_text("Siehe `req~SEC-0002~1` und req~SECX-0009 und req~SEC-00099.\n", encoding="utf-8")

    assert kennung(wurzel, "SEC", capsys=capsys) == (0, "req~SEC-0004~1\n", "")


# [utest~test_erste_kennung_eines_kuerzels~1->req~KET-0012~1]
def test_erste_kennung_eines_kuerzels(tmp_path, capsys):
    wurzel = projekt(tmp_path, LEGENDE, anforderung_neu("req~SEC-0001~1", "A"))
    assert kennung(wurzel, "SAF", capsys=capsys) == (0, "req~SAF-0001~1\n", "")
    assert kennung(wurzel, "saf", capsys=capsys) == (0, "req~SAF-0001~1\n", "")


# [utest~test_naechste_kennung_unbekanntes_kuerzel~1->req~KET-0012~1]
def test_naechste_kennung_unbekanntes_kuerzel(tmp_path, capsys):
    wurzel = projekt(tmp_path, LEGENDE, anforderung_neu("req~SEC-0001~1", "A"))
    rueckgabe, aus, fehler = kennung(wurzel, "PFM", capsys=capsys)
    assert (rueckgabe, aus) == (2, "")
    assert "Kürzel PFM steht nicht in der Legende (SEC, SAF)" in fehler


# [utest~test_naechste_kennung_ohne_legende~1->req~KET-0012~1]
def test_naechste_kennung_ohne_legende(tmp_path, capsys):
    wurzel = projekt(tmp_path, '[projekt]\nname = "x"\n', anforderung_neu("req~alarm~1", "A"))
    rueckgabe, aus, fehler = kennung(wurzel, "SEC", capsys=capsys)
    assert (rueckgabe, aus) == (2, "")
    assert "keinen Abschnitt [kuerzel]" in fehler


# [utest~test_nennungen_an_jedem_ort_zaehlen~1->req~KET-0012~1]
def test_nennungen_an_jedem_ort_zaehlen(tmp_path):
    """Ein fehlender Ordner und eine Datei mit fremdem Zeichensatz verdecken keine Nennung."""
    (tmp_path / "alt.md").write_bytes("Größe req~SEC-0004~1\n".encode("latin-1"))
    legende = kuerzel.Legende((("SEC", "Security"),))
    assert kuerzel.naechste("SEC", legende, [tmp_path / "fehlt", tmp_path]) == "req~SEC-0005~1"
    with pytest.raises(kuerzel.KuerzelFehler) as fehler:
        kuerzel.naechste("SEC", kuerzel.Legende(()), [tmp_path])
    assert str(fehler.value) == "Kürzel SEC steht nicht in der Legende (keine gültigen)"


# [utest~test_keine_freie_nummer_mehr~1->req~KET-0012~1]
def test_keine_freie_nummer_mehr(tmp_path, capsys):
    wurzel = projekt(tmp_path, LEGENDE, anforderung_neu("req~SEC-9999~1", "A"))
    rueckgabe, _, fehler = kennung(wurzel, "SEC", capsys=capsys)
    assert rueckgabe == 2 and "9999 ist schon vergeben" in fehler


# --- Bereich in der Matrix -----------------------------------------------------------------------------------------


# [utest~test_bereich_aus_nachweis_toml_in_der_matrix~1->req~MAT-0006~8]
def test_bereich_aus_nachweis_toml_in_der_matrix(tmp_path):
    from nachweis import generator, matrix
    from nachweis.stand import Stand

    def m() -> matrix.Matrix:
        return matrix.Matrix(
            Stand("keine Baseline", "abc123def456", "t", False),
            [
                matrix.Zeile("req~SEC-0001", "1", "A", ("Test",), (), matrix.NICHT_GEPRUEFT),
                matrix.Zeile("req~alarm", "1", "B", ("Test",), (), matrix.NICHT_GEPRUEFT),
            ],
        )

    (tmp_path / "nachweis.toml").write_text(LEGENDE, encoding="utf-8")
    mit = generator._mit_bereich(m(), pruefung.lies_konfiguration(tmp_path))
    assert [z.bereich for z in mit.zeilen] == ["Security", ""]

    (tmp_path / "nachweis.toml").write_text('[projekt]\nname = "x"\n', encoding="utf-8")
    ohne = generator._mit_bereich(m(), pruefung.lies_konfiguration(tmp_path))
    assert [z.bereich for z in ohne.zeilen] == ["", ""]
