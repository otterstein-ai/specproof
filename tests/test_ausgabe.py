"""Die Nachweismatrix als PDF im Querformat und als CSV."""

import csv
from dataclasses import replace

from pypdf import PdfReader

from hilfen import pdf_seiten, pdf_text
from nachweis import ausgabe, freigaben, generator, matrix
from nachweis.stand import Stand

GUELTIG = [freigaben.Baseline("baseline/1.0", "abc123def456")]


def beispiel(entwurf: bool = False) -> matrix.Matrix:
    stand = Stand("baseline/1.0", "abc123def456", "2026-12-04T18:00:00+01:00", entwurf)
    return matrix.Matrix(
        stand,
        [
            matrix.Zeile(
                "req~alarm", "2", "Alarm über 28 °C", ("Test",),
                (matrix.Beleg("utest", "test_alarm", matrix.B_BESTANDEN, "abc123def456", "2026-12-04"),),
                matrix.ERFUELLT,
            ),
            matrix.Zeile(
                "req~messung", "1", "Genauigkeit <script>", ("Messung",),
                (matrix.Beleg("meas", "mp-01.toml", matrix.B_DURCHGEFALLEN, "v1.1", "2026-12-03", "M. Muster"),),
                matrix.NICHT_ERFUELLT,
            ),
            matrix.Zeile("req~export", "1", "CSV-Export", ("Test",), (), matrix.NICHT_GEPRUEFT),
        ],
    )


def lies_csv(datei):
    with datei.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f, delimiter=";"))


def schreibe(m: matrix.Matrix, tmp_path, name: str = "m.pdf"):
    """Die PDF wie im Lauf: Vorbehalte aus dem Stand, die Baseline gilt als freigegeben."""
    return ausgabe.schreibe_pdf(m, tmp_path / name, vorbehalte=generator.vorbehalte(m.stand, GUELTIG))


# [utest~test_pdf_und_csv_mit_denselben_zeilen~1->req~MAT-0006~8]
def test_pdf_und_csv_mit_denselben_zeilen(tmp_path):
    m = beispiel()
    datei = schreibe(m, tmp_path)
    ausgabe.schreibe_csv(m, tmp_path / "m.csv")
    zeilen = lies_csv(tmp_path / "m.csv")
    assert zeilen[0] == ausgabe.SPALTEN
    assert [z[0] for z in zeilen[1:]] == ["req~alarm", "req~messung", "req~export"]
    assert zeilen[1] == [
        "req~alarm", "2", "Alarm über 28 °C", "Test", "Test: test_alarm – bestanden", "abc123def456", "2026-12-04", "erfüllt",
        "MUST", "", "", "", "", "",
    ]
    t = pdf_text(datei)
    stellen = [t.index(k) for k in ("alarm Rev. 2", "messung Rev. 1", "export Rev. 1")]
    assert stellen == sorted(stellen)
    assert "Messung: mp-01.toml – nicht bestanden (M. Muster)" in t
    assert "Genauigkeit <script>" in t  # Klartext, kein Markup
    assert PdfReader(str(datei)).pages[0].mediabox.width > PdfReader(str(datei)).pages[0].mediabox.height  # quer


# [utest~test_kennung_in_einer_spalte~1->req~MAT-0006~8]
def test_kennung_in_einer_spalte(tmp_path):
    m = mit_bereich()
    t = pdf_text(schreibe(m, tmp_path))
    assert "SAF-0001 Rev. 2 Alarm" in t and "req~" not in t
    ausgabe.schreibe_csv(m, tmp_path / "m.csv")
    kopf, *zeilen = lies_csv(tmp_path / "m.csv")
    assert kopf[:2] == ["Kennung", "Revision"] and zeilen[1][:2] == ["req~SAF-0001", "2"]


