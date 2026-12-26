"""Vergleich zweier Stände (ab 1.16.0): Stände bestimmen, Anforderungen und Begriffe zuordnen, ``vergleich.pdf`` und die
Ausgabe des Befehls. Der Text bis auf den Buchstaben steht in ``test_vergleich_text.py``."""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import pytest

from abbild import abbild
from hilfen import GitRepo, anforderung_neu, bild, gezeichnet, pdf_seiten, pdf_text, spec_md
from nachweis import kennungen, satz, stand, vergleich
from nachweis.__main__ import main
from nachweis.unterschiede import ENTFERNT, ENTFERNT_BLASS, GEAENDERT, GLEICH, NEU as NEUER_TEXT, NEU_BLASS, Bildzug
from nachweis.vergleich import ENTFALLEN, NEU, UNVERAENDERT
from test_vergleich_text import STEHT, WAR, lesbar

SPEC = "openspec/specs/logger/spec.md"
ALARM = "Wenn die Temperatur 28 °C überschreitet, löst das Gerät einen Alarm aus."
WARMER = ALARM.replace("28 °C", "30 °C")
TOML = '[projekt]\nname = "Temperaturlogger"\n\n[matrix]\nausgabe = "ausgabe"\n\n[kuerzel]\nSAF = "Safety"\nFNC = "Funktion"\nUSE = "Bedienung"\n'
GLOSSAR = "| Begriff | Bedeutung | Kundenwort | Bezug |\n|---|---|---|---|\n"
MESSEN = anforderung_neu("req~FNC-0001~1", "Messen", aussage="Das Gerät misst jede Minute.")
ANZEIGE = anforderung_neu("req~USE-0001~1", "Anzeige", aussage="Die Anzeige zeigt den Messwert.", stufe="SHOULD")
KRAEFTIG_ROT, KRAEFTIG_GRUEN, BLASS_ROT, BLASS_GRUEN = (satz.HINTERLEGT[a][1] for a in (ENTFERNT, NEUER_TEXT, ENTFERNT_BLASS, NEU_BLASS))


def saf(revision: int = 1, aussage: str = ALARM, titel: str = "Alarm", **felder) -> str:
    return anforderung_neu(f"req~SAF-0001~{revision}", titel, aussage=aussage, **felder)


@pytest.fixture
def repo(tmp_path, monkeypatch) -> GitRepo:
    """Ein Projekt mit drei Anforderungen und der Baseline baseline/1.0 vom 01.12.2026."""
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setenv(name, "2026-12-01T10:00:00+01:00")
    monkeypatch.setenv("GIT_AUTHOR_NAME", "A. Autor")
    r = GitRepo(tmp_path / "projekt")
    r.schreibe(".gitignore", "ausgabe/\n")
    r.schreibe("nachweis.toml", TOML)
    r.schreibe(SPEC, spec_md(saf(), MESSEN, ANZEIGE))
    r.commit("Geheimer Grund")
    r.tag("baseline/1.0")
    return r


def befehl(r: GitRepo, *argumente: str) -> int:
    return main(["vergleich", *argumente, "--wurzel", str(r.wurzel)])


def dokument(r: GitRepo) -> Path:
    return r.wurzel / "ausgabe/vergleich.pdf"


def lies(r: GitRepo, *staende: str, **angaben) -> vergleich.Vergleich:
    return vergleich.erstelle(r.wurzel, stand.git_lauf(r.wurzel), *staende, **angaben)


def eintrag(v: vergleich.Vergleich, titel: str = "Alarm") -> vergleich.Eintrag:
    return next(e for e in v.eintraege if e.jetzt.titel == titel)


def arten(v: vergleich.Vergleich) -> list[tuple[str, str]]:
    return [(e.jetzt.titel, e.art) for e in v.eintraege]


def aussage(e: vergleich.Eintrag) -> str:
    return lesbar(e.aussage.teile)


# ---------------------------------------------------------------- VGL-0001: Stände


# [itest~test_zwei_baselines~1->req~VGL-0001~1]
def test_zwei_baselines(repo, capsys):
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), MESSEN, ANZEIGE))
    repo.commit()
    repo.tag("baseline/1.1")
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), MESSEN.replace("Minute", "Stunde"), ANZEIGE))
    vorher = {d: d.read_bytes() for d in repo.wurzel.rglob("*") if d.is_file()}
    assert befehl(repo, "baseline/1.0", "baseline/1.1") == 0
    text = pdf_text(dokument(repo))
    assert "28 °C 30 °C" in text and "Stunde" not in text
    nachher = {d: d.read_bytes() for d in repo.wurzel.rglob("*") if d.is_file()}
    assert nachher.keys() - vorher.keys() == {dokument(repo)}
    # Git frischt beim Lesen seinen Index auf; Dateien des Projekts und Verweise bleiben, wie sie waren.
    assert {d for d in vorher if vorher[d] != nachher[d]} <= {repo.wurzel / ".git/index"}


