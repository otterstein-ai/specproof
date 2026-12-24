import subprocess

import pytest

from nachweis import oft, pruefung

SPEC = """# x Specification

## Purpose
Zweck.

## Requirements

### Requirement: A
Das System SHALL a tun.

`req~a~1`

Needs: impl

#### Scenario: S
- **WHEN** a
- **THEN** b
"""


def aspec(*kennungen: tuple[str, str]) -> str:
    objekte = "".join(
        f"<specobject><id>{name}</id><version>{rev}</version>"
        f"<sourcefile>openspec/specs/x/spec.md</sourcefile><coverage/></specobject>"
        for name, rev in kennungen
    )
    return f'<specdocument><specobjects doctype="req">{objekte}</specobjects></specdocument>'


def lauf(stdout: str, rueckgabe: int = 0) -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess(args=[], returncode=rueckgabe, stdout=stdout, stderr="")


@pytest.fixture
def projekt(tmp_path):
    ordner = tmp_path / "openspec" / "specs" / "x"
    ordner.mkdir(parents=True)
    (ordner / "spec.md").write_text(SPEC, encoding="utf-8")
    return tmp_path


def falsches_oft(aspec_text: str, klartext: str, rueckgabe: int):
    def oft_lauf(args):
        return lauf(aspec_text) if "aspec" in args else lauf(klartext, rueckgabe)

    return oft_lauf


def test_vollstaendige_kette_ist_ok(projekt):
    ergebnis = pruefung.pruefe_projekt(projekt, falsches_oft(aspec(("a", "1")), "ok - 2 total", 0))
    assert ergebnis.ok and ergebnis.anforderungen == 1


# [utest~test_nicht_eingelesene_anforderung_wird_gemeldet~1->req~KET-0005~1]
def test_nicht_eingelesene_anforderung_wird_gemeldet(projekt):
    ergebnis = pruefung.pruefe_projekt(projekt, falsches_oft(aspec(), "ok - 0 total", 0))
    assert ergebnis.befunde == [
        "OpenFastTrace hat die Anforderung req~a~1 nicht eingelesen (Format in der Spezifikation prüfen)"
    ]


# [utest~test_kennung_ausserhalb_eines_blocks_wird_gemeldet~1->req~KET-0005~1]
def test_kennung_ausserhalb_eines_blocks_wird_gemeldet(projekt):
    ergebnis = pruefung.pruefe_projekt(projekt, falsches_oft(aspec(("a", "1"), ("fremd", "1")), "ok - 3 total", 0))
    assert ergebnis.befunde == ["OpenFastTrace hat die Kennung req~fremd~1 eingelesen, die in keinem Requirement-Block steht"]


# [utest~test_luecke_laesst_pruefung_scheitern~1->req~KET-0006~3]
def test_luecke_laesst_pruefung_scheitern(projekt):
    klartext = "not ok [ in: 0 / 0 | out: 0 / 0 ] req~a~1 (-impl)\n\nnot ok - 1 total, 1 direct, 0 transitive defects"
    ergebnis = pruefung.pruefe_projekt(projekt, falsches_oft(aspec(("a", "1")), klartext, 2))
    assert not ergebnis.ok
    assert "req~a~1 (-impl)" in ergebnis.oft_bericht


# [utest~test_ohne_ergebnis_von_oft_bricht_ab~1->req~KET-0006~3]
def test_ohne_ergebnis_von_oft_bricht_ab(projekt):
    with pytest.raises(oft.OftFehler, match="kein Ergebnis"):
        pruefung.pruefe_projekt(projekt, falsches_oft(aspec(("a", "1")), "", 1))


# [utest~test_ok_mit_fehlercode_gilt_nicht_als_ok~1->req~KET-0006~3]
def test_ok_mit_fehlercode_gilt_nicht_als_ok():
    ok, _ = pruefung.bewerte_trace(lauf("ok - 2 total", 1))
    assert not ok


