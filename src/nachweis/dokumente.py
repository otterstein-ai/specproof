"""Druckfertige Dokumente als PDF: Freigabedokument und Abnahmeprotokoll (ADR 0004).

Beide teilen Satz und Gestaltung mit Prüfzeugnis und Nachweismatrix (``satz``): erste Seite mit Logos, Art,
Projekt, Parteien, Soll, Ist und Zeitpunkt; Fußzeile mit Stand und Seite, bei einem Entwurf „ENTWURF“. Beide werden
unterschrieben und nennen dort auch Baseline und Zeitpunkt.

- **Freigabedokument:** jede gültige Anforderung im Wortlaut, nach Bereich gruppiert, davor die Änderungen
  gegenüber der vorigen Baseline, die Zuordnung zum Kundendokument, die Klärungen und die Begriffe des Glossars,
  am Ende die Freigabe mit Unterschriftsfeld des Auftraggebers.
- **Abnahmeprotokoll:** Urteil und Zählung aus der Matrix desselben Laufs, offene Punkte, begründete Abweichungen,
  Felder für weitere Mängel, die Abnahmeerklärung zum Ankreuzen und die Unterschriften beider Seiten.
- **Offene Klärungen:** die offenen Punkte der Klärungsliste je Zuständigem, zum Verschicken.
- **Änderungsprotokoll:** die Historie jeder Anforderung aus Git, für das Team und nicht für den Auftraggeber.
"""

from __future__ import annotations

import textwrap
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from itertools import zip_longest
from pathlib import Path
from typing import TypeVar

from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import CondPageBreak, Indenter, KeepTogether, PageBreak, Paragraph, Spacer, Table

from . import __version__, gliederung, glossar, historie, kennungen, kuerzel
from .aenderungen import Aenderungen, Eintrag, inhalt
from .fassungen import Fassung, fassung, gegenueber, ohne_markdown, text_gegenueber
from .kennungen import BILDSTELLE
from .klaerungen import ARTEN, AUFTRAG, Freigabeteil, Punkt, satz_der_ersten_seite
from .gestaltung import Gestaltung
from .kundendokument import NICHT_AUFGEGRIFFEN, Abdeckung, Zuordnung
from .matrix import BEGRUENDET, ERFUELLT, METHODEN, NICHT_ERFUELLT, OPTIONAL, Matrix, teile_text
from .satz import (
    BREITE, EINZUG, ENTFERNT, ETIKETT, GRUEN, H2, H3, HINTERGRUND, KLEIN, NEU, OHNE_BEREICH, TEXT, TEXT_FETT, ZELLE,
    ZELLE_FETT, Abbildung, Kopf, absaetze, abweichung, angekreuzt, aussagen, datum, einzug, erste_seite, gruppenkopf, gruppentitel,
    kacheln, kennung_text, kennung_zelle, kunden_text, logos, markup, mit_symbol, ohne_rand, p, setze, soll_ist, spalten,
    symbol, tabelle, untereinander, unterschriften, urteil, verbindlichkeit_merkmal, wort_breite, wortlaut_in_worten,
    zeitpunkt,
)
from .stand import Stand, entwurfsgrund

ENTWURF_FREIGABE = "Entwurf – nicht freigabefähig"
MASSGEBLICH = "Maßgeblich ist der Wortlaut"
MASSGEBLICH_MIT_BILDERN = "Maßgeblich sind Wortlaut und Bilder"
ENTWURF_ABNAHME = "Entwurf – nicht abnahmefähig"


@dataclass(frozen=True)
class Projekt:
    name: str = ""
    auftraggeber: str = ""
    auftragnehmer: str = ""


def _kopf(art: str, projekt: Projekt, s: Stand, baseline: str, entwurf: bool, **weiteres) -> Kopf:
    return Kopf(
        art=art,
        projekt=projekt.name,
        auftraggeber=projekt.auftraggeber,
        auftragnehmer=projekt.auftragnehmer,
        baseline=baseline,
        commit=s.commit,
        tags=tuple(s.tags),
        zeitpunkt=s.zeitpunkt,
        erzeugt_mit=f"nachweis {__version__}",
        entwurf=entwurf,
        **weiteres,
    )


def _alle(anzahl: int) -> str:
    return "die eine Anforderung" if anzahl == 1 else f"alle {anzahl} Anforderungen"


# ---------------------------------------------------------------- Freigabedokument

ABSCHNITTE = (
    ("neu", "Neu"),
    ("geaendert", "Geändert"),
    ("entfallen", "Entfallen"),
    ("text_geaendert", "Text geändert, Revision gleich"),
)
_ZUSAMMENFASSUNG = {
    "neu": "neu",
    "geaendert": "geändert",
    "entfallen": "entfallen",
    "text_geaendert": "Text geändert bei gleicher Revision",
}


def aenderungen_text(a: Aenderungen) -> str:
    """„1 neu, 1 geändert, 0 entfallen, 0 Text geändert bei gleicher Revision, 3 unverändert“."""
    return ", ".join(f"{len(getattr(a, feld))} {_ZUSAMMENFASSUNG[feld]}" for feld, _ in ABSCHNITTE) + (
        f", {a.unveraendert} unverändert"
    )


# [impl->req~KUN-0005~1]
def _kunde_im_vergleich(feld: str, x) -> tuple[str, ...]:
    """Die Kundenkennungen eines Eintrags; hat sich die Zuordnung geändert, alt → neu."""
    if feld in ("geaendert", "text_geaendert") and x.kunde_alt != x.kunde:
        return (f"{', '.join(x.kunde_alt) or 'keine'} → {', '.join(x.kunde) or 'keine'}",)
    return x.kunde


def _revision(feld: str, alt: str, neu: str) -> str:
    if feld == "geaendert":
        return f"Rev. {alt} → Rev. {neu}"
    return f"Rev. {neu or alt}"


# [impl->req~TEI-0008~1]
def zerlegung_text(x: Eintrag) -> str:
    """„Teile hinzugekommen: FNC-0014; weggefallen: FNC-0012“; ohne geänderte Zerlegung leer."""
    angaben = [("hinzugekommen", x.teile_neu), ("weggefallen", x.teile_weg)]
    texte = [f"{wort}: {', '.join(kennungen.kurzname(t) for t in teile)}" for wort, teile in angaben if teile]
    return f"Teile {'; '.join(texte)}" if texte else ""


def _titel_im_vergleich(x: Eintrag) -> Paragraph | list:
    zerlegung = zerlegung_text(x)
    return [p(x.titel, ZELLE), p(zerlegung, KLEIN)] if zerlegung else p(x.titel, ZELLE)


KEIN_GRUND = "kein Grund angegeben"
ZEICHENERKLAERUNG = (
    f"In der bisherigen Fassung ist {ENTFERNT[0]}Entferntes durchgestrichen{ENTFERNT[1]}, in der neuen "
    f"{NEU[0]}Neues unterstrichen{NEU[1]}."
)
NUR_REIHENFOLGE = "Wortlaut gleich; geändert haben sich nur Reihenfolge oder Auszeichnung."
NUR_REVISION = "Wortlaut gleich; geändert hat sich nur die Revision."


