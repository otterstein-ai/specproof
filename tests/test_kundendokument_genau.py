"""Genaue Tests zu ``kundendokument``: ganze Ergebnisse und Befunde im Wortlaut, ohne den Umweg über ein Projekt.
Abgeleitet aus Mutanten, die kein anderer Test bemerkt hat (#24)."""

from pathlib import Path

import pytest

from hilfen import anforderung_neu, spec_md
from nachweis import kennungen, kundendokument, matrix
from nachweis.kundendokument import Abdeckung, Einstellung, Eintrag, Kundendokument, Vorgabe, Zuordnung

SPEZIFIKATION = Path("openspec/specs/t/spec.md")
KONFIG = Path("nachweis.toml")
NICHT_UTF8 = "ist nicht in UTF-8 gespeichert – in Excel als „CSV UTF-8 (durch Trennzeichen getrennt)“ speichern"


def lies(ordner: Path, inhalt: str | bytes | None = None, weg: str | None = None, /, **einstellung: str):
    """(Kundendokument, [(Datei, Zeile, Text) je Befund]) aus einer Liste und den nicht übernommenen Vorgaben."""
    for name, text in (("lh.csv", inhalt), ("weg.csv", weg)):
        if text is not None:
            (ordner / name).write_bytes(text if isinstance(text, bytes) else text.encode())
    angaben = {"name": "Lastenheft", "liste": "lh.csv", "nicht_uebernommen": "weg.csv" if weg is not None else "", **einstellung}
    dokument, befunde = kundendokument.lies(Einstellung(**angaben), ordner, KONFIG)
    return dokument, [(b.datei.name, b.zeile, b.text) for b in befunde]


# ---------------------------------------------------------------- Lesen


# [utest~test_abschnitt_der_konfiguration~1->req~KUN-0002~1, req~KUN-0008~1]
@pytest.mark.parametrize("abschnitt, erwartet", [
    (None, None),
    ("Lastenheft", Einstellung("", "", "")),
    ({}, Einstellung("", "", "")),
    ({"name": " Lastenheft ", "liste": " lh.csv ", "nicht_uebernommen": " weg.csv "}, Einstellung("Lastenheft", "lh.csv", "weg.csv")),
    ({"name": 7, "liste": 8, "nicht_uebernommen": 9}, Einstellung("7", "8", "9")),
])
def test_abschnitt_der_konfiguration(abschnitt, erwartet):
    assert kundendokument.aus_toml({} if abschnitt is None else {"kundendokument": abschnitt}) == erwartet


# [utest~test_liste_im_ganzen~1->req~KUN-0002~1, req~KUN-0008~1]
@pytest.mark.parametrize("umbruch, vorspann", [("\n", ""), ("\r\n", "\ufeff"), ("\r", "")])
def test_liste_im_ganzen(tmp_path, umbruch, vorspann):
    """Spalten nach Namen, Zeilennummern der Datei, leere Zeilen und „;;“ fallen weg, zu kurze Zeilen sind erlaubt."""
    liste = ["Bemerkung; Entfällt ;Kennung;;Titel", "x;;K-1;y;  Ein   Titel ", "", ";;;;", ' ;Kapitel;K-2;;"zwei', 'Zeilen"', ";;K-3"]
    weg = ["Grund;Vorgabe;Kennung", "später;Export;K-2", "zu teuer;Farbe"]
    dokument, befunde = lies(tmp_path, vorspann + umbruch.join(liste), umbruch.join(weg))
    assert befunde == []
    assert dokument == Kundendokument(
        "Lastenheft", tmp_path / "lh.csv",
        (Eintrag("K-1", "Ein Titel", "", 2), Eintrag("K-2", "zwei Zeilen", "Kapitel", 6), Eintrag("K-3", "", "", 7)),
        (Vorgabe("K-2", "Export", "später", 2), Vorgabe("", "Farbe", "zu teuer", 3)),
    )
    assert dokument.eintrag("K-3") == Eintrag("K-3", "", "", 7) and dokument.eintrag("K-9") is None
    assert lies(tmp_path, "Kennung\nK-1\n") == (Kundendokument("Lastenheft", tmp_path / "lh.csv", (Eintrag("K-1", zeile=2),)), [])