# [utest~test_csv_oeffnet_in_excel~1->req~MAT-0006~8]
def test_csv_oeffnet_in_excel(tmp_path):
    ausgabe.schreibe_csv(beispiel(), tmp_path / "m.csv")
    roh = (tmp_path / "m.csv").read_bytes()
    assert roh.startswith(b"\xef\xbb\xbf"), "BOM, damit Excel UTF-8 erkennt"
    assert b";" in roh.splitlines()[0]


# [utest~test_zusammenfassung_oben~1->req~MAT-0006~8]
def test_zusammenfassung_oben(tmp_path):
    t = pdf_text(schreibe(beispiel(), tmp_path))
    summe = t[t.index("3 Anforderungen je Ergebnis"):t.index("Anforderungen Kennung")].replace(" ", "")
    for teil in ("1 erfüllt", "1 nicht erfüllt", "1 nicht geprüft", "0 begründet nicht umgesetzt", "0 optional"):
        assert teil.replace(" ", "") in summe  # Kacheln: Zahl über Symbol und Wort


# [utest~test_kopf_nennt_stand_ohne_entwurf~1->req~MAT-0005~3]
def test_kopf_nennt_stand_ohne_entwurf(tmp_path):
    datei = schreibe(beispiel(), tmp_path)
    erste = pdf_seiten(datei)[0]
    assert "Baseline baseline/1.0" in erste and "Commit abc123def456" in erste and "04.12.2026, 18:00 Uhr" in erste
    assert ausgabe.ENTWURF not in pdf_text(datei) and "ENTWURF" not in pdf_text(datei)


# [utest~test_kopf_nennt_den_tag_neben_dem_commit~1->req~MAT-0005~3]
def test_kopf_nennt_den_tag_neben_dem_commit(tmp_path):
    m = beispiel()
    erste = pdf_seiten(schreibe(replace(m, stand=replace(m.stand, tags=("v1.0.0",))), tmp_path))[0]
    assert "v1.0.0 Commit abc123def456" in erste
    # Gegenprobe: ohne Tag nur der Commit.
    erste = pdf_seiten(schreibe(m, tmp_path, "ohne.pdf"))[0]
    assert "v1.0.0" not in erste and "Commit abc123def456" in erste and "ohne Tag" in erste


# [utest~test_entwurf_ist_sichtbar_vermerkt~1->req~MAT-0005~3]
def test_entwurf_ist_sichtbar_vermerkt(tmp_path):
    seiten = pdf_seiten(schreibe(beispiel(entwurf=True), tmp_path))
    assert ausgabe.ENTWURF in seiten[0]
    assert seiten[0].index(ausgabe.ENTWURF) < seiten[0].index("Anforderungen Kennung")
    assert all("ENTWURF" in s for s in seiten)


# [utest~test_matrix_nennt_ursache_des_entwurfs~1->req~ABN-0007~1]
def test_matrix_nennt_ursache_des_entwurfs(tmp_path):
    m = beispiel()
    m.stand = Stand("baseline/1.0", "abc123def456", "2026-12-04T18:00:00+01:00", True, ("__pycache__/",))
    erste = pdf_seiten(schreibe(m, tmp_path))[0]
    assert ausgabe.ENTWURF in erste and "__pycache__/" in erste


# ---------------------------------------------------------------- Stufen und Verlauf (1.1.0)

SPALTEN_1_0 = ["Kennung", "Revision", "Titel", "Methode", "Beleg", "Geprüfte Version", "Datum", "Ergebnis"]


def mit_stufen() -> matrix.Matrix:
    m = beispiel()
    m.zeilen += [
        matrix.Zeile(
            "req~iphone", "1", "Läuft auf dem iPhone 11", ("Test",),
            (matrix.Beleg("anal", "an-01.toml", matrix.B_UNUMSETZBAR, "v1", "2026-12-05", "M. Muster", "Funktion X fehlt"),),
            matrix.BEGRUENDET, stufe="SHOULD",
        ),
        matrix.Zeile("req~fahrenheit", "1", "Fahrenheit", ("Test",), (), matrix.OPTIONAL, stufe="MAY"),
        matrix.Zeile(
            "req~genau", "1", "Genauigkeit", ("Messung",),
            (matrix.Beleg("meas", "mp-02.toml", matrix.B_BESTANDEN, "v1.2", "2026-03-15", "M. Muster"),),
            matrix.ERFUELLT,
            verlauf=(matrix.Beleg("meas", "mp-01.toml", matrix.B_DURCHGEFALLEN, "v1.1", "2026-03-01", "M. Muster"),),
        ),
    ]
    return m


