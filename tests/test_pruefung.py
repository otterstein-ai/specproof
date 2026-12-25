import subprocess
import time
from pathlib import Path

import pytest

from nachweis import kennungen, oft, pruefung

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
    assert pruefung.bewerte_trace(lauf("ok - 2 total", 1)) == (None, "ok - 2 total")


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


# [utest~test_listen_und_umlaute_in_eigenen_dateitypen~1->req~KET-0016~1]
def test_listen_und_umlaute_in_eigenen_dateitypen(tmp_path):
    """Die Langform bleibt mit allen Zielen eine Zeile, die Kurzform bekommt je Ziel einen Namen. Gelesen wird nur, was auch
    OpenFastTrace danach annimmt; Zeilen zählen wie dort, ein Seitenvorschub trennt keine."""
    zeile = " ".join(verweis(v) for v in (
        "impl->req~start~1 ,req~ton~1", "utest~prüfe.u\u0308ber~2 -> req~start~1,  req~ton~1", "itest->req~start~1",
        "utest~1a~1->req~start~1", "utest~a..b~1->req~start~1", "utest~a~1->req~start~1,", "utest~a~1->req~start~1; req~ton~1",
    ))
    (tmp_path / "start.s").write_text(f"; a\x0c\n; {zeile}\n", encoding="utf-8")
    assert pruefung.weitere_verweise(tmp_path, ["start.s"]) == ["# " + verweis(v) for v in (
        "impl~start.s-2~1->req~start~1", "impl~start.s-2-2~1->req~ton~1",
        "utest~prüfe.u\u0308ber~2->req~start~1, req~ton~1", "itest~start.s-2-4~1->req~start~1",
    )]


# [itest~test_liste_und_umlaut_aus_assembler_mit_echtem_openfasttrace~1->req~KET-0016~1]
def test_liste_und_umlaut_aus_assembler_mit_echtem_openfasttrace(tmp_path):
    """Ein Test mit Umlaut im Namen belegt zwei Anforderungen. Zwei Zeilen dafür wären ein Duplikat."""
    spec = stufen_spec(block("start", "MUST"), block("ton", "MUST"))
    inhalt = f"; {verweis('impl->req~start~1, req~ton~1')}\n; {verweis('utest~prüfe_start~1->req~start~1, req~ton~1')}\n"
    projekt = projekt_mit(tmp_path, spec, {"src/start.s": inhalt})
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert ergebnis.befunde == [] and "duplicate" not in ergebnis.oft_bericht, ergebnis.oft_bericht
    konfig = pruefung.lies_konfiguration(projekt)
    with pruefung.trace_quellen(projekt, konfig, kennungen.sammle(projekt / "openspec/specs"), []) as quellen:
        elemente = pruefung.lies_elemente(echtes_oft(projekt), quellen)
    tests = {e.kennung: [a.name for a in e.abdeckungen if a.art == "utest"] for e in elemente if e.kennung.startswith("req~")}
    assert tests == {"req~start~1": ["prüfe_start"], "req~ton~1": ["prüfe_start"]}


# ---------------------------------------------------------------- Kein Verweis fällt still weg (1.17.0, 1.17.1)


def befunde_zu_verweisen(wurzel, dateien: dict[str, str | bytes], namen: tuple[str, ...] = (), weitere=()) -> list[str]:
    """Die Befunde ohne OpenFastTrace: Es hat nichts gelesen."""
    for name, inhalt in dateien.items():
        datei = wurzel / name
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_bytes(inhalt if isinstance(inhalt, bytes) else inhalt.encode("utf-8"))
    anforderungen = kennungen.lies_anforderungen(stufen_spec(*(block(n, "MUST") for n in namen)), Path("spec.md"))
    return [str(b) for b in pruefung.ungelesene_verweise(wurzel, ["src"], anforderungen, [], weitere)]


# [utest~test_verweis_mit_doppelpunkten_ist_ein_befund~1->req~KET-0015~2]
def test_verweis_mit_doppelpunkten_ist_ein_befund(tmp_path):
    """Auch ohne bekannte Anforderung, und mit einer nur einmal."""
    text = "\n" * 11 + f"    // {verweis('utest~tests::alarm~1->req~SAF-0001~1')}\n"
    erwartet = [
        "src/lib.rs:12: Verweis „tests::alarm“ wird nicht gelesen, „::“ ist darin nicht erlaubt. Mit Punkten schreiben: tests.alarm"
    ]
    assert befunde_zu_verweisen(tmp_path, {"src/lib.rs": text}) == erwartet
    assert befunde_zu_verweisen(tmp_path, {}, ("SAF-0001",)) == erwartet


