"""``vergleich.pdf``: die Anforderungen zweier Stände als ein lesbares Dokument, Änderungen farbig hinterlegt.

Aufbau und Satz wie im Freigabedokument (``dokumente``), damit sich beide gleich lesen. Es kann an den Auftraggeber
gehen: Autoren, Commit-Nachrichten und die Begründung eines Vorschlags stehen nicht darin, und die erste Seite sagt, dass
es keine Freigabe ist.
"""

from __future__ import annotations

import textwrap
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import CondPageBreak, Indenter, KeepTogether, PageBreak, Paragraph, Spacer, Table, TableStyle

from . import __version__, bilder, gliederung, kuerzel
from .dokumente import BEGRIFFE, Projekt, gruppenbalken, gruppiere
from .gestaltung import Gestaltung
from .satz import (
    BREITE, ETIKETT, FLAECHE, H2, H3, HINTERLEGT, KLEIN, LINIE, TEXT, WERT, ZAHL, ZAHL_NULL, ZELLE, ZELLE_FETT, Abbildung, Kopf,
    absaetze, einzug, erste_seite, logos, mit_marken, p, setze, spalten, tabelle, wort_breite, wortlaut_in_worten, zeitpunkt,
)
from .unterschiede import ENTFERNT, ENTFERNT_BLASS, GLEICH, HINWEIS, NEU, NEU_BLASS, WAR_HIER, Teile
from .vergleich import UNVERAENDERT, Begriffsvergleich, Eintrag, Seite, Vergleich, anzahl, anzahl_text

TITEL = "Vergleich zweier Stände"
KEINE_FREIGABE = "Dieses Dokument dient dem Lesen und Besprechen. Es ist keine Freigabe."
LEGENDE: tuple[tuple[Teile, str], ...] = (
    ([("entfernt", ENTFERNT)], "Kräftig rot und durchgestrichen: stand bisher da."),
    ([("neu", NEU)], "Kräftig grün und unterstrichen: ist dazugekommen."),
    ([("Messwert", ENTFERNT_BLASS), (" ", GLEICH), ("Messwert", NEU_BLASS), ("e", NEU)],
     "Blass: der Teil eines geänderten Worts, der gleich geblieben ist. Kräftig ist nur der Unterschied."),
    ([("Satz", ENTFERNT_BLASS), (" ", GLEICH), (WAR_HIER, HINWEIS)],
     "Blass mit Hinweis: Der Text ist gleich geblieben und steht jetzt an anderer Stelle."),
    ([("ohne Farbe", GLEICH)], "unverändert"),
)
NAME_IM_FUSS = 45  # Zeichen; länger liefe die Fußzeile in die Seitenzahl


