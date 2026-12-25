"""Gemeinsamer Satz der Dokumente als PDF: Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis.

Technik nach ADR 0003, Umfang nach ADR 0004: ReportLab, Schrift Vera aus dem Paket eingebettet, ``invariant=1``.
Alle vier Dokumente sehen gleich aus:

- Erste Seite: Logos, darunter klein die Art des Dokuments, groß das Projekt, darunter die Parteien; dann Soll, Ist
  und Zeitpunkt mit der Version des Werkzeugs.
- Ab Seite 2 oben links Art und Projekt, rechts der Stand („abnahmefähiger Stand“ oder „ENTWURF – …“).
- Fußzeile jeder Seite: bei einem Entwurf „ENTWURF“, dann der Commit, beim Prüfzeugnis die Dokument-ID; rechts
  „Seite n von m“. So geht keine einzelne Seite eines Entwurfs als fertig durch. Was jemand unterschreibt, nennt davor
  Baseline und Zeitpunkt (ABN-0024): So lässt sich auch eine einzelne Seite zuordnen. Was nicht in eine Zeile passt,
  steht in der nächsten (ABN-0025).
- Eigene Kopf- und Fußzeile aus ``[projekt]`` auf jeder Seite, zusätzlich zu den festen Angaben.

Jedes Ergebnis steht als Wort und mit einem Symbol, dessen Form es unterscheidet: lesbar auch schwarz-weiß gedruckt
und ohne Farbsehen (PRZ-0007). Kennungen stehen als „SAF-0001 Rev. 1“, nie mit ``req~`` und Tilde.
"""

from __future__ import annotations

import datetime as dt
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from io import BytesIO
from itertools import groupby
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Flowable, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import matrix, unterschiede
from .kennungen import BILDSTELLE
from .kundendokument import ENTFAELLT, NICHT_AUFGEGRIFFEN
from .gestaltung import Gestaltung
from .stand import baseline_in_worten

ENTWURF = "ENTWURF"
SCHRIFT, FETT = "Vera", "VeraBd"
# Zeichen, die Vera nicht darstellt, ersetzt vor dem Satz (ADR 0003, Punkt 2). Ein Zeichen, das weder Vera kennt
# noch diese Tabelle ersetzt, erschiene als leeres Kästchen: Dann wächst die Tabelle.
ERSATZ = {"→": "->"}
# Kennungen in der Schreibweise von OpenFastTrace (req~SAF-0001~1) erscheinen als „SAF-0001 Rev. 1“.
KENNUNG_IM_TEXT = re.compile(r"\breq~([A-Za-z0-9](?:[A-Za-z0-9_-]|\.(?=[A-Za-z0-9]))*)(?:~(\d+))?(?![A-Za-z0-9_~-])")
OHNE_BEREICH = "Ohne Bereich"

HOCH, QUER = A4, landscape(A4)
RAND = 18 * mm
BREITE = HOCH[0] - 2 * RAND
BREITE_QUER = QUER[0] - 2 * RAND
LOGO_BREITE, LOGO_HOEHE = 50 * mm, 16 * mm
FUSS, FUSS_ZEILE = 7.5, 3.5 * mm  # Schriftgröße und Zeilenabstand der Fußzeile
FUSS_ABSTAND = 4 * mm  # mindestens bis zur Seitenzahl
FUSS_HOEHE = 10.5 * mm  # ihrer untersten Zeile; weitere stehen darüber
SCHWARZ = colors.HexColor("#24292f")
GRAU = colors.HexColor("#57606a")
HELLGRAU = colors.HexColor("#8c959f")
LINIE = colors.HexColor("#d0d7de")
FLAECHE = colors.HexColor("#f6f8fa")
GRUPPE_FLAECHE = colors.HexColor("#e6eaef")
GRUEN = colors.HexColor("#1a7f37")
ROT = colors.HexColor("#cf222e")
OCKER = colors.HexColor("#9a6700")
BLAUGRAU = colors.HexColor("#54627a")
HINTERGRUND = {"haken": colors.HexColor("#eef8f0"), "kreuz": colors.HexColor("#fff1f0"), "ring": colors.HexColor("#fff8e5")}
RANDFARBE = {"haken": GRUEN, "kreuz": ROT, "ring": OCKER}

# Ergebnis → (Form, Farbe). Die Form allein unterscheidet schon: Haken, Kreuz, Ring, Strich, gestrichelter Ring.
SYMBOLE = {
    matrix.ERFUELLT: ("haken", GRUEN),
    matrix.NICHT_ERFUELLT: ("kreuz", ROT),
    matrix.NICHT_GEPRUEFT: ("ring", OCKER),
    matrix.BEGRUENDET: ("strich", BLAUGRAU),
    matrix.OPTIONAL: ("leer", HELLGRAU),
    matrix.B_BESTANDEN: ("haken", GRUEN),
    matrix.B_DURCHGEFALLEN: ("kreuz", ROT),
    matrix.B_KEIN_ERGEBNIS: ("ring", OCKER),
    matrix.B_UEBERSPRUNGEN: ("ring", OCKER),
    matrix.B_VERALTET: ("ring", OCKER),
    matrix.B_MEHRDEUTIG: ("ring", OCKER),
    matrix.B_UNUMSETZBAR: ("strich", BLAUGRAU),
    ENTFAELLT: ("strich", BLAUGRAU),
    NICHT_AUFGEGRIFFEN: ("kreuz", ROT),
}
UNBEKANNT = ("kreuz", ROT)  # Ein Ergebnis ohne Eintrag gilt nicht als gut.

ERKLAERUNG_BASELINE = "vom Auftraggeber freigegebener Stand der Anforderungen"
ERKLAERUNG_COMMIT = "geprüfter Stand von Software, Tests und Nachweisen"

# Verlangte Nachweisarten in Worten (für Leser ohne OpenFastTrace-Kenntnis).
NACHWEISARTEN = {
    "impl": "Umsetzung",
    "utest": "automatischer Test",
    "itest": "automatischer Integrationstest",
    "negtest": "automatischer Negativtest",
    "insp": "Inspektion",
    "meas": "Messung",
    "demo": "Demonstration",
    "anal": "Analyse",
    "req": "Teilanforderungen",
}


def nachweisarten_in_worten(needs) -> str:
    return ", ".join(NACHWEISARTEN.get(n, n) for n in needs)


# ------------------------------------------------------------------------------------------------ Text


def ersetze(text: str) -> str:
    for zeichen, ersatz in ERSATZ.items():
        text = text.replace(zeichen, ersatz)
    return text


def lesbar(text: str) -> str:
    """Text für die PDF: Kennungen in einer Schreibweise, Zeichen ohne Glyphe ersetzt."""
    return ersetze(KENNUNG_IM_TEXT.sub(lambda t: t.group(1) + (f" Rev. {t.group(2)}" if t.group(2) else ""), text))


def schriften() -> None:
    if SCHRIFT in pdfmetrics.getRegisteredFontNames():
        return
    pdfmetrics.registerFont(TTFont(SCHRIFT, "Vera.ttf"))
    pdfmetrics.registerFont(TTFont(FETT, "VeraBd.ttf"))
    pdfmetrics.registerFontFamily(SCHRIFT, normal=SCHRIFT, bold=FETT, italic=SCHRIFT, boldItalic=FETT)


