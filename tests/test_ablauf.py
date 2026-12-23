import io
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


# [utest~test_ausgabe_des_ablaufs_im_wortlaut~1->req~EIN-0002~2]
def test_ausgabe_des_ablaufs_im_wortlaut(monkeypatch):
    """Die Überschrift ist geschrieben, bevor der Schritt läuft: Seine Programme schreiben am Puffer vorbei."""
    class Ausgabe(io.StringIO):
        geschrieben = ""

        def flush(self) -> None:
            self.geschrieben = self.getvalue()

    ausgabe = Ausgabe()
    monkeypatch.setattr(sys, "stdout", ausgabe)
    vor_dem_schritt: list[str] = []

    def kaputt() -> int:
        vor_dem_schritt.append(ausgabe.geschrieben)
        raise oft.OftFehler("kein Ergebnis")

    ergebnisse: list[tuple[str, int]] = []
    assert ablauf.fuehre_aus([ablauf.Schritt("Prüfung", kaputt), schritt("Abnahme", 0, [])], (oft.OftFehler,), ergebnisse) == 2
    assert vor_dem_schritt == ["\n== Prüfung ==\n"] and ergebnisse == [("Prüfung", 2), ("Abnahme", 0)]
    assert ausgabe.getvalue() == (
        "\n== Prüfung ==\nFehler: kein Ergebnis\n\n== Abnahme ==\n\n== Zusammenfassung ==\n"
        "  Prüfung: fehlgeschlagen (Rückgabewert 2)\n  Abnahme: in Ordnung\n"
    )
    assert ablauf.fuehre_aus([]) == 0


# [utest~test_openspec_mit_fester_version_ohne_nutzungsdaten~1->req~EIN-0002~2]
def test_openspec_mit_fester_version_ohne_nutzungsdaten(tmp_path):
    aufrufe = []

    def lauf(befehl, cwd, env, **weitere):
        aufrufe.append((befehl, cwd, env, weitere))
        return subprocess.CompletedProcess(befehl, 0, '{"items": []}', "")

    assert ablauf.validiere_openspec(tmp_path, lauf, {"npx": "/usr/bin/npx"}.get) == 0
    ((befehl, cwd, env, weitere),) = aufrufe
    assert befehl == [
        "/usr/bin/npx", "--yes", f"@fission-ai/openspec@{ablauf.OPENSPEC_VERSION}", "validate", "--all", "--strict", "--json",
        "--no-interactive",
    ]
    assert cwd == tmp_path and weitere == {"capture_output": True, "text": True, "encoding": "utf-8"}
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


# [utest~test_ausgabe_der_validierung_im_wortlaut~1->req~EIN-0008~2]
def test_ausgabe_der_validierung_im_wortlaut(tmp_path, capsys):
    """Übergangenes und Echtes gemischt: Nach der übergangenen Warnung wird weiter gelesen, INFO zählt nicht."""
    shall = 'Requirement "Messwertspeicher" should contain SHALL or MUST'
    eintraege = [
        {"id": "gut", "type": "spec"},
        {"id": "x", "type": "spec", "valid": False, "issues": [
            {"level": "INFO", "path": "a", "message": "nur zur Kenntnis"},
            {"level": "WARNING", "path": "requirements[1]", "message": shall},
            {"level": "WARNING", "path": "purpose", "message": "zu kurz"},
            {"level": "ERROR", "path": "requirements[0]", "message": "kein Szenario"},
            {"level": "ERROR"},
        ]},
        {"id": "y", "type": "change", "valid": False},
        {"id": "z", "type": "change", "valid": False, "issues": [{"level": "INFO", "path": "a", "message": "b"}]},
    ]

    def lauf(befehl, **_):
        return subprocess.CompletedProcess(befehl, 3, json.dumps({"items": eintraege}), " veraltetes Node \n")

    assert ablauf.validiere_openspec(openspec_projekt(tmp_path), lauf, lambda name: "npx") == 3
    assert capsys.readouterr().out == (
        "veraltetes Node\n"
        f"OpenSpec {ablauf.OPENSPEC_VERSION}: 4 Einträge geprüft.\n"
        "Übergangen: 1 Warnung(en) „SHALL or MUST“ zu Anforderungen der Stufen SHOULD und MAY.\n"
        "Befunde:\n"
        "  WARNING [spec x] purpose: zu kurz\n"
        "  ERROR [spec x] requirements[0]: kein Szenario\n"
        "  ERROR [spec x] : \n"
        "  [change y] ungültig ohne Befund\n"
    )


# [utest~test_rueckgabewert_der_validierung~1->req~EIN-0008~2]
def test_rueckgabewert_der_validierung(tmp_path, capsys):
    ohne_befund = json.dumps({"items": [{"id": "x", "type": "spec", "valid": True, "issues": []}]})
    assert validiere(tmp_path, ohne_befund, 0) == 0
    assert capsys.readouterr().out == f"OpenSpec {ablauf.OPENSPEC_VERSION}: 1 Einträge geprüft.\nIn Ordnung.\n"
    assert validiere(tmp_path, ohne_befund, 1) == 1, "gescheitert ohne erkennbaren Befund"
    assert "In Ordnung" not in capsys.readouterr().out
    mit_befund = json.dumps({"items": [{"id": "x", "type": "spec", "issues": [{"level": "ERROR"}]}]})
    assert validiere(tmp_path, mit_befund, 0) == 1, "ein Befund zählt auch bei Rückgabewert 0"


# [utest~test_stufe_in_der_gemeldeten_datei_des_vorschlags~1->req~EIN-0008~2]
def test_stufe_in_der_gemeldeten_datei_des_vorschlags(tmp_path):
    """Ein Vorschlag ändert zwei Spezifikationen mit gleichem Titel. Nennt OpenSpec die Datei, zählt nur sie; sonst alle."""
    wurzel = openspec_projekt(tmp_path)
    ordner = wurzel / "openspec/changes/wunsch2/specs"
    for name, stufe in (("y", "MUST"), ("ä", "MAY")):
        (ordner / name).mkdir()
        (ordner / name / "spec.md").write_text("## ADDED Requirements\n\n" + os_block("Fahrenheit", stufe), encoding="utf-8")

    def urteil(pfad: str | None) -> int:
        befund = {"level": "WARNING", "message": 'ADDED "Fahrenheit" should contain SHALL or MUST'}
        befund |= {} if pfad is None else {"path": pfad}
        return validiere(wurzel, json.dumps({"items": [{"id": "wunsch2", "type": "change", "valid": False, "issues": [befund]}]}))

    assert [urteil("x/spec.md"), urteil("ä/spec.md"), urteil("y/spec.md")] == [0, 0, 1]
    assert [urteil("fehlt/spec.md"), urteil("x"), urteil(None)] == [1, 1, 1], "ohne genaue Datei zählen alle gleichnamigen"
    (ordner / "ä/spec.md").write_text("## ADDED Requirements\n\n" + os_block("Anderes", "MUST"), encoding="utf-8")
    (ordner / "y/spec.md").unlink()
    assert [urteil("fehlt/spec.md"), urteil(None)] == [0, 0]


def test_validiere_auf_der_kommandozeile(tmp_path, monkeypatch):
    gesehen = []
    monkeypatch.setattr(ablauf, "validiere_openspec", lambda wurzel: gesehen.append(wurzel) or 0)
    assert main(["validiere", "--wurzel", str(tmp_path)]) == 0 and gesehen == [tmp_path.resolve()]
