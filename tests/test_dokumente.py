"""Freigabedokument und Abnahmeprotokoll als PDF, dazu was alle vier Dokumente gemeinsam haben (ABN-0012)."""

import re
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest
from pypdf import PdfReader
from reportlab.pdfbase.pdfmetrics import stringWidth

from abbild import Seite
from hilfen import anforderung_md, anforderung_neu, pdf_seiten, pdf_text, spec_md, vier_dokumente
from nachweis import (
    __version__, aenderungen, dokumente, freigaben, generator, gestaltung, historie, kennungen, matrix, pdf, satz, stand,
    vergleich, vergleichsdokument,
)
from nachweis.stand import Stand

SAUBER = Stand("baseline/1.0", "abc123def456", "2026-12-04T18:00:00+01:00", False)
ENTWURF = Stand("baseline/1.0", "abc123def456", "2026-12-04T18:00:00+01:00", True)
PROJEKT = dokumente.Projekt("Temperaturlogger", "Muster GmbH", "")

DREI = kennungen.lies_anforderungen(
    spec_md(
        anforderung_md("req~alarm~2", "Alarm", "Das Gerät SHALL über **28 °C** alarmieren."),
        anforderung_md("req~messung~1", "Messung", "Das Gerät SHALL jede Minute messen."),
        anforderung_md("req~export~1", "Export", "Das Gerät SHALL als CSV exportieren."),
        name="logger",
    ),
    Path("openspec/specs/logger/spec.md"),
)


def freigabe(tmp_path, anforderungen=DREI, s: Stand = SAUBER, a: aenderungen.Aenderungen | None = None) -> Path:
    return dokumente.schreibe_freigabe(anforderungen, s, "baseline/1.1", PROJEKT, tmp_path / "f.pdf", a)


def teil(t: str, anfang: str, ende: str | None = None) -> str:
    start = t.index(anfang)
    return t[start:t.index(ende, start)] if ende else t[start:]


# ---------------------------------------------------------------- Freigabedokument


# [utest~test_freigabedokument_listet_alle_anforderungen~1->req~ABN-0001~2]
def test_freigabedokument_listet_alle_anforderungen(tmp_path):
    datei = freigabe(tmp_path)
    t = pdf_text(datei)
    for kennung, titel, satz in (
        ("alarm Rev. 2", "Alarm", "Das Gerät SHALL über 28 °C alarmieren."),
        ("messung Rev. 1", "Messung", "Das Gerät SHALL jede Minute messen."),
        ("export Rev. 1", "Export", "Das Gerät SHALL als CSV exportieren."),
    ):
        assert f"{kennung} {titel}" in t
        assert satz in t
    assert "Szenario: S" in t and "WHEN a" in t and "THEN b" in t
    assert "baseline/1.1" in t and "abc123def456" in t and "Temperaturlogger" in t
    freigabe_seite = pdf_seiten(datei)[-1]
    assert "Unterschrift" in freigabe_seite and "Auftraggeber" in freigabe_seite and "Ort, Datum" in freigabe_seite
    assert "als Baseline baseline/1.1 frei" in freigabe_seite
    assert dokumente.ENTWURF_FREIGABE not in t and "ENTWURF" not in t
    assert datei.read_bytes().startswith(b"%PDF")


# [utest~test_freigabedokument_nennt_aenderungen_seit_voriger_baseline~1->req~ABN-0001~2, req~ABN-0003~2]
def test_freigabedokument_nennt_aenderungen_seit_voriger_baseline(tmp_path):
    a = aenderungen.Aenderungen(
        "baseline/1.0", "abc123def456",
        neu=[aenderungen.Eintrag("req~export", "Export", revision_neu="1")],
        geaendert=[aenderungen.Eintrag("req~alarm", "Alarm", "1", "2")],
        entfallen=[aenderungen.Eintrag("req~kelvin", "Kelvin", revision_alt="3")],
        unveraendert=1,
    )
    t = pdf_text(freigabe(tmp_path, a=a))
    abschnitt = teil(t, "Änderungen gegenüber baseline/1.0", "alarm Rev. 2 Alarm")
    assert "1 neu, 1 geändert, 1 entfallen, 0 Text geändert bei gleicher Revision, 1 unverändert" in abschnitt
    assert "Neu Kennung Revision Titel export Rev. 1 Export" in abschnitt
    assert "Geändert Kennung Revision Titel alarm Rev. 1 -> Rev. 2 Alarm" in abschnitt
    assert "Entfallen Kennung Revision Titel kelvin Rev. 3 Kelvin" in abschnitt