# Absätze werden schon beim Anlegen mit ihrer Schrift gelesen: Die Schrift muss vorher bekannt sein.
schriften()


def nicht_darstellbar(text: str) -> set[str]:
    """Zeichen, die nach der Ersetzung keine Glyphe in Vera haben (Steuerzeichen ausgenommen)."""
    schriften()
    glyphen = pdfmetrics.getFont(SCHRIFT).face.charToGlyph
    return {z for z in ersetze(text) if ord(z) >= 32 and ord(z) not in glyphen}


def stil(name: str, **angaben) -> ParagraphStyle:
    vorgabe = {"fontName": SCHRIFT, "fontSize": 9, "leading": 12}
    return ParagraphStyle(name, **{**vorgabe, **angaben})


ETIKETT = stil("etikett", fontName=FETT, fontSize=8, leading=10, textColor=GRAU)
TITEL = stil("titel", fontName=FETT, fontSize=24, leading=29)
UNTERTITEL = stil("untertitel", fontSize=10, leading=13, textColor=GRAU)
AUSZUG = stil("auszug", fontName=FETT, fontSize=10, leading=13)
H2 = stil("h2", fontName=FETT, fontSize=12.5, leading=16, spaceBefore=12, spaceAfter=5)
H3 = stil("h3", fontName=FETT, fontSize=10, leading=13)
TEXT = stil("text")
TEXT_FETT = stil("text_fett", fontName=FETT)
KLEIN = stil("klein", fontSize=7.5, leading=9.5, textColor=GRAU)
WERT = stil("wert", fontName=FETT, fontSize=10.5, leading=13.5)
ZELLE = stil("zelle", fontSize=8, leading=10)
ZELLE_FETT = stil("zelle_fett", fontName=FETT, fontSize=8, leading=10)
KOPF = stil("kopf", fontName=FETT, fontSize=7.5, leading=9.5, textColor=GRAU)
URTEIL = stil("urteil", fontName=FETT, fontSize=15, leading=19)
URTEIL_TEXT = stil("urteil_text", fontSize=8.5, leading=11)
ZAHL = stil("zahl", fontName=FETT, fontSize=20, leading=24)
ZAHL_NULL = stil("zahl_null", fontName=FETT, fontSize=20, leading=24, textColor=LINIE)
GRUPPE = stil("gruppe", fontName=FETT, fontSize=10.5, leading=13)
GRUPPE_ZAHL = stil("gruppe_zahl", fontSize=8, leading=13, textColor=GRAU, alignment=2)
GRUPPE_KLEIN = stil("gruppe_klein", fontName=FETT, fontSize=8.5, leading=10.5)  # für Tabellen in kleiner Schrift
GRUPPE_KLEIN_ZAHL = stil("gruppe_klein_zahl", fontSize=7, leading=10.5, textColor=GRAU, alignment=2)
PRUEFSUMME = stil("pruefsumme", fontSize=7, leading=9.5, textColor=GRAU)
HINWEIS = stil("hinweis", textColor=GRAU, borderColor=LINIE, borderWidth=0.5, borderPadding=5, leftIndent=5, rightIndent=5)
PUNKT = stil("punkt", leftIndent=10, bulletIndent=0, spaceAfter=2)
SCHRITT_WORT = stil("schritt_wort", fontName=FETT, fontSize=7.5, leading=10, textColor=GRAU)


# Markierung im Text selbst, damit sie jeden Baustein unverändert durchläuft: Zeichen aus dem privaten Bereich von
# Unicode um den Abschnitt. Erst ``markup`` macht daraus durchgestrichen und unterstrichen; die Farbe kommt nur dazu.
ENTFERNT = ("\ue000", "\ue001")
NEU = ("\ue002", "\ue003")
_MARKIERT = re.compile("\ue000([^\ue000-\ue003]*)\ue001|\ue002([^\ue000-\ue003]*)\ue003")
# Im Vergleich zweier Stände stehen beide Fassungen in einem Text, wie mit dem Marker hinterlegt. Kräftig ist, was fehlt
# oder neu ist, blass, was nur verschoben ist oder zu einem geänderten Wort gehört (``unterschiede``).
_ENDE = "\ue00f"
HINTERLEGT = {
    unterschiede.ENTFERNT: ("\ue005", "#ff9d9d", "<strike>", "</strike>"),
    unterschiede.NEU: ("\ue006", "#86dd9b", "<u>", "</u>"),
    unterschiede.ENTFERNT_BLASS: ("\ue007", "#ffe1e1", "", ""),
    unterschiede.NEU_BLASS: ("\ue008", "#def5e3", "", ""),
}
_HINWEIS = "\ue009"
_HINTERLEGT = re.compile("([\ue005-\ue009])([^\ue005-\ue00f]*)\ue00f")
_JE_MARKE = {marke: angaben for marke, *angaben in HINTERLEGT.values()}


# [impl->req~ABN-0017~1]
def markup(text: str) -> str:
    """Text als Markup für ``Paragraph``: lesbar, maskiert, Entferntes durchgestrichen und Neues unterstrichen."""
    text = _HINTERLEGT.sub(_hinterlegt, escape(lesbar(text)))
    return _MARKIERT.sub(
        lambda t: f"<font color='{ROT.hexval().replace('0x', '#')}'><strike>{t.group(1)}</strike></font>"
        if t.group(1) is not None else f"<font color='{GRUEN.hexval().replace('0x', '#')}'><u>{t.group(2)}</u></font>",
        text,
    )


# [impl->req~VGL-0004~1]
def _hinterlegt(t: re.Match[str]) -> str:
    if t.group(1) == _HINWEIS:
        return f"<font name='{SCHRIFT}' size='6.5' color='#57606a'>{t.group(2)}</font>"
    farbe, davor, danach = _JE_MARKE[t.group(1)]
    return f"<font backColor='{farbe}'>{davor}{t.group(2)}{danach}</font>"


# [impl->req~VGL-0004~1]
def mit_marken(teile: unterschiede.Teile) -> str:
    """Beide Fassungen in einem Text, für ``markup`` markiert. Keine Marke reicht über einen Umbruch."""
    marken = {art: angaben[0] for art, angaben in HINTERLEGT.items()} | {unterschiede.HINWEIS: _HINWEIS}
    return "".join(f"{marken[art]}{text}{_ENDE}" if art in marken else text for text, art in teile)


def p(text: object, art: ParagraphStyle = TEXT) -> Paragraph:
    return Paragraph(markup(str(text)), art)


def absaetze(text: str) -> list[str]:
    """Die Absätze eines Texts als Markup für ``Paragraph``: Leerzeilen trennen Absätze, einfache Umbrüche bleiben."""
    return ["<br/>".join(markup(z) for z in a.splitlines()) for a in re.split(r"\n\s*\n", text.strip()) if a.strip()]


