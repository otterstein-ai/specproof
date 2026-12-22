"""Prüfzeugnis am Release: die Entscheidung ``anhang.entscheide`` und ``python -m nachweis ci --release-anhang``."""

import json
from pathlib import Path

from hilfen import pdf_seiten
from nachweis import __main__, ablauf, anhang, freigaben, generator, matrix, stand
from nachweis.__main__ import main
from nachweis.satz import zeitpunkt
from nachweis.stand import Stand
from test_ablauf import CACHE, projekt_ohne_software

GUELTIG = [freigaben.Baseline("baseline/1.0", "abc123def456")]
SAUBER = Stand("baseline/1.0", "abc123def456", "2026-12-14T10:00:00+01:00", False)
OFFEN = matrix.Zeile("req~messung", "2", "Messung", ("Messung",), (), matrix.NICHT_ERFUELLT)


# [utest~test_anhang_bei_abnahmefaehigem_stand~1->req~EIN-0014~4]
def test_anhang_bei_abnahmefaehigem_stand(tmp_path):
    entscheidung = anhang.entscheide([], generator.vorbehalte(SAUBER, GUELTIG), [])
    assert entscheidung == anhang.Entscheidung(True, ())
    datei = anhang.schreibe(entscheidung, tmp_path / "liste.txt", [tmp_path / "pruefzeugnis.pdf", tmp_path / "x.json"])
    assert datei.read_text(encoding="utf-8").splitlines() == [
        (tmp_path / "pruefzeugnis.pdf").as_posix(), (tmp_path / "x.json").as_posix()
    ]


# [utest~test_kein_anhang_ohne_baseline~1->req~EIN-0014~4]
def test_kein_anhang_ohne_baseline(tmp_path):
    ohne = Stand(stand.KEINE_BASELINE, "abc123def456", "t", False)
    entscheidung = anhang.entscheide([], generator.vorbehalte(ohne, []), [])
    assert not entscheidung.anhaengen
    assert entscheidung.gruende == ("Es gibt keine Baseline: Der Anforderungsstand ist nicht vom Auftraggeber freigegeben.",)
    datei = anhang.schreibe(entscheidung, tmp_path / "liste.txt", [tmp_path / "pruefzeugnis.pdf"])
    assert datei.read_bytes() == b""

    # Baseline ohne gültigen Freigabedatensatz
    entscheidung = anhang.entscheide([], generator.vorbehalte(SAUBER, []), [])
    assert entscheidung.gruende == ("Die Baseline baseline/1.0 hat keinen gültigen Freigabedatensatz.",)


# [utest~test_kein_anhang_bei_geaenderten_dateien~1->req~EIN-0014~4]
def test_kein_anhang_bei_geaenderten_dateien():
    geaendert = Stand("baseline/1.0", "abc123def456", "t", True, ("nachweise/neu.toml", "src/a.py"))
    entscheidung = anhang.entscheide([], generator.vorbehalte(geaendert, GUELTIG), [])
    (grund,) = entscheidung.gruende
    assert not entscheidung.anhaengen and "nachweise/neu.toml, src/a.py" in grund


# [utest~test_kein_anhang_bei_offener_anforderung~1->req~EIN-0014~4]
def test_kein_anhang_bei_offener_anforderung():
    entscheidung = anhang.entscheide([], [], [OFFEN])
    assert entscheidung == anhang.Entscheidung(False, ("1 Anforderung(en) offen: req~messung~2",))


# [utest~test_kein_anhang_bei_nicht_aufgegriffener_kennung~1->req~EIN-0014~4]
def test_kein_anhang_bei_nicht_aufgegriffener_kennung():
    from nachweis import kundendokument

    lh002 = kundendokument.Zuordnung(kundendokument.Eintrag("LH-002", "Temperaturalarm"), (), kundendokument.NICHT_AUFGEGRIFFEN)
    entscheidung = anhang.entscheide([], generator.vorbehalte(SAUBER, GUELTIG), [], [lh002])
    assert entscheidung == anhang.Entscheidung(False, ("1 Kennung(en) des Kundendokuments nicht aufgegriffen: LH-002",))
    # Mit offener Anforderung: beide Gründe.
    assert len(anhang.entscheide([], [], [OFFEN], [lh002]).gruende) == 2