# [utest~test_ohne_angabe_letzter_commit~1->req~VGL-0001~1]
def test_ohne_angabe_letzter_commit(repo):
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), MESSEN, ANZEIGE))
    repo.commit()
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), MESSEN.replace("Minute", "Stunde"), ANZEIGE))
    v = lies(repo)
    assert arten(v) == [("Alarm", UNVERAENDERT), ("Messen", GEAENDERT), ("Anzeige", UNVERAENDERT)]
    assert (v.von.name, v.bis.name) == ("letzter Commit", "Arbeitsstand, nicht eingecheckt")
    # Auch eine neue Datei, die Git noch nicht kennt, gehört zum Arbeitsstand.
    repo.schreibe("openspec/specs/neu/spec.md", spec_md(anforderung_neu("req~FNC-0009~1", "Ganz neu")))
    assert ("Ganz neu", NEU) in arten(lies(repo))


# [utest~test_tag_gilt_vor_branch~1->req~VGL-0001~1]
def test_tag_gilt_vor_branch(repo):
    am_tag = repo.git("rev-parse", "HEAD").strip()
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), MESSEN, ANZEIGE))
    repo.commit()
    repo.git("branch", "baseline/1.0")
    v = lies(repo, "baseline/1.0")
    assert v.von.commit == am_tag[:12]
    assert eintrag(v).art == GEAENDERT


# [utest~test_namen_der_staende~1->req~VGL-0001~1]
def test_namen_der_staende(repo):
    erster = repo.git("rev-parse", "HEAD").strip()
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), MESSEN, ANZEIGE))
    zweiter = repo.commit()
    v = lies(repo, erster[:7].upper(), "main")
    assert (v.von.name, v.von.commit, v.von.commit_text) == (f"Commit {erster[:12]}", erster[:12], f"Commit {erster[:12]}")
    assert (v.bis.name, v.bis.commit, v.bis.zeitpunkt) == ("main", zweiter[:12], "2026-12-01T10:00:00+01:00")
    v = lies(repo, "HEAD~1")
    assert (v.von.name, v.von.commit) == ("HEAD~1", erster[:12])
    assert (v.bis.name, v.bis.commit_text) == ("Arbeitsstand", f"Commit {zweiter[:12]}")
    repo.schreibe("notizen.txt", "keine Anforderung\n")
    assert lies(repo, "HEAD~1").bis.name == "Arbeitsstand"


# [utest~test_unbekannter_stand~1->req~VGL-0001~1]
@pytest.mark.parametrize("staende", [("baseline/9.9",), ("baseline/1.0", "baseline/9.9"), ("baseline/9.9", "HEAD")])
def test_unbekannter_stand(repo, capsys, staende):
    assert befehl(repo, *staende) == 2
    assert capsys.readouterr().err == "Fehler: Den Stand baseline/9.9 gibt es im Repository nicht\n"
    assert not dokument(repo).exists()


# [utest~test_unbekannter_stand_im_flachen_klon~1->req~VGL-0001~1]
def test_unbekannter_stand_im_flachen_klon(repo, tmp_path, capsys):
    repo.schreibe("a.txt", "a\n")
    repo.commit()
    klon = GitRepo(tmp_path / "klon")
    klon.git("fetch", "-q", "--depth=1", "--no-tags", repo.wurzel.as_uri(), "main")
    klon.git("reset", "-q", "--hard", "FETCH_HEAD")
    assert befehl(klon, "baseline/1.0") == 2
    fehler = capsys.readouterr().err
    assert "Den Stand baseline/1.0 gibt es im Repository nicht. " in fehler and "flach" in fehler