def mehrzeilig(text: str, art: ParagraphStyle = TEXT) -> list[Paragraph]:
    """Ein Text mit Absätzen: Leerzeilen trennen Absätze, einfache Umbrüche bleiben Umbrüche."""
    return [Paragraph(a, art) for a in absaetze(text)]


def ohne_rand(*weitere: tuple) -> TableStyle:
    return TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        *((k, (0, 0), (-1, -1), 0) for k in ("LEFTPADDING", "RIGHTPADDING", "TOPPADDING", "BOTTOMPADDING")),
        *weitere,
    ])


# ------------------------------------------------------------------------------------------------ Angaben


# [impl->req~PRZ-0005~5]
# [impl->req~ABN-0012~1]
def kennung_text(kennung: str, revision: object) -> str:
    """Eine Schreibweise in jedem Dokument: Kurzname und Revision, ohne das ``req~`` von OpenFastTrace."""
    return f"{kennung.removeprefix('req~')} Rev. {revision}"


def untereinander(texte, art: ParagraphStyle | None = None) -> Paragraph:
    """Mehrere kurze Angaben in einer Zelle, je eine Zeile – so bricht keine mitten durch."""
    return Paragraph("<br/>".join(escape(lesbar(str(t))) for t in texte) or "–", art or ZELLE)


# [impl->req~KUN-0005~1]
def kunden_text(kundenkennungen) -> str:
    """„Kunde LH-017, LH-018“; ohne Kundenkennung leer."""
    return f"Kunde {', '.join(kundenkennungen)}" if kundenkennungen else ""


EINZUG = 4 * mm  # je Ebene der Teilanforderungen
HOECHSTER_EINZUG = 5  # Ebenen; tiefere stehen gleich weit rechts, sonst bliebe für den Text kein Platz


# [impl->req~TEI-0007~1]
def einzug(ebene: int) -> float:
    return min(ebene, HOECHSTER_EINZUG) * EINZUG


# [impl->req~TEI-0007~1]
# [impl->req~MAT-0006~8]
def kennung_breite(angaben: list[tuple[str, str, int]], mindestens: float, art: ParagraphStyle | None = None) -> float:
    """Breite der Spalte Kennung in mm für (Kennung, Gliederungsnummer, Ebene): ohne Gliederungsnummern
    ``mindestens``, sonst so breit, dass Einzug, Nummer und Kennung in eine Zeile passen."""
    art = art or ZELLE_FETT
    noetig = [
        einzug(ebene) + pdfmetrics.stringWidth(f"{nummer}  {text}", FETT, art.fontSize) + 8
        for text, nummer, ebene in angaben if nummer
    ]
    return max([mindestens, *(min(b / mm, 2.2 * mindestens) for b in noetig)])


def wort_breite(texte: Iterable[str], mindestens: float, hoechstens: float, art: ParagraphStyle) -> float:
    """Breite einer Spalte in mm, in der das längste Wort nicht mitten durch bricht."""
    woerter = [w for text in texte for w in lesbar(text).split()]
    laengstes = max((pdfmetrics.stringWidth(w, art.fontName, art.fontSize) for w in woerter), default=0)
    return min(max(mindestens, (laengstes + 7) / mm), hoechstens)  # 7: Innenabstände der Tabelle und etwas Luft


# [impl->req~KUN-0005~1]
# [impl->req~TEI-0007~1]
def kennung_zelle(
    text: str, kundenkennungen=(), art: ParagraphStyle | None = None, nummer: str = "", ebene: int = 0
) -> Paragraph:
    """Die eigene Kennung, darunter klein die Kundenkennungen – so stehen beide in derselben Zelle. Davor die
    Gliederungsnummer, wenn es Teilanforderungen gibt; Teile sind eingerückt."""
    art = art or ZELLE_FETT
    if ebene:
        art = ParagraphStyle(f"{art.name}_{ebene}", parent=art, leftIndent=einzug(ebene))
    html = escape(lesbar(text))
    if nummer:
        html = f"<font name='{SCHRIFT}' color='#57606a'>{escape(nummer)}</font>&nbsp;&nbsp;{html}"
    if kundenkennungen:
        groesse = max(art.fontSize - 1, 5)
        html += f"<br/><font name='{SCHRIFT}' size='{groesse}' color='#57606a'>{escape(lesbar(kunden_text(kundenkennungen)))}</font>"
    return Paragraph(html, art)


