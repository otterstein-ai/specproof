"""Das Prüfzeugnis als PDF: Aufbau, Urteil, Stand, Symbole und Gestaltung, gelesen mit pypdf."""

import datetime as dt
import io
import json
import re
from dataclasses import replace
from pathlib import Path

from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas

from nachweis import __version__, freigaben, generator, gestaltung, matrix, pdf, pruefzeugnis, stand
from nachweis.dokumente import Projekt
from nachweis.stand import Stand
from test_gestaltung import png
from test_pruefzeugnis import PROJEKT, SAUBER, abnahme_im_projekt, beispiel_matrix

WURZEL = Path(__file__).resolve().parents[1]
GUELTIG = [freigaben.Baseline("baseline/1.0", "abc123def456")]
FUENF = (matrix.ERFUELLT, matrix.NICHT_ERFUELLT, matrix.NICHT_GEPRUEFT, matrix.BEGRUENDET, matrix.OPTIONAL)


def seiten(datei: Path) -> list[str]:
    return [seite.extract_text() for seite in PdfReader(str(datei)).pages]


def flach(text: str) -> str:
    """Leerraum zusammengefasst, auch geschützte Leerzeichen und Umbrüche."""
    return " ".join(text.split())


def viele_anforderungen(s: Stand, anzahl: int = 40, ergebnis: str = matrix.ERFUELLT) -> matrix.Matrix:
    """Genug Anforderungen für mehrere Seiten; keine trägt das Wort „Entwurf“."""
    test = matrix.Beleg("utest", "test_x", matrix.B_BESTANDEN, s.commit, "2026-12-14")
    zeilen = [
        matrix.Zeile(f"req~a{i:02}", "1", f"Anforderung Nummer {i}", ("Test",), (test,), ergebnis)
        for i in range(anzahl)
    ]
    return matrix.Matrix(s, zeilen)


def mit_bereichen(s: Stand = SAUBER) -> matrix.Matrix:
    test = matrix.Beleg("utest", "test_alarm", matrix.B_BESTANDEN, s.commit, "2026-12-14")
    pruefung = matrix.Beleg("insp", "in-01.toml", matrix.B_BESTANDEN, "1.0.0", "2026-12-10", "M. Muster")
    m = matrix.Matrix(
        s,
        [
            matrix.Zeile("req~FNC-0001", "1", "Messung", ("Test",), (test,), matrix.ERFUELLT, bereich="Funktion"),
            matrix.Zeile("req~FNC-0002", "2", "Export", ("Test",), (), matrix.NICHT_GEPRUEFT, bereich="Funktion"),
            matrix.Zeile("req~SAF-0001", "1", "Alarm", ("Test",), (test, pruefung), matrix.ERFUELLT, bereich="Safety"),
            matrix.Zeile("req~alarm", "1", "Ohne Kürzel", ("Test",), (), matrix.OPTIONAL, stufe="MAY"),
        ],
        hinweise=["mp-09.toml: Nachweis zu unbekannter Anforderung req~alt~1"],
    )
    return m


def pdf_aus(
    m: matrix.Matrix, vorbehalte: list[str], datei: Path, form: gestaltung.Gestaltung = gestaltung.Gestaltung(),
    projekt: Projekt = PROJEKT,
) -> tuple[dict, list[str]]:
    daten = pruefzeugnis.bericht(m, projekt, vorbehalte, __version__)
    return daten, seiten(pdf.schreibe(daten, datei, form))


def mit_tag(s: Stand = SAUBER, *tags: str) -> Stand:
    return replace(s, tags=tags or ("v1.0.0",))


# ---------------------------------------------------------------- Aufbau und Deckblatt


# [utest~test_pdf_im_selben_lauf_mit_deckblatt~1->req~PRZ-0005~5]
def test_pdf_im_selben_lauf_mit_deckblatt(tmp_path):
    m, _, dateien = abnahme_im_projekt(tmp_path, {"describe": "baseline/1.0\n", "tag": "v1.0.0\n"})
    namen = [d.name for d in dateien]
    assert namen[:2] == ["pruefzeugnis.pdf", "pruefzeugnis.json"] and all(d.is_file() for d in dateien)
    deckblatt = flach(seiten(dateien[0])[0])
    for angabe in ("PRÜFZEUGNIS", "Baseline baseline/1.0", "v1.0.0", f"Commit {m.stand.commit}",
                   f"nachweis {__version__}", "Ergebnis je Anforderung", "Offene Punkte"):
        assert angabe in deckblatt, angabe
    # Soll und Ist erklären sich selbst.
    for erklaerung in (pdf.ERKLAERUNG_BASELINE, pdf.ERKLAERUNG_COMMIT):
        assert erklaerung in deckblatt, erklaerung