# [utest~test_erste_baseline_ohne_aenderungen~1->req~ABN-0003~2]
def test_erste_baseline_ohne_aenderungen(tmp_path):
    assert "Änderungen gegenüber" not in pdf_text(freigabe(tmp_path))


# [utest~test_umformulierung_steht_gesondert~1->req~ABN-0004~4]
def test_umformulierung_steht_gesondert(tmp_path):
    a = aenderungen.Aenderungen("baseline/1.0", "abc", text_geaendert=[aenderungen.Eintrag("req~alarm", "Alarm", "2", "2")])
    abschnitt = teil(pdf_text(freigabe(tmp_path, a=a)), "Änderungen gegenüber baseline/1.0", "alarm Rev. 2 Alarm Verbindlichkeit")
    assert "Text geändert, Revision gleich" in abschnitt and "bitte prüfen, ob die Bedeutung gleich geblieben ist" in abschnitt
    assert "alarm Rev. 2 Alarm" in abschnitt


# [utest~test_freigabedokument_im_entwurf~1->req~ABN-0001~2]
def test_freigabedokument_im_entwurf(tmp_path):
    seiten = pdf_seiten(freigabe(tmp_path, s=ENTWURF))
    assert dokumente.ENTWURF_FREIGABE in seiten[0]
    assert all("ENTWURF" in s for s in seiten)


def test_fehlende_projektangabe_fehlt_auf_der_ersten_seite(tmp_path):
    erste = pdf_seiten(freigabe(tmp_path))[0]
    assert "Auftraggeber Muster GmbH" in erste and "Auftragnehmer" not in erste


# [utest~test_freigabe_und_abnahme_nennen_ursache_des_entwurfs~1->req~ABN-0007~1]
def test_freigabe_und_abnahme_nennen_ursache_des_entwurfs(tmp_path):
    s = Stand("baseline/1.0", "abc123def456", "2026-12-04T18:00:00+01:00", True, ("nachweise/mp-02.toml",))
    assert "nachweise/mp-02.toml" in pdf_seiten(freigabe(tmp_path, s=s))[0]
    gruende = generator.vorbehalte(s, [freigaben.Baseline("baseline/1.0", "abc123def456")])
    assert len(gruende) == 1 and "nachweise/mp-02.toml" in gruende[0]
    m = matrix_mit_offenen_punkten(s)
    assert "nachweise/mp-02.toml" in pdf_seiten(dokumente.schreibe_abnahme(m, PROJEKT, gruende, tmp_path / "a.pdf"))[0]


def lies(*bloecke: str, name: str = "x") -> list[kennungen.Anforderung]:
    return kennungen.lies_anforderungen(spec_md(*bloecke, name=name), Path(f"openspec/specs/{name}/spec.md"))


# [utest~test_feldformat_lesbar_im_freigabedokument~1->req~ABN-0009~4]
def test_feldformat_lesbar_im_freigabedokument(tmp_path):
    (a,) = lies(anforderung_neu("req~a~1", "A", "MUST", "Das Gerät **speichert** den Wert `x`."))
    t = pdf_text(freigabe(tmp_path, [a]))
    block = teil(t, "a Rev. 1 A", "Freigabe Der Auftraggeber")
    assert "Verbindlichkeit MUST" in block
    assert "Muss: Das Gerät speichert den Wert x." in block
    assert "Nachweis: Umsetzung, automatischer Test" in block
    assert "Szenario: S WHEN a THEN b" in block
    for zeichen in ("**", "`", "Needs:"):
        assert zeichen not in t


# [utest~test_verbot_steht_vor_der_aussage~1->req~ABN-0009~4]
def test_verbot_steht_vor_der_aussage(tmp_path):
    aussage = "Das System versendet Erklärungen nur nach Freigabe durch einen Menschen."
    t = pdf_text(freigabe(tmp_path, lies(anforderung_neu("req~a~1", "A", "MUST", aussage))))
    assert f"Muss: {aussage}" in t and "Darf nicht" not in t


# [utest~test_noch_nicht_umgestelltes_verbot~1->req~KET-0013~1]
@pytest.mark.parametrize("stufe, wort", [("MUST NOT", "Darf nicht"), ("SHOULD NOT", "Soll nicht")])
def test_noch_nicht_umgestelltes_verbot(tmp_path, stufe, wort):
    aussage = "Das Gerät überträgt Messdaten an Dritte."
    t = pdf_text(freigabe(tmp_path, lies(anforderung_neu("req~a~1", "A", stufe, aussage))))
    assert f"{wort}: {aussage}" in t and f"Verbindlichkeit {stufe}" in t and "Muss:" not in t