# [utest~test_bisherige_spalten_bleiben_vorn~1->req~MAT-0006~8]
def test_bisherige_spalten_bleiben_vorn(tmp_path):
    ausgabe.schreibe_csv(mit_stufen(), tmp_path / "m.csv")
    kopf, *zeilen = lies_csv(tmp_path / "m.csv")
    assert kopf[:8] == SPALTEN_1_0 and kopf[8:10] == ["Verbindlichkeit", "Verlauf"] and kopf[10:12] == ["Mutation", "Bereich"]
    assert kopf[12:] == ["Kundenkennung", "Teil von"]
    nach_kennung = {z[0]: z for z in zeilen}
    assert nach_kennung["req~iphone"][7:9] == ["begründet nicht umgesetzt", "SHOULD"]
    assert "Funktion X fehlt" in nach_kennung["req~iphone"][4]
    assert nach_kennung["req~genau"][9] == "Messung: mp-01.toml vom 2026-03-01 – nicht bestanden"


# [utest~test_zeile_hoeher_als_eine_seite~1->req~MAT-0006~8]
def test_zeile_hoeher_als_eine_seite(tmp_path):
    # Fünf nicht erkannte Mutanten mit langer Beschreibung in der schmalen Spalte Mutation und viele Belege: Die
    # Zeile ist höher als eine Querformatseite. Sie wird über die Seiten geteilt, statt den Satz abzubrechen.
    belege = tuple(
        matrix.Beleg("utest", f"test_fall_{i:02}", matrix.B_BESTANDEN, "abc123def456", "2026-12-04")
        for i in range(30)
    )
    beschreibung = "ausgabe = schreibe(matrix, ordner, konfiguration, gruende, gestaltung) → " * 2
    mutanten = " | ".join(
        ["11 von 125 erkannt (gesamte Testsuite, 15.12.2026)"]
        + [f"nicht erkannt: src/nachweis/generator.py:{200 + z} {beschreibung[:120]} – überlebt" for z in range(5)]
        + ["… und 109 weitere nicht erkannt, vollständig in nachweise/mutation.json"]
    )
    m = beispiel()
    m.zeilen = [replace(m.zeilen[0], belege=belege, mutation=mutanten), *m.zeilen[1:]]
    seiten = pdf_seiten(schreibe(m, tmp_path))
    zusammen = " ".join(seiten).replace(" ", "")
    # Der Seitenwechsel kann in den Pfad fallen („src/nach“ | „weis/generator.py:202“); Datei und Zeile bleiben
    # auf einer Zeile.
    for z in range(5):
        assert f"generator.py:{200 + z}" in zusammen
    assert "test_fall_29" in zusammen and "109weiterenichterkannt" in zusammen
    # Die Zeile steht auf mehr als einer Seite, jede mit dem Tabellenkopf.
    mit_zeile = [s for s in seiten if "test_fall" in s.replace(" ", "")]
    assert len(mit_zeile) > 1
    assert all("Kennung Titel Methode Beleg" in s for s in mit_zeile)


