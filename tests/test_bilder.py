"""Bilder in Anforderungen (ab 1.14.0): Prüfung, Freigabedokument, Prüfzeugnis und Vergleich mit der vorigen Baseline."""

from __future__ import annotations

import subprocess
import sys
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from hilfen import anforderung_neu, bild, gezeichnet, kopiere_beispiel, pdf_seiten, pdf_text, spec_md
from nachweis import bilder, dokumente, generator, kennungen, pruefung, pruefzeugnis, satz, staende, stand
from nachweis.__main__ import main
from test_aenderungen import freigegeben
from test_pruefung import aspec, falsches_oft

ORDNER = "openspec/specs/anzeige"
STARTBILD = "![Startbild](bilder/start.png)"
AUSSAGE = f"Nach der Anmeldung erscheint die Startseite.\n\n{STARTBILD}\n\nVon dort führt ein Menü weiter."
ROT, BLAU = (255, 0, 0), (0, 0, 255)
ALLES_NACHGEWIESEN = falsches_oft(aspec(("USE-0001", "1")), "ok - 1 total", 0)


def anforderung(aussage: str = AUSSAGE, kennung: str = "req~USE-0001~1", titel: str = "Startseite") -> str:
    return anforderung_neu(kennung, titel, aussage=aussage)


@pytest.fixture
def projekt(git_repo):
    """Ein Projekt mit einer Anforderung und ihrem roten Startbild, noch nicht eingecheckt."""
    git_repo.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung()))
    git_repo.schreibe_bytes(f"{ORDNER}/bilder/start.png", bild("red"))
    git_repo.schreibe(".gitignore", "ausgabe/\nentwurf/\n")
    return git_repo


def befunde(repo) -> list[str]:
    """Die Befunde zu Bildern, ohne Datei und Zeile."""
    anforderungen = kennungen.sammle(repo.wurzel / "openspec/specs")
    return [b.text for b in bilder.pruefe(anforderungen, repo.wurzel, stand.git_lauf(repo.wurzel))]


def mit_aussage(repo, aussage: str) -> list[str]:
    repo.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung(aussage)))
    return befunde(repo)


def freigabe(repo, baseline: str = "baseline/2.0") -> Path:
    return generator.freigabe(repo.wurzel, stand.git_lauf(repo.wurzel), baseline, repo.wurzel / "ausgabe")[0]


# ------------------------------------------------------------------------------------------------ Prüfung


# [utest~test_vorhandenes_bild_ohne_befund~1->req~KET-0014~1]
def test_vorhandenes_bild_ohne_befund(projekt):
    assert befunde(projekt) == []


# [utest~test_fehlende_bilddatei~1->req~KET-0014~1]
def test_fehlende_bilddatei(projekt, capsys, monkeypatch):
    (projekt.wurzel / ORDNER / "bilder/start.png").unlink()
    fund, = befunde(projekt)
    assert "„Startseite“ (USE-0001)" in fund and "„bilder/start.png“ nicht gefunden" in fund

    monkeypatch.setattr("nachweis.oft.fuehre_aus", lambda _, args, *__: ALLES_NACHGEWIESEN(args))
    monkeypatch.setattr("nachweis.oft.hole", lambda *_: Path("oft.jar"))
    assert main(["pruefen", "--wurzel", str(projekt.wurzel)]) == 1
    assert fund in capsys.readouterr().out


# [utest~test_webadresse_wird_gemeldet_und_nicht_abgerufen~1->req~KET-0014~1]
@pytest.mark.parametrize("adresse", ["https://example.org/start.png", "//example.org/start.png", "data:image/png;base64,iVBORw0"])
def test_webadresse_wird_gemeldet_und_nicht_abgerufen(projekt, adresse, monkeypatch):
    def kein_netz(*_, **__):
        raise AssertionError("die Prüfung öffnet eine Verbindung")

    monkeypatch.setattr("socket.socket.connect", kein_netz)
    fund, = mit_aussage(projekt, f"Text.\n\n![Startbild]({adresse})")
    assert f"„{adresse}“ ist eine Webadresse" in fund and "Datei im Repository" in fund


# [utest~test_nur_png_und_jpg~1->req~KET-0014~1]
@pytest.mark.parametrize(
    "inhalt",
    [b"<svg xmlns='http://www.w3.org/2000/svg'/>", b"kein Bild", b"", bild()[:60], bild(art="JPEG")[:200], bild(art="GIF")],
    ids=["svg", "text", "leer", "png-abgeschnitten", "jpg-abgeschnitten", "gif"],
)
def test_nur_png_und_jpg(projekt, inhalt):
    projekt.schreibe_bytes(f"{ORDNER}/bilder/start.png", inhalt)
    fund, = befunde(projekt)
    assert "„bilder/start.png“ ist kein lesbares Bild; erlaubt sind PNG und JPG" in fund