# [utest~test_doppelpunkte_mit_echtem_openfasttrace~1->req~KET-0015~2]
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


# [utest~test_doppelpunkte_ausserhalb_des_namens~1->req~KET-0015~2]
def test_doppelpunkte_ausserhalb_des_namens(tmp_path):
    """Punkte im Namen, ``::`` im Code daneben, in einer Liste, ohne Verweis und in einem übersetzten Programm."""
    falsch = verweis("utest~tests::alarm~1->req~a~1")
    assert befunde_zu_verweisen(tmp_path, {
        "src/a.rs": f"use super::*; // {verweis('utest~tests.alarm~1->req~a~1')} std::mem\n",
        "src/b.rs": "let x = [a::b, c::d]; // [siehe tests::alarm]\nassert!(v[i::MAX] -> req);\n",
        "src/programm.bin": b"\0" + falsch.encode(),
        "src/node_modules/x.rs": falsch,
    }) == []


# [utest~test_doppelpunkte_in_dokumentation~1->req~KET-0015~2]
def test_doppelpunkte_in_dokumentation(tmp_path):
    falsch = verweis("utest~tests::alarm~1->req~a~1") + " " + verweis("utest~zu warm~1->req~a~1")
    dateien = {f"src/{name}": falsch for name in ("LIESMICH.md", "notiz.txt", "anhang.rst", "GROSS.MD")}
    assert befunde_zu_verweisen(tmp_path, dateien, ("a",)) == []


# [utest~test_schreibweise_mit_punkten~1->req~KET-0015~2]
def test_schreibweise_mit_punkten(tmp_path):
    """Jeder Verweis einer Zeile, auch in Dateien, die nur ``nachweis`` liest. Die Schreibweise passt zur Zuordnung: ohne
    den Variantenteil von rstest, mit Punkten auch statt des Schrägstrichs."""
    a, b = verweis("utest~a::b~1->req~a~1"), verweis("itest~c::bin/c::t::f::case_1~2 -> req~b~1")
    befunde = befunde_zu_verweisen(tmp_path, {"src/z.s": f"; {a} {b}\n", "src/lang.rs": "//\n" * 5000 + f"// {a}\n"})
    assert [(x.split(": ", 1)[0], x.rsplit(": ", 1)[1]) for x in befunde] == [
        ("src/lang.rs:5001", "a.b"), ("src/z.s:1", "a.b"), ("src/z.s:1", "c.bin.c.t.f")
    ]


RICHTIG = "utest~<testname>~1->req~SAF-0001~2"
# Fehler aus #66 mit der richtigen Schreibweise, die der Befund nennt; ohne Angabe ``RICHTIG``.
SCHREIBFEHLER = {
    "[utest~zu warm~1->req~SAF-0001~2]": "",
    "[utest~zu_warm[a]~1->req~SAF-0001~2]": "",
    "[utest~T/zu_warm~1->req~SAF-0001~2]": "",
    "[utest~_zu_warm~1->req~SAF-0001~2]": "",
    "[utest~2_warm~1->req~SAF-0001~2]": "",
    "[utest~zu_warm->req~SAF-0001~2]": "",
    "[utest~zu_warm~1->req~SAF-0001]": "",
    "[utest~zu_warm~v1->req~SAF-0001~2]": "",
    "[utest~zu_warm~1=>req~SAF-0001~2]": "",
    "[utest~zu_warm~1 → req~SAF-0001~2]": "",
    "[utest~zu_warm~1-->req~SAF-0001~2]": "",
    "[utest~zu_warm~1-req~SAF-0001~2]": "",
    "[utest~zu_warm~1 req~SAF-0001~2]": "",
    "(utest~zu_warm~1->req~SAF-0001~2)": "",
    "[utest~zu_warm~1->req~SAF-0001~2": "",
    "[utest-zu_warm-1->req~SAF-0001~2]": "",
    "[utest~zu_warm~1->req-SAF-0001-2]": "",
    "[utest ~ zu_warm ~ 1 -> req ~ SAF-0001 ~ 2]": "",
    "[utest~zu_warm~1->SAF-0001~2]": "",
    "[utest~zu_warm~1->\u00a0req~SAF-0001~2]": "",
    "[utest~zu_warm~1->req~SAF-0001~2; req~ton~1]": RICHTIG + ", req~ton~1",
    "[utest~zu_warm~1->req~SAF-0001~2, req~ton]": RICHTIG + ", req~ton~1",
    "[impl->SAF-0001]": "impl->req~SAF-0001~2",
    "[impl: req~SAF-0001~2]": "impl->req~SAF-0001~2",
    "[Impl=>req~SAF-0001~2]": "impl->req~SAF-0001~2",
}


