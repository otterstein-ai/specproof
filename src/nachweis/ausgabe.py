"""Schreibt die Nachweismatrix als PDF im Querformat und als CSV (Excel-tauglich), dazu das Änderungsprotokoll als CSV."""

from __future__ import annotations

import csv
from pathlib import Path

from reportlab.lib.units import mm
from reportlab.platypus import CondPageBreak, Paragraph, Spacer
from xml.sax.saxutils import escape

from . import __version__, historie, kennungen
from .dokumente import ENTWURF_ABNAHME, Projekt
from .fassungen import als_text
from .gestaltung import Gestaltung
from .matrix import ABGESCHLOSSEN, NICHT_ERFUELLT, Beleg, Matrix, METHODEN, Zeile
from .satz import (
    BREITE_QUER, FETT, GRAU, H2, KLEIN, PUNKT, QUER, Kopf, aussagen, erste_seite, gruppenkopf, gruppentitel, kacheln,
    kennung_breite, kennung_text, kennung_zelle, lesbar, logos, mit_symbol, p, setze, soll_ist, stil, tabelle,
)

# Neue Spalten nur hinten anfügen: Programme lesen die CSV früherer Versionen nach Spaltenposition.
SPALTEN = [
    "Kennung", "Revision", "Titel", "Methode", "Beleg", "Geprüfte Version", "Datum", "Ergebnis", "Verbindlichkeit", "Verlauf",
    "Mutation", "Bereich", "Kundenkennung", "Teil von",
]
BEREICH = SPALTEN.index("Bereich")
KUNDENKENNUNG = SPALTEN.index("Kundenkennung")


def _beleg_text(b: Beleg) -> str:
    art = METHODEN.get(b.art, b.art)
    text = f"{art}: {b.bezeichnung} – {b.ergebnis}"
    text += f" ({b.pruefer})" if b.pruefer else ""
    return text + (f": {b.begruendung}" if b.begruendung else "")


def _verlauf_text(b: Beleg) -> str:
    art = METHODEN.get(b.art, b.art)
    return f"{art}: {b.bezeichnung} vom {b.datum} – {b.ergebnis}"


def _versionen(z: Zeile) -> list[str]:
    return sorted({b.version for b in z.belege if b.version})


def _daten(z: Zeile) -> list[str]:
    return sorted({b.datum for b in z.belege if b.datum})


def _feld(werte: list[str]) -> str:
    return " | ".join(w for w in werte if w)


def zeilen_als_text(matrix: Matrix) -> list[list[str]]:
    return [
        [
            z.kennung,
            z.revision,
            z.titel,
            ", ".join(z.methoden),
            _feld([_beleg_text(b) for b in z.belege] + ([z.hinweis] if z.hinweis else [])),
            _feld(_versionen(z)),
            _feld(_daten(z)),
            z.ergebnis,
            z.stufe,
            _feld([_verlauf_text(b) for b in z.verlauf]),
            z.mutation,
            z.bereich,
            ", ".join(z.kundenkennungen),
            z.teil_von,
        ]
        for z in matrix.zeilen
    ]


# [impl->req~MAT-0006~8]
# [impl->req~MUT-0012~2]
# [impl->req~KUN-0005~1]
def _schreibe_csv(datei: Path, spalten: list[str], zeilen: list[list[str]]) -> None:
    datei.parent.mkdir(parents=True, exist_ok=True)
    # utf-8-sig und Semikolon: So öffnet Excel mit deutscher Einstellung die Datei direkt richtig.
    with datei.open("w", encoding="utf-8-sig", newline="") as f:
        schreiber = csv.writer(f, delimiter=";")
        schreiber.writerow(spalten)
        schreiber.writerows(zeilen)


def schreibe_csv(matrix: Matrix, datei: Path) -> None:
    _schreibe_csv(datei, SPALTEN, zeilen_als_text(matrix))


SPALTEN_HISTORIE = [
    "Kennung", "Datum", "Art", "Revision vorher", "Revision nachher", "Titel", "Wer", "Übernommen von", "Commit", "PR",
    "Baseline", "Änderungsvorschlag", "Wortlaut vorher", "Wortlaut nachher",
]


# [impl->req~HIS-0008~1]
def _zeile_der_historie(kennung: str, e: historie.Eintrag | historie.Freigabezeile) -> list[str]:
    if isinstance(e, historie.Freigabezeile):
        angaben = {
            "Datum": e.datum, "Art": historie.FREIGEGEBEN, "Revision nachher": e.revision, "Wer": e.von,
            "Commit": e.commit[:12], "Baseline": e.baseline,
        }
    else:
        u = e.uebernahme
        angaben = {
            "Datum": u.datum, "Art": e.art, "Revision vorher": e.revision_vorher, "Revision nachher": e.revision_nachher,
            "Wer": ", ".join(u.autoren), "Übernommen von": u.uebernommen, "Commit": u.commit[:12], "PR": u.pr,
            "Änderungsvorschlag": ", ".join(f"{v.datum}-{v.name}" for v in e.vorschlaege) or historie.OHNE_VORSCHLAG,
            "Wortlaut vorher": als_text(e.vorher) if e.vorher else "",
            "Wortlaut nachher": als_text(e.nachher) if e.nachher else "",
        }
    angaben |= {"Kennung": kennungen.kurzname(kennung), "Titel": e.titel}
    return [angaben.get(spalte, "") for spalte in SPALTEN_HISTORIE]