# [utest~test_kein_anhang_nach_fehlgeschlagenem_schritt~1->req~EIN-0014~4]
def test_kein_anhang_nach_fehlgeschlagenem_schritt():
    entscheidung = anhang.entscheide(["OpenSpec validieren", "Nachweiskette prüfen"], [], [])
    assert entscheidung.gruende == (
        "Schritt fehlgeschlagen: OpenSpec validieren", "Schritt fehlgeschlagen: Nachweiskette prüfen"
    )


def test_mehrere_gruende_alle_genannt():
    ohne = Stand(stand.KEINE_BASELINE, "abc123def456", "t", True, ("a.txt",))
    entscheidung = anhang.entscheide(["Nachweiskette prüfen"], generator.vorbehalte(ohne, []), [OFFEN, OFFEN])
    assert len(entscheidung.gruende) == 4 and entscheidung.gruende[-1].startswith("2 Anforderung(en) offen:")


# ---------------------------------------------------------------- über die Kommandozeile


def freigegebenes_projekt(git_repo) -> Path:
    """Projekt ohne Software mit Baseline baseline/1.0, Freigabedatensatz und Dokument – abnahmefähig."""
    wurzel = projekt_ohne_software(git_repo)
    freigegeben = git_repo.git("rev-parse", "--short=12", "HEAD").strip()
    git_repo.schreibe("nachweis/freigaben/baseline-1.0-unterschrieben.pdf", "Platzhalter für das unterschriebene Dokument\n")
    git_repo.schreibe(
        "nachweis/freigaben/baseline-1.0.toml",
        f'baseline = "baseline/1.0"\ncommit = "{freigegeben}"\ndatum = 2026-12-14\n'
        'freigegeben_von = "M. Muster"\ndokument = "baseline-1.0-unterschrieben.pdf"\n',
    )
    git_repo.commit("Freigabe baseline/1.0")
    git_repo.git("tag", "-a", "baseline/1.0", "-m", "Freigabe", freigegeben)
    return wurzel