# [utest~test_ohne_repository_oder_commit~1->req~VGL-0001~1]
def test_ohne_repository_oder_commit(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    ordner = tmp_path / "leer"
    (ordner / SPEC).parent.mkdir(parents=True)
    (ordner / SPEC).write_text(spec_md(saf()), encoding="utf-8")
    (ordner / "nachweis.toml").write_text(TOML, encoding="utf-8")
    assert main(["vergleich", "--wurzel", str(ordner)]) == 2
    assert "kein Git-Repository; ohne Git ist nur vergleich --vorschlag NAME möglich" in capsys.readouterr().err
    delta = ordner / "openspec/changes/weg/specs/logger/spec.md"
    delta.parent.mkdir(parents=True)
    delta.write_text("## REMOVED Requirements\n\n### Requirement: Alarm\n", encoding="utf-8")
    assert main(["vergleich", "--vorschlag", "weg", "--wurzel", str(ordner)]) == 0
    assert "nach Übernahme des Vorschlags weg · kein Commit · " in capsys.readouterr().out
    r = GitRepo(ordner)
    assert befehl(r) == 2
    assert "Das Repository hat noch keinen Commit" in capsys.readouterr().err


# [utest~test_vergleich_im_unterordner~1->req~VGL-0001~1]
def test_vergleich_im_unterordner(repo, capsys):
    """Git liest Dateien eines Stands ab dem obersten Ordner; hier käme stillschweigend der falsche heraus."""
    repo.schreibe("teil/nachweis.toml", TOML)
    repo.schreibe(f"teil/{SPEC}", spec_md(saf(aussage="Etwas anderes.")))
    assert main(["vergleich", "HEAD", "--wurzel", str(repo.wurzel / "teil")]) == 2
    assert "Das Projekt liegt im Unterordner teil/ des Repositorys" in capsys.readouterr().err


# [utest~test_kein_unterschied~1->req~VGL-0001~1]
def test_kein_unterschied(repo, capsys):
    repo.schreibe(SPEC, spec_md(MESSEN, saf().replace("überschreitet, löst", "überschreitet,\nlöst"), ANZEIGE))
    assert befehl(repo) == 0
    aus = capsys.readouterr().out
    assert "Kein Unterschied: Anforderungen und Begriffe sind gleich – kein Dokument geschrieben" in aus
    assert not dokument(repo).exists() and "früheren Vergleich" not in aus
    repo.schreibe("ausgabe/vergleich.pdf", "von gestern")
    assert befehl(repo) == 0
    assert f"Von einem früheren Vergleich liegt noch da: {dokument(repo)}" in capsys.readouterr().out
    assert dokument(repo).read_text() == "von gestern"


# [utest~test_stand_ohne_anforderungen~1->req~VGL-0001~1]
def test_stand_ohne_anforderungen(repo, capsys):
    (repo.wurzel / SPEC).unlink()
    repo.commit()
    assert befehl(repo, "HEAD", "baseline/1.0") == 0
    aus = capsys.readouterr().out
    assert "Hinweis: HEAD enthält keine Anforderungen" in aus
    assert "Anforderungen: 3 neu, 0 geändert, 0 entfallen, 0 unverändert" in aus


# ---------------------------------------------------------------- VGL-0002: Vorschlag


def vorschlag(r: GitRepo, delta: str, name: str = "hoehere-grenze") -> None:
    r.schreibe(f"openspec/changes/{name}/proposal.md", "## Why\n\nVertraulich: Der Kunde weiß es noch nicht.\n")
    r.schreibe(f"openspec/changes/{name}/specs/logger/spec.md", delta)


# [utest~test_vorschlag_vergleichen~1->req~VGL-0002~1]
def test_vorschlag_vergleichen(repo, capsys):
    neu = anforderung_neu("req~SAF-0002~1", "Quittieren", aussage="Die Taste löscht den Alarm.")
    vorschlag(repo, f"## ADDED Requirements\n\n{neu}\n## MODIFIED Requirements\n\n{saf(2, WARMER)}\n"
                    "## REMOVED Requirements\n\n### Requirement: Anzeige\n\n**Reason**: x\n")
    v = lies(repo, name="hoehere-grenze")
    assert arten(v) == [("Alarm", GEAENDERT), ("Messen", UNVERAENDERT), ("Anzeige", ENTFALLEN), ("Quittieren", NEU)]
    assert befehl(repo, "--vorschlag", "hoehere-grenze") == 0
    aus = capsys.readouterr().out
    assert "bisher: Arbeitsstand · Commit " in aus and "neu:    nach Übernahme des Vorschlags hoehere-grenze · beruht auf Commit " in aus
    text = pdf_text(dokument(repo))
    assert "Die Taste löscht den Alarm." in text and "Vertraulich" not in text


# [utest~test_vorschlag_benennt_um~1->req~VGL-0002~1]
def test_vorschlag_benennt_um(repo):
    vorschlag(repo, "## RENAMED Requirements\n\n- FROM: `### Requirement: Alarm`\n- TO: `### Requirement: Alarme`\n")
    v = lies(repo, name="hoehere-grenze")
    assert arten(v) == [("Alarme", GEAENDERT), ("Messen", UNVERAENDERT), ("Anzeige", UNVERAENDERT)]
    assert lesbar(eintrag(v, "Alarme").titel) == "[~Alarm~] {~Alarm~}{+e+}"


# [utest~test_vorschlag_mit_fehler~1->req~VGL-0002~1]
def test_vorschlag_mit_fehler(repo, capsys):
    vorschlag(repo, f"## MODIFIED Requirements\n\n{saf(titel='Ton')}")
    assert befehl(repo, "--vorschlag", "hoehere-grenze") == 2
    assert "„Ton“ soll geändert werden, gehört aber nicht zu den gültigen Anforderungen" in capsys.readouterr().err
    assert befehl(repo, "--vorschlag", "gibtsnicht") == 2
    assert "Den Vorschlag gibtsnicht gibt es nicht. Offen sind: hoehere-grenze" in capsys.readouterr().err
    for staende in (("baseline/1.0",), ("baseline/1.0", "HEAD")):
        assert befehl(repo, *staende, "--vorschlag", "hoehere-grenze") == 2
        assert capsys.readouterr().err == "Fehler: --vorschlag steht allein, ohne VON und BIS\n"
    assert not dokument(repo).exists()


# ---------------------------------------------------------------- VGL-0003: Dokument


# [utest~test_erste_seite~1->req~VGL-0003~1]
def test_erste_seite(repo, monkeypatch):
    commit = repo.git("rev-parse", "--short=12", "HEAD").strip()
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), ANZEIGE, anforderung_neu("req~FNC-0002~1", "Speichern")))
    jetzt = dt.datetime(2026, 12, 24, 9, 30, tzinfo=dt.timezone(dt.timedelta(hours=1)))
    monkeypatch.setattr(vergleich.stand, "ermittle", lambda git, baseline, _, echt=stand.ermittle: echt(git, baseline, jetzt))
    assert befehl(repo, "baseline/1.0") == 0
    erste = pdf_seiten(dokument(repo))[0]
    assert f"BISHER baseline/1.0 Commit {commit} 01.12.2026, 10:00 Uhr (UTC+1)" in erste
    assert f"NEU Arbeitsstand, nicht eingecheckt beruht auf Commit {commit} 24.12.2026, 09:30 Uhr (UTC+1)" in erste
    assert re.search(r"1 ?neu ?1 ?geändert ?1 ?entfallen ?1 ?unverändert", erste)
    assert "Dieses Dokument dient dem Lesen und Besprechen. Es ist keine Freigabe." in erste
    for bedeutung in ("Kräftig rot und durchgestrichen", "Kräftig grün und unterstrichen", "Blass: ", "Blass mit Hinweis: "):
        assert bedeutung in erste
    assert "bisher: baseline/1.0 · neu: Arbeitsstand, nicht eingecheckt Seite 1 von" in erste
    assert all("keine Freigabe" in seite for seite in pdf_seiten(dokument(repo)))