# [utest~test_urteil_in_zwei_aussagen~1->req~PRZ-0005~5]
def test_urteil_in_zwei_aussagen(tmp_path):
    m = viele_anforderungen(SAUBER, 6)
    m.zeilen[2] = replace(m.zeilen[2], ergebnis=matrix.NICHT_ERFUELLT)
    _, texte = pdf_aus(m, [], tmp_path / "p.pdf")
    deckblatt = flach(texte[0])
    assert "1 von 6 Anforderungen offen" in deckblatt and "5 erfüllt · 1 nicht erfüllt" in deckblatt
    assert "Abnahmefähiger Stand" in deckblatt and "Die Baseline baseline/1.0 ist vom Auftraggeber freigegeben" in deckblatt
    # Gegenprobe: alles abgeschlossen, aber ein Vorbehalt – zwei verschiedene Aussagen.
    _, texte = pdf_aus(viele_anforderungen(SAUBER, 6), ["Es gibt keine Baseline."], tmp_path / "q.pdf")
    deckblatt = flach(texte[0])
    assert "Alle 6 Anforderungen abgeschlossen" in deckblatt and "Entwurf – nicht abnahmefähig" in deckblatt
    assert "Abnahmefähiger Stand" not in deckblatt
    _, texte = pdf_aus(viele_anforderungen(SAUBER, 1), [], tmp_path / "r.pdf")
    assert "Die Anforderung ist abgeschlossen" in flach(texte[0]) and "Alle 1" not in flach(texte[0])


# [utest~test_entwurfsvermerk_auf_jeder_seite_mit_gegenprobe~1->req~PRZ-0005~5]
def test_entwurfsvermerk_auf_jeder_seite_mit_gegenprobe(tmp_path):
    entwurf = Stand("baseline/1.0", "abc123def456", "2026-12-14T10:00:00+01:00", True, ("nachweise/neu.toml",))
    gruende = generator.vorbehalte(entwurf, GUELTIG)
    assert len(gruende) == 1 and "nachweise/neu.toml" in gruende[0]

    daten, mit = pdf_aus(viele_anforderungen(entwurf), gruende, tmp_path / "entwurf.pdf")
    assert len(mit) >= 3
    assert "Entwurf – nicht abnahmefähig" in mit[0] and "nachweise/neu.toml" in flach(mit[0])
    fuss = re.compile(rf"ENTWURF Commit abc123def456 · Dokument-ID {pdf.dokument_id(daten)} Seite \d+ von {len(mit)}")
    for nummer, text in enumerate(mit, 1):
        assert fuss.search(flach(text)), f"Seite {nummer} ohne Vermerk in der Fußzeile"
    assert all(pdf.ENTWURF_KOPF in text for text in mit[1:])  # Kopfzeile ab Seite 2

    # Gegenprobe: sauberer, freigegebener Stand – kein Vermerk, auf keiner Seite.
    assert generator.vorbehalte(SAUBER, GUELTIG) == []
    _, ohne = pdf_aus(viele_anforderungen(SAUBER), [], tmp_path / "sauber.pdf")
    assert len(ohne) == len(mit)
    assert not any("entwurf" in text.lower() for text in ohne)
    assert all(pdf.ABNAHMEFAEHIG_KOPF in text for text in ohne[1:])


# [utest~test_soll_und_ist_mit_tag~1->req~PRZ-0005~5]
def test_soll_und_ist_mit_tag(tmp_path):
    daten, texte = pdf_aus(viele_anforderungen(mit_tag(SAUBER, "v1.0.0")), [], tmp_path / "p.pdf")
    deckblatt = flach(texte[0])
    assert "SOLL Baseline baseline/1.0" in deckblatt and "IST v1.0.0 Commit abc123def456" in deckblatt
    assert "ohne Tag" not in deckblatt
    for nummer, text in enumerate(texte, 1):
        fuss = f"Commit abc123def456 · Dokument-ID {pdf.dokument_id(daten)}"
        assert fuss in flach(text) and f"v1.0.0 · {fuss}" not in flach(text), nummer
    # Gegenprobe: ohne Tag steht es beim Ist; ohne Baseline steht das beim Soll.
    _, texte = pdf_aus(viele_anforderungen(SAUBER, 3), [], tmp_path / "q.pdf")
    assert "Nachweisen; ohne Tag" in flach(texte[0])
    ohne_baseline = viele_anforderungen(replace(SAUBER, baseline=stand.KEINE_BASELINE), 3)
    _, texte = pdf_aus(ohne_baseline, ["Es gibt keine Baseline."], tmp_path / "r.pdf")
    assert "SOLL keine Baseline" in flach(texte[0])


# [utest~test_lesbarer_zeitpunkt~1->req~PRZ-0005~5]
def test_lesbarer_zeitpunkt(tmp_path):
    s = replace(SAUBER, zeitpunkt="2026-12-15T14:43:10+01:00")
    _, texte = pdf_aus(viele_anforderungen(s, 3), [], tmp_path / "p.pdf")
    assert "GEPRÜFT AM 15.12.2026, 14:43 Uhr" in flach(texte[0]) and "Zeitzone UTC+1" in flach(texte[0])
    assert "2026-12-15T14:43:10" not in "".join(texte)
    assert pdf.zeitpunkt("2026-12-15T14:43:10+00:00") == ("15.12.2026, 14:43 Uhr", "UTC")
    assert pdf.zeitpunkt("2026-06-01T08:05:00+05:30") == ("01.06.2026, 08:05 Uhr", "UTC+5:30")
    assert pdf.zeitpunkt("2026-06-01T08:05:00-04:00") == ("01.06.2026, 08:05 Uhr", "UTC-4")
    assert pdf.zeitpunkt("t") == ("t", "")  # unlesbar: unverändert