# [utest~test_befunde_der_liste_im_wortlaut~1->req~KUN-0002~1]
@pytest.mark.parametrize("liste, befunde", [
    (None, [(0, "Liste des Kundendokuments nicht gefunden")]),
    ("Kennung;Titel\nK-1;Größe\n".encode("cp1252"), [(2, f"Liste des Kundendokuments {NICHT_UTF8}")]),
    ("", [(1, "Kopfzeile ohne Spalte „Kennung“ (gefunden: keine); erwartet ist Kennung;Titel;Entfällt mit Semikolon")]),
    ("Nr;; Titel \nK-1;;A\n", [
        (1, "Kopfzeile ohne Spalte „Kennung“ (gefunden: „Nr“, „Titel“); erwartet ist Kennung;Titel;Entfällt mit Semikolon"),
    ]),
    ("Kennung\nK-1\n" + "x" * 140_000, [(3, "keine gültige CSV-Datei (field larger than field limit (131072))")]),
    ("Kennung;Titel\nK-1;A\n;B\nK-1;C\nK-1;D\n;E\n", [
        (3, "leere Kennung"), (4, "Kennung K-1 doppelt (zuerst in Zeile 2)"), (5, "Kennung K-1 doppelt (zuerst in Zeile 2)"),
        (6, "leere Kennung"),
    ]),
])
def test_befunde_der_liste_im_wortlaut(tmp_path, liste, befunde):
    assert lies(tmp_path, liste) == (None, [("lh.csv", *b) for b in befunde])


# [utest~test_befunde_der_einstellung_im_wortlaut~1->req~KUN-0002~1, req~KUN-0008~1]
def test_befunde_der_einstellung_im_wortlaut(tmp_path):
    name = ("nachweis.toml", 0, '[kundendokument] nennt keinen Namen (name = "…")')
    liste = ("nachweis.toml", 0, '[kundendokument] nennt keine Liste (liste = "…")')
    beide = (
        "nachweis.toml", 0,
        '[kundendokument] nennt nicht_uebernommen, aber keine Liste (liste = "…"); ohne Liste lassen sich die Kennungen '
        "nicht prüfen",
    )
    assert lies(tmp_path, name="", liste="") == (None, [name, liste])
    assert lies(tmp_path, liste="", nicht_uebernommen="weg.csv") == (None, [beide])
    assert lies(tmp_path, name="") == (None, [name, ("lh.csv", 0, "Liste des Kundendokuments nicht gefunden")])
    assert lies(tmp_path, "Kennung\nK-1\n", name="") == (None, [name])


# [utest~test_befunde_der_vorgaben_im_wortlaut~1->req~KUN-0008~1]
@pytest.mark.parametrize("weg, befunde", [
    ("Kennung;Titel\n", [
        (1, "Kopfzeile ohne Spalte „Vorgabe“ und „Grund“ (gefunden: „Kennung“, „Titel“); erwartet ist Kennung;Vorgabe;Grund mit "
            "Semikolon"),
    ]),
    ("Kennung;Vorgabe;Grund\nK-1;;\nK-9;Farbe;später\n", [
        (2, "leere Vorgabe"), (2, "kein Grund – ohne Grund ist es keine Entscheidung, sondern eine Lücke"),
        (3, "Kennung K-9 steht nicht in der Liste des Kundendokuments"),
    ]),
])
def test_befunde_der_vorgaben_im_wortlaut(tmp_path, weg, befunde):
    assert lies(tmp_path, "Kennung\nK-1\n", weg) == (None, [("weg.csv", *b) for b in befunde])
    assert lies(tmp_path, ";\n", weg)[1][0][0] == "lh.csv", "ohne lesbare Liste bleibt es bei deren Befund"
    beide = [("lh.csv", 3, "Kennung K-1 doppelt (zuerst in Zeile 2)"), *(("weg.csv", *b) for b in befunde)]
    assert lies(tmp_path, "Kennung\nK-1\nK-1\n", weg) == (None, beide)


def test_vorgaben_nicht_gefunden(tmp_path):
    text = "Datei der nicht übernommenen Vorgaben nicht gefunden"
    assert lies(tmp_path, "Kennung\nK-1\n", nicht_uebernommen="fehlt.csv") == (None, [("fehlt.csv", 0, text)])


# ---------------------------------------------------------------- Abgleich und Ergebnis

DOKUMENT = Kundendokument(
    "Lastenheft", Path("kunde/lh.csv"),
    (Eintrag("K-1", "Farben"), Eintrag("K-2", "Kapitel", "nur Überschrift"), Eintrag("K-3"), Eintrag("K-4", "Ton")),
    (Vorgabe("", "Farbe", "zu teuer", 2),),
)


def anforderungen(*bloecke: str) -> list[kennungen.Anforderung]:
    return kennungen.lies_anforderungen(spec_md(*bloecke), SPEZIFIKATION)


