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
# Dasselbe, wenn Altes und Neues in einem Text stehen: Eine Zahl gehört dort zu ihrem Einheitenzeichen, sonst läse man
# „28 30 °C“ statt „28 °C 30 °C“.
_TEILE_MIT_EINHEIT = re.compile(
    _TEILE.pattern.replace("(?P<wort>", r"(?P<wort>\d+(?:[.,]\d+)*[ \t]?(?:°[ \t]?\w+|[%‰])|"), re.MULTILINE
)
GLEICH, ENTFERNT, NEU = "gleich", "entfernt", "neu"


def _zerlege(texte: Sequence[str], muster: re.Pattern[str] = _TEILE) -> list[tuple[int, str, str]]:
    """(Nummer des Stücks, Art, Text) in Lesereihenfolge."""
    return [(i, t.lastgroup or "", t.group()) for i, text in enumerate(texte) for t in muster.finditer(text)]


def _gleiche(alt: list[tuple[int, str, str]], neu: list[tuple[int, str, str]]) -> list[tuple[int, int]]:
    """Stellen, an denen beide Fassungen übereinstimmen. Kommt weniger als die Hälfte der Wörter der kürzeren Fassung in
    der anderen vor, ist das Feld neu geschrieben und keine Stelle gleich: Einzelne gleiche Wörter („der“, „und“) wären
    nur ein Flickenteppich. Gemessen an der kürzeren, damit ein ergänzter Satz den unveränderten davor nicht mit
    markiert."""
    teile = alt, neu
    stellen = [[i for i, t in enumerate(x) if t[1] != "ordnung"] for x in teile]
    folgen = [[x[i][2] for i in s] for x, s in zip(teile, stellen)]
    bloecke = SequenceMatcher(None, *folgen, autojunk=False).get_matching_blocks()
    gleich = [(stellen[0][b.a + k], stellen[1][b.b + k]) for b in bloecke for k in range(b.size)]
    woerter = [sum(t[1] == "wort" for t in x) for x in teile]
    gleiche_woerter = sum(alt[a][1] == "wort" for a, _ in gleich)
    return gleich if 2 * gleiche_woerter >= min(woerter) else []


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
    """Ein Feld in beiden Fassungen; ist es weitgehend neu geschrieben, ist es ganz markiert."""
    teile = _zerlege(alt), _zerlege(neu)
    markiert = [[t[1] != "ordnung" for t in x] for x in teile]
    for a, b in _gleiche(*teile):
        markiert[0][a] = markiert[1][b] = False
    return _abschnitte(teile[0], markiert[0], len(alt)), _abschnitte(teile[1], markiert[1], len(neu))


# [impl->req~HIS-0002~1]
def in_einem(alt: str, neu: str) -> list[tuple[str, str]]:
    """Beide Fassungen eines Texts in einem: [(Text, ``GLEICH``, ``ENTFERNT`` oder ``NEU``)]. Entferntes steht
    unmittelbar vor dem, was es ersetzt; Leerraum am Rand eines Unterschieds ist nicht markiert."""
    teile = _zerlege([alt], _TEILE_MIT_EINHEIT), _zerlege([neu], _TEILE_MIT_EINHEIT)
    ergebnis: list[tuple[str, str]] = []

    def schreibe(text: str, art: str) -> None:
        if text and ergebnis and ergebnis[-1][1] == art == GLEICH:
            ergebnis[-1] = (ergebnis[-1][0] + text, art)
        elif text:
            ergebnis.append((text, art))

    davor_a = davor_b = -1
    for a, b in [*_gleiche(*teile), (len(teile[0]), len(teile[1]))]:
        weg = "".join(t[2] for t in teile[0][davor_a + 1:a])
        dazu = "".join(t[2] for t in teile[1][davor_b + 1:b])
        rahmen = dazu if dazu.strip() or not weg.strip() else weg  # fällt nur etwas weg, gilt der alte Leerraum
        schreibe(rahmen[:len(rahmen) - len(rahmen.lstrip())], GLEICH)
        schreibe(weg.strip(), ENTFERNT)
        schreibe(dazu.strip(), NEU)
        schreibe(rahmen[len(rahmen.rstrip()):] if rahmen.strip() else "", GLEICH)
        if b < len(teile[1]):
            schreibe(teile[1][b][2], GLEICH)
        davor_a, davor_b = a, b
    return ergebnis


def ganz(texte: Sequence[str]) -> list[Stueck]:
    """Ein Feld ohne Gegenstück: alles steht nur in dieser Fassung."""
    teile = _zerlege(texte)
    return _abschnitte(teile, [t[1] != "ordnung" for t in teile], len(texte))


def markiert(stuecke: Sequence[Stueck]) -> bool:
    return any(nur_hier for stueck in stuecke for _, nur_hier in stueck)