# [impl->req~ABN-0016~1]
def _teil_von_im_vergleich(alt: str | None, neu: str | None) -> str:
    """„Teil von FNC-0010 Rev. 1 → Rev. 2“, bei einer anderen Oberanforderung beide mit Kennung."""
    if alt and neu and kennungen.ohne_revision(alt) == kennungen.ohne_revision(neu):
        return f"Teil von {_kurz(alt)} → Rev. {neu.rsplit('~', 1)[1]}"
    return f"Teil von {_kurz(alt) if alt else 'keiner'} → {_kurz(neu) if neu else 'keiner'}"


# [impl->req~ABN-0016~1]
def _angaben_im_vergleich(x: Eintrag) -> list[str]:
    """Was sich außerhalb des Wortlauts geändert hat: Bezug zum Kundendokument, Oberanforderung, Teile, Sichtbarkeit."""
    alt, neu = x.fassung_alt, x.fassung_neu
    angaben = []
    if x.kunde_alt != x.kunde:
        angaben.append(f"Kundenkennung {_kunde_im_vergleich('geaendert', x)[0]}")
    if alt.teil_von != neu.teil_von:
        angaben.append(_teil_von_im_vergleich(alt.teil_von, neu.teil_von))
    if zerlegung_text(x):
        angaben.append(zerlegung_text(x))
    if alt.intern != neu.intern:
        angaben.append(f"Sichtbarkeit {' → '.join('intern' if a.intern else 'für den Auftraggeber' for a in (alt, neu))}")
    return angaben


BILD_GEAENDERT = "Bild geändert"


@dataclass(frozen=True)
class Bilder:
    """Die Bilder beider Stände nach ihrer Objektkennung; None ist eines, das sich nicht lesen lässt."""

    je_kennung: dict[str, ImageReader | None] = field(default_factory=dict)

    # [impl->req~ABN-0023~1]
    def von(self, a: kennungen.Anforderung, aus: str = "", geaendert: tuple[bool, ...] = ()) -> list[Abbildung]:
        """Je Bild dieser Fassung, was an seiner Stelle steht. ``aus`` ist die Baseline, aus der die Fassung kommt."""
        return [
            Abbildung(
                self.je_kennung.get(kennung),
                hinweis=f"Bild aus {aus} nicht lesbar" if aus else f"Bild {b.pfad} nicht lesbar",
                vermerk=BILD_GEAENDERT if anders else "",
            )
            for b, kennung, anders in zip_longest(a.teile.bilder, a.bildkennungen, geaendert)
        ]


# [impl->req~ABN-0016~1]
def _fassung(f: Fassung, bezeichnung: str, abbildungen: list[Abbildung]) -> list:
    """Eine Fassung vollständig: Bezeichnung, Titel, Verbindlichkeit, Aussage mit Bildern, Nachweisarten und Szenarien."""
    text = wortlaut_in_worten(f.aussage, f.nachweis, f.szenarien, BREITE - EINZUG, f.wort, abbildungen)
    anfang = [p(bezeichnung, ETIKETT), Spacer(1, 2), p(f.titel, TEXT_FETT), *text[:1]]
    return [Spacer(1, 8), Indenter(left=EINZUG), KeepTogether(anfang), *text[1:], Indenter(left=-EINZUG)]


# [impl->req~ABN-0015~1]
# [impl->req~ABN-0016~1]
# [impl->req~ABN-0017~1]
# [impl->req~ABN-0023~1]
def _im_wortlaut(feld: str, x: Eintrag, von: str, bilder: Bilder) -> list:
    """Eine geänderte oder entfallene Anforderung unter der Tabelle ihrer Gruppe: warum, was galt, was gilt."""
    bisher = f"Bisher ({von}, Rev. {x.revision_alt})"
    revision = _revision(feld, x.revision_alt, x.revision_neu)
    kopf = [p(f"{x.kennung.removeprefix('req~')} {revision}  {ohne_markdown(x.titel)}", H3)]
    if x.fassung_neu is None:
        f = fassung(x.fassung_alt, BILDSTELLE)
        return [CondPageBreak(35 * mm), Spacer(1, 10), *kopf, *_fassung(f, bisher, bilder.von(x.fassung_alt, von))]
    gruende = [ohne_markdown(g) for g in x.gruende] or ([KEIN_GRUND] if x.ohne_grund else [])
    kopf += [Paragraph(f"<b>Änderungsgrund:</b> {markup(g)}", TEXT) for g in gruende]
    angaben = _angaben_im_vergleich(x)
    kopf += [p(a, TEXT) for a in angaben]
    teile = [CondPageBreak(35 * mm), Spacer(1, 10), *kopf]
    if x.nur_zuordnung:
        return teile + ([] if angaben else [p(NUR_REIHENFOLGE, KLEIN)])
    alt, neu, anders = gegenueber(fassung(x.fassung_alt, BILDSTELLE), fassung(x.fassung_neu, BILDSTELLE))
    if not anders:
        teile.append(p(_wortlaut_gleich(x, bool(angaben)), KLEIN))
    return [
        *teile,
        *_fassung(alt, bisher, bilder.von(x.fassung_alt, von)),
        *_fassung(neu, f"Neu (Rev. {x.revision_neu})", bilder.von(x.fassung_neu, geaendert=x.bild_geaendert)),
    ]


# [impl->req~ABN-0017~1]
# [impl->req~ABN-0023~1]
def _wortlaut_gleich(x: Eintrag, angaben: bool) -> str:
    """Was sich geändert hat, wenn der lesbare Text beider Fassungen gleich ist."""
    if x.geaenderte_bilder:
        return f"Wortlaut gleich; {BILD_GEAENDERT}: {', '.join(f'„{b}“' for b in x.geaenderte_bilder)}."
    if angaben:
        return "Wortlaut gleich."
    return NUR_REVISION if inhalt(x.fassung_alt) == inhalt(x.fassung_neu) else NUR_REIHENFOLGE


# [impl->req~ABN-0003~2]
# [impl->req~ABN-0004~4]
# [impl->req~TEI-0008~1]
def _aenderungen(a: Aenderungen, bilder: Bilder = Bilder()) -> list:
    """Neu, geändert (alte und neue Revision), entfallen und „Text geändert, Revision gleich“ je als Tabelle, darunter
    die geänderten mit Grund und beiden Fassungen und die entfallenen mit der letzten; die unveränderten nur als Zahl."""
    teile: list = [CondPageBreak(50 * mm), p(f"Änderungen gegenüber {a.von}", H2), p(aenderungen_text(a) + ".", KLEIN)]
    erklaert = False
    for feld, name in ABSCHNITTE:
        eintraege = getattr(a, feld)
        if not eintraege:
            continue
        teile += [Spacer(1, 10 if teile[3:] else 4), p(name, H3), Spacer(1, 2)]
        if feld == "text_geaendert":
            was = ["Der Text"]
            was += ["ein Bild"] if any(x.geaenderte_bilder for x in eintraege) else []
            was += ["die Zerlegung in Teile"] if any(zerlegung_text(x) for x in eintraege) else []
            teile.append(p(
                f"{' oder '.join(was)} hat sich geändert, die Revision nicht. Das ist bei einer reinen Umformulierung erlaubt – "
                "bitte prüfen, ob die Bedeutung gleich geblieben ist.",
                KLEIN,
            ))
        zeilen = [spalten("Kennung", "Revision", "Titel")] + [
            [kennung_zelle(x.kennung.removeprefix("req~"), _kunde_im_vergleich(feld, x)),
             p(_revision(feld, x.revision_alt, x.revision_neu), ZELLE),
             _titel_im_vergleich(x)]
            for x in eintraege
        ]
        teile.append(tabelle(zeilen, [30, 34, None]))
        mit_wortlaut = [x for x in eintraege if x.fassung_alt is not None]
        if not erklaert and any(x.fassung_neu is not None and not x.nur_zuordnung for x in mit_wortlaut):
            teile += [Spacer(1, 4), p(ZEICHENERKLAERUNG, KLEIN)]
            erklaert = True
        for x in mit_wortlaut:
            teile += _im_wortlaut(feld, x, a.von, bilder)
    return teile