# [utest~test_jede_verbindlichkeit_in_worten~1->req~ABN-0009~4]
def test_jede_verbindlichkeit_in_worten(tmp_path):
    stufen = ("MUST", "SHOULD", "MAY")
    assert stufen == kennungen.STUFEN
    anforderungen = lies(*(anforderung_neu(f"req~a{i}~1", f"A{i}", s, f"Aussage {i}.") for i, s in enumerate(stufen)))
    t = pdf_text(freigabe(tmp_path, anforderungen))
    for i, wort in enumerate(("Muss", "Soll", "Darf")):
        assert f"{wort}: Aussage {i}." in t, wort
    assert [t.index(f"Aussage {i}.") for i in range(3)] == sorted(t.index(f"Aussage {i}.") for i in range(3))


# [utest~test_bezeichnung_verbindlichkeit_im_freigabedokument~1->req~ABN-0009~4]
def test_bezeichnung_verbindlichkeit_im_freigabedokument(tmp_path):
    t = pdf_text(freigabe(tmp_path))
    assert t.count("Verbindlichkeit MUST") == 3
    assert "Stufe" not in t


# [utest~test_alte_schreibweise_mit_muss~1->req~ABN-0009~4]
def test_alte_schreibweise_mit_muss(tmp_path):
    t = pdf_text(freigabe(tmp_path, DREI[1:2]))
    assert "Verbindlichkeit MUST" in t
    assert "Muss: Das Gerät SHALL jede Minute messen." in t


# [utest~test_aussage_mit_aufzaehlung_wort_als_eigene_zeile~1->req~ABN-0009~4]
def test_aussage_mit_aufzaehlung_wort_als_eigene_zeile(tmp_path):
    (a,) = lies(anforderung_neu("req~a~1", "A", "SHOULD", "- erstens\n- zweitens"))
    datei = freigabe(tmp_path, [a])
    zeilen = [z.strip() for seite in PdfReader(str(datei)).pages for z in seite.extract_text().splitlines()]
    assert "Soll:" in zeilen and "- erstens" in zeilen
    assert zeilen.index("Soll:") < zeilen.index("- erstens")


def _mit_absaetzen(anzahl: int, szenario: str = "#### Scenario: S\n- **WHEN** a\n- **AND** c\n- **THEN** b\n") -> str:
    aussage = "\n\n".join(f"Absatz {i}." for i in range(anzahl))
    return (
        f"### Requirement: A\n`req~a~1`\n\nVerbindlichkeit: MUST\n\n{aussage}\n\nNeeds: impl, utest\n\n{szenario}"
    )


# [utest~test_szenario_am_seitenende_beginnt_auf_der_naechsten_seite~1->req~ABN-0013~1]
def test_szenario_am_seitenende_beginnt_auf_der_naechsten_seite(tmp_path):
    # Die Länge der Aussage wächst Absatz um Absatz; irgendwo liegt das Szenario am Seitenende. Dort muss es ganz auf
    # die nächste Seite rücken, statt WHEN und THEN zu trennen.
    verschoben = 0
    for anzahl in range(30, 80):
        (a,) = lies(_mit_absaetzen(anzahl))
        seiten = pdf_seiten(freigabe(tmp_path, [a]))
        (nr,) = [i for i, s in enumerate(seiten) if "Szenario: S" in s]
        assert "WHEN a" in seiten[nr] and "AND c" in seiten[nr] and "THEN b" in seiten[nr], anzahl
        letzter = [i for i, s in enumerate(seiten) if f"Absatz {anzahl - 1}." in s][0]
        verschoben += letzter < nr
    assert verschoben, "kein Fall, in dem das Szenario auf die nächste Seite rücken musste"


# [utest~test_langes_szenario_erscheint_vollstaendig~1->req~ABN-0013~1]
def test_langes_szenario_erscheint_vollstaendig(tmp_path):
    schritte = "".join(f"- **AND** Schritt {i}\n" for i in range(120))
    (a,) = lies(_mit_absaetzen(1, "#### Scenario: Lang\n- **WHEN** a\n" + schritte + "- **THEN** b\n"))
    datei = freigabe(tmp_path, [a])
    t = pdf_text(datei)
    assert all(f"Schritt {i} " in t + " " for i in range(120))
    assert sum("Schritt" in s for s in pdf_seiten(datei)) >= 2


def test_freigabe_nach_bereich_gruppiert(tmp_path):
    anforderungen = lies(anforderung_neu("req~SAF-0001~1", "Alarm"), anforderung_neu("req~FNC-0001~1", "Messung"))
    datei = dokumente.schreibe_freigabe(
        anforderungen, SAUBER, "baseline/1.1", PROJEKT, tmp_path / "f.pdf", bereiche={"SAF": "Safety", "FNC": "Funktion"}
    )
    t = pdf_text(datei)
    assert "Anforderungen je Bereich" in t and "SAF Safety 1" in t and "FNC Funktion 1" in t
    assert "Bereich Safety · Verbindlichkeit MUST" in t