# [utest~test_abgleich_im_wortlaut~1->req~KUN-0003~1]
def test_abgleich_im_wortlaut():
    """Jede Kundenkennung wird geprüft, auch nach einer fehlerhaften; eine entfallene zählt nicht als offen."""
    a, b, c = alle = anforderungen(
        anforderung_neu("req~A-1~1", "A", kundenkennung="K-9, K-2, K-1"),
        anforderung_neu("req~B-1~1", "B", kundenkennung="K-8").replace("`req~B-1~1`", "`req~B-1~1` `req~B-2~1`"),
        anforderung_neu("req~C-1~1", "C", kundenkennung="K-4"),
    )
    befunde, offen = kundendokument.abgleich(DOKUMENT, alle)
    assert befunde == [
        kennungen.Befund(SPEZIFIKATION, x.zeile, text) for x, text in (
            (a, "Anforderung A-1~1: Kundenkennung K-9 steht nicht im Kundendokument „Lastenheft“ (lh.csv)"),
            (a, "Anforderung A-1~1: Kundenkennung K-2 entfällt laut Kundendokument „Lastenheft“ (Grund: nur Überschrift) – Zeile "
                "Kundenkennung oder Liste anpassen"),
            (b, "Anforderung „B“: Kundenkennung K-8 steht nicht im Kundendokument „Lastenheft“ (lh.csv)"),
        )
    ]
    assert offen == [Eintrag("K-3")]


# [utest~test_hinweis_im_wortlaut~1->req~KUN-0003~1]
def test_hinweis_im_wortlaut():
    ende = ". Bis zur Abnahme aufgreifen oder in der Liste mit Grund als entfallen markieren."
    beginn = "Kundendokument „Lastenheft“: "
    zwei = [Eintrag("K-1", "Farben"), Eintrag("K-3")]
    mitte = " von keiner Anforderung aufgegriffen – "
    assert kundendokument.hinweis(DOKUMENT, zwei) == f"{beginn}2 Kennungen{mitte}K-1 (Farben), K-3{ende}"
    assert kundendokument.hinweis(DOKUMENT, zwei[1:]) == f"{beginn}1 Kennung{mitte}K-3{ende}"


# [utest~test_unguenstigstes_ergebnis_zaehlt~1->req~KUN-0006~1]
def test_unguenstigstes_ergebnis_zaehlt():
    rang = [matrix.NICHT_ERFUELLT, matrix.NICHT_GEPRUEFT, matrix.BEGRUENDET, matrix.OPTIONAL, matrix.ERFUELLT]
    for i, schlecht in enumerate(rang):
        assert kundendokument.ergebnis(Eintrag("K"), rang[:i - 1:-1] if i else rang[::-1]) == schlecht
    assert kundendokument.ergebnis(Eintrag("K"), [*rang, "unbekannt"]) == "unbekannt"
    assert kundendokument.ergebnis(Eintrag("K"), []) == "nicht aufgegriffen"
    assert kundendokument.ergebnis(Eintrag("K", entfaellt="Grund"), rang) == "entfällt"


# [utest~test_abdeckung_im_ganzen~1->req~KUN-0004~1, req~KUN-0006~1, req~KUN-0007~1, req~KUN-0009~1]
def test_abdeckung_im_ganzen():
    def zeile(name: str, ergebnis: str, *kunde: str) -> matrix.Zeile:
        return matrix.Zeile(f"req~{name}", "2", name, (), (), ergebnis, kundenkennungen=kunde)

    zeilen = [zeile("A-1", matrix.ERFUELLT, "K-1", "K-2"), zeile("B-1", matrix.NICHT_GEPRUEFT, "K-1", "K-3"), zeile("C-1", matrix.ERFUELLT)]
    k1, k2, k3, k4 = DOKUMENT.eintraege
    ab = kundendokument.abdeckung(DOKUMENT, zeilen)
    assert ab == Abdeckung("Lastenheft", (
        Zuordnung(k1, ("req~A-1~2", "req~B-1~2"), "nicht geprüft"), Zuordnung(k2, (), "entfällt"),
        Zuordnung(k3, ("req~B-1~2",), "nicht geprüft"), Zuordnung(k4, (), "nicht aufgegriffen"),
    ))
    assert ab.nicht_aufgegriffen() == [ab.zeilen[3]] and ab.entfallen() == [ab.zeilen[1]]

    freigabe = kundendokument.abdeckung_der_freigabe(DOKUMENT, anforderungen(
        anforderung_neu("req~A-1~2", "A", kundenkennung="K-1, K-2"), anforderung_neu("req~B-1~2", "B", kundenkennung="K-1"),
        anforderung_neu("req~C-1~2", "C", kundenkennung="K-3").replace("`req~C-1~2`", "`req~C-1~2` `req~D-1~1`"),
    ))
    assert freigabe == Abdeckung("Lastenheft", (
        Zuordnung(k1, ("req~A-1~2", "req~B-1~2"), ""), Zuordnung(k2, (), "entfällt"), Zuordnung(k3, (), "nicht aufgegriffen"),
        Zuordnung(k4, (), "nicht aufgegriffen"),
    ), DOKUMENT.nicht_uebernommen)