def _breite_der_begriffe(begriffe: Iterable[glossar.Begriff]) -> float:
    return wort_breite((b.begriff for b in begriffe), 30, 55, ZELLE_FETT)


def _mit_kundenwort(b: glossar.Begriff) -> list:
    """Bedeutung und darunter, wie der Auftraggeber den Begriff nennt."""
    return [p(b.bedeutung, ZELLE), *([p(f"Kundenwort: {b.kundenwort}", KLEIN)] if b.kundenwort else [])]


def _begriff_gegenueber(g: glossar.Geaendert) -> tuple[list, list]:
    """Bisherige und neue Bedeutung mit markierten Unterschieden, darunter das Kundenwort, wenn eine Fassung eines hat."""
    alt, neu, _ = text_gegenueber(g.alt.bedeutung, g.neu.bedeutung)
    seiten = [p(alt, ZELLE)], [p(neu, ZELLE)]
    if g.alt.kundenwort or g.neu.kundenwort:
        for seite, wort in zip(seiten, text_gegenueber(g.alt.kundenwort, g.neu.kundenwort)):
            seite.append(p(f"Kundenwort: {wort or 'keines'}", KLEIN))
    return seiten


def _betroffen(g: glossar.Geaendert, titel: dict[str, str]) -> Paragraph:
    """Je Anforderung aus dem Bezug, ob sich ihre Revision mit der Bedeutung geändert hat."""
    if not g.betroffen:
        return p(ALLGEMEIN, ZELLE)
    zeilen = []
    for x in g.betroffen:
        revision = x.revision.replace(" ", "\u00a0")  # „Rev. 1 -> Rev. 2“ bleibt in einer Zeile
        zeilen.append(f"{x.bezug} {titel.get(x.bezug, '')}".rstrip() + (f" – {revision}" if revision else ""))
    return untereinander(zeilen, ZELLE)


# [impl->req~GLO-0004~1]
def _begriffe_im_vergleich(a: glossar.Aenderungen, titel: dict[str, str]) -> list:
    """Teil „Begriffe“ unter den Änderungen: neue, geänderte mit beiden Bedeutungen und entfallene mit der letzten."""
    teile: list = [CondPageBreak(40 * mm), Spacer(1, 10), p(BEGRIFFE, H3)]
    if a.ohne_glossar:
        return [*teile, p(glossar.ohne_glossar_text(a), KLEIN)]
    teile.append(p(glossar.aenderungen_text(a) + ".", KLEIN))
    links = _breite_der_begriffe([*a.neu, *(g.neu for g in a.geaendert), *a.entfallen])
    if a.neu:
        teile += [Spacer(1, 4), tabelle(
            [spalten("Neu", "Bedeutung")] + [[p(b.begriff, ZELLE_FETT), _mit_kundenwort(b)] for b in a.neu], [links, None]
        )]
    if a.geaendert:
        teile += [Spacer(1, 4), p(ZEICHENERKLAERUNG, KLEIN), Spacer(1, 2), tabelle(
            [spalten("Geändert", f"Bisher ({a.von})", "Neu", "Betroffene Anforderungen")]
            + [[p(g.neu.begriff, ZELLE_FETT), *_begriff_gegenueber(g), _betroffen(g, titel)] for g in a.geaendert],
            [links, (BREITE / mm - links - 42) / 2, None, 42],
        )]
    if a.entfallen:
        teile += [Spacer(1, 4), tabelle(
            [spalten("Entfallen", "Letzte Bedeutung")] + [[p(b.begriff, ZELLE_FETT), _mit_kundenwort(b)] for b in a.entfallen],
            [links, None],
        )]
    return teile


T = TypeVar("T")


# [impl->req~TEI-0007~1]
def gruppiere(
    eintraege: Iterable[T], anforderung: Callable[[T], kennungen.Anforderung], bereiche: dict[str, str] | None
) -> list[tuple[str, str, list[gliederung.Platz[T]]]]:
    """[(Name, Kürzel, Plätze)]: mit Legende nach Bereich, sonst nach Fähigkeit. Ein Teil steht in der Gruppe seiner
    Oberanforderung. ``anforderung`` nennt zu jedem Eintrag die Anforderung, nach der er sich richtet."""

    def kennung(e: T) -> str:
        a = anforderung(e)
        return kennungen.ohne_revision(a.kennungen[0]) if len(a.kennungen) == 1 else a.titel

    def name(e: T) -> str:
        a = anforderung(e)
        if bereiche is None:
            return a.faehigkeit
        return next((x for x in (kuerzel.bereich(k, bereiche) for k in a.kennungen) if x), OHNE_BEREICH)

    ergebnis = []
    for n, plaetze in gliederung.gliedere(eintraege, kennung, lambda e: anforderung(e).teil_von, name):
        treffer = kuerzel.KURZNAME.fullmatch(kennungen.kurzname(kennung(plaetze[0].eintrag)))
        kurz = treffer.group(1) if treffer and bereiche is not None and n != OHNE_BEREICH else ""
        ergebnis.append((n, kurz, plaetze))
    return ergebnis


def gruppen(
    anforderungen: list[kennungen.Anforderung], bereiche: dict[str, str] | None
) -> tuple[str, list[tuple[str, str, list[gliederung.Platz[kennungen.Anforderung]]]]]:
    """(Art der Gruppe, ``gruppiere``) für die gültigen Anforderungen; Blöcke ohne genau eine Kennung meldet die Prüfung.
    Die Gliederungsnummern gelten auch in der Nachweismatrix."""
    eindeutige = [a for a in anforderungen if len(a.kennungen) == 1]
    return ("Bereich" if bereiche is not None else "Fähigkeit"), gruppiere(eindeutige, lambda a: a, bereiche)


def _kurz(kennung: str) -> str:
    """``req~SAF-0001~1`` → „SAF-0001 Rev. 1“."""
    name, revision = kennung.rsplit("~", 1)
    return kennung_text(name, revision)


def _entfallen_und_offen(ab: Abdeckung) -> list:
    """Die entfallenen Kennungen mit Grund und die nicht aufgegriffenen, je als eigene Tabelle."""
    teile: list = [Spacer(1, 4), p("Entfällt", H3), Spacer(1, 2)]
    entfallen = ab.entfallen()
    if entfallen:
        teile.append(tabelle(
            [spalten("Kennung", "Titel", "Grund")]
            + [[p(z.eintrag.kennung, ZELLE_FETT), p(z.eintrag.titel, ZELLE), p(z.eintrag.entfaellt, ZELLE)] for z in entfallen],
            [30, 60, None],
        ))
    else:
        teile.append(p("Keine.", KLEIN))
    teile += [Spacer(1, 4), p("Nicht aufgegriffen", H3), Spacer(1, 2)]
    offen = ab.nicht_aufgegriffen()
    if offen:
        teile.append(tabelle(
            [spalten("Kennung", "Titel")] + [[p(z.eintrag.kennung, ZELLE_FETT), p(z.eintrag.titel, ZELLE)] for z in offen],
            [30, None],
        ))
    else:
        teile.append(p("Keine.", KLEIN))
    return teile