# [utest~test_jpg_und_andere_farbtiefen_sind_lesbar~1->req~KET-0014~1]
@pytest.mark.parametrize("inhalt", [bild(art="JPEG"), bild(1, modus="P"), bild(1, modus="1"), bild(0, modus="LA")])
def test_jpg_und_andere_farbtiefen_sind_lesbar(projekt, inhalt):
    projekt.schreibe_bytes(f"{ORDNER}/bilder/start.png", inhalt)
    assert befunde(projekt) == []


# [utest~test_von_git_ignoriertes_bild~1->req~KET-0014~1]
def test_von_git_ignoriertes_bild(projekt):
    """Ein Name mit Umlaut steht in der Ausgabe von Git sonst umschrieben. Eingecheckt zählt die Regel nicht mehr."""
    projekt.schreibe_bytes(f"{ORDNER}/entwurf/übersicht.png", bild())
    aussage = "Text.\n\n![Übersicht](entwurf/übersicht.png)\n\n" + STARTBILD
    fund, = mit_aussage(projekt, aussage)
    assert "„entwurf/übersicht.png“ wird von Git ignoriert und fehlte in der Baseline" in fund
    projekt.git("add", "-f", f"{ORDNER}/entwurf/übersicht.png")
    assert befunde(projekt) == []


# [utest~test_bild_ausserhalb_des_repositorys~1->req~KET-0014~1]
@pytest.mark.parametrize("pfad", ["../../../../fremd.png", "/fremd.png", "../../../.."])
def test_bild_ausserhalb_des_repositorys(projekt, pfad):
    (projekt.wurzel.parent / "fremd.png").write_bytes(bild())
    fund, = mit_aussage(projekt, f"Text.\n\n![Startbild]({pfad})")
    assert f"„{pfad}“ liegt außerhalb des Repositorys" in fund


# [utest~test_verknuepfung_aus_dem_repository_hinaus~1->req~KET-0014~1]
def test_verknuepfung_aus_dem_repository_hinaus(projekt, tmp_path_factory):
    """Der Pfad liegt im Repository, die Datei nicht: Git hielte nur die Verknüpfung fest."""
    fremd = tmp_path_factory.mktemp("fremd")
    (fremd / "start.png").write_bytes(bild())
    verknuepfung = projekt.wurzel / ORDNER / "fremd"
    if sys.platform == "win32":  # eine Verbindung zu einem Ordner braucht dort keine besonderen Rechte
        import _winapi

        _winapi.CreateJunction(str(fremd), str(verknuepfung))
    else:
        verknuepfung.symlink_to(fremd, target_is_directory=True)
    fund, = mit_aussage(projekt, "Text.\n\n![Startbild](fremd/start.png)")
    assert "„fremd/start.png“ liegt außerhalb des Repositorys" in fund


# [utest~test_bild_an_der_falschen_stelle~1->req~KET-0014~1]
@pytest.mark.parametrize(
    "aussage",
    [
        f"Die Seite {STARTBILD} erscheint.",
        f"- {STARTBILD}",
        f"Text.\n\n{STARTBILD} {STARTBILD}",
        f"[{STARTBILD}](https://example.org)",
        f"Änderungsgrund: neue Farben\n{STARTBILD}\n\nText.",
        f"Kundenkennung: {STARTBILD}\n\nText.",
        "Text.\n\n![Startbild][start]",
        f"Text.\n\n#### Scenario: Start\n- **WHEN** a\n- **THEN** steht da {STARTBILD}",
        f"Text.\n\n#### Scenario: Start\n- **WHEN** a\n\n{STARTBILD}\n",
        f"Text.\n\n#### Scenario: Start {STARTBILD}\n- **WHEN** a",
    ],
    ids=["satz", "liste", "zwei", "verweis", "grund", "feld", "kurzform", "schritt", "szenario", "szenarioname"],
)
def test_bild_an_der_falschen_stelle(projekt, aussage):
    funde = mit_aussage(projekt, aussage)
    assert funde and all("in einer eigenen Zeile der Aussage, vor dem ersten Szenario" in f for f in funde)
    assert all("![Startbild]" in f for f in funde)


