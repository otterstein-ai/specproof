"""Vergleich zweier Stände: jede Anforderung und jeder Begriff einmal, Entferntes und Neues bis auf den Buchstaben markiert.

Ein Stand ist ein Tag, Branch oder Commit, der Arbeitsstand samt nicht eingecheckter Änderungen oder das, was nach der
Übernahme eines offenen Vorschlags gälte. Verglichen wird der lesbare Wortlaut wie im Freigabedokument. Der Text selbst
kommt aus ``unterschiede``; hier entsteht, was zusammengehört und in welcher Reihenfolge es steht.
"""

from __future__ import annotations

import datetime as dt
from collections import Counter
from collections.abc import Callable, Hashable, Iterable
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from . import bilder, fassungen, glossar, historie, kennungen, pruefung, staende, stand, tabellen, vorschlag
from .ablauf import pruefe_klon
from .kennungen import BILDSTELLE, Anforderung
from .satz import IN_WORTEN, NACHWEISARTEN
from .unterschiede import (
    ENTFERNT, ENTFERNT_BLASS, GEAENDERT, GLEICH, HINWEIS, NEU_BLASS, STEHT_HIER, WAR_HIER, Teile, Textvergleich, Zug,
    liste_in_einem, ordne, satz_in_einem, schluessel, text_in_einem, unveraendert, verbinde, wert_der_saetze, wert_in_einem,
)
from .unterschiede import NEU as NEUER_TEXT

NEU, ENTFALLEN, UNVERAENDERT = "neu", "entfallen", "unverändert"
ARTEN = (NEU, GEAENDERT, ENTFALLEN, UNVERAENDERT)
ARBEITSSTAND = "Arbeitsstand"
NICHT_EINGECHECKT = "Arbeitsstand, nicht eingecheckt"
LETZTER_COMMIT = "letzter Commit"
OHNE_KENNUNG = "ohne Kennung"


class VergleichFehler(ValueError):
    """Ein Stand ist nicht bestimmbar."""


# ------------------------------------------------------------------------------------------------ Stände


@dataclass(frozen=True)
class Seite:
    """Ein Stand mit allem, was der Vergleich daraus braucht."""

    name: str  # wie der Mensch ihn nennt: „baseline/1.0“, „Arbeitsstand, nicht eingecheckt“
    commit: str  # zwölf Stellen; beim Arbeitsstand der, auf dem er beruht
    zeitpunkt: str  # ISO; beim Arbeitsstand der Zeitpunkt des Vergleichs
    anforderungen: tuple[Anforderung, ...] = ()
    glossar: glossar.Glossar | None = None
    bilder: dict[str, bytes] = field(default_factory=dict)  # Inhalt nach Objektkennung
    beruht_auf: bool = False  # der Commit ist nur die Grundlage, der Stand enthält mehr

    @property
    def commit_text(self) -> str:
        if self.commit == "unbekannt":
            return "kein Commit"
        return f"beruht auf Commit {self.commit}" if self.beruht_auf else f"Commit {self.commit}"


# [impl->req~VGL-0001~1]
def bestimme_commit(git: stand.GitLauf, angabe: str | None = None) -> str:
    """Der Commit zu einem Tag, Branch oder Commit, ohne Angabe der letzte. Heißen ein Tag und ein Branch gleich, gilt der
    Tag."""
    for name in ("HEAD",) if angabe is None else (f"refs/tags/{angabe}", angabe):
        lauf = git(["rev-parse", "--verify", "--quiet", f"{name}^{{commit}}"])
        if lauf.returncode == 0:
            return lauf.stdout.strip()
    if git(["rev-parse", "--git-dir"]).returncode != 0:
        raise VergleichFehler("Hier gibt es kein Git-Repository; ohne Git ist nur vergleich --vorschlag NAME möglich")
    if angabe is None:
        raise VergleichFehler("Das Repository hat noch keinen Commit, mit dem sich der Arbeitsstand vergleichen ließe")
    grund = pruefe_klon(git)
    raise VergleichFehler(f"Den Stand {angabe} gibt es im Repository nicht" + (f". {grund}" if grund else ""))