# [utest~test_ganzes_dokument_oder_nur_geaenderte~1->req~VGL-0003~1]
def test_ganzes_dokument_oder_nur_geaenderte(repo):
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), MESSEN, ANZEIGE))
    assert befehl(repo) == 0
    text = pdf_text(dokument(repo))
    assert "Das Gerät misst jede Minute." in text and "Die Anzeige zeigt den Messwert." in text
    assert "nicht aufgeführt" not in text
    # Nur die geänderte ist markiert: Revision und Grenze, je alt und neu.
    ab_seite_2 = abbild(dokument(repo)).split("Seite 2", 1)[1]
    farben = re.findall(r"Fläche (#\w+)", ab_seite_2)
    assert [farben.count(f) for f in (KRAEFTIG_ROT, KRAEFTIG_GRUEN, BLASS_ROT, BLASS_GRUEN)] == [2, 2, 0, 0]
    assert befehl(repo, "--nur-geaenderte") == 0
    text = pdf_text(dokument(repo))
    assert "28 °C 30 °C" in text and "2 unveränderte Anforderungen sind nicht aufgeführt." in text
    assert "Das Gerät misst jede Minute." not in text and "Die Anzeige zeigt den Messwert." not in text


# [utest~test_entfallene_an_ihrer_stelle~1->req~VGL-0003~1]
def test_entfallene_an_ihrer_stelle(repo):
    neu = anforderung_neu("req~FNC-0002~1", "Speichern")
    repo.schreibe(SPEC, spec_md(saf(), neu, ANZEIGE))
    assert arten(lies(repo)) == [("Alarm", UNVERAENDERT), ("Messen", ENTFALLEN), ("Speichern", NEU), ("Anzeige", UNVERAENDERT)]
    repo.schreibe(SPEC, spec_md(MESSEN, ANZEIGE))
    assert arten(lies(repo)) == [("Alarm", ENTFALLEN), ("Messen", UNVERAENDERT), ("Anzeige", UNVERAENDERT)]
    repo.schreibe(SPEC, spec_md(saf()))
    assert arten(lies(repo)) == [("Alarm", UNVERAENDERT), ("Messen", ENTFALLEN), ("Anzeige", ENTFALLEN)]
    assert befehl(repo) == 0
    text = pdf_text(dokument(repo))
    assert "FNC-0001 Rev. 1 Messen entfallen · Bereich Funktion" in text


# [utest~test_entfallene_datei~1->req~VGL-0003~1]
def test_entfallene_datei(repo):
    """Fällt die erste einer Datei weg, steht sie vor der nächsten dieser Datei; fällt die ganze Datei weg, hinter der
    Datei davor."""
    a, b = anforderung_neu("req~FNC-0008~1", "Zeit A"), anforderung_neu("req~FNC-0009~1", "Zeit B")
    repo.schreibe("openspec/specs/zeit/spec.md", spec_md(a, b))
    repo.commit()
    repo.schreibe("openspec/specs/zeit/spec.md", spec_md(b))
    repo.schreibe("openspec/specs/neu/spec.md", spec_md(anforderung_neu("req~FNC-0007~1", "Neu")))
    assert [t for t, _ in arten(lies(repo))] == ["Alarm", "Messen", "Anzeige", "Neu", "Zeit A", "Zeit B"]
    (repo.wurzel / "openspec/specs/zeit/spec.md").unlink()
    assert [t for t, _ in arten(lies(repo))] == ["Alarm", "Messen", "Anzeige", "Zeit A", "Zeit B", "Neu"]


# [utest~test_nichts_internes_im_dokument~1->req~VGL-0003~1]
def test_nichts_internes_im_dokument(repo):
    repo.schreibe(SPEC, spec_md(saf(2, WARMER, titel="Alarm"), MESSEN, ANZEIGE))
    vorschlag(repo, "x", name="archive/2026-12-02-hoehere-grenze")
    repo.commit("Streng geheime Nachricht")
    assert befehl(repo, "baseline/1.0", "HEAD") == 0
    text = pdf_text(dokument(repo))
    for wort in ("Autor", "example.invalid", "Geheimer", "geheime", "Vertraulich", "hoehere-grenze"):
        assert wort not in text