# [utest~test_bild_im_titel~1->req~KET-0014~1]
def test_bild_im_titel(projekt):
    projekt.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung(titel=f"Startseite {STARTBILD}")))
    fund, = befunde(projekt)
    assert STARTBILD in fund and "in einer eigenen Zeile" in fund


# [utest~test_bild_ohne_beschreibung~1->req~KET-0014~1]
@pytest.mark.parametrize("beschreibung", ["", "  "])
def test_bild_ohne_beschreibung(projekt, beschreibung):
    fund, = mit_aussage(projekt, f"Text.\n\n![{beschreibung}](bilder/start.png)")
    assert "„bilder/start.png“ hat keine Beschreibung" in fund


# [utest~test_schreibweise_als_beispiel_ist_text~1->req~KET-0014~1]
@pytest.mark.parametrize(
    "aussage",
    [
        "So steht ein Bild im Text: `![Startbild](bilder/fehlt.png)`.",
        "`![Startbild](bilder/fehlt.png)`",
        "Auch so: ``![Start`bild](bilder/fehlt.png)``.",
        "```\n![Startbild](bilder/fehlt.png)\n```",
        "Text.\n\n#### Scenario: Beispiel\n- **WHEN** jemand `![Startbild](bilder/fehlt.png)` schreibt",
        "Maskiert: \\![Startbild](bilder/fehlt.png), und Achtung![1] ist auch keins.",
    ],
    ids=["satz", "zeile", "doppelt", "codeblock", "szenario", "maskiert"],
)
def test_schreibweise_als_beispiel_ist_text(projekt, aussage):
    assert mit_aussage(projekt, aussage) == []


# [utest~test_schreibweisen_des_pfads~1->req~KET-0014~1]
@pytest.mark.parametrize(
    "angabe",
    ["bilder/start%20seite.png", "<bilder/start seite.png>", 'bilder/start%20seite.png "Titel"', "../anzeige/bilder/start%20seite.png"],
)
def test_schreibweisen_des_pfads(projekt, angabe):
    projekt.schreibe_bytes(f"{ORDNER}/bilder/start seite.png", bild())
    assert mit_aussage(projekt, f"Text.\n\n![Start [neu]]({angabe})") == []


# [utest~test_umgekehrter_schraegstrich~1->req~KET-0014~1]
def test_umgekehrter_schraegstrich(projekt):
    """Unter Windows fände sich die Datei, auf jedem anderen System nicht."""
    fund, = mit_aussage(projekt, "Text.\n\n![Startbild](bilder\\start.png)")
    assert "nicht gefunden" in fund and "trennt mit „/“" in fund


# [utest~test_schluesselwort_nur_in_der_beschreibung_geprueft~1->req~KET-0014~1]
def test_schluesselwort_nur_in_der_beschreibung_geprueft():
    a, b = kennungen.lies_anforderungen(
        spec_md(anforderung("Text.\n\n![Bild](bilder/MUST.png)"), anforderung("Text.\n\n![Was MUST gilt](b.png)")), Path("spec.md")
    )
    assert kennungen.pruefe_felder(a) == [] and "MUST" in kennungen.pruefe_felder(b)[0].text


# [utest~test_pruefung_ohne_git_repository~1->req~KET-0014~1]
def test_pruefung_ohne_git_repository(tmp_path):
    ordner = tmp_path / ORDNER
    (ordner / "bilder").mkdir(parents=True)
    (ordner / "spec.md").write_text(spec_md(anforderung()), encoding="utf-8")
    (ordner / "bilder/start.png").write_bytes(bild())
    kein_git = lambda args: subprocess.CompletedProcess(args, 128, "", "fatal: not a git repository")  # noqa: E731
    assert bilder.pruefe(kennungen.sammle(tmp_path / "openspec/specs"), tmp_path, kein_git) == []


# ------------------------------------------------------------------------------------------------ Freigabedokument


# [utest~test_erste_seite_ohne_bilder~1->req~ABN-0021~1]
def test_erste_seite_ohne_bilder(projekt):
    projekt.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung("Es erscheint die Startseite.")))
    projekt.commit()
    erste = pdf_seiten(freigabe(projekt))[0]
    assert (
        "Maßgeblich ist der Wortlaut in diesem Dokument; der Commit nennt den Stand im Repository, aus dem es erzeugt wurde."
        in erste
    )


# [utest~test_erste_seite_mit_bildern~1->req~ABN-0021~1]
def test_erste_seite_mit_bildern(projekt):
    projekt.commit()
    erste = pdf_seiten(freigabe(projekt))[0]
    assert "Maßgeblich sind Wortlaut und Bilder in diesem Dokument; der Commit nennt den Stand" in erste