def _pruefe_ort(git: stand.GitLauf) -> None:
    """Git kennt nur Pfade ab der Wurzel des Repositorys; in einem Unterordner käme der falsche Stand heraus."""
    ordner = git(["rev-parse", "--show-prefix"]).stdout.strip()
    if ordner:
        raise VergleichFehler(
            f"Das Projekt liegt im Unterordner {ordner} des Repositorys. Stände vergleichen geht nur, wenn "
            f"{staende.KONFIGDATEI} im obersten Ordner des Repositorys liegt"
        )


# [impl->req~VGL-0001~1]
def lies_commit(git: stand.GitLauf, wurzel: Path, angabe: str | None = None) -> Seite:
    """Der Stand eines Tags, Branchs oder Commits, ohne Angabe der letzte Commit."""
    commit = bestimme_commit(git, angabe)
    kurz = git(["rev-parse", "--short=12", commit]).stdout.strip()
    ist_commit = angabe is not None and commit.startswith(angabe.lower())
    anforderungen = staende.lies_stand(git, commit)
    return Seite(
        name=LETZTER_COMMIT if angabe is None else f"Commit {kurz}" if ist_commit else angabe,
        commit=kurz,
        zeitpunkt=git(["show", "-s", "--format=%cI", commit]).stdout.strip(),
        anforderungen=tuple(anforderungen),
        glossar=glossar.glossar_im_stand(git, commit),
        bilder=stand.lies_objekte_roh(wurzel, (k for a in anforderungen for k in a.bildkennungen if k)),
    )


# [impl->req~VGL-0001~1]
# [impl->req~VGL-0003~1]
def lies_arbeitsstand(
    git: stand.GitLauf, wurzel: Path, konfig: pruefung.Konfiguration, jetzt: dt.datetime | None = None,
    melde: Callable[[str], None] = lambda _: None,
) -> Seite:
    """Die Dateien, wie sie gerade daliegen, auch neue und nicht eingecheckte."""
    spezifikationen = wurzel / konfig.spezifikationen
    anforderungen = bilder.im_arbeitsverzeichnis(kennungen.sammle(spezifikationen), wurzel, git)
    s = stand.ermittle(git, "", jetzt)
    dateien = [konfig.spezifikationen, staende.KONFIGDATEI, *([konfig.glossar.datei] if konfig.glossar else [])]
    dateien += [ort for a in anforderungen for ort in bilder.orte(a, wurzel) if ort is not None]
    offen = git(["status", "--porcelain", "--", *(d for d in dict.fromkeys(dateien) if d)])
    geaendert = offen.returncode != 0 or bool(offen.stdout.strip())
    return Seite(
        name=NICHT_EINGECHECKT if geaendert else ARBEITSSTAND,
        commit=s.commit,
        zeitpunkt=s.zeitpunkt,
        anforderungen=tuple(anforderungen),
        glossar=_lies_glossar(wurzel, konfig, melde),
        bilder=bilder.inhalte(wurzel, anforderungen, []),
        beruht_auf=geaendert,
    )


def _lies_glossar(wurzel: Path, konfig: pruefung.Konfiguration, melde: Callable[[str], None]) -> glossar.Glossar | None:
    if konfig.glossar is None or not konfig.glossar.datei:
        return None
    datei = wurzel / konfig.glossar.datei
    text = tabellen.lies_datei(datei, "Glossar")
    gelesen, befunde = (None, [text]) if isinstance(text, kennungen.Befund) else glossar.lies_text(text, datei)
    if gelesen is None:
        melde(f"Das Glossar des Arbeitsstands ist nicht lesbar, seine Begriffe fehlen im Vergleich: {befunde[0]}")
    return gelesen


# [impl->req~VGL-0002~1]
def lies_vorschlag(
    git: stand.GitLauf, wurzel: Path, konfig: pruefung.Konfiguration, name: str, bisher: Seite,
    melde: Callable[[str], None] = lambda _: None,
) -> Seite:
    """Was nach der Übernahme des Vorschlags gälte. Glossar und Commit sind die des Arbeitsstands."""
    spezifikationen = wurzel / konfig.spezifikationen
    danach = vorschlag.anforderungen_danach(spezifikationen, name, melde)
    anforderungen, inhalte = vorschlag.mit_bildern(danach, wurzel, spezifikationen, name, git)
    return Seite(
        f"nach Übernahme des Vorschlags {name}", bisher.commit, bisher.zeitpunkt, tuple(anforderungen), bisher.glossar,
        inhalte, beruht_auf=True,
    )


