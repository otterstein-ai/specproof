"""Die Liste der begründeten Mutanten (tests/mutanten/) passt zum Code, und das Skript nennt nur, was sie nicht begründet."""

import json

import pytest

from mutanten import offen

pytestmark = pytest.mark.skipif(offen.WURZEL.name == "mutants", reason="Im Mutationslauf ist der Quelltext umgeschrieben")


def test_jeder_eintrag_passt_zum_code():
    """Ein Eintrag zu Code, den es nicht mehr gibt, fällt auf und wird gestrichen."""
    geklaert = offen.lies_geklaert()
    texte = {
        datei.name: offen.funktionen(datei.read_text(encoding="utf-8")) for datei in (offen.WURZEL / offen.QUELLEN).glob("*.py")
    }
    alles = "\n".join(text for je_datei in texte.values() for text in je_datei.values())
    veraltet = [
        e for e in geklaert["stelle"]
        if e["alt"] not in (texte.get(e["datei"], {}).get(e["funktion"], "") if "datei" in e else alles)
    ]
    assert veraltet == [] and all(e["grund"] for e in geklaert["stelle"])
    assert {f"{name}.py" for name in geklaert["entscheidend"]} <= texte.keys()


MUTIERT = """
def x_f__mutmut_orig(a, b=0):
    return a.encode('utf-8') + b
def x_f__mutmut_1(a, b=1):
    return a.encode('utf-8') + b
def x_f__mutmut_2(a, b=0):
    return a.encode('UTF-8') + b
def x_f__mutmut_3(a, b=0):
    return a.encode('utf-8') - b
class K:
    def xǁKǁg__mutmut_orig(self):
        return 1
    def xǁKǁg__mutmut_1(self):
        return 2
"""


def test_nur_unbegruendetes_wird_genannt(tmp_path, monkeypatch, capsys):
    ordner = tmp_path / "mutants" / offen.QUELLEN
    monkeypatch.setattr(offen, "WURZEL", tmp_path)
    assert offen.main([]) == 1 and capsys.readouterr().out == "Kein Ergebnis unter mutants/ – zuerst mutmut run\n"
    ordner.mkdir(parents=True)

    def schreibe(modul: str, *codes: int | None) -> None:
        namen = ("x_f__mutmut_1", "x_f__mutmut_2", "x_f__mutmut_3", "xǁKǁg__mutmut_1")
        (ordner / f"{modul}.py").write_text(MUTIERT, encoding="utf-8")
        vermerk = {"exit_code_by_key": {f"nachweis.{modul}.{n}": c for n, c in zip(namen, codes, strict=True)}}
        (ordner / f"{modul}.py.meta").write_text(json.dumps(vermerk), encoding="utf-8")

    schreibe("matrix", 0, 0, 1, 33)
    schreibe("satz", 1, 1, 0, None)
    in_matrix = (
        "matrix.py: 2 offen\n  f: def f(a, b=0):  ⇒  def f(a, b=1):\n  K.g: ohne Test: return 1  ⇒  return 2\n"
    )
    in_satz = "satz.py: 1 offen\n  f: return a.encode('utf-8') + b  ⇒  return a.encode('utf-8') - b\n"
    for argumente, ausgabe in (
        ([], in_matrix + "2 offen, 0 noch nicht geprüft\n"), (["satz"], in_satz + "1 offen, 1 noch nicht geprüft\n"),
        (["--alle"], in_matrix + in_satz + "3 offen, 1 noch nicht geprüft\n"),
    ):
        assert offen.main(argumente) == 1 and capsys.readouterr().out == ausgabe
    schreibe("matrix", 1, 0, 1, 36)
    assert offen.main([]) == 0 and capsys.readouterr().out == "0 offen, 0 noch nicht geprüft\n"