def zeilen(datei: Path, *gesucht: str) -> list[tuple[int, str, tuple, object]]:
    """Die gesuchten Texte und alle Bilder in der Reihenfolge auf dem Papier."""
    return [f for f in gezeichnet(datei) if f[1] == "Bild" or any(f[1].startswith(g) for g in gesucht)]


# [utest~test_bild_zwischen_zwei_absaetzen~1->req~ABN-0022~1]
def test_bild_zwischen_zwei_absaetzen(projekt):
    projekt.commit()
    datei = freigabe(projekt)
    davor, gezeigt, darunter, danach = zeilen(datei, "Muss", "Startbild", "Von dort")
    assert [x[1] for x in (gezeigt, darunter, danach)] == ["Bild", "Startbild", "Von dort führt ein Menü weiter."]
    assert davor[1].startswith("Muss") and gezeigt[3] == ROT
    assert davor[2][1] > gezeigt[2][1] + gezeigt[2][3]  # der Absatz davor steht über der Oberkante des Bilds
    text = pdf_text(datei)
    assert "![" not in text and "bilder/start.png" not in text and kennungen.BILDSTELLE not in text


# [utest~test_bild_ohne_leerzeilen_und_am_anfang~1->req~ABN-0022~1]
def test_bild_ohne_leerzeilen_und_am_anfang(projekt):
    projekt.schreibe_bytes(f"{ORDNER}/bilder/ende.jpg", bild("blue", art="JPEG"))
    projekt.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung(f"{STARTBILD}\nDie Startseite.\n![Ende](bilder/ende.jpg)")))
    projekt.commit()
    funde = zeilen(freigabe(projekt), "Muss", "Startbild", "Die Start", "Ende")
    assert [f[1] for f in funde] == ["Muss:", "Bild", "Startbild", "Die Startseite.", "Bild", "Ende"]
    assert funde[1][3] == ROT and funde[4][3][2] > 240 > 10 > funde[4][3][0]


# [utest~test_groesse_des_bilds~1->req~ABN-0022~1]
@pytest.mark.parametrize(
    "pixel, erwartet",
    [
        ((400, 200), (300, 150)),  # 1 Bildpunkt = 1/96 Zoll
        ((3000, 1000), (satz.BREITE - 12, (satz.BREITE - 12) / 3)),  # so breit wie der Text
        ((1000, 4000), (satz.HOCH[1] / 8, satz.HOCH[1] / 2)),  # höchstens eine halbe Seite hoch
    ],
    ids=["klein", "breit", "hoch"],
)
def test_groesse_des_bilds(projekt, pixel, erwartet):
    projekt.schreibe_bytes(f"{ORDNER}/bilder/start.png", bild(groesse=pixel))
    projekt.commit()
    (_, _, (links, _, breite, hoehe), _), = zeilen(freigabe(projekt))
    assert (breite, hoehe) == pytest.approx(erwartet, abs=0.1)
    assert links >= satz.RAND and links + breite <= satz.HOCH[0] - satz.RAND


# [utest~test_bild_am_seitenende~1->req~ABN-0022~1]
def test_bild_am_seitenende(projekt):
    """Je weiter das Bild nach unten rutscht: Bild und Beschreibung stehen immer auf derselben Seite."""
    projekt.schreibe_bytes(f"{ORDNER}/bilder/start.png", bild(groesse=(600, 400)))
    seiten = set()
    for zeilenzahl in range(18, 34, 3):
        davor = "\n\n".join(f"Absatz {n}." for n in range(zeilenzahl))
        projekt.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung(f"{davor}\n\n{STARTBILD}\n\nEnde.")))
        projekt.commit()
        gezeigt, darunter = zeilen(freigabe(projekt), "Startbild")
        assert gezeigt[0] == darunter[0] and gezeigt[2][1] > darunter[2][1] > satz.RAND
        seiten.add(gezeigt[0])
    assert seiten == {2, 3}  # der Umbruch kam wirklich vor


# [utest~test_durchsichtiges_ist_weiss~1->req~ABN-0022~1]
@pytest.mark.parametrize(
    "inhalt",
    [
        bild((0, 0, 0, 0), modus="RGBA"), bild((0, 0), modus="LA"), bild(0, modus="L", transparency=0),
        bild((0, 0, 0), transparency=(0, 0, 0)), bild(0, modus="P", transparency=0),
    ],
    ids=["RGBA", "LA", "L", "RGB", "P"],
)
def test_durchsichtiges_ist_weiss(inhalt):
    assert set(bilder.lies(inhalt).getRGBData()) == {255}


