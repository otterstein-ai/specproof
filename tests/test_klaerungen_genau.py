"""Genaue Tests zu ``klaerungen``: ganze Ergebnisse und Befunde im Wortlaut, ohne den Umweg über ein Projekt. Abgeleitet
aus Mutanten, die kein anderer Test bemerkt hat (#24)."""

import datetime as dt
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from hilfen import gezeichnet
from nachweis import dokumente, kennungen, klaerungen
from nachweis.klaerungen import Einstellung, Frist, Liste, Punkt
from nachweis.matrix import Matrix
from nachweis.pfade import NEU
from nachweis.stand import Stand

DATEI = Path("docs/klaerungen.md")
KONFIG = Path("nachweis.toml")
KOPF = "| Nr | Art | Punkt | Bezug | Zuständig | Frist | Status | Antwort |\n|---|---|---|---|---|---|---|---|\n"
PFLICHT = "Nr, Art, Punkt, Zuständig und Status"
HEUTE = dt.date(2027, 1, 15)


def punkt(nr: str = "K-1", art: str = "Frage", status: str = "offen", **angaben) -> Punkt:
    return Punkt(nr, art, **{"punkt": "Wer?", "zustaendig": "Muster GmbH", **angaben}, status=status)


def liste(*punkte: Punkt) -> Liste:
    return Liste(DATEI, punkte)


def tag(jahr: int, monat: int, tag_: int) -> Frist:
    return Frist("x", dt.date(jahr, monat, tag_))


def texte(befunde: list[kennungen.Befund]) -> list[tuple[str, int, str]]:
    return [(b.datei.name, b.zeile, b.text) for b in befunde]


# ---------------------------------------------------------------- Konfiguration und Tabelle


# [utest~test_abschnitt_der_klaerungen~1->req~KLA-0001~1, req~KLA-0004~1]
@pytest.mark.parametrize("abschnitt, erwartet", [
    (None, None),
    (7, Einstellung("", None, "[klaerungen] ist kein Abschnitt")),
    ({}, Einstellung("", None, "")),
    ({"datei": " a.md ", "beteiligte": [" Muster   GmbH ", " ", "Wir"]}, Einstellung("a.md", ("Muster GmbH", "Wir"), "")),
    ({"datei": "a.md", "beteiligte": []}, Einstellung("a.md", (), "")),
    *(({"datei": 5, "beteiligte": b}, Einstellung(
        "5", None, '[klaerungen] beteiligte ist keine Liste von Namen (beteiligte = ["Muster GmbH", "Auftragnehmer"])'
    )) for b in ("Muster GmbH", ["Muster GmbH", 7])),
])
def test_abschnitt_der_klaerungen(abschnitt, erwartet):
    assert klaerungen.aus_toml({} if abschnitt is None else {"klaerungen": abschnitt}) == erwartet


# [utest~test_anleitung_ohne_klaerungsliste~1->req~EIN-0005~5]
def test_anleitung_ohne_klaerungsliste():
    assert klaerungen.einrichten(NEU) == (
        'Keine Klärungsliste eingerichtet. In nachweis.toml einen Abschnitt [klaerungen] mit datei = "nachweis/klaerungen.md" '
        "eintragen und dort eine Tabelle mit den Spalten Nr, Art, Punkt, Zuständig und Status anlegen (nachweis/konventionen.md "
        "Abschnitt 14)."
    )


@pytest.mark.parametrize("zeile, zellen", [
    ("  | a |  b   c | d\\|e |  ", ["a", "b c", "d|e"]), ("a | b", ["a", "b"]), ("| a | b", ["a", "b"]), ("a | b |", ["a", "b"]),
    ("| a \\|", ["a |"]), ("|", [""]), ("||", [""]), ("| | |", ["", ""]), ("a", ["a"]),
])
def test_zellen_einer_zeile(zeile, zellen):
    assert klaerungen._zellen(zeile) == zellen