# [utest~test_offene_punkte_auf_dem_deckblatt~1->req~PRZ-0005~5]
def test_offene_punkte_auf_dem_deckblatt(tmp_path):
    _, texte = pdf_aus(beispiel_matrix(), [], tmp_path / "p.pdf")
    deckblatt = flach(texte[0])
    offen = deckblatt[deckblatt.index("Offene Punkte"):deckblatt.index("ÜBER DIESES DOKUMENT")]
    assert "messung Rev. 2 Messgenauigkeit nicht erfüllt" in offen
    assert "hilfe Rev. 1 Interne Prüfhilfe (intern) nicht geprüft" in offen and "alarm" not in offen
    # Mehr als acht offene: acht und die Zahl der übrigen.
    _, texte = pdf_aus(viele_anforderungen(SAUBER, 11, matrix.NICHT_GEPRUEFT), [], tmp_path / "q.pdf")
    deckblatt = flach(texte[0])
    assert "a07 Rev. 1" in deckblatt and "a08 Rev. 1" not in deckblatt
    assert "… und 3 weitere, alle in der Übersicht." in deckblatt
    # Gegenprobe: ohne offene Punkte ein Satz.
    _, texte = pdf_aus(viele_anforderungen(SAUBER, 2), [], tmp_path / "r.pdf")
    assert "Keine – jede Anforderung ist erfüllt" in flach(texte[0])


# [utest~test_uebersicht_nach_bereich~1->req~PRZ-0005~5]
def test_uebersicht_nach_bereich(tmp_path):
    _, texte = pdf_aus(mit_bereichen(), [], tmp_path / "p.pdf")
    text = flach(" ".join(texte))
    uebersicht = text[text.index("Übersicht"):text.index("Begründete Abweichungen")]
    assert text.index("Übersicht") < text.index("Anforderungen im Einzelnen")
    assert "geordnet nach Bereich" in uebersicht
    assert "FNC Funktion 1 von 2 abgeschlossen FNC-0001 Rev. 1 Messung MUST Test 3 erfüllt" in uebersicht
    assert "SAF Safety 1 von 1 abgeschlossen SAF-0001 Rev. 1 Alarm MUST Test, Inspektion 3 erfüllt" in uebersicht
    assert "Ohne Bereich 1 von 1 abgeschlossen alarm Rev. 1 Ohne Kürzel MAY – 3 optional" in uebersicht
    # Gegenprobe: ohne Bereiche keine Gruppen.
    _, texte = pdf_aus(beispiel_matrix(), [], tmp_path / "q.pdf")
    assert "abgeschlossen" not in flach(texte[1]) and "geordnet nach Bereich" not in flach(texte[1])


# [utest~test_bereich_je_anforderung_in_der_pdf~1->req~PRZ-0005~5]
def test_bereich_je_anforderung_in_der_pdf(tmp_path):
    m = matrix.Matrix(
        SAUBER,
        [
            matrix.Zeile("req~SEC-0001", "1", "Anmeldung", ("Test",), (), matrix.NICHT_GEPRUEFT, bereich="Security"),
            matrix.Zeile("req~alarm", "1", "Alarm", ("Test",), (), matrix.NICHT_GEPRUEFT),
        ],
    )
    _, text = pdf_aus(m, [], tmp_path / "p.pdf")
    einzeln = flach(" ".join(text))
    einzeln = einzeln[einzeln.index("Anforderungen im Einzelnen"):]
    anmeldung = einzeln[einzeln.index("Anmeldung"):einzeln.index("Alarm")]
    alarm = einzeln[einzeln.index("Alarm"):]
    assert "Bereich Security · Verbindlichkeit MUST" in anmeldung
    assert "Bereich" not in alarm and "Verbindlichkeit MUST" in alarm


# [utest~test_belege_aus_tests_nur_name_und_ergebnis~1->req~PRZ-0005~5]
def test_belege_aus_tests_nur_name_und_ergebnis(tmp_path):
    _, texte = pdf_aus(mit_bereichen(mit_tag()), [], tmp_path / "p.pdf")
    text = flach(" ".join(texte))
    assert "Die automatischen Tests stammen aus dem Lauf auf v1.0.0 · Commit abc123def456 am 14.12.2026." in text
    einzeln = flach(" ".join(texte[2:]))
    alarm = einzeln[einzeln.index("SAF-0001 Rev. 1"):]
    assert "Automatischer Test Ergebnis Test: test_alarm bestanden Nachweis" in alarm
    assert "Inspektion: in-01.toml bestanden 1.0.0 2026-12-10 M. Muster" in alarm
    assert "2026-12-14" not in einzeln  # weder Datum noch Commit je Test
    assert einzeln.count("abc123def456") == len(texte) - 2  # nur in der Fußzeile


# [utest~test_eine_schreibweise_der_kennung~1->req~PRZ-0005~5]
def test_eine_schreibweise_der_kennung(tmp_path):
    _, texte = pdf_aus(mit_bereichen(), [], tmp_path / "p.pdf")
    text = " ".join(texte)
    assert "SAF-0001 Rev. 1" in text and "alt Rev. 1" in text  # auch im Hinweis
    assert "req~" not in text and "~" not in text
    assert pdf.lesbar("req~SAF-0001~1, req~alarm und req~x.y-z~12.") == "SAF-0001 Rev. 1, alarm und x.y-z Rev. 12."


