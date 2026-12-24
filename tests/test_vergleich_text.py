"""Zwei Fassungen in einem Text, bis auf den Buchstaben (ab 1.16.0): Wörter, Zahlen, Sätze, Aufzählungen, Bilder,
Verschobenes – und die Gegenprobe, dass sich aus dem gemeinsamen Text beide Fassungen ergeben."""

from __future__ import annotations

import random
import re
import unicodedata

import pytest

from nachweis import unterschiede
from nachweis.unterschiede import (
    ENTFERNT, ENTFERNT_BLASS, GLEICH, HINWEIS, NEU, NEU_BLASS, NUR_ALT, NUR_NEU, Bildzug, Teile, fassung_aus, liste_in_einem,
    satz_in_einem, schluessel, text_in_einem, wert_in_einem,
)

BILD = "\ue004"
KLAMMERN = {
    GLEICH: ("", ""), ENTFERNT: ("[-", "-]"), NEU: ("{+", "+}"), ENTFERNT_BLASS: ("[~", "~]"), NEU_BLASS: ("{~", "~}"),
    HINWEIS: ("<", ">"),
}
WAR, STEHT = "<(verschoben, war hier)>", "<(verschoben, steht jetzt hier)>"


def lesbar(teile: Teile) -> str:
    """Kräftig [-entfernt-] und {+neu+}, blass [~entfernt~] und {~neu~}, <Hinweis>."""
    return "".join(f"{KLAMMERN[art][0]}{text}{KLAMMERN[art][1]}" for text, art in teile)


def satz(alt: str, neu: str) -> str:
    return lesbar(satz_in_einem(alt, neu))


def text(alt: str, neu: str) -> str:
    return lesbar(text_in_einem(alt, neu).teile)


# ---------------------------------------------------------------- VGL-0004: Wörter und Zahlen


# [utest~test_wort_bis_auf_den_buchstaben~1->req~VGL-0004~1]
@pytest.mark.parametrize("alt, neu, erwartet", [
    ("Messwert", "Messwerte", "[~Messwert~] {~Messwert~}{+e+}"),
    ("weicht", "weichen", "[~weich~][-t-] {~weich~}{+en+}"),
    ("Das Gerät zeigt den Alarm.", "Das Gerät zeigt die Alarme.", "Das Gerät zeigt [~de~][-n-][~ Alarm~] {~d~}{+i+}{~e Alarm~}{+e+}."),
    ("Drücken der Taste löscht ihn.", "Drücken der Knopf löscht ihn.", "Drücken der [-Taste-] {+Knopf+} löscht ihn."),
    ("Der Ton ist laut.", "Der Ton ist sehr laut.", "Der Ton ist {+sehr+} laut."),
    ("Der Ton ist sehr laut.", "Der Ton ist laut.", "Der Ton ist [-sehr-] laut."),
    ("Der Ton ist laut", "Der Ton ist laut.", "Der Ton ist laut{+.+}"),
    ("Strasse", "Straße", "[~Stra~][-ss-][~e~] {~Stra~}{+ß+}{~e~}"),
])
def test_wort_bis_auf_den_buchstaben(alt, neu, erwartet):
    assert satz(alt, neu) == erwartet


# [utest~test_zahl_mit_einheit_immer_ganz~1->req~VGL-0004~1]
@pytest.mark.parametrize("alt, neu", [
    ("28 °C", "30 °C"), ("28 °C", "28 K"), ("0,5 K", "0,3 K"), ("10 Sekunden", "15 Sekunden"), ("5 s", "5 min"),
    ("10–20 °C", "10–25 °C"), ("99 %", "99,9 %"), ("2026-12-24", "2026-12-31"), ("SAF-0001", "SAF-0002"), ("v1.2", "v1.3"),
    ("-5 °C", "5 °C"),
])
def test_zahl_mit_einheit_immer_ganz(alt, neu):
    assert satz(f"Der Wert {alt} gilt hier.", f"Der Wert {neu} gilt hier.") == f"Der Wert [-{alt}-] {{+{neu}+}} gilt hier."