# ---------------------------------------------------------------- VGL-0004 und VGL-0005: Markierungen im Dokument


# [utest~test_farben_im_dokument~1->req~VGL-0004~1]
def test_farben_im_dokument(repo):
    """Durchgestrichen und unterstrichen, damit Alt und Neu auch in Graustufen zu unterscheiden sind."""
    teile = [("alt", ENTFERNT), (" ", GLEICH), ("neu", NEUER_TEXT), (" ", GLEICH), ("a", ENTFERNT_BLASS), ("b", NEU_BLASS)]
    assert satz.markup(satz.mit_marken(teile)) == (
        f"<font backColor='{KRAEFTIG_ROT}'><strike>alt</strike></font> <font backColor='{KRAEFTIG_GRUEN}'><u>neu</u></font> "
        f"<font backColor='{BLASS_ROT}'>a</font><font backColor='{BLASS_GRUEN}'>b</font>"
    )
    assert satz.markup(satz.mit_marken([("< & req~SAF-0001~1", ENTFERNT)])) == (
        f"<font backColor='{KRAEFTIG_ROT}'><strike>&lt; &amp; SAF-0001 Rev. 1</strike></font>"
    )


# [utest~test_langer_markierter_text_ueber_seiten~1->req~VGL-0004~1]
def test_langer_markierter_text_ueber_seiten(repo):
    lang = " ".join(f"Das Gerät erfüllt Punkt {n} der Liste." for n in range(1, 500))
    repo.schreibe(SPEC, spec_md(saf(aussage=lang), MESSEN, ANZEIGE))
    assert befehl(repo) == 0
    seiten = pdf_seiten(dokument(repo))
    anfang, ende = (next(n for n, s in enumerate(seiten) if f"Punkt {x} der" in s) for x in (1, 499))
    assert ende > anfang + 1
    assert all(f"Punkt {n} der" in " ".join(seiten) for n in range(1, 500))


# [utest~test_szenarien_vertauscht~1->req~VGL-0005~1]
def test_szenarien_vertauscht(repo):
    a, b = "#### Scenario: A\n- **WHEN** a\n- **THEN** b\n", "#### Scenario: B\n- **WHEN** c\n- **THEN** d\n"
    rumpf = saf().split("#### Scenario")[0]
    repo.schreibe(SPEC, spec_md(f"{rumpf}{a}\n{b}"))
    repo.commit()
    repo.schreibe(SPEC, spec_md(f"{rumpf}{b}\n{a}"))
    e = eintrag(lies(repo))
    assert e.art == GEAENDERT and e.aussage.gleich
    alle = [lesbar(s.titel) for s in e.szenarien]
    assert len(alle) == 3 and sorted(x[:2] for x in alle if x[0] in "[{") == ["[~", "{~"]
    assert any(x.endswith(WAR) for x in alle) and any(x.endswith(STEHT) for x in alle)
    text = "".join(lesbar(x) for s in e.szenarien for schritt in s.schritte for x in schritt)
    assert "[-" not in text and "{+" not in text


# [utest~test_schritt_verschoben_und_geaendert~1->req~VGL-0005~1]
def test_schritt_verschoben_und_geaendert(repo):
    """Auch über Szenarien hinweg; ein geändertes Szenario behält über den Titel seinen Platz."""
    kopf = saf().split("#### Scenario")[0]
    repo.schreibe(SPEC, spec_md(
        f"{kopf}#### Scenario: Warm\n- **WHEN** es 28 °C warm ist\n- **AND** jemand die Taste drückt\n- **THEN** blinkt es\n\n"
        "#### Scenario: Kalt\n- **WHEN** es kalt ist\n- **THEN** bleibt alles dunkel\n"
    ))
    repo.commit()
    repo.schreibe(SPEC, spec_md(
        f"{kopf}#### Scenario: Warm\n- **WHEN** es 30 °C warm ist\n- **THEN** blinkt es\n\n"
        "#### Scenario: Kalt\n- **WHEN** es kalt ist\n- **AND** jemand die Taste drückt\n- **THEN** bleibt alles dunkel\n"
    ))
    warm, kalt = eintrag(lies(repo)).szenarien
    assert [(lesbar(w), lesbar(t)) for w, t in warm.schritte] == [
        ("WHEN", "es [-28 °C-] {+30 °C+} warm ist"), ("[~AND~]", f"[~jemand die Taste drückt~] {WAR}"), ("THEN", "blinkt es"),
    ]
    assert [(lesbar(w), lesbar(t)) for w, t in kalt.schritte] == [
        ("WHEN", "es kalt ist"), ("{~AND~}", f"{{~jemand die Taste drückt~}} {STEHT}"), ("THEN", "bleibt alles dunkel"),
    ]


# [utest~test_szenario_umbenannt~1->req~VGL-0004~1]
def test_szenario_umbenannt(repo):
    repo.schreibe(SPEC, spec_md(saf().replace("Scenario: S", "Scenario: Zu warm"), MESSEN, ANZEIGE))
    repo.commit()
    repo.schreibe(SPEC, spec_md(saf().replace("Scenario: S", "Scenario: Sehr warm"), MESSEN, ANZEIGE))
    (s,) = eintrag(lies(repo)).szenarien
    assert lesbar(s.titel) == "[-Zu-] {+Sehr+} warm"
    assert [lesbar(t) for _, t in s.schritte] == ["a", "b"]