# [impl->req~KUN-0007~1]
# [impl->req~KUN-0009~1]
def _abdeckung(ab: Abdeckung) -> list:
    """Abschnitt Kundendokument im Freigabedokument: je Kennung Titel und aufgreifende Anforderungen, dann die
    entfallenen mit Grund und die nicht aufgegriffenen gesondert."""
    aufgegriffen = [z for z in ab.zeilen if z.anforderungen]
    zahlen = (
        f"{len(ab.zeilen)} Kennung{'' if len(ab.zeilen) == 1 else 'en'}: {len(aufgegriffen)} aufgegriffen, "
        f"{len(ab.entfallen())} entfallen, {len(ab.nicht_aufgegriffen())} nicht aufgegriffen."
    )
    teile: list = [
        PageBreak(), p(f"Kundendokument: {ab.name}", H2),
        p(zahlen + " Mit der Freigabe bestätigt der Auftraggeber die Zuordnung und die entfallenen Kennungen; "
          "die nicht aufgegriffenen bleiben bis zur Abnahme offene Punkte.", KLEIN),
        Spacer(1, 3),
    ]
    if aufgegriffen:
        teile.append(tabelle(
            [spalten("Kennung", "Titel", "Anforderungen")]
            + [[p(z.eintrag.kennung, ZELLE_FETT), p(z.eintrag.titel, ZELLE), untereinander(_kurz(k) for k in z.anforderungen)]
               for z in aufgegriffen],
            [30, None, 40],
        ))
    return teile + _entfallen_und_offen(ab) + _nicht_uebernommen(ab)


NICHT_UEBERNOMMEN = "Bewusst nicht übernommen"
NICHT_UEBERNOMMEN_SATZ = (
    "Diese Vorgaben des Kundendokuments sind bewusst keine Anforderung dieses Stands; mit der Freigabe bestätigt der "
    "Auftraggeber das."
)


# [impl->req~KUN-0009~1]
def _nicht_uebernommen(ab: Abdeckung) -> list:
    """Teil „Bewusst nicht übernommen“ in der Reihenfolge der Datei; ohne Schlüssel nicht_uebernommen fehlt er."""
    if ab.nicht_uebernommen is None:
        return []
    teile: list = [Spacer(1, 4), p(NICHT_UEBERNOMMEN, H3), Spacer(1, 2)]
    if not ab.nicht_uebernommen:
        return teile + [p("Keine.", KLEIN)]
    return teile + [
        p(NICHT_UEBERNOMMEN_SATZ, KLEIN), Spacer(1, 3),
        tabelle(
            [spalten("Kennung", "Vorgabe", "Grund")]
            + [[p(v.kennung or "–", ZELLE_FETT), p(v.vorgabe, ZELLE), p(v.grund, ZELLE)] for v in ab.nicht_uebernommen],
            [30, None, 60],
        ),
    ]


KLAERUNGEN = "Klärungen"
FAELLIG = "Fällig mit dieser Freigabe"
ANNAHMEN = "Mit dieser Freigabe bestätigte Annahmen"
ANNAHMEN_SATZ = "Mit seiner Unterschrift bestätigt der Auftraggeber diese Annahmen."
WEITERE = "Weitere offene Punkte"
GEKLAERT = "Geklärt"


def _offene_punkte(punkte: tuple[Punkt, ...], titel: dict[str, str]) -> Table:
    return tabelle(
        [spalten("Nr", "Art", "Punkt", "Zuständig", "Bezug", "Frist")]
        + [[p(x.nr, ZELLE_FETT), p(x.art, ZELLE), p(x.punkt, ZELLE), p(x.zustaendig, ZELLE), _bezug(x.bezug, titel),
            p(x.frist.anzeige or "–", ZELLE)] for x in punkte],
        [15, 21, None, 27, 38, 22],
    )


# [impl->req~KLA-0008~1]
# [impl->req~KLA-0010~1]
# [impl->req~KLA-0011~1]
def _klaerungen(t: Freigabeteil, titel: dict[str, str]) -> list:
    """Abschnitt „Klärungen“: fällige Punkte, mit der Freigabe bestätigte Annahmen, weitere offene Punkte und die
    seit der vorigen Baseline geklärten mit Antwort; jeder Teil nur, wenn er etwas enthält."""
    teile: list = [
        PageBreak(), p(KLAERUNGEN, H2),
        p(satz_der_ersten_seite(t) + " Offene Punkte hindern die Freigabe nicht: Der Auftraggeber gibt in Kenntnis "
          "dieser Punkte frei.", KLEIN),
        Spacer(1, 3),
    ]
    if t.faellig:
        teile += [Spacer(1, 4), p(FAELLIG, H3), Spacer(1, 2), _offene_punkte(t.faellig, titel)]
    if t.annahmen:
        teile += [Spacer(1, 4), p(ANNAHMEN, H3), p(ANNAHMEN_SATZ, KLEIN), Spacer(1, 2), tabelle(
            [spalten("Nr", "Annahme", "Zuständig", "Bezug")]
            + [[p(x.nr, ZELLE_FETT), p(x.punkt, ZELLE), p(x.zustaendig, ZELLE), _bezug(x.bezug, titel)] for x in t.annahmen],
            [15, None, 27, 38],
        )]
    if t.weitere:
        teile += [Spacer(1, 4), p(WEITERE, H3), Spacer(1, 2), _offene_punkte(t.weitere, titel)]
    if t.geklaert:
        teile += [Spacer(1, 4), p(f"Seit {t.seit} geklärt" if t.seit else GEKLAERT, H3), Spacer(1, 2), tabelle(
            [spalten("Nr", "Art", "Punkt", "Ergebnis", "Antwort")]
            + [[p(x.nr, ZELLE_FETT), p(x.art, ZELLE), p(x.punkt, ZELLE), p(x.status, ZELLE), p(x.antwort, ZELLE)]
               for x in t.geklaert],
            [15, 21, None, 17, 55],
        )]
    if not (t.faellig or t.annahmen or t.weitere or t.geklaert):
        teile.append(p("Keine offenen und keine geklärten Punkte.", KLEIN))
    return teile


BEGRIFFE = "Begriffe"
BEGRIFFE_SATZ = (
    "Diese Begriffe gelten für alle Anforderungen in diesem Dokument. Mit seiner Unterschrift bestätigt der Auftraggeber "
    "ihre Bedeutung."
)
ALLGEMEIN = "gilt allgemein"


