"""Vergleicht die Anforderungen zweier Stände: neu, geändert, entfallen, Text geändert bei gleicher Revision."""

from __future__ import annotations

from dataclasses import dataclass, field

from . import gliederung, kennungen


@dataclass(frozen=True)
class Eintrag:
    kennung: str  # ohne Revision
    titel: str
    revision_alt: str = ""
    revision_neu: str = ""
    kunde: tuple[str, ...] = ()  # Kundenkennungen; bei entfallenen die des alten Stands
    kunde_alt: tuple[str, ...] = ()  # Kundenkennungen im alten Stand, wenn es einen gibt
    teile_neu: tuple[str, ...] = ()  # bei gleicher Revision hinzugekommene Teilanforderungen, ohne Revision
    teile_weg: tuple[str, ...] = ()  # weggefallene, ebenso


@dataclass
class Aenderungen:
    von: str
    bis: str
    neu: list[Eintrag] = field(default_factory=list)
    geaendert: list[Eintrag] = field(default_factory=list)
    entfallen: list[Eintrag] = field(default_factory=list)
    text_geaendert: list[Eintrag] = field(default_factory=list)
    unveraendert: int = 0

    @property
    def leer(self) -> bool:
        return not (self.neu or self.geaendert or self.entfallen or self.text_geaendert)


def _verzeichnis(anforderungen: list[kennungen.Anforderung]) -> dict[str, tuple[str, kennungen.Anforderung]]:
    """Kennung ohne Revision → (Revision, Anforderung); Blöcke ohne genau eine Kennung meldet die Prüfung."""
    ergebnis = {}
    for a in anforderungen:
        if len(a.kennungen) == 1:
            ohne, revision = a.kennungen[0].rsplit("~", 1)
            ergebnis[ohne] = (revision, a)
    return ergebnis


def _inhalt(a: kennungen.Anforderung) -> str:
    # Leerraum vereinheitlichen: Zeilenumbrüche und Einrückung allein sind keine Änderung.
    return " ".join(f"{a.titel}\n{a.text}".split())


# [impl->req~ABN-0003~2]
# [impl->req~ABN-0004~2]
# [impl->req~KUN-0005~1]
# [impl->req~TEI-0008~1]
def vergleiche(
    alt: list[kennungen.Anforderung], neu: list[kennungen.Anforderung], von: str, bis: str
) -> Aenderungen:
    ergebnis = Aenderungen(von=von, bis=bis)
    vorher, nachher = _verzeichnis(alt), _verzeichnis(neu)
    teile_vorher, teile_nachher = (gliederung.teile_je_oberanforderung(x) for x in (alt, neu))
    for kennung, (revision, a) in nachher.items():
        if kennung not in vorher:
            ergebnis.neu.append(Eintrag(kennung, a.titel, revision_neu=revision, kunde=a.kundenkennungen))
            continue
        revision_alt, a_alt = vorher[kennung]
        kunde = {"kunde": a.kundenkennungen, "kunde_alt": a_alt.kundenkennungen}
        if revision_alt != revision:
            ergebnis.geaendert.append(Eintrag(kennung, a.titel, revision_alt, revision, **kunde))
            continue
        # Eine andere Zerlegung kann die Bedeutung ändern; ob sie es tut, sieht nur, wer freigibt.
        davor, danach = teile_vorher.get(kennung, []), teile_nachher.get(kennung, [])
        dazu, weg = tuple(t for t in danach if t not in davor), tuple(t for t in davor if t not in danach)
        if dazu or weg or _inhalt(a_alt) != _inhalt(a):
            ergebnis.text_geaendert.append(
                Eintrag(kennung, a.titel, revision_alt, revision, **kunde, teile_neu=dazu, teile_weg=weg)
            )
        else:
            ergebnis.unveraendert += 1
    for kennung, (revision, a) in vorher.items():
        if kennung not in nachher:
            ergebnis.entfallen.append(Eintrag(kennung, a.titel, revision_alt=revision, kunde=a.kundenkennungen))
    for liste in (ergebnis.neu, ergebnis.geaendert, ergebnis.entfallen, ergebnis.text_geaendert):
        liste.sort(key=lambda e: e.kennung)
    return ergebnis