# ------------------------------------------------------------------------------------------------ Eine Anforderung


@dataclass(frozen=True)
class Szenariovergleich:
    titel: Teile
    schritte: tuple[tuple[Teile, Teile], ...]  # (Schlüsselwort, Text)


@dataclass(frozen=True)
class Eintrag:
    """Eine Anforderung in beiden Ständen; jedes Feld enthält beide Fassungen in einem Text."""

    alt: Anforderung | None
    neu: Anforderung | None
    kennung: Teile  # mit Revision
    titel: Teile
    merkmale: tuple[Teile, ...]  # Kundenkennung, Verbindlichkeit, Sichtbarkeit und „Teil von“, je mit Bezeichnung
    grund: Teile
    wort: Teile  # Verbindlichkeit in Worten
    aussage: Textvergleich
    nachweis: Teile
    szenarien: tuple[Szenariovergleich, ...]

    @property
    def jetzt(self) -> Anforderung:
        """Die geltende Fassung, bei einer entfallenen die letzte."""
        gilt = self.neu or self.alt
        assert gilt is not None
        return gilt

    # [impl->req~VGL-0004~1]
    @cached_property
    def art(self) -> str:
        if self.alt is None:
            return NEU
        if self.neu is None:
            return ENTFALLEN
        felder = [self.kennung, self.titel, *self.merkmale, self.grund, self.wort, self.nachweis]
        felder += [t for s in self.szenarien for t in (s.titel, *(x for schritt in s.schritte for x in schritt))]
        return UNVERAENDERT if self.aussage.gleich and all(unveraendert(t) for t in felder) else GEAENDERT

    @property
    def revisionen(self) -> str:
        """„Rev. 1 → Rev. 2“ oder „Rev. 1“."""
        alle = [r for a in (self.alt, self.neu) if a is not None for r in [_revision(a)] if r]
        return " → ".join(dict.fromkeys(alle))


def kurzname(a: Anforderung) -> str:
    return ", ".join(dict.fromkeys(kennungen.kurzname(k) for k in a.kennungen)) or OHNE_KENNUNG


def _revision(a: Anforderung) -> str:
    return f"Rev. {a.kennungen[0].rsplit('~', 1)[1]}" if len(a.kennungen) == 1 else ""


def _kennung_in_einem(alt: tuple[str, str], neu: tuple[str, str]) -> Teile:
    return verbinde([wert_in_einem(a, b) for a, b in zip(alt, neu)], " ")


def _oberanforderung(a: Anforderung | None) -> tuple[str, str]:
    werte = a.teile.teil_von if a is not None else ()
    if len(werte) != 1 or not kennungen.KENNUNG.fullmatch(werte[0]):
        return ", ".join(werte).replace("`", ""), ""
    kennung, revision = werte[0].strip("`").rsplit("~", 1)
    return kennungen.kurzname(kennung), f"Rev. {revision}"


def _mit_bezeichnung(bezeichnung: str, wert: Teile) -> Teile:
    return [(f"{bezeichnung} ", GLEICH), *wert] if bezeichnung and wert else wert


# [impl->req~VGL-0006~1]
def vergleiche_anforderung(alt: Anforderung | None, neu: Anforderung | None) -> Eintrag:
    beide = (alt, neu)
    lesbar = [fassungen.fassung(a, BILDSTELLE) if a is not None else None for a in beide]
    stufe = ["" if a is None else ", ".join(a.teile.verbindlichkeit) or a.stufe for a in beide]
    kunde = [() if a is None else a.kundenkennungen for a in beide]
    sichtbarkeit = ["" if a is None else ", ".join(a.teile.sichtbarkeit) for a in beide]
    gruende = ["" if a is None else fassungen.ohne_markdown("\n\n".join(a.teile.aenderungsgrund)) for a in beide]
    nachweis = [[] if a is None else [NACHWEISARTEN.get(n, n) for n in a.teile.needs] for a in beide]
    merkmale = (
        _mit_bezeichnung("Kunde", liste_in_einem(*kunde)),
        _mit_bezeichnung("Verbindlichkeit", wert_in_einem(*stufe)),
        wert_in_einem(*sichtbarkeit),
        _mit_bezeichnung("Teil von", _kennung_in_einem(*map(_oberanforderung, beide))),
    )
    return Eintrag(
        alt, neu,
        kennung=_kennung_in_einem(*(("", "") if a is None else (kurzname(a), _revision(a)) for a in beide)),
        titel=satz_in_einem(*("" if f is None else f.titel for f in lesbar)),
        merkmale=tuple(m for m in merkmale if m),
        grund=text_in_einem(*gruende).teile,
        wort=wert_in_einem(*(IN_WORTEN.get(s, s) for s in stufe)),
        aussage=text_in_einem(
            *("" if f is None else f.aussage for f in lesbar), BILDSTELLE,
            *(() if a is None else _bildinhalte(a) for a in beide),
        ),
        nachweis=liste_in_einem(*nachweis),
        szenarien=_szenarien(*(() if f is None else f.szenarien for f in lesbar)),
    )


