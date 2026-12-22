"""Gliederung der Nachweismatrix in der PDF: Gruppen und Reihenfolge des Freigabedokuments, je Gruppe eine Überschrift."""

import csv
import re
from dataclasses import replace
from pathlib import Path

import pytest

from hilfen import anforderung_neu, pdf_seiten, pdf_text, spec_md
from nachweis import ausgabe, dokumente, generator, kennungen, matrix, pruefung
from nachweis.dokumente import Projekt
from nachweis.stand import Stand

SAUBER = Stand("baseline/1.0", "abc123def456", "2026-12-22T18:00:00+01:00", False)
LEGENDE = '[kuerzel]\nFNC = "Funktion"\nSAF = "Safety"\n'
FERTIG, OFFEN = matrix.ERFUELLT, matrix.NICHT_GEPRUEFT


def lies(*bloecke: str, faehigkeit: str = "logger") -> list[kennungen.Anforderung]:
    return kennungen.lies_anforderungen(spec_md(*bloecke), Path(f"openspec/specs/{faehigkeit}/spec.md"))


def gegliedert(tmp_path: Path, anforderungen, toml: str = "", ergebnisse: tuple[str, ...] = ()) -> matrix.Matrix:
    """Matrix zu diesen Anforderungen, gegliedert wie im Lauf; ``ergebnisse`` in ihrer Reihenfolge, sonst offen."""
    (tmp_path / "nachweis.toml").write_text(toml, encoding="utf-8")
    konfig = pruefung.lies_konfiguration(tmp_path)
    m = matrix.Matrix(SAUBER, [
        matrix.Zeile(
            *a.kennungen[0].rsplit("~", 1), a.titel, ("Test",), (), ergebnisse[i] if ergebnisse else OFFEN,
            teil_von=a.teil_von or "",
        )
        for i, a in enumerate(anforderungen)
    ])
    return generator._mit_gliederung(generator._mit_bereich(m, konfig), anforderungen, konfig)


def tabelle(m: matrix.Matrix, tmp_path: Path) -> str:
    """Der Text der Tabelle in der PDF, ohne erste Seite und Fußnote."""
    t = pdf_text(ausgabe.schreibe_pdf(m, tmp_path / "m.pdf"))
    return t[t.index("Anforderungen Kennung"):t.index("Dieselben Zeilen")]


def reihenfolge(text: str, *teile: str) -> bool:
    stellen = [text.index(x) for x in teile]
    return stellen == sorted(stellen)


# [utest~test_ueberschrift_je_bereich~1->req~MAT-0015~1]
def test_ueberschrift_je_bereich(tmp_path):
    anforderungen = lies(*[anforderung_neu(f"req~FNC-000{i}~1", f"Titel {i}") for i in (1, 2, 3)])
    # Abgeschlossen ist auch eine nicht umgesetzte optionale Anforderung, wie im Prüfzeugnis.
    t = tabelle(gegliedert(tmp_path, anforderungen, LEGENDE, (FERTIG, OFFEN, matrix.OPTIONAL)), tmp_path)
    assert "FNC Funktion 2 von 3 abgeschlossen FNC-0001 Rev. 1" in t and t.count("Funktion") == 1


# [utest~test_gemischte_reihenfolge~1->req~MAT-0015~1, req~MAT-0006~8]
def test_gemischte_reihenfolge(tmp_path):
    kurz = ("FNC-0001", "SAF-0001", "FNC-0002")
    m = gegliedert(tmp_path, lies(*[anforderung_neu(f"req~{k}~1", k) for k in kurz]), LEGENDE)
    t = tabelle(m, tmp_path)
    assert reihenfolge(t, "FNC Funktion", "FNC-0001 Rev. 1", "FNC-0002 Rev. 1", "SAF Safety", "SAF-0001 Rev. 1")
    assert t.count("abgeschlossen") == 2
    ausgabe.schreibe_csv(m, tmp_path / "m.csv")
    with (tmp_path / "m.csv").open(encoding="utf-8-sig", newline="") as f:
        zeilen = list(csv.reader(f, delimiter=";"))[1:]
    assert [z[0] for z in zeilen] == [f"req~{k}" for k in kurz]
    assert [z[ausgabe.BEREICH] for z in zeilen] == ["Funktion", "Safety", "Funktion"]


