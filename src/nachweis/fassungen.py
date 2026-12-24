"""Zwei Fassungen einer Anforderung nebeneinandergelegt: die Felder, wie der Auftraggeber sie liest, mit Markierung.

Verglichen wird Feld für Feld der lesbare Text ohne Markdown. Szenarien gehören über ihren Namen zusammen.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from . import kennungen, unterschiede
from .kennungen import BILDSTELLE
from .satz import ENTFERNT, IN_WORTEN, NEU, fliesstext, nachweisarten_in_worten

Schritte = tuple[tuple[str, str], ...]  # (Schlüsselwort, Text)


# [impl->req~ABN-0022~1]
def ohne_markdown(text: str, bildstelle: str = "Bild: ") -> str:
    """Lesbarer Text; an der Stelle eines Bilds steht „Bild: “ und seine Beschreibung."""
    text = re.sub(r"^#{1,6}\s+", "", text, flags=re.MULTILINE)
    return text.replace("**", "").replace("`", "").replace(BILDSTELLE, bildstelle)


@dataclass(frozen=True)
class Fassung:
    """Eine Anforderung im Wortlaut des Freigabedokuments."""

    titel: str
    wort: str  # Verbindlichkeit in Worten
    aussage: str
    nachweis: str  # verlangte Nachweisarten in Worten
    szenarien: tuple[tuple[str, Schritte], ...]


def fassung(a: kennungen.Anforderung, bildstelle: str = "Bild: ") -> Fassung:
    """Mit ``BILDSTELLE`` bleibt in der Aussage kenntlich, wo ein Bild hingehört (``satz.wortlaut_in_worten``)."""
    t = a.teile
    return Fassung(
        titel=ohne_markdown(a.titel),
        wort=IN_WORTEN[a.stufe],
        aussage=fliesstext(ohne_markdown(t.aussage, bildstelle)),
        nachweis=nachweisarten_in_worten(t.needs),
        szenarien=tuple((ohne_markdown(s.titel), tuple((w, ohne_markdown(x)) for w, x in s.schritte)) for s in t.szenarien),
    )


def _text(stueck: unterschiede.Stueck, marke: tuple[str, str]) -> str:
    return "".join(f"{marke[0]}{text}{marke[1]}" if nur_hier else text for text, nur_hier in stueck)


def _flach(schritte: Schritte) -> list[str]:
    return [text for schritt in schritte for text in schritt]


def _schritte(stuecke: list[unterschiede.Stueck], marke: tuple[str, str]) -> Schritte:
    texte = [_text(s, marke) for s in stuecke]
    return tuple(zip(texte[::2], texte[1::2]))


def _benannt(szenarien: tuple[tuple[str, Schritte], ...]) -> list[tuple[tuple[str, int], Schritte]]:
    """((Name, wievieltes mit diesem Namen), Schritte) – doppelte Namen gehören der Reihe nach zusammen."""
    gezaehlt: Counter[str] = Counter()
    ergebnis = []
    for name, schritte in szenarien:
        gezaehlt[name] += 1
        ergebnis.append(((name, gezaehlt[name]), schritte))
    return ergebnis


# [impl->req~ABN-0017~1]
def _szenarien(alt: Fassung, neu: Fassung) -> tuple[tuple, tuple, bool]:
    """Die Szenarien beider Fassungen mit Markierung und ob es einen Unterschied gibt. Eines ohne Gegenstück ist mit
    Namen und allen Schritten markiert."""
    vorher, nachher = _benannt(alt.szenarien), _benannt(neu.szenarien)
    davor, danach = dict(vorher), dict(nachher)
    beide = {k: unterschiede.vergleiche(_flach(davor[k]), _flach(danach[k])) for k in davor if k in danach}
    seiten, anders = [], False
    for szenarien, seite, marke in ((vorher, 0, ENTFERNT), (nachher, 1, NEU)):
        ergebnis = []
        for schluessel, schritte in szenarien:
            name = schluessel[0]
            if schluessel in beide:
                stuecke = beide[schluessel][seite]
                anders = anders or unterschiede.markiert(stuecke)
            else:
                stuecke, name, anders = unterschiede.ganz(_flach(schritte)), _text(unterschiede.ganz([name])[0], marke), True
            ergebnis.append((name, _schritte(stuecke, marke)))
        seiten.append(tuple(ergebnis))
    return seiten[0], seiten[1], anders


def _mit_marken(alt: str, neu: str) -> str:
    """Ein Text aus beiden Fassungen. Eine Marke reicht nie über einen Umbruch, damit jede Zeile für sich steht."""
    marken = {unterschiede.ENTFERNT: ENTFERNT, unterschiede.NEU: NEU}
    teile = []
    for text, art in unterschiede.in_einem(alt, neu):
        if art in marken:
            davor, danach = marken[art]
            text = "\n".join(f"{davor}{z}{danach}" if z.strip() else z for z in text.split("\n"))
        teile.append(text)
    return "".join(teile)


def _szenario_als_text(szenarien: tuple[tuple[str, Schritte], ...]) -> dict[tuple[str, int], str]:
    return {k: "\n".join(" ".join(x for x in s if x) for s in schritte) for k, schritte in _benannt(szenarien)}


# [impl->req~HIS-0002~1]
def unterschied(alt: Fassung, neu: Fassung) -> list[tuple[str, str]]:
    """Was sich im Wortlaut geändert hat: [(„Titel“, „Aussage“ oder „Szenario …“, Text mit Marken)], nur die geänderten
    Teile. Die Feldzeilen gehören nicht dazu. Leer, wenn der lesbare Text gleich geblieben ist."""
    vorher, nachher = _szenario_als_text(alt.szenarien), _szenario_als_text(neu.szenarien)
    paare = [("Titel", alt.titel, neu.titel), ("Aussage", alt.aussage, neu.aussage)]
    paare += [(f"Szenario „{k[0]}“", vorher[k], text) for k, text in nachher.items() if k in vorher]
    ergebnis = [(name, _mit_marken(davor, danach)) for name, davor, danach in paare]
    ergebnis = [(name, text) for name, text in ergebnis if ENTFERNT[0] in text or NEU[0] in text]
    ergebnis += [(f"Szenario „{k[0]}“ (neu)", _mit_marken("", text)) for k, text in nachher.items() if k not in vorher]
    ergebnis += [(f"Szenario „{k[0]}“ (entfallen)", _mit_marken(text, "")) for k, text in vorher.items() if k not in nachher]
    return ergebnis


# [impl->req~HIS-0008~1]
def als_text(a: kennungen.Anforderung) -> str:
    """Der ganze Block mit Titel, Kennung, Feldzeilen und Szenarien, ohne Markdown."""
    return ohne_markdown("\n".join([a.titel, *a.kennungen, "", a.text])).strip()


# [impl->req~ABN-0017~1]
# [impl->req~GLO-0004~1]
def text_gegenueber(alt: str, neu: str) -> tuple[str, str, bool]:
    """Ein Text in beiden Fassungen, Entferntes und Neues markiert, und ob es einen Unterschied gibt."""
    stuecke_alt, stuecke_neu = unterschiede.vergleiche([alt], [neu])
    anders = unterschiede.markiert(stuecke_alt) or unterschiede.markiert(stuecke_neu)
    return _text(stuecke_alt[0], ENTFERNT), _text(stuecke_neu[0], NEU), anders


# [impl->req~ABN-0017~1]
def gegenueber(alt: Fassung, neu: Fassung) -> tuple[Fassung, Fassung, bool]:
    """Beide Fassungen mit Markierung – Entferntes in der alten, Neues in der neuen – und ob es einen Unterschied gibt."""
    felder_alt: dict = {}
    felder_neu: dict = {}
    anders = False
    for feld in ("titel", "wort", "aussage", "nachweis"):
        felder_alt[feld], felder_neu[feld], feld_anders = text_gegenueber(getattr(alt, feld), getattr(neu, feld))
        anders = anders or feld_anders
    felder_alt["szenarien"], felder_neu["szenarien"], andere_szenarien = _szenarien(alt, neu)
    return Fassung(**felder_alt), Fassung(**felder_neu), anders or andere_szenarien