# [impl->req~PRZ-0005~5]
def zeitpunkt(text: str) -> tuple[str, str]:
    """(„15.12.2026, 14:43 Uhr“, „UTC+1“) aus dem ISO-Wert; ein unlesbarer Wert bleibt, wie er ist."""
    try:
        t = dt.datetime.fromisoformat(text)
    except ValueError:
        return text, ""
    versatz = t.utcoffset()
    if versatz is None:
        return f"{t:%d.%m.%Y, %H:%M} Uhr", ""
    minuten = int(versatz.total_seconds() // 60)
    zone = "UTC"
    if minuten:
        zone += f"{'+' if minuten > 0 else '-'}{abs(minuten) // 60}" + (f":{abs(minuten) % 60:02d}" if minuten % 60 else "")
    return f"{t:%d.%m.%Y, %H:%M} Uhr", zone


def datum(text: str) -> str:
    try:
        return f"{dt.date.fromisoformat(text):%d.%m.%Y}"
    except ValueError:
        return text


@dataclass(frozen=True)
class Kopf:
    """Was jedes Dokument auf der ersten Seite und in Kopf- und Fußzeile nennt."""

    art: str  # „Prüfzeugnis“, „Abnahmeprotokoll“, „Nachweismatrix“, „Freigabe des Anforderungsstands“
    projekt: str
    auftraggeber: str
    auftragnehmer: str
    baseline: str
    commit: str
    tags: tuple[str, ...]
    zeitpunkt: str
    erzeugt_mit: str
    entwurf: bool
    stand_fertig: str = "abnahmefähiger Stand"  # rechts oben ab Seite 2, wenn kein Entwurf
    stand_entwurf: str = "ENTWURF – nicht abnahmefähig"
    dokument_id: str = ""  # nur beim Prüfzeugnis
    ohne_tag: str = "ohne Tag"  # beim Ist, wenn der Commit keinen Tag trägt
    fuss: tuple[str, ...] = ()  # Angaben unten links statt des Commits, beim Vergleich beide Stände
    zur_unterschrift: bool = False  # dann stehen unten links auch Baseline und Zeitpunkt

    @property
    def ist(self) -> str:
        """„v1.0.0 · Commit 4c1da1885630“ – ohne Tag nur der Commit."""
        return " · ".join([*self.tags, f"Commit {self.commit}"])

    @property
    def ueberschrift(self) -> str:
        """Art und Projekt für den Kopf ab Seite 2 – das Projekt nur, wenn die Art es nicht schon nennt."""
        if not self.projekt or self.projekt in self.art:
            return self.art
        return f"{self.art} {self.projekt}"


# [impl->req~PRZ-0008~2]
def parteien(auftraggeber: str, auftragnehmer: str) -> str:
    if auftraggeber and auftraggeber == auftragnehmer:
        return f"Auftraggeber und Auftragnehmer: {auftraggeber}"
    angaben = [f"{k} {v}" for k, v in (("Auftraggeber", auftraggeber), ("Auftragnehmer", auftragnehmer)) if v]
    return " · ".join(angaben) or "Auftraggeber und Auftragnehmer nicht angegeben"


# [impl->req~PRZ-0008~2]
def logos(gestaltung: Gestaltung) -> list[tuple[str, Path]]:
    """Logos für die erste Seite mit ihrer Rolle. Zeigen beide Angaben auf Bilder mit gleichem Inhalt – ein internes
    Projekt –, erscheint es einmal und ohne Rolle."""
    bilder = [
        (rolle, datei)
        for rolle, datei in (("Auftraggeber", gestaltung.logo_auftraggeber), ("Auftragnehmer", gestaltung.logo_auftragnehmer))
        if datei is not None
    ]
    if len(bilder) == 2 and bilder[0][1].read_bytes() == bilder[1][1].read_bytes():
        return [("", bilder[1][1])]
    return bilder


# ------------------------------------------------------------------------------------------------ Symbole


class Symbol(Flowable):
    """Ergebnis als Form: voller Kreis mit Haken, Kreuz oder Strich, Ring, gestrichelter Ring."""

    def __init__(self, gestalt: str, farbe: colors.Color, groesse: float = 3.4 * mm):
        super().__init__()
        self.form, self.farbe, self.groesse = gestalt, farbe, groesse

    def wrap(self, *_):
        return self.groesse, self.groesse

    def draw(self):
        c, r = self.canv, self.groesse / 2
        c.saveState()
        c.setLineCap(1)
        c.setLineJoin(1)
        if self.form in ("haken", "kreuz", "strich"):
            c.setFillColor(self.farbe)
            c.circle(r, r, r, stroke=0, fill=1)
            c.setStrokeColor(colors.white)
            c.setLineWidth(r * 0.3)
            if self.form == "haken":
                pfad = c.beginPath()
                pfad.moveTo(r * 0.52, r * 1.0)
                pfad.lineTo(r * 0.88, r * 0.62)
                pfad.lineTo(r * 1.5, r * 1.36)
                c.drawPath(pfad, stroke=1, fill=0)
            elif self.form == "kreuz":
                c.line(r * 0.6, r * 0.6, r * 1.4, r * 1.4)
                c.line(r * 0.6, r * 1.4, r * 1.4, r * 0.6)
            else:
                c.line(r * 0.55, r, r * 1.45, r)
        else:
            c.setStrokeColor(self.farbe)
            c.setLineWidth(r * 0.28)
            if self.form == "leer":
                c.setDash(r * 0.35, r * 0.3)
            c.circle(r, r, r * 0.84, stroke=1, fill=0)
        c.restoreState()


class Kaestchen(Flowable):
    """Ein Kästchen zum Ankreuzen. Vera hat kein Zeichen dafür, deshalb als Rahmen gezeichnet."""

    def __init__(self, groesse: float = 3.2 * mm):
        super().__init__()
        self.groesse = groesse

    def wrap(self, *_):
        return self.groesse, self.groesse

    def draw(self):
        self.canv.saveState()
        self.canv.setStrokeColor(SCHWARZ)
        self.canv.setLineWidth(0.7)
        self.canv.rect(0, 0, self.groesse, self.groesse, stroke=1, fill=0)
        self.canv.restoreState()


# [impl->req~PRZ-0007~1]
def form(ergebnis: str) -> str:
    """Die Form des Symbols zu einem Ergebnis; ein unbekanntes bekommt das Kreuz."""
    return SYMBOLE.get(ergebnis, UNBEKANNT)[0]


# [impl->req~PRZ-0007~1]
def symbol(ergebnis: str, groesse: float = 3.4 * mm) -> Symbol:
    gestalt, farbe = SYMBOLE.get(ergebnis, UNBEKANNT)
    return Symbol(gestalt, farbe, groesse)


# [impl->req~PRZ-0007~1]
# [impl->req~ABN-0012~1]
def mit_symbol(ergebnis: str, art: ParagraphStyle = ZELLE, groesse: float = 3 * mm) -> Table:
    """Symbol und Wort nebeneinander – das Wort steht immer dabei."""
    t = Table([[symbol(ergebnis, groesse), p(ergebnis, art)]], colWidths=[groesse + 1.6 * mm, None], hAlign="LEFT")
    t.setStyle(ohne_rand())
    return t


def angekreuzt(text: str, art: ParagraphStyle = TEXT) -> Table:
    """Ein Kästchen mit Text daneben, etwa eine Abnahmeerklärung."""
    t = Table([[Kaestchen(), p(text, art)]], colWidths=[6 * mm, None], hAlign="LEFT")
    t.setStyle(ohne_rand())
    return t


# ------------------------------------------------------------------------------------------------ Tabellen


# Höhe des Satzspiegels einer leeren Seite: Seite ohne die Ränder aus setze und ohne die Innenabstände des Rahmens
# (je 6 pt oben und unten).
SATZSPIEGEL_HOCH = HOCH[1] - RAND - (RAND + 2 * mm) - 12
SATZSPIEGEL_QUER = QUER[1] - RAND - (RAND + 2 * mm) - 12
# Kleinster Teil einer Zeile, die über zwei Seiten geteilt wird (siehe Tabelle).
ZEILE_TEILEN_AB = 20 * mm


class Tabelle(Table):
    """Bricht zwischen ganzen Zeilen um; eine Zeile, die auf die Seite nicht mehr passt, beginnt auf der nächsten.

    Nur eine Zeile, die auch auf einer leeren Seite keinen Platz hätte, wird über die Seiten geteilt, statt den
    Satz abzubrechen; jeder Teil ist mindestens ZEILE_TEILEN_AB hoch. Alle anderen Tabellen stehen wie zuvor.
    Dasselbe gilt für die erste Zeile unter einer Überschrift (``gruppenkopf``), wenn beide zusammen auf keine Seite
    passen: Geteilt wird die Zeile, die Überschrift bleibt bei ihrem Anfang.
    """

    def split(self, availWidth, availHeight):
        self.splitInRow = 0
        teile = super().split(availWidth, availHeight)
        if teile:
            return teile
        spiegel = SATZSPIEGEL_QUER if self._width > BREITE + 1 else SATZSPIEGEL_HOCH
        zu_hoch = [
            c for c in self._nosplitCmds
            if c[1][1] == self.repeatRows and sum(self._rowHeights[:c[2][1] + 1]) > spiegel - 1
        ]
        if zu_hoch:
            return self._teile_unter_ueberschrift(availWidth, availHeight, zu_hoch, leere_seite=availHeight >= spiegel - 1)
        kopf = sum(self._rowHeights[:self.repeatRows])
        if all(kopf + hoehe <= spiegel for hoehe in self._rowHeights[self.repeatRows:]):
            return []  # Passt auf eine neue Seite: Dort beginnt die Tabelle (oder ihr Rest).
        self.splitInRow = ZEILE_TEILEN_AB
        try:
            teile = super().split(availWidth, availHeight)
            if not teile and availHeight >= spiegel - 1:
                # Leere Seite, und die Zeile ist nur knapp höher: Der Rest wäre kürzer als ZEILE_TEILEN_AB. Ohne
                # Teilung bräche der Satz ab, also hier mit beliebig kurzem Rest.
                self.splitInRow = 1
                teile = super().split(availWidth, availHeight)
            return teile
        finally:
            self.splitInRow = 0

    # [impl->req~MAT-0015~1]
    def _teile_unter_ueberschrift(self, availWidth, availHeight, zu_hoch: list, leere_seite: bool) -> list:
        """Teilt die Zeile unter der Überschrift am Anfang der Tabelle. Dafür gilt nur deren Zusammenhalt nicht
        (``zu_hoch``); alle späteren Gruppen behalten ihn, auch im Rest der Tabelle. Ist vor dem Seitenende zu wenig
        Platz, beginnt beides auf der nächsten Seite."""
        alle = self._nosplitCmds
        self._nosplitCmds = [c for c in alle if c not in zu_hoch]
        self._calcNoSplitRanges()
        try:
            for mindestens in (ZEILE_TEILEN_AB, 1) if leere_seite else (ZEILE_TEILEN_AB,):
                self.splitInRow = mindestens
                teile = self._splitRows(availHeight, doInRowSplit=True)
                if teile:
                    return teile
            self.splitInRow = 0
            return super().split(availWidth, availHeight) if leere_seite else []  # nie den Satz abbrechen
        finally:
            self.splitInRow = 0
            self._nosplitCmds = alle
            self._calcNoSplitRanges()


def tabelle(daten: list[list], breiten_mm: list[float | None], extra: list | None = None,
            hoehen: list | None = None, breite: float = BREITE) -> Table:
    """Tabelle mit Kopfzeile, die auf jeder Seite wiederkehrt. Eine Breite ``None`` nimmt den Rest der Zeile.
    Eine Zeile, höher als eine Seite, wird über die Seiten geteilt (Tabelle)."""
    fest = sum(b for b in breiten_mm if b is not None) * mm
    breiten = [b * mm if b is not None else breite - fest for b in breiten_mm]
    t = Tabelle(daten, colWidths=breiten, rowHeights=hoehen, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINIE),
        ("LINEBELOW", (0, 0), (-1, 0), 0.9, GRAU),
        ("TOPPADDING", (0, 0), (-1, -1), 2.6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        *(extra or []),
    ]))
    return t


