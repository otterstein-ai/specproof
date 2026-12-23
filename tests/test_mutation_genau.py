"""Mutationsvermerk im Einzelnen: vollständige Meldungen, Grenzfälle der Berichte und des Umfangs (#24).

Die Tests vergleichen möglichst das ganze Ergebnis. ``test_mutation.py`` zeigt dieselben Funktionen an echten Läufen.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from nachweis import junit, mutation, oft

AUFBAU = " – unterstützt ist der Aufbau von mutmut 3.10"


def lege_an(wurzel: Path, *pfade: str, inhalt: str = "int x;\n") -> None:
    for pfad in pfade:
        (wurzel / pfad).parent.mkdir(parents=True, exist_ok=True)
        (wurzel / pfad).write_text(inhalt, encoding="utf-8", newline="\n")


def meldung(aufruf) -> str:
    with pytest.raises(mutation.MutationFehler) as fehler:
        aufruf()
    return str(fehler.value)


# --- Pfade -------------------------------------------------------------------------------------------------------


# [utest~test_arbeitskopien_in_jeder_tiefe~1->req~MUT-0004~1]
def test_arbeitskopien_in_jeder_tiefe(tmp_path):
    lege_an(tmp_path, "venv", "src/a.c", "mutants/a.c", "x/y/mutants/a.c", "node_modules/p/q/a.c")
    assert mutation.Dateien(tmp_path).liste() == ["src/a.c", "venv"], "eine Datei namens venv ist keine Arbeitskopie"


# [utest~test_pfade_aus_berichten~1->req~MUT-0004~1]
@pytest.mark.parametrize(
    "pfad, wurzel_im_bericht, erwartet",
    [
        ("a/regler.c", "", "a/regler.c"),  # x/a/regler.c endet gleich, der Pfad im Projekt geht vor
        ("regler.c", "/ci/b", "b/regler.c"),
        ("regler.c", "/ci/b/", "b/regler.c"),
        ("regler.c", "C:\\ci\\b", "b/regler.c"),
        ("/ci/b//regler.c", "", "b/regler.c"),
        ("/ci/x/a/regler.c", "/andere/b", "x/a/regler.c"),
        ("b\\regler.c", "", "b/regler.c"),
        ("a/regler.c", "/", "a/regler.c"),
        ("regler.c", "b/MAX", "b/MAX/regler.c"),
    ],
)
def test_pfade_aus_berichten(tmp_path, pfad, wurzel_im_bericht, erwartet):
    lege_an(tmp_path, "a/regler.c", "b/regler.c", "x/a/regler.c", "b/MAX/regler.c")
    assert mutation.ordne_pfad(pfad, mutation.Dateien(tmp_path), wurzel_im_bericht) == erwartet


# [utest~test_absoluter_pfad_im_projekt~1->req~MUT-0004~1]
def test_absoluter_pfad_im_projekt(tmp_path, monkeypatch):
    lege_an(tmp_path, "a/regler.c", "x/a/regler.c")
    monkeypatch.chdir(tmp_path)  # unter Windows bestimmt der Arbeitsordner das Laufwerk
    ohne_laufwerk = tmp_path.as_posix().removeprefix(tmp_path.drive)
    dateien = mutation.Dateien(tmp_path)
    assert mutation.ordne_pfad("a/regler.c", dateien) == "a/regler.c"
    assert mutation.ordne_pfad(f"{tmp_path.as_posix()}/a/regler.c", dateien, "/ci/x") == "a/regler.c"
    assert mutation.ordne_pfad(f"{ohne_laufwerk}/a/regler.c", dateien, "/ci/x") == "a/regler.c"
    assert mutation.ordne_pfad("regler.c", dateien, f"{ohne_laufwerk}/a") == "a/regler.c"


# --- Berichte im offenen Format ------------------------------------------------------------------------------------


def lies(wurzel: Path, bericht: object) -> mutation.Bericht:
    datei = wurzel / "bericht.json"
    datei.write_text(json.dumps(bericht, ensure_ascii=False), encoding="utf-8")
    return mutation.lies_bericht(datei, mutation.Dateien(wurzel))


def mutant(zeile: int = 1, status: str = "Survived", **angaben) -> dict:
    return {"id": "1", "location": {"start": {"line": zeile}}, "status": status, "mutatorName": "Art", **angaben}


# [utest~test_unbrauchbare_berichte_im_wortlaut~1->req~MUT-0002~1]
@pytest.mark.parametrize(
    "bericht, text",
    [
        ([], "kein Bericht im Format mutation-testing-report-schema (files fehlt)"),
        ({"files": []}, "kein Bericht im Format mutation-testing-report-schema (files fehlt)"),
        ({"files": {}}, "Schemaversion (keine) – unterstützt ist Hauptversion 1"),
        ({"schemaVersion": "1", "files": {"a.c": {"mutants": [7]}}}, "Mutant ? in a.c: Ort oder Status fehlt"),
        ({"schemaVersion": "1", "files": {"a.c": {"mutants": [{"status": "Killed"}]}}}, "Mutant ? in a.c: Ort oder Status fehlt"),
        ({"schemaVersion": "1", "files": {"a.c": {"mutants": [mutant(status="Neu")]}}}, "Mutant 1 in a.c: unbekannter Status Neu"),
        *(({"schemaVersion": "1", "files": {"a.c": eintrag}}, "Bericht nicht lesbar: Der Eintrag zu a.c hat nicht den erwarteten Aufbau")
          for eintrag in (None, 7, [], "x", {"mutants": None}, {"mutants": 7}, {"mutants": {}})),
        *(({"schemaVersion": "1", "files": {"a.c": {"mutants": [{**mutant(), "location": ort}]}}}, "Mutant 1 in a.c: Ort oder Status fehlt")
          for ort in (None, 7, {"start": None}, {"start": [1]})),
    ],
)
def test_unbrauchbare_berichte_im_wortlaut(tmp_path, bericht, text):
    lege_an(tmp_path, "a.c")
    assert meldung(lambda: lies(tmp_path, bericht)) == f"{tmp_path / 'bericht.json'}: {text}"


# [utest~test_bericht_mit_unvollstaendigen_angaben~1->req~MUT-0001~1, req~MUT-0009~1]
def test_bericht_mit_unvollstaendigen_angaben(tmp_path):
    """Angaben neben Ort und Status dürfen fehlen; ohne Testangaben zählt die gesamte Testsuite."""
    lege_an(tmp_path, "a.c", "b/c.c", "x/c.c")
    bericht = {
        "schemaVersion": "1.7", "projectRoot": "/ci/b", "framework": "ohne", "config": ["x"], "testFiles": [],
        "files": {
            "c.c": {},
            "/ci/a.c": {"mutants": [mutant(), mutant(2, replacement=""), mutant(3, replacement=5), mutant(4, "Killed", replacement="ü")]},
        },
    }
    del bericht["files"]["/ci/a.c"]["mutants"][0]["mutatorName"]
    b = lies(tmp_path, bericht)
    assert (b.quelle, b.werkzeug, b.testgenau) == (str(tmp_path / "bericht.json"), "unbekanntes Werkzeug", False)
    assert (b.untersucht, b.verworfen) == ({"a.c", "b/c.c"}, [])
    assert b.mutanten == [
        mutation.Mutant("a.c", 1, "", "Survived"), mutation.Mutant("a.c", 2, "Art", "Survived"),
        mutation.Mutant("a.c", 3, "Art", "Survived"), mutation.Mutant("a.c", 4, "Art: ü", "Killed"),
    ]
    assert lies(tmp_path, {**bericht, "framework": {"name": "Werkzeug"}}).werkzeug == "Werkzeug"
    assert not lies(tmp_path, {**bericht, "testFiles": {}}).testgenau
    assert not lies(tmp_path, {**bericht, "config": {"disableBail": True}}).testgenau


# [utest~test_tests_im_bericht~1->req~MUT-0009~1]
def test_tests_im_bericht(tmp_path):
    lege_an(tmp_path, "a.c")
    b = lies(tmp_path, {
        "schemaVersion": "1", "config": {"disableBail": True},
        "testFiles": {"t\\a.test.js": {"tests": [{"id": 1, "name": "meldet"}, {"id": "2"}]}, "leer.js": {}, "kaputt.js": None,
                      "ohne.js": {"tests": None}, "fremd.js": {"tests": [7, {"id": 3, "name": "danach"}]}},
        "files": {"a.c": {"mutants": [mutant(status="Killed", killedBy=["1", 2, "9"], coveredBy=[1]), mutant(killedBy="1")]}},
    })
    assert b.testgenau
    assert list(b.tests) == [
        junit.TestErgebnis("meldet", junit.BESTANDEN, "", "a.test.js"), junit.TestErgebnis("", junit.BESTANDEN, "", "a.test.js"),
        junit.TestErgebnis("danach", junit.BESTANDEN, "", "fremd.js"),
    ]
    assert [(m.erkannt_von, m.erreicht_von) for m in b.mutanten] == [
        ((("a.test.js", "meldet"), ("a.test.js", "")), (("a.test.js", "meldet"),)), (None, ()),
    ]


# [utest~test_nur_die_geaenderte_datei_faellt_weg~1->req~MUT-0005~1]
def test_nur_die_geaenderte_datei_faellt_weg(tmp_path):
    lege_an(tmp_path, "a.c", "b.c", "x/a.c", inhalt="int x;\nint y;\n")
    b = lies(tmp_path, {"schemaVersion": "1", "files": {
        "a.c": {"source": "int alt;\n", "mutants": [mutant()]}, "b.c": {"source": "int x;\rint y;\r\n", "mutants": [mutant(2)]},
    }})
    assert (b.verworfen, b.untersucht, [m.datei for m in b.mutanten]) == (["a.c"], {"b.c"}, ["b.c"])


# [utest~test_laenge_der_beschreibung~1->req~MUT-0011~1]
def test_laenge_der_beschreibung(tmp_path):
    lege_an(tmp_path, "a.c")
    b = lies(tmp_path, {"schemaVersion": "1", "files": {"a.c": {"mutants": [mutant(replacement="x" * 115), mutant(replacement="x" * 116)]}}})
    assert [m.beschreibung for m in b.mutanten] == ["Art: " + "x" * 115, "Art: " + "x" * 114 + "…"]


# --- mutmut ------------------------------------------------------------------------------------------------------


def mutmut_ordner(wurzel: Path, name: str = "a.py", codes: dict | None = None, orte: dict | None = None, spans: object = None, kopie: str = "") -> Path:
    """Arbeitsordner wie von mutmut 3.10, mit den angegebenen Ergebnissen für eine Datei."""
    ordner = wurzel / "mutants"
    ordner.mkdir(exist_ok=True)
    lege_an(wurzel, name)
    (ordner / "mutmut-stats.json").write_text('{"tests_by_mangled_function_name": {}}', encoding="utf-8")
    codes = {} if codes is None else codes
    orte = {k: [1, 1] for k in codes} if orte is None else orte
    (ordner / f"{name}.meta").write_text(json.dumps({"exit_code_by_key": codes, "source_span_by_key": orte}, ensure_ascii=False), encoding="utf-8")
    if spans is not None:
        (ordner / f"{name}.spans").write_text(json.dumps(spans), encoding="utf-8")
    if kopie:
        (ordner / name).write_text(kopie, encoding="utf-8")
    return ordner


# [utest~test_ergebnisse_von_mutmut_vollstaendig~1->req~MUT-0003~1]
def test_ergebnisse_von_mutmut_vollstaendig(tmp_path):
    """Jeder Exit-Code hat seinen Status; Dateien ohne Original im Projekt fallen einzeln weg."""
    codes = {
        1: "Killed", 3: "Killed", 0: "Survived", 5: "NoCoverage", 33: "NoCoverage", 34: "Ignored", 37: "CompileError",
        24: "Timeout", 36: "Timeout", 255: "Timeout", 2: "RuntimeError", -11: "RuntimeError", "neu": "RuntimeError",
    }
    ordner = mutmut_ordner(tmp_path, "weg.py", {"weg.x_f__mutmut_1": 0})
    (tmp_path / "weg.py").unlink()
    namen = [f"paket.x.x_f__mutmut_{i:02}" for i in range(len(codes))]
    mutmut_ordner(tmp_path, "x.py", dict(zip(namen, codes)), {n: [i + 1, 99] for i, n in enumerate(namen)})
    b = mutation.lies_mutmut(ordner, tmp_path)
    assert b == mutation.Bericht(
        str(ordner), "mutmut", False, {"x.py"},
        [mutation.Mutant("x.py", i + 1, "Änderung unbekannt", s) for i, s in enumerate(codes.values())], ["weg.py"], b.tests,
    )
    assert b.testgenau is False


KOPIE = """\
def x_f__mutmut_orig(a):
    b = 1
    return a