# [utest~test_tabellen_einer_datei~1->req~KLA-0001~1]
def test_tabellen_einer_datei():
    """Eine Tabelle hat Kopf- und Trennzeile und endet mit der ersten Zeile ohne Strich; Zeilennummern zählen ab 1."""
    t = klaerungen._Tabelle
    text = "| A | B |\n|---|:---:|\n| 1 | 2 |\n  | 3 |\nText\n| kein | Kopf |\n| C |\n| :---: |\n\n| D |\n|---|\n| E |\n|---|\n| F |"
    assert klaerungen._tabellen(text) == [
        t(["A", "B"], 1, [(3, ["1", "2"]), (4, ["3"])]), t(["C"], 7, []), t(["D"], 10, [(12, ["E"]), (13, ["---"]), (14, ["F"])]),
    ]
    assert klaerungen._tabellen("") == [] and klaerungen._tabellen("| A |") == []


# ---------------------------------------------------------------- Einträge


# [utest~test_schreibweisen_der_frist~1->req~KLA-0005~1]
@pytest.mark.parametrize("text, erwartet, anzeige", [
    ("", Frist(), ""),
    ("2027-1-5", Frist("2027-1-5", dt.date(2027, 1, 5)), "05.01.2027"),
    ("5.12.2027", Frist("5.12.2027", dt.date(2027, 12, 5)), "05.12.2027"),
    ("baseline/1.0", Frist("baseline/1.0", None, "baseline/1.0"), "baseline/1.0"),
    ("nach dem Audit", Frist("nach dem Audit"), "nach dem Audit"),
])
def test_schreibweisen_der_frist(text, erwartet, anzeige):
    assert klaerungen.lies_frist(text) == erwartet and erwartet.anzeige == anzeige


# [utest~test_liste_der_klaerungen_im_ganzen~1->req~KLA-0001~1, req~KLA-0002~1, req~KLA-0005~1]
def test_liste_der_klaerungen_im_ganzen():
    """Die erste Tabelle mit allen Pflichtspalten zählt; Groß- und Kleinschreibung von Art und Status ist gleich."""
    text = (
        f"| Nr | Art |\n|---|---|\n| X | Y |\n\n{KOPF}"
        "| K-1 | frage | Wer?  Wann? | A-1, ,  K 2 | Muster GmbH | 2027-01-05 | OFFEN | |\n"
        "| | | | | | | | |\n"
        "| K-2 | Annahme | So. | | Wir | baseline/1.0 | geklärt | ja\\|nein |\n"
        "| K-3 | Zulieferung | Gerät | | Wir | | entfällt | nein |\n"
        "| K-4 | Widerspruch | A oder B | | Wir | bald | offen |\n\n"
        "| Nr | Art | Punkt | Zuständig | Status |\n|---|---|---|---|---|\n| K-9 | Frage | ? | Wir | offen |\n"
    )
    gelesen, befunde = klaerungen.lies_text(text, DATEI)
    assert befunde == []
    assert gelesen == Liste(DATEI, (
        Punkt("K-1", "Frage", "Wer? Wann?", "Muster GmbH", "offen", ("A-1", "K 2"), Frist("2027-01-05", dt.date(2027, 1, 5)), "", 7),
        Punkt("K-2", "Annahme", "So.", "Wir", "geklärt", (), Frist("baseline/1.0", None, "baseline/1.0"), "ja|nein", 9),
        Punkt("K-3", "Zulieferung", "Gerät", "Wir", "entfällt", (), Frist(), "nein", 10),
        Punkt("K-4", "Widerspruch", "A oder B", "Wir", "offen", (), Frist("bald"), "", 11),
    ))
    assert gelesen.offene() == [gelesen.punkte[0], gelesen.punkte[3]] and gelesen.punkt("K-2") == gelesen.punkte[1]
    assert [p.abgeschlossen for p in gelesen.punkte] == [False, True, True, False] and gelesen.punkt("K-9") is None