def test_konfiguration_aus_datei(tmp_path):
    (tmp_path / "nachweis.toml").write_text('[trace]\nquellen = ["anforderungen", "firmware"]\n', encoding="utf-8")
    konfig = pruefung.lies_konfiguration(tmp_path)
    assert konfig.quellen == ("anforderungen", "firmware")
    assert konfig.spezifikationen == "openspec/specs"


def test_projektangaben_aus_der_konfiguration(tmp_path):
    (tmp_path / "nachweis.toml").write_text(
        '[projekt]\nname = "Logger"\nauftraggeber = "Muster GmbH"\nfreigaben = "kunde/freigaben"\n', encoding="utf-8"
    )
    konfig = pruefung.lies_konfiguration(tmp_path)
    assert (konfig.projekt.name, konfig.projekt.auftraggeber, konfig.projekt.auftragnehmer) == ("Logger", "Muster GmbH", "")
    assert konfig.freigaben == "kunde/freigaben"


# ---------------------------------------------------------------- Stufen und weitere Dateitypen (1.1.0)

from hilfen import echtes_oft  # noqa: E402


def stufen_spec(*bloecke: str) -> str:
    return "# x Specification\n\n## Purpose\nZweck.\n\n## Requirements\n\n" + "\n".join(bloecke)


def block(name: str, stufe: str, needs: str = "impl, utest", revision: int = 1) -> str:
    return (
        f"### Requirement: {name}\n`req~{name}~{revision}`\n\nVerbindlichkeit: {stufe}\n\nAussage zu {name}.\n\n"
        f"Needs: {needs}\n\n#### Scenario: S\n- **WHEN** a\n- **THEN** b\n"
    )


def projekt_mit(wurzel, spec: str, dateien: dict[str, str] | None = None):
    (wurzel / "openspec/specs/x").mkdir(parents=True)
    (wurzel / "openspec/specs/x/spec.md").write_text(spec, encoding="utf-8")
    for pfad, inhalt in (dateien or {}).items():
        (wurzel / pfad).parent.mkdir(parents=True, exist_ok=True)
        (wurzel / pfad).write_text(inhalt, encoding="utf-8")
    return wurzel


def verweis(inhalt: str) -> str:
    """Ein Verweis als Testdatum. Nie wörtlich mit Klammern in den Quelltext schreiben: OpenFastTrace liest
    Verweise auch aus Strings und würde sie dieser Nachweiskette zurechnen."""
    return "[" + inhalt + "]"


BEGRUENDUNG_TOML = (
    'kennung = "req~iphone~1"\nmethode = "analyse"\nversion = "v1"\ndatum = 2026-12-06\npruefer = "M. Muster"\n'
    'urteil = "nicht umsetzbar"\nbegruendung = "Funktion X gibt es auf dem iPhone 11 nicht"\n'
)


def test_alle_maengel_ausgenommen_ist_ok():
    ok, _ = pruefung.bewerte_trace(lauf("not ok - 3 total, 1 direct, 0 transitive defects", 1), ausgenommen=1)
    assert ok


def test_weiterer_mangel_neben_ausnahme_ist_nicht_ok():
    ok, _ = pruefung.bewerte_trace(lauf("not ok - 3 total, 2 direct, 0 transitive defects", 1), ausgenommen=1)
    assert not ok


# [utest~test_begruendete_abweichung_ohne_befund~1->req~KET-0006~3]
def test_begruendete_abweichung_ohne_befund(tmp_path):
    projekt = projekt_mit(tmp_path, stufen_spec(block("iphone", "SHOULD")), {"nachweise/an-01.toml": BEGRUENDUNG_TOML})
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert ergebnis.ok, ergebnis.befunde
    assert ergebnis.ausnahmen == [("req~iphone~1", "begründet nicht umgesetzt")]