# [utest~test_graubild_mit_16_bit~1->req~ABN-0022~1]
def test_graubild_mit_16_bit():
    assert set(bilder.lies(bild(40000, modus="I;16")).getRGBData()) == {156}


# [utest~test_foto_steht_aufrecht~1->req~ABN-0022~1]
@pytest.mark.parametrize("art", ["JPEG", "PNG"])
def test_foto_steht_aufrecht(art):
    """Eine Kamera speichert quer und schreibt dazu, wie das Bild zu drehen ist; Betrachter richten sich danach."""
    quer = Image.new("RGB", (80, 40), "blue")
    quer.paste("red", (0, 0, 40, 40))
    exif = quer.getexif()
    exif[0x0112] = 6  # im Uhrzeigersinn drehen
    datei = BytesIO()
    quer.save(datei, art, exif=exif)
    gelesen = bilder.lies(datei.getvalue())
    assert gelesen.getSize() == (40, 80)
    aufrecht = Image.frombytes("RGB", (40, 80), gelesen.getRGBData())
    assert aufrecht.getpixel((20, 10))[0] > 240 and aufrecht.getpixel((20, 70))[2] > 240


# [utest~test_jpg_wird_unveraendert_eingebettet~1->req~ABN-0022~1]
def test_jpg_wird_unveraendert_eingebettet():
    datei = bild(art="JPEG")
    assert bilder.lies(datei).jpeg_fh().read() == datei


# [utest~test_bild_in_einer_teilanforderung~1->req~ABN-0022~1]
def test_bild_in_einer_teilanforderung(projekt):
    ober = anforderung_neu("req~USE-0001~1", "Anzeige", needs="req")
    teil = anforderung_neu("req~USE-0002~1", "Startseite", aussage=AUSSAGE, teil_von="req~USE-0001~1")
    projekt.schreibe_bytes(f"{ORDNER}/bilder/start.png", bild(groesse=(3000, 500)))
    projekt.schreibe(f"{ORDNER}/spec.md", spec_md(ober, teil))
    projekt.commit()
    (_, _, (links, _, breite, _), _), = zeilen(freigabe(projekt))
    assert links > satz.RAND + 6 + 1 and links + breite == pytest.approx(satz.HOCH[0] - satz.RAND - 6, abs=0.1)


# [utest~test_pruefzeugnis_nennt_die_beschreibung~1->req~ABN-0022~1]
def test_pruefzeugnis_nennt_die_beschreibung():
    a, = kennungen.lies_anforderungen(spec_md(anforderung()), Path("spec.md"))
    aussage = pruefzeugnis._wortlaut(a)["aussage"]
    assert aussage.split("\n\n")[1] == "Bild: Startbild" and kennungen.BILDSTELLE not in aussage
    absaetze = [x.text for x in satz.wortlaut(aussage, ["utest"], [], verbindlichkeit="MUST")]
    assert "<br/>Bild: Startbild<br/>" in absaetze[0].replace("<br/> ", "<br/>")


# [utest~test_fehlendes_bild_ist_im_dokument_sichtbar~1->req~ABN-0022~1]
def test_fehlendes_bild_ist_im_dokument_sichtbar(projekt, capsys):
    (projekt.wurzel / ORDNER / "bilder/start.png").unlink()
    projekt.commit()
    assert main(["freigabe", "--baseline", "baseline/1.0", "--wurzel", str(projekt.wurzel)]) == 0
    ausgabe = capsys.readouterr().out
    assert "„Startseite“ (USE-0001): Bild bilder/start.png nicht lesbar – den Grund nennt python -m nachweis pruefen" in ausgabe
    assert "Bild bilder/start.png nicht lesbar Startbild" in pdf_text(projekt.wurzel / "ausgabe/freigabe-baseline-1.0.pdf")