# [utest~test_befunde_der_eintraege_im_wortlaut~1->req~KLA-0001~1, req~KLA-0002~1, req~KLA-0005~1]
def test_befunde_der_eintraege_im_wortlaut():
    """Jeder Mangel jeder Zeile, auch mehrere in einer; der Punkt bleibt mit seinen Angaben in der Liste."""
    gelesen, befunde = klaerungen.lies_text(
        KOPF + "| K-1 | Bitte | | | | 2027-02-30 | wartet | |\n| | | Wer? | | Wir | | | |\n"
        "| K-1 | Frage | Wer? | | Wir | 31.4.2027 | geklärt | |\n| K-1 | Frage | Wer? | | Wir | | entfällt | |\n", DATEI,
    )
    assert [(b.zeile, b.text) for b in befunde] == [
        (3, "K-1: Art „Bitte“ unbekannt – erlaubt sind Frage, Annahme, Widerspruch, Zulieferung"),
        (3, "K-1: Status „wartet“ unbekannt – erlaubt sind offen, geklärt, entfällt"),
        (3, "K-1: leerer Punkt"), (3, "K-1: kein Zuständiger"), (3, "K-1: Frist 2027-02-30 ist kein gültiges Datum"),
        (4, "leere Nummer"), (4, "Zeile 4: leere Art"), (4, "Zeile 4: leerer Status"),
        (5, "K-1: Nummer K-1 doppelt (zuerst in Zeile 3)"),
        (5, "K-1: Status geklärt ohne Antwort – die Antwort oder den Grund mit Quelle eintragen"),
        (5, "K-1: Frist 31.4.2027 ist kein gültiges Datum"),
        (6, "K-1: Nummer K-1 doppelt (zuerst in Zeile 3)"),
        (6, "K-1: Status entfällt ohne Antwort – die Antwort oder den Grund mit Quelle eintragen"),
    ]
    assert {b.datei for b in befunde} == {DATEI}
    assert gelesen.punkte[0] == Punkt("K-1", "Bitte", "", "", "wartet", (), Frist("2027-02-30"), "", 3)
    assert gelesen.punkte[1] == Punkt("", "", "Wer?", "Wir", "", zeile=4)


# [utest~test_befunde_der_datei_im_wortlaut~1->req~KLA-0001~1]
def test_befunde_der_datei_im_wortlaut(tmp_path):
    def lies(inhalt: bytes | None = None, einstellung: Einstellung = Einstellung("k.md")):
        if inhalt is not None:
            (tmp_path / "k.md").write_bytes(inhalt)
        gelesen, befunde = klaerungen.lies(einstellung, tmp_path, KONFIG)
        return gelesen, texte(befunde)

    konfig = ("nachweis.toml", 0, '[klaerungen] nennt keine Datei (datei = "…")')
    assert lies() == (None, [("k.md", 0, "Klärungsliste nicht gefunden")])
    assert lies(einstellung=Einstellung("")) == (None, [konfig])
    assert lies(einstellung=Einstellung("", fehler="Fehler")) == (None, [("nachweis.toml", 0, "Fehler"), konfig])
    assert lies(einstellung=Einstellung("k.md", fehler="Fehler"))[1][0] == ("nachweis.toml", 0, "Fehler")
    assert lies(b"a\nb\n\xff") == (None, [("k.md", 3, "Klärungsliste ist nicht in UTF-8 gespeichert")])
    assert lies(b"Text") == (None, [("k.md", 0, f"keine Tabelle gefunden – erwartet ist eine Tabelle mit den Spalten {PFLICHT}")])
    falsch = ("k.md", 2, f"Tabelle ohne Spalte „Art“ und „Status“ – erwartet sind die Spalten {PFLICHT}")
    assert lies("\n| Nr | Punkt | Zuständig |\n|---|---|---|\n\n| A |\n|---|\n".encode()) == (None, [falsch])
    gut = f"\ufeff{KOPF}| K-1 | Frage | Wer? | | Wir | | offen | |\n| | Frage | Wer? | | Wir | | offen | |\n".encode()
    gelesen, befunde = lies(gut, Einstellung("k.md", fehler="Fehler"))
    assert befunde == [("nachweis.toml", 0, "Fehler"), ("k.md", 4, "leere Nummer")]
    assert gelesen.datei == tmp_path / "k.md" and [p.nr for p in gelesen.punkte] == ["K-1", ""]