# [utest~test_ohne_legende_nach_faehigkeit~1->req~MAT-0015~1]
def test_ohne_legende_nach_faehigkeit(tmp_path):
    messen = lies(anforderung_neu("req~FNC-0001~1", "A"), faehigkeit="messen")
    t = tabelle(gegliedert(tmp_path, messen + lies(anforderung_neu("req~SAF-0001~1", "B"), faehigkeit="warnen")), tmp_path)
    assert "messen 0 von 1 abgeschlossen FNC-0001 Rev. 1" in t and "warnen 0 von 1 abgeschlossen SAF-0001 Rev. 1" in t
    # Auch eine einzige Gruppe hat ihre Überschrift.
    assert "messen 0 von 1 abgeschlossen" in tabelle(gegliedert(tmp_path, messen), tmp_path)


# [utest~test_teil_aus_einem_anderen_bereich~1->req~MAT-0015~1]
def test_teil_aus_einem_anderen_bereich(tmp_path):
    anforderungen = lies(
        anforderung_neu("req~SAF-0001~1", "Eigener"),
        anforderung_neu("req~FNC-0010~1", "Ober", needs="req"),
        anforderung_neu("req~FNC-0011~1", "Nah", teil_von="req~FNC-0010~1"),
        anforderung_neu("req~SAF-0005~1", "Fern", teil_von="req~FNC-0010~1"),
    )
    t = tabelle(gegliedert(tmp_path, anforderungen, LEGENDE), tmp_path)
    assert reihenfolge(t, "SAF Safety", "SAF-0001", "FNC Funktion", "1 FNC-0010", "1.1 FNC-0011", "1.2 SAF-0005")
    assert "0 von 3 abgeschlossen" in t
    assert "Fern Bereich Safety" in t and t.count("Bereich") == 1  # nur der Teil in fremder Gruppe nennt ihn


# [utest~test_gruppen_und_nummern_wie_im_freigabedokument~1->req~MAT-0015~1]
@pytest.mark.parametrize("toml, bereiche", [(LEGENDE, {"FNC": "Funktion", "SAF": "Safety"}), ("", None)])
def test_gruppen_und_nummern_wie_im_freigabedokument(tmp_path, toml, bereiche):
    anforderungen = lies(
        anforderung_neu("req~SAF-0001~1", "A"), anforderung_neu("req~FNC-0010~1", "B", needs="req"),
        anforderung_neu("req~ohne~1", "C"), anforderung_neu("req~SAF-0005~1", "D", teil_von="req~FNC-0010~1"),
        anforderung_neu("req~FNC-0001~1", "E"),
    )
    freigabe = pdf_text(dokumente.schreibe_freigabe(
        anforderungen, SAUBER, "baseline/1.0", Projekt(), tmp_path / "f.pdf", bereiche=bereiche,
    ))
    muster = r"(?:FNC Funktion|SAF Safety|Ohne Bereich|logger)(?= \d (?:Anforderung|von \d))|[\d.]+ (?:FNC-\d+|SAF-\d+|ohne)(?= Rev\. 1)"
    gefunden = re.findall(muster, tabelle(gegliedert(tmp_path, anforderungen, toml), tmp_path))
    assert gefunden == re.findall(muster, freigabe) and len(gefunden) == 5 + (3 if bereiche else 1)


# ---------------------------------------------------------------- Seitenwechsel


def viele_belege(anzahl: int) -> tuple[matrix.Beleg, ...]:
    return tuple(matrix.Beleg("utest", f"fall_{i:03}", matrix.B_BESTANDEN, "abc123def456", "2026-12-22") for i in range(anzahl))


