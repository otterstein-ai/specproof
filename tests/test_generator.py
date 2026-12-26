"""Zusammenspiel: Spezifikation, OpenFastTrace-Bericht (vorgetäuscht), JUnit, Nachweisdatensatz, Git (vorgetäuscht)."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from hilfen import anforderung_neu, pdf_text, spec_md
from nachweis import __version__, generator, junit, matrix, mutation, pruefung

SPEC = """# t Specification

## Purpose
Zweck der Fähigkeit.

## Requirements

### Requirement: Alarm
Das Gerät SHALL alarmieren.

`req~alarm~1`

Needs: impl, utest

#### Scenario: S
- **WHEN** a
- **THEN** b

### Requirement: Genauigkeit
Das Gerät SHALL genau messen.

`req~genau~1`

Needs: meas

#### Scenario: S
- **WHEN** a
- **THEN** b
"""

ASPEC = """<specdocument><specobjects doctype="req">
<specobject><id>alarm</id><version>1</version><sourcefile>openspec/specs/t/spec.md</sourcefile><coverage>
  <needscoverage><needsobj>impl</needsobj><needsobj>utest</needsobj></needscoverage>
  <coveringSpecObjects><coveringSpecObject><id>test_alarm</id><version>1</version><doctype>utest</doctype>
  <coveringStatus>COVERING</coveringStatus></coveringSpecObject></coveringSpecObjects>
</coverage></specobject>
<specobject><id>genau</id><version>1</version><sourcefile>openspec/specs/t/spec.md</sourcefile><coverage>
  <needscoverage><needsobj>meas</needsobj></needscoverage><coveringSpecObjects/></coverage></specobject>