# ---------------------------------------------------------------- Bezüge und Beteiligte


# [utest~test_befunde_der_bezuege_im_wortlaut~1->req~KLA-0003~1]
def test_befunde_der_bezuege_im_wortlaut():
    bezuege = ("A-1", "K-7", "req~A-1~2", "req~B-1~1", "X")
    alle = liste(punkt(bezug=bezuege, zeile=5), punkt("", bezug=("Y",), zeile=6))
    voll = (5, "K-1: Bezug req~A-1~2 ohne req~ und Revision schreiben: A-1")

    def weder(zeile: int, name: str, bezug: str) -> tuple[int, str]:
        return zeile, f"{name}: Bezug {bezug} ist weder eine Anforderung noch eine Kennung des Kundendokuments"

    def keine(zeile: int, name: str, bezug: str) -> tuple[int, str]:
        return zeile, f"{name}: Bezug {bezug} ist keine Anforderung; ohne Kundendokument gelten nur Kurznamen wie SAF-0001"

    def befunde(kunden: set[str] | None) -> list[tuple[int, str]]:
        gemeldet = klaerungen.pruefe_bezuege(alle, {"A-1": "Alarm"}, kunden)
        assert {b.datei for b in gemeldet} <= {DATEI}
        return [(b.zeile, b.text) for b in gemeldet]

    assert befunde({"K-7"}) == [voll, weder(5, "K-1", "req~B-1~1"), weder(5, "K-1", "X"), weder(6, "Zeile 6", "Y")]
    assert befunde(set()) == [
        keine(5, "K-1", "K-7"), voll, keine(5, "K-1", "req~B-1~1"), keine(5, "K-1", "X"), keine(6, "Zeile 6", "Y"),
    ]
    assert befunde(None) == []


# [utest~test_befunde_der_beteiligten_im_wortlaut~1->req~KLA-0004~1]
def test_befunde_der_beteiligten_im_wortlaut():
    alle = liste(punkt(zeile=5), punkt("K-2", zustaendig="Muster  GmbH"), punkt("K-3", zustaendig=""), punkt("K-4", zustaendig="Wir", zeile=8))
    text = "K-4: Zuständig „Wir“ steht nicht in [klaerungen] beteiligte (erlaubt: „Muster GmbH“, „Labor“)"
    assert klaerungen.pruefe_beteiligte(alle, ("Muster GmbH", "Labor")) == [kennungen.Befund(DATEI, 8, text)]
    assert klaerungen.pruefe_beteiligte(alle, None) == []
    alle = liste(punkt(zeile=5))
    text = "K-1: Zuständig „Muster GmbH“ steht nicht in [klaerungen] beteiligte (erlaubt: keine)"
    assert klaerungen.pruefe_beteiligte(alle, ()) == [kennungen.Befund(DATEI, 5, text)]


# [utest~test_alle_befunde_zusammen~1->req~KLA-0001~1, req~KLA-0003~1, req~KLA-0004~1]
def test_alle_befunde_zusammen(tmp_path):
    (tmp_path / "k.md").write_text(KOPF + "| K-1 | Frage | | A-1, A-2, K-7, X | Wir | | offen | |\n", encoding="utf-8")
    anforderungen = [
        kennungen.Anforderung(DATEI, 1, "Alarm", ("req~A-1~1",), True), kennungen.Anforderung(DATEI, 1, "B", ("req~A-2~1", "req~C~1"), True),
    ]
    assert klaerungen.titel_der_anforderungen(anforderungen) == {"A-1": "Alarm"}
    einstellung = Einstellung("k.md", ("Muster GmbH",))
    gelesen, befunde = klaerungen.lies_und_pruefe(einstellung, tmp_path, KONFIG, anforderungen, {"K-7"})
    weder = "ist weder eine Anforderung noch eine Kennung des Kundendokuments"
    assert gelesen.punkte[0].bezug == ("A-1", "A-2", "K-7", "X")
    assert [b.text for b in befunde] == [
        "K-1: leerer Punkt", f"K-1: Bezug A-2 {weder}", f"K-1: Bezug X {weder}",
        "K-1: Zuständig „Wir“ steht nicht in [klaerungen] beteiligte (erlaubt: „Muster GmbH“)",
    ]
    fehlt = klaerungen.lies_und_pruefe(replace(einstellung, datei="fehlt.md"), tmp_path, KONFIG, anforderungen, set())
    assert (fehlt[0], texte(fehlt[1])) == (None, [("fehlt.md", 0, "Klärungsliste nicht gefunden")])


