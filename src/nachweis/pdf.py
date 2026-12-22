"""Das Prüfzeugnis als PDF für Menschen: ``pruefzeugnis.pdf``.

Die PDF entsteht aus dem Bericht desselben Laufs (``pruefzeugnis.bericht``), trägt also denselben Stand und dessen
Prüfsumme. Satz und Gestaltung teilt sie mit den übrigen Dokumenten (``satz``, ADR 0004).

Aufbau nach dem Muster vom 15.12.2026 (#40, #52):

- Deckblatt: Logos, Projekt und Parteien, das Urteil in zwei Aussagen (Anforderungen abgeschlossen? Stand
  abnahmefähig?), Soll, Ist und Zeitpunkt, je Ergebnis eine Kachel, die offenen Punkte, Dokument-ID und Prüfsumme.
- Übersicht: eine Zeile je Anforderung mit der Art der Belege und der Seite ihrer Einzelheiten, nach Bereich
  gruppiert.
- Begründete Abweichungen, dann die Anforderungen im Einzelnen mit Wortlaut und Belegen (abschaltbar), dann die
  Hinweise.

Teilanforderungen (ab 1.9.0) stehen in Übersicht und Einzelheiten eingerückt und mit Gliederungsnummer unter ihrer
Oberanforderung. Der Bericht ist nach Kennung sortiert; die Reihenfolge der Spezifikation gibt der Aufrufer mit.

Die Seitenzahlen der Übersicht kennt erst der fertige Satz: Die PDF wird deshalb zweimal gesetzt, beim zweiten Mal
mit den Seiten aus dem ersten. Die Spalte Seite ist breit genug für jede Zahl, der Umbruch bleibt also gleich.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import CondPageBreak, Flowable, Indenter, KeepTogether, PageBreak, Paragraph, Spacer, Table

from . import gliederung, kennungen, kuerzel, kundendokument, matrix
from .dokumente import optionale_text
from .gestaltung import Gestaltung
from .pruefzeugnis import AUSZUG, TAG_NICHT_IM_BERICHT, ZUSAMMENFASSUNG
from .satz import (  # noqa: F401 – ERKLAERUNG_*, SCHWARZ, Symbol, form, nicht_darstellbar und zeitpunkt für Tests
    BREITE, ERKLAERUNG_BASELINE, ERKLAERUNG_COMMIT, ETIKETT, H2, H3, KLEIN, OHNE_BEREICH, PRUEFSUMME, PUNKT, SCHWARZ,
    ZELLE, ZELLE_FETT, Kopf, Symbol, abweichung, einzug, erste_seite, form, gruppenkopf, kacheln, kennung_breite,
    kennung_text, kennung_zelle, kunden_text, lesbar, logos, untereinander,
    mit_symbol, nicht_darstellbar, ohne_rand, p, setze, soll_ist, spalten, stil, tabelle, urteil, verbindlichkeit_kopf,
    verbindlichkeit_merkmal, wortlaut, zeitpunkt,
)
from .satz import datum as _datum

DATEI = "pruefzeugnis.pdf"
ENTWURF_KOPF = "ENTWURF – nicht abnahmefähig"
ABNAHMEFAEHIG_KOPF = "abnahmefähiger Stand"
HOECHSTENS_OFFEN = 8  # offene Punkte auf dem Deckblatt; alle stehen in der Übersicht
WORTLAUT_FEHLT = "Wortlaut nicht im Bericht"
WORTLAUT_IM_FREIGABEDOKUMENT = "Wortlaut im Freigabedokument der Baseline."
# Belege in Worten für die Spalte Nachweis, in dieser Reihenfolge: (Einzahl, Mehrzahl).
NACHWEIS_WORTE = (
    ("Test", "Tests"), ("Messung", "Messungen"), ("Inspektion", "Inspektionen"),
    ("Demonstration", "Demonstrationen"), ("Analyse", "Analysen"), ("Begründung", "Begründungen"),
)
VERWEIS = stil("verweis", fontSize=8, leading=10, textColor=colors.HexColor("#0969da"))


# [impl->req~PRZ-0005~4]
def kennung(a: dict) -> str:
    """Eine Schreibweise im ganzen Dokument: Kurzname und Revision, ohne das ``req~`` von OpenFastTrace."""
    return kennung_text(a["kennung"], a["revision"])


# [impl->req~PRZ-0005~4]
def dokument_id(daten: dict) -> str:
    """Die ersten zwölf Hexadezimalzeichen der Prüfsumme – in der vollen Prüfsumme wiederzufinden."""
    return str(daten["pruefsumme"]).removeprefix("sha256:")[:12]


# [impl->req~PRZ-0005~4]
# [impl->req~TEI-0007~1]
def nachweis_text(belege: list[dict], teile: int = 0) -> str:
    """Wie eine Anforderung belegt ist, in Worten: „2 Tests, Messung“, eine Oberanforderung mit der Zahl ihrer Teile;
    ohne Beleg „–“."""
    zaehlung: dict[str, int] = {}
    for b in belege:
        if b["ergebnis"] == matrix.B_UNUMSETZBAR:
            wort = "Begründung"
        elif b["art"] in matrix.AUTOMATISCH:
            wort = "Test"
        else:
            wort = matrix.METHODEN.get(b["art"], b["art"])
        zaehlung[wort] = zaehlung.get(wort, 0) + 1
    worte = [f"{teile} Teil{'' if teile == 1 else 'e'}"] if teile else []
    for einzahl, mehrzahl in NACHWEIS_WORTE:
        n = zaehlung.pop(einzahl, 0)
        if n:
            worte.append(einzahl if n == 1 else f"{n} {mehrzahl}")
    worte += [w if n == 1 else f"{n} × {w}" for w, n in zaehlung.items()]
    return ", ".join(worte) or "–"


def _kopf(daten: dict) -> Kopf:
    projekt, s = daten["projekt"], daten["stand"]
    tags = s.get("tags")
    return Kopf(
        art="Prüfzeugnis",
        projekt=projekt["name"],
        auftraggeber=projekt["auftraggeber"],
        auftragnehmer=projekt["auftragnehmer"],
        baseline=s["baseline"],
        commit=s["commit"],
        tags=tuple(tags or ()),
        zeitpunkt=s["zeitpunkt"],
        erzeugt_mit=daten["erzeugt_mit"],
        entwurf=bool(s["vorbehalte"]),
        stand_fertig=ABNAHMEFAEHIG_KOPF,
        stand_entwurf=ENTWURF_KOPF,
        dokument_id=dokument_id(daten),
        ohne_tag=TAG_NICHT_IM_BERICHT if tags is None else "ohne Tag",
    )


def _anzahl(daten: dict) -> dict[str, int]:
    summe = daten["zusammenfassung"]
    return {e: summe[k] for k, e in ZUSAMMENFASSUNG.items()}


def _offen(daten: dict) -> list[dict]:
    return [a for a in daten["anforderungen"] if a["ergebnis"] not in matrix.ABGESCHLOSSEN]


def _titel(a: dict) -> str:
    return a["titel"] + (" (intern)" if a["intern"] else "")


def _kunde(a: dict) -> list[str]:
    """Die Kundenkennungen; ein Bericht vor Formatversion 3 hat das Feld nicht."""
    return a.get("kundenkennungen") or []


# [impl->req~KUN-0004~1]
def _nicht_aufgegriffen(daten: dict) -> list[dict]:
    kunde = daten.get("kundendokument") or {"kennungen": []}
    return [k for k in kunde["kennungen"] if k["ergebnis"] == kundendokument.NICHT_AUFGEGRIFFEN]


def _anker(a: dict) -> str:
    return "a-" + a["kennung"].removeprefix("req~")


# ------------------------------------------------------------------------------------------------ Deckblatt


def _kennung_des_kunden(k: dict) -> str:
    name = "Kennung des Kundendokuments, keine Anforderung greift sie auf"
    return f"{k['titel']} – {name}" if k["titel"] else name


# [impl->req~PRZ-0005~4]
# [impl->req~PRZ-0011~1]
# [impl->req~KUN-0004~1]
# [impl->req~KUN-0005~1]
def _deckblatt(daten: dict, kopf: Kopf, mit_logo: bool) -> list:
    teile: list = [
        *erste_seite(kopf, mit_logo, AUSZUG if daten.get("auszug") else ""),
        Spacer(1, 9 * mm),
        urteil(
            _anzahl(daten), daten["stand"]["vorbehalte"], daten["stand"]["baseline"],
            nicht_aufgegriffen=len(_nicht_aufgegriffen(daten)),
        ),
        Spacer(1, 7 * mm),
        soll_ist(kopf),
        Spacer(1, 6 * mm),
        p("Ergebnis je Anforderung", H2),
        kacheln(_anzahl(daten)),
        p("Offene Punkte", H2),
    ]
    offen = [
        [kennung_zelle(kennung(a), _kunde(a)), p(_titel(a), ZELLE), mit_symbol(a["ergebnis"])] for a in _offen(daten)
    ] + [
        [p(k["kennung"], ZELLE_FETT), p(_kennung_des_kunden(k), ZELLE), mit_symbol(k["ergebnis"])]
        for k in _nicht_aufgegriffen(daten)
    ]
    if not offen:
        teile.append(p("Keine – jede Anforderung ist erfüllt, begründet nicht umgesetzt oder optional."))
    else:
        gezeigt = offen[:HOECHSTENS_OFFEN]
        zeilen = [spalten("Kennung", "Anforderung", "Ergebnis")] + gezeigt
        teile.append(tabelle(zeilen, [31, None, 41]))
        if len(offen) > len(gezeigt):
            wo = "in der Übersicht und im Abschnitt Kundendokument" if _nicht_aufgegriffen(daten) else "in der Übersicht"
            teile.append(p(f"… und {len(offen) - len(gezeigt)} weitere, alle {wo}.", KLEIN))
    teile += [
        Spacer(1, 8 * mm),
        p("ÜBER DIESES DOKUMENT", ETIKETT), Spacer(1, 2),
        p(
            "Das Prüfzeugnis zeigt, was der genannte Stand belegt hat: je Anforderung, was sie verlangt, ihr "
            "Ergebnis und die Belege dazu – automatische Tests sowie Inspektionen, Messungen, Demonstrationen und "
            f"Analysen eines Prüfers. Der Bericht pruefzeugnis.json enthält dieselben Angaben für Werkzeuge. Die "
            f"Dokument-ID {dokument_id(daten)} auf jeder Seite sind die ersten zwölf Zeichen seiner Prüfsumme; "
            "„python -m nachweis sichte pruefzeugnis.json“ prüft sie.",
            KLEIN,
        ),
        Spacer(1, 2),
        p("Prüfsumme des Berichts:", KLEIN),
        p(daten["pruefsumme"], PRUEFSUMME),
    ]
    return teile


# ------------------------------------------------------------------------------------------------ Folgeseiten


# [impl->req~TEI-0007~1]
def _gruppen(daten: dict, nach_bereich: bool) -> list[tuple[str, list[gliederung.Platz[dict]]]]:
    """Anforderungen je Bereich in der Reihenfolge des Berichts, Teile unter ihrer Oberanforderung und in deren Gruppe;
    ohne Bereiche oder abgeschaltet eine Gruppe."""
    anforderungen = daten["anforderungen"]
    gruppiert = nach_bereich and any(a.get("bereich") for a in anforderungen)
    return gliederung.gliedere(
        anforderungen, lambda a: a["kennung"], lambda a: a.get("teil_von"),
        lambda a: (a.get("bereich") or OHNE_BEREICH) if gruppiert else "",
    )


# [impl->req~TEI-0007~1]
def in_reihenfolge(daten: dict, reihenfolge: list[str]) -> dict:
    """Mit Teilanforderungen stehen die Anforderungen in der Reihenfolge der Spezifikation – so tragen sie dieselben
    Gliederungsnummern wie im Freigabedokument. Ohne bleibt es bei der Reihenfolge des Berichts."""
    if not any(a.get("teil_von") for a in daten["anforderungen"]):
        return daten
    stelle = {k: i for i, k in enumerate(reihenfolge)}
    return {**daten, "anforderungen": sorted(daten["anforderungen"], key=lambda a: stelle.get(a["kennung"], len(stelle)))}


def _kuerzel(a: dict) -> str:
    treffer = kuerzel.KURZNAME.fullmatch(a["kennung"].removeprefix("req~"))
    return treffer.group(1) if treffer and a.get("bereich") else ""


def _testlauf(daten: dict, kopf: Kopf) -> str:
    """Ein Satz zum Testlauf; Commit und Datum stehen so nicht in jeder Zeile."""
    tests = [b for a in daten["anforderungen"] for b in a["belege"] if b["art"] in matrix.AUTOMATISCH and b["version"]]
    if not tests:
        return ""
    tage = sorted({b["datum"] for b in tests if b["datum"]})
    am = f" am {', '.join(_datum(t) for t in tage)}" if tage else ""
    return f"Die automatischen Tests stammen aus dem Lauf auf {kopf.ist}{am}."


# [impl->req~PRZ-0005~4]
# [impl->req~PRZ-0008~2]
# [impl->req~KUN-0005~1]
# [impl->req~ABN-0009~3]
def _uebersicht(daten: dict, kopf: Kopf, gestaltung: Gestaltung, seiten: dict[str, int]) -> list:
    """Je Anforderung eine Zeile: wie sie belegt ist und auf welcher Seite ihre Einzelheiten stehen."""
    mit_seite = gestaltung.einzelheiten
    gruppen = _gruppen(daten, gestaltung.nach_bereich)
    gruppiert = any(name for name, _ in gruppen)
    namen = ["Kennung", "Anforderung", "Verbindlichkeit", "Nachweis", *(["Seite"] if mit_seite else []), "Ergebnis"]
    angaben = [(kennung(x.eintrag), x.nummer, x.ebene) for _, liste in gruppen for x in liste]
    breiten: list = [kennung_breite(angaben, 30), None, 16, 27, *([11] if mit_seite else []), 34]
    kopfzeile = spalten(*namen)
    kopfzeile[2] = verbindlichkeit_kopf()
    zeilen: list[list] = [kopfzeile]
    hoehen: list = [None]
    extra: list = []
    for bereich, liste in gruppen:
        if gruppiert:
            if len(zeilen) > 1:  # Luft vor jeder Gruppe außer der ersten
                extra.append(("LINEBELOW", (0, len(zeilen)), (-1, len(zeilen)), 0, colors.white))
                zeilen.append([""] * len(namen))
                hoehen.append(3.5 * mm)
            abgeschlossen = sum(x.eintrag["ergebnis"] in matrix.ABGESCHLOSSEN for x in liste)
            kurz = _kuerzel(liste[0].eintrag)
            titel = (f"<font color='#57606a'>{escape(kurz)}</font>&nbsp;&nbsp;" if kurz else "") + escape(lesbar(bereich))
            zellen, stil_ = gruppenkopf(titel, f"{abgeschlossen} von {len(liste)} abgeschlossen", len(namen), len(zeilen), 2)
            extra += stil_
            zeilen.append(zellen)
            hoehen.append(None)
        for platz in liste:
            a = platz.eintrag
            seite = []
            if mit_seite:
                zahl = seiten.get(_anker(a), 0)
                seite = [Paragraph(f'<a href="#{_anker(a)}">{zahl}</a>', VERWEIS)]
            zeilen.append([
                kennung_zelle(kennung(a), _kunde(a), nummer=platz.nummer, ebene=platz.ebene), p(_titel(a), ZELLE),
                p(a["stufe"], ZELLE), p(nachweis_text(a["belege"], len(platz.teile)), ZELLE), *seite, mit_symbol(a["ergebnis"]),
            ])
            hoehen.append(None)
    anzahl = len(daten["anforderungen"])
    satz = f"{anzahl} Anforderung{'' if anzahl == 1 else 'en'}" + (", geordnet nach Bereich." if gruppiert else ".")
    erklaerung = (
        "Nachweis: wie die Anforderung belegt ist; Seite: wo Wortlaut und Belege im Einzelnen stehen."
        if mit_seite else f"Nachweis: wie die Anforderung belegt ist. {WORTLAUT_IM_FREIGABEDOKUMENT}"
    )
    return [
        p("Übersicht", H2),
        p(" ".join(x for x in (satz, _testlauf(daten, kopf), erklaerung) if x), KLEIN),
        Spacer(1, 3),
        tabelle(zeilen, breiten, extra, hoehen),
    ]


# [impl->req~PRZ-0005~4]
def _abweichungen(daten: dict) -> list:
    eintraege = [
        (a, b) for a in daten["anforderungen"] if a["ergebnis"] == matrix.BEGRUENDET
        for b in a["belege"] if b["ergebnis"] == matrix.B_UNUMSETZBAR
    ]
    teile: list = [CondPageBreak(40 * mm), p("Begründete Abweichungen", H2)]
    if not eintraege:
        teile.append(p("Keine."))
    for a, b in eintraege:
        methode = matrix.METHODEN.get(b["art"], b["art"])
        unter = f"{methode} {b['name']} · {b['pruefer']} · {b['datum']} · geprüft an {b['version']}"
        titel = a["titel"] + (f" ({kunden_text(_kunde(a))})" if _kunde(a) else "")
        teile.append(abweichung(kennung(a), titel, b["begruendung"], unter))
    optional = daten["zusammenfassung"]["optional"]
    if optional:
        teile += [Spacer(1, 2), p(optionale_text(optional) + " – das ist kein offener Punkt.", KLEIN)]
    return teile


class Marke(Flowable):
    """Ziel der Verweise aus der Übersicht. Merkt sich beim Satz die Seite, auf der sie steht – für die Spalte Seite."""

    def __init__(self, anker: str, seiten: dict[str, int]):
        super().__init__()
        self.anker, self.seiten = anker, seiten

    def wrap(self, *_):
        return 0, 0

    def draw(self):
        self.seiten[self.anker] = self.canv.getPageNumber()
        self.canv.bookmarkHorizontal(self.anker, 0, 12)


def _szenarien(a: dict) -> list[tuple[str, list[tuple[str, str]]]]:
    return [(s["name"], [(x["wort"], x["text"]) for x in s["schritte"]]) for s in a["szenarien"]]


# [impl->req~PRZ-0005~4]
# [impl->req~PRZ-0007~1]
# [impl->req~PRZ-0010~1]
# [impl->req~KUN-0005~1]
# [impl->req~ABN-0009~3]
# [impl->req~ABN-0013~1]
# [impl->req~TEI-0007~1]
def _einzelheiten(daten: dict, nach_bereich: bool, seiten: dict[str, int]) -> list:
    """Je Anforderung Wortlaut und Belege, in der Reihenfolge des Berichts; mit Teilanforderungen in der Reihenfolge
    der Übersicht, denn die Gliederungsnummern zählen je Gruppe."""
    teile: list = [PageBreak(), p("Anforderungen im Einzelnen", H2)]
    if any(a.get("teil_von") for a in daten["anforderungen"]):
        gruppen = _gruppen(daten, nach_bereich)
    else:
        gruppen = [("", [gliederung.Platz(a) for a in daten["anforderungen"]])]
    for bereich, liste in gruppen:
        if bereich:
            teile += [CondPageBreak(45 * mm), p(bereich.upper(), ETIKETT), Spacer(1, 5)]
        for platz in liste:
            teile += _einzelne(platz, seiten)
    return teile


# [impl->req~PRZ-0005~4]
# [impl->req~TEI-0007~1]
def _einzelne(platz: gliederung.Platz[dict], seiten: dict[str, int]) -> list:
    a = platz.eintrag
    links = einzug(platz.ebene)
    breite = BREITE - links
    # Bereich nur mit Legende; ein Bericht der Formatversion 1 hat das Feld nicht.
    merkmale = [kunden_text(_kunde(a))] if _kunde(a) else []
    merkmale += [f"Bereich {a['bereich']}"] if a.get("bereich") else []
    merkmale += [verbindlichkeit_merkmal(a["stufe"])] + (["intern"] if a["intern"] else [])
    merkmale += [matrix.teile_text(t["kennung"] for t in platz.teile)] if platz.teile else []
    merkmale += [f"Teil von {kennungen.kurzname(a['teil_von'])}"] if a.get("teil_von") else []
    nummer = f"{platz.nummer}  " if platz.nummer else ""
    titel = Paragraph(escape(lesbar(f"{nummer}{kennung(a)}  {a['titel']}")), H3)
    kopf = Table([[titel, mit_symbol(a["ergebnis"], ZELLE_FETT)]], colWidths=[breite - 44 * mm, 44 * mm])
    kopf.setStyle(ohne_rand(("BOTTOMPADDING", (0, 0), (-1, -1), 1)))
    anfang: list = [Marke(_anker(a), seiten), kopf, p(" · ".join(merkmale), KLEIN), Spacer(1, 4)]
    if a.get("aussage") or a.get("szenarien"):  # Formatversion 1 hat die Felder nicht, leer heißt unbekannt
        text = wortlaut(a["aussage"], a["nachweisarten"], _szenarien(a), breite, verbindlichkeit=a["stufe"])
    else:
        text = [p(WORTLAUT_FEHLT, KLEIN)]
    rest: list = [Spacer(1, 5), p("BELEGE", ETIKETT), Spacer(1, 2)]
    tests = [b for b in a["belege"] if b["art"] in matrix.AUTOMATISCH]
    andere = [b for b in a["belege"] if b["art"] not in matrix.AUTOMATISCH]
    if tests:
        zeilen = [spalten("Automatischer Test", "Ergebnis")] + [
            [p(f"{matrix.METHODEN.get(b['art'], b['art'])}: {b['name']}", ZELLE), mit_symbol(b["ergebnis"])]
            for b in tests
        ]
        rest.append(tabelle(zeilen, [None, 40], breite=breite))
    if andere:
        if tests:
            rest.append(Spacer(1, 3))
        zeilen = [spalten("Nachweis", "Ergebnis", "Geprüft an", "Datum", "Prüfer")] + [
            [p(f"{matrix.METHODEN.get(b['art'], b['art'])}: {b['name']}", ZELLE), mit_symbol(b["ergebnis"]),
             p(b["version"], ZELLE), p(b["datum"], ZELLE), p(b["pruefer"], ZELLE)]
            for b in andere
        ]
        rest.append(tabelle(zeilen, [None, 33, 30, 19, 22], breite=breite))
    if platz.teile:
        namen = ", ".join(kennung(t) for t in platz.teile)
        rest.append(p(f"Belegt durch die Teilanforderungen {namen}; ihre Belege stehen dort.", KLEIN))
    elif not a["belege"]:
        satz = " Als optionale Anforderung ohne Umsetzung ist das kein offener Punkt." if a["ergebnis"] == matrix.OPTIONAL else ""
        rest.append(p("Keine Belege." + satz, KLEIN))
    rest.append(Spacer(1, 9))
    # Kopf und Anfang des Wortlauts bleiben zusammen; ein langer Wortlaut darf umbrechen.
    teile = [CondPageBreak(35 * mm), KeepTogether(anfang + text[:1]), *text[1:], KeepTogether(rest)]
    return [Indenter(left=links), *teile, Indenter(left=-links)] if links else teile


# [impl->req~KUN-0006~1]
def _kundendokument(daten: dict) -> list:
    """Abschnitt „Kundendokument: <Name>“: je Kennung der Liste Titel, aufgreifende Anforderungen und Ergebnis."""
    kunde = daten.get("kundendokument")
    if not kunde:
        return []
    zeilen: list[list] = [spalten("Kennung", "Titel", "Anforderungen", "Ergebnis")]
    for k in kunde["kennungen"]:
        if k["entfaellt"]:
            greifen = p(f"Grund: {k['entfaellt']}", KLEIN)
        else:
            greifen = untereinander(kennung_text(*x.removeprefix("req~").rsplit("~", 1)) for x in k["anforderungen"])
        zeilen.append([p(k["kennung"], ZELLE_FETT), p(k["titel"], ZELLE), greifen, mit_symbol(k["ergebnis"])])
    anzahl = len(kunde["kennungen"])
    offen = len(_nicht_aufgegriffen(daten))
    satz = (
        f"{anzahl} Kennung{'' if anzahl == 1 else 'en'} in der Reihenfolge des Kundendokuments. Das Ergebnis ist das "
        "ungünstigste der Anforderungen, die eine Kennung aufgreifen."
        + (f" {offen} nicht aufgegriffen – offen wie eine offene Anforderung." if offen else "")
    )
    return [
        CondPageBreak(40 * mm), p(f"Kundendokument: {kunde['name']}", H2), p(satz, KLEIN), Spacer(1, 3),
        tabelle(zeilen, [28, None, 44, 38]), Spacer(1, 4 * mm),
    ]


def _hinweise(daten: dict) -> list:
    if not daten["hinweise"]:
        return []
    return [p("Hinweise", H2)] + [Paragraph(escape(lesbar(h)), PUNKT, bulletText="•") for h in daten["hinweise"]]


# ------------------------------------------------------------------------------------------------ Satz


def _inhalt(daten: dict, kopf: Kopf, gestaltung: Gestaltung, mit_logo: bool, seiten: dict[str, int], neu: dict[str, int]) -> list:
    return [
        *_deckblatt(daten, kopf, mit_logo),
        PageBreak(),
        *_uebersicht(daten, kopf, gestaltung, seiten),
        *_kundendokument(daten),
        *_abweichungen(daten),
        *(_einzelheiten(daten, gestaltung.nach_bereich, neu) if gestaltung.einzelheiten else []),
        *_hinweise(daten),
    ]


# [impl->req~PRZ-0005~4]
# [impl->req~PRZ-0008~2]
def schreibe(
    daten: dict, datei: Path, gestaltung: Gestaltung = Gestaltung(), reihenfolge: list[str] | None = None
) -> Path:
    """Schreibt die PDF aus einem Bericht (``pruefzeugnis.bericht``) in der Gestaltung aus ``nachweis.toml``.
    ``reihenfolge`` sind die Kennungen ohne Revision, wie sie in der Spezifikation stehen."""
    daten = in_reihenfolge(daten, reihenfolge or [])
    kopf = _kopf(daten)
    mit_logo = bool(logos(gestaltung))
    seiten: dict[str, int] = {}
    for _ in range(4):  # Der zweite Satz kennt die Seiten; weitere nur, falls sie sich doch verschoben haben.
        neu: dict[str, int] = {}
        puffer = BytesIO()
        setze(puffer, kopf, gestaltung, _inhalt(daten, kopf, gestaltung, mit_logo, seiten, neu))
        if neu == seiten:
            break
        seiten = neu
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_bytes(puffer.getvalue())
    return datei