def x_f__mutmut_1(a):
    b = 2
    return a
def x_f__mutmut_2(a):
    return a
def x_f__mutmut_3(a):
    b = 1
    neu()
    return a
def x_f__mutmut_4(a):
    b = 1
    return a
def x_g__mutmut_1():
    pass
def x_f__mutmut_5(a):
    b = 1
    return a
    neu()
def xǁA__mutmut_Aǁf__mutmut_orig(self):
    return 1
def xǁA__mutmut_Aǁf__mutmut_1(self):
    return 2
"""


# [utest~test_beschreibung_der_aenderung_von_mutmut~1->req~MUT-0003~1]
def test_beschreibung_der_aenderung_von_mutmut(tmp_path):
    spannen = {
        "x_f__mutmut_orig": [1, 3], "x_f__mutmut_1": [4, 6], "x_f__mutmut_2": [7, 8], "x_f__mutmut_3": [9, 12],
        "x_f__mutmut_4": [13, 15], "x_g__mutmut_1": [16, 17], "x_f__mutmut_5": [18, 21],
        "xǁA__mutmut_Aǁf__mutmut_orig": [22, 23], "xǁA__mutmut_Aǁf__mutmut_1": [24, 25],
    }
    namen = [n for n in spannen if not n.endswith("orig")] + ["x_h__mutmut_1"]
    ordner = mutmut_ordner(tmp_path, "a.py", {f"p.a.{n}": 0 for n in namen}, spans={"version": 1, "spans": spannen}, kopie=KOPIE)
    assert [m.beschreibung for m in mutation.lies_mutmut(ordner, tmp_path).mutanten] == [
        "b = 1 → b = 2", "b = 1 → (entfernt)", "eingefügt: neu()", "Änderung unbekannt", "eingefügt: neu()",
        "Änderung unbekannt", "Änderung unbekannt", "return 1 → return 2",
    ]
    (ordner / "a.py").unlink()
    assert {m.beschreibung for m in mutation.lies_mutmut(ordner, tmp_path).mutanten} == {"Änderung unbekannt"}


# [utest~test_beschreibung_in_langer_funktion~1->req~MUT-0003~1]
def test_beschreibung_in_langer_funktion(tmp_path):
    """Auch zwischen Zeilen, die oft vorkommen, findet der Vergleich die entfernte Zeile."""
    haeufig = ["    a()" if bin(i).count("1") % 2 else "    b()" for i in range(300)]
    orig = ["def x_f__mutmut_orig():", *haeufig[:10], "    y = 2", *haeufig[10:]]
    neu = ["def x_f__mutmut_1():", *haeufig]
    spannen = {"x_f__mutmut_orig": [1, len(orig)], "x_f__mutmut_1": [len(orig) + 1, len(orig) + len(neu)]}
    ordner = mutmut_ordner(
        tmp_path, "a.py", {"a.x_f__mutmut_1": 0}, spans={"version": 1, "spans": spannen}, kopie="\n".join(orig + neu) + "\n"
    )
    assert [m.beschreibung for m in mutation.lies_mutmut(ordner, tmp_path).mutanten] == ["y = 2 → (entfernt)"]


# [utest~test_fremder_aufbau_von_mutmut_im_wortlaut~1->req~MUT-0003~1]
def test_fremder_aufbau_von_mutmut_im_wortlaut(tmp_path):
    ordner = mutmut_ordner(tmp_path, "a.py", {"a.x_f__mutmut_1": 0})
    gut = {f.name: f.read_text(encoding="utf-8") for f in ordner.iterdir()}
    keine = "keine Ergebnisse gefunden (erwartet mutmut-stats.json und *.py.meta)"
    ort = "a.py.meta: Ort von a.x_f__mutmut_1 unbekannt"
    ohne = "a.py.meta ohne exit_code_by_key oder source_span_by_key"
    for datei, inhalt, text in [
        ("mutmut-stats.json", None, keine),
        ("a.py.meta", None, keine),
        ("mutmut-stats.json", "{}", "mutmut-stats.json ohne tests_by_mangled_function_name"),
        ("mutmut-stats.json", "[]", "mutmut-stats.json hat einen unbekannten Aufbau"),
        ("a.py.meta", "{", "a.py.meta nicht lesbar (Expecting property name enclosed in double quotes: line 1 column 2 (char 1))"),
        ("a.py.meta", '{"exit_code_by_key": {}}', ohne),
        ("a.py.meta", '{"source_span_by_key": {}}', ohne),
        ("a.py.spans", "[]", "a.py.spans hat einen unbekannten Aufbau"),
        ("a.py.spans", '{"version": 2, "spans": {}}', "a.py.spans mit unbekanntem Aufbau"),
        ("a.py.spans", '{"version": 1, "spans": []}', "a.py.spans mit unbekanntem Aufbau"),
        *[("a.py.meta", '{"exit_code_by_key": {}, "source_span_by_key": {"a.x_f__mutmut_1": %s}}' % o, ort) for o in ('7', "[]", '["1"]')],
    ]:
        if inhalt is None:
            (ordner / datei).unlink()
        else:
            (ordner / datei).write_text(inhalt, encoding="utf-8")
        assert meldung(lambda: mutation.lies_mutmut(ordner, tmp_path)) == f"{ordner}: {text}{AUFBAU}"
        (ordner / "a.py.spans").unlink(missing_ok=True)
        for name, text_gut in gut.items():
            (ordner / name).write_text(text_gut, encoding="utf-8")
    fremd = tmp_path / "anderes"
    fremd.mkdir()
    original = (tmp_path / "a.py").resolve()
    assert meldung(lambda: mutation.lies_mutmut(ordner, fremd)) == f"{ordner}: {original} liegt nicht im Projekt{AUFBAU}"


# --- Umfang ------------------------------------------------------------------------------------------------------


# [utest~test_umfang_python_im_einzelnen~1->req~MUT-0006~1]
def test_umfang_python_im_einzelnen():
    assert mutation.umfang("def a():\r\n    pass\r\ndef b():\r    pass\r", ".py", 3) == (3, 4), "alle Zeilenenden zählen gleich"
    assert mutation.umfang("x = 1\n", ".py", 2) is None, "danach beginnt nichts mehr"
    assert mutation.umfang("if x: y = 1\nz = 2\n", ".py", 1) == (1, 1)
    assert mutation.umfang("if x: y = 1\nelse: y = 2\n", ".py", 1) == (1, 2), "der längste Block ab dieser Zeile"
    assert mutation.umfang("for x in y: a(\n 1)\n", ".py", 1) == (1, 2)


# [utest~test_umfang_c_im_einzelnen~1->req~MUT-0007~1]
@pytest.mark.parametrize(
    "text, zeile, erwartet",
    [
        ("int x;", 1, (1, 1)),  # letzte Zeile ohne Zeilenende
        ("int x;", 2, None),
        ("int x;", 0, None),
        ("void f() {\n", 1, None),  # Block nicht geschlossen
        ("}\n", 1, None),
        ("int x // offen", 1, (1, 1)),  # Das Dateiende beendet eine Anweisung …
        ("int x\n  = 3\n", 1, None),  # … aber nur in einer Zeile: Mehrere können mehrere Anweisungen sein.
        ("FOO(x)", 1, (1, 1)),
        ("FOO(x\n)", 1, None),
        ("int a[] = {1, 2", 1, None),
        ("FOO(x", 1, None),
        ("/* nur Text */\n\n", 1, None),
        ("int x // { offen\n;\n", 1, (1, 2)),
        ("/* offen\nint x;\n", 1, None),
        ("/**/ int x;\nint y;\n", 1, (1, 1)),
        ("/* eins\n zwei\n drei */\nint f() {\n  /* { \n */\n}\n", 1, (4, 7)),
        ("#define A \\", 1, (1, 1)),
        ("#define A 1 \\  \n + 2\nint x;\n", 1, (1, 2)),
        ("int MAX() {\n  int X = 3;\n}\n", 1, (1, 3)),
        ("struct X { X *n;\n  int a;\n};\nint y;\n", 1, (1, 3)),
        ('char *s = "";\nint y;\n', 1, (1, 1)),
        ('char *s = "x";\nint y = "z";\n', 1, (1, 1)),
        ('char *s = "offen', 1, (1, 1)),  # ein einzelnes Anführungszeichen ist keine Zeichenkette
        ("int x = 1'000;\nint y;\n", 1, (1, 1)),
        ("int x = 1'000;\nint y = 2'000;\nint z;\n", 1, (1, 1)),  # nie über das Zeilenende hinweg
        ("int f() {\n  return 1'000;\n}\nint y;\n", 1, (1, 3)),
        ('char *s = "eins \\\n } zwei";\nint y;\n', 1, (1, 2)),
        ('char *s() {\n  return "\\"}";\n}\n', 1, (1, 3)),
        ('char *s() {\n  return "\\"";\n}\n', 1, (1, 3)),
        ('char *s() {\n  return "}\\\\";\n}\n', 1, (1, 3)),
        ("for (i = 0;\n     i < 3;\n     i++) {\n  x();\n}\n", 1, (1, 5)),
    ],
)
def test_umfang_c_im_einzelnen(text, zeile, erwartet):
    assert mutation.umfang(text, ".c", zeile) == erwartet


# [utest~test_umfang_javascript_im_einzelnen~1->req~MUT-0007~1]
@pytest.mark.parametrize(
    "text, erwartet",
    [
        ("foo()\nbar()\n", (1, 1)),
        ("foo(\n  a(1)\n)\nbar()\n", (1, 3)),
        ("foo(a(1),\n    b)\nbar()\n", (1, 2)),
        ("const a = [f()\n]\nfoo()\n", (1, 1)),  # nur runde Klammern halten eine Anweisung offen
        ("const a = `eins {\n zwei`\n  + f()\nbar()\n", (1, 3)),
        ("const a = `x\ny\nz`;\nfoo()\n", (1, 3)),
        # Ein einzelnes Anführungszeichen verschluckt weder den Rest der Zeile noch das Zeilenende.
        ("const a = s.replace(/'/g, '');\nfoo()\n", (1, 1)),
        ("function f(s) {\n  if (/'/.test(s)) {\n    return 1;\n  }\n}\nfoo()\n", (1, 5)),
        ('const f = (s) => {\n  return /"/.test(s);\n}\nfoo()\n', (1, 3)),
        ("const f = (s) => {\n  return /`/.test(s);\n}\nfoo()\n", (1, 3)),
        ("const a = <p>Wie geht's?</p>;\nfoo()\n", (1, 1)),
        # Das Dateiende beendet eine Anweisung, auch ohne Zeilenende und Semikolon.
        ("foo()", (1, 1)),
        ("foo(\n  1\n)", (1, 3)),
        ("const a = 5", (1, 1)),
        ("const a = 5\n\n// Ende\n", (1, 1)),
        ("const a = 5\nconst b = 6\n", None),
    ],
)
def test_umfang_javascript_im_einzelnen(text, erwartet):
    assert mutation.umfang(text, ".js", 1) == erwartet


# [utest~test_pruefsumme_einer_stelle~1->req~MUT-0013~1]
def test_pruefsumme_einer_stelle(tmp_path):
    lege_an(tmp_path, "a.c", inhalt="int davor;\nint f() {\n  return 'ü';\n}\nint danach;\n")
    lege_an(tmp_path, "a.s")
    (tmp_path / "latin.c").write_bytes(b"char c = '\xfc';\n")
    lege_an(tmp_path / "ausserhalb", "b.c")
    quellen = mutation.Quelltexte(tmp_path)

    def summe(datei: str, zeile: int = 1) -> str:
        return quellen.pruefsumme(mutation.Stelle("impl", "x", datei, zeile))

    assert summe("a.c", 2) == hashlib.sha256("int f() {\n  return 'ü';\n}".encode()).hexdigest()
    assert summe("latin.c") == hashlib.sha256("char c = '\ufffd';".encode()).hexdigest(), "Nicht-UTF-8 stört nicht"
    assert summe("a.s") == "", "Umfang nicht bestimmt"
    assert summe("fehlt.c") == ""
    assert summe((tmp_path / "ausserhalb/b.c").as_posix()) == "", "absolute Pfade zeigen auf erzeugte Dateien"


# --- Zuordnung und Zählung ---------------------------------------------------------------------------------------


def element(kennung: str, datei: str = "", zeile: int = 0, abdeckungen=()) -> oft.Element:
    return oft.Element(kennung, datei, True, (), (), tuple(abdeckungen), zeile)


# [utest~test_stellen_einer_anforderung~1->req~MUT-0008~1]
def test_stellen_einer_anforderung(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    ohne_laufwerk = tmp_path.as_posix().removeprefix(tmp_path.drive)
    alt = oft.Abdeckung("impl", "alt", "1", False)
    abdeckungen = [alt, *(oft.Abdeckung(art, name, "1", True) for art, name in [
        ("meas", "messung"), ("impl", "fehlt"), ("utest", "t"), ("impl", "z"), ("impl", "b"), ("impl", "a2"), ("impl", "a1"),
        ("impl", "fremd"), ("itest", "i"),
    ])]
    elemente = [
        element("dsn~davor~1"), element("req~x~1", abdeckungen=abdeckungen), element("impl~alt~1", "alt.c", 1),
        element("meas~messung~1", "m.md", 1), element("utest~t~1", "a.c", 1), element("impl~z~1", str(tmp_path / "z" / "z.c"), 1),
        element("impl~b~1", "a\\b.c", 9), element("impl~a2~1", "a\\b.c", 10), element("impl~a1~1", f"{ohne_laufwerk}/a/b.c", 9),
        element("impl~fremd~1", "/tmp/anderswo/x.c", 3), element("itest~i~1", "0.c", 4), element("req~y~1"),
    ]
    s = mutation.Stelle
    assert mutation.stellen(elemente, tmp_path) == {
        "req~x~1": [
            s("impl", "fremd", "/tmp/anderswo/x.c", 3), s("impl", "a1", "a/b.c", 9), s("impl", "b", "a/b.c", 9),
            s("impl", "a2", "a/b.c", 10), s("impl", "z", "z/z.c", 1), s("itest", "i", "0.c", 4), s("utest", "t", "a.c", 1),
        ],
        "req~y~1": [],
    }


# [utest~test_timeout_ohne_erreichenden_test~1->req~MUT-0008~1]
def test_timeout_ohne_erreichenden_test():
    m = mutation.Mutant("a.js", 1, "x", mutation.TIMEOUT, erkannt_von=(), erreicht_von=())
    assert mutation.bewerte_mutant(m, {("a", "b")}) == mutation.UNERREICHT


# [utest~test_zaehlung_ueber_mehrere_stellen_und_berichte~1->req~MUT-0008~1, req~MUT-0009~1, req~MUT-0014~1]
def test_zaehlung_ueber_mehrere_stellen_und_berichte(tmp_path):
    """Jeder Mutant zählt einmal, auch wenn mehrere Verweise seinen Code umfassen; jede Stelle ohne Ergebnis wird genannt."""
    lege_an(tmp_path, "a.py", inhalt="class A:\n    def f(self):\n        return 1\n\n    def g(self):\n        return 2\n\n\ndef leer(): ...\n")
    lege_an(tmp_path, "fremd.py", inhalt="x = 1\n")
    lege_an(tmp_path, "a.s", "b.s")
    s, m = mutation.Stelle, mutation.Mutant
    liste = [
        s("impl", "1", "a.s", 1), s("impl", "2", "b.s", 1), s("impl", "3", "fremd.py", 1), s("impl", "4", "a.py", 9),
        s("impl", "5", "a.py", 2), s("impl", "6", "a.py", 1), s("impl", "7", "a.py", 5), s("utest", "eigen", "t.py", 1),
    ]
    tests = junit.Testergebnisse([junit.TestErgebnis("eigen", junit.BESTANDEN, "", "t")])
    genau = mutation.Bericht("eins", "S", True, {"a.py"}, [
        m("a.py", 3, "unbrauchbar", "CompileError"), m("a.py", 3, "eigen", "Killed", (("t", "eigen"),), ()),
        m("a.py", 6, "fremd", "Killed", (("t", "fremd"),), ()), m("b.py", 3, "andere Datei", "Survived"),
    ], tests=tests)
    a = mutation.werte_aus([genau], {"req~x~1": liste, "req~y~1": [s("impl", "8", "fremd.py", 1)]}, mutation.Quelltexte(tmp_path))
    fremd = {"datei": "a.py", "zeile": 6, "beschreibung": "fremd", "grund": mutation.FREMD}
    assert a == [mutation.Auswertung(
        "req~x~1", mutation.TESTS_DER_ANFORDERUNG, 2, 1, [fremd], [liste[3]], liste[:2], [liste[2]], a[0].fingerabdruck,
    )]
    ungenau = mutation.Bericht("zwei", "M", False, {"a.py"}, [m("a.py", 6, "zeit", "Timeout"), m("a.py", 7, "daneben", "Killed")])
    [a] = mutation.werte_aus([genau, ungenau], {"req~x~1": liste}, mutation.Quelltexte(tmp_path))
    assert (a.zuordnung, a.gueltig, a.erkannt, a.nicht_erkannt) == (mutation.TESTSUITE, 3, 2, [fremd])
    assert mutation.werte_aus([], {"req~x~1": liste}, mutation.Quelltexte(tmp_path)) == []


# --- Vermerk und Matrix ------------------------------------------------------------------------------------------


# [utest~test_vermerk_im_wortlaut~1->req~MUT-0010~1, req~MUT-0011~1]
def test_vermerk_im_wortlaut(tmp_path):
    s = mutation.Stelle
    n = [{"datei": d, "zeile": z, "beschreibung": b, "grund": "überlebt"} for d, z, b in [("b", 1, "x"), ("a", 2, "y"), ("a", 2, "x"), ("a", 1, "z")]]
    a = mutation.Auswertung(
        "req~x~1", mutation.TESTSUITE, 5, 1, n, [s("impl", "o", "o.c", 1)], [s("impl", "b", "b.s", 2)], [s("impl", "u", "u.c", 3)], [["impl", "o.c", "ab"]],
    )
    daten = mutation.vermerk([a], ["mutmut", "Mull", "mutmut"], "abc", "2026-12-07T02:00:00+01:00", "1.2.0")
    assert daten == {
        "format": 1, "erzeugt_mit": "nachweis 1.2.0", "zeitpunkt": "2026-12-07T02:00:00+01:00", "commit": "abc",
        "werkzeuge": ["Mull", "mutmut"],
        "anforderungen": {"req~x~1": {
            "zuordnung": "gesamte Testsuite", "gueltig": 5, "erkannt": 1, "nicht_erkannt": [n[3], n[2], n[1], n[0]],
            "ohne_mutanten": [{"datei": "o.c", "zeile": 1}], "nicht_bestimmt": [{"datei": "b.s", "zeile": 2}],
            "nicht_untersucht": [{"datei": "u.c", "zeile": 3}], "pruefsummen": [["impl", "o.c", "ab"]],
        }},
    }
    datei = tmp_path / "neu" / "nachweise" / "mutation.json"
    mutation.schreibe_vermerk({"grund": "überlebt"}, datei)
    assert datei.read_bytes() == '{\n  "grund": "überlebt"\n}\n'.encode()


# [utest~test_unbrauchbarer_vermerk_im_wortlaut~1->req~MUT-0012~2]
def test_unbrauchbarer_vermerk_im_wortlaut(tmp_path):
    datei = tmp_path / "mutation.json"
    assert mutation.lies_vermerk(datei) is None
    for inhalt in ("[]", "{}", '{"format": 2, "anforderungen": {}}', '{"format": 1}', '{"format": 1, "anforderungen": []}'):
        datei.write_text(inhalt, encoding="utf-8")
        assert meldung(lambda: mutation.lies_vermerk(datei)) == f"{datei}: kein Mutationsvermerk im Format 1", inhalt
    datei.write_text("{", encoding="utf-8")
    assert meldung(lambda: mutation.lies_vermerk(datei)).startswith(f"{datei}: Vermerk nicht lesbar: Expecting property name")


def matrix_daten(**angaben) -> dict:
    eintrag = {
        "zuordnung": mutation.TESTSUITE, "gueltig": 0, "erkannt": 0, "nicht_erkannt": [], "ohne_mutanten": [], "nicht_bestimmt": [],
        "nicht_untersucht": [], "pruefsummen": [["impl", "a.s", ""]], **angaben,
    }
    return {"zeitpunkt": "2026-12-07T02:00:00+01:00", "anforderungen": {"req~x~1": eintrag}}


# [utest~test_matrixtexte_im_wortlaut~1->req~MUT-0012~2, req~MUT-0013~1, req~MUT-0014~1]
def test_matrixtexte_im_wortlaut(tmp_path):
    lege_an(tmp_path, "a.s", "b.c")
    s = mutation.Stelle
    a, b = s("impl", "1", "a.s", 1), s("impl", "2", "b.c", 1)

    def text(daten: dict, liste: list[mutation.Stelle], kennung: str = "req~x~1") -> str:
        return mutation.matrixtext(daten, kennung, liste, mutation.Quelltexte(tmp_path), "v.json")

    assert text(matrix_daten(), [a]) == "keine Mutanten (Lauf vom 2026-12-07)"
    assert text({"anforderungen": matrix_daten()["anforderungen"]}, [a]) == "keine Mutanten (Lauf vom )"
    assert text(matrix_daten(gueltig=2, erkannt=2), [a]) == "2 von 2 erkannt (gesamte Testsuite, Lauf vom 2026-12-07)"
    assert text(matrix_daten(), [b]) == "veraltet: Code oder Tests geändert seit dem Lauf – keine Mutanten (Lauf vom 2026-12-07)"
    orte = [{"datei": "a.s", "zeile": 1}, {"datei": "c.s", "zeile": 2}]
    assert text(matrix_daten(ohne_mutanten=orte, nicht_bestimmt=orte[:1], nicht_untersucht=orte[1:]), [a]) == (
        "keine Mutanten (Lauf vom 2026-12-07) | keine Mutanten: a.s:1, c.s:2 | Umfang nicht bestimmt: a.s:1 | nicht untersucht: c.s:2"
    )
    assert text(matrix_daten(), [a, b], "req~z~1") == "Umfang nicht bestimmt: a.s:1 | nicht untersucht: b.c:1"
    assert text(matrix_daten(), [s("utest", "t", "b.c", 1)]) == ""


# [utest~test_auszug_mit_unbekanntem_grund~1->req~MUT-0012~2]
def test_auszug_mit_unbekanntem_grund():
    neu, fremd = ({"datei": "a.c", "zeile": z, "beschreibung": "x", "grund": g} for z, g in [(1, "neuer Grund"), (2, mutation.FREMD)])
    assert mutation.auszug([neu, fremd]) == ([fremd, neu], 0)