def spalten(*namen: str, art: ParagraphStyle = KOPF) -> list[Paragraph]:
    return [p(n, art) for n in namen]


def gruppentitel(kuerzel: str, name: str) -> str:
    """Titel einer Gruppe als Markup: das Bereichskürzel grau vor dem Namen, ohne Kürzel nur der Name."""
    return (f"<font color='#57606a'>{escape(kuerzel)}</font>&nbsp;&nbsp;" if kuerzel else "") + escape(lesbar(name))


def gruppenkopf(
    titel_html: str, rechts: str, spalten_anzahl: int, zeile: int, links_bis: int, klein: bool = False
) -> tuple[list, list]:
    """Eine Zeile als Überschrift einer Gruppe in einer Tabelle: links der Titel (fertiges Markup), rechts ein
    kurzer Text; dazu die Einträge für den Stil der Tabelle. ``klein`` für Tabellen in kleiner Schrift."""
    zellen: list = [Paragraph(titel_html, GRUPPE_KLEIN if klein else GRUPPE)] + [""] * (spalten_anzahl - 1)
    zellen[links_bis + 1] = p(rechts, GRUPPE_KLEIN_ZAHL if klein else GRUPPE_ZAHL)
    abstand = 2.5 if klein else 5
    stil_ = [
        ("SPAN", (0, zeile), (links_bis, zeile)), ("SPAN", (links_bis + 1, zeile), (-1, zeile)),
        ("BACKGROUND", (0, zeile), (-1, zeile), GRUPPE_FLAECHE),
        ("LINEABOVE", (0, zeile), (-1, zeile), *((0.9, GRAU) if klein else (1.6, SCHWARZ))),
        ("TOPPADDING", (0, zeile), (-1, zeile), abstand), ("BOTTOMPADDING", (0, zeile), (-1, zeile), abstand),
        ("NOSPLIT", (0, zeile), (-1, zeile + 1)),  # keine Überschrift allein am Seitenende
    ]
    return zellen, stil_


# ------------------------------------------------------------------------------------------------ Erste Seite


# [impl->req~ABN-0012~1]
# [impl->req~PRZ-0008~2]
def erste_seite(kopf: Kopf, mit_logo: bool, hinweis: str = "") -> list:
    """Art des Dokuments klein, das Projekt groß, darunter die Parteien und gegebenenfalls ein Hinweis."""
    teile: list = [
        Spacer(1, 22 * mm if mit_logo else 4 * mm),
        p(kopf.art.upper(), ETIKETT), Spacer(1, 3),
        p(kopf.projekt or "Projekt ohne Namen", TITEL), Spacer(1, 3),
        p(parteien(kopf.auftraggeber, kopf.auftragnehmer), UNTERTITEL),
    ]
    if hinweis:
        teile += [Spacer(1, 4), p(hinweis, AUSZUG)]
    return teile