# [impl->req~HIS-0008~1]
def schreibe_historie_csv(h: historie.Historie, datei: Path) -> None:
    """Je Eintrag und je Freigabe eine Zeile, nach Kennung und Zeit geordnet."""
    _schreibe_csv(datei, SPALTEN_HISTORIE, [_zeile_der_historie(v.kennung, e) for v in h.verlaeufe for e in v.ereignisse])


ENTWURF = ENTWURF_ABNAHME
MATRIX_ZELLE = stil("matrix_zelle", fontSize=6.5, leading=8)
MATRIX_FETT = stil("matrix_fett", fontName=FETT, fontSize=6.5, leading=8)
MATRIX_GRAU = stil("matrix_grau", fontSize=6.5, leading=8, textColor=GRAU)
MATRIX_KOPF = stil("matrix_kopf", fontName=FETT, fontSize=6, leading=7.5, textColor=GRAU)
# Breiten in mm, gemessen an den längsten üblichen Werten („ABN-0001 Rev. 2“, „Integrationstest“, „2026-12-15“,
# „SHOULD NOT“) in 6,5 pt; None nimmt den Rest – die Spalte Beleg ist die längste.
BREITEN = {
    "Kennung": 24, "Titel": 28, "Methode": 20, "Beleg": None, "Geprüfte Version": 18.5, "Datum": 15, "Ergebnis": 23,
    "Verbindlichkeit": 17, "Verlauf": 20, "Mutation": 28, "Kundenkennung": 22,
}
# Spaltenköpfe, die nicht in ihre Spalte passen, mit Trennstelle
KOPF_GETRENNT = {"Verbindlichkeit": "Verbind-<br/>lichkeit"}


MINDESTENS_BELEG = 20  # so viel bleibt auch bei tiefer Zerlegung, wenn jede Spalte vorkommt
BREITE_TEILANFORDERUNGEN = 23.5  # so steht das Wort in der Spalte Methode ungetrennt


# [impl->req~MAT-0006~8]
def _breiten(matrix: Matrix, namen: list[str]) -> list[float | None]:
    """Spaltenbreiten in mm. Mit Teilanforderungen sind Methode und Kennung breiter, dafür leere Spalten schmaler und
    die Spalte Beleg nicht unter ``MINDESTENS_BELEG``; tiefere Ebenen brechen dann in der Zelle um."""
    breiten = {n: BREITEN[n] for n in namen}
    if not any(z.nummer for z in matrix.zeilen):
        return list(breiten.values())
    breiten["Methode"] = BREITE_TEILANFORDERUNGEN
    if not any(z.verlauf for z in matrix.zeilen):
        breiten["Verlauf"] = 13
    if not any(z.mutation for z in matrix.zeilen):
        breiten["Mutation"] = 15
    angaben = [(kennung_text(z.kennung, z.revision), z.nummer, z.ebene) for z in matrix.zeilen]
    frei = BREITE_QUER / mm - sum(b for b in breiten.values() if b is not None) - MINDESTENS_BELEG
    breiten["Kennung"] = min(
        kennung_breite(angaben, BREITEN["Kennung"], MATRIX_FETT), BREITEN["Kennung"] + max(frei, 0)
    )
    return list(breiten.values())


def _zeilen(texte: list[str], art=MATRIX_ZELLE) -> Paragraph:
    return Paragraph("<br/>".join(escape(lesbar(t)) for t in texte if t), art)