# [impl->req~GLO-0003~1]
def _begriffe(begriffe: tuple[glossar.Begriff, ...], titel: dict[str, str]) -> list:
    """Abschnitt „Begriffe“ unmittelbar vor dem Wortlaut der Anforderungen."""
    return [
        PageBreak(), p(BEGRIFFE, H2), p(BEGRIFFE_SATZ, KLEIN), Spacer(1, 3),
        tabelle(
            [spalten("Begriff", "Bedeutung", "Kundenwort", "Bezug")]
            + [[p(b.begriff, ZELLE_FETT), p(b.bedeutung, ZELLE), p(b.kundenwort or "–", ZELLE), _bezug(b.bezug, titel)]
               for b in begriffe],
            [_breite_der_begriffe(begriffe), None, wort_breite((b.kundenwort for b in begriffe), 24, 40, ZELLE), 42],
        ),
    ]


# [impl->req~TEI-0007~1]
# [impl->req~ABN-0022~1]
def _anforderung(platz: gliederung.Platz[kennungen.Anforderung], bereich: str, bilder: Bilder) -> list:
    a = platz.eintrag
    f = fassung(a, BILDSTELLE)
    kennung, revision = a.kennungen[0].rsplit("~", 1)
    # [impl->req~KUN-0005~1]
    kunde = [kunden_text(a.kundenkennungen)] if a.kundenkennungen else []
    merkmale = kunde + ([f"Bereich {bereich}"] if bereich else []) + [verbindlichkeit_merkmal(a.stufe)]
    merkmale += ["intern"] if a.intern else []
    merkmale += [teile_text(x.kennungen[0] for x in platz.teile)] if platz.teile else []
    merkmale += [f"Teil von {kennungen.kurzname(a.teil_von)}"] if a.teil_von else []
    links = einzug(platz.ebene)
    text = wortlaut_in_worten(f.aussage, f.nachweis, f.szenarien, BREITE - links, f.wort, bilder.von(a))
    nummer = f"{platz.nummer}  " if platz.nummer else ""
    anfang = [p(f"{nummer}{kennung_text(kennung, revision)}  {a.titel}", H3), p(" · ".join(merkmale), KLEIN), Spacer(1, 4)]
    teile = [CondPageBreak(35 * mm), KeepTogether(anfang + text[:1]), *text[1:], Spacer(1, 10)]
    return [Indenter(left=links), *teile, Indenter(left=-links)] if links else teile


def gruppenbalken(kurz: str, name: str, anzahl: int) -> Table:
    """Überschrift einer Gruppe von Anforderungen über die ganze Breite, rechts ihre Zahl."""
    zellen, stil_ = gruppenkopf(gruppentitel(kurz, name), kennungen.anzahl_text(anzahl), 2, 0, 0)
    balken = Table([zellen], colWidths=[BREITE - 45 * mm, 45 * mm])
    balken.setStyle(ohne_rand(*[s for s in stil_ if s[0] != "SPAN" and s[0] != "NOSPLIT"],
                              ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                              ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)))
    return balken


# [impl->req~ABN-0001~2]
# [impl->req~ABN-0007~1]
# [impl->req~ABN-0009~4]
# [impl->req~KUN-0005~1]
# [impl->req~KUN-0007~1]
# [impl->req~ABN-0012~1]
# [impl->req~EIN-0006~2]
# [impl->req~PRZ-0008~2]
# [impl->req~KLA-0008~1]
# [impl->req~KLA-0010~1]
# [impl->req~ABN-0021~1]
# [impl->req~GLO-0003~1]
# [impl->req~GLO-0004~1]
def schreibe_freigabe(
    anforderungen: list[kennungen.Anforderung],
    stand: Stand,
    baseline: str,
    projekt: Projekt,
    datei: Path,
    aenderungen: Aenderungen | None = None,
    gestaltung: Gestaltung = Gestaltung(),
    bereiche: dict[str, str] | None = None,
    kundendokument: Abdeckung | None = None,
    klaerungen: Freigabeteil | None = None,
    bezugstitel: dict[str, str] | None = None,
    bilder: Bilder = Bilder(),
    begriffe: glossar.Freigabeteil | None = None,
) -> Path:
    """Das Freigabedokument als PDF. ``bereiche`` ist die Legende der Bereichskürzel; ohne sie gruppiert es nach
    Fähigkeit (Ordner der Spezifikation). ``kundendokument`` ist die Zuordnung zum Kundendokument, ``klaerungen``
    der Teil aus der Klärungsliste; ohne sie fehlt der Abschnitt. ``bilder`` sind die Bilder dieses Stands und des
    vorigen, ``begriffe`` der Teil aus dem Glossar."""
    gueltig = [a for a in anforderungen if len(a.kennungen) == 1]
    kopf = _kopf(
        "Freigabe des Anforderungsstands", projekt, stand, baseline, stand.entwurf,
        stand_fertig="Anforderungsstand zur Freigabe", stand_entwurf="ENTWURF – nicht freigabefähig", zur_unterschrift=True,
    )
    art, gruppen_ = gruppen(gueltig, bereiche)

    inhalt: list = [*erste_seite(kopf, bool(logos(gestaltung)))]
    if stand.entwurf:
        inhalt += [Spacer(1, 7 * mm), aussagen([(NICHT_ERFUELLT, ENTWURF_FREIGABE, entwurfsgrund(stand))])]
    inhalt += [
        Spacer(1, 7 * mm),
        soll_ist(
            kopf,
            etiketten=("ZUR FREIGABE", "STAND", "ERSTELLT AM"),
            erklaerungen=("Baseline, die der Auftraggeber freigeben soll", "Stand der Anforderungen im Repository"),
        ),
        Spacer(1, 6 * mm),
        p(
            f"Dieses Dokument führt {_alle(len(gueltig))} des Stands {stand.commit} im Wortlaut auf. "
            f"{MASSGEBLICH_MIT_BILDERN if any(a.teile.bilder for a in gueltig) else MASSGEBLICH} in diesem Dokument; der "
            "Commit nennt den Stand im Repository, aus dem es erzeugt wurde."
        ),
        p(f"Anforderungen je {art}", H2),
        tabelle(
            [spalten(art, "Anforderungen")]
            + [[p(f"{k}  {n}" if k else n, ZELLE), p(len(liste), ZELLE)] for n, k, liste in gruppen_]
            + [[p("Gesamt", ZELLE_FETT), p(len(gueltig), ZELLE_FETT)]],
            [None, 30],
        ),
    ]
    if aenderungen is not None:
        inhalt += [Spacer(1, 3), p(f"Gegenüber {aenderungen.von}: {aenderungen_text(aenderungen)}.", KLEIN)]
    if klaerungen is not None:
        inhalt += [Spacer(1, 3), p(satz_der_ersten_seite(klaerungen), KLEIN)]
    if begriffe is not None and begriffe.begriffe:
        inhalt += [Spacer(1, 3), p(glossar.satz_der_ersten_seite(len(begriffe.begriffe)), KLEIN)]
    if aenderungen is not None:
        inhalt += [PageBreak(), *_aenderungen(aenderungen, bilder)]
    if begriffe is not None and begriffe.aenderungen is not None and not begriffe.aenderungen.leer:
        inhalt += _begriffe_im_vergleich(begriffe.aenderungen, bezugstitel or {})
    if kundendokument is not None:
        inhalt += _abdeckung(kundendokument)
    if klaerungen is not None:
        inhalt += _klaerungen(klaerungen, bezugstitel or {})
    if begriffe is not None and begriffe.begriffe:
        inhalt += _begriffe(begriffe.begriffe, bezugstitel or {})

    inhalt.append(PageBreak())
    erste = True
    for name, kurz, liste in gruppen_:
        inhalt += [CondPageBreak(60 * mm), *([] if erste else [Spacer(1, 4 * mm)]), gruppenbalken(kurz, name, len(liste)),
                   Spacer(1, 4 * mm)]
        erste = False
        for platz in liste:
            bereich = kuerzel.bereich(platz.eintrag.kennungen[0], bereiche) if bereiche is not None else ""
            inhalt += _anforderung(platz, bereich, bilder)

    inhalt += [
        PageBreak(),
        p("Freigabe", H2),
        p(
            f"Der Auftraggeber gibt den oben aufgeführten Anforderungsstand ({kennungen.anzahl_text(len(gueltig))}, "
            f"Commit {stand.commit}) als Baseline {baseline} frei"
            + (" und bestätigt die Bedeutung der aufgeführten Begriffe." if begriffe is not None and begriffe.begriffe else ".")
        ),
        Spacer(1, 10 * mm),
        unterschriften(["Auftraggeber"]),
    ]
    setze(datei, kopf, gestaltung, inhalt)
    return datei