# [utest~test_ergaenzter_satz~1->req~VGL-0004~1]
def test_ergaenzter_satz():
    alt = "Das Gerät misst jede Minute."
    assert text(alt, f"{alt} Es speichert den Wert.") == f"{alt} {{+Es speichert den Wert.+}}"
    assert text(f"{alt} Es speichert den Wert.", alt) == f"{alt} [-Es speichert den Wert.-]"
    assert text(f"{alt}\n\nEs speichert.", f"{alt}\n\nZwischen.\n\nEs speichert.") == f"{alt}\n\n{{+Zwischen.+}}\n\nEs speichert."


# [utest~test_satz_weitgehend_neu~1->req~VGL-0004~1]
def test_satz_weitgehend_neu():
    alt, neu = "Das Gerät warnt bei Hitze mit einem Ton.", "Ein rotes Licht zeigt dem Nutzer Hitze an."
    assert text(alt, neu) == f"[-{alt}-] {{+{neu}+}}"
    # Genau die Hälfte der Wörter ist gleich: Der Satz ist geändert, nicht ersetzt.
    assert satz("eins zwei drei vier", "eins zwei fünfzig sechzig") == "eins zwei [-drei vier-] {+fünfzig sechzig+}"
    assert satz("eins zwei drei vier fünf", "eins zwei sechs sieben acht") == (
        "[-eins zwei drei vier fünf-] {+eins zwei sechs sieben acht+}"
    )


# [utest~test_leerraum_bleibt_unmarkiert~1->req~VGL-0004~1]
@pytest.mark.parametrize("alt, neu", [
    ("Das Gerät misst jede Minute.", "Das  Gerät\nmisst jede\n  Minute."),
    ("Ein Satz. Noch einer.", "Ein Satz.\n\nNoch einer."),
    ("- eins\n- zwei", "* eins\n\n* zwei"),
    ("28 °C", "28 °C"),
    ("é", "é"),
])
def test_leerraum_bleibt_unmarkiert(alt, neu):
    verglichen = text_in_einem(alt, neu)
    assert verglichen.gleich
    assert schluessel(verglichen.teile[0][0].replace("- ", "")) == schluessel(neu.replace("* ", ""))


# [utest~test_aufzaehlung~1->req~VGL-0004~1]
def test_aufzaehlung():
    assert text("- rot\n- grün", "- rot\n- gelb\n- grün") == "- rot\n{+- gelb+}\n- grün"
    assert text("1. an\n2. aus", "1. an\n2. warten\n3. aus") == "1. an\n{+2. warten+}\n[-2.-]{+3.+} aus"
    assert text("- Taste kurz drücken", "- Taste lang drücken") == "- Taste [-kurz-] {+lang+} drücken"


# [utest~test_abkuerzung_trennt_keinen_satz~1->req~VGL-0004~1]
def test_abkuerzung_trennt_keinen_satz():
    alt = "Das gilt z. B. für Nr. 3 bzw. Abs. 4 am 3. Mai. Danach gilt es nicht."
    assert text(alt, alt.replace("Danach gilt es nicht.", "")) == "Das gilt z. B. für Nr. 3 bzw. Abs. 4 am 3. Mai. [-Danach gilt es nicht.-]"
    assert text("Er misst; er zeigt an.", "Er misst; er speichert; er zeigt an.") == "Er misst; {+er speichert;+} er zeigt an."


# [utest~test_absaetze_wie_im_neuen_text~1->req~VGL-0004~1]
def test_absaetze_wie_im_neuen_text():
    """Ein Umbruch mitten im Absatz ist nur die Zeilenlänge der Quelle, eine Leerzeile trennt Absätze."""
    alt = "Eins\nzwei.\n\nDrei vier.\n \nFünf."
    assert text(alt, alt.replace("vier", "acht")) == "Eins zwei.\n\nDrei [-vier-] {+acht+}.\n\nFünf."


# ---------------------------------------------------------------- VGL-0005: Verschobenes


