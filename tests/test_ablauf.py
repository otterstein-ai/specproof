import json
import os
import subprocess
import sys
from pathlib import Path

from hilfen import GitRepo
from nachweis import ablauf, oft
from nachweis.__main__ import main


def schritt(name: str, code: int, protokoll: list[str]) -> ablauf.Schritt:
    def ausfuehren() -> int:
        protokoll.append(name)
        return code

    return ablauf.Schritt(name, ausfuehren)


# [utest~test_alles_gruen_ergibt_0~1->req~EIN-0002~2]
def test_alles_gruen_ergibt_0():
    gelaufen: list[str] = []
    assert ablauf.fuehre_aus([schritt("a", 0, gelaufen), schritt("b", 0, gelaufen)]) == 0
    assert gelaufen == ["a", "b"]


# [utest~test_alle_schritte_laufen_auch_nach_fehlschlag~1->req~EIN-0002~2]
def test_alle_schritte_laufen_auch_nach_fehlschlag(capsys):
    gelaufen: list[str] = []
    code = ablauf.fuehre_aus(
        [schritt("OpenSpec", 0, gelaufen), schritt("Prüfung", 1, gelaufen), schritt("Abnahme", 0, gelaufen)]
    )
    assert code == 1 and gelaufen == ["OpenSpec", "Prüfung", "Abnahme"]
    assert "Prüfung: fehlgeschlagen (Rückgabewert 1)" in capsys.readouterr().out


# [utest~test_ausnahme_wird_rueckgabewert_2~1->req~EIN-0002~2]
def test_ausnahme_wird_rueckgabewert_2():
    gelaufen: list[str] = []

    def kaputt() -> int:
        raise oft.OftFehler("kein Ergebnis")

    code = ablauf.fuehre_aus([ablauf.Schritt("Prüfung", kaputt), schritt("Abnahme", 0, gelaufen)], (oft.OftFehler,))
    assert code == 2 and gelaufen == ["Abnahme"]


# [utest~test_openspec_mit_fester_version_ohne_nutzungsdaten~1->req~EIN-0002~2]
def test_openspec_mit_fester_version_ohne_nutzungsdaten(tmp_path):
    aufrufe = []

    def lauf(befehl, cwd, env, **_):
        aufrufe.append((befehl, cwd, env))
        return subprocess.CompletedProcess(befehl, 0, '{"items": []}', "")

    assert ablauf.validiere_openspec(tmp_path, lauf, lambda name: "/usr/bin/npx") == 0
    ((befehl, cwd, env),) = aufrufe
    assert befehl[:3] == ["/usr/bin/npx", "--yes", f"@fission-ai/openspec@{ablauf.OPENSPEC_VERSION}"]
    assert "--strict" in befehl and "--json" in befehl and cwd == tmp_path
    assert env["DO_NOT_TRACK"] == "1" and env["OPENSPEC_TELEMETRY"] == "0"


def test_ohne_npx_meldung_mit_abhilfe(tmp_path, capsys):
    assert ablauf.validiere_openspec(tmp_path, finde=lambda name: None) == 2
    assert "setup-node" in capsys.readouterr().out


def git_mit(ausgabe: str, code: int = 0):
    return lambda args: subprocess.CompletedProcess(["git", *args], code, ausgabe, "")


# [utest~test_flacher_klon_wird_erkannt~1->req~EIN-0003~1]
def test_flacher_klon_wird_erkannt():
    meldung = ablauf.pruefe_klon(git_mit("true\n"))
    assert meldung is not None and "fetch-depth: 0" in meldung


# [utest~test_voller_klon_und_ordner_ohne_git~1->req~EIN-0003~1]
def test_voller_klon_und_ordner_ohne_git():
    assert ablauf.pruefe_klon(git_mit("false\n")) is None
    assert ablauf.pruefe_klon(git_mit("", 128)) is None