# [utest~test_schreibfehler_mit_echtem_openfasttrace~1->req~KET-0015~2]
def test_schreibfehler_mit_echtem_openfasttrace(tmp_path):
    """Ein richtiger Verweis schließt die Kette, je Datei steht ein falscher darunter. Bis 1.17.0 fiel er still weg."""
    spec = stufen_spec(block("SAF-0001", "MUST", revision=2), block("ton", "MUST"))
    gut = "".join(f"# {verweis(v)}\n" for v in ("impl->req~SAF-0001~2, req~ton~1", "utest~gut~1->req~SAF-0001~2, req~ton~1"))
    dateien = {f"src/{i:02}.{e}": f"\n# {falsch} dazu Text\n" for i, falsch in enumerate(SCHREIBFEHLER) for e in ("py", "s")}
    projekt = projekt_mit(tmp_path, spec, {"src/gut.py": gut, **dateien})
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    assert "\nok - " in "\n" + ergebnis.oft_bericht, "OpenFastTrace sieht den Fehler nicht"
    assert ergebnis.befunde == [
        f"src/{i:02}.{e}:2: Verweis „{' '.join(falsch.split())}“ wird nicht gelesen. Richtig: {verweis(richtig or RICHTIG)}"
        for i, (falsch, richtig) in enumerate(SCHREIBFEHLER.items()) for e in ("py", "s")
    ]


# [utest~test_verweis_ueber_zwei_zeilen~1->req~KET-0015~2]
def test_verweis_ueber_zwei_zeilen(tmp_path):
    """Es zählt die erste Zeile. Ist die Klammer zu, gehört die nächste Zeile nicht dazu."""
    ziel = "req~SAF-0001~1]"
    befunde = befunde_zu_verweisen(tmp_path, {
        "src/a.rs": f"\n// [utest~zu_warm~1->\n// {ziel}\nfn zu_warm() {{}}\n",
        "src/b.sql": f"-- [utest~zu_warm~1\r\n-- ->{ziel}\r\n",
        "src/c.c": f"/* [utest~zu_warm~1->\r * {ziel} */",
        "src/d.py": f"# [utest~zu_warm~1]\n# -> {ziel}\n# [utest~zu_warm~1->\n",
        "src/e.py": f"# [utest~zu_warm~1->\n#\n# {ziel}\n",
    }, ("SAF-0001",))
    text = "Verweis „[utest~zu_warm~1{}req~SAF-0001~1]“ wird nicht gelesen. Richtig: [utest~<testname>~1->req~SAF-0001~1]"
    assert befunde == [
        "src/a.rs:2: " + text.format("-> "), "src/b.sql:1: " + text.format(" ->"), "src/c.c:1: " + text.format("-> ")
    ]


# [utest~test_kurzname_in_anderer_schreibweise~1->req~KET-0015~2]
def test_kurzname_in_anderer_schreibweise(tmp_path):
    """Mit Punkt am Satzende, mit ``REQ`` und mit Bindestrichen ist dieselbe Anforderung gemeint."""
    falsch = ("[impl->SAF-0001.]", "[impl=>REQ~SAF-0001~1]", "[impl->REQ-SAF-0001-1]", "[impl=>req~MAX~1]")
    befunde = befunde_zu_verweisen(tmp_path, {"src/a.py": "\n".join(falsch)}, ("SAF-0001", "MAX"))
    assert befunde == [
        f"src/a.py:{i}: Verweis „{f}“ wird nicht gelesen. Richtig: {verweis(f'impl->req~{name}~1')}"
        for i, (f, name) in enumerate(zip(falsch, ("SAF-0001", "SAF-0001", "SAF-0001", "MAX")), start=1)
    ]