# ---------------------------------------------------------------- Abnahmeprotokoll

OFFENE_KLAERUNGEN_ABNAHME = "Offene Klärungen (ohne Einfluss auf das Urteil)"
ERKLAERUNG = (
    "Abnahme erteilt.",
    "Abnahme erteilt; die aufgeführten Mängel werden nachgebessert.",
    "Abnahme verweigert wegen der aufgeführten wesentlichen Mängel.",
)


def optionale_text(anzahl: int) -> str:
    if anzahl == 1:
        return "1 optionale Anforderung nicht umgesetzt"
    return f"{anzahl} optionale Anforderungen nicht umgesetzt"


def _alle_erfuellt(anzahl: int) -> str:
    if anzahl == 1:
        return "die Anforderung ist erfüllt"
    return f"alle {anzahl} Anforderungen sind erfüllt" if anzahl else "es gibt keine Anforderungen"


# [impl->req~ABN-0008~1]
def _abweichungen(m: Matrix) -> list:
    """Abschnitt „Begründete Abweichungen“; optionale Anforderungen nur als Anzahl."""
    teile: list = [CondPageBreak(40 * mm), p("Begründete Abweichungen", H2)]
    begruendet = [z for z in m.zeilen if z.ergebnis == BEGRUENDET]
    if not begruendet:
        teile.append(p("Keine."))
    for z in begruendet:
        for b in z.begruendungen:
            unter = f"{METHODEN.get(b.art, b.art)} {b.bezeichnung} · {b.pruefer} · {b.datum}"
            titel = z.titel + (f" ({kunden_text(z.kundenkennungen)})" if z.kundenkennungen else "")
            teile.append(abweichung(kennung_text(z.kennung, z.revision), titel, b.begruendung, unter))
    optional = m.anzahl()[OPTIONAL]
    if optional:
        teile.append(p(f"{optionale_text(optional)}.", KLEIN))
    return teile


def _maengel() -> list:
    """Tabelle für weitere Mängel: fünf leere Zeilen mit Einstufung zum Ankreuzen."""
    einstufung = Table([[angekreuzt("wesentlich", ZELLE)], [angekreuzt("unwesentlich", ZELLE)]])
    einstufung.setStyle(ohne_rand(("BOTTOMPADDING", (0, 0), (-1, -1), 2)))
    zeilen = [spalten("Nr.", "Beschreibung", "Einstufung", "Frist zur Nachbesserung")] + [
        [p(n, ZELLE), "", einstufung, ""] for n in range(1, 6)
    ]
    return [
        CondPageBreak(70 * mm),
        p("Weitere Mängel", H2),
        tabelle(zeilen, [12, None, 34, 40], [("VALIGN", (0, 1), (-1, -1), "TOP")], [None] + [16 * mm] * 5),
    ]


# [impl->req~KUN-0004~1]
def _nicht_aufgegriffen_zeile(z: Zuordnung) -> list:
    """Eine Kennung des Kundendokuments ohne Anforderung als offener Punkt."""
    titel = (f"{z.eintrag.titel} – " if z.eintrag.titel else "") + "Kennung des Kundendokuments, keine Anforderung greift sie auf"
    return [p(z.eintrag.kennung, ZELLE_FETT), p(titel, ZELLE), mit_symbol(NICHT_AUFGEGRIFFEN)]


# [impl->req~ABN-0005~3]
# [impl->req~ABN-0006~1]
# [impl->req~ABN-0007~1]
# [impl->req~ABN-0012~1]
# [impl->req~EIN-0006~2]
# [impl->req~PRZ-0008~2]
# [impl->req~KUN-0004~1]
# [impl->req~KUN-0005~1]
# [impl->req~KLA-0012~1]
def schreibe_abnahme(
    m: Matrix, projekt: Projekt, vorbehalte: list[str], datei: Path, gestaltung: Gestaltung = Gestaltung(),
    klaerungen: list[Punkt] | None = None,
) -> Path:
    """Das Abnahmeprotokoll als PDF; ``klaerungen`` sind die offenen Punkte der Klärungsliste. Sie stehen unter den
    offenen Punkten und ändern das Urteil nicht."""
    s = m.stand
    kopf = _kopf("Abnahmeprotokoll", projekt, s, s.baseline, bool(vorbehalte), zur_unterschrift=True)
    anzahl = m.anzahl()
    am, _ = zeitpunkt(s.zeitpunkt)
    inhalt: list = [
        *erste_seite(kopf, bool(logos(gestaltung))),
        Spacer(1, 9 * mm),
        urteil(anzahl, vorbehalte, s.baseline, nicht_aufgegriffen=len(m.nicht_aufgegriffen())),
        Spacer(1, 7 * mm),
        soll_ist(kopf),
        Spacer(1, 6 * mm),
        p(f"Ergebnis je Anforderung ({kennungen.anzahl_text(len(m.zeilen))})", H2),
        kacheln(anzahl),
        Spacer(1, 3),
        p(f"Grundlage ist die Nachweismatrix aus demselben Lauf ({kopf.ist}, {am}).", KLEIN),
        CondPageBreak(40 * mm),
        p("Offene Punkte aus der Nachweismatrix", H2),
    ]
    offen = m.offene()
    kunde = m.nicht_aufgegriffen()
    if offen or kunde:
        zeilen = [spalten("Kennung", "Anforderung", "Ergebnis")] + [
            [kennung_zelle(kennung_text(z.kennung, z.revision), z.kundenkennungen), p(z.titel, ZELLE), mit_symbol(z.ergebnis)]
            for z in offen
        ] + [_nicht_aufgegriffen_zeile(k) for k in kunde]
        inhalt.append(tabelle(zeilen, [31, None, 41]))
    elif anzahl[ERFUELLT] == len(m.zeilen):
        inhalt.append(p(f"Keine – {_alle_erfuellt(len(m.zeilen))}."))
    else:
        inhalt.append(p("Keine – jede Anforderung ist erfüllt, begründet nicht umgesetzt oder optional."))
    if klaerungen:
        inhalt += [Spacer(1, 4), p(OFFENE_KLAERUNGEN_ABNAHME, H3), Spacer(1, 2), tabelle(
            [spalten("Nr", "Art", "Punkt", "Zuständig", "Frist")]
            + [[p(x.nr, ZELLE_FETT), p(x.art, ZELLE), p(x.punkt, ZELLE), p(x.zustaendig, ZELLE), p(x.frist.anzeige or "–", ZELLE)]
               for x in klaerungen],
            [15, 21, None, 30, 22],
        )]
    inhalt += _abweichungen(m)
    inhalt += _maengel()
    inhalt.append(KeepTogether([
        p("Abnahmeerklärung", H2),
        *[x for e in ERKLAERUNG for x in (angekreuzt(e), Spacer(1, 4))],
        Spacer(1, 8 * mm),
        unterschriften(["Auftraggeber", "Auftragnehmer"]),
    ]))
    setze(datei, kopf, gestaltung, inhalt)
    return datei