def test_ci_bricht_bei_flachem_klon_vor_der_pruefung_ab(git_repo, tmp_path, capsys):
    git_repo.schreibe("a.txt", "1")
    git_repo.commit()
    git_repo.schreibe("a.txt", "2")
    git_repo.commit()
    flach = GitRepo.__new__(GitRepo)  # ohne git init: der Klon legt das Repository an
    flach.wurzel = tmp_path / "flach"
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", git_repo.wurzel.as_uri(), str(flach.wurzel)], check=True, capture_output=True
    )

    assert main(["ci", "--wurzel", str(flach.wurzel)]) == 2
    assert "fetch-depth: 0" in capsys.readouterr().err
    assert not (flach.wurzel / "ausgabe").exists()


def test_version_auf_der_kommandozeile(capsys):
    from nachweis import __version__

    try:
        main(["--version"])
    except SystemExit as ende:
        assert ende.code == 0
    assert capsys.readouterr().out.strip() == f"nachweis {__version__}"


def test_kommandozeile_kennt_ci_und_init():
    hilfe = subprocess.run(
        [sys.executable, "-m", "nachweis", "--help"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")},
    )
    assert "ci" in hilfe.stdout and "init" in hilfe.stdout


CACHE = Path(__file__).resolve().parents[1] / ".cache"


def projekt_ohne_software(git_repo, urteil: str | None = "bestanden"):
    from hilfen import messprotokoll
    from nachweis import grundausstattung

    grundausstattung.lege_an(git_repo.wurzel, ohne_code=True)
    if urteil is not None:
        git_repo.schreibe("nachweis/nachweise/mp-01.toml", messprotokoll("req~FNC-0001~1", urteil))
    git_repo.commit("Projekt ohne Software")
    return git_repo.wurzel


# [utest~test_ci_alles_in_ordnung_schreibt_die_dokumente~1->req~EIN-0002~2]
def test_ci_alles_in_ordnung_schreibt_die_dokumente(git_repo, monkeypatch):
    monkeypatch.setenv("NACHWEIS_CACHE", str(CACHE))
    monkeypatch.setattr(ablauf, "validiere_openspec", lambda wurzel: 0)
    wurzel = projekt_ohne_software(git_repo)

    assert main(["ci", "--wurzel", str(wurzel)]) == 0
    for name in (
        "abnahmeprotokoll.pdf", "nachweismatrix.pdf", "nachweismatrix.csv", "pruefzeugnis.pdf", "pruefzeugnis.json",
    ):
        assert (wurzel / "ausgabe" / name).is_file(), name
    assert not list((wurzel / "ausgabe").glob("*.html"))


# [utest~test_ci_schreibt_die_dokumente_auch_bei_luecke~1->req~EIN-0002~2]
def test_ci_schreibt_die_dokumente_auch_bei_luecke(git_repo, monkeypatch, capsys):
    monkeypatch.setenv("NACHWEIS_CACHE", str(CACHE))
    monkeypatch.setattr(ablauf, "validiere_openspec", lambda wurzel: 0)
    wurzel = projekt_ohne_software(git_repo, urteil=None)  # kein Messprotokoll: Lücke

    assert main(["ci", "--wurzel", str(wurzel)]) == 1
    for name in ("abnahmeprotokoll.pdf", "pruefzeugnis.pdf", "pruefzeugnis.json"):
        assert (wurzel / "ausgabe" / name).is_file(), name
    ausgabe = capsys.readouterr().out
    assert "Nachweiskette prüfen: fehlgeschlagen" in ausgabe
    assert "Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis: fehlgeschlagen" in ausgabe


# [utest~test_init_nennt_angelegt_und_vorhanden~1->req~EIN-0005~5]
def test_init_nennt_angelegt_und_vorhanden(tmp_path, capsys):
    assert main(["init", "--wurzel", str(tmp_path)]) == 0
    erste = capsys.readouterr().out
    assert "angelegt:               nachweis.toml" in erste and "vorhanden" not in erste
    assert main(["init", "--wurzel", str(tmp_path)]) == 0
    zweite = capsys.readouterr().out
    assert "vorhanden, unverändert: nachweis.toml" in zweite and "angelegt:" not in zweite
    # Der erste Aufruf hat alles angelegt: kein Hinweis zu Regeln oder .gitignore.
    assert "rules:" not in zweite and ".gitignore gibt es schon" not in zweite

    # Gegenprobe: fehlt in .gitignore eine Zeile, nennt der nächste Aufruf genau sie.
    (tmp_path / ".gitignore").write_text("ausgabe/\n", encoding="utf-8")
    assert main(["init", "--wurzel", str(tmp_path)]) == 0
    dritte = capsys.readouterr().out
    assert ".gitignore gibt es schon und bleibt unverändert. Bitte `.cache/` aufnehmen" in dritte
    assert "rules:" not in dritte


# [utest~test_pruefen_nennt_veraltete_anweisungen~1->req~EIN-0011~2]
def test_pruefen_nennt_veraltete_anweisungen(git_repo, monkeypatch, capsys):
    monkeypatch.setenv("NACHWEIS_CACHE", str(CACHE))
    wurzel = projekt_ohne_software(git_repo)
    assert main(["pruefen", "--wurzel", str(wurzel)]) == 0
    assert "Hinweis:" not in capsys.readouterr().out

    skill = wurzel / ".agents/skills/nachweis/SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8").replace('version: "', 'version: "0.'), encoding="utf-8")

    assert main(["pruefen", "--wurzel", str(wurzel)]) == 0
    ausgabe = capsys.readouterr().out
    assert "Hinweis: Die Anweisungen für KI-Assistenten stammen von einer älteren Version" in ausgabe
    assert "`python -m nachweis init` aktualisiert sie" in ausgabe