def je_gruppe_eine_zeile(gruppen: int, hoch: int, anzahl: int) -> matrix.Matrix:
    """Gruppen mit je einer Zeile; die mit der Nummer ``hoch`` hat so viele Belege."""
    return matrix.Matrix(SAUBER, [
        matrix.Zeile(
            f"req~K{i:02}", "1", "T", ("Test",), viele_belege(anzahl) if i == hoch else (), FERTIG, gruppe=f"Gruppe{i:02}", platz=i,
        )
        for i in range(gruppen)
    ])


def ohne_zeile(seiten: list[str]) -> list[str]:
    """Überschriften, deren erste Zeile nicht auf derselben Seite beginnt."""
    return [g for s in seiten for g in re.findall(r"Gruppe(\d\d)", s) if f"K{g} Rev. 1" not in s]


# [utest~test_zeile_unter_der_ueberschrift_hoeher_als_eine_seite~1->req~MAT-0015~1]
@pytest.mark.parametrize("gruppen, hoch", [(1, 0), (3, 1), (5, 4), (6, 4)])
def test_zeile_unter_der_ueberschrift_hoeher_als_eine_seite(tmp_path, gruppen, hoch):
    """Um die Grenze einer Seite in Einerschritten, dazu weit darunter und darüber: Dicht an der Grenze bleibt ein sehr
    kurzer Rest, und je nach Höhe passt die Zeile allein auf eine Seite, mit ihrer Überschrift aber nicht. Mit vier
    Gruppen davor ist auf der ersten Seite kein Platz mehr, und die Zeile beginnt auf der nächsten."""
    geteilt = set()
    for anzahl in (1, 30, *range(50, 64), 150):
        seiten = pdf_seiten(ausgabe.schreibe_pdf(je_gruppe_eine_zeile(gruppen, hoch, anzahl), tmp_path / "m.pdf"))
        zusammen = " ".join(seiten)
        assert re.findall(r"fall_(\d{3})", zusammen) == [f"{i:03}" for i in range(anzahl)], anzahl
        assert ohne_zeile(seiten) == [], anzahl
        beginn = next(s for s in seiten if "fall_000" in s)
        assert f"Gruppe{hoch:02}" in beginn, anzahl
        if anzahl >= 55:  # ab hier passt die Zeile mit ihrer Überschrift auf keine Seite
            assert (beginn is seiten[0]) == (hoch != 4), anzahl
        geteilt.add(sum("fall_" in s for s in seiten))
    assert {1, 2} < geteilt  # die Höhen treffen beides: Zeile auf einer Seite und Zeile über mehrere


# [utest~test_spaetere_gruppen_bleiben_zusammen~1->req~MAT-0015~1]
def test_spaetere_gruppen_bleiben_zusammen(tmp_path):
    """Nach einer geteilten Zeile bleibt auch im Rest der Tabelle keine Überschrift allein am Seitenende. Die Höhe der
    ersten Zeile verschiebt die folgenden Gruppen, sodass ihre Überschriften auf jede Stelle der Seite fallen."""
    for anzahl in range(70, 78):
        seiten = pdf_seiten(ausgabe.schreibe_pdf(je_gruppe_eine_zeile(45, 0, anzahl), tmp_path / "m.pdf"))
        assert len(seiten) > 4 and ohne_zeile(seiten) == [], anzahl


# [utest~test_hohe_zeile_beginnt_auf_der_ersten_seite~1->req~MAT-0015~1]
def test_hohe_zeile_beginnt_auf_der_ersten_seite(tmp_path):
    """Eine Zeile, die ohnehin geteilt wird, beginnt dort, wo Platz ist, statt die erste Seite leer zu lassen."""
    erste = pdf_seiten(ausgabe.schreibe_pdf(je_gruppe_eine_zeile(1, 0, 90), tmp_path / "m.pdf"))[0]
    assert "Gruppe00" in erste and "fall_000" in erste
    m = je_gruppe_eine_zeile(1, 0, 0)
    m.zeilen = [replace(m.zeilen[0], gruppe="")]
    assert "abgeschlossen" not in pdf_text(ausgabe.schreibe_pdf(m, tmp_path / "ohne.pdf"))  # ohne Gruppe keine Überschrift