# [utest~test_zeile_knapp_hoeher_als_eine_seite~1->req~MAT-0006~8]
def test_zeile_knapp_hoeher_als_eine_seite(tmp_path):
    # Eine Zeile, die mit dem Tabellenkopf nur wenig höher ist als eine leere Seite: Ein Rest unter
    # ZEILE_TEILEN_AB darf den Satz nicht abbrechen. Gefunden an der Matrix von nachweis selbst (1.6.0).
    from nachweis import satz

    def zeilenhoehe(anzahl: int) -> float:
        tabelle = satz.tabelle([["Kopf"], [satz.untereinander([f"Zeile {i}" for i in range(anzahl)])]], [None],
                               breite=satz.BREITE_QUER)
        tabelle.wrap(satz.BREITE_QUER, satz.SATZSPIEGEL_QUER)
        return sum(tabelle._rowHeights)

    knapp = [n for n in range(20, 80) if satz.SATZSPIEGEL_QUER < zeilenhoehe(n) < satz.SATZSPIEGEL_QUER + satz.ZEILE_TEILEN_AB]
    assert knapp, "kein Fall im Bereich knapp über einer Seite"
    for n in knapp:
        tabelle = satz.tabelle([satz.spalten("Kennung"), [satz.untereinander([f"Zeile {i}" for i in range(n)])]], [None],
                               breite=satz.BREITE_QUER)
        datei = tmp_path / f"knapp-{n}.pdf"
        kopf = satz.Kopf("Nachweismatrix", "", "", "", "baseline/1.0", "abc123def456", (), "2026-12-04T18:00:00+01:00",
                         "nachweis", False)
        satz.setze(datei, kopf, ausgabe.Gestaltung(), [tabelle], satz.QUER)
        text = pdf_text(datei)
        assert f"Zeile {n - 1}" in text and text.count("Kennung") == 2, n  # auf zwei Seiten, jede mit Kopf


# [utest~test_zusammenfassung_mit_allen_fuenf_ergebnissen~1->req~MAT-0006~8]
def test_zusammenfassung_mit_allen_fuenf_ergebnissen(tmp_path):
    t = pdf_text(schreibe(mit_stufen(), tmp_path))
    summe = t[t.index("6 Anforderungen je Ergebnis"):t.index("Anforderungen Kennung")].replace(" ", "")
    for teil in ("2 erfüllt", "1 nicht erfüllt", "1 nicht geprüft", "1 begründet nicht umgesetzt", "1 optional"):
        assert teil.replace(" ", "") in summe
    assert "Messung: mp-01.toml vom 2026-03-01 – nicht bestanden" in t


# [utest~test_lange_zeilen_brechen_um~1->req~MAT-0006~8]
def test_lange_zeilen_brechen_um(tmp_path):
    belege = tuple(
        matrix.Beleg("utest", f"test_sehr_langer_name_fuer_einen_einzelnen_testfall_{i:02}", matrix.B_BESTANDEN,
                     "abc123def456", "2026-12-04")
        for i in range(12)
    )
    mutanten = " | ".join(
        ["7 von 12 erkannt (gesamte Testsuite, 14.12.2026)"]
        + [f"nicht erkannt: src/temperaturlogger.py:{z} – Vergleich umgekehrt (kein Test prüft die Grenze)" for z in range(5)]
    )
    m = beispiel()
    m.zeilen = [
        replace(m.zeilen[0], belege=belege, mutation=mutanten),
        *[matrix.Zeile(f"req~f{i:02}", "1", f"Füllzeile {i}", ("Test",), belege, matrix.ERFUELLT) for i in range(12)],
    ]
    seiten = pdf_seiten(schreibe(m, tmp_path))
    t = " ".join(seiten)
    # Nichts abgeschnitten: jeder Testname und jede nicht erkannte Stelle steht ganz im Text (Umbrüche entfernt).
    zusammen = t.replace(" ", "")
    for b in belege:
        assert b.bezeichnung in zusammen
    for z in range(5):
        assert f"src/temperaturlogger.py:{z}" in zusammen
    tabellenseiten = [s for s in seiten if "Füllzeile" in s]
    assert len(tabellenseiten) > 1
    assert all("Kennung Titel Methode Beleg" in s for s in tabellenseiten)