# ---------------------------------------------------------------- Abnahmeprotokoll


def matrix_mit_offenen_punkten(s: Stand = SAUBER) -> matrix.Matrix:
    return matrix.Matrix(
        s,
        [
            matrix.Zeile("req~alarm", "2", "Alarm", ("Test",), (), matrix.ERFUELLT),
            matrix.Zeile("req~messung", "1", "Messung", ("Messung",), (), matrix.NICHT_ERFUELLT),
            matrix.Zeile("req~export", "1", "Export", ("Test",), (), matrix.NICHT_GEPRUEFT),
        ],
    )


def abnahme(tmp_path, m: matrix.Matrix | None = None, gruende: list[str] | None = None) -> Path:
    return dokumente.schreibe_abnahme(m or matrix_mit_offenen_punkten(), PROJEKT, gruende or [], tmp_path / "a.pdf")


# [utest~test_offene_punkte_im_abnahmeprotokoll~1->req~ABN-0005~3]
def test_offene_punkte_im_abnahmeprotokoll(tmp_path):
    t = pdf_text(abnahme(tmp_path))
    offen = teil(t, "Offene Punkte", "Begründete Abweichungen")
    assert "messung Rev. 1 Messung nicht erfüllt" in offen
    assert "export Rev. 1 Export nicht geprüft" in offen
    assert "alarm" not in offen
    assert "1 erfüllt" in t and "1 nicht erfüllt" in t and "1 nicht geprüft" in t


# [utest~test_abnahmeprotokoll_mit_feldern_zum_ausfuellen~1->req~ABN-0005~3]
def test_abnahmeprotokoll_mit_feldern_zum_ausfuellen(tmp_path):
    t = pdf_text(abnahme(tmp_path))
    maengel = teil(t, "Weitere Mängel", "Abnahmeerklärung")
    assert "Nr. Beschreibung Einstufung Frist zur Nachbesserung" in maengel
    assert maengel.count("wesentlich") == 10 and maengel.count("unwesentlich") == 5
    erklaerung = teil(t, "Abnahmeerklärung")
    for satz in dokumente.ERKLAERUNG:
        assert satz in erklaerung
    assert erklaerung.count("Ort, Datum") == 2 and erklaerung.count("Name in Druckbuchstaben") == 2
    assert erklaerung.count("Unterschrift") == 2
    assert "Auftraggeber" in erklaerung and "Auftragnehmer" in erklaerung


# [utest~test_abnahmeprotokoll_und_matrix_aus_einem_lauf~1->req~ABN-0005~3]
def test_abnahmeprotokoll_und_matrix_aus_einem_lauf(tmp_path):
    (tmp_path / "openspec/specs/x").mkdir(parents=True)
    (tmp_path / "openspec/specs/x/spec.md").write_text(spec_md(anforderung_md("req~a~1", "A")), encoding="utf-8")
    (tmp_path / "junit.xml").write_text('<testsuite><testcase classname="t" name="test_a"/></testsuite>', encoding="utf-8")
    aspec = (
        '<specdocument><specobjects doctype="req"><specobject><id>a</id><version>1</version><sourcefile>x</sourcefile>'
        "<coverage><needscoverage><needsobj>impl</needsobj><needsobj>utest</needsobj></needscoverage>"
        "<coveringSpecObjects><coveringSpecObject><id>test_a</id><version>1</version><doctype>utest</doctype>"
        "<coveringStatus>COVERING</coveringStatus></coveringSpecObject></coveringSpecObjects></coverage>"
        "</specobject></specobjects></specdocument>"
    )

    def oft_lauf(args):
        return subprocess.CompletedProcess(args, 0, aspec, "")

    def git(args):
        antworten = {"rev-parse": "abc123def456\n", "status": "", "describe": "baseline/1.0\n", "for-each-ref": "", "tag": "v1.0.0\n"}
        return subprocess.CompletedProcess(args, 0, antworten[args[0]], "")

    m, gruende, dateien = generator.abnahme(tmp_path, oft_lauf, git, tmp_path / "aus", [tmp_path / "junit.xml"])
    namen = {d.name: d for d in dateien}
    assert m.anzahl()[matrix.ERFUELLT] == 1
    am, _ = pdf.zeitpunkt(m.stand.zeitpunkt)
    for name in ("abnahmeprotokoll.pdf", "nachweismatrix.pdf"):
        erste = pdf_seiten(namen[name])[0]
        assert "v1.0.0 Commit abc123def456" in erste and am in erste
    assert "Grundlage ist die Nachweismatrix aus demselben Lauf (v1.0.0 · Commit abc123def456" in pdf_text(namen["abnahmeprotokoll.pdf"])
    assert namen["nachweismatrix.csv"].is_file()
    assert gruende == ["Die Baseline baseline/1.0 hat keinen gültigen Freigabedatensatz."]