# [utest~test_ci_haengt_bei_abnahmefaehigem_stand_an~1->req~EIN-0014~4]
def test_ci_haengt_bei_abnahmefaehigem_stand_an(git_repo, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("NACHWEIS_CACHE", str(CACHE))
    monkeypatch.setattr(ablauf, "validiere_openspec", lambda wurzel: 0)
    wurzel = freigegebenes_projekt(git_repo)
    liste = tmp_path / "anhang.txt"

    assert main(["ci", "--wurzel", str(wurzel), "--release-anhang", str(liste)]) == 0
    zeilen = liste.read_text(encoding="utf-8").splitlines()
    assert [Path(z).name for z in zeilen] == [
        "pruefzeugnis.pdf", "pruefzeugnis.json", "abnahmeprotokoll.pdf", "nachweismatrix.pdf", "nachweismatrix.csv"
    ]
    assert all(Path(z).is_file() for z in zeilen)
    assert "Release-Anhang: pruefzeugnis.pdf, pruefzeugnis.json, abnahmeprotokoll.pdf, nachweismatrix.pdf, " \
        "nachweismatrix.csv" in capsys.readouterr().out


# [utest~test_alle_dokumente_am_release_nennen_commit_und_tag~1->req~EIN-0014~4]
def test_alle_dokumente_am_release_nennen_commit_und_tag(git_repo, tmp_path, monkeypatch):
    monkeypatch.setenv("NACHWEIS_CACHE", str(CACHE))
    monkeypatch.setattr(ablauf, "validiere_openspec", lambda wurzel: 0)
    wurzel = freigegebenes_projekt(git_repo)
    git_repo.tag("v1.0.0")
    commit = git_repo.git("rev-parse", "--short=12", "HEAD").strip()
    liste = tmp_path / "anhang.txt"

    assert main(["ci", "--wurzel", str(wurzel), "--release-anhang", str(liste)]) == 0
    dateien = {Path(z).name: Path(z) for z in liste.read_text(encoding="utf-8").splitlines()}
    bericht = json.loads(dateien["pruefzeugnis.json"].read_text(encoding="utf-8"))
    assert bericht["stand"]["commit"] == commit and bericht["stand"]["tags"] == ["v1.0.0"]
    am, _ = zeitpunkt(bericht["stand"]["zeitpunkt"])
    for name in ("pruefzeugnis.pdf", "abnahmeprotokoll.pdf", "nachweismatrix.pdf"):
        seiten = pdf_seiten(dateien[name])
        assert f"v1.0.0 Commit {commit}" in seiten[0] and am in seiten[0], name
        assert all(f"v1.0.0 · Commit {commit}" in s for s in seiten), name


def test_anhang_nennt_genau_die_dokumente_der_abnahme():
    from nachweis import pdf, pruefzeugnis

    assert anhang.DATEIEN[:2] == (pdf.DATEI, pruefzeugnis.DATEI)


# [utest~test_ci_ohne_baseline_haengt_nichts_an_und_endet_mit_0~1->req~EIN-0014~4]
def test_ci_ohne_baseline_haengt_nichts_an_und_endet_mit_0(git_repo, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("NACHWEIS_CACHE", str(CACHE))
    monkeypatch.setattr(ablauf, "validiere_openspec", lambda wurzel: 0)
    wurzel = projekt_ohne_software(git_repo)
    liste = tmp_path / "anhang.txt"

    assert main(["ci", "--wurzel", str(wurzel), "--release-anhang", str(liste)]) == 0
    assert liste.read_bytes() == b""
    ausgabe = capsys.readouterr().out
    assert "Kein Release-Anhang:\n  - Es gibt keine Baseline" in ausgabe
    assert (wurzel / "ausgabe" / "pruefzeugnis.pdf").is_file()  # erzeugt wird es trotzdem


# [utest~test_ci_nennt_offene_anforderung_statt_des_schritts~1->req~EIN-0014~4]
def test_ci_nennt_offene_anforderung_statt_des_schritts(git_repo, tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("NACHWEIS_CACHE", str(CACHE))
    monkeypatch.setattr(ablauf, "validiere_openspec", lambda wurzel: 0)
    wurzel = projekt_ohne_software(git_repo, urteil=None)  # kein Messprotokoll: Lücke und offene Anforderung
    liste = tmp_path / "anhang.txt"

    assert main(["ci", "--wurzel", str(wurzel), "--release-anhang", str(liste)]) == 1
    assert liste.read_bytes() == b""
    ausgabe = capsys.readouterr().out
    gruende = ausgabe.split("Kein Release-Anhang:\n", 1)[1]
    assert "  - Schritt fehlgeschlagen: Nachweiskette prüfen" in gruende
    assert "  - 1 Anforderung(en) offen: req~FNC-0001~1" in gruende
    assert f"Schritt fehlgeschlagen: {__main__.ABNAHME_SCHRITT}" not in gruende


def test_ausnahme_im_abnahmeschritt_nennt_den_schritt(tmp_path, capsys):
    ergebnisse = [("OpenSpec validieren", 0), ("Nachweiskette prüfen", 0), (__main__.ABNAHME_SCHRITT, 2)]
    __main__._release_anhang(tmp_path / "anhang.txt", tmp_path, ergebnisse, {})
    assert (tmp_path / "anhang.txt").read_bytes() == b""
    assert f"  - Schritt fehlgeschlagen: {__main__.ABNAHME_SCHRITT}" in capsys.readouterr().out


def test_ci_ohne_option_schreibt_keine_liste(git_repo, monkeypatch, capsys):
    monkeypatch.setenv("NACHWEIS_CACHE", str(CACHE))
    monkeypatch.setattr(ablauf, "validiere_openspec", lambda wurzel: 0)
    wurzel = projekt_ohne_software(git_repo)
    assert main(["ci", "--wurzel", str(wurzel)]) == 0
    assert "Release-Anhang" not in capsys.readouterr().out