# [utest~test_beispielprojekt_zeigt_ein_bild~1->req~ABN-0022~1, req~ABN-0023~1, req~KET-0014~1]
def test_beispielprojekt_zeigt_ein_bild(git_repo):
    """Auch die beiden Versuche mit dem Bild aus „Ausprobieren“."""
    kopiere_beispiel(git_repo.wurzel)
    datei = git_repo.wurzel / "openspec/specs/temperaturlogger/bilder/statusleuchte.png"
    git_repo.commit()
    beschreibung = "Gerät von vorn: grün ohne Alarm, rot bei Alarm"
    funde = zeilen(freigabe(git_repo, "baseline/1.0"), "Gerät von")
    assert [f[1] for f in funde if f[0] > 1] == ["Bild", beschreibung]  # auf Seite 1 stehen die Logos
    assert befunde(git_repo) == []

    freigegeben(git_repo, ordner="nachweis/freigaben")
    datei.write_bytes((git_repo.wurzel / "nachweis/logos/muster-gmbh.png").read_bytes())
    eintrag, = aenderungen_seit(git_repo).text_geaendert
    assert eintrag.kennung == "req~USE-0002" and eintrag.geaenderte_bilder == (beschreibung,)
    datei.unlink()
    assert "„bilder/statusleuchte.png“ nicht gefunden" in befunde(git_repo)[0]


# ------------------------------------------------------------------------------------------------ Vergleich


@pytest.fixture
def freigegebenes(projekt):
    """Das Projekt mit freigegebener Baseline ``baseline/1.0``."""
    projekt.commit()
    freigegeben(projekt)
    projekt.commit("Freigabe")
    return projekt


def aenderungen_seit(repo):
    if repo.git("status", "--porcelain"):
        repo.commit()
    return generator.freigabe(repo.wurzel, stand.git_lauf(repo.wurzel), "baseline/2.0", repo.wurzel / "ausgabe")[2]


# [utest~test_bild_unter_gleichem_namen_ersetzt~1->req~ABN-0004~4, req~ABN-0023~1]
def test_bild_unter_gleichem_namen_ersetzt(freigegebenes, capsys):
    freigegebenes.schreibe_bytes(f"{ORDNER}/bilder/start.png", bild("blue"))
    freigegebenes.commit()
    assert main(["freigabe", "--baseline", "baseline/2.0", "--wurzel", str(freigegebenes.wurzel)]) == 0
    ausgabe = capsys.readouterr().out
    assert "1 Text geändert bei gleicher Revision, 0 unverändert" in ausgabe and "(Bild geändert: „Startbild“)" in ausgabe

    datei = freigegebenes.wurzel / "ausgabe/freigabe-baseline-2.0.pdf"
    funde = zeilen(datei, "Bisher", "Neu (", "Startbild", "Text geändert, Revision")
    assert [f[1] if f[1] != "Bild" else f[3] for f in funde[:7]] == [
        "Text geändert, Revision gleich",
        "Bisher (baseline/1.0, Rev. 1)", ROT, "Startbild",
        "Neu (Rev. 1)", BLAU, "Startbild –",
    ]
    text = pdf_text(datei)
    assert text.count("Startbild – Bild geändert") == 1
    assert "Der Text oder ein Bild hat sich geändert, die Revision nicht." in text
    assert "Wortlaut gleich; Bild geändert: „Startbild“." in text and dokumente.NUR_REIHENFOLGE not in text


def test_zwei_bilder_ersetzt(projekt, capsys):
    """Die Ausgabe nennt jedes geänderte Bild in eigener Klammer."""
    projekt.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung(f"Text.\n\n{STARTBILD}\n\n![Ende](bilder/ende.png)")))
    for farbe in ("red", "blue"):
        for name in ("start", "ende"):
            projekt.schreibe_bytes(f"{ORDNER}/bilder/{name}.png", bild(farbe, (400, 200 if name == "start" else 100)))
        projekt.commit()
        if farbe == "red":
            freigegeben(projekt)
            projekt.commit()
    assert main(["freigabe", "--baseline", "baseline/2.0", "--wurzel", str(projekt.wurzel)]) == 0
    assert "Bedeutung prüfen (Bild geändert: „Startbild“) (Bild geändert: „Ende“)\n" in capsys.readouterr().out


# [utest~test_unveraendertes_bild~1->req~ABN-0004~4]
def test_unveraendertes_bild(freigegebenes):
    """Auch dann, wenn die Datei neu geschrieben ist und Git Zeilenenden umwandelt."""
    freigegebenes.git("config", "core.autocrlf", "true")
    freigegebenes.schreibe_bytes(f"{ORDNER}/bilder/start.png", bild("red"))
    a = aenderungen_seit(freigegebenes)
    assert a.leer and a.unveraendert == 1