# [utest~test_baseline_ohne_freigabe_macht_entwurf~1->req~ABN-0006~1]
def test_baseline_ohne_freigabe_macht_entwurf(tmp_path):
    gruende = generator.vorbehalte(SAUBER, [])
    assert gruende == ["Die Baseline baseline/1.0 hat keinen gültigen Freigabedatensatz."]
    erste = pdf_seiten(abnahme(tmp_path, gruende=gruende))[0]
    assert dokumente.ENTWURF_ABNAHME in erste and gruende[0] in erste


# [utest~test_ohne_baseline_und_mit_aenderungen_zwei_gruende~1->req~ABN-0006~1]
def test_ohne_baseline_und_mit_aenderungen_zwei_gruende():
    s = Stand(stand.KEINE_BASELINE, "abc", "2026-12-04T18:00:00+01:00", True)
    assert len(generator.vorbehalte(s, [])) == 2


# [utest~test_sauberer_freigegebener_stand_ohne_vorbehalt~1->req~ABN-0006~1]
def test_sauberer_freigegebener_stand_ohne_vorbehalt(tmp_path):
    gruende = generator.vorbehalte(SAUBER, [freigaben.Baseline("baseline/1.0", "abc123def456")])
    assert gruende == []
    t = pdf_text(abnahme(tmp_path, gruende=gruende))
    assert dokumente.ENTWURF_ABNAHME not in t and "ENTWURF" not in t and "Abnahmefähiger Stand" in t


def abweichungen_matrix() -> matrix.Matrix:
    begruendung = matrix.Beleg(
        "anal", "an-01.toml", matrix.B_UNUMSETZBAR, "v1", "2026-12-05", "M. Muster", "Funktion X fehlt auf dem iPhone 11"
    )
    return matrix.Matrix(
        SAUBER,
        [
            matrix.Zeile("req~alarm", "2", "Alarm", ("Test",), (), matrix.ERFUELLT),
            matrix.Zeile("req~iphone", "1", "iPhone 11", ("Test",), (begruendung,), matrix.BEGRUENDET, stufe="SHOULD"),
            matrix.Zeile("req~fahrenheit", "1", "Fahrenheit", ("Test",), (), matrix.OPTIONAL, stufe="MAY"),
            matrix.Zeile("req~kelvin", "1", "Kelvin", ("Test",), (), matrix.OPTIONAL, stufe="MAY"),
        ],
    )


# [utest~test_begruendete_abweichung_im_eigenen_abschnitt~1->req~ABN-0008~1]
def test_begruendete_abweichung_im_eigenen_abschnitt(tmp_path):
    t = pdf_text(abnahme(tmp_path, abweichungen_matrix()))
    offen = teil(t, "Offene Punkte", "Begründete Abweichungen")
    abschnitt = teil(t, "Begründete Abweichungen", "Weitere Mängel")
    assert "iphone" not in offen and "Keine" in offen
    for angabe in ("iphone Rev. 1 – iPhone 11", "Funktion X fehlt auf dem iPhone 11", "Analyse", "M. Muster", "2026-12-05"):
        assert angabe in abschnitt


# [utest~test_optionale_nur_als_anzahl~1->req~ABN-0008~1]
def test_optionale_nur_als_anzahl(tmp_path):
    t = pdf_text(abnahme(tmp_path, abweichungen_matrix()))
    assert "2 optionale Anforderungen nicht umgesetzt" in t
    abschnitte = teil(t, "Offene Punkte", "Weitere Mängel")
    assert "fahrenheit" not in abschnitte and "kelvin" not in abschnitte


def test_ohne_abweichungen_steht_keine(tmp_path):
    abschnitt = teil(pdf_text(abnahme(tmp_path)), "Begründete Abweichungen", "Weitere Mängel")
    assert "Keine." in abschnitt and "optionale" not in abschnitt


# ---------------------------------------------------------------- Alle vier Dokumente (ABN-0012, EIN-0006)


MIT_TAG = Stand("baseline/1.0", "abc123def456", "2026-12-04T18:00:00+01:00", False, tags=("v1.0.0",))