def _bildinhalte(a: Anforderung) -> tuple[str, ...]:
    """Woran der Inhalt jedes Bilds zu erkennen ist; fehlt die Datei, bleibt der Pfad."""
    gelesen = a.bildkennungen or ("",) * len(a.teile.bilder)
    return tuple(k or f"fehlt: {b.pfad}" for b, k in zip(a.teile.bilder, gelesen))


Szenario = tuple[str, fassungen.Schritte]


# [impl->req~VGL-0004~1]
# [impl->req~VGL-0005~1]
def _szenarien(alt: tuple[Szenario, ...], neu: tuple[Szenario, ...]) -> tuple[Szenariovergleich, ...]:
    """Szenarien gehören über ihren Titel zusammen, sonst über den Inhalt. Ein Schritt gilt auch dann als verschoben, wenn
    er in einem anderen Szenario derselben Anforderung wieder auftaucht."""

    def schritte(s: Szenario) -> tuple[Hashable, ...]:
        return tuple((wort, schluessel(text)) for wort, text in s[1])

    def inhalt(s: Szenario) -> str:
        return " ".join([s[0], *(text for _, text in s[1])])

    def passt(_: int, i: int, j: int) -> float:
        # Der gleiche Titel wiegt mehr als jeder ähnliche Inhalt.
        return 2.0 if schluessel(alt[i][0]) == schluessel(neu[j][0]) else wert_der_saetze(inhalt(alt[i]), inhalt(neu[j]))

    ganze = [[(schluessel(s[0]), schritte(s)) for s in x] for x in (alt, neu)]
    zuege = ordne([(ganze[0], ganze[1])], passt)[0]
    anders = [z for z in zuege if z.art in (GEAENDERT, ENTFERNT, NEUER_TEXT)]
    paare = [(alt[z.alt][1] if z.alt is not None else (), neu[z.neu][1] if z.neu is not None else ()) for z in anders]

    def schritt_passt(nummer: int, i: int, j: int) -> float:
        return wert_der_saetze(paare[nummer][0][i][1], paare[nummer][1][j][1])

    folgen = [(schritte(("", x)), schritte(("", y))) for x, y in paare]
    innen = iter(zip(paare, ordne(folgen, schritt_passt)))
    ergebnis = []
    for z in zuege:
        titel_alt, titel_neu = (alt[z.alt][0] if z.alt is not None else ""), (neu[z.neu][0] if z.neu is not None else "")
        if z in anders:
            (x, y), schrittzuege = next(innen)
            ergebnis.append(Szenariovergleich(satz_in_einem(titel_alt, titel_neu), _schritte(x, y, schrittzuege)))
            continue
        titel, text = neu[z.neu] if z.neu is not None else alt[z.alt]
        ergebnis.append(Szenariovergleich(_ganz(titel, z.art), tuple(([(w, z.art)] if w else [], [(t, z.art)]) for w, t in text)))
    return tuple(ergebnis)


def _ganz(text: str, art: str) -> Teile:
    """Ein Text mit einer einzigen Markierung; bei Verschobenem steht der Hinweis dahinter."""
    hinweis = {ENTFERNT_BLASS: WAR_HIER, NEU_BLASS: STEHT_HIER}.get(art)
    return [(text, art), *([(" ", GLEICH), (hinweis, HINWEIS)] if hinweis else [])]