# [impl->req~ABN-0012~1]
# [impl->req~EIN-0006~2]
# [impl->req~MAT-0005~3]
def soll_ist(
    kopf: Kopf,
    breite: float = BREITE,
    etiketten: tuple[str, str, str] = ("SOLL", "IST", "GEPRÜFT AM"),
    erklaerungen: tuple[str, str] = (ERKLAERUNG_BASELINE, ERKLAERUNG_COMMIT),
    soll: str = "",
) -> Table:
    """Eine Zeile mit Soll (Baseline, sonst ``soll``), Ist (Tags und Commit) und Zeitpunkt samt Version des Werkzeugs."""
    soll = soll or baseline_in_worten(kopf.baseline)
    zusatz = "" if kopf.tags else f"; {kopf.ohne_tag}"
    am, zone = zeitpunkt(kopf.zeitpunkt)
    unter_am = " · ".join(x for x in (f"Zeitzone {zone}" if zone else "", f"erzeugt mit {kopf.erzeugt_mit}") if x)
    zeilen = [
        (etiketten[0], [soll], erklaerungen[0]),
        (etiketten[1], [*kopf.tags, f"Commit {kopf.commit}"], erklaerungen[1] + zusatz),
        (etiketten[2], [am], unter_am),
    ]
    zellen = [[p(e, ETIKETT), Spacer(1, 2), *[p(w, WERT) for w in werte], Spacer(1, 1.5), p(k, KLEIN)]
              for e, werte, k in zeilen]
    t = Table([zellen], colWidths=[breite * 0.3, breite * 0.4, breite * 0.3])
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBEFORE", (1, 0), (-1, 0), 0.5, LINIE),
        ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("LEFTPADDING", (1, 0), (-1, 0), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t


def aussagen(zeilen: list[tuple[str, str, str]], breite: float = BREITE) -> Table:
    """Große Aussagen mit Symbol, je (Ergebnis für Symbol und Farbe, Aussage, Erläuterung)."""
    inhalt = [[symbol(e, 9 * mm), [p(kopf, URTEIL), Spacer(1, 1.5), p(text, URTEIL_TEXT)]] for e, kopf, text in zeilen]
    stil_ = [
        ("LINEBELOW", (0, 0), (-1, -2), 1.5, colors.white),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
    ]
    for zeile, (ergebnis, _, _) in enumerate(zeilen):
        gestalt = form(ergebnis)
        stil_ += [("BACKGROUND", (0, zeile), (-1, zeile), HINTERGRUND.get(gestalt, FLAECHE)),
                  ("LINEBEFORE", (0, zeile), (0, zeile), 4, RANDFARBE.get(gestalt, GRAU))]
    t = Table(inhalt, colWidths=[15 * mm, breite - 15 * mm])
    t.setStyle(TableStyle(stil_))
    return t


# [impl->req~PRZ-0005~5]
# [impl->req~ABN-0005~3]
# [impl->req~KUN-0004~1]
def urteil(
    anzahl: dict[str, int], vorbehalte: list[str], baseline: str, breite: float = BREITE, nicht_aufgegriffen: int = 0
) -> Table:
    """Zwei Aussagen, getrennt: Wie steht es um die Anforderungen? Taugt der Stand zur Abnahme? Das Werkzeug
    entscheidet nicht über die Abnahme – ein abnahmefähiger Stand mit offenen Anforderungen ist möglich.
    ``anzahl`` zählt je Ergebnis der Matrix; ``nicht_aufgegriffen`` zählt die Kennungen des Kundendokuments ohne
    Anforderung – sie sind offen wie eine offene Anforderung."""
    gesamt = sum(anzahl.values())
    offene = anzahl.get(matrix.NICHT_ERFUELLT, 0) + anzahl.get(matrix.NICHT_GEPRUEFT, 0)
    zaehlung = " · ".join(f"{anzahl[e]} {e}" for e in matrix.ERGEBNISSE if anzahl.get(e))
    if nicht_aufgegriffen:
        kunde = f"{nicht_aufgegriffen} Kennung{'' if nicht_aufgegriffen == 1 else 'en'} des Kundendokuments nicht aufgegriffen"
        zaehlung = " · ".join(x for x in (zaehlung, kunde) if x)
    if offene == 0 and not nicht_aufgegriffen:
        alle = "Die Anforderung ist abgeschlossen" if gesamt == 1 else f"Alle {gesamt} Anforderungen abgeschlossen"
        anforderungen = (matrix.ERFUELLT, alle, zaehlung)
    elif offene == 0:
        anforderungen = (NICHT_AUFGEGRIFFEN, "Anforderungen nicht abgeschlossen", zaehlung)
    else:
        schlimmstes = matrix.NICHT_ERFUELLT if anzahl.get(matrix.NICHT_ERFUELLT) or nicht_aufgegriffen else matrix.NICHT_GEPRUEFT
        anforderungen = (schlimmstes, f"{offene} von {gesamt} Anforderungen offen", zaehlung)
    if vorbehalte:
        stand = (matrix.NICHT_ERFUELLT, "Entwurf – nicht abnahmefähig", " ".join(vorbehalte))
    else:
        stand = (
            matrix.ERFUELLT,
            "Abnahmefähiger Stand",
            f"Die Baseline {baseline} ist vom Auftraggeber freigegeben, und der geprüfte Stand ist vollständig "
            "committet.",
        )
    return aussagen([anforderungen, stand], breite)


# [impl->req~MAT-0006~8]
# [impl->req~ABN-0005~3]
def kacheln(anzahl: dict[str, int], breite: float = BREITE) -> Table:
    """Je Ergebnis eine Kachel mit Zahl, Symbol und Wort – auch die Ergebnisse, die null Mal vorkommen."""
    zellen = [[p(anzahl.get(e, 0), ZAHL if anzahl.get(e) else ZAHL_NULL), Spacer(1, 2), mit_symbol(e)]
              for e in matrix.ERGEBNISSE]
    t = Table([zellen], colWidths=[breite / len(zellen)] * len(zellen))
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, -1), FLAECHE),
        ("LINEBEFORE", (1, 0), (-1, 0), 2, colors.white),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return t


# ------------------------------------------------------------------------------------------------ Bausteine


# Die Verbindlichkeit in Worten vor der Aussage – die Spalte „heißt“ der Konventionen, Abschnitt 2. Die beiden
# Verbotsstufen kommen nur noch in Ständen aus der Zeit vor 1.13.0 vor.
# [impl->req~KET-0013~1]
IN_WORTEN = {"MUST": "Muss", "MUST NOT": "Darf nicht", "SHOULD": "Soll", "SHOULD NOT": "Soll nicht", "MAY": "Darf"}
AUFZAEHLUNG = re.compile("^[ \\t\ue005-\ue009]*(?:[-*+]|\\d+\\.)[ \\t\ue00f]")  # auch hinterlegt


# [impl->req~ABN-0009~4]
def verbindlichkeit_merkmal(stufe: str) -> str:
    """Die Verbindlichkeit in der Merkmalszeile, mit dem Schlüsselwort aus der Anforderung."""
    return f"Verbindlichkeit {stufe}"


# [impl->req~ABN-0009~4]
def verbindlichkeit_kopf(art: ParagraphStyle = KOPF) -> Paragraph:
    """Spaltenkopf „Verbindlichkeit“ für eine schmale Spalte, getrennt wie in der Nachweismatrix."""
    return Paragraph("Verbind-<br/>lichkeit", art)


@dataclass(frozen=True)
class Abbildung:
    """Was an einer ``BILDSTELLE`` steht: das Bild oder, wenn es nicht lesbar ist, ein Hinweis."""

    bild: ImageReader | None
    hinweis: str = ""
    vermerk: str = ""  # hinter der Beschreibung, etwa „Bild geändert“
    rahmen: str = ""  # Farbe des Rahmens
    etikett: str = ""  # über dem Bild, etwa „bisher“


BILD_HOEHE = HOCH[1] / 2
RAHMEN = 3.0
BILDPUNKT = inch / 96  # so groß zeigt ihn auch ein Browser; größer wäre er nur gröber


class Rasterbild(Flowable):
    """Ein Bild ohne Verzerrung: höchstens so breit wie der Text, höchstens eine halbe Seite hoch, nie vergrößert."""

    def __init__(self, bild: ImageReader, rahmen: str = ""):
        super().__init__()
        self.bild, self.rahmen = bild, rahmen

    def wrap(self, breite: float, _):
        b, h = self.bild.getSize()
        faktor = min(BILDPUNKT, breite / b, BILD_HOEHE / h)
        self.width, self.height = b * faktor, h * faktor
        return self.width, self.height

    def draw(self):
        self.canv.drawImage(self.bild, 0, 0, self.width, self.height)
        if self.rahmen:
            self.canv.saveState()
            self.canv.setStrokeColor(colors.HexColor(self.rahmen))
            self.canv.setLineWidth(RAHMEN)
            self.canv.rect(-RAHMEN / 2, -RAHMEN / 2, self.width + RAHMEN, self.height + RAHMEN, stroke=1, fill=0)
            self.canv.restoreState()