# [utest~test_jede_datei_wird_durchsucht~1->req~KET-0015~2]
def test_jede_datei_wird_durchsucht(tmp_path):
    """Dokumentation, ein Programm und eine Datei ohne Verweis beenden die Suche nicht. Ein anderer Zeichensatz auch nicht,
    ebenso wenig ein Nullzeichen weit hinten in einer Textdatei."""
    falsch = verweis("impl->req~a")
    befunde = befunde_zu_verweisen(tmp_path, {
        "src/0.md": falsch, "src/1.bin": b"\0" + falsch.encode(), "src/2.py": "x = 1\n", "src/3.py": falsch,
        "src/4.c": "// Größe\n".encode("latin-1") + falsch.encode(), "src/5.c": falsch.encode().ljust(8192) + b"\0",
        "src/6.rs": verweis("test~tests::a~1->req~b~1"),
    }, ("a",))
    assert [b.split(": ")[0] for b in befunde] == ["src/3.py:1", "src/4.c:2", "src/5.c:1", "src/6.rs:1"]


# [utest~test_belege_einer_zeile_werden_gezaehlt~1->req~KET-0015~2]
def test_belege_einer_zeile_werden_gezaehlt(tmp_path):
    """Jeder Beleg aus dem Bericht deckt einen Verweis mit genau seinem Namen."""
    a = verweis("utest~a~1->req~alarm~1")
    (tmp_path / "a.py").write_text(f"{a} {a}\n{verweis('utest~a~b~1->req~alarm~1')}\n", encoding="utf-8")
    anforderungen = kennungen.lies_anforderungen(stufen_spec(block("alarm", "MUST")), Path("spec.md"))

    def stellen(*zeilen: int) -> list[int]:
        gelesen = [oft.Element("utest~a~1", "a.py", True, (), (), (), z) for z in zeilen]
        return [b.zeile for b in pruefung.ungelesene_verweise(tmp_path, ["a.py"], anforderungen, gelesen)]

    assert stellen(1, 1, 2) == [2] and stellen(1, 2) == [1, 2]


# [utest~test_nach_sehr_langer_zeile_zaehlt_die_naechste_nicht~1->req~KET-0015~2]
def test_nach_sehr_langer_zeile_zaehlt_die_naechste_nicht(tmp_path):
    """Vom abgeschnittenen Ende führt kein Weg in die nächste Zeile."""
    def befunde(laenge: int) -> list[str]:
        return befunde_zu_verweisen(tmp_path, {"src/a.py": "[utest~".ljust(laenge, "x") + "\n->req~a~1]"}, ("a",))

    assert befunde(1000) == befunde(5000) == [] and len(befunde(999)) == 1


# [utest~test_eingestellter_dateityp_wird_geprueft~1->req~KET-0015~2]
def test_eingestellter_dateityp_wird_geprueft(tmp_path):
    """Ein Schreibfehler in ``regeln.txt`` fällt auf, sobald die Datei in ``nachweis.toml`` steht."""
    dateien = {"src/a.py": f"# {verweis('impl->req~a~1')}\n", "src/regeln.txt": f"\n# {verweis('impl=>req~a~1')}\n"}
    projekt = projekt_mit(tmp_path, stufen_spec(block("a", "MUST", "impl")), dateien)
    assert pruefung.pruefe_projekt(projekt, echtes_oft(projekt)).befunde == []
    (projekt / "nachweis.toml").write_text('[trace]\nweitere_dateitypen = ["regeln.txt"]\n', encoding="utf-8")
    (befund,) = pruefung.pruefe_projekt(projekt, echtes_oft(projekt)).befunde
    assert befund.startswith("src/regeln.txt:2: Verweis „") and "wird nicht gelesen" in befund