# ---------------------------------------------------------------- Bereich (1.5.0)


def mit_bereich() -> matrix.Matrix:
    m = beispiel()
    m.zeilen = [
        matrix.Zeile(
            f"req~{kurz}-0001", revision, titel, ("Test",), (), matrix.NICHT_GEPRUEFT, bereich=bereich, gruppe=bereich,
            gruppe_kuerzel=kurz, platz=platz,
        )
        for platz, (kurz, revision, titel, bereich) in enumerate([
            ("SEC", "1", "Anmeldung", "Security"), ("SAF", "2", "Alarm", "Safety"),
        ])
    ]
    return m


# [utest~test_bereich_in_der_csv_und_als_ueberschrift~1->req~MAT-0006~8]
def test_bereich_in_der_csv_und_als_ueberschrift(tmp_path):
    datei = schreibe(mit_bereich(), tmp_path)
    ausgabe.schreibe_csv(mit_bereich(), tmp_path / "m.csv")
    kopf, *zeilen = lies_csv(tmp_path / "m.csv")
    b = ausgabe.BEREICH
    assert kopf[b] == "Bereich" and [(z[0], z[b]) for z in zeilen] == [("req~SEC-0001", "Security"), ("req~SAF-0001", "Safety")]
    t = pdf_text(datei)
    assert "Bereich" not in t  # keine Spalte, und bei eigener Gruppe auch keine Angabe unter dem Titel
    stellen = [t.index(x) for x in ("SEC Security", "SEC-0001 Rev. 1", "SAF Safety", "SAF-0001 Rev. 2")]
    assert stellen == sorted(stellen) and t.count("Security") == t.count("Safety") == 1


# [utest~test_ohne_legende_keine_spalte_bereich_in_der_pdf~1->req~MAT-0006~8]
def test_ohne_legende_keine_spalte_bereich_in_der_pdf(tmp_path):
    datei = schreibe(beispiel(), tmp_path)
    ausgabe.schreibe_csv(beispiel(), tmp_path / "m.csv")
    kopf, *zeilen = lies_csv(tmp_path / "m.csv")
    b = ausgabe.BEREICH
    assert kopf[b] == "Bereich" and all(z[b] == "" for z in zeilen)
    assert "Bereich" not in pdf_text(datei)


# [utest~test_kundenkennung_in_csv_und_pdf~1->req~MAT-0006~8]
def test_kundenkennung_in_csv_und_pdf(tmp_path):
    m = mit_bereich()
    m.zeilen[1] = replace(m.zeilen[1], kundenkennungen=("LH-017", "LH-018"))
    ausgabe.schreibe_csv(m, tmp_path / "m.csv")
    kopf, *zeilen = lies_csv(tmp_path / "m.csv")
    k = ausgabe.KUNDENKENNUNG
    assert kopf[k] == "Kundenkennung" and k == ausgabe.BEREICH + 1
    assert [(z[0], z[k]) for z in zeilen] == [("req~SEC-0001", ""), ("req~SAF-0001", "LH-017, LH-018")]
    t = pdf_text(schreibe(m, tmp_path))
    assert "Mutation Kunden" in t  # letzte Spalte
    assert t.rstrip().split("Dieselben Zeilen")[0].rstrip().endswith("LH-017, LH-018")


# [utest~test_ohne_kundenkennungen_keine_spalte_in_der_pdf~1->req~MAT-0006~8]
def test_ohne_kundenkennungen_keine_spalte_in_der_pdf(tmp_path):
    m = mit_bereich()
    ausgabe.schreibe_csv(m, tmp_path / "m.csv")
    kopf, *zeilen = lies_csv(tmp_path / "m.csv")
    assert kopf[ausgabe.KUNDENKENNUNG] == "Kundenkennung" and all(z[ausgabe.KUNDENKENNUNG] == "" for z in zeilen)
    assert "Kunden" not in pdf_text(schreibe(m, tmp_path))