# [utest~test_neuer_dateiname_neue_revision~1->req~ABN-0023~1]
def test_neuer_dateiname_neue_revision(freigegebenes):
    """So empfehlen es die Konventionen. Dasselbe Bild erkennt der Vergleich dann an der Beschreibung."""
    freigegebenes.schreibe_bytes(f"{ORDNER}/bilder/start-2.png", bild("blue"))
    freigegebenes.schreibe(
        f"{ORDNER}/spec.md", spec_md(anforderung(AUSSAGE.replace("start.png", "start-2.png"), "req~USE-0001~2"))
    )
    freigegebenes.git("rm", "-q", "--cached", f"{ORDNER}/bilder/start.png")
    (freigegebenes.wurzel / ORDNER / "bilder/start.png").unlink()
    eintrag, = aenderungen_seit(freigegebenes).geaendert
    assert eintrag.geaenderte_bilder == ("Startbild",)
    funde = zeilen(freigegebenes.wurzel / "ausgabe/freigabe-baseline-2.0.pdf", "Startbild")
    assert [f[3] or f[1] for f in funde] == [ROT, "Startbild", BLAU, "Startbild –", BLAU, "Startbild"]


# [utest~test_nur_der_dateiname_geaendert~1->req~ABN-0023~1]
def test_nur_der_dateiname_geaendert(freigegebenes):
    freigegebenes.git("mv", f"{ORDNER}/bilder/start.png", f"{ORDNER}/bilder/anfang.png")
    freigegebenes.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung(AUSSAGE.replace("start.png", "anfang.png"))))
    eintrag, = aenderungen_seit(freigegebenes).text_geaendert
    assert eintrag.geaenderte_bilder == ()


# [utest~test_andere_beschreibung_ist_markiert~1->req~ABN-0023~1]
def test_andere_beschreibung_ist_markiert(freigegebenes):
    """Jedes Bild steht bei seiner Beschreibung, auch wenn ein zweites davor dazukommt."""
    freigegebenes.schreibe_bytes(f"{ORDNER}/bilder/neu.png", bild("blue"))
    neu = AUSSAGE.replace(STARTBILD, "![Anmeldung](bilder/neu.png)\n\n![Startseite in Rot](bilder/start.png)")
    freigegebenes.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung(neu)))
    eintrag, = aenderungen_seit(freigegebenes).text_geaendert
    assert eintrag.geaenderte_bilder == () and eintrag.bild_geaendert == (False, False)
    funde = zeilen(freigegebenes.wurzel / "ausgabe/freigabe-baseline-2.0.pdf", "Startbild", "Anmeldung", "Startseite in")
    assert [f[3] or f[1] for f in funde[:6]] == [ROT, "Startbild", BLAU, "Anmeldung", ROT, "Startseite in Rot"]


# [utest~test_entfallene_anforderung_mit_bild~1->req~ABN-0023~1]
def test_entfallene_anforderung_mit_bild(freigegebenes):
    """Das Bild kommt aus der Baseline: Im Arbeitsverzeichnis gibt es die Datei nicht mehr."""
    (freigegebenes.wurzel / ORDNER / "bilder/start.png").unlink()
    freigegebenes.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung("Etwas anderes.", "req~USE-0009~1", "Anderes")))
    assert len(aenderungen_seit(freigegebenes).entfallen) == 1
    datei = freigegebenes.wurzel / "ausgabe/freigabe-baseline-2.0.pdf"
    funde = zeilen(datei, "Entfallen", "Bisher", "Startbild")
    assert [f[3] or f[1] for f in funde] == ["Entfallen", "Bisher (baseline/1.0, Rev. 1)", ROT, "Startbild"]


# [utest~test_altes_bild_nicht_lesbar~1->req~ABN-0023~1]
def test_altes_bild_nicht_lesbar(projekt):
    """Wie bei Git LFS ohne geladene Datei: Im Repository steht nur der Verweis."""
    projekt.schreibe_bytes(f"{ORDNER}/bilder/start.png", b"version https://git-lfs.github.com/spec/v1\n")
    projekt.commit()
    freigegeben(projekt)
    projekt.schreibe_bytes(f"{ORDNER}/bilder/start.png", bild("blue"))
    assert len(aenderungen_seit(projekt).text_geaendert) == 1
    text = pdf_text(projekt.wurzel / "ausgabe/freigabe-baseline-2.0.pdf")
    assert "Bild aus baseline/1.0 nicht lesbar Startbild Von dort" in text and "Startbild – Bild geändert" in text


# [utest~test_bild_fehlte_in_der_baseline~1->req~ABN-0004~4]
def test_bild_fehlte_in_der_baseline(projekt):
    """Der Auftraggeber hat es nie gesehen: Kommt es dazu, ist das eine Änderung."""
    (projekt.wurzel / ORDNER / "bilder/start.png").unlink()
    projekt.commit()
    freigegeben(projekt)
    assert aenderungen_seit(projekt).unveraendert == 1
    projekt.schreibe_bytes(f"{ORDNER}/bilder/start.png", bild())
    assert len(aenderungen_seit(projekt).text_geaendert) == 1


