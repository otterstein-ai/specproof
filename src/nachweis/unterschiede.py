"""Wortweiser Vergleich zweier Fassungen, ohne Bezug zu einer Ausgabe.

Ein Feld – Titel, Aussage, Szenario – besteht aus einem oder mehreren Stücken Text. Das Ergebnis nennt je Stück die
Abschnitte und ob sie nur in dieser Fassung stehen: in der alten Entferntes, in der neuen Neues. Leerraum zählt nicht
als Unterschied. Die Darstellung (durchgestrichen, unterstrichen) ist Sache des Dokuments.

Der Vergleich zweier Stände geht weiter: Satz für Satz, darin bis auf den Buchstaben, und mit verschobenen Teilen
(``text_in_einem``).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Hashable, Iterable, Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache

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


# ------------------------------------------------------------------------------------------------ Bis auf den Buchstaben
#
# Für den Vergleich zweier Stände: beide Fassungen in einem Text, in zwei Stärken. Kräftig ist, was fehlt oder neu ist,
# blass, was gleich geblieben ist und nur verschoben wurde oder zu einem geänderten Wort gehört. Ohne die neuen Teile
# ergibt sich der alte Text, ohne die alten der neue; nur Leerraum und Aufzählungsstriche zählen nicht.

ENTFERNT_BLASS, NEU_BLASS, HINWEIS = "entfernt, blass", "neu, blass", "hinweis"
GEAENDERT = "geändert"
WAR_HIER, STEHT_HIER = "(verschoben, war hier)", "(verschoben, steht jetzt hier)"
NUR_ALT, NUR_NEU = (ENTFERNT, ENTFERNT_BLASS), (NEU, NEU_BLASS)
Teile = list[tuple[str, str]]  # [(Text, GLEICH, ENTFERNT, NEU, ENTFERNT_BLASS, NEU_BLASS oder HINWEIS)]

AEHNLICH = 0.6  # ab hier gilt ein Wort als geändert und nicht als ersetzt
HOECHSTENS_PAARE = 4000  # mehr Vergleiche lohnen nicht: So lange Stellen sind neu geschrieben
_EINHEIT = (
    r"° ?\w+|[%‰€$]|U/min|km/h|m/s²?|kWh|Wh|mAh|Ah|[kMGT]i?B|[kMG]?bit/s|[kMG]?Hz|[mkM]?[VAWΩ]|[mµn]?s|min|h|K|"
    r"[mµnck]?m[²³]?|dm|[mk]?g|t|m?l|[hk]?Pa|m?bar|k?N|Nm|k?J|dB|lx|lm|px|dpi|EUR|Euro|Grad|Prozent|Zoll|Byte|Zeichen|"
    r"Millisekunden?|Sekunden?|Minuten?|Stunden?|Tag(?:en?)?|Wochen?|Monat(?:en?)?|Jahr(?:en?)?|Meter|Liter|Volt|Watt"
)
_FEIN = re.compile(
    rf"(?P<zahl>(?<!\w)[-+±−]?\d+(?:[.,:]\d+)*(?:[-–]\d+(?:[.,]\d+)*)*(?: ?(?:{_EINHEIT})(?!\w)|(?![-.,:/~]?\w)))"
    r"|(?P<wort>\w+(?:[-.,:/~]\w+)*)|(?P<zeichen>\S)"
)
Wort = tuple[str, str, str, bool]  # (Text ohne Leerraum, Text, Art, Leerraum davor)


@lru_cache(maxsize=4096)
def _woerter(text: str) -> tuple[Wort, ...]:
    ergebnis = []
    ende = 0
    for t in _FEIN.finditer(" ".join(text.split())):
        art = t.lastgroup or ""
        if art == "wort" and any(z.isdigit() for z in t.group()):
            art = "zahl"  # auch „SAF-0001“ und „v1.2“: Eine einzelne markierte Ziffer übersieht man
        ergebnis.append((t.group().replace(" ", ""), t.group(), art, t.start() > ende))
        ende = t.end()
    return tuple(ergebnis)


def schluessel(text: str) -> tuple[str, ...]:
    """Woran zwei Texte als gleich gelten: Leerraum zählt nicht."""
    return tuple(w[0] for w in _woerter(unicodedata.normalize("NFC", text)))


def _beste_paare(n: int, m: int, wert: Callable[[int, int], float]) -> list[tuple[int, int]]:
    """Paare (i, j) in gleicher Reihenfolge mit der größten Summe von ``wert``; 0 heißt: passt nicht zusammen."""
    if not n or not m or n * m > HOECHSTENS_PAARE:
        return []
    werte = [[wert(i, j) for j in range(m)] for i in range(n)]
    beste = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            mit = werte[i][j] + beste[i + 1][j + 1] if werte[i][j] else 0.0
            beste[i][j] = max(mit, beste[i + 1][j], beste[i][j + 1])
    paare, i, j = [], 0, 0
    while i < n and j < m:
        if werte[i][j] and beste[i][j] == werte[i][j] + beste[i + 1][j + 1]:
            paare.append((i, j))
            i, j = i + 1, j + 1
        elif beste[i][j] == beste[i + 1][j]:
            i += 1
        else:
            j += 1
    return paare


@lru_cache(maxsize=65536)
def _wort_aehnlich(alt: str, neu: str) -> float:
    vergleich = SequenceMatcher(None, alt, neu, autojunk=False)
    if vergleich.real_quick_ratio() < AEHNLICH or vergleich.quick_ratio() < AEHNLICH:
        return 0.0
    wert = vergleich.ratio()
    return wert if wert >= AEHNLICH else 0.0


@dataclass(frozen=True)
class _Abgleich:
    """Zwei Sätze Wort für Wort: die Stellen wie bei ``SequenceMatcher`` und die ähnlichen Wörter darin."""

    stellen: tuple[tuple[bool, int, int, int, int], ...]  # (gleich, von und bis im alten, von und bis im neuen)
    aehnlich: tuple[tuple[int, int], ...]
    wert: float  # Anteil gemeinsamer Wörter; 0, wenn der Satz weitgehend neu geschrieben ist


@lru_cache(maxsize=16384)
def _abgleich(alt: str, neu: str) -> _Abgleich:
    a, b = _woerter(alt), _woerter(neu)
    stellen = tuple(
        (art == "equal", i, j, k, m)
        for art, i, j, k, m in SequenceMatcher(None, [w[0] for w in a], [w[0] for w in b], autojunk=False).get_opcodes()
    )

    def aehnlich(i: int, j: int) -> float:
        return _wort_aehnlich(a[i][0], b[j][0]) if a[i][2] == b[j][2] == "wort" else 0.0

    def anzahl(woerter: Sequence[Wort]) -> int:
        return sum(w[2] != "zeichen" for w in woerter)

    paare: list[tuple[int, int]] = []
    for gleich, i, j, k, m in stellen:
        if not gleich:
            hier = _beste_paare(j - i, m - k, lambda x, y: aehnlich(i + x, k + y))
            # Ein einzelnes ähnliches Wort in einer sonst ersetzten Stelle („der“ und „die“) wäre nur ein Flickenteppich.
            if 2 * len(hier) >= min(anzahl(a[i:j]), anzahl(b[k:m])):
                paare += [(i + x, k + y) for x, y in hier]
    gemeinsam = sum(anzahl(a[i:j]) for gleich, i, j, _, _ in stellen if gleich) + len(paare)
    # Gemessen an der kürzeren Fassung wie in ``_gleiche``; ein ähnliches Wort zählt mit.
    genug = 2 * gemeinsam >= min(anzahl(a), anzahl(b)) and bool(paare or any(gleich for gleich, *_ in stellen))
    return _Abgleich(stellen, tuple(paare), 2 * gemeinsam / (anzahl(a) + anzahl(b) or 1) if genug else 0.0)


def _schreibe(teile: Teile, text: str, art: str) -> None:
    if text and teile and teile[-1][1] == art != HINWEIS:
        teile[-1] = (teile[-1][0] + text, art)
    elif text:
        teile.append((text, art))


def _eine_seite(woerter: Sequence[Wort], stuecke: dict[int, list[tuple[str, bool]]], stark: str, blass: str) -> Teile:
    """Aufeinanderfolgende Wörter einer Fassung. ``stuecke`` nennt je ähnlichem Wort seine Abschnitte und ob sie nur hier
    stehen; jedes andere Wort ist ganz kräftig. Leerraum dazwischen ist nur zwischen zwei kräftigen Wörtern kräftig."""
    ergebnis: Teile = []
    for i, (_, text, _, leerraum) in enumerate(woerter):
        if i and leerraum:
            _schreibe(ergebnis, " ", stark if i not in stuecke and i - 1 not in stuecke else blass)
        for abschnitt, nur_hier in stuecke.get(i, [(text, True)]):
            _schreibe(ergebnis, abschnitt, stark if nur_hier else blass)
    return ergebnis


def _buchstaben(alt: str, neu: str) -> tuple[list[tuple[str, bool]], list[tuple[str, bool]]]:
    links, rechts = [], []
    for art, i, j, k, m in SequenceMatcher(None, alt, neu, autojunk=False).get_opcodes():
        links.append((alt[i:j], art != "equal"))
        rechts.append((neu[k:m], art != "equal"))
    return links, rechts


# [impl->req~VGL-0004~1]
def satz_in_einem(alt: str, neu: str) -> Teile:
    """Ein Satz in beiden Fassungen, bis auf den Buchstaben. Stimmt weniger als die Hälfte der Wörter überein, steht erst
    der ganze alte da, dann der ganze neue."""
    alt, neu = (unicodedata.normalize("NFC", x) for x in (alt, neu))
    a, b = _woerter(alt), _woerter(neu)
    if schluessel(alt) == schluessel(neu):
        return [(" ".join(neu.split()), GLEICH)] if b else []
    abgleich = _abgleich(alt, neu)
    stellen = abgleich.stellen if abgleich.wert else ((False, 0, len(a), 0, len(b)),)
    links: dict[int, list[tuple[str, bool]]] = {}
    rechts: dict[int, list[tuple[str, bool]]] = {}
    for i, j in abgleich.aehnlich if abgleich.wert else ():
        links[i], rechts[j] = _buchstaben(a[i][1], b[j][1])
    ergebnis: Teile = []
    for nummer, (gleich, i, j, k, m) in enumerate(stellen):
        if gleich:
            nach_entferntem = bool(ergebnis) and ergebnis[-1][1] in NUR_ALT
            for x, y in zip(range(i, j), range(k, m)):
                luft = b[y][3] or (x == i and nach_entferntem and a[x][3])
                _schreibe(ergebnis, (" " if luft and ergebnis else "") + b[y][1], GLEICH)
            continue
        weg = _eine_seite(a[i:j], {x - i: links[x] for x in range(i, j) if x in links}, ENTFERNT, ENTFERNT_BLASS)
        dazu = _eine_seite(b[k:m], {y - k: rechts[y] for y in range(k, m) if y in rechts}, NEU, NEU_BLASS)
        if weg:
            _schreibe(ergebnis, " " if ergebnis and (a[i][3] or (dazu and b[k][3])) else "", GLEICH)
            ergebnis += weg
        if dazu:
            wort_an_wort = weg and (weg[-1][0][-1].isalnum() or a[j - 1][2] != "zeichen") and b[k][2] != "zeichen"
            _schreibe(ergebnis, " " if ergebnis and (b[k][3] or wort_an_wort) else "", GLEICH)
            ergebnis += dazu
    return ergebnis


@dataclass(frozen=True)
class Zug:
    """Was mit einem Teil einer Folge geschah: gleich, geändert, entfernt, neu oder verschoben (an beiden Orten blass)."""

    art: str  # GLEICH, GEAENDERT, ENTFERNT, NEU, ENTFERNT_BLASS oder NEU_BLASS
    alt: int | None = None
    neu: int | None = None


Folge = Sequence[Hashable]


# [impl->req~VGL-0005~1]
def ordne(folgen: Sequence[tuple[Folge, Folge]], wert: Callable[[int, int, int], float]) -> list[list[Zug]]:
    """Je Paar (alte, neue Folge) die Züge in Lesereihenfolge, Entferntes vor dem, was an seine Stelle tritt. Ein Teil, der
    in irgendeiner der Folgen gleich wieder auftaucht, ist verschoben. ``wert(Folge, alt, neu)`` sagt, wie gut zwei
    verschiedene Teile zusammenpassen; 0 heißt: gar nicht."""
    stellen = [SequenceMatcher(None, *f, autojunk=False).get_opcodes() for f in folgen]
    weg: dict[Hashable, list[tuple[int, int]]] = {}
    dazu: dict[Hashable, list[tuple[int, int]]] = {}
    for nummer, (alt, neu) in enumerate(folgen):
        for art, i, j, k, m in stellen[nummer]:
            if art != "equal":
                for x in range(i, j):
                    weg.setdefault(alt[x], []).append((nummer, x))
                for y in range(k, m):
                    dazu.setdefault(neu[y], []).append((nummer, y))
    verschoben_alt = {ort for x, orte in weg.items() for ort in orte[:len(dazu.get(x, ()))]}
    verschoben_neu = {ort for y, orte in dazu.items() for ort in orte[:len(weg.get(y, ()))]}
    ergebnis = []
    for nummer in range(len(folgen)):
        zuege: list[Zug] = []

        def schreibe(i: int, j: int, k: int, m: int) -> None:
            zuege.extend(Zug(ENTFERNT_BLASS if (nummer, x) in verschoben_alt else ENTFERNT, alt=x) for x in range(i, j))
            zuege.extend(Zug(NEU_BLASS if (nummer, y) in verschoben_neu else NEU, neu=y) for y in range(k, m))

        for art, i, j, k, m in stellen[nummer]:
            if art == "equal":
                zuege += [Zug(GLEICH, x, y) for x, y in zip(range(i, j), range(k, m))]
                continue
            links = [x for x in range(i, j) if (nummer, x) not in verschoben_alt]
            rechts = [y for y in range(k, m) if (nummer, y) not in verschoben_neu]
            for x, y in _beste_paare(len(links), len(rechts), lambda x, y: wert(nummer, links[x], rechts[y])):
                schreibe(i, links[x], k, rechts[y])
                zuege.append(Zug(GEAENDERT, links[x], rechts[y]))
                i, k = links[x] + 1, rechts[y] + 1
            schreibe(i, j, k, m)
        ergebnis.append(zuege)
    return ergebnis


# ---------------------------------------------------------------- Text aus Sätzen, Absätzen, Aufzählungen und Bildern

_ZEILENANFANG = re.compile(r"[ \t]*(?P<zeichen>[-*+]|\d+\.)[ \t]+(?=\S)")
_STRICH = re.compile(r"^[ \t]*[-*+][ \t]+", re.MULTILINE)
_NUR_UMBRUCH = re.compile(r"(?<=\S)[ \t]*\n(?![ \t]*\n|[ \t]*(?:[-*+]|\d+\.)[ \t])[ \t]*")  # nur Zeilenlänge der Quelle
_SATZENDE = re.compile(r"(?P<davor>\S*)(?P<ende>[.!?;])[“”\"»)\]]*\s+(?=(?P<danach>\S))")
_KEIN_SATZENDE = re.compile(
    r"(?:\w|\d+|bzw|ca|usw|etc|evtl|ggf|inkl|exkl|max|min|mind|vgl|sog|bspw|Nr|Abs|Art|Kap|Abb|Tab|Rev|Dr|Prof|Hr|Fr|Str|St)",
)


@dataclass(frozen=True)
class _Satz:
    text: str
    trenner: str  # was davor steht: "", " ", "\n" oder "\n\n"
    zeile: int
    zeichen: str = ""  # am Anfang eines Punkts einer Aufzählung: „-“ oder „2.“
    bild: int | None = None  # das wievielte Bild; der Text ist dann seine Beschreibung


def _saetze(zeile: str) -> list[str]:
    """Die Sätze einer Zeile; auch ein Strichpunkt trennt. Abkürzungen und „3. Mai“ trennen nicht."""
    ergebnis, anfang = [], 0
    for t in _SATZENDE.finditer(zeile):
        davor = re.split(r"[^\w]", t["davor"])[-1]
        if t["ende"] == ";" or not (t["danach"].islower() or t["ende"] == "." and _KEIN_SATZENDE.fullmatch(davor)):
            ergebnis.append(zeile[anfang:t.end()].strip())
            anfang = t.end()
    return [s for s in (*ergebnis, zeile[anfang:].strip()) if s]


def _zerlege_text(text: str, bildstelle: str) -> list[_Satz]:
    ergebnis: list[_Satz] = []
    leer, bilder = False, 0
    text = _NUR_UMBRUCH.sub(" ", unicodedata.normalize("NFC", text).strip())
    for nummer, zeile in enumerate(text.split("\n")):
        if not zeile.strip():
            leer = True
            continue
        trenner = "" if not ergebnis else "\n\n" if leer else "\n"
        leer = False
        if bildstelle and bildstelle in zeile:
            ergebnis.append(_Satz(zeile.replace(bildstelle, "").strip(), trenner, nummer, bild=bilder))
            bilder += 1
            continue
        anfang = _ZEILENANFANG.match(zeile)
        zeichen = "" if anfang is None else anfang["zeichen"] if anfang["zeichen"][0].isdigit() else "-"
        for satz in _saetze(zeile[anfang.end():] if anfang else zeile):
            ergebnis.append(_Satz(satz, trenner, nummer, zeichen))
            trenner, zeichen = " ", ""
    return ergebnis


def _fortgesetzte_zeilen(zuege: list[Zug], alt: list[_Satz], neu: list[_Satz]) -> dict[int, int]:
    """Zug eines neuen oder gleichen Satzes → Zug des entfernten, dessen Zeile er fortsetzt: „- ~alt~ neu“ steht so in
    einer Zeile statt in zweien."""
    ergebnis: dict[int, int] = {}
    anfang: int | None = None
    for k, z in enumerate(zuege):
        if z.neu is None:
            anfang = k if alt[z.alt].trenner != " " else anfang
            continue
        b = neu[z.neu]
        if anfang is not None and b.trenner != " ":
            a = alt[zuege[anfang].alt]
            dieselbe = alt[z.alt].zeile == a.zeile if z.alt is not None else zuege[anfang].art == ENTFERNT and z.art == NEU
            if dieselbe and a.zeichen == b.zeichen and a.bild is None and b.bild is None:
                ergebnis[k] = anfang
        anfang = None
    return ergebnis


@dataclass(frozen=True)
class Bildzug:
    """Ein Bild an seiner Stelle im Text: aus welcher Fassung, das wievielte dort, und was mit ihm geschah."""

    aus_alt: bool
    nummer: int
    art: str


@dataclass(frozen=True)
class Textvergleich:
    teile: Teile
    bilder: tuple[Bildzug, ...] = ()

    @property
    def gleich(self) -> bool:
        return unveraendert(self.teile) and all(b.art == GLEICH for b in self.bilder)


def unveraendert(teile: Teile) -> bool:
    return all(art == GLEICH for _, art in teile)


def wert_der_saetze(alt: str, neu: str) -> float:
    """Wie gut zwei Sätze zusammenpassen; 0, wenn der eine den anderen nur ersetzt."""
    if len(_woerter(alt)) > 6 and len(_woerter(neu)) > 6 and not set(schluessel(alt)) & set(schluessel(neu)):
        return 0.0  # erspart den Abgleich; ohne ein gleiches Wort wäre es ohnehin ein anderer Satz
    return _abgleich(alt, neu).wert


# [impl->req~VGL-0004~1]
# [impl->req~VGL-0005~1]
# [impl->req~VGL-0006~1]
def text_in_einem(
    alt: str, neu: str, bildstelle: str = "", bilder_alt: Sequence[str] = (), bilder_neu: Sequence[str] = ()
) -> Textvergleich:
    """Ein Text aus Sätzen, Absätzen, Aufzählungen und Bildern in beiden Fassungen; gegliedert wie der neue. ``bildstelle``
    ist das Zeichen, das an der Stelle eines Bilds vor dessen Beschreibung steht; ``bilder_alt`` und ``bilder_neu`` nennen
    der Reihe nach, woran sein Inhalt zu erkennen ist."""
    if tuple(bilder_alt) == tuple(bilder_neu) and schluessel(_STRICH.sub("", alt)) == schluessel(_STRICH.sub("", neu)):
        alt = neu  # auch ein Absatz mitten im Satz ist nur Leerraum
    a, b = _zerlege_text(alt, bildstelle), _zerlege_text(neu, bildstelle)
    inhalt = [
        [None if s.bild is None else bilder[s.bild] if s.bild < len(bilder) else "" for s in saetze]
        for saetze, bilder in ((a, bilder_alt), (b, bilder_neu))
    ]

    def wert(_: int, i: int, j: int) -> float:
        if (a[i].bild is None) != (b[j].bild is None):
            return 0.0
        if a[i].bild is not None:
            gleiches = schluessel(a[i].text) == schluessel(b[j].text) or bool(inhalt[0][i]) and inhalt[0][i] == inhalt[1][j]
            return 1.0 if gleiches else 0.0
        return wert_der_saetze(a[i].text, b[j].text)

    folgen = [tuple((x, schluessel(s.text)) for x, s in zip(i, saetze)) for i, saetze in zip(inhalt, (a, b))]
    zuege = ordne([(folgen[0], folgen[1])], wert)[0]
    fortgesetzt = _fortgesetzte_zeilen(zuege, a, b)
    ergebnis: Teile = []
    bilder: list[Bildzug] = []
    zeile_offen = False  # seit dem letzten Satz der neuen Fassung begann ein entfernter eine Zeile
    nach_bild = False
    for k, z in enumerate(zuege):
        links = a[z.alt] if z.alt is not None else None
        rechts = b[z.neu] if z.neu is not None else None
        satz = rechts or links
        trenner = satz.trenner
        if rechts is None:
            zeile_offen = zeile_offen or trenner != " "
        else:
            if k in fortgesetzt:
                trenner = " "
            elif trenner == " " and zeile_offen and not (links and links.trenner == " "):
                trenner = "\n"
            zeile_offen = False
        if ergebnis:
            if satz.bild is not None or nach_bild:
                trenner = "\n\n"
            _schreibe(ergebnis, trenner or "\n\n", GLEICH)
        nach_bild = satz.bild is not None
        if satz.bild is not None:
            _bild(ergebnis, bilder, z, links, rechts, z.art != GEAENDERT or inhalt[0][z.alt] == inhalt[1][z.neu], bildstelle)
            continue
        if k not in fortgesetzt:
            _zeichen(ergebnis, z, links, rechts, k in fortgesetzt.values())
        if links and rechts:
            ergebnis += satz_in_einem(links.text, rechts.text)
        else:
            ergebnis.append((" ".join(satz.text.split()), z.art))
            _hinweis(ergebnis, z.art)
    return Textvergleich(_zusammengefasst(ergebnis), tuple(bilder))


def _hinweis(teile: Teile, art: str) -> None:
    if art in (ENTFERNT_BLASS, NEU_BLASS):
        teile += [(" ", GLEICH), (WAR_HIER if art == ENTFERNT_BLASS else STEHT_HIER, HINWEIS)]


def _zeichen(teile: Teile, z: Zug, links: _Satz | None, rechts: _Satz | None, bleibt: bool) -> None:
    """Der Strich oder die Nummer am Anfang eines Punkts. Eine andere Nummer ist eine Änderung, ein Strich ordnet nur."""
    davor, danach = (s.zeichen if s is not None else "" for s in (links, rechts))
    if links and rechts:
        if davor != danach and any(x[:1].isdigit() for x in (davor, danach)):
            teile += [(x, art) for x, art in ((davor.strip("-"), ENTFERNT), (danach.strip("-"), NEU)) if x]
            teile.append((" ", GLEICH))
        elif danach:
            teile.append((f"{danach} ", GLEICH))
    elif davor or danach:
        teile.append((f"{davor or danach} ", GLEICH if bleibt else z.art))


def _bild(
    teile: Teile, bilder: list[Bildzug], z: Zug, links: _Satz | None, rechts: _Satz | None, gleicher_inhalt: bool, stelle: str
) -> None:
    """Ein Bild mit seiner Beschreibung. Hat es einen anderen Inhalt, steht erst das bisherige da, dann das neue."""
    if links and rechts and gleicher_inhalt:
        bilder.append(Bildzug(False, rechts.bild, GLEICH))
        teile += [(stelle, GLEICH), *satz_in_einem(links.text, rechts.text)]
        return
    dieselbe = links is not None and rechts is not None and schluessel(links.text) == schluessel(rechts.text)
    for satz, aus_alt, blass, stark in ((links, True, ENTFERNT_BLASS, ENTFERNT), (rechts, False, NEU_BLASS, NEU)):
        if satz is None:
            continue
        verschoben = z.art in (ENTFERNT_BLASS, NEU_BLASS)
        if teile and not aus_alt and links is not None:
            _schreibe(teile, "\n\n", GLEICH)
        bilder.append(Bildzug(aus_alt, satz.bild, blass if verschoben else stark))
        teile += [(stelle, GLEICH), (satz.text, blass if verschoben or dieselbe else stark)]
        _hinweis(teile, z.art)


def _zusammengefasst(teile: Teile) -> Teile:
    ergebnis: Teile = []
    for text, art in teile:
        _schreibe(ergebnis, text, art)
    return ergebnis


# [impl->req~VGL-0006~1]
def wert_in_einem(alt: str, neu: str) -> Teile:
    """Eine Angabe, die nur als Ganzes gilt, etwa eine Kennung oder die Verbindlichkeit."""
    if schluessel(alt) == schluessel(neu):
        return [(neu, GLEICH)] if neu else []
    return verbinde([[(alt, ENTFERNT)] if alt else [], [(neu, NEU)] if neu else []], " ")


# [impl->req~VGL-0006~1]
def liste_in_einem(alt: Sequence[str], neu: Sequence[str]) -> Teile:
    """Aufgezählte Angaben, deren Reihenfolge nichts bedeutet, etwa Nachweisarten. Eine entfallene steht hinter der, der sie
    folgte."""
    reihe = [(x, GLEICH if x in alt else NEU) for x in neu]
    stelle = 0
    for x in alt:
        gefunden = next((i for i, (y, _) in enumerate(reihe) if y == x), None)
        if gefunden is None:
            reihe.insert(stelle, (x, ENTFERNT))
            gefunden = stelle
        stelle = gefunden + 1
    return verbinde([[x] for x in reihe], ", ")


def verbinde(stuecke: Iterable[Teile], trenner: str) -> Teile:
    """Nichtleere Stücke hintereinander, dazwischen unmarkiert ``trenner``."""
    ergebnis: Teile = []
    for stueck in stuecke:
        if stueck:
            ergebnis += [(trenner, GLEICH)] * bool(ergebnis) + stueck
    return _zusammengefasst(ergebnis)


def fassung_aus(teile: Teile, neu: bool) -> str:
    """Der alte oder der neue Text allein, zurückgewonnen aus dem gemeinsamen."""
    fremd = (*(NUR_ALT if neu else NUR_NEU), HINWEIS)
    return "".join(text if art not in fremd else " " for text, art in teile)
