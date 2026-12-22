"""Wortweiser Vergleich zweier Fassungen, ohne Bezug zu einer Ausgabe.

Ein Feld – Titel, Aussage, Szenario – besteht aus einem oder mehreren Stücken Text. Das Ergebnis nennt je Stück die
Abschnitte und ob sie nur in dieser Fassung stehen: in der alten Entferntes, in der neuen Neues. Leerraum zählt nicht
als Unterschied. Die Darstellung (durchgestrichen, unterstrichen) ist Sache des Dokuments.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from difflib import SequenceMatcher

Abschnitt = tuple[str, bool]  # (Text, nur in dieser Fassung)
Stueck = list[Abschnitt]

# Zahlen mit Komma, Kennungen und Wörter mit Bindestrich sind je ein Wort; Satzzeichen stehen für sich. Das Zeichen
# einer Aufzählung am Zeilenanfang ist wie Leerraum: Es ordnet nur.
_TEILE = re.compile(
    r"(?P<ordnung>^[ \t]*(?:[-*+]|\d+\.)[ \t]+|\s+)|(?P<wort>\w+(?:[-.,:/~]\w+)*)|(?P<zeichen>\S)", re.MULTILINE
)


def _zerlege(texte: Sequence[str]) -> list[tuple[int, str, str]]:
    """(Nummer des Stücks, Art, Text) in Lesereihenfolge."""
    return [(i, t.lastgroup or "", t.group()) for i, text in enumerate(texte) for t in _TEILE.finditer(text)]


def _abschnitte(teile: list[tuple[int, str, str]], markiert: list[bool], anzahl: int) -> list[Stueck]:
    """Benachbartes gleicher Art zusammengefasst. Leerraum ist nur zwischen zwei markierten Wörtern einer Zeile
    markiert, damit ein markierter Abschnitt nie über einen Umbruch reicht."""
    ergebnis: list[Stueck] = [[] for _ in range(anzahl)]
    for i, (stueck, art, text) in enumerate(teile):
        nur_hier = markiert[i]
        if art == "ordnung":
            davor = i > 0 and teile[i - 1][0] == stueck and markiert[i - 1]
            danach = i + 1 < len(teile) and teile[i + 1][0] == stueck and markiert[i + 1]
            nur_hier = davor and danach and "\n" not in text
        ziel = ergebnis[stueck]
        if ziel and ziel[-1][1] == nur_hier:
            ziel[-1] = (ziel[-1][0] + text, nur_hier)
        else:
            ziel.append((text, nur_hier))
    return ergebnis


# [impl->req~ABN-0017~1]
def vergleiche(alt: Sequence[str], neu: Sequence[str]) -> tuple[list[Stueck], list[Stueck]]:
    """Ein Feld in beiden Fassungen. Kommt weniger als die Hälfte der Wörter der kürzeren Fassung in der anderen vor,
    ist das Feld neu geschrieben und ganz markiert: Einzelne gleiche Wörter („der“, „und“) wären nur ein Flickenteppich.
    Gemessen an der kürzeren, damit ein ergänzter Satz den unveränderten davor nicht mit markiert."""
    teile = _zerlege(alt), _zerlege(neu)
    stellen = [[i for i, t in enumerate(x) if t[1] != "ordnung"] for x in teile]
    folgen = [[x[i][2] for i in s] for x, s in zip(teile, stellen)]
    markiert = [[t[1] != "ordnung" for t in x] for x in teile]
    bloecke = SequenceMatcher(None, *folgen, autojunk=False).get_matching_blocks()
    gleich = [(b.a + k, b.b + k) for b in bloecke for k in range(b.size)]
    woerter = [sum(t[1] == "wort" for t in x) for x in teile]
    gleiche_woerter = sum(teile[0][stellen[0][a]][1] == "wort" for a, _ in gleich)
    if 2 * gleiche_woerter >= min(woerter):
        for a, b in gleich:
            markiert[0][stellen[0][a]] = markiert[1][stellen[1][b]] = False
    return _abschnitte(teile[0], markiert[0], len(alt)), _abschnitte(teile[1], markiert[1], len(neu))


def ganz(texte: Sequence[str]) -> list[Stueck]:
    """Ein Feld ohne Gegenstück: alles steht nur in dieser Fassung."""
    teile = _zerlege(texte)
    return _abschnitte(teile, [t[1] != "ordnung" for t in teile], len(texte))


def markiert(stuecke: Sequence[Stueck]) -> bool:
    return any(nur_hier for stueck in stuecke for _, nur_hier in stueck)