# [utest~test_satz_wandert_in_andere_anforderung~1->req~VGL-0005~1]
def test_satz_wandert_in_andere_anforderung(repo):
    satz_ = "Der Ton ist abschaltbar."
    repo.schreibe(SPEC, spec_md(saf(aussage=f"{ALARM} {satz_}"), MESSEN, ANZEIGE))
    repo.commit()
    repo.schreibe(SPEC, spec_md(saf(), MESSEN.replace("jede Minute.", f"jede Minute. {satz_}"), ANZEIGE))
    v = lies(repo)
    assert aussage(eintrag(v)) == f"{ALARM} [-{satz_}-]"
    assert aussage(eintrag(v, "Messen")) == f"Das Gerät misst jede Minute. {{+{satz_}+}}"


# [utest~test_anforderung_in_anderer_datei~1->req~VGL-0005~1]
def test_anforderung_in_anderer_datei(repo):
    repo.schreibe(SPEC, spec_md(MESSEN, ANZEIGE))
    repo.schreibe("openspec/specs/alarm/spec.md", spec_md(saf()))
    v = lies(repo)
    assert v.leer and len(v.eintraege) == 3


# ---------------------------------------------------------------- VGL-0006: Angaben, Bilder, Kennungen


# [utest~test_jede_angabe~1->req~VGL-0006~1]
def test_jede_angabe(repo):
    repo.schreibe(SPEC, spec_md(anforderung_neu(
        "req~SAF-0001~1", "Alarm", "SHOULD", ALARM, "impl, utest", kundenkennung="LH-1, LH-2", teil_von="req~FNC-0001~1",
    ), MESSEN, ANZEIGE))
    repo.commit()
    neu = anforderung_neu(
        "req~SAF-0001~2", "Alarm", "MUST", ALARM, "impl, meas", "intern", "LH-2, LH-3", "req~FNC-0001~2",
    )
    neu = neu.replace("Verbindlichkeit: MUST\n", "Verbindlichkeit: MUST\n\nÄnderungsgrund: Wunsch des Kunden\n")
    repo.schreibe(SPEC, spec_md(neu, MESSEN, ANZEIGE))
    e = eintrag(lies(repo))
    assert e.art == GEAENDERT and e.aussage.gleich and e.revisionen == "Rev. 1 → Rev. 2"
    assert lesbar(e.kennung) == "SAF-0001 [-Rev. 1-] {+Rev. 2+}"
    assert [lesbar(m) for m in e.merkmale] == [
        "Kunde [-LH-1-], LH-2, {+LH-3+}", "Verbindlichkeit [-SHOULD-] {+MUST+}", "{+intern+}",
        "Teil von FNC-0001 [-Rev. 1-] {+Rev. 2+}",
    ]
    assert lesbar(e.wort) == "[-Soll-] {+Muss+}"
    assert lesbar(e.grund) == "{+Wunsch des Kunden+}"
    assert lesbar(e.nachweis) == "Umsetzung, [-automatischer Test-], {+Messung+}"
    assert befehl(repo) == 0
    text = pdf_text(dokument(repo))
    assert "SAF-0001 Rev. 1 Rev. 2 Alarm geändert · Bereich Safety" in text
    assert "Änderungsgrund: Wunsch des Kunden" in text and "Soll Muss: Wenn die Temperatur" in text


# [utest~test_bild_ausgetauscht~1->req~VGL-0006~1]
def test_bild_ausgetauscht(repo):
    """Gleicher Name, anderer Inhalt: beide Bilder, gerahmt und beschriftet, das bisherige zuerst."""
    leuchte = anforderung_neu("req~USE-0002~1", "Leuchte", aussage="So sieht sie aus:\n\n![Leuchte von vorn](bilder/leuchte.png)\n\nEnde.")
    ort = "openspec/specs/logger/bilder/leuchte.png"
    repo.schreibe(SPEC, spec_md(leuchte))
    repo.schreibe_bytes(ort, bild("red"))
    repo.commit()
    repo.schreibe_bytes(ort, bild("green"))
    v = lies(repo)
    e = eintrag(v, "Leuchte")
    assert e.art == GEAENDERT and v.bis.name == "Arbeitsstand, nicht eingecheckt"
    assert e.aussage.bilder == (Bildzug(True, 0, ENTFERNT), Bildzug(False, 0, NEUER_TEXT))
    assert befehl(repo) == 0
    folge = [(text, farbe) for seite, text, _, farbe in gezeichnet(dokument(repo)) if seite > 1 and text in ("Bild", "bisher", "neu")]
    assert folge == [("bisher", None), ("Bild", (255, 0, 0)), ("neu", None), ("Bild", (0, 128, 0))]
    rahmen = [z for z in abbild(dokument(repo)).splitlines() if z.startswith("Linie") and " 3.0:" in z]
    assert [z.split()[1] for z in rahmen] == [KRAEFTIG_ROT, KRAEFTIG_GRUEN]


