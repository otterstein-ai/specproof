"""Kundendokument (ab 1.6.0): Zeile ``Kundenkennung:``, Liste des Kundendokuments, Abgleich, Urteil und Darstellung."""

from pathlib import Path

import pytest

from hilfen import GitRepo, anforderung_neu, pdf_seiten, pdf_text, spec_md
from nachweis import (
    __version__, aenderungen, ausgabe, dokumente, generator, kennungen, kundendokument, matrix, pdf, pruefung,
    pruefzeugnis,
)
from nachweis.stand import Stand
from test_pruefung import aspec, falsches_oft

DATEI = Path("openspec/specs/logger/spec.md")
SAUBER = Stand("baseline/1.0", "abc123def456", "2026-12-14T10:00:00+01:00", False)
PROJEKT = dokumente.Projekt("Temperaturlogger", "Muster GmbH", "Beispiel Entwicklung")
LISTE = "Kennung;Titel;Entfällt\nLH-001;Allgemeines;Kapitelüberschrift ohne eigene Anforderung\nLH-002;Temperaturalarm;\n"


def lies(*bloecke: str) -> list[kennungen.Anforderung]:
    return kennungen.lies_anforderungen(spec_md(*bloecke, name="logger"), DATEI)


def befunde(*bloecke: str) -> list[str]:
    return [b.text for b in kennungen.pruefe(lies(*bloecke))]


# ---------------------------------------------------------------- KUN-0001: Zeile Kundenkennung