# [utest~test_pruefsumme_des_berichts_auf_dem_deckblatt~1->req~PRZ-0005~5]
def test_pruefsumme_des_berichts_auf_dem_deckblatt(tmp_path):
    abnahme_im_projekt(tmp_path, {})
    daten = json.loads((tmp_path / "aus" / "pruefzeugnis.json").read_text(encoding="utf-8"))
    texte = seiten(tmp_path / "aus" / "pruefzeugnis.pdf")
    assert daten["pruefsumme"] in texte[0]  # in einer Zeile, nicht umbrochen
    dokument_id = daten["pruefsumme"].removeprefix("sha256:")[:12]
    assert pdf.dokument_id(daten) == dokument_id
    assert all(f"Dokument-ID {dokument_id}" in t for t in texte)


# [utest~test_deutsche_zeichen_in_der_pdf~1->req~PRZ-0005~5]
def test_deutsche_zeichen_in_der_pdf(tmp_path):
    titel = "Größe „Messwert“ – Übertemperatur ±0,5 K bei 28 °C → Alarm"
    m = matrix.Matrix(SAUBER, [matrix.Zeile("req~gross", "1", titel, ("Test",), (), matrix.NICHT_GEPRUEFT)])
    _, texte = pdf_aus(m, [], tmp_path / "p.pdf")
    text = flach("\n".join(texte))
    assert "Größe „Messwert“ – Übertemperatur ±0,5 K bei 28 °C -> Alarm" in text
    assert "→" not in text


# [utest~test_jedes_zeichen_der_spezifikationen_ist_darstellbar~1->req~PRZ-0005~5]
def test_jedes_zeichen_der_spezifikationen_ist_darstellbar():
    dateien = [
        *WURZEL.glob("openspec/specs/*/spec.md"),
        *WURZEL.glob("beispiel/openspec/specs/*/spec.md"),
        *WURZEL.glob("nachweise/*.toml"),
        *WURZEL.glob("beispiel/nachweis/nachweise/*.toml"),
    ]
    assert len(dateien) >= 8
    for datei in dateien:
        assert pdf.nicht_darstellbar(datei.read_text(encoding="utf-8")) == set(), datei
    # Gegenprobe: Ein Zeichen ohne Glyphe und ohne Ersatz fällt auf; → hat einen Ersatz.
    assert pdf.nicht_darstellbar("ok ✓ → ä") == {"✓"}


# [utest~test_pdf_aus_bericht_der_formatversion_1~1->req~PRZ-0005~5]
def test_pdf_aus_bericht_der_formatversion_1(tmp_path):
    """Die Beispiel-PDF wird aus ihrem Bericht der Formatversion 1 neu gesetzt; ohne Feld kein Bereich, kein Tag."""
    daten = json.loads((WURZEL / "beispiel/nachweis/nachweise/in-02-sensormodul-pruefzeugnis.json").read_text(encoding="utf-8"))
    texte = seiten(pdf.schreibe(daten, tmp_path / "alt.pdf"))
    text = flach(" ".join(texte))
    assert daten["format"] == 1 and "Bereich" not in text
    assert "Tag nicht im Bericht" in flach(texte[0])


def test_ohne_offene_punkte_und_abweichungen_steht_keine(tmp_path):
    m = matrix.Matrix(SAUBER, [matrix.Zeile("req~a", "1", "A", ("Test",), (), matrix.ERFUELLT)])
    _, texte = pdf_aus(m, [], tmp_path / "p.pdf")
    text = flach("\n".join(texte))
    assert "Keine – jede Anforderung ist erfüllt" in text and "Keine." in text and "Keine Belege." in text
    assert "Hinweise" not in text and "optionale" not in text
    assert "1 Anforderung." in text  # Einzahl


# ---------------------------------------------------------------- Symbole


def zeichnung(form: str) -> bytes:
    """Der Inhalt einer Seite, auf der nur das Symbol gezeichnet ist."""
    puffer = io.BytesIO()
    leinwand = Canvas(puffer, invariant=1)
    symbol = pdf.Symbol(form, pdf.SCHWARZ)
    symbol.wrapOn(leinwand, 20, 20)
    symbol.drawOn(leinwand, 0, 0)
    leinwand.showPage()
    leinwand.save()
    return PdfReader(io.BytesIO(puffer.getvalue())).pages[0].get_contents().get_data()


# [utest~test_fuenf_ergebnisse_fuenf_formen~1->req~PRZ-0007~1]
def test_fuenf_ergebnisse_fuenf_formen(tmp_path):
    formen = [pdf.form(e) for e in FUENF]
    assert len(set(formen)) == 5
    # Die Formen unterscheiden sich in der Zeichnung, nicht nur im Namen – auch in einer Farbe.
    assert len({zeichnung(f) for f in formen}) == 5
    m = matrix.Matrix(SAUBER, [matrix.Zeile(f"req~r{i}", "1", f"R{i}", ("Test",), (), e) for i, e in enumerate(FUENF)])
    _, texte = pdf_aus(m, [], tmp_path / "p.pdf")
    uebersicht = flach(texte[1])
    for i, e in enumerate(FUENF):
        assert f"r{i} Rev. 1 R{i} MUST – 3 {e}" in uebersicht, e


# [utest~test_unbekanntes_ergebnis_mit_kreuz~1->req~PRZ-0007~1]
def test_unbekanntes_ergebnis_mit_kreuz(tmp_path):
    assert pdf.form("seltsam") == pdf.form(matrix.NICHT_ERFUELLT) == "kreuz"
    assert pdf.form(matrix.B_DURCHGEFALLEN) == "kreuz" and pdf.form(matrix.B_BESTANDEN) == "haken"
    beleg = matrix.Beleg("utest", "test_x", "seltsam", "abc123def456", "2026-12-14")
    m = matrix.Matrix(SAUBER, [matrix.Zeile("req~a", "1", "A", ("Test",), (beleg,), matrix.NICHT_ERFUELLT)])
    _, texte = pdf_aus(m, [], tmp_path / "p.pdf")
    assert "Test: test_x seltsam" in flach(" ".join(texte))


