"""Mutationsvermerk: Berichte lesen, Umfang bestimmen, zählen, Vermerk schreiben und in der Matrix zeigen.

Die Berichte unter ``daten/mutation`` stammen aus echten Läufen vom 06.12.2026 (StrykerJS 10.1.1 mit vitest 5.1.2,
Mull 0.39.1 mit LLVM 18, mutmut 3.10.0), bereinigt um lokale Pfade.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from hilfen import anforderung_neu, echtes_oft, spec_md
from nachweis import generator, junit, mutation, oft

DATEN = Path(__file__).parent / "daten" / "mutation"


def verweis(inhalt: str) -> str:
    """Ein Verweis als Testdatum, nie wörtlich: OpenFastTrace liest Verweise auch aus Strings."""
    return "[" + inhalt + "]"


def stryker(name: str = "stryker-10.1.1.json") -> dict:
    return json.loads((DATEN / name).read_text(encoding="utf-8"))


def projekt_mit_quellen(wurzel: Path, bericht: dict) -> None:
    """Legt die Dateien an, deren Quelltext der Bericht enthält (Pfade relativ zum Projekt)."""
    for pfad, eintrag in {**bericht["files"], **bericht.get("testFiles", {})}.items():
        datei = wurzel / pfad.lstrip("/").removeprefix("work/")
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_text(eintrag["source"], encoding="utf-8", newline="\n")


def schreibe_bericht(wurzel: Path, bericht: dict, name: str = "bericht.json") -> Path:
    datei = wurzel / "berichte" / name
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps(bericht), encoding="utf-8")
    return datei


def lies(wurzel: Path, bericht: dict) -> mutation.Bericht:
    return mutation.lies_bericht(schreibe_bericht(wurzel, bericht), mutation.Dateien(wurzel))


# --- Berichte im offenen Format --------------------------------------------------------------------------------


# [utest~test_bericht_von_stryker~1->req~MUT-0001~1]
def test_bericht_von_stryker(tmp_path):
    bericht = stryker()
    projekt_mit_quellen(tmp_path, bericht)
    b = lies(tmp_path, bericht)
    assert b.werkzeug == "StrykerJS 10.1.1" and b.testgenau
    assert b.untersucht == {"src/klima.js"} and len(b.mutanten) == 13
    gross = next(m for m in b.mutanten if m.beschreibung == "EqualityOperator: t >= 28")
    assert (gross.datei, gross.zeile, gross.status) == ("src/klima.js", 3, mutation.SURVIVED)
    getoetet = [m for m in b.mutanten if m.status == mutation.KILLED]
    assert getoetet and all(m.erkannt_von for m in getoetet)
    assert ("klima.test.js", "alarm > meldet bei 30 Grad") in {t for m in getoetet for t in m.erreicht_von}


# [utest~test_bericht_von_mull~1->req~MUT-0001~1, req~MUT-0004~1]
def test_bericht_von_mull(tmp_path):
    bericht = json.loads((DATEN / "mull-0.39.1.json").read_text(encoding="utf-8"))
    projekt_mit_quellen(tmp_path, bericht)
    b = lies(tmp_path, bericht)
    assert b.werkzeug == "Mull 0.39.1" and not b.testgenau
    assert b.untersucht == {"src/regler.c"}, "/work/src/regler.c aus dem Container"
    assert sorted((m.zeile, m.beschreibung, m.status) for m in b.mutanten) == [
        (4, "cxx_lt_to_ge: >=", mutation.KILLED),
        (4, "cxx_lt_to_le: <=", mutation.SURVIVED),
        (5, "cxx_gt_to_ge: >=", mutation.SURVIVED),
        (5, "cxx_gt_to_le: <=", mutation.KILLED),
    ]
    assert all(m.erkannt_von is None and m.erreicht_von is None for m in b.mutanten)


# [utest~test_unvollstaendiger_bericht~1->req~MUT-0002~1]
def test_unvollstaendiger_bericht(tmp_path):
    bericht = stryker()
    projekt_mit_quellen(tmp_path, bericht)
    bericht["files"]["src/klima.js"]["mutants"][0]["status"] = "Pending"
    with pytest.raises(mutation.MutationFehler, match=r"bericht\.json: Mutant 5 in src/klima\.js hat den Status Pending"):
        lies(tmp_path, bericht)


# [utest~test_andere_hauptversion~1->req~MUT-0002~1]
def test_andere_hauptversion(tmp_path):
    bericht = stryker()
    bericht["schemaVersion"] = "2.0"
    with pytest.raises(mutation.MutationFehler, match="Schemaversion 2.0 – unterstützt ist Hauptversion 1"):
        lies(tmp_path, bericht)


# [utest~test_ort_oder_status_fehlt~1->req~MUT-0002~1]
@pytest.mark.parametrize("feld", ["location", "status"])
def test_ort_oder_status_fehlt(tmp_path, feld):
    bericht = stryker()
    projekt_mit_quellen(tmp_path, bericht)
    del bericht["files"]["src/klima.js"]["mutants"][2][feld]
    with pytest.raises(mutation.MutationFehler, match="Ort oder Status fehlt"):
        lies(tmp_path, bericht)


# [utest~test_unlesbarer_bericht~1->req~MUT-0002~1]
def test_unlesbarer_bericht(tmp_path):
    datei = tmp_path / "kaputt.json"
    datei.write_text("{", encoding="utf-8")
    with pytest.raises(mutation.MutationFehler, match="kaputt.json: Bericht nicht lesbar"):
        mutation.lies_bericht(datei, mutation.Dateien(tmp_path))


# [utest~test_mehrdeutiger_pfad~1->req~MUT-0004~1]
def test_mehrdeutiger_pfad(tmp_path):
    for ordner in ("a", "b"):
        (tmp_path / ordner).mkdir()
        (tmp_path / ordner / "regler.c").write_text("int x;\n", encoding="utf-8")
    with pytest.raises(mutation.MutationFehler, match="nicht eindeutig: a/regler.c, b/regler.c"):
        mutation.ordne_pfad("/work/regler.c", mutation.Dateien(tmp_path))


# [utest~test_pfad_ohne_passende_datei~1->req~MUT-0004~1]
def test_pfad_ohne_passende_datei(tmp_path):
    with pytest.raises(mutation.MutationFehler, match="passt zu keiner Datei"):
        mutation.ordne_pfad("/work/fehlt.c", mutation.Dateien(tmp_path))


# [utest~test_pfad_im_projekt_und_arbeitskopien~1->req~MUT-0004~1]
def test_pfad_im_projekt_und_arbeitskopien(tmp_path):
    for pfad in ("src/regler.c", ".stryker-tmp/sandbox-1/src/regler.c", "mutants/src/regler.c"):
        (tmp_path / pfad).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / pfad).write_text("int x;\n", encoding="utf-8")
    dateien = mutation.Dateien(tmp_path)
    assert mutation.ordne_pfad(str(tmp_path / "src" / "regler.c"), dateien) == "src/regler.c"
    assert mutation.ordne_pfad("/ci/build/src/regler.c", dateien) == "src/regler.c", "Arbeitskopien zählen nicht"


# [utest~test_datei_nach_dem_lauf_geaendert~1->req~MUT-0005~1]
def test_datei_nach_dem_lauf_geaendert(tmp_path):
    bericht = stryker()
    projekt_mit_quellen(tmp_path, bericht)
    (tmp_path / "src/klima.js").write_text("// geändert\n" + bericht["files"]["src/klima.js"]["source"], encoding="utf-8")
    b = lies(tmp_path, bericht)
    assert b.verworfen == ["src/klima.js"] and not b.mutanten and not b.untersucht


# [utest~test_nur_andere_zeilenenden~1->req~MUT-0005~1]
def test_nur_andere_zeilenenden(tmp_path):
    bericht = stryker()
    projekt_mit_quellen(tmp_path, bericht)
    quelltext = bericht["files"]["src/klima.js"]["source"]
    (tmp_path / "src/klima.js").write_bytes(quelltext.replace("\n", "\r\n").encode("utf-8"))
    b = lies(tmp_path, bericht)
    assert not b.verworfen and len(b.mutanten) == 13


# --- mutmut ------------------------------------------------------------------------------------------------------


def mutmut_projekt(wurzel: Path) -> Path:
    shutil.copytree(DATEN / "mutmut-3.10", wurzel, dirs_exist_ok=True)
    return wurzel / "mutants"


# [utest~test_mutmut_ergebnisse_eines_laufs~1->req~MUT-0003~1]
def test_mutmut_ergebnisse_eines_laufs(tmp_path):
    b = mutation.lies_mutmut(mutmut_projekt(tmp_path), tmp_path)
    assert b.werkzeug == "mutmut" and not b.testgenau and b.untersucht == {"src/temperaturlogger.py"}
    nach_zeile = {(m.zeile, m.beschreibung): m.status for m in b.mutanten}
    assert nach_zeile[(7, "return temperatur_grad > GRENZE_GRAD → return temperatur_grad >= GRENZE_GRAD")] == mutation.KILLED
    assert nach_zeile[(12, "return 0.0 → return 1.0")] == mutation.SURVIVED
    assert len(b.mutanten) == 8
    assert sum(m.status == mutation.SURVIVED for m in b.mutanten) == 2


# [utest~test_mutmut_fremder_aufbau~1->req~MUT-0003~1]
def test_mutmut_fremder_aufbau(tmp_path):
    ordner = mutmut_projekt(tmp_path)
    meta = ordner / "src" / "temperaturlogger.py.meta"
    daten = json.loads(meta.read_text(encoding="utf-8"))
    del daten["exit_code_by_key"]
    meta.write_text(json.dumps(daten), encoding="utf-8")
    with pytest.raises(mutation.MutationFehler, match="mutmut 3.10"):
        mutation.lies_mutmut(ordner, tmp_path)


# [utest~test_mutmut_ohne_ergebnisse~1->req~MUT-0003~1]
def test_mutmut_ohne_ergebnisse(tmp_path):
    (tmp_path / "mutants").mkdir()
    with pytest.raises(mutation.MutationFehler, match="keine Ergebnisse gefunden.*mutmut 3.10"):
        mutation.lies_mutmut(tmp_path / "mutants", tmp_path)


# [utest~test_mutmut_nicht_geprueft~1->req~MUT-0002~1]
def test_mutmut_nicht_geprueft(tmp_path):
    ordner = mutmut_projekt(tmp_path)
    meta = ordner / "src" / "temperaturlogger.py.meta"
    daten = json.loads(meta.read_text(encoding="utf-8"))
    daten["exit_code_by_key"]["temperaturlogger.x_alarm__mutmut_1"] = None
    meta.write_text(json.dumps(daten), encoding="utf-8")
    with pytest.raises(mutation.MutationFehler, match="x_alarm__mutmut_1 .* nicht geprüft"):
        mutation.lies_mutmut(ordner, tmp_path)


# --- Umfang ------------------------------------------------------------------------------------------------------

PYTHON = '''import dataclasses

# Verweis
@dataclasses.dataclass
class Wert:
    x: int = 0

    def doppelt(self) -> int:
        return 2 * self.x


def danach():
    pass
'''


# [utest~test_umfang_python_funktion_mit_dekorator~1->req~MUT-0006~1]
def test_umfang_python_funktion_mit_dekorator():
    assert mutation.umfang(PYTHON, ".py", 3) == (4, 9)
    assert mutation.umfang(PYTHON, ".py", 8) == (8, 9), "Methode in der Klasse"
    assert mutation.umfang(PYTHON, ".py", 9) == (9, 9), "Verweis am Zeilenende: die Anweisung dieser Zeile"


# [utest~test_umfang_anderer_dateityp~1->req~MUT-0006~1]
def test_umfang_anderer_dateityp():
    assert mutation.umfang("start:\n    mov r0, #1\n", ".s", 1) is None
    assert mutation.umfang("def kaputt(:\n", ".py", 1) is None


C = """/* Verweis */
int begrenze(int wert, int min, int max) {
    const char *text = "{ nicht zählen }"; // }
    char c = '}';
    /* { */
    if (wert < min) { return min; }
    return wert;
}