# [impl->req~MAT-0006~8]
# [impl->req~MUT-0012~2]
# [impl->req~MAT-0005~3]
# [impl->req~EIN-0006~2]
# [impl->req~ABN-0007~1]
# [impl->req~ABN-0012~1]
# [impl->req~PRZ-0008~2]
# [impl->req~KUN-0005~1]
# [impl->req~MAT-0015~1]
def schreibe_pdf(
    matrix: Matrix,
    datei: Path,
    titel: str = "Nachweismatrix",
    projekt: Projekt = Projekt(),
    vorbehalte: list[str] | None = None,
    gestaltung: Gestaltung = Gestaltung(),
) -> Path:
    """Die Matrix als PDF auf A4 quer: erste Seite mit Kopf und Zählung je Ergebnis, dann eine Zeile je Anforderung
    in den Gruppen und der Reihenfolge des Freigabedokuments, jede Gruppe unter einer Überschrift. Kennung und Revision
    stehen in einer Spalte, die Spalte Kundenkennung nur, wenn eine Anforderung eine trägt. Teilanforderungen stehen
    eingerückt mit ihrer Gliederungsnummer unter der Oberanforderung. Die Spalten Bereich und Teil von hat deshalb nur
    die CSV."""
    s = matrix.stand
    vorbehalte = list(vorbehalte or [])
    kopf = Kopf(
        art=titel or "Nachweismatrix",
        projekt=projekt.name,
        auftraggeber=projekt.auftraggeber,
        auftragnehmer=projekt.auftragnehmer,
        baseline=s.baseline,
        commit=s.commit,
        tags=tuple(s.tags),
        zeitpunkt=s.zeitpunkt,
        erzeugt_mit=f"nachweis {__version__}",
        entwurf=bool(vorbehalte),
    )
    anzahl = matrix.anzahl()
    inhalt: list = [*erste_seite(kopf, bool(logos(gestaltung)))]
    if vorbehalte:
        inhalt += [Spacer(1, 5 * mm), aussagen([(NICHT_ERFUELLT, ENTWURF, " ".join(vorbehalte))], BREITE_QUER)]
    inhalt += [
        Spacer(1, 5 * mm),
        soll_ist(kopf, BREITE_QUER),
        Spacer(1, 4 * mm),
        p(f"{kennungen.anzahl_text(len(matrix.zeilen))} je Ergebnis", H2),
        kacheln(anzahl, BREITE_QUER),
        CondPageBreak(45 * mm),
        p("Anforderungen", H2),
    ]
    # Bereich und Teil von sagt die Gliederung; eine leere Spalte Kundenkennung kostete in der breiten Tabelle nur Platz.
    weglassen = {"Bereich", "Teil von"} | (set() if matrix.mit_kundenkennung else {"Kundenkennung"})
    namen = [n for n in ("Kennung", *SPALTEN[2:]) if n not in weglassen]
    zeilen: list[list] = [[Paragraph(KOPF_GETRENNT.get(n, escape(n)), MATRIX_KOPF) for n in namen]]
    stile = [("VALIGN", (0, 1), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2)]
    gruppe = ""
    for z in sorted(matrix.zeilen, key=lambda z: z.platz):
        if z.gruppe != gruppe:
            gruppe = z.gruppe
            ergebnisse = [x.ergebnis in ABGESCHLOSSEN for x in matrix.zeilen if x.gruppe == gruppe]
            ueberschrift, stil_ = gruppenkopf(
                gruppentitel(z.gruppe_kuerzel, gruppe), f"{sum(ergebnisse)} von {len(ergebnisse)} abgeschlossen",
                len(namen), len(zeilen), namen.index("Geprüfte Version"), klein=True,
            )
            zeilen.append(ueberschrift)
            stile += stil_
        # Ein Teil kann aus einem anderen Bereich stammen als die Oberanforderung, in deren Gruppe er steht.
        fremd = f"<br/><font color='#57606a'>Bereich {escape(z.bereich)}</font>" if z.bereich not in ("", z.gruppe) else ""
        belege = [_beleg_text(b) for b in z.belege] + ([z.hinweis] if z.hinweis else [])
        zellen = [
            kennung_zelle(kennung_text(z.kennung, z.revision), art=MATRIX_FETT, nummer=z.nummer, ebene=z.ebene),
            Paragraph(escape(lesbar(z.titel)) + fremd, MATRIX_ZELLE),
            p(", ".join(z.methoden), MATRIX_ZELLE),
            _zeilen(belege),
            _zeilen(_versionen(z)),
            _zeilen(_daten(z)),
            mit_symbol(z.ergebnis, MATRIX_ZELLE, 2.4 * mm),
            p(z.stufe, MATRIX_ZELLE),
            _zeilen([_verlauf_text(b) for b in z.verlauf], MATRIX_GRAU),
            _zeilen(z.mutation.split(" | "), MATRIX_GRAU),
        ]
        if matrix.mit_kundenkennung:
            zellen.append(p(", ".join(z.kundenkennungen), MATRIX_ZELLE))
        zeilen.append(zellen)
    inhalt.append(tabelle(zeilen, _breiten(matrix, namen), stile, breite=BREITE_QUER))
    if matrix.hinweise:
        inhalt += [Spacer(1, 4 * mm), p("Hinweise", H2)]
        inhalt += [Paragraph(escape(lesbar(h)), PUNKT, bulletText="•") for h in matrix.hinweise]
    inhalt += [Spacer(1, 3 * mm), p("Dieselben Zeilen stehen zum Filtern und Sortieren in nachweismatrix.csv.", KLEIN)]
    setze(datei, kopf, gestaltung, inhalt, QUER)
    return datei