def _staende(v: Vergleich) -> Table:
    """Beide Stände nebeneinander mit Name, Commit und Zeitpunkt."""

    def zelle(etikett: str, s: Seite) -> list:
        am, zone = zeitpunkt(s.zeitpunkt)
        angaben = [x for x in (s.commit_text, " ".join(x for x in (am, f"({zone})" if zone else "") if x)) if x]
        return [p(etikett, ETIKETT), Spacer(1, 2), p(s.name, WERT), Spacer(1, 1.5), *(p(x, KLEIN) for x in angaben)]

    t = Table([[zelle("BISHER", v.von), zelle("NEU", v.bis)]], colWidths=[BREITE / 2, BREITE / 2], hAlign="LEFT")
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBEFORE", (1, 0), (1, 0), 0.5, LINIE),
        ("LEFTPADDING", (0, 0), (0, 0), 0), ("LEFTPADDING", (1, 0), (1, 0), 8), ("TOPPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t


def _zahlen(v: Vergleich) -> Table:
    zellen = [[p(zahl, ZAHL if zahl else ZAHL_NULL), Spacer(1, 2), p(art, ZELLE)] for art, zahl in anzahl(v.eintraege).items()]
    t = Table([zellen], colWidths=[BREITE / len(zellen)] * len(zellen))
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), FLAECHE), ("LINEBEFORE", (1, 0), (-1, 0), 2, colors.white),
        ("LEFTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return t


def _weggelassen(v: Vergleich) -> str:
    """„2 unveränderte Anforderungen und 1 unveränderter Begriff sind nicht aufgeführt.“; ohne beides leer."""
    a, b = (anzahl(x)[UNVERAENDERT] for x in (v.eintraege, v.begriffe))
    teile = [f"{a} unveränderte Anforderung{'en' if a != 1 else ''}"] if a else []
    teile += [f"{b} unveränderte{'r' if b == 1 else ''} Begriff{'e' if b != 1 else ''}"] if b else []
    return f"{' und '.join(teile)} {'ist' if a + b == 1 else 'sind'} nicht aufgeführt." if teile else ""


# [impl->req~VGL-0006~1]
def _abbildungen(e: Eintrag, inhalte: dict[str, ImageReader | None]) -> list[Abbildung]:
    ergebnis = []
    for b in e.aussage.bilder:
        a = e.alt if b.aus_alt else e.neu
        assert a is not None
        kennung = a.bildkennungen[b.nummer] if b.nummer < len(a.bildkennungen) else ""
        ergebnis.append(Abbildung(
            inhalte.get(kennung),
            hinweis=f"Bild {a.teile.bilder[b.nummer].pfad} nicht lesbar",
            rahmen=HINTERLEGT[b.art][1] if b.art != GLEICH else "",
            etikett={ENTFERNT: "bisher", NEU: "neu"}.get(b.art, ""),
        ))
    return ergebnis


# [impl->req~VGL-0003~1]
# [impl->req~VGL-0006~1]
def _anforderung(platz: gliederung.Platz[Eintrag], bereich: str, inhalte: dict[str, ImageReader | None]) -> list:
    e = platz.eintrag
    links = einzug(platz.ebene)
    merkmale = [mit_marken(m) for m in e.merkmale]
    merkmale = ([] if e.art == UNVERAENDERT else [e.art]) + ([f"Bereich {bereich}"] if bereich else []) + merkmale
    text = wortlaut_in_worten(
        mit_marken(e.aussage.teile), mit_marken(e.nachweis),
        [(mit_marken(s.titel), [(mit_marken(wort), mit_marken(x)) for wort, x in s.schritte]) for s in e.szenarien],
        BREITE - links, mit_marken(e.wort), _abbildungen(e, inhalte),
    )
    kopf = [p(f"{mit_marken(e.kennung)}  {mit_marken(e.titel)}", H3), p(" · ".join(merkmale), KLEIN), Spacer(1, 4)]
    if e.grund:
        erster, *weitere = absaetze(mit_marken(e.grund))
        kopf += [Paragraph(x, TEXT) for x in (f"<b>Änderungsgrund:</b> {erster}", *weitere)] + [Spacer(1, 3)]
    teile = [CondPageBreak(35 * mm), KeepTogether(kopf + text[:1]), *text[1:], Spacer(1, 10)]
    return [Indenter(left=links), *teile, Indenter(left=-links)] if links else teile


# [impl->req~VGL-0007~1]
def _begriffe(begriffe: list[Begriffsvergleich]) -> list:
    zeilen = [spalten("Begriff", "Bedeutung", "Kundenwort")]
    for b in begriffe:
        name = [p(mit_marken(b.begriff), ZELLE_FETT), *([] if b.art == UNVERAENDERT else [p(b.art, KLEIN)])]
        zeilen.append([name, p(mit_marken(b.bedeutung), ZELLE), p(mit_marken(b.kundenwort) or "–", ZELLE)])
    breite = wort_breite((b.name for b in begriffe), 30, 55, ZELLE_FETT)
    return [p(BEGRIFFE, H2), tabelle(zeilen, [breite, None, 40]), Spacer(1, 8 * mm)]


# [impl->req~VGL-0003~1]
# [impl->req~VGL-0007~1]
def schreibe(
    v: Vergleich, projekt: Projekt, datei: Path, gestaltung: Gestaltung = Gestaltung(),
    bereiche: dict[str, str] | None = None, nur_geaenderte: bool = False,
) -> Path:
    """Der Vergleich als PDF, mit allen Anforderungen oder nur den neuen, geänderten und entfallenen."""
    kopf = Kopf(
        art=TITEL, projekt=projekt.name, auftraggeber=projekt.auftraggeber, auftragnehmer=projekt.auftragnehmer, baseline="",
        commit=v.bis.commit, tags=(), zeitpunkt=v.bis.zeitpunkt, erzeugt_mit=f"nachweis {__version__}", entwurf=False,
        stand_fertig="keine Freigabe",
        fuss=" · ".join(
            f"{wort}: {textwrap.shorten(s.name, NAME_IM_FUSS, placeholder='…')}" for wort, s in (("bisher", v.von), ("neu", v.bis))
        ),
    )
    eintraege = [e for e in v.eintraege if not nur_geaenderte or e.art != UNVERAENDERT]
    begriffe = [b for b in v.begriffe if not nur_geaenderte or b.art != UNVERAENDERT]
    inhalt: list = [
        *erste_seite(kopf, bool(logos(gestaltung)), KEINE_FREIGABE),
        Spacer(1, 7 * mm), _staende(v),
        p("Anforderungen", H2), _zahlen(v), Spacer(1, 3),
    ]
    if v.begriffe:
        inhalt.append(p(f"Begriffe: {anzahl_text(v.begriffe)}.", KLEIN))
    if nur_geaenderte and _weggelassen(v):
        inhalt.append(p(_weggelassen(v), KLEIN))
    inhalt += [
        p("So sind Änderungen markiert", H2),
        tabelle([spalten("Darstellung", "Bedeutung")] + [[p(mit_marken(t), TEXT), p(x, ZELLE)] for t, x in LEGENDE], [62, None]),
        Spacer(1, 3), p(f"Erzeugt mit {kopf.erzeugt_mit}.", KLEIN),
        PageBreak(),
    ]
    if begriffe:
        inhalt += _begriffe(begriffe)
    je_kennung = {k: bilder.lies(x) for k, x in {**v.von.bilder, **v.bis.bilder}.items()}
    for name, kurz, liste in gruppiere(eintraege, lambda e: e.jetzt, bereiche):
        inhalt += [CondPageBreak(60 * mm), gruppenbalken(kurz, name, len(liste)), Spacer(1, 4 * mm)]
        for platz in liste:
            a = platz.eintrag.jetzt
            bereich = kuerzel.bereich(a.kennungen[0], bereiche) if bereiche is not None and a.kennungen else ""
            inhalt += _anforderung(platz, bereich, je_kennung)
        inhalt.append(Spacer(1, 4 * mm))
    setze(datei, kopf, gestaltung, inhalt)
    return datei