# [utest~test_pruefen_nennt_anweisungen_mit_anderen_pfaden~1->req~EIN-0011~2]
def test_pruefen_nennt_anweisungen_mit_anderen_pfaden(git_repo, monkeypatch, capsys):
    monkeypatch.setenv("NACHWEIS_CACHE", str(CACHE))
    wurzel = projekt_ohne_software(git_repo)
    toml = wurzel / "nachweis.toml"
    toml.write_text(
        toml.read_text(encoding="utf-8").replace('freigaben = "nachweis/freigaben"', 'freigaben = "unterschriften"'),
        encoding="utf-8",
    )
    assert main(["pruefen", "--wurzel", str(wurzel)]) == 0  # derselbe Rückgabewert wie ohne die Abweichung
    ausgabe = capsys.readouterr().out
    assert "Hinweis: Die Anweisungen für KI-Assistenten nennen andere Pfade als nachweis.toml" in ausgabe
    assert "`python -m nachweis init` erneuert sie" in ausgabe


# ---------------------------------------------------------------- OpenSpec und Stufen (1.1.0)

AUFZEICHNUNG = (Path(__file__).parent / "daten" / "openspec-2.3.0-stufen.json").read_text(encoding="utf-8")
SZENARIO = "#### Scenario: S\n- **WHEN** a\n- **THEN** b\n"


def os_block(titel: str, stufe: str | None, aussage: str = "Aussage.") -> str:
    feld = f"Verbindlichkeit: {stufe}\n\n" if stufe else ""
    return f"### Requirement: {titel}\n`req~{titel.lower()}~1`\n\n{feld}{aussage}\n\nNeeds: impl\n\n{SZENARIO}"


def openspec_projekt(wurzel: Path, stufe_spec: str | None = "SHOULD", stufe_change: str | None = "MAY") -> Path:
    """Projekt passend zur Aufzeichnung: Spezifikation „x“ mit „Messwertspeicher“, Vorschlag „wunsch2“ mit „Fahrenheit“."""
    spec = wurzel / "openspec/specs/x/spec.md"
    spec.parent.mkdir(parents=True)
    spec.write_text(
        "# x Specification\n\n## Purpose\nZweck.\n\n## Requirements\n\n"
        + os_block("Messwert", "MUST", "Das Gerät SHALL messen.")
        + "\n"
        + os_block("Messwertspeicher", stufe_spec),
        encoding="utf-8",
    )
    delta = wurzel / "openspec/changes/wunsch2/specs/x/spec.md"
    delta.parent.mkdir(parents=True)
    delta.write_text("## ADDED Requirements\n\n" + os_block("Fahrenheit", stufe_change), encoding="utf-8")
    return wurzel