# [utest~test_eine_kundenkennung~1->req~KUN-0001~1]
def test_eine_kundenkennung():
    (a,) = lies(anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-017"))
    assert a.kundenkennungen == ("LH-017",)
    assert "Kundenkennung" not in a.teile.aussage and "LH-017" not in a.teile.aussage
    assert befunde(anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-017")) == []


# [utest~test_mehrere_kundenkennungen_in_lesereihenfolge~1->req~KUN-0001~1]
def test_mehrere_kundenkennungen_in_lesereihenfolge():
    (a,) = lies(anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung=("LH-017, Kap. 4.2.1", "LH-018")))
    assert a.kundenkennungen == ("LH-017", "Kap. 4.2.1", "LH-018")


# [utest~test_leere_und_doppelte_kundenkennung_wird_gemeldet~1->req~KUN-0001~1]
def test_leere_und_doppelte_kundenkennung_wird_gemeldet(tmp_path):
    block = anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-017, , LH-017")
    gemeldet = befunde(block)
    assert len(gemeldet) == 2
    assert all("SAF-0001" in b for b in gemeldet)
    assert "leere Kundenkennung" in gemeldet[0] and "LH-017 ist mehrfach genannt" in gemeldet[1]
    # Die Prüfung scheitert daran.
    ergebnis = pruefung.pruefe_projekt(projekt(tmp_path, block), falsches_oft(aspec(("SAF-0001", "1")), "ok - 1 total", 0))
    assert not ergebnis.ok and any("leere Kundenkennung" in b for b in ergebnis.befunde)


# [utest~test_kundenkennung_an_interner_anforderung_wird_gemeldet~1->req~KUN-0001~1]
def test_kundenkennung_an_interner_anforderung_wird_gemeldet():
    (befund,) = befunde(anforderung_neu("req~SAF-0001~1", "Alarm", sichtbarkeit="intern", kundenkennung="LH-017"))
    assert "SAF-0001" in befund and "Sichtbarkeit: intern" in befund and "Auszug" in befund


# [utest~test_geaenderte_zuordnung_ist_text_geaendert_ohne_neue_revision~1->req~KUN-0001~1]
def test_geaenderte_zuordnung_ist_text_geaendert_ohne_neue_revision():
    alt = lies(anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-017"))
    neu = lies(anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-017, LH-018"))
    a = aenderungen.vergleiche(alt, neu, "baseline/1.0", "HEAD")
    assert [x.kennung for x in a.text_geaendert] == ["req~SAF-0001"] and not a.geaendert
    assert kennungen.pruefe(neu) == []  # keine höhere Revision verlangt


# [utest~test_projekt_ohne_kundenkennungen_zeigt_nichts_dazu~1->req~KUN-0001~1]
def test_projekt_ohne_kundenkennungen_zeigt_nichts_dazu(tmp_path):
    block = anforderung_neu("req~SAF-0001~1", "Alarm")
    wurzel = projekt(tmp_path, block, liste=None, mit_abschnitt=False)
    ergebnis = pruefung.pruefe_projekt(wurzel, falsches_oft(aspec(("SAF-0001", "1")), "ok - 1 total", 0))
    assert ergebnis.ok and not any("Kunde" in h for h in ergebnis.hinweise + ergebnis.befunde)
    texte = dokumente_als_text(tmp_path / "aus", lies(block), [zeile("SAF-0001", matrix.NICHT_GEPRUEFT)], None)
    for name, text in texte.items():
        assert "Kunde" not in text, name


# ---------------------------------------------------------------- KUN-0002: Liste des Kundendokuments


def einstellung(name: str = "Lastenheft Muster GmbH, Fassung 3", liste: str = "kunde/lastenheft.csv"):
    return kundendokument.Einstellung(name, liste)


def liste_lesen(tmp_path: Path, inhalt: bytes | str):
    datei = tmp_path / "kunde" / "lastenheft.csv"
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_bytes(inhalt if isinstance(inhalt, bytes) else inhalt.encode("utf-8"))
    return kundendokument.lies(einstellung(), tmp_path, tmp_path / "nachweis.toml")


# [utest~test_liste_lesen~1->req~KUN-0002~1]
def test_liste_lesen(tmp_path):
    dokument, gemeldet = liste_lesen(tmp_path, "Kennung;Titel;Entfällt\nLH-001;Allgemeines;\nLH-002;Temperaturalarm;\n")
    assert gemeldet == []
    assert dokument.name == "Lastenheft Muster GmbH, Fassung 3"
    assert [(e.kennung, e.titel, e.entfaellt) for e in dokument.eintraege] == [
        ("LH-001", "Allgemeines", ""), ("LH-002", "Temperaturalarm", "")
    ]


# [utest~test_entfaellt_mit_grund~1->req~KUN-0002~1]
def test_entfaellt_mit_grund(tmp_path):
    dokument, _ = liste_lesen(tmp_path, "Kennung;Titel;Entfällt\nLH-003;Einleitung;Kapitelüberschrift ohne eigene Anforderung\n")
    (e,) = dokument.eintraege
    assert e.entfaellt == "Kapitelüberschrift ohne eigene Anforderung"


# [utest~test_liste_aus_excel_mit_byte_order_mark~1->req~KUN-0002~1]
def test_liste_aus_excel_mit_byte_order_mark(tmp_path):
    ohne, _ = liste_lesen(tmp_path, LISTE)
    mit, gemeldet = liste_lesen(tmp_path, b"\xef\xbb\xbf" + LISTE.replace("\n", "\r\n").encode("utf-8"))
    assert gemeldet == [] and mit.eintraege == ohne.eintraege


# [utest~test_liste_nur_mit_spalte_kennung~1->req~KUN-0002~1]
def test_liste_nur_mit_spalte_kennung(tmp_path):
    dokument, gemeldet = liste_lesen(tmp_path, "Kennung\nLH-001\nLH-002\n")
    assert gemeldet == []
    assert [(e.kennung, e.titel, e.entfaellt) for e in dokument.eintraege] == [("LH-001", "", ""), ("LH-002", "", "")]


def test_spalten_nach_namen_weitere_uebergangen(tmp_path):
    dokument, gemeldet = liste_lesen(tmp_path, "Kapitel;Entfällt;Kennung;Titel\n4.2;;LH-017;Alarm\n;;;\n")
    assert gemeldet == [] and [(e.kennung, e.titel) for e in dokument.eintraege] == [("LH-017", "Alarm")]


# [utest~test_fehlerhafte_liste_wird_mit_datei_und_zeile_gemeldet~1->req~KUN-0002~1]
@pytest.mark.parametrize(
    "inhalt, zeile, grund",
    [
        (None, 0, "nicht gefunden"),
        ("Kennung;Titel\nLH-001;Überhitzung\n".encode("cp1252"), 2, "nicht in UTF-8"),
        ("Nummer;Titel\nLH-001;A\n", 1, "ohne Spalte „Kennung“"),
        ("Kennung;Titel\nLH-001;A\n;B\n", 3, "leere Kennung"),
        ("Kennung;Titel\nLH-001;A\nLH-002;B\nLH-001;C\n", 4, "LH-001 doppelt (zuerst in Zeile 2)"),
    ],
    ids=["fehlt", "kein-utf8", "ohne-spalte", "leer", "doppelt"],
)
def test_fehlerhafte_liste_wird_mit_datei_und_zeile_gemeldet(tmp_path, inhalt, zeile, grund):
    if inhalt is None:
        dokument, gemeldet = kundendokument.lies(einstellung(), tmp_path, tmp_path / "nachweis.toml")
    else:
        dokument, gemeldet = liste_lesen(tmp_path, inhalt)
    (befund,) = gemeldet
    assert dokument is None
    assert befund.datei == tmp_path / "kunde" / "lastenheft.csv" and befund.zeile == zeile and grund in befund.text
    # Über die Prüfung: Sie scheitert und nennt Datei und Zeile.
    wurzel = projekt(tmp_path, anforderung_neu("req~SAF-0001~1", "Alarm"), liste=None)
    ergebnis = pruefung.pruefe_projekt(wurzel, falsches_oft(aspec(("SAF-0001", "1")), "ok - 1 total", 0))
    assert not ergebnis.ok and any("lastenheft.csv" in b and grund in b for b in ergebnis.befunde)


# ---------------------------------------------------------------- KUN-0003: Abgleich


def projekt(tmp_path: Path, *bloecke: str, liste: str | None = LISTE, mit_abschnitt: bool = True) -> Path:
    """Projekt mit Legende, Spezifikation und – wenn ``mit_abschnitt`` – Abschnitt [kundendokument]. ``liste=None``
    lässt eine vorhandene Liste stehen."""
    (tmp_path / "openspec/specs/logger").mkdir(parents=True, exist_ok=True)
    (tmp_path / "openspec/specs/logger/spec.md").write_text(spec_md(*bloecke, name="logger"), encoding="utf-8")
    toml = '[kuerzel]\nSAF = "Safety"\nFNC = "Funktion"\n'
    if mit_abschnitt:
        toml += '\n[kundendokument]\nname = "Lastenheft Muster GmbH"\nliste = "kunde/lastenheft.csv"\n'
    (tmp_path / "nachweis.toml").write_text(toml, encoding="utf-8")
    if liste is not None:
        (tmp_path / "kunde").mkdir(exist_ok=True)
        (tmp_path / "kunde/lastenheft.csv").write_text(liste, encoding="utf-8")
    return tmp_path


def pruefe(wurzel: Path, *kennungen_: str) -> pruefung.Ergebnis:
    return pruefung.pruefe_projekt(wurzel, falsches_oft(aspec(*((k, "1") for k in kennungen_)), "ok - 1 total", 0))


# [utest~test_kundenkennung_fehlt_in_der_liste~1->req~KUN-0003~1]
def test_kundenkennung_fehlt_in_der_liste(tmp_path):
    wurzel = projekt(tmp_path, anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-071"))
    ergebnis = pruefe(wurzel, "SAF-0001")
    assert not ergebnis.ok
    assert any("SAF-0001" in b and "LH-071" in b and "steht nicht im Kundendokument" in b for b in ergebnis.befunde)


# [utest~test_entfallene_kennung_aufgegriffen~1->req~KUN-0003~1]
def test_entfallene_kennung_aufgegriffen(tmp_path):
    wurzel = projekt(tmp_path, anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-001, LH-002"))
    ergebnis = pruefe(wurzel, "SAF-0001")
    assert not ergebnis.ok
    (befund,) = [b for b in ergebnis.befunde if "LH-001" in b]
    assert "SAF-0001" in befund and "Kapitelüberschrift ohne eigene Anforderung" in befund


# [utest~test_nicht_aufgegriffen_ist_ein_hinweis~1->req~KUN-0003~1]
def test_nicht_aufgegriffen_ist_ein_hinweis(tmp_path):
    wurzel = projekt(tmp_path, anforderung_neu("req~SAF-0001~1", "Alarm"))
    ergebnis = pruefe(wurzel, "SAF-0001")
    assert ergebnis.ok and ergebnis.befunde == []
    (hinweis,) = ergebnis.hinweise
    assert "LH-002 (Temperaturalarm)" in hinweis
    assert "von keiner Anforderung aufgegriffen" in hinweis and "LH-001" not in hinweis  # LH-001 entfällt


# [utest~test_ohne_abschnitt_kein_abgleich~1->req~KUN-0003~1]
def test_ohne_abschnitt_kein_abgleich(tmp_path):
    wurzel = projekt(tmp_path, anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-999"), mit_abschnitt=False)
    ergebnis = pruefe(wurzel, "SAF-0001")
    assert ergebnis.ok and ergebnis.befunde == [] and ergebnis.hinweise == []


# ---------------------------------------------------------------- Zuordnung und Ergebnis


def zeile(kurz: str, ergebnis: str, *kunde: str, intern: bool = False) -> matrix.Zeile:
    bereich = {"SAF": "Safety", "FNC": "Funktion"}[kurz[:3]]
    return matrix.Zeile(f"req~{kurz}", "1", f"Titel {kurz}", ("Test",), (), ergebnis, bereich=bereich,
                        kundenkennungen=kunde, intern=intern)


DOKUMENT = kundendokument.Kundendokument("Lastenheft Muster GmbH", Path("kunde/lastenheft.csv"), (
    kundendokument.Eintrag("LH-017", "Alarm bei Übertemperatur", zeile=2),
    kundendokument.Eintrag("LH-003", "Einleitung", "Kapitelüberschrift ohne eigene Anforderung", zeile=3),
    kundendokument.Eintrag("LH-002", "Temperaturalarm", zeile=4),
))


def mit_kunde(zeilen: list[matrix.Zeile], dokument=DOKUMENT, s: Stand = SAUBER) -> matrix.Matrix:
    m = matrix.Matrix(s, zeilen)
    m.kundendokument = kundendokument.abdeckung(dokument, m.zeilen) if dokument is not None else None
    return m


# [utest~test_ungünstigstes_ergebnis_der_aufgreifenden_anforderungen~1->req~KUN-0006~1]
def test_ungünstigstes_ergebnis_der_aufgreifenden_anforderungen():
    m = mit_kunde([zeile("SAF-0001", matrix.ERFUELLT, "LH-017"), zeile("SAF-0002", matrix.NICHT_GEPRUEFT, "LH-017")])
    (lh017, lh003, lh002) = m.kundendokument.zeilen
    assert lh017.anforderungen == ("req~SAF-0001~1", "req~SAF-0002~1") and lh017.ergebnis == matrix.NICHT_GEPRUEFT
    assert (lh003.ergebnis, lh003.eintrag.entfaellt) == (kundendokument.ENTFAELLT, "Kapitelüberschrift ohne eigene Anforderung")
    assert lh002.ergebnis == kundendokument.NICHT_AUFGEGRIFFEN and lh002.anforderungen == ()
    # Die ganze Reihenfolge: jedes Paar ergibt das ungünstigere.
    e = kundendokument.Eintrag("X")
    for i, schlechter in enumerate(kundendokument.RANG):
        for besser in kundendokument.RANG[i:]:
            assert kundendokument.ergebnis(e, [besser, schlechter]) == schlechter


# ---------------------------------------------------------------- KUN-0004: offen, aber abnahmefähig


# [utest~test_nicht_aufgegriffen_urteil_im_pruefzeugnis~1->req~KUN-0004~1]
def test_nicht_aufgegriffen_urteil_im_pruefzeugnis(tmp_path):
    m = mit_kunde([zeile("SAF-0001", matrix.ERFUELLT, "LH-017")])
    assert m.offene() == [] and [z.eintrag.kennung for z in m.nicht_aufgegriffen()] == ["LH-002"]
    datei = pdf.schreibe(pruefzeugnis.bericht(m, PROJEKT, [], __version__), tmp_path / "p.pdf")
    deckblatt = pdf_seiten(datei)[0]
    assert "Anforderungen nicht abgeschlossen" in deckblatt and "abgeschlossen" not in deckblatt.replace("nicht abgeschlossen", "")
    assert "LH-002 Temperaturalarm – Kennung des Kundendokuments" in deckblatt and "nicht aufgegriffen" in deckblatt
    # Das Abnahmeprotokoll zählt ebenso.
    protokoll = pdf_seiten(dokumente.schreibe_abnahme(m, PROJEKT, [], tmp_path / "a.pdf"))[0]
    assert "Anforderungen nicht abgeschlossen" in protokoll and "LH-002" in protokoll


# [utest~test_entfallene_kennung_laesst_abgeschlossen~1->req~KUN-0004~1]
def test_entfallene_kennung_laesst_abgeschlossen(tmp_path):
    m = mit_kunde([zeile("SAF-0001", matrix.ERFUELLT, "LH-017"), zeile("SAF-0002", matrix.ERFUELLT, "LH-002")])
    assert not m.nicht_abgeschlossen()
    deckblatt = pdf_seiten(pdf.schreibe(pruefzeugnis.bericht(m, PROJEKT, [], __version__), tmp_path / "p.pdf"))[0]
    assert "Alle 2 Anforderungen abgeschlossen" in deckblatt and "nicht aufgegriffen" not in deckblatt


# [utest~test_abnahmefaehig_trotz_nicht_aufgegriffener_kennung~1->req~KUN-0004~1]
def test_abnahmefaehig_trotz_nicht_aufgegriffener_kennung(tmp_path):
    from nachweis import freigaben

    m = mit_kunde([zeile("SAF-0001", matrix.ERFUELLT, "LH-017")])
    vorbehalte = generator.vorbehalte(SAUBER, [freigaben.Baseline("baseline/1.0", "abc123def456")])
    assert vorbehalte == [] and m.nicht_abgeschlossen()
    deckblatt = pdf_seiten(pdf.schreibe(pruefzeugnis.bericht(m, PROJEKT, vorbehalte, __version__), tmp_path / "p.pdf"))[0]
    assert "Abnahmefähiger Stand" in deckblatt and "Anforderungen nicht abgeschlossen" in deckblatt


# [utest~test_streng_und_ci_scheitern_an_nicht_aufgegriffener_kennung~1->req~KUN-0004~1]
def test_streng_und_ci_scheitern_an_nicht_aufgegriffener_kennung(git_repo, tmp_path, monkeypatch, capsys):
    from nachweis import ablauf
    from nachweis.__main__ import main
    from test_ablauf import CACHE

    monkeypatch.setenv("NACHWEIS_CACHE", str(CACHE))
    monkeypatch.setattr(ablauf, "validiere_openspec", lambda wurzel: 0)
    wurzel = projekt_mit_kundendokument(git_repo, "Kennung;Titel;Entfällt\nLH-017;Genauigkeit;\nLH-018;Anzeige;\n")
    liste = tmp_path / "anhang.txt"

    assert main(["pruefen", "--wurzel", str(wurzel)]) == 0  # pruefen besteht, nennt LH-018 als Hinweis
    assert "LH-018 (Anzeige)" in capsys.readouterr().out
    assert main(["abnahme", "--wurzel", str(wurzel)]) == 0
    assert main(["abnahme", "--wurzel", str(wurzel), "--streng"]) == 1
    assert "nicht aufgegriffen (offen):\n  - LH-018 (Anzeige)" in capsys.readouterr().out
    assert main(["ci", "--wurzel", str(wurzel), "--release-anhang", str(liste)]) == 1
    assert liste.read_bytes() == b""
    gruende = capsys.readouterr().out.split("Kein Release-Anhang:\n", 1)[1]
    assert "  - 1 Kennung(en) des Kundendokuments nicht aufgegriffen: LH-018" in gruende
    assert "Schritt fehlgeschlagen" not in gruende

    # Gegenprobe: LH-018 entfällt mit Grund – nichts mehr offen, das Release bekommt die Dokumente.
    git_repo.schreibe("kunde/lastenheft.csv", "Kennung;Titel;Entfällt\nLH-017;Genauigkeit;\nLH-018;Anzeige;Gerät ohne Anzeige\n")
    git_repo.commit("LH-018 entfällt")
    assert main(["ci", "--wurzel", str(wurzel), "--release-anhang", str(liste)]) == 0
    assert [Path(z).name for z in liste.read_text(encoding="utf-8").splitlines()][:2] == ["pruefzeugnis.pdf", "pruefzeugnis.json"]


def projekt_mit_kundendokument(git_repo: GitRepo, liste: str) -> Path:
    """Projekt ohne Software, FNC-0001 greift LH-017 auf; Baseline baseline/1.0 mit Freigabedatensatz."""
    from hilfen import messprotokoll
    from nachweis import grundausstattung

    wurzel = git_repo.wurzel
    grundausstattung.lege_an(wurzel, ohne_code=True)
    spec = wurzel / "openspec/specs/beispiel/spec.md"
    text = spec.read_text(encoding="utf-8").replace("Verbindlichkeit: MUST\n", "Verbindlichkeit: MUST\n\nKundenkennung: LH-017\n", 1)
    git_repo.schreibe("openspec/specs/beispiel/spec.md", text)
    toml = (wurzel / "nachweis.toml").read_text(encoding="utf-8")
    git_repo.schreibe("nachweis.toml", toml + '\n[kundendokument]\nname = "Lastenheft"\nliste = "kunde/lastenheft.csv"\n')
    git_repo.schreibe("kunde/lastenheft.csv", liste)
    git_repo.schreibe("nachweis/nachweise/mp-01.toml", messprotokoll("req~FNC-0001~1"))
    git_repo.commit("Projekt mit Kundendokument")
    freigegeben = git_repo.git("rev-parse", "--short=12", "HEAD").strip()
    git_repo.schreibe("nachweis/freigaben/baseline-1.0-unterschrieben.pdf", "Platzhalter\n")
    git_repo.schreibe(
        "nachweis/freigaben/baseline-1.0.toml",
        f'baseline = "baseline/1.0"\ncommit = "{freigegeben}"\ndatum = 2026-12-14\n'
        'freigegeben_von = "M. Muster"\ndokument = "baseline-1.0-unterschrieben.pdf"\n',
    )
    git_repo.commit("Freigabe baseline/1.0")
    git_repo.git("tag", "-a", "baseline/1.0", "-m", "Freigabe", freigegeben)
    return wurzel


# ---------------------------------------------------------------- KUN-0005: neben der eigenen Kennung


def dokumente_als_text(
    ordner: Path, anforderungen: list[kennungen.Anforderung], zeilen: list[matrix.Zeile], dokument
) -> dict[str, str]:
    ordner.mkdir(parents=True, exist_ok=True)
    m = mit_kunde(zeilen, dokument)
    abdeckung = kundendokument.abdeckung_der_freigabe(dokument, anforderungen) if dokument is not None else None
    bereiche = {"SAF": "Safety", "FNC": "Funktion"}
    return {
        "Freigabe": pdf_text(dokumente.schreibe_freigabe(
            anforderungen, SAUBER, "baseline/1.0", PROJEKT, ordner / "f.pdf", bereiche=bereiche, kundendokument=abdeckung
        )),
        "Abnahmeprotokoll": pdf_text(dokumente.schreibe_abnahme(m, PROJEKT, [], ordner / "a.pdf")),
        "Nachweismatrix": pdf_text(ausgabe.schreibe_pdf(m, ordner / "m.pdf", projekt=PROJEKT)),
        "Prüfzeugnis": pdf_text(pdf.schreibe(pruefzeugnis.bericht(m, PROJEKT, [], __version__, anforderungen), ordner / "p.pdf")),
    }


# [utest~test_kundenkennungen_neben_der_eigenen_in_allen_vier_dokumenten~1->req~KUN-0005~1]
def test_kundenkennungen_neben_der_eigenen_in_allen_vier_dokumenten(tmp_path):
    anforderungen = lies(
        anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-017, LH-018"),
        anforderung_neu("req~FNC-0001~1", "Messgenauigkeit"),
    )
    # Beide offen, damit das Abnahmeprotokoll sie unter den offenen Punkten nennt.
    zeilen = [zeile("FNC-0001", matrix.NICHT_GEPRUEFT), zeile("SAF-0001", matrix.NICHT_ERFUELLT, "LH-017", "LH-018")]
    for name, text in dokumente_als_text(tmp_path, anforderungen, zeilen, None).items():
        stelle = text.index("SAF-0001 Rev. 1")
        assert "LH-017, LH-018" in text[stelle:stelle + 120], name
        # Ohne Kundenkennung bleibt die Angabe leer: bis zur nächsten Anforderung kein „Kunde“.
        bei_fnc = text[text.index("FNC-0001 Rev. 1"):]
        bei_fnc = bei_fnc.split("SAF-0001 Rev. 1")[0]
        assert "Kunde" not in bei_fnc, name


# [utest~test_kundenkennung_in_der_aenderungsliste~1->req~KUN-0005~1]
def test_kundenkennung_in_der_aenderungsliste(tmp_path):
    alt = lies(anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-017"),
               anforderung_neu("req~SAF-0009~1", "Alt", kundenkennung="LH-009"))
    neu = lies(anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-017, LH-018"),
               anforderung_neu("req~SAF-0002~1", "Quittieren", kundenkennung="LH-002"))
    a = aenderungen.vergleiche(alt, neu, "baseline/1.0", "HEAD")
    text = pdf_text(dokumente.schreibe_freigabe(neu, SAUBER, "baseline/1.1", PROJEKT, tmp_path / "f.pdf", a))
    liste = text[text.index("Änderungen gegenüber baseline/1.0"):]
    assert "SAF-0002 Kunde LH-002 Rev. 1 Quittieren" in liste  # neu
    assert "SAF-0009 Kunde LH-009 Rev. 1 Alt" in liste  # entfallen, mit der Kennung des alten Stands
    assert "SAF-0001 Kunde LH-017 -> LH-017, LH-018 Rev. 1 Alarm" in liste  # Zuordnung geändert, Revision gleich


# ---------------------------------------------------------------- KUN-0006: Zuordnung im Prüfzeugnis


# [utest~test_zuordnung_im_pruefzeugnis_entfallen_und_nicht_aufgegriffen~1->req~KUN-0006~1]
def test_zuordnung_im_pruefzeugnis_entfallen_und_nicht_aufgegriffen(tmp_path):
    m = mit_kunde([zeile("SAF-0001", matrix.ERFUELLT, "LH-017"), zeile("SAF-0002", matrix.NICHT_GEPRUEFT, "LH-017")])
    daten = pruefzeugnis.bericht(m, PROJEKT, [], __version__)
    assert daten["kundendokument"] == {
        "name": "Lastenheft Muster GmbH",
        "kennungen": [
            {"kennung": "LH-017", "titel": "Alarm bei Übertemperatur", "entfaellt": "",
             "anforderungen": ["req~SAF-0001~1", "req~SAF-0002~1"], "ergebnis": "nicht geprüft"},
            {"kennung": "LH-003", "titel": "Einleitung", "entfaellt": "Kapitelüberschrift ohne eigene Anforderung",
             "anforderungen": [], "ergebnis": "entfällt"},
            {"kennung": "LH-002", "titel": "Temperaturalarm", "entfaellt": "", "anforderungen": [],
             "ergebnis": "nicht aufgegriffen"},
        ],
    }
    text = pdf_text(pdf.schreibe(daten, tmp_path / "p.pdf"))
    abschnitt = text[text.index("Kundendokument: Lastenheft Muster GmbH"):]
    stellen = [abschnitt.index(k) for k in ("LH-017", "LH-003", "LH-002")]
    assert stellen == sorted(stellen)  # Reihenfolge der Liste
    assert "LH-017 Alarm bei Übertemperatur SAF-0001 Rev. 1 SAF-0002 Rev. 1 nicht geprüft" in abschnitt
    assert "LH-003 Einleitung Grund: Kapitelüberschrift ohne eigene Anforderung entfällt" in abschnitt
    assert "LH-002 Temperaturalarm – nicht aufgegriffen" in abschnitt


# [utest~test_zuordnung_im_auszug_unveraendert~1->req~KUN-0006~1]
def test_zuordnung_im_auszug_unveraendert(tmp_path):
    m = mit_kunde([zeile("SAF-0001", matrix.ERFUELLT, "LH-017"), zeile("FNC-0001", matrix.NICHT_GEPRUEFT, intern=True)])
    voll = pruefzeugnis.bericht(m, PROJEKT, [], __version__)
    auszug = pruefzeugnis.bericht(m, PROJEKT, [], __version__, interne=False)
    assert auszug["auszug"] and auszug["kundendokument"] == voll["kundendokument"]

    def abschnitt(daten, name):
        text = pdf_text(pdf.schreibe(daten, tmp_path / name))
        return text[text.index("Kundendokument: "):].split("Begründete Abweichungen")[0]

    assert abschnitt(auszug, "auszug.pdf") == abschnitt(voll, "voll.pdf")


# [utest~test_ohne_liste_kein_abschnitt_im_pruefzeugnis~1->req~KUN-0006~1]
def test_ohne_liste_kein_abschnitt_im_pruefzeugnis(tmp_path):
    daten = pruefzeugnis.bericht(mit_kunde([zeile("SAF-0001", matrix.ERFUELLT, "LH-017")], None), PROJEKT, [], __version__)
    assert daten["kundendokument"] is None
    assert "Kundendokument" not in pdf_text(pdf.schreibe(daten, tmp_path / "p.pdf"))


def test_fehlerhafte_liste_im_lauf_ohne_zuordnung_mit_hinweis(tmp_path):
    wurzel = projekt(tmp_path, anforderung_neu("req~SAF-0001~1", "Alarm"), liste="Nummer\nLH-001\n")
    m = generator._mit_kundendokument(matrix.Matrix(SAUBER, []), wurzel, pruefung.lies_konfiguration(wurzel))
    assert m.kundendokument is None and m.hinweise == [generator.LISTE_FEHLERHAFT]


# ---------------------------------------------------------------- KUN-0007: Abdeckung im Freigabedokument


# [utest~test_abdeckung_im_freigabedokument~1->req~KUN-0007~1]
def test_abdeckung_im_freigabedokument(tmp_path):
    anforderungen = lies(
        anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-017"),
        anforderung_neu("req~SAF-0002~1", "Quittieren", kundenkennung="LH-017"),
    )
    abdeckung = kundendokument.abdeckung_der_freigabe(DOKUMENT, anforderungen)
    datei = dokumente.schreibe_freigabe(
        anforderungen, SAUBER, "baseline/1.0", PROJEKT, tmp_path / "f.pdf", kundendokument=abdeckung
    )
    assert datei.is_file()  # erzeugt, obwohl LH-002 nicht aufgegriffen ist
    text = pdf_text(datei)
    abschnitt = text[text.index("Kundendokument: Lastenheft Muster GmbH"):]
    assert "LH-017 Alarm bei Übertemperatur SAF-0001 Rev. 1 SAF-0002 Rev. 1" in abschnitt
    entfaellt, offen = abschnitt.split("Entfällt", 1)[1].split("Nicht aufgegriffen", 1)
    assert "LH-003 Einleitung Kapitelüberschrift ohne eigene Anforderung" in entfaellt and "LH-002" not in entfaellt
    assert "LH-002 Temperaturalarm" in offen.split("SAF-0001 Rev. 1")[0]


def test_freigabe_im_projekt_mit_kundendokument(git_repo, tmp_path):
    from nachweis import stand

    wurzel = projekt_mit_kundendokument(git_repo, "Kennung;Titel;Entfällt\nLH-017;Genauigkeit;\nLH-018;Anzeige;\n")
    datei, _, _ = generator.freigabe(wurzel, stand.git_lauf(wurzel), "baseline/1.0", tmp_path / "aus")
    text = pdf_text(datei)
    assert "Kundendokument: Lastenheft" in text and "LH-017 Genauigkeit FNC-0001 Rev. 1" in text
    assert "Kunde LH-017" in text


def test_zuordnung_mit_gleichem_eintrag_doppelt_in_matrix_ignoriert_entfallene():
    m = mit_kunde([zeile("SAF-0001", matrix.ERFUELLT, "LH-003")])  # pruefen meldet das; die Zuordnung bleibt „entfällt“
    assert m.kundendokument.zeilen[1].ergebnis == kundendokument.ENTFAELLT and m.kundendokument.zeilen[1].anforderungen == ()



# ---------------------------------------------------------------- KUN-0008, KUN-0009: Bewusst nicht übernommen (1.7.0)

NICHT_UEBERNOMMEN = "Kennung;Vorgabe;Grund\nLH-002;Akustischer Alarm zusätzlich zur Anzeige;spätere Phase\n"


def mit_nicht_uebernommen(tmp_path: Path, inhalt: str | bytes | None, mit_liste: bool = True) -> Path:
    """Projekt mit Liste (LH-001 entfällt, LH-002 greift SAF-0001 auf) und Schlüssel nicht_uebernommen; ``inhalt=None``
    legt die Datei nicht an."""
    wurzel = projekt(tmp_path, anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-002"))
    if not mit_liste:
        (wurzel / "nachweis.toml").write_text(
            '[kuerzel]\nSAF = "Safety"\n\n[kundendokument]\nname = "Lastenheft Muster GmbH"\n', encoding="utf-8"
        )
    toml = (wurzel / "nachweis.toml").read_text(encoding="utf-8")
    (wurzel / "nachweis.toml").write_text(toml + 'nicht_uebernommen = "kunde/nicht-uebernommen.csv"\n', encoding="utf-8")
    if inhalt is not None:
        datei = wurzel / "kunde/nicht-uebernommen.csv"
        datei.parent.mkdir(exist_ok=True)
        datei.write_bytes(inhalt if isinstance(inhalt, bytes) else inhalt.encode("utf-8"))
    return wurzel


def befunde_zur_datei(ergebnis: pruefung.Ergebnis) -> list[str]:
    return [b for b in ergebnis.befunde if "nicht-uebernommen.csv" in b or "nicht_uebernommen" in b]


# [utest~test_nicht_uebernommen_mit_kennung_ohne_befund~1->req~KUN-0008~1]
def test_nicht_uebernommen_mit_kennung_ohne_befund(tmp_path):
    ergebnis = pruefe(mit_nicht_uebernommen(tmp_path, NICHT_UEBERNOMMEN), "SAF-0001")
    assert ergebnis.ok and ergebnis.befunde == []


# [utest~test_nicht_uebernommen_ohne_kennung_ohne_befund~1->req~KUN-0008~1]
def test_nicht_uebernommen_ohne_kennung_ohne_befund(tmp_path):
    wurzel = mit_nicht_uebernommen(tmp_path, "Kennung;Vorgabe;Grund\n;Schnittstelle zum Altsystem;nicht Teil des Auftrags\n")
    assert pruefe(wurzel, "SAF-0001").befunde == []
    konfig = pruefung.lies_konfiguration(wurzel)
    dokument, _ = kundendokument.lies(konfig.kundendokument, wurzel, wurzel / "nachweis.toml")
    assert dokument.nicht_uebernommen == (
        kundendokument.Vorgabe("", "Schnittstelle zum Altsystem", "nicht Teil des Auftrags", 2),
    )


# [utest~test_nicht_uebernommen_unbekannte_kennung~1->req~KUN-0008~1]
def test_nicht_uebernommen_unbekannte_kennung(tmp_path):
    ergebnis = pruefe(mit_nicht_uebernommen(tmp_path, "Kennung;Vorgabe;Grund\nLH-099;Export;später\n"), "SAF-0001")
    (befund,) = befunde_zur_datei(ergebnis)
    assert "kunde/nicht-uebernommen.csv:2:" in befund and "LH-099" in befund
    assert not ergebnis.ok


# [utest~test_nicht_uebernommen_grund_fehlt~1->req~KUN-0008~1]
def test_nicht_uebernommen_grund_fehlt(tmp_path):
    ergebnis = pruefe(mit_nicht_uebernommen(tmp_path, "Kennung;Vorgabe;Grund\nLH-002;Export;\n;;Grund ohne Vorgabe\n"), "SAF-0001")
    gemeldet = befunde_zur_datei(ergebnis)
    assert any(":2:" in b and "kein Grund" in b for b in gemeldet)
    assert any(":3:" in b and "leere Vorgabe" in b for b in gemeldet)
    assert not ergebnis.ok


# [utest~test_nicht_uebernommen_fehlerhafte_datei~1->req~KUN-0008~1]
@pytest.mark.parametrize("inhalt, teil", [
    (None, "nicht gefunden"),
    ("Kennung;Vorgabe\nLH-002;Export\n", "Spalte „Grund“"),
    ("Kennung;Grund\nLH-002;später\n", "Spalte „Vorgabe“"),
    ("Kennung;Vorgabe;Grund\nLH-002;Übergröße;später\n".encode("cp1252"), "nicht in UTF-8"),
])
def test_nicht_uebernommen_fehlerhafte_datei(tmp_path, inhalt, teil):
    ergebnis = pruefe(mit_nicht_uebernommen(tmp_path, inhalt), "SAF-0001")
    (befund,) = befunde_zur_datei(ergebnis)
    assert teil in befund and not ergebnis.ok


# [utest~test_nicht_uebernommen_ohne_liste~1->req~KUN-0008~1]
def test_nicht_uebernommen_ohne_liste(tmp_path):
    ergebnis = pruefe(mit_nicht_uebernommen(tmp_path, NICHT_UEBERNOMMEN, mit_liste=False), "SAF-0001")
    assert any("nicht_uebernommen, aber keine Liste" in b for b in ergebnis.befunde) and not ergebnis.ok


def freigabe_mit(tmp_path: Path, vorgaben) -> str:
    anforderungen = lies(anforderung_neu("req~SAF-0001~1", "Alarm", kundenkennung="LH-017"))
    dokument = kundendokument.Kundendokument("Lastenheft Muster GmbH", DOKUMENT.datei, DOKUMENT.eintraege, vorgaben)
    abdeckung = kundendokument.abdeckung_der_freigabe(dokument, anforderungen)
    datei = dokumente.schreibe_freigabe(anforderungen, SAUBER, "baseline/1.0", PROJEKT, tmp_path / "f.pdf", kundendokument=abdeckung)
    return pdf_text(datei)


# [utest~test_bewusst_nicht_uebernommen_im_freigabedokument~1->req~KUN-0009~1]
def test_bewusst_nicht_uebernommen_im_freigabedokument(tmp_path):
    text = freigabe_mit(tmp_path, (
        kundendokument.Vorgabe("LH-017", "Akustischer Alarm zusätzlich zur Anzeige", "spätere Phase", 2),
        kundendokument.Vorgabe("", "Schnittstelle zum Altsystem", "nicht Teil des Auftrags", 3),
    ))
    # Erste Baseline: keine Änderungen, der Teil steht trotzdem da – nach „Nicht aufgegriffen“, in der Reihenfolge der Datei.
    assert "Änderungen gegenüber" not in text
    teil = text[text.index(dokumente.NICHT_UEBERNOMMEN):]
    assert text.index("Nicht aufgegriffen") < text.index(dokumente.NICHT_UEBERNOMMEN)
    assert dokumente.NICHT_UEBERNOMMEN_SATZ in teil
    assert "LH-017 Akustischer Alarm zusätzlich zur Anzeige spätere Phase" in teil
    assert "– Schnittstelle zum Altsystem nicht Teil des Auftrags" in teil
    assert teil.index("LH-017 Akustischer") < teil.index("Schnittstelle zum Altsystem")


# [utest~test_bewusst_nicht_uebernommen_leer_und_ohne_schluessel~1->req~KUN-0009~1]
def test_bewusst_nicht_uebernommen_leer_und_ohne_schluessel(tmp_path):
    leer = freigabe_mit(tmp_path / "leer", ())
    assert "Keine." in leer[leer.index(dokumente.NICHT_UEBERNOMMEN):]
    assert dokumente.NICHT_UEBERNOMMEN not in freigabe_mit(tmp_path / "ohne", None)


# [utest~test_bewusst_nicht_uebernommen_im_projekt~1->req~KUN-0009~1]
def test_bewusst_nicht_uebernommen_im_projekt(git_repo, tmp_path):
    from nachweis import stand

    wurzel = projekt_mit_kundendokument(git_repo, "Kennung;Titel;Entfällt\nLH-017;Genauigkeit;\n")
    toml = (wurzel / "nachweis.toml").read_text(encoding="utf-8")
    git_repo.schreibe("nachweis.toml", toml + 'nicht_uebernommen = "kunde/nicht-uebernommen.csv"\n')
    git_repo.schreibe("kunde/nicht-uebernommen.csv", "Kennung;Vorgabe;Grund\nLH-017;Anzeige in Fahrenheit;spätere Phase\n")
    datei, _, _ = generator.freigabe(wurzel, stand.git_lauf(wurzel), "baseline/1.0", tmp_path / "aus")
    text = pdf_text(datei)
    assert "LH-017 Anzeige in Fahrenheit spätere Phase" in text[text.index(dokumente.NICHT_UEBERNOMMEN):]