# ---------------------------------------------------------------- Gestaltung


def bilder_je_seite(datei: Path) -> list[int]:
    return [len(seite.images) for seite in PdfReader(str(datei)).pages]


def x_von(datei: Path, wort: str) -> float:
    """Waagerechte Lage eines Worts auf Seite 1."""
    lagen: list[float] = []

    def besucher(text, cm, tm, *_):
        if wort in text:
            lagen.append(cm[4] + tm[4])

    PdfReader(str(datei)).pages[0].extract_text(visitor_text=besucher)
    (lage,) = lagen
    return lage


# [utest~test_ohne_einstellungen~1->req~PRZ-0008~2]
def test_ohne_einstellungen(tmp_path):
    _, texte = pdf_aus(mit_bereichen(), [], tmp_path / "p.pdf")
    assert bilder_je_seite(tmp_path / "p.pdf") == [0] * len(texte)
    text = flach(" ".join(texte))
    assert "FNC Funktion" in text and "Anforderungen im Einzelnen" in text
    assert "AUFTRAGGEBER" not in text


# [utest~test_zwei_logos_auf_dem_deckblatt~1->req~PRZ-0008~2]
def test_zwei_logos_auf_dem_deckblatt(tmp_path):
    form = gestaltung.Gestaltung(png(tmp_path / "ag.png", "navy"), png(tmp_path / "an.png", "darkgreen"))
    _, texte = pdf_aus(viele_anforderungen(SAUBER), [], tmp_path / "p.pdf", form)
    assert bilder_je_seite(tmp_path / "p.pdf") == [2] + [0] * (len(texte) - 1)
    assert x_von(tmp_path / "p.pdf", "AUFTRAGGEBER") < x_von(tmp_path / "p.pdf", "AUFTRAGNEHMER")
    # Nur ein Logo: rechts, mit Rolle.
    _, texte = pdf_aus(viele_anforderungen(SAUBER, 3), [], tmp_path / "q.pdf", replace(form, logo_auftraggeber=None))
    assert bilder_je_seite(tmp_path / "q.pdf")[0] == 1 and "AUFTRAGNEHMER" in texte[0] and "AUFTRAGGEBER" not in texte[0]


# [utest~test_dasselbe_logo_einmal_ohne_rolle~1->req~PRZ-0008~2]
def test_dasselbe_logo_einmal_ohne_rolle(tmp_path):
    a, b = png(tmp_path / "a/logo.png"), png(tmp_path / "b/firma.png")
    assert a.read_bytes() == b.read_bytes()
    _, texte = pdf_aus(viele_anforderungen(SAUBER, 3), [], tmp_path / "p.pdf", gestaltung.Gestaltung(a, b))
    assert bilder_je_seite(tmp_path / "p.pdf")[0] == 1
    assert "AUFTRAGGEBER" not in texte[0] and "AUFTRAGNEHMER" not in texte[0]


# [utest~test_gleicher_name_einmal_genannt~1->req~PRZ-0008~2]
def test_gleicher_name_einmal_genannt(tmp_path):
    intern = Projekt("Werkzeug", "Muster GmbH", "Muster GmbH")
    _, texte = pdf_aus(viele_anforderungen(SAUBER, 3), [], tmp_path / "p.pdf", projekt=intern)
    assert "Auftraggeber und Auftragnehmer: Muster GmbH" in texte[0]
    _, texte = pdf_aus(viele_anforderungen(SAUBER, 3), [], tmp_path / "q.pdf", projekt=Projekt("Werkzeug", "", ""))
    assert "Auftraggeber und Auftragnehmer nicht angegeben" in texte[0]


# [utest~test_eigene_kopf_und_fusszeile_auf_jeder_seite~1->req~PRZ-0008~2]
def test_eigene_kopf_und_fusszeile_auf_jeder_seite(tmp_path):
    entwurf = replace(SAUBER, entwurf=True)
    form = gestaltung.Gestaltung(kopfzeile="Vertraulich – nur für den Auftraggeber", fusszeile="Bestellung 4711")
    daten, texte = pdf_aus(viele_anforderungen(entwurf), ["Es gibt keine Baseline."], tmp_path / "p.pdf", form)
    assert len(texte) >= 3
    for nummer, text in enumerate(texte, 1):
        text = flach(text)
        assert "Vertraulich – nur für den Auftraggeber" in text and "Bestellung 4711" in text, nummer
        assert f"ENTWURF Commit abc123def456 · Dokument-ID {pdf.dokument_id(daten)} Seite {nummer} von" in text


# [utest~test_ohne_einzelheiten~1->req~PRZ-0008~2]
def test_ohne_einzelheiten(tmp_path):
    form = gestaltung.Gestaltung(einzelheiten=False)
    _, texte = pdf_aus(beispiel_matrix(), [], tmp_path / "p.pdf", form)
    text = flach(" ".join(texte))
    assert "Anforderungen im Einzelnen" not in text
    for teil in ("Offene Punkte", "Übersicht", "Begründete Abweichungen", "Hinweise"):
        assert teil in text, teil
    # Gegenprobe: mit Vorgabe ist der Teil da.
    assert "Anforderungen im Einzelnen" in flach(" ".join(pdf_aus(beispiel_matrix(), [], tmp_path / "q.pdf")[1]))