# [utest~test_bild_mit_umlaut_im_namen~1->req~ABN-0004~4, req~ABN-0023~1]
def test_bild_mit_umlaut_im_namen(projekt):
    projekt.schreibe_bytes(f"{ORDNER}/bilder/übersicht.png", bild("red"))
    projekt.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung("Text.\n\n![Übersicht](bilder/übersicht.png)")))
    projekt.commit()
    freigegeben(projekt)
    assert aenderungen_seit(projekt).unveraendert == 1
    projekt.schreibe_bytes(f"{ORDNER}/bilder/übersicht.png", bild("blue"))
    eintrag, = aenderungen_seit(projekt).text_geaendert
    assert eintrag.geaenderte_bilder == ("Übersicht",)
    assert ROT in [f[3] for f in gezeichnet(projekt.wurzel / "ausgabe/freigabe-baseline-2.0.pdf")]


# [utest~test_pruefung_nennt_ersetztes_bild_ohne_grund~1->req~ABN-0018~1]
def test_pruefung_nennt_ersetztes_bild_ohne_grund(freigegebenes):
    def hinweise() -> list[str]:
        ergebnis = pruefung.pruefe_projekt(freigegebenes.wurzel, ALLES_NACHGEWIESEN, stand.git_lauf(freigegebenes.wurzel))
        return [h for h in ergebnis.hinweise if "Änderungsgrund" in h]

    assert hinweise() == []  # dasselbe Bild wie in der Baseline ist keine Änderung
    freigegebenes.schreibe_bytes(f"{ORDNER}/bilder/start.png", bild("blue"))
    hinweis, = hinweise()
    assert "1 Anforderung seit baseline/1.0 geändert, ohne neuen Änderungsgrund: USE-0001" in hinweis


# [utest~test_aufrufe_fuer_viele_bilder~1->req~ABN-0004~4]
def test_aufrufe_fuer_viele_bilder(monkeypatch):
    """Jeder Pfad wird einmal gefragt, hinter ``--``. Ein Tabulator im Namen gehört zum Pfad."""
    monkeypatch.setattr(bilder, "JE_AUFRUF", 2)
    aufrufe: list[list[str]] = []

    def git(args: list[str]) -> subprocess.CompletedProcess:
        aufrufe.append(args)
        return subprocess.CompletedProcess(args, 0, "".join(f"100644 blob k-{p[0]}\t{p}\0" for p in args[4:]), "")

    assert staende._bildkennungen(git, "v1", ["a\tb.png", "c.png", "d.png"]) == {"a\tb.png": "k-a", "c.png": "k-c", "d.png": "k-d"}
    assert aufrufe == [["ls-tree", "-z", "v1", "--", "a\tb.png", "c.png"], ["ls-tree", "-z", "v1", "--", "d.png"]]


# [utest~test_viele_bilder_in_mehreren_aufrufen~1->req~ABN-0004~4]
def test_viele_bilder_in_mehreren_aufrufen(projekt, monkeypatch):
    """Mehr Bilder, als in einen Git-Aufruf passen; ohne Git rechnet der Vergleich die Kennung selbst aus."""
    monkeypatch.setattr(bilder, "JE_AUFRUF", 2)
    namen = [f"b{n}.png" for n in range(5)]
    for n, name in enumerate(namen):
        projekt.schreibe_bytes(f"{ORDNER}/bilder/{name}", bild((n, 0, 0)))
    text = "\n\n".join(f"![{name}](bilder/{name})" for name in namen)
    projekt.schreibe(f"{ORDNER}/spec.md", spec_md(anforderung(f"Text.\n\n{text}")))
    projekt.commit()
    git = stand.git_lauf(projekt.wurzel)
    aus_git = staende.lies_stand(git, "HEAD")[0].bildkennungen
    aktuell = kennungen.sammle(projekt.wurzel / "openspec/specs")
    assert len(set(aus_git)) == 5 and all(aus_git)
    assert bilder.im_arbeitsverzeichnis(aktuell, projekt.wurzel, git)[0].bildkennungen == aus_git
    kein_git = lambda args: subprocess.CompletedProcess(args, 127, "", "git ist nicht installiert")  # noqa: E731
    assert bilder.im_arbeitsverzeichnis(aktuell, projekt.wurzel, kein_git)[0].bildkennungen == aus_git
