"""Klärungsliste (ab 1.8.0): Tabelle lesen, Einträge, Bezüge, Beteiligte und Fristen prüfen, Übersicht und PDF,
Teile in Freigabedokument und Abnahmeprotokoll."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from hilfen import anforderung_neu, spec_md
from nachweis import klaerungen, pruefung
from test_pruefung import aspec, falsches_oft

KOPF = "| Nr | Art | Punkt | Bezug | Zuständig | Frist | Status | Antwort |\n|---|---|---|---|---|---|---|---|\n"
HEUTE = dt.date(2027, 1, 20)
LISTE = (
    "# Klärungen\n\nOffene Fragen an den Auftraggeber.\n\n" + KOPF
    + "| K-001 | Frage | Ab welcher Temperatur soll der Alarm auslösen? | SAF-0001 | Muster GmbH | baseline/1.0 | offen | |\n"
    + "| K-002 | Annahme | Eine Anzeige genügt. | | Muster GmbH | 2027-03-01 | geklärt | bestätigt per Mail vom 10.01.2027 |\n"
    + "\nText nach der Tabelle.\n"
)


def projekt(tmp_path: Path, liste: str | bytes | None = LISTE, abschnitt: str = 'datei = "docs/klaerungen.md"\n',
            kundendokument: bool = False) -> Path:
    """Projekt mit SAF-0001 und FNC-0001, Abschnitt [klaerungen] und – wenn ``liste`` – der Klärungsliste."""
    (tmp_path / "openspec/specs/logger").mkdir(parents=True, exist_ok=True)
    (tmp_path / "openspec/specs/logger/spec.md").write_text(spec_md(
        anforderung_neu("req~SAF-0001~1", "Alarm bei Übertemperatur", kundenkennung="LH-017" if kundendokument else ()),
        anforderung_neu("req~FNC-0001~1", "Messgenauigkeit"),
        name="logger",
    ), encoding="utf-8")
    toml = '[kuerzel]\nSAF = "Safety"\nFNC = "Funktion"\n'
    if kundendokument:
        toml += '\n[kundendokument]\nname = "Lastenheft"\nliste = "kunde/lastenheft.csv"\n'
        (tmp_path / "kunde").mkdir(exist_ok=True)
        (tmp_path / "kunde/lastenheft.csv").write_text("Kennung;Titel;Entfällt\nLH-017;Alarm;\n", encoding="utf-8")
    if abschnitt is not None:
        toml += "\n[klaerungen]\n" + abschnitt
    (tmp_path / "nachweis.toml").write_text(toml, encoding="utf-8")
    if liste is not None:
        (tmp_path / "docs").mkdir(exist_ok=True)
        roh = liste if isinstance(liste, bytes) else liste.encode("utf-8")
        (tmp_path / "docs/klaerungen.md").write_bytes(roh)
    return tmp_path


def pruefe(wurzel: Path, heute: dt.date = HEUTE) -> pruefung.Ergebnis:
    oft = falsches_oft(aspec(("SAF-0001", "1"), ("FNC-0001", "1")), "ok - 2 total", 0)
    return pruefung.pruefe_projekt(wurzel, oft, heute=heute)


def zur_liste(ergebnis: pruefung.Ergebnis) -> list[str]:
    return [b for b in ergebnis.befunde if "klaerungen" in b]


def mit_zeilen(*zeilen: str) -> str:
    return KOPF + "".join(z + "\n" for z in zeilen)


def lies(text: str) -> klaerungen.Liste:
    liste, befunde = klaerungen.lies_text(text, Path("docs/klaerungen.md"))
    assert befunde == []
    return liste


# ---------------------------------------------------------------- KLA-0001: Tabelle lesen


# [utest~test_klaerungsliste_lesen~1->req~KLA-0001~1]
def test_klaerungsliste_lesen(tmp_path):
    wurzel = projekt(tmp_path)
    konfig = pruefung.lies_konfiguration(wurzel)
    liste, befunde = klaerungen.lies(konfig.klaerungen, wurzel, wurzel / "nachweis.toml")
    assert befunde == []
    k1, k2 = liste.punkte
    assert (k1.nr, k1.art, k1.bezug, k1.zustaendig, k1.frist.baseline, k1.status, k1.zeile) == (
        "K-001", "Frage", ("SAF-0001",), "Muster GmbH", "baseline/1.0", "offen", 7,
    )
    assert k1.punkt == "Ab welcher Temperatur soll der Alarm auslösen?"
    assert (k2.nr, k2.status, k2.frist.datum, k2.antwort) == (
        "K-002", "geklärt", dt.date(2027, 3, 1), "bestätigt per Mail vom 10.01.2027",
    )


# [utest~test_andere_reihenfolge_und_weitere_spalten~1->req~KLA-0001~1]
def test_andere_reihenfolge_und_weitere_spalten():
    liste = lies(
        "| Status | Quelle | Zuständig | Punkt | Art | Nr |\n|:---|---|---:|---|---|---|\n"
        "| offen | Lastenheft S. 4 | Muster GmbH | Zeichnung liefern | Zulieferung | K-003 |\n"
    )
    (p,) = liste.punkte
    assert (p.nr, p.art, p.punkt, p.zustaendig, p.status, p.bezug, p.antwort) == (
        "K-003", "Zulieferung", "Zeichnung liefern", "Muster GmbH", "offen", (), "",
    )


# [utest~test_senkrechter_strich_im_text~1->req~KLA-0001~1]
def test_senkrechter_strich_im_text():
    (p,) = lies(mit_zeilen(r"| K-001 | Frage | Spannung 12 V \| 24 V | | Muster GmbH | | offen | |")).punkte
    assert p.punkt == "Spannung 12 V | 24 V"


# [utest~test_ohne_abschnitt_keine_klaerungsliste~1->req~KLA-0001~1]
def test_ohne_abschnitt_keine_klaerungsliste(tmp_path):
    wurzel = projekt(tmp_path, liste="kaputt", abschnitt=None)
    assert pruefung.lies_konfiguration(wurzel).klaerungen is None
    ergebnis = pruefe(wurzel)
    assert ergebnis.ok and not any("Klärung" in h for h in ergebnis.hinweise)


def test_erste_tabelle_mit_allen_pflichtspalten_zaehlt():
    text = "| Begriff | Bedeutung |\n|---|---|\n| K | Klärung |\n\n" + mit_zeilen("| K-001 | Frage | Wer nimmt ab? | | Muster GmbH | | offen | |")
    assert [p.nr for p in lies(text).punkte] == ["K-001"]


# ---------------------------------------------------------------- KLA-0002: Prüfung der Einträge


# [utest~test_doppelte_nummer~1->req~KLA-0002~1]
def test_doppelte_nummer(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen(
        "| K-004 | Frage | Erste | | Muster GmbH | | offen | |",
        "| K-004 | Frage | Zweite | | Muster GmbH | | offen | |",
    )))
    (befund,) = zur_liste(ergebnis)
    assert "docs/klaerungen.md:4:" in befund and "K-004" in befund and "zuerst in Zeile 3" in befund
    assert not ergebnis.ok


# [utest~test_unbekannter_status~1->req~KLA-0002~1]
def test_unbekannter_status(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer nimmt ab? | | Muster GmbH | | erledigt | x |")))
    (befund,) = zur_liste(ergebnis)
    assert "„erledigt“" in befund and "offen, geklärt, entfällt" in befund and not ergebnis.ok


# [utest~test_geklaert_ohne_antwort~1->req~KLA-0002~1]
def test_geklaert_ohne_antwort(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen(
        "| K-001 | Frage | Wer nimmt ab? | | Muster GmbH | | geklärt | |",
        "| K-002 | Frage | Wann? | | Muster GmbH | | entfällt | |",
    )))
    gemeldet = zur_liste(ergebnis)
    assert len(gemeldet) == 2 and "docs/klaerungen.md:3:" in gemeldet[0] and "ohne Antwort" in gemeldet[0]
    assert "docs/klaerungen.md:4:" in gemeldet[1] and not ergebnis.ok


# [utest~test_fehlende_pflichtspalte~1->req~KLA-0002~1]
def test_fehlende_pflichtspalte(tmp_path):
    text = "| Nr | Art | Punkt | Status |\n|---|---|---|---|\n| K-001 | Frage | Wer? | offen |\n"
    ergebnis = pruefe(projekt(tmp_path, text))
    (befund,) = zur_liste(ergebnis)
    assert "Spalte „Zuständig“" in befund and not ergebnis.ok


# [utest~test_fehlerhafte_eintraege~1->req~KLA-0002~1]
@pytest.mark.parametrize("zeile, teil", [
    ("| | Frage | Wer? | | Muster GmbH | | offen | |", "leere Nummer"),
    ("| K-001 | Bitte | Wer? | | Muster GmbH | | offen | |", "Art „Bitte“ unbekannt – erlaubt sind Frage, Annahme, Widerspruch, Zulieferung"),
    ("| K-001 | | Wer? | | Muster GmbH | | offen | |", "leere Art"),
    ("| K-001 | Frage | | | Muster GmbH | | offen | |", "leerer Punkt"),
    ("| K-001 | Frage | Wer? | | | | offen | |", "kein Zuständiger"),
    ("| K-001 | Frage | Wer? | | Muster GmbH | | | |", "leerer Status"),
])
def test_fehlerhafte_eintraege(tmp_path, zeile, teil):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen(zeile)))
    (befund,) = zur_liste(ergebnis)
    assert teil in befund and "docs/klaerungen.md:3:" in befund and not ergebnis.ok


# [utest~test_fehlerhafte_datei~1->req~KLA-0002~1]
@pytest.mark.parametrize("liste, abschnitt, teil", [
    (None, 'datei = "docs/klaerungen.md"\n', "Klärungsliste nicht gefunden"),
    ("Nur Text, keine Tabelle.\n", 'datei = "docs/klaerungen.md"\n', "keine Tabelle gefunden"),
    ("| Nr | Art |\n|---|---|\n| Ü | ä |\n".encode("cp1252"), 'datei = "docs/klaerungen.md"\n', "nicht in UTF-8"),
    (LISTE, 'beteiligte = ["Muster GmbH"]\n', "nennt keine Datei"),
    (LISTE, 'datei = "docs/klaerungen.md"\nbeteiligte = "Muster GmbH"\n', "beteiligte ist keine Liste"),
])
def test_fehlerhafte_datei(tmp_path, liste, abschnitt, teil):
    ergebnis = pruefe(projekt(tmp_path, liste, abschnitt))
    assert any(teil in b for b in ergebnis.befunde) and not ergebnis.ok


def test_gross_und_kleinschreibung_von_art_und_status():
    (p,) = lies(mit_zeilen("| K-001 | frage | Wer? | | Muster GmbH | | Geklärt | ja |")).punkte
    assert (p.art, p.status) == ("Frage", "geklärt")


# [utest~test_fehlerfreie_liste~1->req~KLA-0002~1]
def test_fehlerfreie_liste(tmp_path):
    ergebnis = pruefe(projekt(tmp_path))
    assert zur_liste(ergebnis) == [] and ergebnis.ok


# ---------------------------------------------------------------- KLA-0003: Bezug


# [utest~test_bezug_auf_anforderung_und_kundenkennung~1->req~KLA-0003~1]
def test_bezug_auf_anforderung_und_kundenkennung(tmp_path):
    wurzel = projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer? | SAF-0001, LH-017 | Muster GmbH | | offen | |"), kundendokument=True)
    ergebnis = pruefe(wurzel)
    assert zur_liste(ergebnis) == [] and ergebnis.ok


# [utest~test_bezug_mit_tippfehler~1->req~KLA-0003~1]
def test_bezug_mit_tippfehler(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer? | SAF-001 | Muster GmbH | | offen | |"), kundendokument=True))
    (befund,) = zur_liste(ergebnis)
    assert "docs/klaerungen.md:3:" in befund and "SAF-001 " in befund and not ergebnis.ok


# [utest~test_bezug_ohne_kundendokument~1->req~KLA-0003~1]
def test_bezug_ohne_kundendokument(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer? | LH-017 | Muster GmbH | | offen | |")))
    (befund,) = zur_liste(ergebnis)
    assert "LH-017" in befund and not ergebnis.ok


# [utest~test_allgemeiner_punkt_ohne_bezug~1->req~KLA-0003~1]
def test_allgemeiner_punkt_ohne_bezug(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer nimmt ab? | | Muster GmbH | | offen | |")))
    assert zur_liste(ergebnis) == []


def test_bezug_als_volle_kennung_nennt_den_kurznamen(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer? | req~SAF-0001~1 | Muster GmbH | | offen | |")))
    (befund,) = zur_liste(ergebnis)
    assert "ohne req~ und Revision schreiben: SAF-0001" in befund


def test_fehlerhaftes_kundendokument_laesst_seine_kennungen_ungeprueft(tmp_path):
    wurzel = projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer? | LH-099 | Muster GmbH | | offen | |"), kundendokument=True)
    (wurzel / "kunde/lastenheft.csv").write_text("Nummer\nLH-017\n", encoding="utf-8")
    assert zur_liste(pruefe(wurzel)) == []  # der Befund zur Liste des Kundendokuments genügt


# ---------------------------------------------------------------- KLA-0004: Beteiligte

BETEILIGTE = 'datei = "docs/klaerungen.md"\nbeteiligte = ["Muster GmbH", "Auftragnehmer"]\n'


# [utest~test_unbekannter_zustaendiger~1->req~KLA-0004~1]
def test_unbekannter_zustaendiger(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer? | | Muster Gmbh | | offen | |"), BETEILIGTE))
    (befund,) = zur_liste(ergebnis)
    assert "„Muster Gmbh“" in befund and "„Muster GmbH“, „Auftragnehmer“" in befund and not ergebnis.ok


# [utest~test_beteiligte_mit_liste_ohne_befund~1->req~KLA-0004~1]
def test_beteiligte_mit_liste_ohne_befund(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer? | | Muster  GmbH | | offen | |"), BETEILIGTE))
    assert zur_liste(ergebnis) == []


# [utest~test_ohne_liste_der_beteiligten~1->req~KLA-0004~1]
def test_ohne_liste_der_beteiligten(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer? | | irgendwer | | offen | |")))
    assert zur_liste(ergebnis) == []


# ---------------------------------------------------------------- KLA-0005: Fristen


def hinweise(ergebnis: pruefung.Ergebnis) -> list[str]:
    return [h for h in ergebnis.hinweise if h.startswith("Klärungsliste")]


# [utest~test_ueberfaellig~1->req~KLA-0005~1]
def test_ueberfaellig(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen("| K-009 | Frage | Wer? | | Muster GmbH | 2027-01-15 | offen | |")))
    (hinweis,) = hinweise(ergebnis)
    assert "K-009 überfällig seit 15.01.2027 (Muster GmbH)" in hinweis and ergebnis.ok


# [utest~test_baseline_schon_freigegeben~1->req~KLA-0005~1]
def test_baseline_schon_freigegeben(tmp_path):
    wurzel = projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer? | | Muster GmbH | baseline/1.0 | offen | |"))
    (wurzel / "freigaben").mkdir()
    (wurzel / "freigaben/baseline-1.0.toml").write_text(
        'baseline = "baseline/1.0"\ncommit = "abc1234"\ndatum = 2027-01-10\nfreigegeben_von = "M. Muster"\n'
        'dokument = "baseline-1.0.pdf"\n', encoding="utf-8",
    )
    ergebnis = pruefe(wurzel)
    (hinweis,) = hinweise(ergebnis)
    assert "K-001 verstrichen: baseline/1.0 ist schon freigegeben" in hinweis and zur_liste(ergebnis) == []


# [utest~test_ungueltiges_datum~1->req~KLA-0005~1]
@pytest.mark.parametrize("frist", ["2027-02-30", "31.04.2027"])
def test_ungueltiges_datum(tmp_path, frist):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen(f"| K-001 | Frage | Wer? | | Muster GmbH | {frist} | offen | |")))
    (befund,) = zur_liste(ergebnis)
    assert "docs/klaerungen.md:3:" in befund and f"Frist {frist} ist kein gültiges Datum" in befund and not ergebnis.ok


# [utest~test_freie_frist_wird_nicht_ausgewertet~1->req~KLA-0005~1]
def test_freie_frist_wird_nicht_ausgewertet(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer? | | Muster GmbH | vor Projektstart | offen | |")))
    assert hinweise(ergebnis) == [] and zur_liste(ergebnis) == []


# [utest~test_geklaerter_punkt_mit_verstrichener_frist~1->req~KLA-0005~1]
def test_geklaerter_punkt_mit_verstrichener_frist(tmp_path):
    ergebnis = pruefe(projekt(tmp_path, mit_zeilen("| K-001 | Frage | Wer? | | Muster GmbH | 01.01.2027 | geklärt | ja |")))
    assert hinweise(ergebnis) == []


def test_beide_schreibweisen_des_datums():
    assert klaerungen.lies_frist("2027-01-15").datum == klaerungen.lies_frist("15.01.2027").datum == dt.date(2027, 1, 15)
    assert klaerungen.lies_frist("15.01.2027").anzeige == "15.01.2027"
    assert klaerungen.lies_frist("baseline/1.1").baseline == "baseline/1.1"
    assert klaerungen.lies_frist("Ende Q1").text == "Ende Q1" and klaerungen.lies_frist("Ende Q1").datum is None


# ---------------------------------------------------------------- KLA-0006, KLA-0007: Übersicht und PDF

from hilfen import pdf_seiten, pdf_text  # noqa: E402
from nachweis import __main__, dokumente  # noqa: E402
from nachweis.stand import Stand  # noqa: E402

PROJEKT = '[projekt]\nname = "Temperaturlogger"\nauftraggeber = "Muster GmbH"\nauftragnehmer = "Beispiel Entwicklung"\n\n'
DREI = mit_zeilen(
    "| K-002 | Frage | Welche Spannung? | SAF-0001 | Muster GmbH | 2099-01-01 | offen | |",
    "| K-009 | Annahme | Eine Anzeige genügt. | | Muster GmbH | 2020-01-15 | offen | |",
    "| K-003 | Zulieferung | Prüfaufbau beschreiben | FNC-0001 | Auftragnehmer | | offen | |",
    "| K-004 | Frage | Erledigt | | Muster GmbH | | geklärt | ja, laut Mail |",
)


def im_repo(git_repo, liste: str | None = DREI, abschnitt: str | None = 'datei = "docs/klaerungen.md"\n') -> Path:
    wurzel = projekt(git_repo.wurzel, liste, abschnitt)
    toml = (wurzel / "nachweis.toml").read_text(encoding="utf-8")
    (wurzel / "nachweis.toml").write_text(PROJEKT + toml, encoding="utf-8")
    git_repo.commit()
    return wurzel


def befehl(wurzel: Path, ausgabe: Path, *weiteres: str) -> int:
    return __main__.main(["klaerungen", "--wurzel", str(wurzel), "--ausgabe", str(ausgabe), *weiteres])


# [utest~test_uebersicht_in_gruppen~1->req~KLA-0006~1]
def test_uebersicht_in_gruppen(git_repo, tmp_path, capsys):
    assert befehl(im_repo(git_repo), tmp_path / "aus") == 0
    aus = capsys.readouterr().out
    assert "3 offen" in aus and "\nMuster GmbH (2)\n" in aus and "\nAuftragnehmer (1)\n" in aus and "K-004" not in aus
    text = pdf_text(tmp_path / "aus/klaerungen.pdf")
    assert all(nr in text for nr in ("K-002", "K-009", "K-003")) and "K-004" not in text


# [utest~test_ueberfaellig_zuerst~1->req~KLA-0006~1]
def test_ueberfaellig_zuerst(git_repo, tmp_path, capsys):
    befehl(im_repo(git_repo), tmp_path / "aus")
    aus = capsys.readouterr().out
    assert aus.index("K-009") < aus.index("K-002")
    assert "Frist 15.01.2020 überfällig" in aus


def test_reihenfolge_nach_frist_und_nummer():
    liste = lies(mit_zeilen(
        "| K-010 | Frage | a | | X | | offen | |",
        "| K-002 | Frage | b | | X | vor Projektstart | offen | |",
        "| K-001 | Frage | c | | X | baseline/1.0 | offen | |",
        "| K-005 | Frage | d | | X | 2027-02-01 | offen | |",
        "| K-004 | Frage | e | | X | 2027-03-01 | offen | |",
        "| K-003 | Frage | f | | X | 2027-03-01 | offen | |",
        "| K-011 | Frage | g | | X | baseline/0.9 | offen | |",
    ))
    ((_, punkte),) = klaerungen.gruppen(liste, HEUTE, {"baseline/0.9"})
    assert [x.nr for x in punkte] == ["K-011", "K-005", "K-003", "K-004", "K-001", "K-002", "K-010"]


def test_gruppen_in_der_reihenfolge_der_beteiligten():
    liste = lies(mit_zeilen("| K-1 | Frage | a | | Zeta | | offen | |", "| K-2 | Frage | b | | Alpha | | offen | |",
                            "| K-3 | Frage | c | | Muster GmbH | | offen | |"))
    assert [n for n, _ in klaerungen.gruppen(liste, HEUTE, set(), ("Muster GmbH",))] == ["Muster GmbH", "Alpha", "Zeta"]


# [utest~test_uebersicht_fuer_einen_zustaendigen~1->req~KLA-0006~1]
def test_uebersicht_fuer_einen_zustaendigen(git_repo, tmp_path, capsys):
    assert befehl(im_repo(git_repo), tmp_path / "aus", "--zustaendig", "muster  gmbh") == 0
    assert not (tmp_path / "aus/klaerungen.pdf").exists()
    text = pdf_text(tmp_path / "aus/klaerungen-muster-gmbh.pdf")
    assert "K-002" in text and "K-009" in text and "K-003" not in text and "Für Muster GmbH" in text
    assert "Auftragnehmer (1)" not in capsys.readouterr().out


def test_unbekannter_zustaendiger_auf_der_kommandozeile(git_repo, tmp_path, capsys):
    assert befehl(im_repo(git_repo), tmp_path / "aus", "--zustaendig", "Niemand") == 2
    assert "„Niemand“ ist für keinen Punkt" in capsys.readouterr().err


def test_wer_zustaendig_ist_im_wortlaut(git_repo, tmp_path):
    """Die Meldung nennt jeden, nach dem man fragen kann: Zuständige der Liste und Beteiligte ohne eigenen Punkt."""
    def frage(liste: str, beteiligte: str = "", wer: str = "Niemand") -> generator.Uebersicht:
        wurzel = im_repo(git_repo, liste, f'datei = "docs/klaerungen.md"\n{beteiligte}')
        return generator.klaerungen_uebersicht(wurzel, stand.git_lauf(wurzel), tmp_path / "aus", wer)

    satz = "„Niemand“ ist für keinen Punkt der Klärungsliste zuständig (zuständig: "
    for liste, beteiligte, namen in (
        (DREI, "", "Auftragnehmer, Muster GmbH"), (KOPF, "", "niemand"), (KOPF, 'beteiligte = ["Zeta", "Alpha"]\n', "Alpha, Zeta"),
    ):
        with pytest.raises(klaerungen.KlaerungenFehler) as fehler:
            frage(liste, beteiligte)
        assert str(fehler.value) == f"{satz}{namen})"
    # Ein Beteiligter ohne offenen Punkt bekommt seine leere Übersicht.
    u = frage(KOPF, 'beteiligte = ["Zeta"]\n', "zeta")
    assert (u.gruppen, u.datei) == ([], tmp_path / "aus/klaerungen-zeta.pdf") and "Für Zeta" in pdf_text(u.datei)


def test_uebersicht_im_ganzen(git_repo, tmp_path, monkeypatch):
    """Was der Generator zurückgibt: ohne Angaben alle Punkte in eine PDF, mit Befunden nur diese."""
    fest = Stand("keine Baseline", "abc", "2027-01-20T10:00:00+01:00", False)
    monkeypatch.setattr(stand, "ermittle", lambda git: fest)
    wurzel = im_repo(git_repo)
    u = generator.klaerungen_uebersicht(wurzel, stand.git_lauf(wurzel), tmp_path / "aus")
    assert [(name, [x.nr for x in punkte]) for name, punkte in u.gruppen] == [("Auftragnehmer", ["K-003"]), ("Muster GmbH", ["K-009", "K-002"])]
    assert (u.zustaende, u.stand, u.befunde, u.datei) == ({"K-009": klaerungen.UEBERFAELLIG}, fest, [], tmp_path / "aus/klaerungen.pdf")
    im_repo(git_repo, None, "")
    u = generator.klaerungen_uebersicht(wurzel, stand.git_lauf(wurzel), tmp_path / "aus")
    befund = f'{(wurzel / "nachweis.toml").as_posix()}:0: [klaerungen] nennt keine Datei (datei = "…")'
    assert u == generator.Uebersicht([], {}, fest, [befund], None)


def test_bezug_auf_das_kundendokument(git_repo, tmp_path):
    """Eine Kennung des Kundendokuments ist ein gültiger Bezug, eine unbekannte nicht."""
    def befunde(bezug: str) -> list[str]:
        wurzel = projekt(git_repo.wurzel, mit_zeilen(f"| K-1 | Frage | Wer? | {bezug} | Wir | | offen | |"), kundendokument=True)
        return generator.klaerungen_uebersicht(wurzel, stand.git_lauf(wurzel), tmp_path / "aus").befunde

    assert befunde("LH-017") == []
    (befund,) = befunde("LH-018")
    assert "LH-018" in befund


def test_dateiname_ohne_umlaute():
    assert klaerungen.dateiname("Müller & Söhne GmbH") == "klaerungen-mueller-soehne-gmbh.pdf"


# [utest~test_uebersicht_mit_befunden_ohne_pdf~1->req~KLA-0006~1]
def test_uebersicht_mit_befunden_ohne_pdf(git_repo, tmp_path, capsys):
    wurzel = im_repo(git_repo, mit_zeilen("| K-001 | Frage | Wer? | | Muster GmbH | | erledigt | |"))
    assert befehl(wurzel, tmp_path / "aus") == 1
    assert "„erledigt“" in capsys.readouterr().out and not (tmp_path / "aus").exists()


# [utest~test_uebersicht_nicht_eingerichtet~1->req~KLA-0006~1]
def test_uebersicht_nicht_eingerichtet(git_repo, tmp_path, capsys):
    assert befehl(im_repo(git_repo, None, None), tmp_path / "aus") == 2
    assert "[klaerungen]" in capsys.readouterr().err


# [utest~test_uebersicht_ohne_offene_punkte~1->req~KLA-0006~1]
def test_uebersicht_ohne_offene_punkte(git_repo, tmp_path, capsys):
    wurzel = im_repo(git_repo, mit_zeilen("| K-001 | Frage | Wer? | | Muster GmbH | | geklärt | ja |"))
    assert befehl(wurzel, tmp_path / "aus") == 0
    assert "Keine offenen Punkte." in capsys.readouterr().out
    assert "Keine offenen Punkte." in pdf_text(tmp_path / "aus/klaerungen.pdf")


SAUBER = Stand("baseline/1.0", "abc123def456", "2027-01-20T10:00:00+01:00", False)
PROJEKT_ = dokumente.Projekt("Temperaturlogger", "Muster GmbH", "Beispiel Entwicklung")


def pdf_der_uebersicht(tmp_path: Path, s: Stand = SAUBER, zustaende: dict | None = None) -> Path:
    liste = lies(DREI)
    gruppen = klaerungen.gruppen(liste, HEUTE, set())
    titel = {"SAF-0001": "Alarm bei Übertemperatur", "FNC-0001": "Messgenauigkeit"}
    return dokumente.schreibe_klaerungen(gruppen, zustaende or {"K-009": klaerungen.UEBERFAELLIG}, titel, s, PROJEKT_, tmp_path / "k.pdf")


# [utest~test_pdf_erste_seite~1->req~KLA-0007~1]
def test_pdf_erste_seite(tmp_path):
    erste = pdf_seiten(pdf_der_uebersicht(tmp_path))[0]
    for teil in ("OFFENE KLÄRUNGEN", "Temperaturlogger", "Auftraggeber Muster GmbH", "Auftragnehmer Beispiel Entwicklung",
                 "Commit abc123def456", "20.01.2027"):
        assert teil in erste, teil


# [utest~test_pdf_was_zu_tun_ist~1->req~KLA-0007~1]
def test_pdf_was_zu_tun_ist(tmp_path):
    text = pdf_text(pdf_der_uebersicht(tmp_path))
    muster = text[text.index("Muster GmbH 2 offene Punkte"):]
    assert muster.index("Fragen – bitte beantworten") < muster.index("K-002")
    assert muster.index("Annahmen – bitte bestätigen oder berichtigen") < muster.index("K-009")
    assert "Zulieferungen – bitte liefern" in text and "Widersprüche" not in text


# [utest~test_pdf_bezug_mit_titel~1->req~KLA-0007~1]
def test_pdf_bezug_mit_titel(tmp_path):
    assert "SAF-0001 Alarm bei Übertemperatur" in pdf_text(pdf_der_uebersicht(tmp_path))


# [utest~test_pdf_ueberfaellig_mit_wort_und_symbol~1->req~KLA-0007~1]
def test_pdf_ueberfaellig_mit_wort_und_symbol(tmp_path):
    assert "15.01.2020 überfällig" in pdf_text(pdf_der_uebersicht(tmp_path))
    (x,) = [p for p in lies(DREI).punkte if p.nr == "K-009"]
    zelle = dokumente._frist(x, klaerungen.UEBERFAELLIG)
    symbol = zelle._cellvalues[0][0]
    assert symbol.form == "kreuz"  # dasselbe Symbol wie „nicht erfüllt“


# [utest~test_pdf_entwurf_auf_jeder_seite~1->req~KLA-0007~1]
def test_pdf_entwurf_auf_jeder_seite(tmp_path):
    entwurf = Stand("baseline/1.0", "abc123def456", "2027-01-20T10:00:00+01:00", True, ("docs/klaerungen.md",))
    seiten = pdf_seiten(pdf_der_uebersicht(tmp_path, entwurf))
    assert seiten and all("ENTWURF" in s for s in seiten)
    assert not any("ENTWURF" in s for s in pdf_seiten(pdf_der_uebersicht(tmp_path / "sauber")))


# ---------------------------------------------------------------- KLA-0008, KLA-0010, KLA-0011: Freigabedokument

from nachweis import generator, kennungen, stand  # noqa: E402
from test_aenderungen import freigegeben  # noqa: E402

ANFORDERUNGEN = kennungen.lies_anforderungen(
    spec_md(anforderung_neu("req~SAF-0001~1", "Alarm bei Übertemperatur"), name="logger"), Path("openspec/specs/logger/spec.md")
)


def freigabe_mit(tmp_path: Path, text: str, baseline: str = "baseline/1.0", vorige: str = "", vorige_text: str | None = None,
                 s: Stand = SAUBER) -> str:
    vorher = lies(vorige_text) if vorige_text is not None else None
    teil = klaerungen.fuer_freigabe(lies(text), baseline, vorige, vorher)
    datei = dokumente.schreibe_freigabe(
        ANFORDERUNGEN, s, baseline, PROJEKT_, tmp_path / "f.pdf", klaerungen=teil,
        bezugstitel={"SAF-0001": "Alarm bei Übertemperatur"},
    )
    return pdf_text(datei)


def abschnitt(text: str) -> str:
    """Der Abschnitt „Klärungen“ bis zum Wortlaut der Anforderungen."""
    anfang = text.index(" Klärungen ")
    return text[anfang:text.index("Rev. 1 Alarm bei Übertemperatur", anfang)]


OFFEN_DREI = mit_zeilen(
    "| K-001 | Frage | Ab welcher Temperatur? | SAF-0001 | Muster GmbH | baseline/1.0 | offen | |",
    "| K-006 | Zulieferung | Typenschild | | Muster GmbH | 2027-03-01 | offen | |",
    "| K-007 | Frage | Wer nimmt ab? | | Auftragnehmer | | offen | |",
)


# [utest~test_faellig_mit_dieser_freigabe~1->req~KLA-0008~1]
def test_faellig_mit_dieser_freigabe(tmp_path):
    text = freigabe_mit(tmp_path, OFFEN_DREI)
    teil = abschnitt(text)
    assert teil.index(dokumente.FAELLIG) < teil.index("K-001") < teil.index(dokumente.WEITERE) < teil.index("K-006")
    assert "SAF-0001 Alarm bei Übertemperatur" in teil


def test_ausgabe_der_freigabe_nennt_faellige_punkte(git_repo, tmp_path, capsys):
    wurzel = im_repo(git_repo, OFFEN_DREI)
    assert __main__.main(["freigabe", "--baseline", "baseline/1.0", "--wurzel", str(wurzel), "--ausgabe", str(tmp_path / "aus")]) == 0
    aus = capsys.readouterr().out
    assert "K-001 fällig mit dieser Freigabe" in aus and "3 offene Klärungen, davon 1 vor dieser Freigabe fällig." in aus
    assert "K-001" in pdf_text(tmp_path / "aus/freigabe-baseline-1.0.pdf")


# [utest~test_punkt_ohne_bezug_im_freigabedokument~1->req~KLA-0008~1]
def test_punkt_ohne_bezug_im_freigabedokument(tmp_path):
    teil = abschnitt(freigabe_mit(tmp_path, OFFEN_DREI))
    assert "K-007 Frage Wer nimmt ab? Auftragnehmer" in teil


# [utest~test_zahl_der_klaerungen_auf_der_ersten_seite~1->req~KLA-0008~1]
def test_zahl_der_klaerungen_auf_der_ersten_seite(tmp_path):
    freigabe_mit(tmp_path, OFFEN_DREI)
    erste = pdf_seiten(tmp_path / "f.pdf")[0]
    assert "3 offene Klärungen, davon 1 vor dieser Freigabe fällig." in erste


# [utest~test_offene_klaerungen_machen_keinen_entwurf~1->req~KLA-0008~1]
def test_offene_klaerungen_machen_keinen_entwurf(tmp_path):
    text = freigabe_mit(tmp_path, OFFEN_DREI)
    assert "ENTWURF" not in text and dokumente.ENTWURF_FREIGABE not in text


# [utest~test_freigabedokument_ohne_klaerungsliste~1->req~KLA-0008~1]
def test_freigabedokument_ohne_klaerungsliste(git_repo, tmp_path):
    wurzel = im_repo(git_repo, None, None)
    datei, _, _ = generator.freigabe(wurzel, stand.git_lauf(wurzel), "baseline/1.0", tmp_path / "aus")
    text = pdf_text(datei)
    assert "Klärung" not in text and dokumente.FAELLIG not in text


def test_dokument_einer_freigegebenen_baseline_noch_einmal(git_repo, tmp_path, monkeypatch, capsys):
    """Verglichen wird mit der Baseline davor, nicht mit sich selbst; fällig ist, was diese Baseline nennt."""
    def liste(status: str) -> str:
        return mit_zeilen(
            f"| K-001 | Frage | Welche Spannung? | | Muster GmbH | | {status} |", "| K-002 | Frage | Wer? | | Muster GmbH | baseline/1.1 | offen | |"
        )

    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-12-01T10:00:00+01:00")  # sonst entstehen beide Tags in derselben Sekunde
    wurzel = im_repo(git_repo, liste("offen | "))
    freigegeben(git_repo)
    git_repo.commit()
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-12-02T10:00:00+01:00")
    git_repo.schreibe("docs/klaerungen.md", liste("geklärt | 24 V"))
    git_repo.commit()
    freigegeben(git_repo, "baseline/1.1")
    git_repo.commit()
    capsys.readouterr()
    assert __main__.main(["freigabe", "--baseline", "baseline/1.1", "--wurzel", str(wurzel), "--ausgabe", str(tmp_path / "aus")]) == 0
    aus = capsys.readouterr().out
    assert "Änderungen gegenüber baseline/1.0: " in aus and "Klärungen: 1 offene Klärung, davon 1 vor dieser Freigabe fällig.\n" in aus
    assert "  ! K-002 fällig mit dieser Freigabe: Wer? (Muster GmbH)\n" in aus
    teil = abschnitt(pdf_text(tmp_path / "aus/freigabe-baseline-1.1.pdf"))
    assert "Seit baseline/1.0 geklärt" in teil and "K-001 Frage Welche Spannung? geklärt 24 V" in teil


def test_fehlerhafte_klaerungsliste_im_freigabedokument_mit_hinweis(git_repo, tmp_path, capsys):
    wurzel = im_repo(git_repo, mit_zeilen("| K-001 | Frage | Wer? | | Muster GmbH | | erledigt | |"))
    assert __main__.main(["freigabe", "--baseline", "baseline/1.0", "--wurzel", str(wurzel), "--ausgabe", str(tmp_path / "aus")]) == 0
    assert generator.KLAERUNGEN_FEHLERHAFT in capsys.readouterr().out
    assert "Klärungen" not in pdf_text(tmp_path / "aus/freigabe-baseline-1.0.pdf")


ANNAHMEN = mit_zeilen(
    "| K-003 | Annahme | Eine Anzeige genügt; ein Ton ist nicht verlangt. | SAF-0001 | Muster GmbH | | offen | |",
    "| K-008 | Annahme | Betrieb nur in Innenräumen. | | Muster GmbH | | offen | |",
)


# [utest~test_annahme_im_freigabedokument~1->req~KLA-0010~1]
def test_annahme_im_freigabedokument(tmp_path):
    teil = abschnitt(freigabe_mit(tmp_path, ANNAHMEN + "| K-007 | Frage | Wer nimmt ab? | | Auftragnehmer | | offen | |\n"))
    bestaetigt = teil[teil.index(dokumente.ANNAHMEN):teil.index(dokumente.WEITERE)]
    assert dokumente.ANNAHMEN_SATZ in bestaetigt and "K-003" in bestaetigt and "K-008" in bestaetigt
    assert "K-003" not in teil[teil.index(dokumente.WEITERE):]


# [utest~test_annahmen_auf_der_ersten_seite~1->req~KLA-0010~1]
def test_annahmen_auf_der_ersten_seite(tmp_path):
    freigabe_mit(tmp_path, ANNAHMEN)
    assert "Keine offenen Klärungen. 2 Annahmen gelten mit dieser Freigabe als bestätigt." in pdf_seiten(tmp_path / "f.pdf")[0]
    eine = klaerungen.fuer_freigabe(lies(mit_zeilen(
        "| K-003 | Annahme | x | | M | | offen | |", "| K-004 | Frage | y | | M | | offen | |")), "baseline/1.0")
    assert klaerungen.satz_der_ersten_seite(eine) == "1 offene Klärung. 1 Annahme gilt mit dieser Freigabe als bestätigt."


# [utest~test_ohne_offene_annahme_keine_ueberschrift~1->req~KLA-0010~1]
def test_ohne_offene_annahme_keine_ueberschrift(tmp_path):
    assert dokumente.ANNAHMEN not in freigabe_mit(tmp_path, OFFEN_DREI)


# [utest~test_annahme_nach_der_freigabe_als_hinweis~1->req~KLA-0010~1]
def test_annahme_nach_der_freigabe_als_hinweis(git_repo):
    wurzel = im_repo(git_repo, ANNAHMEN)
    freigegeben(git_repo)
    # K-008 ist nach der Freigabe nachgetragen, K-003 noch offen
    (wurzel / "docs/klaerungen.md").write_text(
        ANNAHMEN.replace("Betrieb nur in Innenräumen. | | Muster GmbH | | offen | |",
                         "Betrieb nur in Innenräumen. | | Muster GmbH | | geklärt | bestätigt mit der Freigabe von baseline/1.0 |"),
        encoding="utf-8",
    )
    git_repo.commit()
    ergebnis = pruefe(wurzel)
    (hinweis,) = [h for h in hinweise(ergebnis) if "Annahme" in h]
    assert "Annahme K-003 ist mit der Freigabe von baseline/1.0 bestätigt" in hinweis and "geklärt" in hinweis
    assert ergebnis.ok


GEKLAERT_VORHER = mit_zeilen(
    "| K-001 | Frage | Ab welcher Temperatur? | SAF-0001 | Muster GmbH | | geklärt | 28 °C, Mail vom 02.12.2026 |",
    "| K-002 | Frage | Welche Spannung? | | Muster GmbH | | offen | |",
    "| K-005 | Zulieferung | Gehäusezeichnung | | Muster GmbH | | offen | |",
)
GEKLAERT_NACHHER = mit_zeilen(
    "| K-001 | Frage | Ab welcher Temperatur? | SAF-0001 | Muster GmbH | | geklärt | 28 °C, Mail vom 02.12.2026 |",
    "| K-002 | Frage | Welche Spannung? | | Muster GmbH | | geklärt | 24 V |",
    "| K-005 | Zulieferung | Gehäusezeichnung | | Muster GmbH | | entfällt | Gehäuse vom Auftragnehmer |",
    "| K-010 | Frage | Neu und gleich geklärt | | Muster GmbH | | geklärt | ja |",
)


# [utest~test_seit_der_vorigen_baseline_geklaert~1->req~KLA-0011~1]
def test_seit_der_vorigen_baseline_geklaert(tmp_path):
    teil = abschnitt(freigabe_mit(tmp_path, GEKLAERT_NACHHER, "baseline/1.1", "baseline/1.0", GEKLAERT_VORHER))
    geklaert = teil[teil.index("Seit baseline/1.0 geklärt"):]
    assert "K-002 Frage Welche Spannung? geklärt 24 V" in geklaert and "K-010" in geklaert


# [utest~test_schon_frueher_geklaert~1->req~KLA-0011~1]
def test_schon_frueher_geklaert(tmp_path):
    assert "K-001" not in abschnitt(freigabe_mit(tmp_path, GEKLAERT_NACHHER, "baseline/1.1", "baseline/1.0", GEKLAERT_VORHER))


# [utest~test_erste_freigabe_alle_geklaerten~1->req~KLA-0011~1]
def test_erste_freigabe_alle_geklaerten(tmp_path):
    teil = abschnitt(freigabe_mit(tmp_path, GEKLAERT_VORHER))
    assert "Geklärt K-001" in teil.replace("Nr Art Punkt Ergebnis Antwort ", "")
    assert "28 °C, Mail vom 02.12.2026" in teil and "Seit baseline" not in teil


# [utest~test_entfallen_unter_den_geklaerten~1->req~KLA-0011~1]
def test_entfallen_unter_den_geklaerten(tmp_path):
    teil = abschnitt(freigabe_mit(tmp_path, GEKLAERT_NACHHER, "baseline/1.1", "baseline/1.0", GEKLAERT_VORHER))
    assert "K-005 Zulieferung Gehäusezeichnung entfällt Gehäuse vom Auftragnehmer" in teil


# [utest~test_geklaert_seit_der_vorigen_baseline_im_repository~1->req~KLA-0011~1]
def test_geklaert_seit_der_vorigen_baseline_im_repository(git_repo, tmp_path):
    wurzel = im_repo(git_repo, GEKLAERT_VORHER)
    freigegeben(git_repo)
    git_repo.commit()
    (wurzel / "docs/klaerungen.md").write_text(GEKLAERT_NACHHER, encoding="utf-8")
    git_repo.commit()
    datei, _, _ = generator.freigabe(wurzel, stand.git_lauf(wurzel), "baseline/1.1", tmp_path / "aus")
    teil = abschnitt(pdf_text(datei))
    assert "Seit baseline/1.0 geklärt" in teil and "K-002" in teil and "K-001" not in teil
    # Ohne Klärungsliste zum Tag der vorigen Baseline: alle geklärten
    assert klaerungen.liste_im_stand(stand.git_lauf(wurzel), "baseline/1.0") is not None


# ---------------------------------------------------------------- KLA-0012: Abnahmeprotokoll

import json  # noqa: E402

from test_ablauf import CACHE  # noqa: E402
from test_anhang import freigegebenes_projekt  # noqa: E402

ZULIEFERUNG = mit_zeilen(
    "| K-004 | Zulieferung | Prüfdaten der Kalibrierung | FNC-0001 | Muster GmbH | 2099-02-01 | offen | |",
    "| K-001 | Frage | Erledigt | | Muster GmbH | | geklärt | ja |",
)


def abnahme_mit(git_repo, tmp_path, monkeypatch, liste: str | None, *weiteres: str) -> tuple[int, Path]:
    monkeypatch.setenv("NACHWEIS_CACHE", str(CACHE))
    wurzel = freigegebenes_projekt(git_repo)
    if liste is not None:
        git_repo.schreibe("docs/klaerungen.md", liste)
        toml = (wurzel / "nachweis.toml").read_text(encoding="utf-8")
        git_repo.schreibe("nachweis.toml", toml + '\n[klaerungen]\ndatei = "docs/klaerungen.md"\n')
        git_repo.commit("Klärungsliste")
    ausgabe = tmp_path / "aus"
    return __main__.main(["abnahme", "--wurzel", str(wurzel), "--ausgabe", str(ausgabe), *weiteres]), ausgabe


# [utest~test_offene_zulieferung_im_abnahmeprotokoll~1->req~KLA-0012~1]
def test_offene_zulieferung_im_abnahmeprotokoll(git_repo, tmp_path, monkeypatch, capsys):
    code, aus = abnahme_mit(git_repo, tmp_path, monkeypatch, ZULIEFERUNG)
    assert code == 0
    text = pdf_text(aus / "abnahmeprotokoll.pdf")
    teil = text[text.index(dokumente.OFFENE_KLAERUNGEN_ABNAHME):]
    assert "K-004 Zulieferung Prüfdaten der Kalibrierung Muster GmbH 01.02.2099" in teil and "K-001" not in teil
    assert "1 offene Klärung im Abnahmeprotokoll, ohne Einfluss auf das Urteil: K-004" in capsys.readouterr().out


# [utest~test_offene_klaerung_laesst_urteil_unberuehrt~1->req~KLA-0012~1]
def test_offene_klaerung_laesst_urteil_unberuehrt(git_repo, tmp_path, monkeypatch):
    code, aus = abnahme_mit(git_repo, tmp_path, monkeypatch, ZULIEFERUNG, "--streng")
    assert code == 0
    assert "Die Anforderung ist abgeschlossen" in pdf_seiten(aus / "abnahmeprotokoll.pdf")[0]
    assert "K-004" not in pdf_text(aus / "pruefzeugnis.pdf")
    bericht = json.loads((aus / "pruefzeugnis.json").read_text(encoding="utf-8"))
    assert "K-004" not in json.dumps(bericht, ensure_ascii=False) and bericht["hinweise"] == []


# [utest~test_ohne_offene_klaerung_nichts_im_abnahmeprotokoll~1->req~KLA-0012~1]
def test_ohne_offene_klaerung_nichts_im_abnahmeprotokoll(git_repo, tmp_path, monkeypatch):
    code, aus = abnahme_mit(git_repo, tmp_path, monkeypatch, mit_zeilen("| K-001 | Frage | Erledigt | | Muster GmbH | | geklärt | ja |"))
    assert code == 0 and "Klärung" not in pdf_text(aus / "abnahmeprotokoll.pdf")


# [utest~test_abnahmeprotokoll_ohne_klaerungsliste~1->req~KLA-0012~1]
def test_abnahmeprotokoll_ohne_klaerungsliste(git_repo, tmp_path, monkeypatch):
    code, aus = abnahme_mit(git_repo, tmp_path, monkeypatch, None)
    assert code == 0 and "Klärung" not in pdf_text(aus / "abnahmeprotokoll.pdf")


def test_fehlerhafte_klaerungsliste_bei_der_abnahme(git_repo, tmp_path, monkeypatch, capsys):
    code, aus = abnahme_mit(git_repo, tmp_path, monkeypatch, mit_zeilen("| K-001 | Frage | x | | M | | erledigt | |"))
    assert code == 0 and generator.KLAERUNGEN_FEHLERHAFT in capsys.readouterr().out
    assert json.loads((aus / "pruefzeugnis.json").read_text(encoding="utf-8"))["hinweise"] == []


# ---------------------------------------------------------------- KLA-0009: Skill

from nachweis import grundausstattung  # noqa: E402


def ablauf_10() -> str:
    skill = grundausstattung.skill()
    return skill[skill.index("### 10. Klärungen führen"):skill.index("## Befehle")]


# [utest~test_skill_ordnet_klaerung_und_aufgabe_zu~1->req~KLA-0009~1]
def test_skill_ordnet_klaerung_und_aufgabe_zu():
    skill = grundausstattung.skill()
    planung = skill[skill.index("### 7. Bestehende Planung übernehmen"):skill.index("### 8.")]
    assert "offene Frage an den Auftraggeber" in planung and "→ Klärungsliste" in planung
    assert "eigene Aufgabe des Teams → Issue" in planung
    assert "python -m nachweis klaerungen --zustaendig" in ablauf_10()


# [utest~test_skill_grenze_fuer_antworten~1->req~KLA-0009~1]
def test_skill_grenze_fuer_antworten():
    skill = grundausstattung.skill()
    grenzen = skill[skill.index("## Grenzen"):skill.index("## Abläufe")]
    assert "Klärungsliste" in grenzen and "Punkte anlegen" in grenzen
    assert "nur ein,\n  wenn ein Mensch sie gegeben hat, und immer mit Quelle" in grenzen


# [utest~test_skill_nach_einer_freigabe~1->req~KLA-0009~1]
def test_skill_nach_einer_freigabe():
    schritt = ablauf_10()[ablauf_10().index("5. Nach einer Freigabe"):]
    assert "auf `geklärt` setzen" in schritt and "Quelle ist der Freigabedatensatz" in schritt