int danach(void);
"""


# [utest~test_umfang_c_funktion~1->req~MUT-0007~1]
def test_umfang_c_funktion():
    assert mutation.umfang(C, ".c", 1) == (2, 8)
    assert mutation.umfang(C, ".c", 9) == (10, 10), "Deklaration ohne Block bis zum Semikolon"
    assert mutation.umfang("#define GRENZE \\\n  28\nint x;\n", ".h", 1) == (1, 2), "Präprozessor mit Fortsetzung"


JS = """// Verweis
const alarm = (t) => t > 28;

it("meldet", () => {
  expect(alarm(30)).toBe(true);
})
it("schweigt", () => {
  expect(alarm(20)).toBe(false);
});

function f(x: { a: number }): number {
  return x.a;
}
"""


# [utest~test_umfang_pfeilfunktion_ohne_block~1->req~MUT-0007~1]
def test_umfang_pfeilfunktion_ohne_block():
    assert mutation.umfang(JS, ".js", 1) == (2, 2)
    assert mutation.umfang(JS, ".js", 3) == (4, 6), "Testaufruf ohne Semikolon endet mit der Zeile auf )"
    assert mutation.umfang(JS, ".ts", 7) == (7, 9)
    assert mutation.umfang(JS, ".ts", 10) == (11, 13), "Klammern in der Parameterliste beenden nichts"


# --- Zuordnung und Zählung ---------------------------------------------------------------------------------------


def element(kennung: str, datei: str = "", zeile: int = 0, abdeckungen=()) -> oft.Element:
    return oft.Element(kennung, datei, True, (), (), tuple(abdeckungen), zeile)


def abdeckung(art: str, name: str) -> oft.Abdeckung:
    return oft.Abdeckung(art, name, "1", True)


def klima_projekt(wurzel: Path, bericht: dict) -> tuple[list[oft.Element], mutation.Bericht]:
    """Anforderung alarm (Funktion ab Zeile 2, Test „Test ohne describe“ ab Zeile 14) und frost (Funktion ab Zeile 7,
    ohne Test). Im Bericht erkennt „Test ohne describe“ drei der fünf Mutanten von alarm, einer überlebt."""
    projekt_mit_quellen(wurzel, bericht)
    elemente = [
        element("req~alarm~1", abdeckungen=[abdeckung("impl", "alarm-1"), abdeckung("utest", "Test ohne describe")]),
        element("req~frost~1", abdeckungen=[abdeckung("impl", "frost-1")]),
        element("impl~alarm-1~1", "src/klima.js", 1),
        element("impl~frost-1~1", "src/klima.js", 6),
        element("utest~Test ohne describe~1", "test/klima.test.js", 14),
    ]
    return elemente, lies(wurzel, bericht)


def auswertung(wurzel: Path, elemente, berichte) -> dict[str, mutation.Auswertung]:
    quellen = mutation.Quelltexte(wurzel)
    return {a.kennung: a for a in mutation.werte_aus(berichte, mutation.stellen(elemente, wurzel), quellen)}


# [utest~test_erkannt_nur_von_fremden_tests~1->req~MUT-0008~1, req~MUT-0009~1]
def test_erkannt_nur_von_fremden_tests(tmp_path):
    elemente, b = klima_projekt(tmp_path, stryker())
    a = auswertung(tmp_path, elemente, [b])["req~alarm~1"]
    assert a.zuordnung == mutation.TESTS_DER_ANFORDERUNG
    # Mutant 1 (Bedingung immer wahr) erkennt nur „schweigt bei 20 Grad“, ein Test einer anderen Anforderung.
    assert (a.gueltig, a.erkannt) == (5, 3)
    assert sorted((n["beschreibung"], n["grund"]) for n in a.nicht_erkannt) == [
        ("ConditionalExpression: true", mutation.FREMD),
        ("EqualityOperator: t >= 28", mutation.UEBERLEBT),
    ]


# [utest~test_tests_der_anforderung_erkennen~1->req~MUT-0008~1]
def test_tests_der_anforderung_erkennen(tmp_path):
    elemente, b = klima_projekt(tmp_path, stryker())
    elemente[0] = element(
        "req~alarm~1", abdeckungen=[abdeckung("impl", "alarm-1"), abdeckung("utest", "alarm > meldet bei 30 Grad"),
                                    abdeckung("utest", "alarm > schweigt bei 20 Grad")]
    )
    elemente += [
        element("utest~alarm > meldet bei 30 Grad~1", "test/klima.test.js", 5),
        element("utest~alarm > schweigt bei 20 Grad~1", "test/klima.test.js", 9),
    ]
    a = auswertung(tmp_path, elemente, [b])
    assert (a["req~alarm~1"].gueltig, a["req~alarm~1"].erkannt) == (5, 4)
    assert [(n["zeile"], n["grund"]) for n in a["req~alarm~1"].nicht_erkannt] == [(3, mutation.UEBERLEBT)]
    frost = a["req~frost~1"]
    assert (frost.gueltig, frost.erkannt) == (8, 0) and {n["grund"] for n in frost.nicht_erkannt} == {mutation.UNERREICHT}


# [utest~test_bericht_ohne_vollstaendige_testangaben~1->req~MUT-0009~1]
def test_bericht_ohne_vollstaendige_testangaben(tmp_path):
    bericht = stryker()
    bericht["config"]["disableBail"] = False
    elemente, b = klima_projekt(tmp_path, bericht)
    assert not b.testgenau
    a = auswertung(tmp_path, elemente, [b])["req~alarm~1"]
    assert a.zuordnung == mutation.TESTSUITE
    assert (a.gueltig, a.erkannt) == (5, 4), "jeder erkannte Mutant zählt, auch der von „schweigt bei 20 Grad“"


# [utest~test_wechselnde_testnummern~1->req~MUT-0009~1]
def test_wechselnde_testnummern(tmp_path):
    eins, zwei = stryker(), stryker("stryker-10.1.1-zwei-testdateien.json")
    ids = {name: [t["id"] for t in b["testFiles"]["test/klima.test.js"]["tests"] if t["name"] == "alarm > meldet bei 30 Grad"]
           for name, b in (("eins", eins), ("zwei", zwei))}
    assert ids == {"eins": ["0"], "zwei": ["3"]}, "dieselbe Prüfung, andere Nummer"
    projekt_mit_quellen(tmp_path, zwei)
    b1, b2 = lies(tmp_path, eins), lies(tmp_path, zwei)
    erkannt = lambda b: {t for m in b.mutanten if m.erkannt_von for t in m.erkannt_von}  # noqa: E731
    assert ("klima.test.js", "alarm > meldet bei 30 Grad") in erkannt(b1) & erkannt(b2)


# [utest~test_ungueltiger_mutant~1->req~MUT-0008~1]
def test_ungueltiger_mutant(tmp_path):
    bericht = stryker()
    for m in bericht["files"]["src/klima.js"]["mutants"]:
        if m["location"]["start"]["line"] <= 4:
            m["status"] = "CompileError"
    elemente, b = klima_projekt(tmp_path, bericht)
    a = auswertung(tmp_path, elemente, [b])["req~alarm~1"]
    assert (a.gueltig, a.erkannt, a.nicht_erkannt, a.ohne_mutanten) == (0, 0, [], [])


# [utest~test_timeout_gilt_als_erkannt~1->req~MUT-0008~1]
def test_timeout_gilt_als_erkannt():
    eigen, fremd = ("a.test.js", "eigen"), ("a.test.js", "fremd")
    m = mutation.Mutant("a.js", 1, "x", mutation.TIMEOUT, erkannt_von=(), erreicht_von=(eigen,))
    assert mutation.bewerte_mutant(m, {eigen}) is None
    assert mutation.bewerte_mutant(m, {fremd}) == mutation.FREMD
    assert mutation.bewerte_mutant(m, None) is None


# [utest~test_funktion_ohne_mutierbaren_ausdruck~1->req~MUT-0014~1]
def test_funktion_ohne_mutierbaren_ausdruck(tmp_path):
    ordner = mutmut_projekt(tmp_path)
    b = mutation.lies_mutmut(ordner, tmp_path)
    elemente = [
        element("req~format~1", abdeckungen=[abdeckung("impl", "f")]),
        element("req~mittel~1", abdeckungen=[abdeckung("impl", "m")]),
        element("impl~f~1", "src/temperaturlogger.py", 16),  # formatiere: f-String, mutmut bildet nichts
        element("impl~m~1", "src/temperaturlogger.py", 10),
    ]
    a = auswertung(tmp_path, elemente, [b])
    assert [(s.datei, s.zeile) for s in a["req~format~1"].ohne_mutanten] == [("src/temperaturlogger.py", 16)]
    assert a["req~format~1"].gueltig == 0
    assert (a["req~mittel~1"].gueltig, a["req~mittel~1"].erkannt) == (4, 3)


# --- Vermerk -----------------------------------------------------------------------------------------------------


def git_stub(args):
    return subprocess.CompletedProcess(args, 0, {"rev-parse": "abc123\n", "status": "", "describe": "", "tag": ""}[args[0]], "")


# [utest~test_vermerk_nach_einem_lauf~1->req~MUT-0010~1]
def test_vermerk_nach_einem_lauf(tmp_path):
    elemente, b = klima_projekt(tmp_path, stryker())
    auswertungen = mutation.werte_aus([b], mutation.stellen(elemente, tmp_path), mutation.Quelltexte(tmp_path))
    daten = mutation.vermerk(auswertungen, [b.werkzeug], "abc123", "2026-12-07T02:00:00+01:00", "1.2.0")
    datei = tmp_path / "nachweise" / "mutation.json"
    mutation.schreibe_vermerk(daten, datei)
    gelesen = mutation.lies_vermerk(datei)
    assert gelesen == daten
    assert gelesen["commit"] == "abc123" and gelesen["werkzeuge"] == ["StrykerJS 10.1.1"]
    alarm = gelesen["anforderungen"]["req~alarm~1"]
    assert set(alarm) == {
        "zuordnung", "gueltig", "erkannt", "nicht_erkannt", "ohne_mutanten", "nicht_bestimmt", "nicht_untersucht",
        "pruefsummen",
    }
    assert [p[:2] for p in alarm["pruefsummen"]] == [["impl", "src/klima.js"], ["utest", "test/klima.test.js"]]


# [utest~test_lange_zeile~1->req~MUT-0011~1]
def test_lange_zeile(tmp_path):
    bericht = stryker()
    lang = "x" * 200
    bericht["files"]["src/klima.js"]["mutants"][0]["replacement"] = lang
    projekt_mit_quellen(tmp_path, bericht)
    b = lies(tmp_path, bericht)
    beschreibung = next(m.beschreibung for m in b.mutanten if m.beschreibung.startswith("BlockStatement"))
    assert len(beschreibung) == mutation.BESCHREIBUNG_MAX and beschreibung.endswith("…")
    elemente, _ = klima_projekt(tmp_path, bericht)
    auswertungen = mutation.werte_aus([b], mutation.stellen(elemente, tmp_path), mutation.Quelltexte(tmp_path))
    text = json.dumps(mutation.vermerk(auswertungen, [], "c", "z", "1.2.0"), ensure_ascii=False)
    assert lang not in text and "function frost" not in text, "kein Quelltext im Vermerk"


# --- Matrix ------------------------------------------------------------------------------------------------------


def matrixtext(wurzel: Path, daten: dict, elemente, kennung: str) -> str:
    stellen = mutation.stellen(elemente, wurzel)[kennung]
    return mutation.matrixtext(daten, kennung, stellen, mutation.Quelltexte(wurzel), "nachweise/mutation.json")


def klima_vermerk(wurzel: Path) -> tuple[list[oft.Element], dict]:
    elemente, b = klima_projekt(wurzel, stryker())
    auswertungen = mutation.werte_aus([b], mutation.stellen(elemente, wurzel), mutation.Quelltexte(wurzel))
    return elemente, mutation.vermerk(auswertungen, [b.werkzeug], "abc", "2026-12-07T02:00:00+01:00", "1.2.0")


# [utest~test_ueberlebender_mutant_in_der_matrix~1->req~MUT-0012~2]
def test_ueberlebender_mutant_in_der_matrix(tmp_path):
    elemente, daten = klima_vermerk(tmp_path)
    text = matrixtext(tmp_path, daten, elemente, "req~alarm~1")
    assert text.startswith("3 von 5 erkannt (Tests der Anforderung, Lauf vom 2026-12-07)")
    assert "nicht erkannt: src/klima.js:3 EqualityOperator: t >= 28 – überlebt" in text
    assert "nicht erkannt: src/klima.js:3 ConditionalExpression: true – nur von anderen Tests erkannt" in text


def _nicht_erkannt(zeile: int, grund: str) -> dict:
    return {"datei": "src/klima.js", "zeile": zeile, "beschreibung": f"m{zeile}", "grund": grund}


# [utest~test_viele_nicht_erkannte_mutanten~1->req~MUT-0012~2]
def test_viele_nicht_erkannte_mutanten(tmp_path):
    elemente, daten = klima_vermerk(tmp_path)
    viele = [_nicht_erkannt(z, mutation.UNERREICHT) for z in (300, 9, 40)]
    viele += [_nicht_erkannt(1, mutation.FREMD)]  # niedrigste Zeile, aber nach den überlebenden
    viele += [_nicht_erkannt(z, mutation.UEBERLEBT) for z in range(2, 206)]
    assert len(viele) == 208
    daten["anforderungen"]["req~alarm~1"]["nicht_erkannt"] = viele
    stellen = mutation.stellen(elemente, tmp_path)["req~alarm~1"]
    teile = mutation.matrixtext(daten, "req~alarm~1", stellen, mutation.Quelltexte(tmp_path), "pruef/mutation.json").split(" | ")
    assert teile[0].startswith("3 von 5 erkannt"), "Kopf unverändert, nicht veraltet"
    assert teile[1:] == [
        "nicht erkannt: src/klima.js:9 m9 – von keinem Test erreicht",
        "nicht erkannt: src/klima.js:40 m40 – von keinem Test erreicht",
        "nicht erkannt: src/klima.js:300 m300 – von keinem Test erreicht",
        "nicht erkannt: src/klima.js:2 m2 – überlebt",
        "nicht erkannt: src/klima.js:3 m3 – überlebt",
        "… und 203 weitere nicht erkannt, vollständig in pruef/mutation.json",
    ]


def test_genau_fuenf_ohne_hinweis_auf_weitere(tmp_path):
    elemente, daten = klima_vermerk(tmp_path)
    daten["anforderungen"]["req~alarm~1"]["nicht_erkannt"] = [_nicht_erkannt(z, mutation.UEBERLEBT) for z in range(1, 6)]
    text = matrixtext(tmp_path, daten, elemente, "req~alarm~1")
    assert text.count("nicht erkannt: ") == 5 and "weitere" not in text


# [utest~test_anforderung_ohne_untersuchung~1->req~MUT-0012~2, req~MUT-0006~1]
def test_anforderung_ohne_untersuchung(tmp_path):
    elemente, daten = klima_vermerk(tmp_path)
    (tmp_path / "src/start.s").write_text("start:\n  nop\n", encoding="utf-8")
    (tmp_path / "src/anders.js").write_text("export const x = 1;\n", encoding="utf-8")
    elemente += [
        element("req~start~1", abdeckungen=[abdeckung("impl", "s")]),
        element("req~anders~1", abdeckungen=[abdeckung("impl", "a")]),
        element("req~ohne~1", abdeckungen=[abdeckung("meas", "mp")]),
        element("impl~s~1", "src/start.s", 1),
        element("impl~a~1", "src/anders.js", 1),
    ]
    assert matrixtext(tmp_path, daten, elemente, "req~start~1") == "Umfang nicht bestimmt: src/start.s:1"
    assert matrixtext(tmp_path, daten, elemente, "req~anders~1") == "nicht untersucht"
    assert matrixtext(tmp_path, daten, elemente, "req~ohne~1") == "", "ohne Code keine Angabe"


# [utest~test_veralteter_vermerk~1->req~MUT-0013~1]
@pytest.mark.parametrize(
    "aenderung, veraltet",
    [
        (lambda w: (w / "src/klima.js").write_text((w / "src/klima.js").read_text("utf-8").replace("t > 28", "t > 29"), "utf-8"), True),
        (lambda w: (w / "test/klima.test.js").write_text((w / "test/klima.test.js").read_text("utf-8") + "\n// neu\n", "utf-8"), False),
        (lambda w: None, False),
    ],
    ids=["funktion-geaendert", "andere-stelle-der-testdatei", "unveraendert"],
)
def test_veralteter_vermerk(tmp_path, aenderung, veraltet):
    elemente, daten = klima_vermerk(tmp_path)
    aenderung(tmp_path)
    assert matrixtext(tmp_path, daten, elemente, "req~alarm~1").startswith("veraltet") == veraltet


# [utest~test_test_geaendert~1->req~MUT-0013~1]
def test_test_geaendert(tmp_path):
    elemente, daten = klima_vermerk(tmp_path)
    datei = tmp_path / "test/klima.test.js"
    text = datei.read_text(encoding="utf-8")
    datei.write_text(text.replace("expect(alarm(29))", "expect(alarm(31))"), encoding="utf-8")
    assert matrixtext(tmp_path, daten, elemente, "req~alarm~1").startswith("veraltet")


# [utest~test_funktion_verschoben~1->req~MUT-0013~1]
def test_funktion_verschoben(tmp_path):
    elemente, daten = klima_vermerk(tmp_path)
    datei = tmp_path / "src/klima.js"
    datei.write_text("// zwei\n// neue Zeilen\n" + datei.read_text(encoding="utf-8"), encoding="utf-8")
    elemente[2] = element("impl~alarm-9~1", "src/klima.js", 3)  # OpenFastTrace vergibt nach dem Verschieben einen neuen Namen
    elemente[0] = element("req~alarm~1", abdeckungen=[abdeckung("impl", "alarm-9"), abdeckung("utest", "Test ohne describe")])
    assert matrixtext(tmp_path, daten, elemente, "req~alarm~1").startswith("3 von 5 erkannt")


# [utest~test_neue_revision~1->req~MUT-0013~1]
def test_neue_revision(tmp_path):
    elemente, daten = klima_vermerk(tmp_path)
    elemente[0] = element("req~alarm~2", abdeckungen=[abdeckung("impl", "alarm-1")])
    assert matrixtext(tmp_path, daten, elemente, "req~alarm~2") == "veraltet: Lauf vom 2026-12-07 galt Revision 1"


# --- Arbeitskopien -----------------------------------------------------------------------------------------------


# [utest~test_liegengebliebene_arbeitskopie~1->req~MAT-0014~1]
def test_liegengebliebene_arbeitskopie(tmp_path):
    datei = tmp_path / "junit.xml"
    datei.write_text(
        "<testsuites><testsuite>"
        '<testcase classname="test/klima.test.js" name="meldet"/>'
        '<testcase classname=".stryker-tmp/sandbox-A95eZ4/test/klima.test.js" name="meldet"><failure/></testcase>'
        '<testcase classname="tests.test_logger" name="test_erfasst"/>'
        '<testcase classname="mutants.tests.test_logger" name="test_erfasst"><failure/></testcase>'
        "</testsuite></testsuites>",
        encoding="utf-8",
    )
    ergebnisse = junit.lies([datei])
    assert ergebnisse.uebergangen == 2 and len(ergebnisse) == 2
    assert ergebnisse.finde("meldet").status == junit.BESTANDEN
    treffer = ergebnisse.finde("test_erfasst")
    assert isinstance(treffer, junit.TestErgebnis) and treffer.gruppe == "tests.test_logger"


# --- Zusammenspiel mit OpenFastTrace und Matrix -----------------------------------------------------------------


# [utest~test_befehl_mutation_und_matrix~1->req~MUT-0010~1, req~MUT-0012~2, req~MUT-0001~1]
def test_befehl_mutation_und_matrix(tmp_path):
    """mutmut-Ergebnis, echtes OpenFastTrace: Vermerk schreiben, Matrix zeigt ihn, Ergebnis bleibt."""
    mutmut_projekt(tmp_path)
    quelle = tmp_path / "src/temperaturlogger.py"
    zeilen = quelle.read_text(encoding="utf-8").split("\n")
    zeilen[5] += "  # " + verweis("impl->req~alarm~1")  # am Zeilenende, damit die Zeilen von mutmut stimmen
    quelle.write_text("\n".join(zeilen), encoding="utf-8")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_t.py").write_text(
        "# " + verweis("utest~test_alarm~1->req~alarm~1") + "\ndef test_alarm():\n    assert True\n", encoding="utf-8"
    )
    (tmp_path / "openspec/specs/t").mkdir(parents=True)
    (tmp_path / "openspec/specs/t/spec.md").write_text(spec_md(anforderung_neu("req~alarm~1", "Alarm")), encoding="utf-8")
    (tmp_path / "nachweis.toml").write_text('[mutation]\nmutmut = ["mutants"]\n', encoding="utf-8")
    (tmp_path / "junit.xml").write_text('<testsuite><testcase classname="tests.test_t" name="test_alarm"/></testsuite>', encoding="utf-8")

    lauf = generator.mutationsvermerk(tmp_path, echtes_oft(tmp_path), git_stub)
    assert lauf.datei == tmp_path / "nachweise" / "mutation.json" and lauf.datei.is_file()
    eintrag = lauf.vermerk["anforderungen"]["req~alarm~1"]
    assert (eintrag["gueltig"], eintrag["erkannt"], eintrag["zuordnung"]) == (1, 1, mutation.TESTSUITE)

    m = generator.erzeuge(tmp_path, echtes_oft(tmp_path), git_stub, [tmp_path / "junit.xml"])
    zeile = m.zeilen[0]
    assert zeile.ergebnis == "erfüllt" and zeile.mutation.startswith("1 von 1 erkannt (gesamte Testsuite, Lauf vom ")


# [utest~test_ohne_vermerkdatei~1->req~MUT-0012~2]
def test_ohne_vermerkdatei(tmp_path):
    def oft_lauf(args):
        return subprocess.CompletedProcess(args, 0, "<specdocument/>", "")

    (tmp_path / "openspec/specs").mkdir(parents=True)
    (tmp_path / "junit.xml").write_text("<testsuite/>", encoding="utf-8")
    m = generator.erzeuge(tmp_path, oft_lauf, git_stub, [tmp_path / "junit.xml"])
    assert all(z.mutation == "" for z in m.zeilen)


# [utest~test_ueberlebende_aendern_den_rueckgabewert_nicht~1->req~MUT-0010~1]
def test_ueberlebende_aendern_den_rueckgabewert_nicht(tmp_path, monkeypatch, capsys):
    from nachweis import __main__ as befehl

    def lauf(*args, **kwargs):
        return generator.Mutationslauf(
            {"commit": "abc", "werkzeuge": ["mutmut"], "anforderungen": {}}, tmp_path / "v.json",
            [mutation.Auswertung("req~a~1", mutation.TESTSUITE, 2, 0, [{"datei": "a.py", "zeile": 1, "beschreibung": "x", "grund": "überlebt"}] * 2)],
        )

    monkeypatch.setattr(generator, "mutationsvermerk", lauf)
    monkeypatch.setattr(befehl, "_oft_lauf", lambda wurzel: None)
    assert befehl.main(["mutation", "--wurzel", str(tmp_path), "--mutmut", "mutants"]) == 0
    assert "req~a~1: 0 von 2 erkannt" in capsys.readouterr().out


def test_ausgabe_des_befehls_gekuerzt(tmp_path, monkeypatch, capsys):
    from nachweis import __main__ as befehl

    sieben = [{"datei": "a.py", "zeile": z, "beschreibung": "x", "grund": mutation.UEBERLEBT} for z in range(1, 8)]

    def lauf(*args, **kwargs):
        return generator.Mutationslauf(
            {"commit": "abc", "werkzeuge": ["mutmut"], "anforderungen": {}}, tmp_path / "nachweise" / "mutation.json",
            [mutation.Auswertung("req~a~1", mutation.TESTSUITE, 7, 0, sieben)],
        )

    monkeypatch.setattr(generator, "mutationsvermerk", lauf)
    monkeypatch.setattr(befehl, "_oft_lauf", lambda wurzel: None)
    assert befehl.main(["mutation", "--wurzel", str(tmp_path), "--mutmut", "mutants"]) == 0
    ausgabe = capsys.readouterr().out
    assert ausgabe.count("nicht erkannt: a.py:") == 5 and "a.py:6 " not in ausgabe
    assert "    … und 2 weitere nicht erkannt, vollständig in nachweise/mutation.json" in ausgabe


# [utest~test_fehlerhafter_dateieintrag_ist_eingabefehler~1->req~MUT-0002~1]
@pytest.mark.parametrize("eintrag", [None, 5, []])
def test_fehlerhafter_dateieintrag_ist_eingabefehler(tmp_path, monkeypatch, capsys, eintrag):
    from nachweis import __main__ as befehl

    bericht = stryker()
    projekt_mit_quellen(tmp_path, bericht)
    bericht["files"]["src/klima.js"] = eintrag
    (tmp_path / "bericht.json").write_text(json.dumps(bericht), encoding="utf-8")
    monkeypatch.setattr(befehl, "_oft_lauf", lambda wurzel: lambda args: subprocess.CompletedProcess(args, 0, "", ""))
    assert befehl.main(["mutation", "--wurzel", str(tmp_path), "--bericht", str(tmp_path / "bericht.json")]) == 2
    fehler = capsys.readouterr().err
    assert "bericht.json: Bericht nicht lesbar: Der Eintrag zu src/klima.js" in fehler and "Traceback" not in fehler
    assert not (tmp_path / "nachweise").exists()


# [utest~test_ohne_ergebnisse_ist_eingabefehler~1->req~MUT-0002~1]
def test_ohne_ergebnisse_ist_eingabefehler(tmp_path, capsys):
    from nachweis import __main__ as befehl

    assert befehl.main(["mutation", "--wurzel", str(tmp_path)]) == 2
    assert "Keine Mutationsergebnisse angegeben" in capsys.readouterr().err