def _schritte(alt: fassungen.Schritte, neu: fassungen.Schritte, zuege: Iterable[Zug]) -> tuple[tuple[Teile, Teile], ...]:
    ergebnis = []
    for z in zuege:
        if z.alt is not None and z.neu is not None:
            (wort_alt, text_alt), (wort_neu, text_neu) = alt[z.alt], neu[z.neu]
            ergebnis.append((wert_in_einem(wort_alt, wort_neu), text_in_einem(text_alt, text_neu).teile))
        else:
            wort, text = alt[z.alt] if z.alt is not None else neu[z.neu]
            ergebnis.append(([(wort, z.art)] if wort else [], _ganz(text, z.art)))
    return tuple(ergebnis)


# ------------------------------------------------------------------------------------------------ Zuordnung


# [impl->req~VGL-0006~1]
def _schluessel(anforderungen: Iterable[Anforderung], umstellungen: dict[str, str]) -> list[Hashable]:
    """Woran jede Anforderung im anderen Stand wiederzuerkennen ist: an ihrer Kennung, nach einer Umstellung an der neuen,
    ohne eindeutige Kennung an der Überschrift. Doppelte gehören der Reihe nach zusammen."""
    alle = list(anforderungen)
    eigene = {kennungen.ohne_revision(a.kennungen[0]) for a in alle if len(a.kennungen) == 1}
    gezaehlt: Counter[Hashable] = Counter()
    ergebnis: list[Hashable] = []
    for a in alle:
        if len(a.kennungen) == 1:
            kennung = kennungen.ohne_revision(a.kennungen[0])
            gesehen = {kennung}
            while umstellungen.get(kennung, kennung) not in gesehen | eigene:
                kennung = umstellungen[kennung]
                gesehen.add(kennung)
            name: Hashable = kennung
        else:
            name = ("Überschrift", schluessel(a.titel))
        gezaehlt[name] += 1
        ergebnis.append((name, gezaehlt[name]))
    return ergebnis


def ordne_zu(
    alt: tuple[Anforderung, ...], neu: tuple[Anforderung, ...], umstellungen: dict[str, str]
) -> list[tuple[Anforderung | None, Anforderung | None]]:
    """(bisherige, neue) in der Reihenfolge des neuen Stands. Eine entfallene steht hinter der, der sie bisher folgte, und
    damit vor einer neuen an gleicher Stelle."""
    ort = {x: i for i, x in enumerate(_schluessel(alt, umstellungen))}
    partner = {j: ort[x] for j, x in enumerate(_schluessel(neu, umstellungen)) if x in ort}
    # Hat eine Anforderung nur in einem der Stände eine eindeutige Kennung, hilft die Überschrift.
    vergeben = set(partner.values())
    frei = {schluessel(alt[i].titel): i for i in reversed(range(len(alt))) if i not in vergeben}
    for j, a in enumerate(neu):
        i = frei.get(schluessel(a.titel))
        if j not in partner and i is not None and not len(alt[i].kennungen) == len(a.kennungen) == 1:
            partner[j] = frei.pop(schluessel(a.titel))
    reihe: list[tuple[int | None, int | None]] = [(partner.get(j), j) for j in range(len(neu))]
    dateien = [a.datei.parts[-2:] for a in alt]
    vorhanden = set(partner.values())

    def ort_von(i: int) -> int:
        return next(n for n, (x, _) in enumerate(reihe) if x == i)

    for i in (i for i in range(len(alt)) if i not in vorhanden):
        danach = None
        if not i or dateien[i - 1] != dateien[i]:  # die erste ihrer Datei: vor die nächste, die es dort noch gibt
            danach = next((x for x in range(i + 1, len(alt)) if x in vorhanden and dateien[x] == dateien[i]), None)
        if danach is None:
            stelle = ort_von(i - 1) + 1 if i else 0
        else:
            stelle = ort_von(danach)
            while stelle and reihe[stelle - 1][0] is None and neu[reihe[stelle - 1][1]].datei.parts[-2:] == dateien[i]:
                stelle -= 1
        reihe.insert(stelle, (i, None))
        vorhanden.add(i)
    return [(alt[i] if i is not None else None, neu[j] if j is not None else None) for i, j in reihe]


# ------------------------------------------------------------------------------------------------ Begriffe