# ---------------------------------------------------------------- Fristen und Annahmen


# [utest~test_zustand_und_hinweis_im_wortlaut~1->req~KLA-0005~1]
def test_zustand_und_hinweis_im_wortlaut():
    """Am Tag der Frist ist noch Zeit; nur offene Punkte sind überfällig oder verstrichen."""
    eins, zwei = Frist("baseline/1.0", baseline="baseline/1.0"), Frist("baseline/2.0", baseline="baseline/2.0")
    alle = [
        punkt("K-1", frist=tag(2027, 1, 14)), punkt("K-2", frist=tag(2027, 1, 15)), punkt("K-3", frist=eins), punkt("K-4", frist=zwei),
        punkt("K-5"), punkt("K-6", status="geklärt", frist=tag(2027, 1, 1)),
    ]
    assert [klaerungen.zustand(p, HEUTE, {"baseline/1.0"}) for p in alle] == ["überfällig", "", "verstrichen", "", "", ""]
    beide = (
        "Klärungsliste: 2 offene Punkte mit verstrichener Frist – K-1 überfällig seit 14.01.2027 (Muster GmbH); K-3 verstrichen: "
        "baseline/1.0 ist schon freigegeben (Muster GmbH)."
    )
    assert klaerungen.hinweise_zu_fristen(liste(*alle), HEUTE, {"baseline/1.0"}) == [beide]
    einer = "Klärungsliste: 1 offener Punkt mit verstrichener Frist – K-1 überfällig seit 14.01.2027 (Muster GmbH)."
    assert klaerungen.hinweise_zu_fristen(liste(*alle), HEUTE, set()) == [einer]
    assert klaerungen.hinweise_zu_fristen(liste(*alle[1:]), HEUTE, set()) == []


# [utest~test_bestaetigte_annahmen_im_wortlaut~1->req~KLA-0010~1]
def test_bestaetigte_annahmen_im_wortlaut():
    """Je Annahme zählt die erste Baseline; wer heute fehlt, geklärt oder keine Annahme mehr ist, bleibt außen vor."""
    def a(nr: str, art: str = "Annahme", status: str = "offen") -> Punkt:
        return punkt(nr, art, status)

    heute = liste(a("K-1"), a("K-2"), a("K-3", status="geklärt"), a("K-4", "Frage"), a("K-5"), a("K-6"))
    eins = liste(a("K-0"), a("K-3"), a("K-4"), a("K-5", "Frage"), a("K-6", status="entfällt"), a("K-1"))
    zwei = liste(a("K-1"), a("K-2"))
    assert klaerungen.hinweise_zu_annahmen(heute, [("baseline/1.0", eins), ("baseline/2.0", zwei)]) == [
        f"Klärungsliste: Annahme {nr} ist mit der Freigabe von {b} bestätigt – Status auf geklärt setzen, Antwort „bestätigt mit der "
        f"Freigabe von {b}“" for nr, b in (("K-1", "baseline/1.0"), ("K-2", "baseline/2.0"))
    ]


