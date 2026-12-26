"""Glossar (ab 1.15.0): Tabelle lesen und prüfen, Begriffe und ihre Änderungen im Freigabedokument."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from hilfen import anforderung_neu, pdf_seiten, pdf_text, spec_md
from nachweis import __main__, dokumente, generator, glossar, grundausstattung, kennungen, pruefung, stand
from nachweis.glossar import Aenderungen, Begriff, Betroffen, Einstellung, Geaendert, Glossar
from nachweis.stand import Stand
from test_aenderungen import freigegeben
from test_pruefung import aspec, falsches_oft

DATEI = Path("docs/glossar.md")
KONFIG = Path("nachweis.toml")
KOPF = "| Begriff | Bedeutung | Kundenwort | Bezug |\n|---|---|---|---|\n"
ALARM = "| Alarm | Die Leuchte ist rot. | Warnung | SAF-0001 |"
NORMAL = "| Normalbetrieb | Das Gerät misst, und es besteht kein Alarm. | | |"


def mit_zeilen(*zeilen: str) -> str:
    return KOPF + "".join(z + "\n" for z in zeilen)


def lies(text: str) -> Glossar:
    gelesen, befunde = glossar.lies_text(text, DATEI)
    assert befunde == []
    return gelesen


def projekt(wurzel: Path, text: str | bytes | None, abschnitt: str | None = 'datei = "docs/glossar.md"\n',
            kundendokument: bool = False, revision: int = 1) -> Path:
    """Projekt mit SAF-0001 und FNC-0001, Abschnitt [glossar] und – wenn ``text`` – dem Glossar."""
    (wurzel / "openspec/specs/logger").mkdir(parents=True, exist_ok=True)
    (wurzel / "openspec/specs/logger/spec.md").write_text(spec_md(
        anforderung_neu(f"req~SAF-0001~{revision}", "Alarm bei Übertemperatur", kundenkennung="LH-017" if kundendokument else ()),
        anforderung_neu("req~FNC-0001~1", "Messgenauigkeit"),
        name="logger",
    ), encoding="utf-8")
    toml = '[projekt]\nname = "Temperaturlogger"\n\n[kuerzel]\nSAF = "Safety"\nFNC = "Funktion"\n'
    if kundendokument:
        toml += '\n[kundendokument]\nname = "Lastenheft"\nliste = "kunde/lastenheft.csv"\n'
        (wurzel / "kunde").mkdir(exist_ok=True)
        (wurzel / "kunde/lastenheft.csv").write_text("Kennung;Titel;Entfällt\nLH-017;Alarm laut Lastenheft;\n", encoding="utf-8")
    if abschnitt is not None:
        toml += "\n[glossar]\n" + abschnitt
    (wurzel / "nachweis.toml").write_text(toml, encoding="utf-8")
    if text is not None:
        (wurzel / "docs").mkdir(exist_ok=True)
        (wurzel / "docs/glossar.md").write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
    return wurzel


def pruefe(wurzel: Path) -> pruefung.Ergebnis:
    return pruefung.pruefe_projekt(wurzel, falsches_oft(aspec(("SAF-0001", "1"), ("FNC-0001", "1")), "ok - 2 total", 0))


# ---------------------------------------------------------------- GLO-0001: Tabelle lesen


# [utest~test_glossar_lesen~1->req~GLO-0001~1]
def test_glossar_lesen(tmp_path):
    wurzel = projekt(tmp_path, f"# Begriffe\n\nWas die Wörter hier heißen.\n\n{mit_zeilen(ALARM, NORMAL)}\nText danach.\n")
    konfig = pruefung.lies_konfiguration(wurzel)
    gelesen, befunde = pruefung.pruefe_glossar(wurzel, konfig, kennungen.sammle(wurzel / konfig.spezifikationen), set())
    assert befunde == []
    assert gelesen == Glossar(wurzel / "docs/glossar.md", (
        Begriff("Alarm", "Die Leuchte ist rot.", "Warnung", ("SAF-0001",), 7),
        Begriff("Normalbetrieb", "Das Gerät misst, und es besteht kein Alarm.", "", (), 8),
    ))


# [utest~test_glossar_andere_reihenfolge_und_weitere_spalten~1->req~GLO-0001~1]
def test_glossar_andere_reihenfolge_und_weitere_spalten():
    text = (
        "| Nr | Sache |\n|---|---|\n| 1 | eine andere Tabelle |\n\n"
        "| Quelle | Bezug | Bedeutung | Kundenwort | Begriff |\n|---|---|---|---|---|\n"
        "| Lastenheft S. 4 | SAF-0001, ,  LH-1 | rot  \\| blinkt | Warnung | Alarm |\n"
    )
    assert lies(text).begriffe == (Begriff("Alarm", "rot | blinkt", "Warnung", ("SAF-0001", "LH-1"), 7),)
    nur_pflicht = "| Bedeutung | Begriff |\n|---|---|\n| rot | Alarm |\n"
    assert lies(nur_pflicht).begriffe == (Begriff("Alarm", "rot", "", (), 3),)


# [utest~test_ohne_abschnitt_kein_glossar~1->req~GLO-0001~1]
def test_ohne_abschnitt_kein_glossar(tmp_path):
    wurzel = projekt(tmp_path, "kaputt", abschnitt=None)
    konfig = pruefung.lies_konfiguration(wurzel)
    assert konfig.glossar is None and pruefung.pruefe_glossar(wurzel, konfig, [], set()) == (None, [])
    ergebnis = pruefe(wurzel)
    assert ergebnis.ok and ergebnis.befunde == []


@pytest.mark.parametrize("abschnitt, erwartet", [
    (None, None),
    (7, Einstellung("", "[glossar] ist kein Abschnitt")),
    ({}, Einstellung("")),
    ({"datei": " a.md "}, Einstellung("a.md")),
])
def test_abschnitt_des_glossars(abschnitt, erwartet):
    assert glossar.aus_toml({} if abschnitt is None else {"glossar": abschnitt}) == erwartet


# ---------------------------------------------------------------- GLO-0002: Prüfung


def befunde_der_pruefung(tmp_path: Path, text: str | bytes | None, **angaben) -> list[str]:
    """Die Befunde ab dem Dateinamen; die Prüfung scheitert genau dann, wenn es welche gibt."""
    wurzel = projekt(tmp_path, text, **angaben)
    ergebnis = pruefe(wurzel)
    assert ergebnis.ok == (not ergebnis.befunde)
    return [b.removeprefix(wurzel.as_posix() + "/") for b in ergebnis.befunde]


# [utest~test_doppelter_begriff~1->req~GLO-0002~1]
def test_doppelter_begriff(tmp_path):
    text = mit_zeilen(ALARM, NORMAL, "| alarm | Ein Ton. | | |", "|  ALARM | Drittens. | | |")
    assert befunde_der_pruefung(tmp_path, text) == [
        "docs/glossar.md:5: Begriff „alarm“ doppelt (zuerst in Zeile 3)", "docs/glossar.md:6: Begriff „ALARM“ doppelt (zuerst in Zeile 3)",
    ]


def test_zwei_schreibweisen_sind_ein_begriff():
    """„Straße“ und „Strasse“ unterscheiden sich nur in der Schreibweise, wie Groß und Klein."""
    _, befunde = glossar.lies_text(mit_zeilen("| Straße | a | | |", "| Strasse | b | | |"), DATEI)
    assert [b.text for b in befunde] == ["Begriff „Strasse“ doppelt (zuerst in Zeile 3)"]


# [utest~test_leere_bedeutung~1->req~GLO-0002~1]
def test_leere_bedeutung(tmp_path):
    assert befunde_der_pruefung(tmp_path, mit_zeilen(NORMAL, "| Alarm | | Warnung | |")) == ["docs/glossar.md:4: Alarm: leere Bedeutung"]


# [utest~test_leerer_begriff~1->req~GLO-0002~1]
def test_leerer_begriff(tmp_path):
    """Zwei leere Begriffe sind nicht auch noch doppelt; eine ganz leere Zeile zählt nicht."""
    text = mit_zeilen("| | Die Leuchte ist rot. | | |", "| | | | |", "| | | Warnung | |")
    assert befunde_der_pruefung(tmp_path, text) == [
        "docs/glossar.md:3: leerer Begriff", "docs/glossar.md:5: leerer Begriff", "docs/glossar.md:5: Zeile 5: leere Bedeutung",
    ]


# [utest~test_bezug_auf_unbekannte_kennung~1->req~GLO-0002~1]
def test_bezug_auf_unbekannte_kennung(tmp_path):
    text = mit_zeilen("| Alarm | rot | | SAF-0001, SAF-001, LH-017 |", "| | rot | | FNC-9 |")
    ohne = "ist keine Anforderung; ohne Kundendokument gelten nur Kurznamen wie SAF-0001"
    assert befunde_der_pruefung(tmp_path / "ohne", text) == [
        "docs/glossar.md:4: leerer Begriff", f"docs/glossar.md:3: Alarm: Bezug SAF-001 {ohne}",
        f"docs/glossar.md:3: Alarm: Bezug LH-017 {ohne}", f"docs/glossar.md:4: Zeile 4: Bezug FNC-9 {ohne}",
    ]
    weder = "ist weder eine Anforderung noch eine Kennung des Kundendokuments"
    text = mit_zeilen("| Alarm | rot | | SAF-0001, SAF-001, LH-017 |")
    assert befunde_der_pruefung(tmp_path / "mit", text, kundendokument=True) == [f"docs/glossar.md:3: Alarm: Bezug SAF-001 {weder}"]


# [utest~test_kundenwort_gleich_einem_anderen_begriff~1->req~GLO-0002~1]
def test_kundenwort_gleich_einem_anderen_begriff(tmp_path):
    text = mit_zeilen("| Abnahme | Das Werk ist angenommen. | Freigabe | |", "| Freigabe | Der Stand gilt. | Freigabe | |")
    assert befunde_der_pruefung(tmp_path, text) == []


# [utest~test_fehlerfreies_glossar~1->req~GLO-0002~1]
def test_fehlerfreies_glossar(tmp_path):
    assert befunde_der_pruefung(tmp_path, mit_zeilen(ALARM, NORMAL)) == []


# [utest~test_fehlerhafte_datei_des_glossars~1->req~GLO-0002~1]
@pytest.mark.parametrize("text, abschnitt, befund", [
    (None, 'datei = "docs/glossar.md"\n', "docs/glossar.md:0: Glossar nicht gefunden"),
    (mit_zeilen(ALARM), "", 'nachweis.toml:0: [glossar] nennt keine Datei (datei = "…")'),
    ("Nur Text.\n", 'datei = "docs/glossar.md"\n',
     "docs/glossar.md:0: keine Tabelle gefunden – erwartet ist eine Tabelle mit den Spalten Begriff und Bedeutung"),
    ("\n| Begriff | Sinn |\n|---|---|\n", 'datei = "docs/glossar.md"\n',
     "docs/glossar.md:2: Tabelle ohne Spalte „Bedeutung“ – erwartet sind die Spalten Begriff und Bedeutung"),
    ("| Begriff |\nÜ".encode("cp1252"), 'datei = "docs/glossar.md"\n', "docs/glossar.md:2: Glossar ist nicht in UTF-8 gespeichert"),
])
def test_fehlerhafte_datei_des_glossars(tmp_path, text, abschnitt, befund):
    assert befunde_der_pruefung(tmp_path, text, abschnitt=abschnitt) == [befund]


def test_glossar_ist_kein_abschnitt():
    gemeldet = glossar.lies_und_pruefe(Einstellung("", "[glossar] ist kein Abschnitt"), Path("."), KONFIG, [], set())
    assert gemeldet == (None, [kennungen.Befund(KONFIG, 0, "[glossar] ist kein Abschnitt")])


# ---------------------------------------------------------------- GLO-0003: Begriffe im Freigabedokument

SAUBER = Stand("baseline/1.0", "abc123def456", "2027-01-20T10:00:00+01:00", False)
TITEL = {"SAF-0001": "Alarm bei Übertemperatur", "LH-017": "Alarm laut Lastenheft"}
ANFORDERUNGEN = kennungen.lies_anforderungen(
    spec_md(anforderung_neu("req~SAF-0001~1", "Alarm bei Übertemperatur"), name="logger"), Path("openspec/specs/logger/spec.md")
)


def dokument(ordner: Path, text: str | None, aenderungen: Aenderungen | None = None) -> Path:
    teil = glossar.Freigabeteil(tuple(lies(text).sortiert()), aenderungen) if text is not None else None
    return dokumente.schreibe_freigabe(
        ANFORDERUNGEN, SAUBER, "baseline/1.0", dokumente.Projekt("Temperaturlogger"), ordner / "f.pdf", bezugstitel=TITEL, begriffe=teil,
    )


def freigabe(wurzel: Path, ausgabe: Path, baseline: str = "baseline/1.0") -> int:
    return __main__.main(["freigabe", "--baseline", baseline, "--wurzel", str(wurzel), "--ausgabe", str(ausgabe)])


# [utest~test_abschnitt_begriffe~1->req~GLO-0003~1]
def test_abschnitt_begriffe(tmp_path):
    """Der Abschnitt steht auf der Seite unmittelbar vor dem Wortlaut, alphabetisch und nicht wie in der Datei."""
    seiten = pdf_seiten(dokument(tmp_path, mit_zeilen(NORMAL, ALARM)))
    (nummer,) = [i for i, s in enumerate(seiten) if dokumente.BEGRIFFE_SATZ in s]
    assert "Begriff Bedeutung Kundenwort Bezug Alarm Die Leuchte ist rot. Warnung SAF-0001 Alarm bei Übertemperatur Normalbetrieb " in seiten[nummer]
    assert "Das Gerät misst, und es besteht kein Alarm. – –" in seiten[nummer]
    assert "SAF-0001 Rev. 1 Alarm bei Übertemperatur" in seiten[nummer + 1]


# [utest~test_umlaut_in_der_reihenfolge~1->req~GLO-0003~1]
def test_umlaut_in_der_reihenfolge():
    begriffe = ["Zustand", "Azubi", "Straße", "Änderung", "Strassenbau", "öffnen", "Alarm", "Ofen", "strafe", "alarm aus"]
    gelesen = lies(mit_zeilen(*(f"| {b} | x | | |" for b in begriffe)))
    assert [b.begriff for b in gelesen.sortiert()] == [
        "Alarm", "alarm aus", "Änderung", "Azubi", "Ofen", "öffnen", "strafe", "Straße", "Strassenbau", "Zustand",
    ]


# [utest~test_begriffe_auf_erster_seite_und_bei_der_unterschrift~1->req~GLO-0003~1]
def test_begriffe_auf_erster_seite_und_bei_der_unterschrift(tmp_path):
    seiten = pdf_seiten(dokument(tmp_path, mit_zeilen(ALARM, NORMAL)))
    assert "2 Begriffe gelten mit dieser Freigabe als bestätigt." in seiten[0]
    assert "als Baseline baseline/1.0 frei und bestätigt die Bedeutung der aufgeführten Begriffe. " in seiten[-1]
    assert "1 Begriff gilt mit dieser Freigabe als bestätigt." in pdf_seiten(dokument(tmp_path, mit_zeilen(ALARM)))[0]


# [utest~test_freigabedokument_ohne_glossar~1->req~GLO-0003~1]
def test_freigabedokument_ohne_glossar(git_repo, tmp_path, capsys):
    """Ohne Abschnitt und mit leerem Glossar entsteht dasselbe Dokument."""
    ohne, leer = (pdf_text(dokument(tmp_path / n, t)) for n, t in (("ohne", None), ("leer", KOPF)))
    assert ohne == leer and "Begriff" not in ohne and "als Baseline baseline/1.0 frei. " in ohne
    wurzel = projekt(git_repo.wurzel, mit_zeilen("| Alarm | | | |"), abschnitt=None)
    git_repo.commit()
    assert freigabe(wurzel, tmp_path / "aus") == 0
    aus = capsys.readouterr().out
    assert "Begriff" not in aus and "Glossar" not in aus
    assert "Begriff" not in pdf_text(tmp_path / "aus/freigabe-baseline-1.0.pdf")


def test_langer_begriff_bricht_nicht_mitten_im_wort(tmp_path):
    wort = "Übertemperaturabschaltung"
    seiten = pdf_seiten(dokument(tmp_path, mit_zeilen(f"| {wort} | Das Gerät schaltet ab. | Temperaturschutzfunktion | |")))
    assert any(f"{wort} Das Gerät schaltet ab. Temperaturschutzfunktion –" in s for s in seiten)


def test_bedeutung_laenger_als_eine_seite(tmp_path):
    lang = " ".join(f"Satz {n} der Bedeutung." for n in range(1, 500))
    alt, neu = Begriff("Alarm", lang), Begriff("Alarm", lang.replace("Satz 250 ", "Aussage 250 "))
    aenderungen = Aenderungen("baseline/0.9", geaendert=(Geaendert(alt, neu),))
    text = pdf_text(dokument(tmp_path, mit_zeilen(f"| Alarm | {neu.bedeutung} | | |"), aenderungen))
    assert text.count("Satz 1 der") == 3 and text.count("499 der") == 3 and text.count("Aussage 250") == 2


# ---------------------------------------------------------------- GLO-0004: Änderungen seit der vorigen Baseline


def vergleich(alt: str | None, neu: str, frueher: tuple[str, ...] = ("req~SAF-0001~1",), jetzt: tuple[str, ...] = ("req~SAF-0001~1",)) -> Aenderungen:
    def anforderungen(alle: tuple[str, ...]) -> list[kennungen.Anforderung]:
        return kennungen.lies_anforderungen(spec_md(*(anforderung_neu(k, k) for k in alle), name="logger"), Path("spec.md"))

    vorher = lies(alt) if alt is not None else None
    return glossar.vergleiche(vorher, lies(neu), "baseline/1.0", anforderungen(frueher), anforderungen(jetzt))


# [utest~test_geaenderte_bedeutung_bei_gleicher_anforderung~1->req~GLO-0004~1]
def test_geaenderte_bedeutung_bei_gleicher_anforderung(tmp_path):
    alt, neu = mit_zeilen(ALARM), mit_zeilen("| Alarm | Die Leuchte blinkt rot. | Warnung | SAF-0001, LH-017 |")
    a = vergleich(alt, neu)
    assert [(g.alt.bedeutung, g.neu.bedeutung) for g in a.geaendert] == [("Die Leuchte ist rot.", "Die Leuchte blinkt rot.")]
    assert a.geaendert[0].betroffen == (Betroffen("SAF-0001", "Revision gleich"), Betroffen("LH-017", ""))
    assert glossar.aenderungen_text(a) == "0 neu, 1 geändert, 0 entfallen, 0 unverändert"
    text = pdf_text(dokument(tmp_path, neu, a))
    assert (
        "Alarm Die Leuchte ist rot. Kundenwort: Warnung Die Leuchte blinkt rot. Kundenwort: Warnung "
        "SAF-0001 Alarm bei Übertemperatur – Revision gleich LH-017 Alarm laut Lastenheft "
    ) in text
    assert dokumente.ZEICHENERKLAERUNG.translate({ord(z): None for z in "\ue000\ue001\ue002\ue003"}) in text


# [utest~test_unterschiede_der_bedeutung_sind_markiert~1->req~GLO-0004~1]
def test_unterschiede_der_bedeutung_sind_markiert():
    g = Geaendert(Begriff("Alarm", "Die Leuchte ist rot.", "Warnung"), Begriff("Alarm", "Die Leuchte blinkt rot."))
    bisher, neu = ([absatz.text for absatz in seite] for seite in dokumente._begriff_gegenueber(g))
    assert "<strike>ist</strike>" in bisher[0] and "Leuchte" in bisher[0].split("<")[0] and "<strike>Warnung</strike>" in bisher[1]
    assert "<u>blinkt</u>" in neu[0] and "strike" not in neu[0] and neu[1] == "Kundenwort: keines"


# [utest~test_begriff_und_anforderung_mit_neuer_revision~1->req~GLO-0004~1]
def test_begriff_und_anforderung_mit_neuer_revision(tmp_path):
    neu = mit_zeilen("| Alarm | Ein Ton. | | SAF-0001, FNC-0001 |", "| Ruhe | Kein Ton. | | |")
    alt = mit_zeilen("| Alarm | Die Leuchte. | | SAF-0001 |", "| Ruhe | Still. | | |")
    a = vergleich(alt, neu, ("req~SAF-0001~1",), ("req~SAF-0001~2", "req~FNC-0001~1"))
    assert [g.betroffen for g in a.geaendert] == [(Betroffen("SAF-0001", "Rev. 1 → Rev. 2"), Betroffen("FNC-0001", "neu")), ()]
    text = pdf_text(dokument(tmp_path, neu, a))
    assert "SAF-0001 Alarm bei Übertemperatur – Rev. 1 -> Rev. 2 FNC-0001 – neu" in text and "Kein Ton. gilt allgemein" in text


# [utest~test_neuer_und_entfallener_begriff~1->req~GLO-0004~1]
def test_neuer_und_entfallener_begriff(tmp_path):
    ruhe = "| Ruhezustand | Das Gerät schläft. | Standby | |"
    a = vergleich(mit_zeilen(ruhe, ALARM), mit_zeilen(ALARM, NORMAL))
    assert ([b.begriff for b in a.neu], [b.begriff for b in a.entfallen], a.geaendert, a.unveraendert) == (["Normalbetrieb"], ["Ruhezustand"], (), 1)
    text = pdf_text(dokument(tmp_path, mit_zeilen(ALARM, NORMAL), a))
    assert "Neu Bedeutung Normalbetrieb Das Gerät misst, und es besteht kein Alarm. " in text
    assert "Entfallen Letzte Bedeutung Ruhezustand Das Gerät schläft. Kundenwort: Standby" in text
    alle_weg = vergleich(mit_zeilen(ruhe), KOPF)
    assert "Entfallen Letzte Bedeutung Ruhezustand" in pdf_text(dokument(tmp_path, KOPF, alle_weg))


# [utest~test_nur_leerraum_schreibweise_oder_bezug_geaendert~1->req~GLO-0004~1]
def test_nur_leerraum_schreibweise_oder_bezug_geaendert(tmp_path):
    neu = mit_zeilen("|ALARM|  Die   Leuchte ist rot. | Warnung | |")
    a = vergleich(mit_zeilen(ALARM), neu)
    assert a == Aenderungen("baseline/1.0", unveraendert=1) and a.leer
    assert "0 geändert" not in pdf_text(dokument(tmp_path, neu, a))
    anderes_wort = vergleich(mit_zeilen(ALARM), mit_zeilen("| Alarm | Die Leuchte ist rot. | Störung | SAF-0001 |"))
    assert len(anderes_wort.geaendert) == 1


# [utest~test_vorige_baseline_ohne_glossar~1->req~GLO-0004~1]
def test_vorige_baseline_ohne_glossar(tmp_path):
    a = vergleich(None, mit_zeilen(ALARM, NORMAL))
    text = pdf_text(dokument(tmp_path, mit_zeilen(ALARM, NORMAL), a))
    assert "In baseline/1.0 gab es noch kein Glossar; alle Begriffe sind neu." in text
    assert "Neu Bedeutung" not in text and text.count("Normalbetrieb") == 1
    assert vergleich(None, KOPF).leer


# [itest~test_glossar_ueber_zwei_baselines~1->req~GLO-0004~1]
def test_glossar_ueber_zwei_baselines(git_repo, tmp_path, capsys):
    wurzel = projekt(git_repo.wurzel, mit_zeilen(ALARM, "| Ruhe | Still. | | |"))
    git_repo.commit()
    freigegeben(git_repo)
    git_repo.commit()
    projekt(wurzel, mit_zeilen("| Alarm | Die Leuchte blinkt rot. | Warnung | SAF-0001 |", NORMAL))
    git_repo.commit()
    capsys.readouterr()
    assert freigabe(wurzel, tmp_path / "gleich", "baseline/1.1") == 0
    aus = capsys.readouterr().out
    assert "Glossar: 2 Begriffe gelten mit dieser Freigabe als bestätigt.\n" in aus
    assert "Begriffe gegenüber baseline/1.0: 1 neu, 1 geändert, 1 entfallen, 0 unverändert\n" in aus
    assert "  ! Alarm geändert – betroffen: SAF-0001: Revision gleich\n" in aus
    seiten = pdf_seiten(tmp_path / "gleich/freigabe-baseline-1.1.pdf")
    (seite,) = [s for s in seiten if "Änderungen gegenüber baseline/1.0" in s]
    assert "Die Leuchte ist rot." in seite and "Die Leuchte blinkt rot." in seite and "Ruhe Still." in seite
    assert "SAF-0001 Alarm bei Übertemperatur – Revision gleich" in seite

    projekt(wurzel, mit_zeilen("| Alarm | Die Leuchte blinkt rot. | | |"), revision=2)
    git_repo.commit()
    assert freigabe(wurzel, tmp_path / "zwei", "baseline/1.1") == 0
    assert "  ! Alarm geändert – betroffen: alle Anforderungen, die den Begriff benutzen\n" in capsys.readouterr().out
    projekt(wurzel, mit_zeilen("| Alarm | Die Leuchte blinkt rot. | | SAF-0001 |"), revision=2)
    git_repo.commit()
    assert freigabe(wurzel, tmp_path / "drei", "baseline/1.1") == 0
    assert "SAF-0001: Rev. 1 → Rev. 2" in capsys.readouterr().out
    assert "– Rev. 1 -> Rev. 2" in pdf_text(tmp_path / "drei/freigabe-baseline-1.1.pdf")


def test_glossar_einer_freigegebenen_baseline_noch_einmal(git_repo, tmp_path, monkeypatch, capsys):
    """Verglichen wird mit der Baseline davor, nicht mit sich selbst; der Stand trägt den Namen der neuen."""
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-12-01T10:00:00+01:00")  # sonst entstehen beide Tags in derselben Sekunde
    wurzel = projekt(git_repo.wurzel, mit_zeilen(ALARM))
    git_repo.commit()
    freigegeben(git_repo)
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-12-02T10:00:00+01:00")
    projekt(wurzel, mit_zeilen("| Alarm | Die Leuchte blinkt rot. | Warnung | SAF-0001 |"))
    git_repo.commit()
    freigegeben(git_repo, "baseline/1.1")
    git_repo.commit()
    capsys.readouterr()
    assert freigabe(wurzel, tmp_path / "aus", "baseline/1.1") == 0
    assert "Begriffe gegenüber baseline/1.0: 0 neu, 1 geändert, 0 entfallen, 0 unverändert\n" in capsys.readouterr().out
    assert "Die Leuchte ist rot. Kundenwort: Warnung Die Leuchte blinkt rot." in pdf_text(tmp_path / "aus/freigabe-baseline-1.1.pdf")
    _, s, aend = generator.freigabe(wurzel, stand.git_lauf(wurzel), "baseline/1.2", tmp_path / "aus")
    commit = git_repo.git("rev-parse", "--short=12", "HEAD").strip()
    assert (s.baseline, s.commit, aend.von, aend.bis) == ("baseline/1.2", commit, "baseline/1.1", commit)


# [itest~test_erstes_glossar_nach_der_ersten_baseline~1->req~GLO-0004~1]
def test_erstes_glossar_nach_der_ersten_baseline(git_repo, tmp_path, capsys):
    wurzel = projekt(git_repo.wurzel, None, abschnitt=None)
    git_repo.commit()
    freigegeben(git_repo)
    projekt(wurzel, mit_zeilen(ALARM))
    git_repo.commit()
    capsys.readouterr()
    assert freigabe(wurzel, tmp_path / "aus", "baseline/1.1") == 0
    satz = "In baseline/1.0 gab es noch kein Glossar; alle Begriffe sind neu."
    assert f"  {satz}\n" in capsys.readouterr().out and satz in pdf_text(tmp_path / "aus/freigabe-baseline-1.1.pdf")


def test_glossar_zu_einem_frueheren_stand():
    inhalte = {
        "gut:nachweis.toml": '[glossar]\ndatei = "docs\\\\g.md"\n', "gut:docs/g.md": mit_zeilen(ALARM), "kaputt:nachweis.toml": "[",
        "ohne:nachweis.toml": "", "leer:nachweis.toml": "[glossar]\n", "fehlt:nachweis.toml": '[glossar]\ndatei = "g.md"\n',
        "tabelle:nachweis.toml": '[glossar]\ndatei = "g.md"\n', "tabelle:g.md": "",
    }

    def git(args: list[str]) -> subprocess.CompletedProcess:
        inhalt = inhalte.get(args[1])
        return subprocess.CompletedProcess(args, 0 if inhalt is not None else 128, inhalt or "", "")

    assert glossar.glossar_im_stand(git, "gut") == Glossar(Path("docs/g.md"), (Begriff("Alarm", "Die Leuchte ist rot.", "Warnung", ("SAF-0001",), 3),))
    assert [glossar.glossar_im_stand(git, s) for s in ("unbekannt", "kaputt", "ohne", "leer", "fehlt", "tabelle")] == [None] * 6
    gefragt: list[str] = []
    assert glossar.glossar_im_stand(lambda args: gefragt.append(args[1]) or git(args), "ohne") is None
    assert gefragt == ["ohne:nachweis.toml"], "ohne den Abschnitt sucht niemand eine Datei"


def test_text_des_fehlers_nennt_jeden_befund():
    befunde = [kennungen.Befund(DATEI, 3, "leerer Begriff"), kennungen.Befund(DATEI, 4, "leere Bedeutung")]
    fehler = glossar.GlossarFehler(befunde)
    assert str(fehler) == "docs/glossar.md:3: leerer Begriff; docs/glossar.md:4: leere Bedeutung" and fehler.befunde == befunde


def test_ordnung_wie_im_woerterbuch():
    assert glossar.ordnung("Übermaß") == ("ubermass", "übermass")


# ---------------------------------------------------------------- GLO-0005: kein Dokument mit fehlerhaftem Glossar


# [utest~test_freigabe_mit_fehlerhaftem_glossar~1->req~GLO-0005~1]
@pytest.mark.parametrize("text, befund", [
    (mit_zeilen("| Alarm | | | |"), "docs/glossar.md:3: Alarm: leere Bedeutung"),
    (mit_zeilen("| Alarm | rot | | SAF-9 |"), "docs/glossar.md:3: Alarm: Bezug SAF-9 ist keine Anforderung"),
    (None, "docs/glossar.md:0: Glossar nicht gefunden"),
])
def test_freigabe_mit_fehlerhaftem_glossar(git_repo, tmp_path, capsys, text, befund):
    wurzel = projekt(git_repo.wurzel, text)
    git_repo.commit()
    assert freigabe(wurzel, tmp_path / "aus") == 1
    aus = capsys.readouterr().out
    assert "Glossar mit 1 Befund(en) – kein Freigabedokument erzeugt:\n" in aus and befund in aus
    assert not (tmp_path / "aus").exists()


def test_freigabe_mit_unbekannter_kennung_des_kundendokuments(git_repo, tmp_path, capsys):
    wurzel = projekt(git_repo.wurzel, mit_zeilen("| Alarm | rot | | LH-017, LH-018 |"), kundendokument=True)
    git_repo.commit()
    assert freigabe(wurzel, tmp_path / "aus") == 1
    aus = capsys.readouterr().out
    assert "Glossar mit 1 Befund(en)" in aus and "LH-018" in aus and "LH-017" not in aus


# [utest~test_freigabe_mit_fehlerfreiem_glossar~1->req~GLO-0005~1]
def test_freigabe_mit_fehlerfreiem_glossar(git_repo, tmp_path, capsys):
    wurzel = projekt(git_repo.wurzel, mit_zeilen("| Alarm | rot | | SAF-0001, LH-017 |"), kundendokument=True)
    git_repo.commit()
    assert freigabe(wurzel, tmp_path / "aus") == 0
    assert "Glossar: 1 Begriff gilt mit dieser Freigabe als bestätigt.\n" in capsys.readouterr().out
    text = pdf_text(tmp_path / "aus/freigabe-baseline-1.0.pdf")
    assert "SAF-0001 Alarm bei Übertemperatur LH-017 Alarm laut Lastenheft" in text


# ---------------------------------------------------------------- GLO-0007: Skill


def ablauf_begriffe() -> str:
    skill = grundausstattung.skill()
    return " ".join(skill[skill.index("### 15. Begriffe führen"):skill.index("## Befehle")].split())


# [utest~test_skill_unbekannte_bedeutung~1->req~GLO-0007~1]
def test_skill_unbekannte_bedeutung():
    assert "**Die Bedeutung nennt ein Mensch oder eine Unterlage.** Kennt sie niemand, kommt der Begriff als `Frage` in die " in ablauf_begriffe()
    assert "nicht mit einer erfundenen Bedeutung ins Glossar" in ablauf_begriffe()
    skill = grundausstattung.skill()
    grenzen = " ".join(skill[skill.index("## Grenzen"):skill.index("## Abläufe")].split())
    assert "trägt nur Bedeutungen ein, die ein Mensch oder eine Unterlage genannt hat (Ablauf 15)" in grenzen


# [utest~test_skill_geaenderte_bedeutung~1->req~GLO-0007~1]
def test_skill_geaenderte_bedeutung():
    assert "**Ändert sich eine Bedeutung,** jede Anforderung durchsehen, die den Begriff benutzt" in ablauf_begriffe()
    assert "Verlangt eine Anforderung dadurch etwas anderes, steigt ihre Revision" in ablauf_begriffe()