# [impl->req~ABN-0022~1]
# [impl->req~ABN-0023~1]
def _abbildung(a: Abbildung, beschreibung: str) -> KeepTogether:
    """Das Bild und darunter seine Beschreibung (Markup), immer auf derselben Seite."""
    bild = Rasterbild(a.bild, a.rahmen) if a.bild is not None else p(a.hinweis, HINWEIS)
    darunter = f"{beschreibung} – <b>{markup(a.vermerk)}</b>" if a.vermerk else beschreibung
    luft = 0 if a.bild is not None else HINWEIS.borderPadding  # den Rahmen zeichnet ReportLab außen um den Absatz
    etikett = [p(a.etikett, ETIKETT), Spacer(1, 3 + luft)] if a.etikett else []
    return KeepTogether([Spacer(1, 5 + luft), *etikett, bild, Spacer(1, 3 + luft), Paragraph(darunter, KLEIN), Spacer(1, 5)])


# [impl->req~ABN-0009~4]
def aussage_mit_verbindlichkeit(text: str, wort: str | None, abbildungen: Sequence[Abbildung] = ()) -> list:
    """Die Absätze und Bilder der Aussage; vor dem ersten steht fett die Verbindlichkeit in Worten, vor einer Aufzählung
    oder einem Bild als eigene Zeile. Ohne Aussage gibt es kein Wort."""
    teile: list[str] = []
    for absatz in absaetze(text) if text else []:
        for ist_bild, zeilen in groupby(absatz.split("<br/>"), lambda z: BILDSTELLE in z):
            teile += zeilen if ist_bild else ["<br/>".join(zeilen)]
    if teile and wort:
        marke = f"<b>{markup(wort)}:</b>"
        eigene_zeile = AUFZAEHLUNG.match(text) or BILDSTELLE in teile[0]
        teile = [marke, *teile] if eigene_zeile else [f"{marke} {teile[0]}", *teile[1:]]
    folge = iter(abbildungen)
    return [
        _abbildung(next(folge, Abbildung(None)), a.replace(BILDSTELLE, "")) if BILDSTELLE in a else Paragraph(a, TEXT)
        for a in teile
    ]


def fliesstext(aussage: str) -> str:
    """Ein einfacher Umbruch im Markdown ist nur Zeilenlänge der Quelle; Absätze und Aufzählungen bleiben."""
    return re.sub(r"[ \t]*\n(?![ \t]*\n|[ \t]*(?:[-*+]|\d+\.)[ \t])[ \t]*", " ", aussage.strip())


# [impl->req~ABN-0009~4]
# [impl->req~ABN-0013~1]
# [impl->req~PRZ-0010~1]
def wortlaut(aussage: str, nachweisarten, szenarien, breite: float = BREITE, verbindlichkeit: str | None = None) -> list:
    """Was eine Anforderung verlangt, aus ihren Feldern; ``verbindlichkeit`` ist die Stufe, etwa ``SHOULD``."""
    return wortlaut_in_worten(
        fliesstext(aussage), nachweisarten_in_worten(nachweisarten), szenarien, breite, IN_WORTEN.get(verbindlichkeit or "")
    )


# [impl->req~ABN-0009~4]
# [impl->req~ABN-0013~1]
# [impl->req~PRZ-0010~1]
def wortlaut_in_worten(
    aussage: str, nachweis: str, szenarien, breite: float = BREITE, wort: str | None = None,
    abbildungen: Sequence[Abbildung] = (),
) -> list:
    """Was eine Anforderung verlangt: Verbindlichkeit in Worten, Aussage, verlangte Nachweisarten in Worten,
    Szenarien mit Schlüsselwort und Text. ``szenarien`` ist eine Liste aus (Name, [(Schlüsselwort, Text), …]).
    Ein Szenario, das auf eine Seite passt, trennt kein Seitenumbruch. ``abbildungen`` gehören der Reihe nach zu den
    ``BILDSTELLEN`` der Aussage."""
    teile: list = aussage_mit_verbindlichkeit(aussage, wort, abbildungen)
    if nachweis:
        teile.append(p(f"Nachweis: {nachweis}", KLEIN))
    for name, schritte in szenarien:
        zeilen: list[list] = [[p(f"Szenario: {name}", ZELLE_FETT), ""]]
        zeilen += [[p(wort, SCHRITT_WORT), p(text, ZELLE)] for wort, text in schritte]
        t = Table(zeilen, colWidths=[15 * mm, breite - 15 * mm], hAlign="LEFT")
        t.setStyle(TableStyle([
            ("SPAN", (0, 0), (-1, 0)),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BACKGROUND", (0, 0), (-1, 0), FLAECHE),
            ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINIE),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4),
            ("LEFTPADDING", (0, 0), (-1, -1), 3),
            ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ]))
        # KeepTogether: passt das Szenario nicht mehr auf die Seite, beginnt es auf der nächsten; ist es länger als
        # eine Seite, teilt ReportLab es wie sonst auch.
        teile.append(KeepTogether([Spacer(1, 3), t]))
    return teile


def abweichung(kennung: str, titel: str, begruendung: str, unterzeile: str) -> KeepTogether:
    """Eine begründete Abweichung: Kennung und Titel, die Begründung, darunter Methode, Prüfer, Datum."""
    return KeepTogether([
        p(f"{kennung} – {titel}", H3), Spacer(1, 2),
        p(begruendung),
        p(unterzeile, KLEIN),
        Spacer(1, 4),
    ])


# [impl->req~ABN-0001~2]
# [impl->req~ABN-0005~3]
def unterschriften(rollen: list[str], breite: float = BREITE) -> Table:
    """Je Rolle eine Spalte mit Linien für Ort und Datum, Name in Druckbuchstaben und Unterschrift."""
    luft = 13 * mm

    def feld(rolle: str) -> Table:
        zeilen = [[p(rolle, H3)]]
        hoehen: list = [None]
        stil_: list = [*((k, (0, 0), (-1, -1), 0) for k in ("LEFTPADDING", "RIGHTPADDING", "TOPPADDING"))]
        for etikett in ("Ort, Datum", "Name in Druckbuchstaben", "Unterschrift"):
            zeilen += [[""], [p(etikett, KLEIN)]]
            hoehen += [luft, None]
            stil_.append(("LINEABOVE", (0, len(zeilen) - 1), (0, len(zeilen) - 1), 0.7, GRAU))
        t = Table(zeilen, rowHeights=hoehen, colWidths=[breite / len(rollen) - 10 * mm], hAlign="LEFT")
        t.setStyle(TableStyle(stil_))
        return t

    t = Table([[feld(r) for r in rollen]], colWidths=[breite / len(rollen)] * len(rollen), hAlign="LEFT")
    t.setStyle(ohne_rand(("VALIGN", (0, 0), (-1, -1), "TOP")))
    return t


# ------------------------------------------------------------------------------------------------ Seiten


