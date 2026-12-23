"""Abbild einer PDF als lesbarer Text: je Seite, was wo steht, mit Schrift, Größe und Farbe, dazu Linien, Flächen,
Bilder und Verweise. Grundlage der Referenztests (``test_referenz.py``).

Gelesen werden die Anweisungen der Seite selbst, nicht der von pypdf zusammengesetzte Text: Nur so fällt auch ein
verschobener Absatz oder eine andere Farbe auf. Maße in Punkt, Ursprung unten links, gerundet auf 0,1.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from pypdf import PdfReader
from pypdf.generic import ContentStream

Matrix = tuple[float, float, float, float, float, float]
EINHEIT: Matrix = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
FLAECHE = {"f": "Fläche", "f*": "Fläche", "S": "Linie", "s": "Linie", "B": "Fläche mit Rand", "b": "Fläche mit Rand"}
# Ohne eigene sichtbare Wirkung. ``Tw`` staucht eine etwas zu lange Zeile und folgt aus Text und Breite.
OHNE_WIRKUNG = {"n", "W", "W*", "gs", "Do", "J", "j", "BT", "ET", "Tr", "Tw"}
AUFZAEHLUNG = "•"  # 0x7F in den eingebauten Schriften von ReportLab
ANGABEN = ("/Title", "/Author", "/Subject", "/Creator")


def zahl(wert: float) -> str:
    return f"{round(float(wert), 1) + 0.0:.1f}"


def farbe(werte: list) -> str:
    return "#" + "".join(f"{round(float(w) * 255):02x}" for w in (werte * 3 if len(werte) == 1 else werte))


def mal(m: Matrix, n: Matrix) -> Matrix:
    return (
        m[0] * n[0] + m[1] * n[2], m[0] * n[1] + m[1] * n[3], m[2] * n[0] + m[3] * n[2], m[2] * n[1] + m[3] * n[3],
        m[4] * n[0] + m[5] * n[2] + n[4], m[4] * n[1] + m[5] * n[3] + n[5],
    )


def umriss(pfad: list[str]) -> str:
    """Ein Kreis besteht aus vier Bögen; als „Kreis“ mit zwei Ecken bleibt die Zeile lesbar."""
    if len(pfad) == 5 and all(p.startswith("Bogen ") for p in pfad[1:]):
        werte = [float(w) for p in pfad for w in p.split()[1:]]
        x, y = werte[::2], werte[1::2]
        return f"Kreis {zahl(min(x))} {zahl(min(y))} bis {zahl(max(x))} {zahl(max(y))}"
    return ", ".join(pfad)


def punkt(m: Matrix, x, y) -> str:
    x, y = float(x), float(y)
    return f"{zahl(m[0] * x + m[2] * y + m[4])} {zahl(m[1] * x + m[3] * y + m[5])}"


class Schrift:
    def __init__(self, eintrag) -> None:
        name = str(eintrag["/BaseFont"]).split("+")[-1].lstrip("/")
        self.name = "fett" if "Bold" in name or name.endswith("Bd") else "normal"
        tabelle = eintrag["/ToUnicode"].get_object().get_data().decode("latin-1") if "/ToUnicode" in eintrag else ""
        paare = re.findall(r"<([0-9A-Fa-f]{2})>\s*<([0-9A-Fa-f]{4,})>", tabelle.split("endcodespacerange")[-1])
        self.zeichen = {int(a, 16): bytes.fromhex(b).decode("utf-16-be") for a, b in paare}

    def text(self, roh: bytes) -> str:
        return "".join(self.zeichen.get(b, AUFZAEHLUNG if b == 0x7F else chr(b)) for b in roh)


class Seite:
    """Führt den Zustand der Zeichenfläche mit und schreibt je Anweisung mit sichtbarer Wirkung eine Zeile."""

    def __init__(self, seite, leser: PdfReader) -> None:
        self.quellen = seite["/Resources"]
        self.schriften = {k: Schrift(v.get_object()) for k, v in self.quellen.get("/Font", {}).items()}
        self.zeilen: list[str] = []
        self.lage, self.stapel = EINHEIT, []
        self.fuellung, self.strich, self.breite, self.muster = "#000000", "#000000", "1.0", ""
        self.schrift, self.groesse, self.zeilenhoehe = None, 0.0, 0.0
        self.text_lage = self.zeilen_lage = EINHEIT
        self.neue_stelle = True
        self.pfad: list[str] = []
        for werte, anweisung in ContentStream(seite.get_contents(), leser).operations:
            self.fuehre_aus(anweisung.decode("latin-1"), werte)

    def springe(self, m: Matrix) -> None:
        self.text_lage = self.zeilen_lage = m
        self.neue_stelle = True

    def schreibe(self, roh: bytes) -> None:
        text = self.schrift.text(roh)
        art = f"{self.schrift.name} {zahl(self.groesse)} {self.fuellung} „{text}“"
        if self.neue_stelle:
            self.zeilen.append(f"{punkt(mal(self.text_lage, self.lage), 0, 0)}  {art}")
        else:
            self.zeilen[-1] += f" + {art}"
        self.neue_stelle = False

    def fuehre_aus(self, a: str, w: list) -> None:
        if a == "q":
            self.stapel.append((self.lage, self.fuellung, self.strich, self.breite, self.muster))
        elif a == "Q":
            self.lage, self.fuellung, self.strich, self.breite, self.muster = self.stapel.pop()
        elif a == "cm":
            self.lage = mal(tuple(float(x) for x in w), self.lage)
        elif a in ("rg", "g"):
            self.fuellung = farbe(w)
        elif a in ("RG", "G"):
            self.strich = farbe(w)
        elif a == "w":
            self.breite = zahl(w[0])
        elif a == "d":
            self.muster = f" gestrichelt {' '.join(zahl(x) for x in w[0])}" if w[0] else ""
        elif a == "Tf":
            self.schrift, self.groesse = self.schriften[w[0]], float(w[1])
        elif a == "TL":
            self.zeilenhoehe = float(w[0])
        elif a == "Tm":
            self.springe(tuple(float(x) for x in w))
        elif a in ("Td", "T*"):
            x, y = (float(w[0]), float(w[1])) if a == "Td" else (0.0, -self.zeilenhoehe)
            self.springe(mal((1.0, 0.0, 0.0, 1.0, x, y), self.zeilen_lage))
        elif a == "Tj":
            self.schreibe(w[0].original_bytes)
        elif a in ("m", "l"):
            self.pfad.append(("ab " if a == "m" else "bis ") + punkt(self.lage, *w))
        elif a == "c":
            self.pfad.append("Bogen " + " ".join(punkt(self.lage, *w[i:i + 2]) for i in (0, 2, 4)))
        elif a == "h":
            self.pfad.append("zu")
        elif a == "re":
            x, y, b, h = (float(v) for v in w)
            self.pfad.append(f"Rechteck {punkt(self.lage, x, y)} bis {punkt(self.lage, x + b, y + h)}")
        elif a in FLAECHE:
            art = [self.fuellung] if a[0] in "fBb" else []
            art += [f"{self.strich} {self.breite}{self.muster}"] if a[0] in "SsBb" else []
            self.zeilen.append(f"{FLAECHE[a]} {' '.join(art)}: {umriss(self.pfad)}")
            self.pfad = []
        elif a not in OHNE_WIRKUNG:
            self.zeilen.append(f"{a} {' '.join(str(x) for x in w)}")
        if a == "n":
            self.pfad = []
        if a == "Do":
            bild = self.quellen["/XObject"][w[0]].get_object()
            pruefsumme = hashlib.sha256(bild.get_data()).hexdigest()[:12]
            self.zeilen.append(
                f"Bild {bild['/Width']} × {bild['/Height']} ({pruefsumme}): {punkt(self.lage, 0, 0)} bis {punkt(self.lage, 1, 1)}"
            )


def ziel_text(ziel, leser: PdfReader) -> str:
    """Ein Ziel im Dokument als Seite und Stelle; benannte Ziele und Adressen unverändert."""
    ziel = ziel.get_object() if ziel is not None else ""
    if not isinstance(ziel, list):
        return str(ziel)
    seiten = {s.indirect_reference.idnum: n for n, s in enumerate(leser.pages, 1)}
    stelle = " ".join(zahl(x) for x in ziel[2:4] if isinstance(x, (int, float)))
    return f"Seite {seiten[list.__getitem__(ziel, 0).idnum]} bei {stelle}"


def verweise(seite, leser: PdfReader) -> list[str]:
    ergebnis = []
    for eintrag in seite.get("/Annots", []):
        e = eintrag.get_object()
        aktion = e.get("/A", {})
        ziel = e.get("/Dest", aktion.get("/URI", aktion.get("/D")))
        ergebnis.append(f"Verweis {' '.join(zahl(x) for x in e['/Rect'])}: {ziel_text(ziel, leser)}")
    return ergebnis


def abbild(datei: Path) -> str:
    leser = PdfReader(str(datei))
    zeilen = [f"{k[1:]}: {(leser.metadata or {}).get(k, '')}" for k in ANGABEN]
    for nummer, seite in enumerate(leser.pages, 1):
        breite, hoehe = seite.mediabox.width, seite.mediabox.height
        zeilen += ["", f"== Seite {nummer} von {len(leser.pages)}, {zahl(breite)} × {zahl(hoehe)}"]
        zeilen += Seite(seite, leser).zeilen + verweise(seite, leser)
    ziele = [f"Ziel {name}: Seite {leser.get_destination_page_number(z) + 1}" for name, z in sorted(leser.named_destinations.items())]
    return "\n".join(zeilen + ([""] + ziele if ziele else [])) + "\n"
