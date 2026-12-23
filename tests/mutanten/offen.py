"""Nicht erkannte Mutanten, die ``geklaert.toml`` nicht begründet. Nur für dieses Repository, kein Teil von nachweis.

    python tests/mutanten/offen.py              # Code, der über Ergebnisse entscheidet
    python tests/mutanten/offen.py --alle       # jedes Modul
    python tests/mutanten/offen.py pruefung     # einzelne Module

Gelesen wird der Ordner ``mutants/`` nach ``mutmut run``. Rückgabewert 1, wenn etwas offen oder noch nicht geprüft ist.
"""

from __future__ import annotations

import ast
import difflib
import json
import re
import sys
import tomllib
from collections.abc import Iterator
from pathlib import Path

ORDNER = Path(__file__).resolve().parent
WURZEL = ORDNER.parents[1]
QUELLEN = Path("src/nachweis")
UEBERLEBT = {0: "", 33: "ohne Test: "}  # Codes von mutmut; alle anderen heißen erkannt, None heißt noch nicht geprüft


def lies_geklaert() -> dict:
    return tomllib.loads((ORDNER / "geklaert.toml").read_text(encoding="utf-8"))


def funktionen(quelltext: str) -> dict[str, str]:
    """Name → Text jeder Funktion, einheitlich gesetzt; Methoden als ``Klasse.methode``. Gleiche Namen hängen aneinander."""
    gefunden: dict[str, str] = {}

    def sammle(knoten: ast.AST, davor: str) -> None:
        for kind in ast.iter_child_nodes(knoten):
            if isinstance(kind, ast.ClassDef):
                sammle(kind, f"{davor}{kind.name}.")
            elif isinstance(kind, (ast.FunctionDef, ast.AsyncFunctionDef)):
                gefunden[davor + kind.name] = gefunden.get(davor + kind.name, "") + ast.unparse(kind) + "\n"

    sammle(ast.parse(quelltext), "")
    return gefunden


def geaendert(vorher: str, nachher: str, alt: str, neu: str) -> bool:
    """Ob ``nachher`` aus ``vorher`` entsteht, wenn genau eine Stelle ``alt`` zu ``neu`` wird."""
    return any(vorher[:t.start()] + neu + vorher[t.end():] == nachher for t in re.finditer(re.escape(alt), vorher))


def begruendet(geklaert: dict, datei: str, funktion: str, vorher: str, nachher: str) -> bool:
    return any(
        geaendert(vorher, nachher, e["alt"], e["neu"])
        for e in geklaert["stelle"]
        if "datei" not in e or (e["datei"], e["funktion"]) == (datei, funktion)
    )


def mutanten(mutiert: str, codes: dict[str, int | None]) -> Iterator[tuple[str, str, str, int | None]]:
    """(Funktion, Text vorher, Text nachher, Code) je Mutant. mutmut nennt sie ``x_name__mutmut_7`` und
    ``xǁKlasseǁmethode__mutmut_7``, das Original endet auf ``__mutmut_orig``."""
    texte = {name.rsplit(".", 1)[-1]: text for name, text in funktionen(mutiert).items()}
    for schluessel, code in codes.items():
        name = schluessel.rsplit(".", 1)[-1]
        stamm = re.sub(r"__mutmut_\d+$", "", name)
        funktion = stamm[2:] if stamm.startswith("x_") else ".".join(stamm.split("ǁ")[1:])
        original, kurz = f"{stamm}__mutmut_orig", funktion.rsplit(".", 1)[-1]
        yield funktion, texte[original].replace(original, kurz, 1), texte[name].replace(name, kurz, 1), code


def unterschied(vorher: str, nachher: str) -> str:
    zeilen = list(difflib.ndiff(vorher.splitlines(), nachher.splitlines()))
    return "  ⇒  ".join(" ".join(z[2:].strip() for z in zeilen if z.startswith(art)) for art in "-+")


def main(argumente: list[str]) -> int:
    geklaert = lies_geklaert()
    vermerke = sorted((WURZEL / "mutants" / QUELLEN).glob("*.py.meta"))
    if not vermerke:
        print("Kein Ergebnis unter mutants/ – zuerst mutmut run")
        return 1
    gewaehlt = [a for a in argumente if a != "--alle"] or geklaert["entscheidend"]
    offen = ungeprueft = 0
    for vermerk in vermerke:
        datei = vermerk.name.removesuffix(".meta")
        if "--alle" not in argumente and datei.removesuffix(".py") not in gewaehlt:
            continue
        codes = json.loads(vermerk.read_text(encoding="utf-8"))["exit_code_by_key"]
        funde = []
        for funktion, vorher, nachher, code in mutanten(vermerk.with_suffix("").read_text(encoding="utf-8"), codes):
            ungeprueft += code is None
            if code in UEBERLEBT and not begruendet(geklaert, datei, funktion, vorher, nachher):
                funde.append(f"  {funktion}: {UEBERLEBT[code]}{unterschied(vorher, nachher)}")
        if funde:
            print(f"{datei}: {len(funde)} offen", *funde, sep="\n")
        offen += len(funde)
    print(f"{offen} offen, {ungeprueft} noch nicht geprüft")
    return 1 if offen or ungeprueft else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(sys.argv[1:]))