# [utest~test_fruehere_stufe_wird_wie_should_gewertet~1->req~KET-0013~1]
def test_fruehere_stufe_wird_wie_should_gewertet(tmp_path):
    """Die Begründung zählt weiter; der einzige Befund ist die Schreibweise."""
    projekt = projekt_mit(tmp_path, stufen_spec(block("iphone", "SHOULD NOT")), {"nachweise/an-01.toml": BEGRUENDUNG_TOML})
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert ergebnis.ausnahmen == [("req~iphone~1", "begründet nicht umgesetzt")] and not ergebnis.ok
    (befund,) = ergebnis.befunde
    assert "„SHOULD NOT“ gibt es seit 1.13.0 nicht mehr" in str(befund)


# [utest~test_offene_sollte_anforderung_ist_befund~1->req~KET-0006~3]
def test_offene_sollte_anforderung_ist_befund(tmp_path):
    projekt = projekt_mit(tmp_path, stufen_spec(block("iphone", "SHOULD")))
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert not ergebnis.ok and ergebnis.ausnahmen == []


# [utest~test_optionale_anforderung_ohne_befund~1->req~KET-0006~3]
def test_optionale_anforderung_ohne_befund(tmp_path):
    spec = stufen_spec(block("fahrenheit", "MAY"), block("alarm", "MUST", "impl"))
    projekt = projekt_mit(tmp_path, spec, {"src/a.py": f"# {verweis('impl->req~alarm~1')}\n"})
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert ergebnis.ok, ergebnis.befunde
    assert ergebnis.ausnahmen == [("req~fahrenheit~1", "optional")]


# [utest~test_optionale_anforderung_mit_veraltetem_verweis_ist_befund~1->req~KET-0006~3]
def test_optionale_anforderung_mit_veraltetem_verweis_ist_befund(tmp_path):
    spec = stufen_spec(block("fahrenheit", "MAY", revision=2))
    projekt = projekt_mit(tmp_path, spec, {"src/a.py": f"# {verweis('impl->req~fahrenheit~1')}\n"})
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert not ergebnis.ok and ergebnis.ausnahmen == []


# [utest~test_ausnahme_neben_echter_luecke_ist_befund~1->req~KET-0006~3]
def test_ausnahme_neben_echter_luecke_ist_befund(tmp_path):
    projekt = projekt_mit(tmp_path, stufen_spec(block("fahrenheit", "MAY"), block("alarm", "MUST", "impl")))
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert not ergebnis.ok and "req~alarm~1" in ergebnis.oft_bericht


# [utest~test_verweise_aus_assembler_mit_pfad_und_zeile~1->req~KET-0009~1]
def test_verweise_aus_assembler_mit_pfad_und_zeile(tmp_path):
    datei = tmp_path / "firmware" / "start.s"
    datei.parent.mkdir()
    inhalt = "\n" * 11 + f"; {verweis('impl->req~start~1')}\n; {verweis('utest~startup~1->req~start~1')}\n"
    datei.write_text(inhalt, encoding="utf-8")
    zeilen = pruefung.weitere_verweise(tmp_path, ["firmware"])
    assert zeilen == [
        "# " + verweis("impl~firmware-start.s-12~1->req~start~1"), "# " + verweis("utest~startup~1->req~start~1")
    ]


def test_alle_vorgegebenen_dateitypen_werden_gelesen(tmp_path):
    namen = [f"d{e}" for e in pruefung.WEITERE_ENDUNGEN] + list(pruefung.WEITERE_NAMEN)
    for i, name in enumerate(namen):
        (tmp_path / "src" / f"o{i}").mkdir(parents=True)
        (tmp_path / "src" / f"o{i}" / name).write_text(f"# {verweis(f'impl->req~r{i}~1')}\n", encoding="utf-8")
    assert len(pruefung.weitere_verweise(tmp_path, ["src"])) == len(namen) == 12