# [utest~test_sehr_lange_zeilen~1->req~KET-0015~2]
def test_sehr_lange_zeilen(tmp_path):
    """Erzeugter Code hat Zeilen mit Hunderttausenden Zeichen. Die Suche wächst mit der Länge, nicht mit ihrem Quadrat."""
    falsch = "[utest~zu warm~1->req~a~1]"
    lang = {f"src/{i}.js": anfang * (200_000 // len(anfang)) + falsch for i, anfang in enumerate(("(demo,", "[utest~x", " ", "(demo -> "))}
    lang["src/4.js"] = "(demo" + "-" * 200_000 + falsch
    beginn = time.perf_counter()
    befunde = befunde_zu_verweisen(tmp_path, lang, ("a",))
    assert time.perf_counter() - beginn < 20
    assert [b.split(": ")[0] for b in befunde] == [f"src/{i}.js:1" for i in range(5)] and all(falsch in b for b in befunde)


# [utest~test_viel_leerraum_nach_der_klammer~1->req~KET-0015~2]
@pytest.mark.parametrize("anzahl", [990, 995, 996, 1200, 5000])
def test_viel_leerraum_nach_der_klammer(tmp_path, anzahl):
    """Erzeugter Code rückt weit ein. Das bricht die Prüfung nicht ab, und der Schreibfehler in der nächsten Zeile fällt auf."""
    leer = " " * anzahl
    zeilen = (f"tabelle = [{leer}impl]", f"rufe({leer}itest)", f"[{' ' * 800}impl=>req~a~1]", "[impl=>req~a~1]")
    befunde = befunde_zu_verweisen(tmp_path, {"src/a.py": "\n".join(zeilen)}, ("a",))
    assert [b.split(": ")[0] for b in befunde] == ["src/a.py:3", "src/a.py:4"]


# [utest~test_ungelesener_dateityp~1->req~KET-0015~2]
def test_ungelesener_dateityp(tmp_path):
    """Der Befund nennt die Einstellung, und mit ihr ist er weg und der Test zählt."""
    spec = stufen_spec(block("alarm", "MUST", "utest"))
    dateien = {
        "src/gut.py": f"# {verweis('utest~gut~1->req~alarm~1')}\n",
        "src/alarm.rb": f"# {verweis('utest~zu_warm~1->req~alarm~1')}\n",
        "src/Rakefile": f"\n# {verweis('utest~rake~1->req~alarm~1')}\n",
    }
    projekt = projekt_mit(tmp_path, spec, dateien)
    ergebnis = pruefung.pruefe_projekt(projekt, echtes_oft(projekt))
    text = "Verweis „{}“ wird nicht gelesen, weil „{}“ kein bekannter Dateityp ist. In nachweis.toml unter [trace] "
    assert sorted(ergebnis.befunde) == [
        "src/Rakefile:2: " + text.format(verweis("utest~rake~1->req~alarm~1"), "Rakefile")
        + 'weitere_dateitypen = ["Rakefile"] ergänzen',
        "src/alarm.rb:1: " + text.format(verweis("utest~zu_warm~1->req~alarm~1"), ".rb") + 'weitere_dateitypen = [".rb"] ergänzen',
    ]
    (projekt / "nachweis.toml").write_text('[trace]\nweitere_dateitypen = [".rb", "Rakefile"]\n', encoding="utf-8")
    assert pruefung.pruefe_projekt(projekt, echtes_oft(projekt)).befunde == []


# [utest~test_ungelesene_punktdatei~1->req~KET-0015~2]
def test_ungelesene_punktdatei(tmp_path):
    """Eine Datei, die mit einem Punkt beginnt, lässt sich nicht einstellen: Der Befund rät nicht dazu."""
    (befund,) = befunde_zu_verweisen(tmp_path, {"src/.env": f"# {verweis('impl->req~alarm~1')}\n"}, ("alarm",))
    assert befund.endswith("weil „.env“ kein bekannter Dateityp ist. In eine Datei setzen, die gelesen wird")


# [utest~test_muster_und_erwaehnungen_sind_kein_befund~1->req~KET-0015~2]
def test_muster_und_erwaehnungen_sind_kein_befund(tmp_path):
    zeilen = [
        "# [utest~<testname>~1->…] oder [utest~<testname>~1->req~<kurzname>~1], [impl->req~…~N]",
        "# [utest~alarm~1] belegt -> req~alarm~1",
        "# [utest~alarm~1] belegt req~alarm~1, (itest für req~alarm~1), (siehe utest, req~alarm~1)",
        "# (utest) -> req~alarm~1, [impl] req~alarm~1, utest~alarm~1->req~alarm~1",
        "# [utest~alarm~1, siehe req~alarm~1], [utest-alarm], (demo-start)",
        "# [utest~zu warm~1->req~fremd~1], [utest~zu warm~1->req~alarme~1], [utest~zu warm~1->req~alarm.x~1]",
        f"# [test~zu warm~1->req~alarm~1], {verweis('implizit->req~alarm~1')}, [siehe impl->req~alarm~1]",
        "if (impl->start() && meas[demo > start]) { (impl->start.x)(impl->start->y, impl->start::z); }",
        "knopf.on('klick', (demo => start(demo)));",
    ]
    namen = ("alarm", "start")
    assert befunde_zu_verweisen(tmp_path, {f"src/{i}.{e}": z for i, z in enumerate(zeilen) for e in ("cpp", "s")}, namen) == []


# [utest~test_schreibfehler_in_gelesener_textdatei~1->req~KET-0015~2]
def test_schreibfehler_in_gelesener_textdatei(tmp_path):
    """``CMakeLists.txt`` und was das Projekt ergänzt, ist keine Dokumentation."""
    inhalt = f"# {verweis('utest~zu warm~1->req~a~1')}\n# {verweis('utest~gut~1->req~a~1')}\n"
    dateien = {f"src/{name}": inhalt for name in ("CMakeLists.txt", "LIESMICH.md", "notiz.txt", "regeln.rst")}
    befunde = befunde_zu_verweisen(tmp_path, dateien, ("a",), ("notiz.txt", ".rst"))
    assert [b.split(": ")[0] for b in befunde] == ["src/CMakeLists.txt:1", "src/notiz.txt:1", "src/regeln.rst:1"]


# [utest~test_gelesene_verweise_sind_kein_befund~1->req~KET-0015~2]
def test_gelesene_verweise_sind_kein_befund(tmp_path):
    """Was OpenFastTrace liest, meldet niemand: jede erlaubte Schreibweise, Zeilen nach einem Seitenvorschub und Quellen
    mit ``./``, mit ganzem Weg und mit Umlauten im Ordner."""
    spec = stufen_spec(block("alarm", "MAY"), block("ton", "MAY"))
    drei = " ".join(verweis(v) for v in ("impl->req~alarm~1", "impl->req~ton~1", "impl->req~alarm~1"))
    dateien = {
        "src/a.py": f"a\x0c\n\x0b b \u2028 c\n# {verweis('utest~a~1->req~alarm~1')}\n# {drei}\n",
        "src/b.py": f"# {verweis(' utest~b.c-d_~12 -> req~alarm~1 ,req~ton~1 ')}\n# {verweis('utest~~1->req~alarm~1')}\n",
        "src/c.py": f"# {verweis('impl->req~alarm~1>>utest')}\n# [itest~zu warm~1->req~fremd~1],{verweis('itest ->req~ton~1')}\n",
        "grün/größe.py": f"# {verweis('utest~prüfe_größe~1->req~alarm~1')}\n",
        "ganz/d.py": f"# {verweis('utest~d~1->req~alarm~1')}\n",
        "einzeln.py": f"# {verweis('utest~e~1->req~alarm~1')}\n",
    }
    projekt = projekt_mit(tmp_path, spec, dateien)
    quellen = ["openspec/specs", "./src", "grün", (projekt / "ganz").as_posix(), "src/../einzeln.py"]
    (projekt / "nachweis.toml").write_text(f"[trace]\nquellen = {quellen}\n", encoding="utf-8")
    konfig = pruefung.lies_konfiguration(projekt)
    anforderungen = kennungen.sammle(projekt / "openspec/specs")
    with pruefung.trace_quellen(projekt, konfig, anforderungen, []) as gelesen:
        elemente = pruefung.lies_elemente(echtes_oft(projekt), gelesen)
    assert pruefung.ungelesene_verweise(projekt, quellen, anforderungen, elemente) == []
    assert len(pruefung.ungelesene_verweise(projekt, quellen, anforderungen, [])) == 11, "Gegenprobe: jeder ist gemeint"


# [utest~test_falscher_neben_richtigem_verweis~1->req~KET-0015~2]
def test_falscher_neben_richtigem_verweis(tmp_path):
    """Gleicher Test in derselben Zeile: Der richtige Verweis deckt den falschen nicht, egal wer zuerst steht."""
    gut, falsch = verweis("utest~a~1->req~alarm~1"), verweis("utest~a~1->req~ton")
    spec = stufen_spec(block("alarm", "MAY"), block("ton", "MAY"))
    projekt = projekt_mit(tmp_path, spec, {"src/a.py": f"# {gut}, {falsch}\n", "src/b.py": f"# {falsch.replace('~a', '~b')}{gut.replace('~a~', '~b~')}\n"})
    befunde = pruefung.pruefe_projekt(projekt, echtes_oft(projekt)).befunde
    assert [b.split("“")[0] for b in befunde if "Verweis" in b] == [
        f"src/a.py:1: Verweis „{falsch}", f"src/b.py:1: Verweis „{falsch.replace('~a', '~b')}"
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