# [utest~test_ohne_gruppierung~1->req~PRZ-0008~2]
def test_ohne_gruppierung(tmp_path):
    _, texte = pdf_aus(mit_bereichen(), [], tmp_path / "p.pdf", gestaltung.Gestaltung(nach_bereich=False))
    uebersicht = flach(texte[1])
    assert "abgeschlossen" not in uebersicht and "geordnet nach Bereich" not in uebersicht
    assert "FNC-0001 Rev. 1 Messung MUST Test 3 erfüllt FNC-0002 Rev. 2 Export" in uebersicht


# [utest~test_bericht_unveraendert_durch_gestaltung~1->req~PRZ-0008~2]
def test_bericht_unveraendert_durch_gestaltung(tmp_path, monkeypatch):
    fest = dt.datetime(2026, 12, 15, 14, 43, tzinfo=dt.timezone(dt.timedelta(hours=1)))
    original = stand.ermittle
    monkeypatch.setattr(stand, "ermittle", lambda git, baseline=None, jetzt=None: original(git, baseline, fest))
    abnahme_im_projekt(tmp_path / "ohne", {})
    ohne = json.loads((tmp_path / "ohne" / "aus" / "pruefzeugnis.json").read_text(encoding="utf-8"))

    mit_gestaltung = tmp_path / "mit"
    png(mit_gestaltung / "logos/ag.png")
    (mit_gestaltung / "nachweis.toml").write_text(
        '[projekt]\nlogo_auftraggeber = "logos/ag.png"\nkopfzeile = "Vertraulich"\nfusszeile = "Bestellung 4711"\n\n'
        "[pruefzeugnis]\nnach_bereich = false\neinzelheiten = false\ninterne = true\n",
        encoding="utf-8",
    )
    abnahme_im_projekt(mit_gestaltung, {})
    mit = json.loads((mit_gestaltung / "aus" / "pruefzeugnis.json").read_text(encoding="utf-8"))
    assert mit == ohne and mit["pruefsumme"] == ohne["pruefsumme"]
    assert bilder_je_seite(mit_gestaltung / "aus" / "pruefzeugnis.pdf")[0] == 1  # die Gestaltung wirkt
    assert "Vertraulich" in seiten(mit_gestaltung / "aus" / "pruefzeugnis.pdf")[0]


# ---------------------------------------------------------------- Nachweis und Seite (PRZ-0005~4)


def verweise(datei: Path) -> list[tuple[int, int]]:
    """Je Verweis in der PDF: (Seite des Verweises, Zielseite), beide ab 1 gezählt."""
    leser = PdfReader(str(datei))
    nummer = {seite.indirect_reference.idnum: i for i, seite in enumerate(leser.pages, 1)}
    paare = []
    for i, seite in enumerate(leser.pages, 1):
        for verweis in seite.get("/Annots") or []:
            verweis = verweis.get_object()
            if verweis.get("/Subtype") == "/Link" and "/Dest" in verweis:
                paare.append((i, nummer[verweis["/Dest"][0].idnum]))
    return paare


# [utest~test_nachweis_und_seite_in_der_uebersicht~1->req~PRZ-0005~5]
def test_nachweis_und_seite_in_der_uebersicht(tmp_path):
    zwei = tuple(matrix.Beleg("utest", f"test_{n}", matrix.B_BESTANDEN, SAUBER.commit, "2026-12-14") for n in ("a", "b"))
    messung = matrix.Beleg("meas", "mp-01.toml", matrix.B_BESTANDEN, "v1", "2026-12-10", "M. Muster")
    m = matrix.Matrix(
        SAUBER,
        [
            matrix.Zeile("req~SAF-0001", "1", "Alarm", ("Test",), zwei, matrix.ERFUELLT),
            matrix.Zeile("req~SAF-0002", "1", "Grenze", ("Test", "Messung"), (*zwei, messung), matrix.ERFUELLT),
        ],
    )
    _, texte = pdf_aus(m, [], tmp_path / "p.pdf")
    uebersicht = flach(texte[1])
    assert "Kennung Anforderung Verbind- lichkeit Nachweis Seite Ergebnis" in uebersicht
    assert "SAF-0001 Rev. 1 Alarm MUST 2 Tests 3 erfüllt" in uebersicht
    assert "SAF-0002 Rev. 1 Grenze MUST 2 Tests, Messung 3 erfüllt" in uebersicht
    assert "SAF-0001 Rev. 1 Alarm" in flach(texte[2])
    # Ein Klick auf die Seitenzahl führt zu den Einzelheiten.
    assert verweise(tmp_path / "p.pdf") == [(2, 3), (2, 3)]
    assert pdf.nachweis_text([]) == "–"
    assert pdf.nachweis_text([{"art": "anal", "ergebnis": matrix.B_UNUMSETZBAR}]) == "Begründung"


# [utest~test_seiten_stimmen_bei_vielen_anforderungen~1->req~PRZ-0005~5]
def test_seiten_stimmen_bei_vielen_anforderungen(tmp_path):
    _, texte = pdf_aus(viele_anforderungen(SAUBER, 40), [], tmp_path / "p.pdf")
    for von, nach in verweise(tmp_path / "p.pdf"):
        assert von < nach <= len(texte)
    ziele = dict(enumerate(texte, 1))
    for i in (0, 20, 39):
        (seite,) = [n for n, t in ziele.items() if f"a{i:02} Rev. 1 Anforderung Nummer {i}" in flach(t) and n > 2]
        assert f"a{i:02} Rev. 1 Anforderung Nummer {i} MUST Test {seite} erfüllt" in flach(" ".join(texte))