# [utest~test_alle_dokumente_als_pdf_ohne_html~1->req~ABN-0012~1]
def test_alle_dokumente_als_pdf_ohne_html(tmp_path):
    from test_pruefzeugnis import abnahme_im_projekt

    _, _, dateien = abnahme_im_projekt(tmp_path, {"describe": "baseline/1.0\n"})  # wie ci: Abnahme mit Matrix
    ordner = dateien[0].parent

    def git(args):
        return subprocess.CompletedProcess(args, 0, {"rev-parse": "abc123def456\n"}.get(args[0], ""), "")

    generator.freigabe(tmp_path, git, "baseline/1.1", ordner)
    namen = sorted(d.name for d in ordner.iterdir())
    assert {"freigabe-baseline-1.1.pdf", "abnahmeprotokoll.pdf", "nachweismatrix.pdf", "pruefzeugnis.pdf"} <= set(namen)
    assert not [n for n in namen if n.endswith(".html")]
    assert all(d.read_bytes().startswith(b"%PDF") for d in ordner.glob("*.pdf"))


# [utest~test_erste_seite_sagt_was_das_dokument_ist~1->req~ABN-0012~1]
def test_erste_seite_sagt_was_das_dokument_ist(tmp_path):
    am, _ = pdf.zeitpunkt(MIT_TAG.zeitpunkt)
    for art, datei in vier_dokumente(tmp_path, MIT_TAG, []).items():
        erste = pdf_seiten(datei)[0]
        for angabe in (art.upper(), "Temperaturlogger", "Auftraggeber Muster GmbH", "Auftragnehmer Beispiel Entwicklung",
                       "baseline/1.0", "v1.0.0 Commit abc123def456", am):
            assert angabe in erste, (art, angabe)


# [utest~test_entwurf_auf_jeder_seite_jedes_dokuments~1->req~ABN-0012~1]
def test_entwurf_auf_jeder_seite_jedes_dokuments(tmp_path):
    s = Stand("baseline/1.0", "abc123def456", "2026-12-04T18:00:00+01:00", True, ("src/a.py",))
    for art, datei in vier_dokumente(tmp_path, s, [stand.entwurfsgrund(s)]).items():
        seiten = pdf_seiten(datei)
        assert all("ENTWURF" in seite for seite in seiten), art
    for art, datei in vier_dokumente(tmp_path, MIT_TAG, []).items():
        assert "ENTWURF" not in pdf_text(datei), art


# [utest~test_eine_schreibweise_in_protokoll_und_matrix~1->req~ABN-0012~1]
def test_eine_schreibweise_in_protokoll_und_matrix(tmp_path):
    dokumente_ = vier_dokumente(tmp_path, MIT_TAG, [])
    for art in ("Abnahmeprotokoll", "Nachweismatrix"):
        t = pdf_text(dokumente_[art])
        assert "FNC-0001 Rev. 1" in t and "nicht geprüft" in t, art
        assert "req~" not in t and "FNC-0001~1" not in t, art
    assert "SAF-0001 Rev. 1" in pdf_text(dokumente_["Nachweismatrix"])


# [utest~test_alle_vier_dokumente_nennen_die_werkzeugversion~1->req~EIN-0006~2]
def test_alle_vier_dokumente_nennen_die_werkzeugversion(tmp_path):
    for art, datei in vier_dokumente(tmp_path, MIT_TAG, []).items():
        assert f"erzeugt mit nachweis {__version__}" in pdf_seiten(datei)[0], art


def test_umbruch_der_quelle_ist_kein_umbruch_im_dokument(tmp_path):
    (a,) = lies(anforderung_neu("req~a~1", "A", "MUST", "Das Gerät misst\nden Wert.\n\nZweiter Absatz:\n- erstens\n- zweitens"))
    datei = freigabe(tmp_path, [a])
    zeilen = [z for seite in PdfReader(str(datei)).pages for z in seite.extract_text().splitlines()]
    assert "Muss: Das Gerät misst den Wert." in zeilen
    assert "- erstens" in zeilen and "- zweitens" in zeilen


# ---------------------------------------------------------------- Fußzeile (ABN-0024, ABN-0025)


ZUR_UNTERSCHRIFT = ("Freigabe", "Abnahmeprotokoll")
FUENFTER = Stand("baseline/1.0", "abc123def456", "2026-12-05T14:43:07+01:00", False, tags=("v1.0.0",))
IM_ENTWURF = replace(FUENFTER, entwurf=True, aenderungen=("src/a.py",))
VIELE = lies(*(anforderung_neu(f"req~a{i}~1", f"A{i}") for i in range(30)))
BIS_UNTEN = lies(anforderung_neu("req~a~1", "A", "MUST", "Das Gerät misst den Wert. " * 1500))  # füllt jede Seite ganz
EIGENE = gestaltung.Gestaltung(fusszeile="Bestellung 4711 " + "x" * 84)


