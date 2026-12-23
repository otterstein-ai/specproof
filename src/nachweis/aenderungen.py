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
    gruende: tuple[str, ...] = ()  # Änderungsgründe, die im alten Stand noch nicht dabeistanden
    nur_zuordnung: bool = False  # nur die Zeilen ``Kundenkennung:`` oder ``Teil von:`` sind anders
    bild_geaendert: tuple[bool, ...] = ()  # je Bild der neuen Fassung: Es gab es schon, mit anderem Inhalt
    fassung_alt: kennungen.Anforderung | None = field(default=None, compare=False)
    fassung_neu: kennungen.Anforderung | None = field(default=None, compare=False)

    # [impl->req~ABN-0023~1]
    @property
    def geaenderte_bilder(self) -> tuple[str, ...]:
        """Die Beschreibungen der geänderten Bilder."""
        bilder = self.fassung_neu.teile.bilder if self.fassung_neu is not None else ()
        return tuple(b.beschreibung for b, geaendert in zip(bilder, self.bild_geaendert) if geaendert)

    # [impl->req~ABN-0015~1]
    @property
    def ohne_grund(self) -> bool:
        """Geändert, aber niemand hat gesagt, warum. Eine andere Zuordnung allein erklärt sich selbst."""
        beide = self.fassung_alt is not None and self.fassung_neu is not None
        return beide and not self.gruende and not self.nur_zuordnung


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


ZUORDNUNG = (kennungen.FELD_KUNDENKENNUNG, kennungen.FELD_TEIL_VON)


# [impl->req~ABN-0004~4]
def inhalt(a: kennungen.Anforderung, mit_zuordnung: bool = True) -> str:
    """Was der Auftraggeber freigibt: der Text ohne den Änderungsgrund und die Bilder nach ihrem Inhalt. Leerraum ist
    vereinheitlicht: Zeilenumbrüche und Einrückung allein sind keine Änderung."""
    text = f"{a.titel}\n{kennungen.ohne_felder(a.text, () if mit_zuordnung else ZUORDNUNG)}"
    return " ".join([*text.split(), *a.bildkennungen])


# [impl->req~ABN-0023~1]
def _bild_geaendert(alt: kennungen.Anforderung, neu: kennungen.Anforderung) -> tuple[bool, ...]:
    """Je Bild der neuen Fassung, ob es dasselbe Bild in der alten mit anderem Inhalt gab. Dasselbe heißt: gleicher Pfad,
    sonst gleiche Beschreibung, denn wer ein Bild ersetzt, gibt ihm am besten einen neuen Dateinamen."""
    vorher = list(zip(alt.teile.bilder, alt.bildkennungen))
    ergebnis = []
    for bild, kennung in zip(neu.teile.bilder, neu.bildkennungen):
        gleich = [k for b, k in vorher if b.pfad == bild.pfad] or [k for b, k in vorher if b.beschreibung == bild.beschreibung]
        ergebnis.append(bool(gleich) and kennung not in gleich)
    return tuple(ergebnis)


# [impl->req~ABN-0015~1]
# [impl->req~ABN-0016~1]
def _verglichen(alt: kennungen.Anforderung, neu: kennungen.Anforderung) -> dict:
    """Die Angaben zu einer Anforderung, die es in beiden Ständen gibt."""
    return {
        "kunde": neu.kundenkennungen,
        "kunde_alt": alt.kundenkennungen,
        "gruende": tuple(g for g in neu.aenderungsgruende if g not in alt.aenderungsgruende),
        "bild_geaendert": _bild_geaendert(alt, neu),
        "nur_zuordnung": inhalt(alt) != inhalt(neu) and inhalt(alt, False) == inhalt(neu, False),
        "fassung_alt": alt,
        "fassung_neu": neu,
    }


# [impl->req~ABN-0003~2]
# [impl->req~ABN-0004~4]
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
        angaben = _verglichen(a_alt, a)
        if revision_alt != revision:
            ergebnis.geaendert.append(Eintrag(kennung, a.titel, revision_alt, revision, **angaben))
            continue
        # Eine andere Zerlegung kann die Bedeutung ändern; ob sie es tut, sieht nur, wer freigibt.
        davor, danach = teile_vorher.get(kennung, []), teile_nachher.get(kennung, [])
        dazu, weg = tuple(t for t in danach if t not in davor), tuple(t for t in davor if t not in danach)
        if dazu or weg or inhalt(a_alt) != inhalt(a):
            if dazu or weg:
                angaben["nur_zuordnung"] = False
            ergebnis.text_geaendert.append(
                Eintrag(kennung, a.titel, revision_alt, revision, **angaben, teile_neu=dazu, teile_weg=weg)
            )
        else:
            ergebnis.unveraendert += 1
    for kennung, (revision, a) in vorher.items():
        if kennung not in nachher:
            ergebnis.entfallen.append(
                Eintrag(kennung, a.titel, revision_alt=revision, kunde=a.kundenkennungen, fassung_alt=a)
            )
    for liste in (ergebnis.neu, ergebnis.geaendert, ergebnis.entfallen, ergebnis.text_geaendert):
        liste.sort(key=lambda e: e.kennung)
    return ergebnis