# [utest~test_satz_verschoben~1->req~VGL-0005~1]
def test_satz_verschoben():
    a, b, c = "Das Gerät misst.", "Ein Alarm ertönt.", "Die Anzeige leuchtet."
    assert text(f"{a} {b} {c}", f"{b} {c} {a}") == f"[~{a}~] {WAR} {b} {c} {{~{a}~}} {STEHT}"
    # Wortgleich, sonst nichts: Ein geänderter Satz an anderer Stelle ist entfernt und neu.
    anders = "Das Gerät misst oft."
    assert text(f"{a} {b} {c}", f"{b} {c} {anders}") == f"[-{a}-] {b} {c} {{+{anders}+}}"


# [utest~test_verschoben_zaehlt_je_vorkommen~1->req~VGL-0005~1]
def test_verschoben_zaehlt_je_vorkommen():
    """Steht ein Satz nachher zweimal da, ist einer verschoben und einer neu."""
    a, rest = "Das Gerät misst.", "Ein Alarm ertönt. Die Anzeige leuchtet."
    assert text(f"{a} {rest}", f"{rest} {a} {a}") == f"[~{a}~] {WAR} {rest} {{~{a}~}} {STEHT} {{+{a}+}}"


# ---------------------------------------------------------------- VGL-0006: Angaben und Bilder


# [utest~test_angaben_als_ganzes~1->req~VGL-0006~1]
def test_angaben_als_ganzes():
    assert lesbar(wert_in_einem("Rev. 1", "Rev. 2")) == "[-Rev. 1-] {+Rev. 2+}"
    assert lesbar(wert_in_einem("MUST", "MUST")) == "MUST"
    assert lesbar(wert_in_einem("", "intern")) == "{+intern+}"
    assert lesbar(wert_in_einem("intern", "")) == "[-intern-]"
    assert wert_in_einem("", "") == []


# [utest~test_liste_ohne_reihenfolge~1->req~VGL-0006~1]
@pytest.mark.parametrize("alt, neu, erwartet", [
    (["a", "b"], ["b", "a"], "b, a"),
    (["a", "b", "c"], ["a", "c"], "a, [-b-], c"),
    (["a"], ["a", "b"], "a, {+b+}"),
    (["a", "b"], [], "[-a-], [-b-]"),
    ([], ["a"], "{+a+}"),
])
def test_liste_ohne_reihenfolge(alt, neu, erwartet):
    assert lesbar(liste_in_einem(alt, neu)) == erwartet


# [utest~test_bilder_im_text~1->req~VGL-0006~1]
def test_bilder_im_text():
    def mit(davor: str, beschreibung: str, danach: str) -> str:
        return f"{davor}\n\n{BILD}{beschreibung}\n\n{danach}"

    alt = mit("So sieht es aus:", "Gerät von vorn", "Ende.")
    gleich = text_in_einem(alt, alt, BILD, ["x"], ["x"])
    assert gleich.gleich and gleich.bilder == (Bildzug(False, 0, GLEICH),)
    ausgetauscht = text_in_einem(alt, alt, BILD, ["x"], ["y"])
    assert not ausgetauscht.gleich
    assert ausgetauscht.bilder == (Bildzug(True, 0, ENTFERNT), Bildzug(False, 0, NEU))
    assert lesbar(ausgetauscht.teile) == (
        f"So sieht es aus:\n\n{BILD}[~Gerät von vorn~]\n\n{BILD}{{~Gerät von vorn~}}\n\nEnde."
    )
    beschreibung = text_in_einem(alt, alt.replace("vorn", "hinten"), BILD, ["x"], ["x"])
    assert beschreibung.bilder == (Bildzug(False, 0, GLEICH),)
    assert lesbar(beschreibung.teile) == f"So sieht es aus:\n\n{BILD}Gerät von [-vorn-] {{+hinten+}}\n\nEnde."
    verschoben = text_in_einem(f"{BILD}Plan\n\nEins.\n\nZwei.", f"Eins.\n\nZwei.\n\n{BILD}Plan", BILD, ["x"], ["x"])
    assert verschoben.bilder == (Bildzug(True, 0, ENTFERNT_BLASS), Bildzug(False, 0, NEU_BLASS))
    weg = text_in_einem(f"Eins.\n\n{BILD}Plan", "Eins.", BILD, ["x"], [])
    assert weg.bilder == (Bildzug(True, 0, ENTFERNT),)