def seiten_mit_fuss(datei: Path) -> list[tuple[list[tuple], list[str]]]:
    """Je Seite der Text über der untersten Linie mit seiner Lage und die Texte darunter, von oben nach unten.

    Geprüft wird dabei, was für jede Fußzeile gilt: feste Schriftgröße, kein Text überdeckt einen anderen oder ragt in den
    Rand, und der Text der Seite endet über der Linie."""
    leser, ergebnis = PdfReader(str(datei)), []
    for seite in leser.pages:
        zeilen = Seite(seite, leser).zeilen
        linie = min(float(m[1]) for z in zeilen if (m := re.fullmatch(r"Linie .*: ab [\d.]+ ([\d.]+), bis [\d.]+ \1", z)))
        funde = (re.fullmatch(r"([\d.]+) ([\d.]+)  (normal|fett) ([\d.]+) #\w+ „(.*)“", z) for z in zeilen)
        texte = sorted((-float(f[2]), float(f[1]), f[3], float(f[4]), f[5]) for f in funde if f)
        koerper, fuss = [x for x in texte if -x[0] > linie], [x for x in texte if -x[0] <= linie]
        assert -koerper[-1][0] > linie + 3, koerper[-1]
        for (y, x, schrift, groesse, text), (naechstes_y, naechstes_x, *_) in zip(fuss, [*fuss[1:], (0, 0)]):
            ende = x + stringWidth(text, "VeraBd" if schrift == "fett" else "Vera", groesse)
            assert groesse == (7 if text == EIGENE.fusszeile else 7.5), text
            assert ende + 5 < naechstes_x if y == naechstes_y else naechstes_y - y > 8, text
            assert ende < float(seite.mediabox.width) - satz.RAND + 0.1, text
        ergebnis.append((koerper, [text for *_, text in fuss]))
    return ergebnis


def fusszeilen(datei: Path) -> list[list[str]]:
    return [fuss for _, fuss in seiten_mit_fuss(datei)]


# [utest~test_jede_seite_nennt_baseline_und_zeitpunkt~1->req~ABN-0024~2]
def test_jede_seite_nennt_baseline_und_zeitpunkt(tmp_path):
    seiten = fusszeilen(freigabe(tmp_path, VIELE, FUENFTER))
    assert len(seiten) > 3 and seiten == [
        ["Baseline baseline/1.1 · erstellt 05.12.2026, 14:43 Uhr · Commit abc123def456", f"Seite {n} von {len(seiten)}"]
        for n in range(1, len(seiten) + 1)
    ]
    for art, datei in vier_dokumente(tmp_path, FUENFTER, []).items():
        assert all(("Baseline baseline/1.0 · erstellt 05.12." in s[0]) == (art in ZUR_UNTERSCHRIFT) for s in fusszeilen(datei)), art


# [utest~test_entwurf_mit_eigener_fusszeile~1->req~ABN-0024~2]
def test_entwurf_mit_eigener_fusszeile(tmp_path):
    dokumente_ = vier_dokumente(tmp_path, IM_ENTWURF, [stand.entwurfsgrund(IM_ENTWURF)], EIGENE)
    for art in ZUR_UNTERSCHRIFT:
        seiten = fusszeilen(dokumente_[art])
        for n, texte in enumerate(seiten, 1):
            assert texte == [
                "ENTWURF", "Baseline baseline/1.0 · erstellt 05.12.2026, 14:43 Uhr · Commit abc123def456",
                f"Seite {n} von {len(seiten)}", EIGENE.fusszeile,
            ], art


# [utest~test_abnahmeprotokoll_ohne_baseline_nennt_den_zeitpunkt~1->req~ABN-0024~2]
def test_abnahmeprotokoll_ohne_baseline_nennt_den_zeitpunkt(tmp_path):
    m = replace(matrix_mit_offenen_punkten(), stand=replace(FUENFTER, baseline=stand.KEINE_BASELINE))
    seiten = fusszeilen(abnahme(tmp_path, m))
    assert {texte[0] for texte in seiten} == {"keine Baseline · erstellt 05.12.2026, 14:43 Uhr · Commit abc123def456"}