# [utest~test_bild_fehlt~1->req~VGL-0006~1]
def test_bild_fehlt(repo):
    leuchte = anforderung_neu("req~USE-0002~1", "Leuchte", aussage="So sieht sie aus:\n\n![Leuchte von vorn](bilder/leuchte.png)")
    ort = "openspec/specs/logger/bilder/leuchte.png"
    repo.schreibe(SPEC, spec_md(leuchte))
    repo.schreibe_bytes(ort, bild("red"))
    repo.commit()
    (repo.wurzel / ort).unlink()
    assert befehl(repo) == 0
    assert "Bild bilder/leuchte.png nicht lesbar" in pdf_text(dokument(repo))


# [utest~test_umgestellte_kennung_im_vergleich~1->req~VGL-0006~1]
def test_umgestellte_kennung_im_vergleich(repo, capsys):
    repo.schreibe(SPEC, spec_md(saf().replace("req~SAF-0001~1", "req~alarm~1"), MESSEN, ANZEIGE))
    repo.commit()
    repo.schreibe(SPEC, spec_md(saf(), MESSEN, ANZEIGE))
    assert arten(lies(repo)) == [("Alarm", ENTFALLEN), ("Alarm", NEU), ("Messen", UNVERAENDERT), ("Anzeige", UNVERAENDERT)]
    repo.schreibe("nachweis.toml", TOML + '\n[historie]\numstellungen = ["umstellung.csv"]\n')
    repo.schreibe("umstellung.csv", "alt;neu\nreq~alarm;req~SAF-0001\n")
    v = lies(repo)
    assert arten(v) == [("Alarm", GEAENDERT), ("Messen", UNVERAENDERT), ("Anzeige", UNVERAENDERT)]
    assert lesbar(eintrag(v).kennung) == "[-alarm-] {+SAF-0001+} Rev. 1"


# [utest~test_zuordnung_ohne_eindeutige_kennung~1->req~VGL-0006~1]
def test_zuordnung_ohne_eindeutige_kennung(repo, capsys):
    """Keine Anforderung verschwindet, auch wenn die Prüfung sie beanstandet: ohne Kennung, mit zweien oder doppelt."""
    ohne = saf().replace("`req~SAF-0001~1`\n", "")
    repo.schreibe(SPEC, spec_md(ohne, MESSEN, ANZEIGE, ANZEIGE.replace("Anzeige", "Zweite")))
    v = lies(repo)
    assert arten(v) == [("Alarm", GEAENDERT), ("Messen", UNVERAENDERT), ("Anzeige", UNVERAENDERT), ("Zweite", NEU)]
    assert lesbar(eintrag(v).kennung) == "[-SAF-0001-] {+ohne Kennung+} [-Rev. 1-]"
    repo.commit()
    repo.schreibe(SPEC, spec_md(ohne.replace("28 °C", "30 °C"), MESSEN.replace("`\n", "` `req~FNC-0002~1`\n", 1), ANZEIGE))
    v = lies(repo)
    assert arten(v) == [("Alarm", GEAENDERT), ("Messen", GEAENDERT), ("Anzeige", UNVERAENDERT), ("Zweite", ENTFALLEN)]
    assert vergleich.kurzname(eintrag(v, "Messen").jetzt) == "FNC-0001, FNC-0002" and eintrag(v, "Messen").revisionen == "Rev. 1"
    assert befehl(repo) == 0
    assert "geändert   ohne Kennung  Alarm" in capsys.readouterr().out
    assert "ohne Kennung" in pdf_text(dokument(repo))


# [utest~test_alte_schreibweise~1->req~VGL-0006~1]
def test_alte_schreibweise():
    """Ohne Zeile Verbindlichkeit gilt MUST; so ist die Umstellung auf das Feldformat keine Änderung der Stufe."""
    alt = "### Requirement: Alarm\n`req~SAF-0001~1`\n\nDas Gerät SHALL warnen.\n\nNeeds: impl\n"
    neu = "### Requirement: Alarm\n`req~SAF-0001~1`\n\nVerbindlichkeit: MUST\n\nDas Gerät SHALL warnen.\n\nNeeds: impl\n"
    a, b = (kennungen.lies_anforderungen(spec_md(x), Path(SPEC))[0] for x in (alt, neu))
    assert vergleich.vergleiche_anforderung(a, b).art == UNVERAENDERT


# [utest~test_teil_unter_seiner_oberanforderung~1->req~VGL-0006~1]
def test_teil_unter_seiner_oberanforderung(repo):
    repo.schreibe(SPEC, spec_md(MESSEN, ANZEIGE, saf(2, WARMER, teil_von="req~FNC-0001~1")))
    assert befehl(repo) == 0
    text = pdf_text(dokument(repo))
    assert text.index("FNC-0001 Rev. 1 Messen") < text.index("SAF-0001 Rev. 1 Rev. 2 Alarm") < text.index("USE-0001 Rev. 1")


# ---------------------------------------------------------------- VGL-0007: Begriffe


def mit_glossar(r: GitRepo, *zeilen: str) -> None:
    r.schreibe("nachweis.toml", TOML + '\n[glossar]\ndatei = "docs/glossar.md"\n')
    r.schreibe("docs/glossar.md", GLOSSAR + "".join(z + "\n" for z in zeilen))