# ---------------------------------------------------------------- Offene Klärungen

KLAERUNGEN_ART = "Offene Klärungen"


def _bezug(bezug: tuple[str, ...], titel: dict[str, str]) -> Paragraph:
    """Jeder Bezug mit Titel, „SAF-0001 Alarm bei Übertemperatur“ – der Empfänger hat das Repository nicht."""
    return untereinander([f"{b} {titel[b]}" if titel.get(b) else b for b in bezug])


# [impl->req~KLA-0007~1]
def _frist(x: Punkt, zustand: str = "") -> Paragraph | Table:
    """Die Frist; ist sie verstrichen, mit Wort und dem Symbol für „nicht erfüllt“."""
    if not zustand:
        return p(x.frist.anzeige or "–", ZELLE)
    t = Table([[symbol(NICHT_ERFUELLT, 3 * mm), p(f"{x.frist.anzeige} {zustand}", ZELLE)]], colWidths=[4.6 * mm, None], hAlign="LEFT")
    t.setStyle(ohne_rand())
    return t


def _anzahl_punkte(anzahl: int) -> str:
    return "1 offener Punkt" if anzahl == 1 else f"{anzahl} offene Punkte"


# [impl->req~KLA-0007~1]
# [impl->req~ABN-0012~1]
def schreibe_klaerungen(
    gruppen: list[tuple[str, list[Punkt]]],
    zustaende: dict[str, str],
    titel: dict[str, str],
    stand: Stand,
    projekt: Projekt,
    datei: Path,
    gestaltung: Gestaltung = Gestaltung(),
    zustaendig: str = "",
) -> Path:
    """Die offenen Punkte je Zuständigem und Art als PDF; ``zustaende`` nennt je Nummer „überfällig“ oder
    „verstrichen“, ``titel`` je Bezug den Titel, ``zustaendig`` den einen Empfänger, wenn nur er darin steht."""
    kopf = _kopf(
        KLAERUNGEN_ART, projekt, stand, stand.baseline, stand.entwurf,
        stand_fertig="Stand der Klärungsliste", stand_entwurf="ENTWURF – nicht committete Änderungen",
    )
    anzahl = sum(len(liste) for _, liste in gruppen)
    vorbei = sum(1 for _, liste in gruppen for x in liste if zustaende.get(x.nr))
    inhalt: list = [
        *erste_seite(kopf, bool(logos(gestaltung)), f"Für {zustaendig}" if zustaendig else ""),
        Spacer(1, 7 * mm),
        soll_ist(
            kopf,
            etiketten=("BASELINE", "STAND", "ERSTELLT AM"),
            erklaerungen=("jüngste Baseline dieses Stands", "Stand der Klärungsliste im Repository"),
        ),
        Spacer(1, 6 * mm),
    ]
    if not anzahl:
        inhalt.append(p("Keine offenen Punkte."))
        setze(datei, kopf, gestaltung, inhalt)
        return datei
    inhalt += [
        p(_anzahl_punkte(anzahl) + (f", davon {vorbei} mit verstrichener Frist" if vorbei else "") + ". Bitte "
          "antworten, bestätigen oder liefern, wie es die Überschrift jeder Gruppe sagt."),
        p("Übersicht", H2),
        tabelle(
            [spalten("Zuständig", "Offen", "Frist verstrichen")]
            + [[p(n, ZELLE), p(len(liste), ZELLE), p(sum(1 for x in liste if zustaende.get(x.nr)), ZELLE)]
               for n, liste in gruppen],
            [None, 25, 35],
        ),
    ]
    for name, liste in gruppen:
        inhalt += [CondPageBreak(50 * mm), Spacer(1, 4 * mm), p(name, H2), p(_anzahl_punkte(len(liste)), KLEIN)]
        for art in ARTEN:
            punkte = [x for x in liste if x.art == art]
            if not punkte:
                continue
            inhalt += [Spacer(1, 4), p(AUFTRAG[art], H3), Spacer(1, 2), tabelle(
                [spalten("Nr", "Punkt", "Bezug", "Frist")]
                + [[p(x.nr, ZELLE_FETT), p(x.punkt, ZELLE), _bezug(x.bezug, titel), _frist(x, zustaende.get(x.nr, ""))]
                   for x in punkte],
                [18, None, 52, 34],
            )]
    setze(datei, kopf, gestaltung, inhalt)
    return datei


# ---------------------------------------------------------------- Änderungsprotokoll

HISTORIE_ART = "Änderungsprotokoll"
INTERN = "Interne Unterlage – nicht für den Auftraggeber bestimmt"
HISTORIE_ERKLAERUNG = (
    "Quelle ist die Git-Historie: je Anforderung ein Eintrag für jeden übernommenen Pull Request oder direkten Commit, der "
    "sie geändert hat, älteste zuerst. Das Datum sagt, wann die Änderung ankam."
)
HISTORIE_ZEICHEN = f"{ENTFERNT[0]}Entferntes ist durchgestrichen{ENTFERNT[1]}, {NEU[0]}Neues unterstrichen{NEU[1]}."
WARUM_HOECHSTENS = 400  # Zeichen; der ganze Absatz steht im Änderungsvorschlag


def _gruppen_der_historie(
    h: historie.Historie, bereiche: dict[str, str] | None
) -> list[tuple[str, str, list[historie.Verlauf]]]:
    """[(Name, Kürzel, Anforderungen nach Kennung)]: mit Legende nach Bereich, sonst nach Fähigkeit."""
    ergebnis: dict[str, tuple[str, list[historie.Verlauf]]] = {}
    for v in h.verlaeufe:
        name = v.letzte.faehigkeit if bereiche is None else kuerzel.bereich(v.kennung, bereiche)
        treffer = kuerzel.KURZNAME.fullmatch(kennungen.kurzname(v.kennung)) if name and bereiche is not None else None
        ergebnis.setdefault(name or OHNE_BEREICH, (treffer.group(1) if treffer else "", []))[1].append(v)
    folge = sorted(ergebnis, key=lambda n: (n == OHNE_BEREICH, "" if bereiche is not None else n))
    return [(n, *ergebnis[n]) for n in folge]