# [utest~test_vom_projekt_ergaenzte_endung~1->req~KET-0009~1]
def test_vom_projekt_ergaenzte_endung(tmp_path):
    (tmp_path / "hw").mkdir()
    (tmp_path / "hw" / "regs.vhi").write_text(f"-- {verweis('impl->req~reg~1')}\n", encoding="utf-8")
    (tmp_path / "hw" / "LIESMICH").write_text(verweis("impl->req~doku~1") + "\n", encoding="utf-8")
    (tmp_path / "nachweis.toml").write_text('[trace]\nweitere_dateitypen = [".vhi", "LIESMICH"]\n', encoding="utf-8")
    konfig = pruefung.lies_konfiguration(tmp_path)
    zeilen = pruefung.weitere_verweise(tmp_path, ["hw"], konfig.weitere_dateitypen)
    assert [z.rsplit("->", 1)[1] for z in zeilen] == ["req~doku~1]", "req~reg~1]"]


# [utest~test_dokumentation_bleibt_aussen_vor~1->req~KET-0009~1]
def test_dokumentation_bleibt_aussen_vor(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "anleitung.md").write_text(f"Beispiel: `{verweis('impl->req~x~1')}`\n", encoding="utf-8")
    (tmp_path / "docs" / "notiz.txt").write_text(verweis("impl->req~x~1") + "\n", encoding="utf-8")
    (tmp_path / "docs" / "node_modules").mkdir()
    (tmp_path / "docs" / "node_modules" / "x.ps1").write_text(f"# {verweis('impl->req~x~1')}\n", encoding="utf-8")
    assert pruefung.weitere_verweise(tmp_path, ["docs"]) == []


# [itest~test_assembler_belegt_umsetzung_mit_echtem_openfasttrace~1->req~KET-0009~1]
def test_assembler_belegt_umsetzung_mit_echtem_openfasttrace(tmp_path):
    spec = stufen_spec(block("start", "MUST", "impl"))
    projekt = projekt_mit(tmp_path, spec, {"src/firmware/start.s": "\n" * 11 + f"; {verweis('impl->req~start~1')}\n"})
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert ergebnis.ok, (ergebnis.befunde, ergebnis.oft_bericht)
    # Gegenprobe: dieselbe Datei ohne Tag – die Umsetzung fehlt.
    ohne = projekt_mit(tmp_path / "ohne", spec, {"src/firmware/start.s": "; kein Verweis\n"})
    assert not pruefung.pruefe_projekt(ohne, echtes_oft(ohne)).ok


# ---------------------------------------------------------------- Verweise mit „::“ (1.17.0)


def befunde_mit_doppelpunkten(wurzel, dateien: dict[str, str | bytes]) -> list[str]:
    for name, inhalt in dateien.items():
        datei = wurzel / name
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_bytes(inhalt if isinstance(inhalt, bytes) else inhalt.encode("utf-8"))
    return [str(b) for b in pruefung.verweise_mit_doppelpunkten(wurzel, ["src"])]


# [utest~test_verweis_mit_doppelpunkten_ist_ein_befund~1->req~KET-0015~1]
def test_verweis_mit_doppelpunkten_ist_ein_befund(tmp_path):
    text = "\n" * 11 + f"    // {verweis('utest~tests::alarm~1->req~SAF-0001~1')}\n"
    assert befunde_mit_doppelpunkten(tmp_path, {"src/lib.rs": text}) == [
        "src/lib.rs:12: Verweis „tests::alarm“ wird nicht gelesen, „::“ ist darin nicht erlaubt. Mit Punkten schreiben: tests.alarm"
    ]