# [utest~test_uebersicht_ohne_einzelheiten_ohne_seite~1->req~PRZ-0005~5]
def test_uebersicht_ohne_einzelheiten_ohne_seite(tmp_path):
    _, texte = pdf_aus(mit_bereichen(), [], tmp_path / "p.pdf", gestaltung.Gestaltung(einzelheiten=False))
    text = flach(" ".join(texte))
    assert "Kennung Anforderung Verbind- lichkeit Nachweis Ergebnis" in text and "Seite Ergebnis" not in text
    assert pdf.WORTLAUT_IM_FREIGABEDOKUMENT in text
    assert "FNC-0001 Rev. 1 Messung MUST Test erfüllt" in text
    assert verweise(tmp_path / "p.pdf") == []


# ---------------------------------------------------------------- Wortlaut (PRZ-0010)


def mit_wortlaut(datei: Path, form: gestaltung.Gestaltung = gestaltung.Gestaltung(), interne: bool = True):
    from test_pruefzeugnis import SPEC

    from nachweis import kennungen

    anforderungen = kennungen.lies_anforderungen(SPEC, Path("openspec/specs/t/spec.md"))
    test = matrix.Beleg("utest", "test_alarm", matrix.B_BESTANDEN, SAUBER.commit, "2026-12-14")
    m = matrix.Matrix(
        SAUBER,
        [
            matrix.Zeile("req~alarm", "1", "Alarm", ("Test",), (test,), matrix.ERFUELLT),
            matrix.Zeile("req~hilfe", "1", "Interne Prüfhilfe", ("Messung",), (), matrix.NICHT_GEPRUEFT, intern=True),
        ],
    )
    daten = pruefzeugnis.bericht(m, PROJEKT, [], __version__, anforderungen, interne)
    return daten, [flach(t) for t in seiten(pdf.schreibe(daten, datei, form))]


# [utest~test_wortlaut_in_den_einzelheiten~1->req~PRZ-0010~1]
def test_wortlaut_in_den_einzelheiten(tmp_path):
    _, texte = mit_wortlaut(tmp_path / "p.pdf")
    einzeln = " ".join(texte)
    einzeln = einzeln[einzeln.index("Anforderungen im Einzelnen"):]
    alarm = einzeln[einzeln.index("alarm Rev. 1 Alarm"):einzeln.index("hilfe Rev. 1")]
    for teil in ("Das System speichert den Wert.", "Nachweis: Umsetzung, automatischer Test", "Szenario: S",
                 "WHEN a", "THEN b", "BELEGE"):
        assert teil in alarm, teil
    assert alarm.index("THEN b") < alarm.index("BELEGE") < alarm.index("test_alarm")
    assert pdf.WORTLAUT_FEHLT not in einzeln


# [utest~test_verbot_steht_im_pruefzeugnis_vor_der_aussage~1->req~ABN-0009~4]
def test_verbot_steht_im_pruefzeugnis_vor_der_aussage(tmp_path):
    daten, _ = mit_wortlaut(tmp_path / "p.pdf")
    aussage = "Das System versendet Erklärungen nur nach Freigabe durch einen Menschen."
    daten["anforderungen"][0] |= {"stufe": "MUST", "aussage": aussage}
    text = flach(" ".join(seiten(pdf.schreibe(daten, tmp_path / "verbot.pdf"))))
    assert f"Muss: {aussage}" in text and "Darf nicht" not in text


# [utest~test_noch_nicht_umgestelltes_verbot_im_pruefzeugnis~1->req~KET-0013~1]
def test_noch_nicht_umgestelltes_verbot_im_pruefzeugnis(tmp_path):
    daten, _ = mit_wortlaut(tmp_path / "p.pdf")
    daten["anforderungen"][0]["stufe"] = "MUST NOT"
    daten["anforderungen"][0]["aussage"] = "Das Gerät überträgt Messdaten an Dritte."
    text = flach(" ".join(seiten(pdf.schreibe(daten, tmp_path / "verbot.pdf"))))
    assert "Darf nicht: Das Gerät überträgt Messdaten an Dritte." in text
    assert "Verbindlichkeit MUST NOT" in text


# [utest~test_bezeichnung_verbindlichkeit_im_pruefzeugnis~1->req~ABN-0009~4]
def test_bezeichnung_verbindlichkeit_im_pruefzeugnis(tmp_path):
    _, texte = mit_wortlaut(tmp_path / "p.pdf")
    text = " ".join(texte)
    assert "Verbind- lichkeit" in texte[1] and "Verbindlichkeit MUST" in text and "Muss: Das System speichert den Wert." in text
    assert "Stufe" not in text