# [impl->req~HIS-0007~1]
def _uebersicht_der_historie(gruppen_: list[tuple[str, str, list[historie.Verlauf]]]) -> Table:
    """Je Anforderung aktuelle Revision oder „entfallen“, Zahl der Einträge (ohne Freigaben) und letzte Änderung."""
    zeilen: list[list] = [spalten("Kennung", "Titel", "Aktuell", "Einträge", "Letzte Änderung")]
    stil_: list = []
    for name, kurz, liste in gruppen_:
        zellen, weiterer = gruppenkopf(gruppentitel(kurz, name), kennungen.anzahl_text(len(liste)), 5, len(zeilen), 2, klein=True)
        zeilen.append(zellen)
        stil_ += weiterer
        for v in liste:
            zeilen.append([
                p(kennungen.kurzname(v.kennung), ZELLE_FETT), p(v.letzte.titel, ZELLE), p(v.zustand, ZELLE),
                p(len(v.eintraege), ZELLE), p(datum(v.eintraege[-1].uebernahme.datum[:10]), ZELLE),
            ])
    return tabelle(zeilen, [30, None, 24, 18, 30], stil_)


def _wer_und_wo(u: historie.Uebernahme) -> str:
    angaben = [", ".join(u.autoren), f"übernommen von {u.uebernommen}" if u.uebernommen else "", f"Commit {u.commit[:12]}",
               (f"#{u.pr}" + (f" ({u.zweig})" if u.zweig else "")) if u.pr else ""]
    return " · ".join(a for a in angaben if a)


# [impl->req~HIS-0004~1]
def _warum(e: historie.Eintrag) -> list[Paragraph]:
    if not e.vorschlaege:
        return [p(historie.OHNE_VORSCHLAG, KLEIN)]
    teile = []
    for v in e.vorschlaege:
        text = textwrap.shorten(v.warum, WARUM_HOECHSTENS, placeholder=" …")
        teile.append(Paragraph(f"<b>Vorschlag {markup(v.name)}</b> ({datum(v.datum)})" + (f": {markup(text)}" if text else ""), TEXT))
    return teile


# [impl->req~HIS-0007~1]
def _eintrag_der_historie(e: historie.Eintrag) -> list:
    """Kopfzeile mit Datum und Art, darunter wer, warum, die geänderten Feldzeilen und der Unterschied. Beim ersten und
    beim letzten Auftreten steht statt des Unterschieds der Wortlaut."""
    anfang = [p(f"{datum(e.uebernahme.datum[:10])}  {e.art_text}", TEXT_FETT), p(_wer_und_wo(e.uebernahme), KLEIN), *_warum(e)]
    rest = [p(f"{name}: {davor} → {danach}") for name, davor, danach in e.felder]
    for name, text in e.unterschied:
        # Entferntes und sein Ersatz stünden sonst ohne Abstand nebeneinander.
        erster, *weitere = absaetze(text.replace(ENTFERNT[1] + NEU[0], f"{ENTFERNT[1]} {NEU[0]}")) or [""]
        umbruch = "<br/>" if name.startswith("Szenario") else " "
        rest += [Paragraph(f"<b>{markup(name)}:</b>{umbruch}{erster}", TEXT), *(Paragraph(a, TEXT) for a in weitere)]
    rest += [p(x, KLEIN) for x in e.hinweise]
    if not e.beide:
        f = fassung(e.nachher or e.vorher)
        rest += wortlaut_in_worten(f.aussage, f.nachweis, f.szenarien, BREITE - EINZUG, f.wort)
    rest = [x for teil in rest for x in (Spacer(1, 2.5), teil)]
    return [KeepTogether(anfang + rest[:2]), *rest[2:]]


# [impl->req~HIS-0005~1]
# [impl->req~HIS-0007~1]
def _freigabe_der_historie(f: historie.Freigabezeile) -> Table:
    t = Table([[symbol(ERFUELLT, 3 * mm), p(f.text, ZELLE_FETT)]], colWidths=[7 * mm, BREITE - EINZUG - 7 * mm], hAlign="LEFT")
    t.setStyle(ohne_rand(
        ("BACKGROUND", (0, 0), (-1, -1), HINTERGRUND["haken"]), ("LINEBEFORE", (0, 0), (0, -1), 2.5, GRUEN),
        ("LEFTPADDING", (0, 0), (0, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ))
    return t


def _verlauf(v: historie.Verlauf) -> list:
    anzahl = "1 Eintrag" if len(v.eintraege) == 1 else f"{len(v.eintraege)} Einträge"
    teile: list = [
        CondPageBreak(45 * mm), p(f"{kennungen.kurzname(v.kennung)}  {v.letzte.titel}", H3),
        p(f"{'aktuell ' if v.aktuell else ''}{v.zustand} · {anzahl}", KLEIN), Indenter(left=EINZUG),
    ]
    for e in v.ereignisse:
        teile += [Spacer(1, 7), *(_eintrag_der_historie(e) if isinstance(e, historie.Eintrag) else [_freigabe_der_historie(e)])]
    return [*teile, Indenter(left=-EINZUG), Spacer(1, 16)]


# [impl->req~HIS-0007~1]
# [impl->req~ABN-0012~1]
def schreibe_historie(
    h: historie.Historie, projekt: Projekt, datei: Path, gestaltung: Gestaltung = Gestaltung(),
    bereiche: dict[str, str] | None = None,
) -> Path:
    """Das Änderungsprotokoll als PDF: Übersicht, dann je Anforderung ihre Einträge und Freigaben, älteste zuerst."""
    kopf = _kopf(
        HISTORIE_ART, projekt, h.stand, h.stand.baseline, h.stand.entwurf,
        stand_fertig="intern – nicht für den Auftraggeber", stand_entwurf="ENTWURF · intern – nicht für den Auftraggeber",
    )
    inhalt: list = [*erste_seite(kopf, bool(logos(gestaltung)), INTERN)]
    if h.stand.entwurf:
        inhalt += [Spacer(1, 7 * mm), aussagen([(
            NICHT_ERFUELLT, "Entwurf", f"{entwurfsgrund(h.stand)} Nicht committete Änderungen fehlen in diesem Protokoll.",
        )])]
    inhalt += [
        Spacer(1, 7 * mm),
        soll_ist(
            kopf, etiketten=("ZWEIG ODER STAND", "BIS COMMIT", "ERSTELLT AM"), soll=h.zweig or "kein Zweig ausgecheckt",
            erklaerungen=("dessen erste Elternkette dieses Protokoll zeigt", "jüngster berücksichtigter Stand"),
        ),
        Spacer(1, 6 * mm),
        p(f"Auswahl: {', '.join(h.auswahl) or 'alle Anforderungen, auch entfallene'}.", TEXT_FETT),
        Spacer(1, 2), p(HISTORIE_ERKLAERUNG), *(p(f"Hinweis: {x}") for x in h.hinweise),
    ]
    if not h.verlaeufe:
        setze(datei, kopf, gestaltung, [*inhalt, Spacer(1, 4), p("Bis zu diesem Stand gab es keine Anforderung.")])
        return datei
    gruppen_ = _gruppen_der_historie(h, bereiche)
    inhalt += [p("Übersicht", H2), _uebersicht_der_historie(gruppen_), PageBreak(), p(HISTORIE_ZEICHEN, KLEIN), Spacer(1, 4 * mm)]
    for name, kurz, liste in gruppen_:
        inhalt += [CondPageBreak(60 * mm), gruppenbalken(kurz, name, len(liste)), Spacer(1, 4 * mm)]
        for v in liste:
            inhalt += _verlauf(v)
    setze(datei, kopf, gestaltung, inhalt)
    return datei