# [impl->req~ABN-0024~2]
# [impl->req~ABN-0025~1]
def fusszeilen(kopf: Kopf, breite: float) -> tuple[float, list[str]]:
    """(linker Rand, Zeilen unten links). Nichts wird gekürzt: Eine Angabe, die nicht mehr passt, beginnt die nächste Zeile,
    und nur eine, die allein zu lang ist, bricht mitten im Namen um. Tags nennt die erste Seite."""
    links = RAND + (pdfmetrics.stringWidth(ENTWURF + "  ", FETT, FUSS) if kopf.entwurf else 0)
    platz = breite - RAND - pdfmetrics.stringWidth("Seite 999 von 999", SCHRIFT, FUSS) - FUSS_ABSTAND - links
    angaben = kopf.fuss or (
        *((baseline_in_worten(kopf.baseline), f"erstellt {zeitpunkt(kopf.zeitpunkt)[0]}") if kopf.zur_unterschrift else ()),
        f"Commit {kopf.commit}",
        *((f"Dokument-ID {kopf.dokument_id}",) if kopf.dokument_id else ()),
    )
    zeilen: list[str] = []
    for angabe in map(lesbar, angaben):
        if zeilen and pdfmetrics.stringWidth(f"{zeilen[-1]} · {angabe}", SCHRIFT, FUSS) <= platz:
            zeilen[-1] += f" · {angabe}"
            continue
        zeilen.append("")
        for zeichen in angabe:
            if pdfmetrics.stringWidth(zeilen[-1] + zeichen, SCHRIFT, FUSS) > platz:
                zeilen.append("")
            zeilen[-1] += zeichen
    return links, zeilen


# [impl->req~ABN-0012~1]
# [impl->req~PRZ-0005~5]
# [impl->req~PRZ-0008~2]
def leinwand(kopf: Kopf, gestaltung: Gestaltung, bilder: list[tuple[str, Path]], seite: tuple[float, float]) -> type[Canvas]:
    """Leinwand, die erst am Ende Kopf- und Fußzeile mit „Seite n von m“ auf jede Seite schreibt."""
    kopf_links = lesbar(kopf.ueberschrift)

    class Leinwand(Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._seiten: list[dict] = []
            self._ziele: list[tuple[str, dict]] = []

        def showPage(self):
            self._seiten.append(dict(self.__dict__))
            self._ziele = []  # die gemerkte Seite behält ihre Liste
            self._startPage()

        def bookmarkPage(self, key, **kwargs):
            # Erst beim Ausgeben der Seite setzen: Vorher kennt das Dokument die Seite noch nicht, und das Ziel
            # eines Verweises zeigte auf Seite 1.
            self._ziele.append((key, kwargs))

        def save(self):
            anzahl = len(self._seiten)
            breite, hoehe = seite
            links, zeilen = fusszeilen(kopf, breite)
            oben = FUSS_HOEHE + (len(zeilen) - 1) * FUSS_ZEILE
            for zustand in self._seiten:
                self.__dict__.update(zustand)
                nummer = self._pageNumber
                for key, kwargs in self._ziele:
                    Canvas.bookmarkPage(self, key, **kwargs)
                # Eigene Zeilen: Klartext, eine Zeile, auf jeder Seite am Rand. Die festen Angaben bleiben.
                self.setFont(SCHRIFT, 7)
                self.setFillColor(GRAU)
                if gestaltung.kopfzeile:
                    self.drawCentredString(breite / 2, hoehe - 6.5 * mm, lesbar(gestaltung.kopfzeile))
                if gestaltung.fusszeile:
                    self.drawCentredString(breite / 2, 6.5 * mm, lesbar(gestaltung.fusszeile))
                if nummer == 1:
                    self._logos(breite, hoehe)
                else:
                    self.setFont(FETT, 7.5)
                    self.setFillColor(GRAU)
                    self.drawString(RAND, hoehe - 11 * mm, kopf_links)
                    self.setFillColor(ROT if kopf.entwurf else GRAU)
                    self.drawRightString(breite - RAND, hoehe - 11 * mm, kopf.stand_entwurf if kopf.entwurf else kopf.stand_fertig)
                    self.setStrokeColor(LINIE)
                    self.setLineWidth(0.5)
                    self.line(RAND, hoehe - 12.5 * mm, breite - RAND, hoehe - 12.5 * mm)
                self.setStrokeColor(LINIE)
                self.setLineWidth(0.5)
                self.line(RAND, oben + 4 * mm, breite - RAND, oben + 4 * mm)
                if kopf.entwurf:
                    self.setFont(FETT, FUSS)
                    self.setFillColor(ROT)
                    self.drawString(RAND, oben, ENTWURF)
                self.setFont(SCHRIFT, FUSS)
                self.setFillColor(GRAU)
                for i, zeile in enumerate(zeilen):
                    self.drawString(links, oben - i * FUSS_ZEILE, zeile)
                self.drawRightString(breite - RAND, oben, f"Seite {nummer} von {anzahl}")
                super().showPage()
            super().save()

        def _logos(self, breite: float, hoehe: float) -> None:
            """Jedes Logo in einem Feld von 50 × 16 mm, ohne Verzerrung: Auftraggeber links, Auftragnehmer rechts;
            ein einzelnes Logo rechts."""
            for i, (rolle, bild) in enumerate(bilder):
                rechts = i == 1 or len(bilder) == 1
                x = breite - RAND - LOGO_BREITE if rechts else RAND
                y = hoehe - RAND - LOGO_HOEHE
                self.drawImage(str(bild), x, y, LOGO_BREITE, LOGO_HOEHE, preserveAspectRatio=True,
                               anchor="e" if rechts else "w", mask="auto")
                if rolle:
                    self.setFont(SCHRIFT, 6.5)
                    self.setFillColor(HELLGRAU)
                    if rechts:
                        self.drawRightString(breite - RAND, y - 3.2 * mm, rolle.upper())
                    else:
                        self.drawString(RAND, y - 3.2 * mm, rolle.upper())

    return Leinwand


# [impl->req~ABN-0012~1]
# [impl->req~PRZ-0008~2]
def setze(ziel: Path | BytesIO, kopf: Kopf, gestaltung: Gestaltung, inhalt: list, seite: tuple[float, float] = HOCH) -> None:
    """Setzt ``inhalt`` als PDF in der gemeinsamen Gestaltung; ``ziel`` ist eine Datei oder ein Puffer."""
    schriften()
    if isinstance(ziel, Path):
        ziel.parent.mkdir(parents=True, exist_ok=True)
    ab_der_dritten = max(0, len(fusszeilen(kopf, seite[0])[1]) - 2)  # zwei Zeilen passen in den Rand
    dokument = SimpleDocTemplate(
        str(ziel) if isinstance(ziel, Path) else ziel,
        pagesize=seite,
        leftMargin=RAND,
        rightMargin=RAND,
        topMargin=RAND,
        bottomMargin=RAND + 2 * mm + ab_der_dritten * FUSS_ZEILE,
        title=lesbar(kopf.ueberschrift),
        author="nachweis",
        creator=kopf.erzeugt_mit,
        subject=f"Commit {kopf.commit}",
        invariant=1,
    )
    dokument.build(inhalt, canvasmaker=leinwand(kopf, gestaltung, logos(gestaltung), seite))