</specobjects></specdocument>"""


def test_matrix_aus_projekt(tmp_path):
    (tmp_path / "openspec/specs/t").mkdir(parents=True)
    (tmp_path / "openspec/specs/t/spec.md").write_text(SPEC, encoding="utf-8")
    (tmp_path / "nachweise").mkdir()
    beispiel = Path(__file__).parent / "daten" / "mp-01-messgenauigkeit.toml"
    text = beispiel.read_text(encoding="utf-8").replace("req~messgenauigkeit~1", "req~genau~1")
    (tmp_path / "nachweise/mp-01.toml").write_text(text, encoding="utf-8")
    (tmp_path / "junit.xml").write_text(
        '<testsuite timestamp="2026-12-04T10:00:00"><testcase classname="t" name="test_alarm"/></testsuite>',
        encoding="utf-8",
    )

    def oft_lauf(args):
        return subprocess.CompletedProcess(args, 0, ASPEC, "")

    def git(args):
        return subprocess.CompletedProcess(args, 0, {"rev-parse": "abc\n", "status": "", "describe": "baseline/1.0\n", "tag": ""}[args[0]], "")

    m = generator.erzeuge(tmp_path, oft_lauf, git, [tmp_path / "junit.xml"])
    assert [(z.kennung, z.ergebnis) for z in m.zeilen] == [("req~alarm", matrix.ERFUELLT), ("req~genau", matrix.ERFUELLT)]
    assert m.stand.baseline == "baseline/1.0" and not m.stand.entwurf

    konfig = pruefung.Konfiguration("openspec/specs", ("src",), titel="Nachweismatrix Testprojekt")
    pdf_datei, csv = generator.schreibe(m, tmp_path / "ausgabe", konfig, [])
    assert pdf_datei.name == "nachweismatrix.pdf" and csv.is_file()
    assert "NACHWEISMATRIX TESTPROJEKT" in pdf_text(pdf_datei)


def test_fehlende_junit_datei_ist_fehler(tmp_path):
    (tmp_path / "openspec/specs").mkdir(parents=True)

    def oft_lauf(args):
        return subprocess.CompletedProcess(args, 0, "<specdocument/>", "")

    with pytest.raises(junit.JunitFehler, match="nicht gefunden"):
        generator.erzeuge(tmp_path, oft_lauf, lambda args: None, [tmp_path / "fehlt.xml"])


# ---------------------------------------------------------------- Angaben, die der Generator weiterreicht (#24)

COMMIT = "0123456789ab"


def git_stub(args):
    return subprocess.CompletedProcess(args, 0, {"rev-parse": f"{COMMIT}\n", "describe": "baseline/1.0\n"}.get(args[0], ""), "")


def element(art: str, name: str, datei: str, zeile: int, revision: int = 1) -> str:
    return (
        f'<specobjects doctype="{art}"><specobject><id>{name}</id><version>{revision}</version><sourcefile>{datei}</sourcefile>'
        f"<sourceline>{zeile}</sourceline><coverage/></specobject></specobjects>"
    )


def anforderung_mit_umsetzung(name: str, umsetzung: str) -> str:
    return (
        f'<specobjects doctype="req"><specobject><id>{name}</id><version>1</version><sourcefile>s.md</sourcefile><coverage>'
        "<needscoverage><needsobj>impl</needsobj></needscoverage><coveringSpecObjects><coveringSpecObject>"
        f"<id>{umsetzung}</id><version>0</version><doctype>impl</doctype><coveringStatus>COVERING</coveringStatus>"
        "</coveringSpecObject></coveringSpecObjects></coverage></specobject></specobjects>"
    )


def oft_mit(*teile: str):
    return lambda args: subprocess.CompletedProcess(args, 0, f"<specdocument>{''.join(teile)}</specdocument>", "")


def mutationsprojekt(wurzel: Path) -> Path:
    """Zwei Anforderungen, Code in a.js und zwei Berichte; „alt“ in nachweis.toml passt nicht mehr zum Quelltext."""
    (wurzel / "openspec/specs/t").mkdir(parents=True)
    (wurzel / "openspec/specs/t/spec.md").write_text(
        spec_md(anforderung_neu("req~a~1", "A", needs="impl"), anforderung_neu("req~b~1", "B", needs="impl"), name="t"), encoding="utf-8"
    )
    quelltext = "// Verweis\nfunction f() {\n  return 1;\n}\n"
    (wurzel / "a.js").write_text(quelltext, encoding="utf-8", newline="\n")
    ort = {"start": {"line": 3, "column": 3}, "end": {"line": 3, "column": 12}}
    for name, text in (("neu", quelltext), ("alt", "anders\n")):
        mutant = {"id": "1", "mutatorName": "Zahl", "replacement": "return 2;", "status": "Killed", "location": ort}
        (wurzel / f"{name}.json").write_text(json.dumps({
            "schemaVersion": "1.7", "thresholds": {"high": 80, "low": 60}, "framework": {"name": "Probe", "version": "1.0"},
            "files": {"a.js": {"language": "javascript", "source": text, "mutants": [mutant]}},
        }), encoding="utf-8")
    (wurzel / "nachweis.toml").write_text('[mutation]\nberichte = ["alt.json"]\nvermerk = "v.json"\n', encoding="utf-8")
    return wurzel


def test_mutationsvermerk_mit_berichten_aus_den_einstellungen(tmp_path):
    """Ohne Angabe gilt nachweis.toml. Ein ganzer Pfad im Projekt steht im Vermerk relativ zum Projekt."""
    wurzel = mutationsprojekt(tmp_path)
    oft_lauf = oft_mit(anforderung_mit_umsetzung("a", "a-1"), element("impl", "a-1", (wurzel / "a.js").as_posix(), 1, 0))
    lauf = generator.mutationsvermerk(wurzel, oft_lauf, git_stub)
    assert [(b.quelle, b.verworfen) for b in lauf.berichte] == [(str(wurzel / "alt.json"), ["a.js"])]

    lauf = generator.mutationsvermerk(wurzel, oft_lauf, git_stub, [wurzel / "neu.json"])
    assert json.loads((wurzel / "v.json").read_text(encoding="utf-8")) == lauf.vermerk
    assert (lauf.vermerk["erzeugt_mit"], lauf.vermerk["commit"]) == (f"nachweis {__version__}", COMMIT)
    eintrag = lauf.vermerk["anforderungen"]["req~a~1"]
    assert (eintrag["gueltig"], eintrag["erkannt"], [datei for _, datei, _ in eintrag["pruefsummen"]]) == (1, 1, ["a.js"])

    # Die Matrix zeigt den Vermerk. B hat OpenFastTrace nicht eingelesen: kein Eintrag, kein Absturz.
    m = generator.erzeuge(wurzel, oft_lauf, git_stub, [])
    (a, b) = m.zeilen
    assert a.mutation.startswith("1 von 1 erkannt (gesamte Testsuite, Lauf vom ") and (b.hinweis, b.mutation) == (matrix.NICHT_EINGELESEN, "")


def test_mutationsvermerk_mit_eigenem_arbeitsordner(tmp_path):
    """--mutmut ersetzt den Ordner aus nachweis.toml, den es hier nicht gibt."""
    shutil.copytree(Path(__file__).parent / "daten/mutation/mutmut-3.10", tmp_path, dirs_exist_ok=True)
    (tmp_path / "nachweis.toml").write_text('[mutation]\nmutmut = ["fehlt"]\n', encoding="utf-8")
    (tmp_path / "openspec/specs").mkdir(parents=True)
    lauf = generator.mutationsvermerk(tmp_path, oft_mit(), git_stub, mutmut=[tmp_path / "mutants"])
    assert [b.werkzeug for b in lauf.berichte] == ["mutmut"] and lauf.auswertungen == []


def test_ohne_mutationsergebnisse_im_wortlaut(tmp_path):
    with pytest.raises(mutation.MutationFehler) as fehler:
        generator.mutationsvermerk(tmp_path, oft_mit(), git_stub)
    assert str(fehler.value) == "Keine Mutationsergebnisse angegeben: --bericht oder --mutmut, oder [mutation] in nachweis.toml"