# [utest~test_kein_tag_in_der_fusszeile~1->req~ABN-0024~2, req~ABN-0025~1]
@pytest.mark.parametrize("anzahl", [1, 6])
def test_kein_tag_in_der_fusszeile(tmp_path, anzahl):
    """In keinem Dokument, auch nicht, wenn Platz wäre. Die erste Seite nennt alle."""
    s = replace(FUENFTER, tags=tuple(f"geraet-{i}/v1.0.0" for i in range(anzahl)))
    baseline = "Baseline baseline/1.0 · erstellt 05.12.2026, 14:43 Uhr · Commit abc123def456"
    dokumente_ = vier_dokumente(tmp_path, s, [])
    dokumente_["Klärungsliste"] = dokumente.schreibe_klaerungen([], {}, {}, s, PROJEKT, tmp_path / "k.pdf")
    dokumente_["Änderungsprotokoll"] = dokumente.schreibe_historie(historie.Historie((), s, "main"), PROJEKT, tmp_path / "h.pdf")
    assert len(dokumente_) == 6
    for art, datei in dokumente_.items():
        for texte in fusszeilen(datei):
            links = re.sub(r"[0-9a-f]{12}$", "…", texte[0]) if art == "Prüfzeugnis" else texte[0]
            assert links == {"Prüfzeugnis": "Commit abc123def456 · Dokument-ID …"}.get(
                art, baseline if art in ZUR_UNTERSCHRIFT else "Commit abc123def456"), art
        assert f"{' '.join(s.tags)} Commit abc123def456" in pdf_seiten(datei)[0], art


# [utest~test_sehr_langer_name_der_baseline~1->req~ABN-0024~2]
def test_sehr_langer_name_der_baseline(tmp_path):
    """Der Name steht ganz da: Die Zeilen aneinandergehängt ergeben ihn, ohne Trennstrich und ohne „…“."""
    name = ("baseline/" + "geraet_nord-" * 20)[:200]
    datei = dokumente.schreibe_freigabe(VIELE, FUENFTER, name, PROJEKT, tmp_path / "f.pdf")
    seiten = fusszeilen(datei)
    for n, (erste, seite, *weitere) in enumerate(seiten, 1):
        assert seite == f"Seite {n} von {len(seiten)}"
        assert "".join([erste, *weitere]) == f"Baseline {name} · erstellt 05.12.2026, 14:43 Uhr · Commit abc123def456"
        assert len(weitere) == 2


# [utest~test_zweite_zeile_ohne_anderen_seitenumbruch~1->req~ABN-0025~1]
def test_zweite_zeile_ohne_anderen_seitenumbruch(tmp_path):
    def seiten(name: str):
        return seiten_mit_fuss(dokumente.schreibe_freigabe(BIS_UNTEN, FUENFTER, name, PROJEKT, tmp_path / "f.pdf"))

    kurz, lang = seiten("baseline/1.0"), seiten("baseline/temperaturlogger-kunde-muster-2027")
    assert [texte for _, texte in lang] == [
        ["Baseline baseline/temperaturlogger-kunde-muster-2027 · erstellt 05.12.2026, 14:43 Uhr", f"Seite {n} von {len(kurz)}",
         "Commit abc123def456"]
        for n in range(1, len(kurz) + 1)
    ]
    # Die erste und die letzte Seite nennen den Namen auch im Text, dort darf er anders umbrechen.
    assert len(kurz) > 3 and [k for k, _ in lang[1:-1]] == [k for k, _ in kurz[1:-1]]


# [utest~test_text_endet_ueber_mehreren_fusszeilen~1->req~ABN-0025~1]
def test_text_endet_ueber_mehreren_fusszeilen(tmp_path):
    name = "baseline/" + "g" * 230
    datei = dokumente.schreibe_freigabe(BIS_UNTEN, IM_ENTWURF, name, PROJEKT, tmp_path / "f.pdf", gestaltung=EIGENE)
    seiten = fusszeilen(datei)  # prüft die Abstände
    assert len(seiten) > 3
    for n, texte in enumerate(seiten, 1):
        assert texte[0] == "ENTWURF" and texte[2] == f"Seite {n} von {len(seiten)}" and texte[-1] == EIGENE.fusszeile
        assert len(texte) >= 7


# [utest~test_vergleich_nennt_lange_namen_ganz~1->req~ABN-0025~1]
def test_vergleich_nennt_lange_namen_ganz(tmp_path):
    """Bis 1.17.2 blieb von einem langen Namen ohne Bindestrich nur „…“ übrig."""
    lang = "feature/temperaturlogger_kunde_muster_gmbh_2027_nachtrag"
    assert len(lang) == 56
    for von, bis, erwartet in (
        ("baseline/1.0", "Arbeitsstand", ["bisher: baseline/1.0 · neu: Arbeitsstand", "Seite 1 von 1"]),
        (lang, f"{lang}_2", [f"bisher: {lang}", "Seite 1 von 1", f"neu: {lang}_2"]),
    ):
        seiten = [vergleich.Seite(name, "abc123def456", "2026-12-05T14:43:07+01:00") for name in (von, bis)]
        datei = vergleichsdokument.schreibe(vergleich.Vergleich(*seiten, (), ()), PROJEKT, tmp_path / "v.pdf")
        assert fusszeilen(datei) == [erwartet]