# [utest~test_doppelpunkte_mit_echtem_openfasttrace~1->req~KET-0015~1]
def test_doppelpunkte_mit_echtem_openfasttrace(tmp_path):
    """Ein zweiter Beleg schließt die Kette. Ohne den Befund fiele der erste Verweis still weg."""
    spec = stufen_spec(block("start", "MUST", "utest"))
    zweiter = f"// {verweis('utest~start.init~1->req~start~1')}\n"
    mit = projekt_mit(tmp_path / "mit", spec, {"src/lib.rs": zweiter + f"// {verweis('utest~tests::alarm~1->req~start~1')}\n"})
    ergebnis = pruefung.pruefe_projekt(mit, echtes_oft(mit))
    (befund,) = ergebnis.befunde
    assert befund.startswith("src/lib.rs:2: ") and befund.endswith(": tests.alarm") and not ergebnis.ok
    ohne = projekt_mit(tmp_path / "ohne", spec, {"src/lib.rs": zweiter + f"// {verweis('utest~tests.alarm~1->req~start~1')}\n"})
    assert pruefung.pruefe_projekt(ohne, echtes_oft(ohne)).befunde == []


# [utest~test_doppelpunkte_ausserhalb_des_namens~1->req~KET-0015~1]
def test_doppelpunkte_ausserhalb_des_namens(tmp_path):
    """Punkte im Namen, ``::`` im Code daneben, in einer Liste, ohne Verweis und in einem übersetzten Programm."""
    falsch = verweis("utest~tests::alarm~1->req~a~1")
    assert befunde_mit_doppelpunkten(tmp_path, {
        "src/a.rs": f"use super::*; // {verweis('utest~tests.alarm~1->req~a~1')} std::mem\n",
        "src/b.rs": "let x = [a::b, c::d]; // [siehe tests::alarm]\nassert!(v[i::MAX] -> req);\n",
        "src/programm.bin": b"\0" + falsch.encode(),
        "src/node_modules/x.rs": falsch,
    }) == []


# [utest~test_doppelpunkte_in_dokumentation~1->req~KET-0015~1]
def test_doppelpunkte_in_dokumentation(tmp_path):
    falsch = verweis("utest~tests::alarm~1->req~a~1")
    dateien = {f"src/{name}": falsch for name in ("LIESMICH.md", "notiz.txt", "anhang.rst", "GROSS.MD")}
    assert befunde_mit_doppelpunkten(tmp_path, dateien) == []


# [utest~test_schreibweise_mit_punkten~1->req~KET-0015~1]
def test_schreibweise_mit_punkten(tmp_path):
    """Jeder Verweis einer Zeile, auch in Dateien, die nur ``nachweis`` liest. Die Schreibweise passt zur Zuordnung: ohne
    den Variantenteil von rstest, mit Punkten auch statt des Schrägstrichs."""
    a, b = verweis("utest~a::b~1->req~a~1"), verweis("itest~c::bin/c::t::f::case_1~2 -> req~b~1")
    befunde = befunde_mit_doppelpunkten(tmp_path, {"src/z.s": f"; {a} {b}\n", "src/lang.rs": "//\n" * 5000 + f"// {a}\n"})
    assert [(x.split(": ", 1)[0], x.rsplit(": ", 1)[1]) for x in befunde] == [
        ("src/lang.rs:5001", "a.b"), ("src/z.s:1", "a.b"), ("src/z.s:1", "c.bin.c.t.f")
    ]


def test_veraltete_anweisungen_sind_nur_ein_hinweis(projekt):
    oft_lauf = falsches_oft(aspec(("a", "1")), "ok - 2 total", 0)
    ohne = pruefung.pruefe_projekt(projekt, oft_lauf)
    skill = projekt / ".claude/skills/nachweis/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text('---\nname: nachweis\nmetadata:\n  version: "0.9.0"\n---\n', encoding="utf-8")

    mit = pruefung.pruefe_projekt(projekt, oft_lauf)

    assert ohne.ok and mit.ok and ohne.hinweise == [] and mit.befunde == ohne.befunde
    (hinweis,) = mit.hinweise
    assert ".claude/skills/nachweis/SKILL.md (0.9.0)" in hinweis and "`python -m nachweis init`" in hinweis