# [utest~test_wortlaut_im_bericht~1->req~PRZ-0010~1]
def test_wortlaut_im_bericht(tmp_path):
    daten, _ = mit_wortlaut(tmp_path / "p.pdf")
    alarm = daten["anforderungen"][0]
    assert alarm["aussage"] == "Das System speichert den Wert."
    assert alarm["nachweisarten"] == ["impl", "utest"]
    assert alarm["szenarien"] == [{"name": "S", "schritte": [{"wort": "WHEN", "text": "a"}, {"wort": "THEN", "text": "b"}]}]
    # Die Prüfsumme deckt den Wortlaut ab.
    ohne_pruefsumme = {k: v for k, v in daten.items() if k != "pruefsumme"}
    ohne_pruefsumme["anforderungen"][0]["aussage"] = "Anders."
    assert pruefzeugnis.pruefsumme(ohne_pruefsumme) != daten["pruefsumme"]
    # Im Lauf entsteht der Bericht mit Wortlaut.
    abnahme_im_projekt(tmp_path / "lauf", {})
    lauf = json.loads((tmp_path / "lauf/aus/pruefzeugnis.json").read_text(encoding="utf-8"))
    assert all(a["aussage"] and a["nachweisarten"] and a["szenarien"] for a in lauf["anforderungen"])


# [utest~test_wortlaut_fehlt_im_bericht_der_formatversion_1~1->req~PRZ-0010~1]
def test_wortlaut_fehlt_im_bericht_der_formatversion_1(tmp_path):
    daten = json.loads((WURZEL / "beispiel/nachweis/nachweise/in-02-sensormodul-pruefzeugnis.json").read_text(encoding="utf-8"))
    text = flach(" ".join(seiten(pdf.schreibe(daten, tmp_path / "alt.pdf"))))
    assert text.count(pdf.WORTLAUT_FEHLT) == len(daten["anforderungen"])


# [utest~test_ohne_einzelheiten_kein_wortlaut_in_der_pdf~1->req~PRZ-0010~1]
def test_ohne_einzelheiten_kein_wortlaut_in_der_pdf(tmp_path):
    daten, texte = mit_wortlaut(tmp_path / "p.pdf", gestaltung.Gestaltung(einzelheiten=False))
    assert "Das System speichert den Wert." not in " ".join(texte) and "WHEN" not in " ".join(texte)
    assert daten["anforderungen"][0]["aussage"] == "Das System speichert den Wert."


# ---------------------------------------------------------------- Auszug (PRZ-0011)


# [utest~test_auszug_fuer_den_kunden~1->req~PRZ-0011~1]
def test_auszug_fuer_den_kunden(tmp_path):
    m = beispiel_matrix()
    assert len(m.zeilen) == 5 and sum(z.intern for z in m.zeilen) == 1
    daten = pruefzeugnis.bericht(m, PROJEKT, [], __version__, interne=False)
    texte = [flach(t) for t in seiten(pdf.schreibe(daten, tmp_path / "p.pdf"))]
    assert daten["auszug"] is True and daten["zusammenfassung"]["anzahl"] == 4 and len(daten["anforderungen"]) == 4
    assert "hilfe" not in " ".join(texte) and "Interne Prüfhilfe" not in " ".join(texte)
    assert pruefzeugnis.AUSZUG in texte[0] and "4 Anforderungen" in " ".join(texte)
    assert "1 intern" not in texte[0] and "interne Anforderung" not in texte[0].replace(pruefzeugnis.AUSZUG, "")


# [utest~test_ohne_einstellung_alle_mit_kennzeichnung~1->req~PRZ-0011~1]
def test_ohne_einstellung_alle_mit_kennzeichnung(tmp_path):
    daten, texte = pdf_aus(beispiel_matrix(), [], tmp_path / "p.pdf")
    text = flach(" ".join(texte))
    assert daten["auszug"] is False and daten["zusammenfassung"]["anzahl"] == 5
    assert "hilfe Rev. 1 Interne Prüfhilfe (intern)" in text and pruefzeugnis.AUSZUG not in text


# [utest~test_auszug_nur_im_pruefzeugnis~1->req~PRZ-0011~1]
def test_auszug_nur_im_pruefzeugnis(tmp_path):
    (tmp_path / "nachweis.toml").write_text("[pruefzeugnis]\ninterne = false\n", encoding="utf-8")
    m, _, dateien = abnahme_im_projekt(tmp_path, {})
    namen = {d.name: d for d in dateien}
    assert "hilfe" not in flach(" ".join(seiten(namen["pruefzeugnis.pdf"])))
    for name in ("abnahmeprotokoll.pdf", "nachweismatrix.pdf"):
        assert "hilfe Rev. 1" in flach(" ".join(seiten(namen[name]))), name
    assert "req~hilfe" in namen["nachweismatrix.csv"].read_text(encoding="utf-8-sig")
    # Das Freigabedokument liest die Spezifikation und kennt keine Einstellung dafür.
    datei = generator.freigabe(tmp_path, lambda args: __import__("subprocess").CompletedProcess(args, 0, "", ""),
                               "baseline/1.1", tmp_path / "aus")[0]
    assert "hilfe Rev. 1 Interne Prüfhilfe" in flach(" ".join(seiten(datei)))


# [utest~test_auszug_im_bericht_erkennbar~1->req~PRZ-0011~1]
def test_auszug_im_bericht_erkennbar(tmp_path, capsys):
    from nachweis.__main__ import main

    for interne in (False, True):
        daten = pruefzeugnis.bericht(beispiel_matrix(), PROJEKT, [], __version__, interne=interne)
        datei = pruefzeugnis.schreibe(daten, tmp_path / f"{interne}.json")
        assert main(["sichte", str(datei)]) == 0
        assert (pruefzeugnis.AUSZUG in capsys.readouterr().out) is not interne