# ---------------------------------------------------------------- Gegenprobe

WOERTER = [
    *"Das Gerät misst die Temperatur und zeigt sie an Messwert Messwerte weicht weichen Taste Knopf der den Alarm Alarme".split(),
    "z. B.", "Nr.", "`req~SAF-0001~1`", "Soll/Ist", "é", "→", "28 °C", "30 °C", "5 s", "5 min", "0,5 K", "-5 °C", "10–20 °C", "3.",
]


class Zufall(random.Random):
    def satz(self) -> str:
        woerter = self.choices(WOERTER, k=self.choice([1, 2, 5, 9, 14]))
        return " ".join(w + self.choice([",", ";", ")"]) if self.random() < 0.1 else w for w in woerter) + self.choice("..!?;")

    def text(self) -> str:
        ergebnis = self.satz()
        for _ in range(self.choice([0, 1, 2, 3, 5])):
            ergebnis += self.choice([" ", "\n\n", "\n- ", "\n2. "]) + self.satz()
        return ergebnis

    def geaendert(self, text: str) -> str:
        for _ in range(self.choice([0, 1, 1, 2, 4])):
            stelle, art = self.randrange(len(text) + 1), self.randrange(6)
            if art == 0:
                text = text[:stelle] + self.choice("abe nX.5 ") + text[stelle:]
            elif art == 1:
                text = text[:stelle] + text[stelle + self.randrange(1, 9):]
            elif art == 2:
                saetze = re.split(r"(?<=\.) ", text)
                self.shuffle(saetze)
                text = " ".join(saetze)
            elif art == 3:
                text = text.replace(self.choice(WOERTER), self.choice(WOERTER), 1)
            elif art == 4:
                text += self.choice([" ", "\n\n", "\n- "]) + self.satz()
            else:
                text = text.replace(" ", self.choice(["  ", "\n"]), 2)
        # Ein Strich ohne Text ist kein Punkt einer Aufzählung.
        return re.sub(r"(?m)^[ \t]*[-*+][ \t]*$", "", text)


def kern(text: str) -> str:
    """Leerraum und Aufzählungsstriche zählen nicht."""
    return "".join(unicodedata.normalize("NFC", re.sub(r"(?<!\S)[-*+](?=\s|$)", " ", text)).split())


# [utest~test_beide_fassungen_ergeben_sich~1->req~VGL-0004~1]
@pytest.mark.parametrize("saat", range(8))
def test_beide_fassungen_ergeben_sich(saat):
    """Keine Änderung geht verloren: Ohne das Neue ergibt sich der alte Text, ohne das Alte der neue, und unmarkiert ist nur,
    was gleich ist."""
    zufall = Zufall(saat)
    for _ in range(150):
        alt = zufall.text()
        neu = zufall.geaendert(alt) if zufall.random() < 0.8 else zufall.text()
        verglichen = text_in_einem(alt, neu)
        assert kern(fassung_aus(verglichen.teile, neu=False)) == kern(alt), (alt, neu)
        assert kern(fassung_aus(verglichen.teile, neu=True)) == kern(neu), (alt, neu)
        assert not verglichen.gleich or kern(alt) == kern(neu), (alt, neu)
        for (x, art), (y, danach) in zip(verglichen.teile, verglichen.teile[1:]):
            assert not (art in NUR_ALT and danach in NUR_NEU and x[-1].isalnum() and y[0].isalnum()), (alt, neu)


# [utest~test_langer_text_bleibt_schnell~1->req~VGL-0004~1]
def test_langer_text_bleibt_schnell(monkeypatch):
    """Über einer festen Zahl von Paaren gilt eine Stelle als neu geschrieben, statt alles mit allem zu vergleichen."""
    alt, neu = "Eins rot. Zwei rot.", "Eins blau. Zwei blau."
    assert text(alt, neu) == "Eins [-rot-] {+blau+}. Zwei [-rot-] {+blau+}."
    monkeypatch.setattr(unterschiede, "HOECHSTENS_PAARE", 3)
    assert text(alt, neu) == "[-Eins rot.-] [-Zwei rot.-] {+Eins blau.+} {+Zwei blau.+}"
