"""Die Klärungsliste: offene Punkte, die nicht das Team erledigt, sondern jemand anderes klären oder liefern muss
(Konventionen, Abschnitt 14).

Der Abschnitt ``[klaerungen]`` in ``nachweis.toml`` nennt mit ``datei`` eine Markdown-Datei; gelesen wird ihre erste
Tabelle, deren Kopfzeile die Pflichtspalten ``Nr``, ``Art``, ``Punkt``, ``Zuständig`` und ``Status`` enthält. Dazu
wahlweise ``Bezug``, ``Frist`` und ``Antwort``; weitere Spalten werden übergangen. Ein senkrechter Strich im Text
steht als ``\\|``.

    | Nr | Art | Punkt | Bezug | Zuständig | Frist | Status | Antwort |
    |---|---|---|---|---|---|---|---|
    | K-001 | Frage | Ab welcher Temperatur soll der Alarm auslösen? | SAF-0001 | Muster GmbH | baseline/1.0 | offen | |

Ein Punkt wird nie gelöscht, nur mit ``geklärt`` oder ``entfällt`` und einer Antwort abgeschlossen.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from pathlib import Path

from . import kennungen, tabellen
from .pfade import Pfade
from .stand import BASELINE_PRAEFIX, GitLauf
from .tabellen import einfach, titel_der_anforderungen

ABSCHNITT = "klaerungen"
DATEI = "klaerungen.pdf"
SPALTE_NR, SPALTE_ART, SPALTE_PUNKT, SPALTE_ZUSTAENDIG, SPALTE_STATUS = "Nr", "Art", "Punkt", "Zuständig", "Status"
SPALTE_BEZUG, SPALTE_FRIST, SPALTE_ANTWORT = "Bezug", "Frist", "Antwort"
PFLICHT = (SPALTE_NR, SPALTE_ART, SPALTE_PUNKT, SPALTE_ZUSTAENDIG, SPALTE_STATUS)
FRAGE, ANNAHME, WIDERSPRUCH, ZULIEFERUNG = "Frage", "Annahme", "Widerspruch", "Zulieferung"
ARTEN = (FRAGE, ANNAHME, WIDERSPRUCH, ZULIEFERUNG)
OFFEN, GEKLAERT, ENTFAELLT = "offen", "geklärt", "entfällt"
STATUS = (OFFEN, GEKLAERT, ENTFAELLT)
UEBERFAELLIG, VERSTRICHEN = "überfällig", "verstrichen"
# Was der Zuständige je Art tun soll – Überschriften der Übersicht.
AUFTRAG = {
    FRAGE: "Fragen – bitte beantworten",
    ANNAHME: "Annahmen – bitte bestätigen oder berichtigen",
    WIDERSPRUCH: "Widersprüche – bitte auflösen",
    ZULIEFERUNG: "Zulieferungen – bitte liefern",
}

ISO_DATUM = re.compile(r"^\d{4}-\d{1,2}-\d{1,2}$")
DEUTSCHES_DATUM = re.compile(r"^(\d{1,2})\.(\d{1,2})\.(\d{4})$")


class KlaerungenFehler(ValueError):
    """Eine Angabe zur Klärungsliste auf der Kommandozeile passt nicht."""


# [impl->req~EIN-0005~5]
def einrichten(orte: Pfade) -> str:
    """Was zu tun ist, wenn es keine Klärungsliste gibt, mit den Pfaden dieses Projekts."""
    return (
        "Keine Klärungsliste eingerichtet. In nachweis.toml einen Abschnitt [klaerungen] mit "
        f'datei = "{orte.ordner}klaerungen.md" eintragen und dort eine Tabelle mit den Spalten Nr, Art, Punkt, '
        f"Zuständig und Status anlegen ({orte.konventionen} Abschnitt 14)."
    )


@dataclass(frozen=True)
class Einstellung:
    """Der Abschnitt ``[klaerungen]`` aus ``nachweis.toml``."""

    datei: str  # Pfad der Markdown-Datei, relativ zum Projektordner; leer, wenn er fehlt
    beteiligte: tuple[str, ...] | None = None  # None ohne Schlüssel beteiligte
    fehler: str = ""  # eine unbrauchbare Angabe im Abschnitt, etwa beteiligte ohne Liste


@dataclass(frozen=True)
class Frist:
    text: str = ""  # wie in der Datei
    datum: dt.date | None = None
    baseline: str = ""

    @property
    def anzeige(self) -> str:
        return f"{self.datum:%d.%m.%Y}" if self.datum else self.text


@dataclass(frozen=True)
class Punkt:
    nr: str
    art: str
    punkt: str
    zustaendig: str
    status: str
    bezug: tuple[str, ...] = ()
    frist: Frist = Frist()
    antwort: str = ""
    zeile: int = 0

    @property
    def offen(self) -> bool:
        return self.status == OFFEN

    @property
    def abgeschlossen(self) -> bool:
        return self.status in (GEKLAERT, ENTFAELLT)


@dataclass(frozen=True)
class Liste:
    datei: Path
    punkte: tuple[Punkt, ...]

    def punkt(self, nr: str) -> Punkt | None:
        return next((p for p in self.punkte if p.nr == nr), None)

    def offene(self) -> list[Punkt]:
        return [p for p in self.punkte if p.offen]


def aus_toml(inhalt: dict) -> Einstellung | None:
    """Der Abschnitt ``[klaerungen]``; None ohne Abschnitt."""
    abschnitt = inhalt.get(ABSCHNITT)
    if abschnitt is None:
        return None
    if not isinstance(abschnitt, dict):
        return Einstellung("", fehler="[klaerungen] ist kein Abschnitt")
    beteiligte = abschnitt.get("beteiligte")
    fehler = ""
    if beteiligte is not None:
        if isinstance(beteiligte, list) and all(isinstance(b, str) for b in beteiligte):
            beteiligte = tuple(einfach(b) for b in beteiligte if b.strip())
        else:
            fehler = '[klaerungen] beteiligte ist keine Liste von Namen (beteiligte = ["Muster GmbH", "Auftragnehmer"])'
            beteiligte = None
    return Einstellung(str(abschnitt.get("datei", "")).strip(), beteiligte, fehler)


# ---------------------------------------------------------------- Liste lesen


def _erlaubt(wert: str, erlaubt: tuple[str, ...]) -> str | None:
    """Der erlaubte Wert in seiner Schreibweise, Groß- und Kleinschreibung egal; None, wenn er nicht erlaubt ist."""
    return next((e for e in erlaubt if e.casefold() == wert.casefold()), None)


# [impl->req~KLA-0005~1]
def lies_frist(text: str) -> Frist | str:
    """Datum (2027-01-15 oder 15.01.2027), Baseline (baseline/1.0) oder freier Text; ein Wert, der wie ein Datum
    aussieht, aber keines ist, ergibt den Grund als Text."""
    if not text:
        return Frist()
    try:
        if ISO_DATUM.match(text):
            jahr, monat, tag = (int(t) for t in text.split("-"))
            return Frist(text, dt.date(jahr, monat, tag))
        treffer = DEUTSCHES_DATUM.match(text)
        if treffer:
            tag, monat, jahr = (int(t) for t in treffer.groups())
            return Frist(text, dt.date(jahr, monat, tag))
    except ValueError:
        return f"Frist {text} ist kein gültiges Datum"
    if text.startswith(BASELINE_PRAEFIX):
        return Frist(text, baseline=text)
    return Frist(text)


# [impl->req~KLA-0001~1]
# [impl->req~KLA-0002~1]
# [impl->req~KLA-0005~1]
def lies_text(text: str, datei: Path) -> tuple[Liste | None, list[kennungen.Befund]]:
    """Die Punkte der ersten Tabelle mit allen Pflichtspalten und die Befunde zu ihren Einträgen. Ohne eine solche
    Tabelle gibt es keine Liste."""
    zeilen, befunde = tabellen.lies_zeilen(text, datei, PFLICHT)
    if zeilen is None:
        return None, befunde
    punkte: list[Punkt] = []
    erste_zeile: dict[str, int] = {}
    for z in zeilen:
        nr, art, status, zeile = z[SPALTE_NR], z[SPALTE_ART], z[SPALTE_STATUS], z.nummer
        name = nr or f"Zeile {zeile}"

        def melde(grund: str) -> None:
            befunde.append(kennungen.Befund(datei, zeile, f"{name}: {grund}"))

        if not nr:
            befunde.append(kennungen.Befund(datei, zeile, "leere Nummer"))
        elif nr in erste_zeile:
            melde(f"Nummer {nr} doppelt (zuerst in Zeile {erste_zeile[nr]})")
        else:
            erste_zeile[nr] = zeile
        art_ = _erlaubt(art, ARTEN)
        if art_ is None:
            melde(f"Art „{art}“ unbekannt – erlaubt sind {', '.join(ARTEN)}" if art else "leere Art")
        status_ = _erlaubt(status, STATUS)
        if status_ is None:
            melde(f"Status „{status}“ unbekannt – erlaubt sind {', '.join(STATUS)}" if status else "leerer Status")
        if not z[SPALTE_PUNKT]:
            melde("leerer Punkt")
        if not z[SPALTE_ZUSTAENDIG]:
            melde("kein Zuständiger")
        antwort = z[SPALTE_ANTWORT]
        if status_ in (GEKLAERT, ENTFAELLT) and not antwort:
            melde(f"Status {status_} ohne Antwort – die Antwort oder den Grund mit Quelle eintragen")
        frist = lies_frist(z[SPALTE_FRIST])
        if isinstance(frist, str):
            melde(frist)
            frist = Frist(z[SPALTE_FRIST])
        punkte.append(Punkt(
            nr, art_ or art, z[SPALTE_PUNKT], z[SPALTE_ZUSTAENDIG], status_ or status,
            z.liste(SPALTE_BEZUG), frist, antwort, zeile,
        ))
    return Liste(datei, tuple(punkte)), befunde


def lies(einstellung: Einstellung, wurzel: Path, konfigdatei: Path) -> tuple[Liste | None, list[kennungen.Befund]]:
    """Liest die Klärungsliste mit den Befunden zu Abschnitt, Datei und Einträgen."""
    befunde: list[kennungen.Befund] = []
    if einstellung.fehler:
        befunde.append(kennungen.Befund(konfigdatei, 0, einstellung.fehler))
    if not einstellung.datei:
        return None, [*befunde, kennungen.Befund(konfigdatei, 0, '[klaerungen] nennt keine Datei (datei = "…")')]
    datei = wurzel / einstellung.datei
    text = tabellen.lies_datei(datei, "Klärungsliste")
    if isinstance(text, kennungen.Befund):
        return None, [*befunde, text]
    liste, weitere = lies_text(text, datei)
    return liste, befunde + weitere


# ---------------------------------------------------------------- Prüfung


# [impl->req~KLA-0003~1]
def pruefe_bezuege(liste: Liste, anforderungen: dict[str, str], kunden: set[str] | None) -> list[kennungen.Befund]:
    """Die Befunde zu den Bezügen der Punkte (``tabellen.pruefe_bezuege``)."""
    return tabellen.pruefe_bezuege(liste.datei, [(p.nr, p.zeile, p.bezug) for p in liste.punkte], anforderungen, kunden)


# [impl->req~KLA-0004~1]
def pruefe_beteiligte(liste: Liste, beteiligte: tuple[str, ...] | None) -> list[kennungen.Befund]:
    """Mit einer Liste der Beteiligten muss jeder Zuständige darin stehen."""
    if beteiligte is None:
        return []
    erlaubt = ", ".join(f"„{b}“" for b in beteiligte) or "keine"
    return [
        kennungen.Befund(
            liste.datei, p.zeile,
            f"{p.nr}: Zuständig „{p.zustaendig}“ steht nicht in [klaerungen] beteiligte (erlaubt: {erlaubt})",
        )
        for p in liste.punkte
        if p.zustaendig and einfach(p.zustaendig) not in beteiligte
    ]


def lies_und_pruefe(
    einstellung: Einstellung, wurzel: Path, konfigdatei: Path, anforderungen: list[kennungen.Anforderung],
    kunden: set[str] | None,
) -> tuple[Liste | None, list[kennungen.Befund]]:
    """Die Klärungsliste mit allen Befunden: Abschnitt, Datei, Einträge, Bezüge und Beteiligte."""
    liste, befunde = lies(einstellung, wurzel, konfigdatei)
    if liste is not None:
        befunde += pruefe_bezuege(liste, titel_der_anforderungen(anforderungen), kunden)
        befunde += pruefe_beteiligte(liste, einstellung.beteiligte)
    return liste, befunde


# [impl->req~KLA-0005~1]
def zustand(p: Punkt, heute: dt.date, freigegeben: set[str]) -> str:
    """„überfällig“, „verstrichen“ oder leer; nur offene Punkte haben einen Zustand."""
    if not p.offen:
        return ""
    if p.frist.datum is not None and p.frist.datum < heute:
        return UEBERFAELLIG
    if p.frist.baseline and p.frist.baseline in freigegeben:
        return VERSTRICHEN
    return ""


def _zustand_text(p: Punkt, z: str) -> str:
    if z == UEBERFAELLIG:
        return f"{p.nr} überfällig seit {p.frist.anzeige} ({p.zustaendig})"
    return f"{p.nr} verstrichen: {p.frist.baseline} ist schon freigegeben ({p.zustaendig})"


# [impl->req~KLA-0005~1]
def hinweise_zu_fristen(liste: Liste, heute: dt.date, freigegeben: set[str]) -> list[str]:
    """Ein Hinweis für alle offenen Punkte, deren Frist vorbei ist; er ändert das Ergebnis der Prüfung nicht."""
    vorbei = [(p, z) for p in liste.punkte for z in [zustand(p, heute, freigegeben)] if z]
    if not vorbei:
        return []
    anzahl = "1 offener Punkt" if len(vorbei) == 1 else f"{len(vorbei)} offene Punkte"
    return [f"Klärungsliste: {anzahl} mit verstrichener Frist – " + "; ".join(_zustand_text(p, z) for p, z in vorbei) + "."]


# [impl->req~KLA-0010~1]
def hinweise_zu_annahmen(liste: Liste, frueher: list[tuple[str, Liste]]) -> list[str]:
    """Annahmen, die zum Tag einer freigegebenen Baseline offen waren und es noch sind: Mit der Freigabe hat der
    Auftraggeber sie bestätigt, der Status ist nachzutragen. ``frueher`` ist (Baseline, Liste zu ihrem Tag), die
    älteste zuerst; je Annahme zählt die erste Baseline."""
    gemeldet: dict[str, str] = {}
    for baseline, alt in frueher:
        for a in alt.offene():
            jetzt = liste.punkt(a.nr)
            if a.art == ANNAHME and jetzt is not None and jetzt.offen and jetzt.art == ANNAHME and a.nr not in gemeldet:
                gemeldet[a.nr] = baseline
    return [
        f"Klärungsliste: Annahme {nr} ist mit der Freigabe von {baseline} bestätigt – Status auf {GEKLAERT} setzen, "
        f"Antwort „bestätigt mit der Freigabe von {baseline}“"
        for nr, baseline in gemeldet.items()
    ]


# ---------------------------------------------------------------- Stand zum Tag einer Baseline

# [impl->req~KLA-0010~1]
# [impl->req~KLA-0011~1]
def liste_im_stand(git: GitLauf, stand: str, konfigdatei: str = "nachweis.toml") -> Liste | None:
    """Die Klärungsliste im Git-Stand ``stand`` nach der ``nachweis.toml`` dieses Stands; None, wenn es dort keine
    gab oder sie nicht lesbar ist. Das Arbeitsverzeichnis bleibt unberührt."""

    def datei(inhalt: dict) -> str:
        einstellung = aus_toml(inhalt)
        return einstellung.datei if einstellung is not None else ""

    gelesen = tabellen.text_im_stand(git, stand, datei, konfigdatei)
    return lies_text(*gelesen)[0] if gelesen is not None else None


# ---------------------------------------------------------------- Übersicht je Zuständigem


def _natuerlich(nr: str) -> list:
    return [(0, int(t)) if t.isdigit() else (1, t.casefold()) for t in re.split(r"(\d+)", nr) if t]


def _fristschluessel(f: Frist) -> tuple:
    if f.datum is not None:
        return (0, f.datum.isoformat())
    if f.baseline:
        return (1, f.baseline)
    if f.text:
        return (2, f.text.casefold())
    return (3, "")


# [impl->req~KLA-0006~1]
def gruppen(
    liste: Liste, heute: dt.date, freigegeben: set[str], beteiligte: tuple[str, ...] | None = None
) -> list[tuple[str, list[Punkt]]]:
    """Die offenen Punkte je Zuständigem: in der Reihenfolge der Beteiligten, sonst alphabetisch; in jeder Gruppe
    überfällige und verstrichene zuerst, dann nach Frist (Datum, Baseline, freier Text, ohne) und Nummer."""
    je: dict[str, list[Punkt]] = {}
    for p in liste.offene():
        je.setdefault(einfach(p.zustaendig), []).append(p)
    reihenfolge = list(beteiligte or ())
    namen = sorted(je, key=lambda n: (reihenfolge.index(n) if n in reihenfolge else len(reihenfolge), n.casefold()))
    return [
        (n, sorted(je[n], key=lambda p: (not zustand(p, heute, freigegeben), _fristschluessel(p.frist), _natuerlich(p.nr))))
        for n in namen
    ]


UMLAUTE = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})


# [impl->req~KLA-0006~1]
def dateiname(zustaendig: str) -> str:
    """„Muster GmbH“ → ``klaerungen-muster-gmbh.pdf``."""
    name = re.sub(r"[^a-z0-9]+", "-", zustaendig.casefold().translate(UMLAUTE)).strip("-")
    return f"klaerungen-{name or 'ohne-namen'}.pdf"


# ---------------------------------------------------------------- Freigabedokument


@dataclass(frozen=True)
class Freigabeteil:
    """Was das Freigabedokument aus der Klärungsliste zeigt."""

    faellig: tuple[Punkt, ...]  # offen außer Annahmen, Frist gleich dieser Baseline
    annahmen: tuple[Punkt, ...]  # offene Annahmen: gelten mit der Freigabe als bestätigt
    weitere: tuple[Punkt, ...]  # übrige offene Punkte außer Annahmen
    geklaert: tuple[Punkt, ...]  # seit der vorigen Baseline geklärt oder entfallen
    seit: str = ""  # vorige Baseline; leer beim ersten Freigabedokument oder ohne Liste zu ihrem Tag

    @property
    def offen(self) -> int:
        return len(self.faellig) + len(self.weitere)


# [impl->req~KLA-0008~1]
# [impl->req~KLA-0010~1]
# [impl->req~KLA-0011~1]
def fuer_freigabe(liste: Liste, baseline: str, vorige: str = "", vorige_liste: Liste | None = None) -> Freigabeteil:
    """Fällige, bestätigte Annahmen, weitere offene und seit ``vorige`` geklärte Punkte – ohne vorige Baseline oder
    ohne Klärungsliste zu ihrem Tag alle geklärten und entfallenen."""
    offen = [p for p in liste.offene() if p.art != ANNAHME]
    faellig = tuple(p for p in offen if p.frist.baseline == baseline)
    weitere = tuple(p for p in offen if p.frist.baseline != baseline)
    annahmen = tuple(p for p in liste.offene() if p.art == ANNAHME)
    if vorige and vorige_liste is not None:
        def neu_geklaert(p: Punkt) -> bool:
            alt = vorige_liste.punkt(p.nr)
            return alt is None or alt.offen
        geklaert = tuple(p for p in liste.punkte if p.abgeschlossen and neu_geklaert(p))
        return Freigabeteil(faellig, annahmen, weitere, geklaert, vorige)
    return Freigabeteil(faellig, annahmen, weitere, tuple(p for p in liste.punkte if p.abgeschlossen))


# [impl->req~KLA-0008~1]
# [impl->req~KLA-0010~1]
def satz_der_ersten_seite(t: Freigabeteil) -> str:
    """„3 offene Klärungen, davon 1 vor dieser Freigabe fällig.“ und die Zahl der bestätigten Annahmen."""
    if t.offen:
        satz = f"{t.offen} offene Klärung{'' if t.offen == 1 else 'en'}"
        satz += f", davon {len(t.faellig)} vor dieser Freigabe fällig." if t.faellig else "."
    else:
        satz = "Keine offenen Klärungen."
    n = len(t.annahmen)
    if n:
        satz += " 1 Annahme gilt mit dieser Freigabe als bestätigt." if n == 1 else (
            f" {n} Annahmen gelten mit dieser Freigabe als bestätigt."
        )
    return satz
