"""Markdown-Tabellen als gepflegte Listen: der gemeinsame Teil von Klärungsliste und Glossar (``tabellen``)."""

import subprocess
from pathlib import Path

import pytest

from nachweis import tabellen


@pytest.mark.parametrize("zeile, zellen", [
    ("  | a |  b   c | d\\|e |  ", ["a", "b c", "d|e"]), ("a | b", ["a", "b"]), ("| a | b", ["a", "b"]), ("a | b |", ["a", "b"]),
    ("| a \\|", ["a |"]), ("|", [""]), ("||", [""]), ("| | |", ["", ""]), ("a", ["a"]),
])
def test_zellen_einer_zeile(zeile, zellen):
    assert tabellen.zellen(zeile) == zellen


# [utest~test_tabellen_einer_datei~1->req~KLA-0001~1]
def test_tabellen_einer_datei():
    """Eine Tabelle hat Kopf- und Trennzeile und endet mit der ersten Zeile ohne Strich; Zeilennummern zählen ab 1."""
    t = tabellen.Tabelle
    text = "| A | B |\n|---|:---:|\n| 1 | 2 |\n  | 3 |\nText\n| kein | Kopf |\n| C |\n| :---: |\n\n| D |\n|---|\n| E |\n|---|\n| F |"
    assert tabellen.tabellen(text) == [
        t(["A", "B"], 1, [(3, ["1", "2"]), (4, ["3"])]), t(["C"], 7, []), t(["D"], 10, [(12, ["E"]), (13, ["---"]), (14, ["F"])]),
    ]
    assert tabellen.tabellen("") == [] and tabellen.tabellen("| A |") == []


@pytest.mark.parametrize("rueckgabe, erwartet", [(0, ("Text", Path("k.md"))), (128, None)])
def test_datei_fehlt_in_diesem_stand(rueckgabe, erwartet):
    """Auch wenn Git dazu etwas ausgibt: Es zählt der Rückgabewert."""
    def git(args: list[str]) -> subprocess.CompletedProcess:
        return subprocess.CompletedProcess(args, 0 if args[1].endswith("nachweis.toml") else rueckgabe, "Text" if args[1].endswith("k.md") else "", "")

    assert tabellen.text_im_stand(git, "v1", lambda _: "k.md") == erwartet