def openspec_lauf(ausgabe: str, code: int = 1):
    def lauf(befehl, **_):
        return subprocess.CompletedProcess(befehl, code, ausgabe, "")

    return lauf


def validiere(wurzel: Path, ausgabe: str = AUFZEICHNUNG, code: int = 1) -> int:
    return ablauf.validiere_openspec(wurzel, openspec_lauf(ausgabe, code), lambda name: "npx")


# [utest~test_sollte_und_darf_bestehen_die_validierung~1->req~EIN-0008~2]
def test_sollte_und_darf_bestehen_die_validierung(tmp_path, capsys):
    assert validiere(openspec_projekt(tmp_path)) == 0
    ausgabe = capsys.readouterr().out
    assert "Übergangen: 2" in ausgabe and "In Ordnung." in ausgabe


# [utest~test_ohne_stufe_und_ohne_schluesselwort_scheitert~1->req~EIN-0008~2]
def test_ohne_stufe_und_ohne_schluesselwort_scheitert(tmp_path, capsys):
    assert validiere(openspec_projekt(tmp_path, stufe_spec=None)) == 1
    ausgabe = capsys.readouterr().out
    assert "[spec x]" in ausgabe and 'Requirement "Messwertspeicher" should contain SHALL or MUST' in ausgabe


# [utest~test_validierung_wertet_should_not_wie_should~1->req~KET-0013~1]
def test_validierung_wertet_should_not_wie_should(tmp_path, capsys):
    assert validiere(openspec_projekt(tmp_path, stufe_spec="SHOULD NOT")) == 0
    assert "Übergangen: 2 Warnung(en) „SHALL or MUST“ zu Anforderungen der Stufen SHOULD und MAY." in capsys.readouterr().out


def test_stufe_must_ohne_schluesselwort_scheitert(tmp_path):
    assert validiere(openspec_projekt(tmp_path, stufe_spec="MUST")) == 1


# [utest~test_anderer_befund_laesst_die_validierung_scheitern~1->req~EIN-0008~2]
def test_anderer_befund_laesst_die_validierung_scheitern(tmp_path, capsys):
    daten = json.loads(AUFZEICHNUNG)
    daten["items"][1]["issues"].append(
        {"level": "WARNING", "path": "purpose", "message": "Purpose section is too brief (less than 50 characters)"}
    )
    assert validiere(openspec_projekt(tmp_path), json.dumps(daten)) == 1
    assert "Purpose section is too brief" in capsys.readouterr().out


# [utest~test_darf_im_aenderungsvorschlag_wird_uebergangen~1->req~EIN-0008~2]
def test_darf_im_aenderungsvorschlag_wird_uebergangen(tmp_path):
    daten = json.loads(AUFZEICHNUNG)
    daten["items"] = daten["items"][:1]
    assert validiere(openspec_projekt(tmp_path / "a", stufe_spec=None), json.dumps(daten)) == 0
    assert validiere(openspec_projekt(tmp_path / "b", stufe_change=None), json.dumps(daten)) == 1


def test_fehler_wird_nie_uebergangen(tmp_path):
    daten = json.loads(AUFZEICHNUNG)
    daten["items"][1]["issues"][0]["level"] = "ERROR"
    assert validiere(openspec_projekt(tmp_path), json.dumps(daten)) == 1


def test_ausgabe_ohne_json_behaelt_den_rueckgabewert(tmp_path, capsys):
    assert validiere(tmp_path, "No items found to validate.", 1) == 1
    assert "No items found" in capsys.readouterr().out
    assert validiere(tmp_path, "", 0) == 0


def test_validiere_auf_der_kommandozeile(tmp_path, monkeypatch):
    gesehen = []
    monkeypatch.setattr(ablauf, "validiere_openspec", lambda wurzel: gesehen.append(wurzel) or 0)
    assert main(["validiere", "--wurzel", str(tmp_path)]) == 0 and gesehen == [tmp_path.resolve()]