# [utest~test_liste_zu_einem_frueheren_stand~1->req~KLA-0010~1, req~KLA-0011~1]
def test_liste_zu_einem_frueheren_stand():
    inhalte = {
        "gut:nachweis.toml": '[klaerungen]\ndatei = "docs\\\\k.md"\n', "gut:docs/k.md": KOPF + "| K-1 | Frage | Wer? | | Wir | | offen | |\n",
        "anders:sub/nachweis.toml": '[klaerungen]\ndatei = "k.md"\n', "anders:k.md": KOPF,
        "kaputt:nachweis.toml": "[", "ohne:nachweis.toml": "", "leer:nachweis.toml": "[klaerungen]\n",
        "fehlt:nachweis.toml": '[klaerungen]\ndatei = "k.md"\n', "tabelle:nachweis.toml": '[klaerungen]\ndatei = "k.md"\n', "tabelle:k.md": "",
    }
    aufrufe: list[list[str]] = []

    def git(args: list[str]) -> subprocess.CompletedProcess:
        aufrufe.append(args)
        inhalt = inhalte.get(args[1])
        return subprocess.CompletedProcess(args, 0 if inhalt is not None else 128, inhalt or "", "")

    gelesen = klaerungen.liste_im_stand(git, "gut")
    assert gelesen == Liste(Path("docs/k.md"), (Punkt("K-1", "Frage", "Wer?", "Wir", "offen", zeile=3),))
    assert aufrufe == [["show", "gut:nachweis.toml"], ["show", "gut:docs/k.md"]]
    assert klaerungen.liste_im_stand(git, "anders", "sub/nachweis.toml") == Liste(Path("k.md"), ())
    for stand in ("unbekannt", "kaputt", "ohne", "leer", "fehlt", "tabelle"):
        assert klaerungen.liste_im_stand(git, stand) is None, stand


# ---------------------------------------------------------------- Übersicht und Freigabe


# [utest~test_reihenfolge_der_uebersicht~1->req~KLA-0006~1]
def test_reihenfolge_der_uebersicht():
    """Überfällige und verstrichene zuerst, dann Datum, Baseline, freier Text, ohne Frist und zuletzt die Nummer."""
    eins, zwei, drei = (Frist(b, baseline=b) for b in ("baseline/1.0", "baseline/2.0", "baseline/3.0"))
    alle = liste(
        punkt("K-10"), punkt("k-9"), punkt("K-1", status="geklärt"), punkt("T-2", frist=Frist("Übergabe")), punkt("T-1", frist=Frist("audit")),
        punkt("B-3", frist=drei), punkt("B-2", frist=zwei), punkt("D-2", frist=tag(2027, 12, 1)), punkt("D-1", frist=tag(2027, 2, 1)),
        punkt("V-1", frist=eins), punkt("V-2", frist=tag(2026, 1, 1)), punkt("Z-1", zustaendig="wir"), punkt("Y-1", zustaendig="Labor"),
        punkt("X-1", zustaendig="Muster  GmbH", frist=tag(2027, 3, 1)),
    )
    muster = ["V-2", "V-1", "D-1", "X-1", "D-2", "B-2", "B-3", "T-1", "T-2", "k-9", "K-10"]

    def namen(beteiligte: tuple[str, ...] | None) -> list[tuple[str, list[str]]]:
        return [(n, [p.nr for p in x]) for n, x in klaerungen.gruppen(alle, HEUTE, {"baseline/1.0"}, beteiligte)]

    assert namen(None) == [("Labor", ["Y-1"]), ("Muster GmbH", muster), ("wir", ["Z-1"])]
    assert namen(("wir", "Muster GmbH")) == [("wir", ["Z-1"]), ("Muster GmbH", muster), ("Labor", ["Y-1"])]
    nummern = liste(*(punkt(nr) for nr in ("A", "10", "A-2", "9", "A-10")))
    assert [p.nr for p in klaerungen.gruppen(nummern, HEUTE, set())[0][1]] == ["9", "10", "A", "A-2", "A-10"]


@pytest.mark.parametrize("name, datei", [
    ("Muster GmbH", "klaerungen-muster-gmbh.pdf"), ("Übergrößen & Söhne ä", "klaerungen-uebergroessen-soehne-ae.pdf"),
    (" (Wir) ", "klaerungen-wir.pdf"), ("???", "klaerungen-ohne-namen.pdf"),
])
def test_dateiname_der_uebersicht(name, datei):
    assert klaerungen.dateiname(name) == datei