@dataclass(frozen=True)
class Begriffsvergleich:
    art: str
    name: str
    begriff: Teile
    bedeutung: Teile
    kundenwort: Teile


# [impl->req~VGL-0007~1]
def vergleiche_begriffe(alt: glossar.Glossar | None, neu: glossar.Glossar | None) -> tuple[Begriffsvergleich, ...]:
    """Jeder Begriff beider Stände, alphabetisch."""
    seiten: list[dict[Hashable, glossar.Begriff]] = []
    for g in (alt, neu):
        gezaehlt: Counter[str] = Counter()
        seite: dict[Hashable, glossar.Begriff] = {}
        for b in g.begriffe if g is not None else ():
            gezaehlt[b.schluessel] += 1
            seite[(b.schluessel, gezaehlt[b.schluessel])] = b
        seiten.append(seite)
    davor, danach = seiten
    ergebnis = []
    for k in sorted(davor.keys() | danach.keys(), key=lambda k: (glossar.ordnung((danach.get(k) or davor[k]).begriff), k[1])):
        a, b = davor.get(k), danach.get(k)
        begriff = satz_in_einem(a.begriff if a else "", b.begriff if b else "")
        bedeutung = text_in_einem(a.bedeutung if a else "", b.bedeutung if b else "").teile
        kundenwort = satz_in_einem(a.kundenwort if a else "", b.kundenwort if b else "")
        gleich = all(unveraendert(t) for t in (begriff, bedeutung, kundenwort))
        art = NEU if a is None else ENTFALLEN if b is None else UNVERAENDERT if gleich else GEAENDERT
        ergebnis.append(Begriffsvergleich(art, (b or a).begriff, begriff, bedeutung, kundenwort))
    return tuple(ergebnis)


# ------------------------------------------------------------------------------------------------ Das Ganze


@dataclass(frozen=True)
class Vergleich:
    von: Seite
    bis: Seite
    eintraege: tuple[Eintrag, ...]
    begriffe: tuple[Begriffsvergleich, ...]

    @property
    def leer(self) -> bool:
        return all(x.art == UNVERAENDERT for x in (*self.eintraege, *self.begriffe))


def anzahl(eintraege: Iterable[Eintrag | Begriffsvergleich]) -> dict[str, int]:
    gezaehlt = Counter(x.art for x in eintraege)
    return {art: gezaehlt[art] for art in ARTEN}


# [impl->req~VGL-0008~1]
def anzahl_text(eintraege: Iterable[Eintrag | Begriffsvergleich]) -> str:
    """„1 neu, 2 geändert, 0 entfallen, 12 unverändert“."""
    return ", ".join(f"{zahl} {art}" for art, zahl in anzahl(eintraege).items())


def vergleiche(von: Seite, bis: Seite, umstellungen: dict[str, str] | None = None) -> Vergleich:
    paare = ordne_zu(von.anforderungen, bis.anforderungen, umstellungen or {})
    return Vergleich(
        von, bis, tuple(vergleiche_anforderung(a, b) for a, b in paare), vergleiche_begriffe(von.glossar, bis.glossar)
    )


# [impl->req~VGL-0001~1]
# [impl->req~VGL-0002~1]
def erstelle(
    wurzel: Path, git: stand.GitLauf, von: str | None = None, bis: str | None = None, name: str | None = None,
    melde: Callable[[str], None] = lambda _: None, jetzt: dt.datetime | None = None,
) -> Vergleich:
    """Der Vergleich zweier Stände oder, mit ``name``, der gültigen Anforderungen mit einem offenen Vorschlag."""
    konfig = pruefung.lies_konfiguration(wurzel)
    if name is not None:
        gueltig = lies_arbeitsstand(git, wurzel, konfig, jetzt, melde)
        return vergleiche(gueltig, lies_vorschlag(git, wurzel, konfig, name, gueltig, melde))
    _pruefe_ort(git)
    seite_von = lies_commit(git, wurzel, von)
    seite_bis = lies_commit(git, wurzel, bis) if bis is not None else lies_arbeitsstand(git, wurzel, konfig, jetzt, melde)
    for seite in (seite_von, seite_bis):
        if not seite.anforderungen:
            melde(f"{seite.name} enthält keine Anforderungen")
    return vergleiche(seite_von, seite_bis, historie.lies_umstellungen(wurzel, konfig.historie))