# [utest~test_geaenderte_bedeutung~1->req~VGL-0007~1]
def test_geaenderte_bedeutung(repo, capsys):
    mit_glossar(repo, "| Alarm | Die Leuchte ist rot. | Warnung | |", "| Ruhe | Es passiert nichts. | | |", "| Ton | Ein Pfeifen. | | |")
    repo.commit()
    mit_glossar(repo, "| Alarm | Die Leuchte blinkt rot. | Warnung | SAF-0001 |", "| Ruhe | Es passiert nichts. | | SAF-0001 |", "| Zeit | Uhrzeit. | | |")
    v = lies(repo)
    assert [(b.name, b.art) for b in v.begriffe] == [("Alarm", GEAENDERT), ("Ruhe", UNVERAENDERT), ("Ton", ENTFALLEN), ("Zeit", NEU)]
    assert lesbar(v.begriffe[0].bedeutung) == "Die Leuchte [-ist-] {+blinkt+} rot."
    assert befehl(repo) == 0
    text = pdf_text(dokument(repo))
    assert "Begriffe: 1 neu, 1 geändert, 1 entfallen, 1 unverändert." in text
    assert "Alarm geändert Die Leuchte ist blinkt rot. Warnung" in text and "Es passiert nichts." in text
    aus = capsys.readouterr().out
    assert "Anforderungen: 0 neu, 0 geändert, 0 entfallen, 3 unverändert\nBegriffe: 1 neu, 1 geändert, 1 entfallen, 1 unverändert\n" in aus
    assert "  geändert   Alarm\n  entfallen  Ton\n  neu        Zeit\n" in aus
    assert befehl(repo, "--nur-geaenderte") == 0
    text = pdf_text(dokument(repo))
    assert "Es passiert nichts." not in text
    assert "3 unveränderte Anforderungen und 1 unveränderter Begriff sind nicht aufgeführt." in text


# [utest~test_ohne_glossar_kein_abschnitt~1->req~VGL-0007~1]
def test_ohne_glossar_kein_abschnitt(repo, capsys):
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), MESSEN, ANZEIGE))
    assert befehl(repo) == 0
    assert "Begriffe" not in pdf_text(dokument(repo)) and "Begriffe:" not in capsys.readouterr().out


# [utest~test_unlesbares_glossar~1->req~VGL-0007~1]
def test_unlesbares_glossar(repo, capsys):
    mit_glossar(repo, "| Alarm | Die Leuchte ist rot. | | |")
    repo.commit()
    repo.schreibe("docs/glossar.md", "Keine Tabelle.\n")
    assert befehl(repo) == 0
    aus = capsys.readouterr().out
    assert "Hinweis: Das Glossar des Arbeitsstands ist nicht lesbar, seine Begriffe fehlen im Vergleich: " in aus
    assert "  entfallen  Alarm\n" in aus


# ---------------------------------------------------------------- VGL-0008: Ausgabe


# [utest~test_ausgabe_des_befehls~1->req~VGL-0008~1]
def test_ausgabe_des_befehls(repo, capsys):
    commit = repo.git("rev-parse", "--short=12", "HEAD").strip()
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), MESSEN))
    assert befehl(repo, "baseline/1.0") == 0
    zeilen = capsys.readouterr().out.splitlines()
    assert zeilen[:2] == ["Vergleich zweier Stände", f"  bisher: baseline/1.0 · Commit {commit} · 01.12.2026, 10:00 Uhr"]
    assert re.fullmatch(rf"  neu:    Arbeitsstand, nicht eingecheckt · beruht auf Commit {commit} · \d\d\.\d\d\.\d{{4}}, \d\d:\d\d Uhr", zeilen[2])
    assert zeilen[3:] == [
        "Anforderungen: 0 neu, 1 geändert, 1 entfallen, 1 unverändert",
        "  geändert   SAF-0001  Rev. 1 → Rev. 2  Alarm",
        "  entfallen  USE-0001  Rev. 1  Anzeige",
        "",
        str(dokument(repo)),
    ]


def test_ausgabe_nennt_fehlendes_logo(repo, capsys):
    repo.schreibe("nachweis.toml", TOML.replace("[projekt]\n", '[projekt]\nlogo_auftraggeber = "fehlt.png"\n'))
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), MESSEN, ANZEIGE))
    assert befehl(repo) == 0
    assert "  Hinweis: „logo_auftraggeber“: Logo „fehlt.png“ nicht gefunden – die Dokumente entstehen ohne diese Angabe\n" in capsys.readouterr().out


# [utest~test_anderer_ausgabeordner~1->req~VGL-0008~1]
def test_anderer_ausgabeordner(repo, tmp_path, capsys):
    repo.schreibe(SPEC, spec_md(saf(2, WARMER), MESSEN, ANZEIGE))
    assert befehl(repo, "--ausgabe", str(tmp_path / "woanders")) == 0
    assert (tmp_path / "woanders/vergleich.pdf").is_file() and not dokument(repo).exists()
    assert str(tmp_path / "woanders" / "vergleich.pdf") in capsys.readouterr().out