# [utest~test_teile_des_freigabedokuments~1->req~KLA-0008~1, req~KLA-0010~1, req~KLA-0011~1]
def test_teile_des_freigabedokuments():
    eins = Frist("baseline/1.0", baseline="baseline/1.0")
    faellig, weiter, annahme = punkt("K-1", frist=eins), punkt("K-2", "Zulieferung"), punkt("K-3", "Annahme", frist=eins)
    alt, neu, fremd = punkt("K-4", status="geklärt"), punkt("K-5", status="entfällt"), punkt("K-6", "Annahme", "geklärt")
    alle = liste(faellig, weiter, annahme, alt, neu, fremd, punkt("K-7", status="wartet"))
    teil = klaerungen.Freigabeteil((faellig,), (annahme,), (weiter,), (alt, neu, fremd), "")
    assert klaerungen.fuer_freigabe(alle, "baseline/1.0") == teil and teil.offen == 2
    assert klaerungen.fuer_freigabe(alle, "baseline/1.0", "baseline/0.9") == teil, "ohne Liste zur vorigen Baseline"
    vorige = liste(alt, replace(neu, status="offen"))
    assert klaerungen.fuer_freigabe(alle, "baseline/1.0", vorige_liste=vorige) == teil
    seit = klaerungen.fuer_freigabe(alle, "baseline/1.0", "baseline/0.9", vorige)
    assert seit == replace(teil, geklaert=(neu, fremd), seit="baseline/0.9")


# [utest~test_satz_der_ersten_seite~1->req~KLA-0008~1, req~KLA-0010~1]
@pytest.mark.parametrize("faellig, weitere, annahmen, satz", [
    (0, 0, 0, "Keine offenen Klärungen."),
    (0, 1, 1, "1 offene Klärung. 1 Annahme gilt mit dieser Freigabe als bestätigt."),
    (1, 2, 2, "3 offene Klärungen, davon 1 vor dieser Freigabe fällig. 2 Annahmen gelten mit dieser Freigabe als bestätigt."),
])
def test_satz_der_ersten_seite(faellig, weitere, annahmen, satz):
    p = punkt()
    assert klaerungen.satz_der_ersten_seite(klaerungen.Freigabeteil((p,) * faellig, (p,) * annahmen, (p,) * weitere, ())) == satz


# [utest~test_schmale_spalten_der_klaerungen_brechen_kein_wort~1->req~KLA-0008~1, req~KLA-0012~1]
def test_schmale_spalten_der_klaerungen_brechen_kein_wort(tmp_path):
    """Jede Art und eine Frist wie „baseline/1.10“ stehen in jeder Tabelle in einer Zeile."""
    s = Stand("baseline/1.10", "a1b2c3d4e5f6", "2026-12-14T09:00:00+01:00", entwurf=False)
    offen = tuple(punkt(f"K-{n}", art, frist=Frist("baseline/1.10", baseline="baseline/1.10")) for n, art in enumerate(klaerungen.ARTEN))
    geklaert = tuple(punkt(f"K-{n}", art, "geklärt", antwort="Ja.") for n, art in enumerate(klaerungen.ARTEN, start=10))
    freigabe = dokumente.schreibe_freigabe(
        [], s, "baseline/1.10", dokumente.Projekt("P"), tmp_path / "f.pdf", klaerungen=klaerungen.Freigabeteil(offen, (), (), geklaert)
    )
    abnahme = dokumente.schreibe_abnahme(Matrix(s, []), dokumente.Projekt("P"), [], tmp_path / "a.pdf", klaerungen=list(offen))
    for datei, tabellen in ((freigabe, 2), (abnahme, 1)):
        texte = [f[1] for f in gezeichnet(datei)]
        assert [texte.count(art) for art in klaerungen.ARTEN] == [tabellen] * 4
        assert texte.count("baseline/1.10") == 4
