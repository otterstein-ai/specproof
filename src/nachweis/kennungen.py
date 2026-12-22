"""Liest die Anforderungen aus OpenSpec-Spezifikationen und prüft ihre Kennungen.

Eine Anforderung ist ein Block, der mit ``### Requirement:`` beginnt und bis zur
nächsten Überschrift der Ebene 2 oder 3 reicht. Jede Anforderung trägt genau eine
OpenFastTrace-Kennung in Backticks (``req~kurzname~1``) und eine ``Needs:``-Zeile.
Inhalt in Codeblöcken zählt nicht.

Feldzeilen vor dem ersten Szenario (ab 1.1.0):
- ``Verbindlichkeit: MUST`` – genau einer der Werte aus ``STUFEN``. Ohne diese Zeile ist es die alte
  Schreibweise (``SHALL`` im Satz) mit der Stufe ``MUST``.
- ``Sichtbarkeit: intern`` – optional; ohne die Zeile ist die Anforderung für den Kunden bestimmt.
- ``Kundenkennung: LH-017, Kap. 4.2.1`` – optional, auch mehrfach: Kennungen aus dem Kundendokument (ab 1.6.0).
- ``Teil von: `req~kurzname~1` `` – optional: die Oberanforderung einer Teilanforderung (ab 1.9.0).
Alle übrigen Zeilen vor dem ersten Szenario sind die Aussage.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

KENNUNG = re.compile(r"`([a-z][a-z0-9]*)~([A-Za-z0-9][A-Za-z0-9_.-]*)~(\d+)`")
KENNUNG_OHNE_BACKTICKS = re.compile(r"[a-z][a-z0-9]*~[A-Za-z0-9][A-Za-z0-9_.-]*~\d+")
NEEDS = re.compile(r"^Needs:\s*\S")
ANFORDERUNG = re.compile(r"^### Requirement:\s*(.*\S)")
NAECHSTE_UEBERSCHRIFT = re.compile(r"^#{2,3} ")
ZAUN = re.compile(r"^\s*(```|~~~)")

STUFEN = ("MUST", "MUST NOT", "SHOULD", "SHOULD NOT", "MAY")
ALTE_STUFE = "MUST"
SOLL_STUFEN = ("SHOULD", "SHOULD NOT")
DARF_STUFE = "MAY"
INTERN = "intern"
FELD_VERBINDLICHKEIT = re.compile(r"^Verbindlichkeit:(.*)$")
FELD_SICHTBARKEIT = re.compile(r"^Sichtbarkeit:(.*)$")
FELD_KUNDENKENNUNG = re.compile(r"^Kundenkennung:(.*)$")
FELD_TEIL_VON = re.compile(r"^Teil von:(.*)$")
FELD_COVERS = re.compile(r"^Covers:")
FELD_NEEDS = re.compile(r"^Needs:(.*)$")
NEEDS_TEILE = "req"  # Nachweisart einer Oberanforderung: belegt durch ihre Teilanforderungen
SCHLUESSELWORT = re.compile(r"\b(MUST|SHALL|SHOULD|MAY|REQUIRED|RECOMMENDED|OPTIONAL)\b")
CODE_SPANNE = re.compile(r"`[^`]*`")
SZENARIO = re.compile(r"^####\s+(?:Scenario:\s*)?(.*\S)")
SCHRITT = re.compile(r"^[-*]\s+(?:\*\*|__)?(GIVEN|WHEN|THEN|AND)(?:\*\*|__)?:?(?:\*\*|__)?\s*(.*)$", re.IGNORECASE)


def _wert(roh: str) -> str:
    """Wert einer Feldzeile ohne überzähligen Leerraum: ``MUST  NOT`` → ``MUST NOT``."""
    return " ".join(roh.split())


@dataclass(frozen=True)
class Szenario:
    titel: str
    schritte: tuple[tuple[str, str], ...]  # (Schlüsselwort in Großbuchstaben oder leer, Text)


@dataclass(frozen=True)
class Teile:
    """Eine Anforderung, zerlegt in Feldzeilen, Aussage und Szenarien."""

    verbindlichkeit: tuple[str, ...]  # Werte aller Zeilen ``Verbindlichkeit:``
    sichtbarkeit: tuple[str, ...]  # Werte aller Zeilen ``Sichtbarkeit:``
    kundenkennung: tuple[str, ...]  # jede Kennung aller Zeilen ``Kundenkennung:``, leere eingeschlossen
    teil_von: tuple[str, ...]  # Werte aller Zeilen ``Teil von:``
    needs: tuple[str, ...]
    aussage: str
    pruefbar: str  # Aussage ohne Codeblöcke und ohne Text in Backticks: hier darf kein Schlüsselwort stehen
    szenarien: tuple[Szenario, ...]


# [impl->req~KET-0007~1]
# [impl->req~KET-0008~1]
# [impl->req~KUN-0001~1]
# [impl->req~TEI-0001~1]
def zerlege(text: str) -> Teile:
    verbindlichkeit: list[str] = []
    sichtbarkeit: list[str] = []
    kundenkennung: list[str] = []
    teil_von: list[str] = []
    needs: list[str] = []
    aussage: list[str] = []
    pruefbar: list[str] = []
    szenarien: list[tuple[str, list[tuple[str, str]]]] = []
    im_codeblock = False
    for zeile in text.splitlines():
        zaun = bool(ZAUN.match(zeile))
        if zaun or im_codeblock:
            if zaun:
                im_codeblock = not im_codeblock
            if szenarien:
                szenarien[-1][1].append(("", zeile))
            else:
                aussage.append(zeile)
            continue
        treffer = SZENARIO.match(zeile)
        if treffer:
            szenarien.append((treffer.group(1), []))
            continue
        if szenarien:
            if zeile.strip():
                schritt = SCHRITT.match(zeile.strip())
                if schritt:
                    szenarien[-1][1].append((schritt.group(1).upper(), schritt.group(2).strip()))
                else:
                    szenarien[-1][1].append(("", zeile.strip()))
            continue
        bereinigt = zeile.strip()
        for muster, ziel in (
            (FELD_VERBINDLICHKEIT, verbindlichkeit), (FELD_SICHTBARKEIT, sichtbarkeit), (FELD_TEIL_VON, teil_von)
        ):
            feld = muster.match(bereinigt)
            if feld:
                ziel.append(_wert(feld.group(1)))
                break
        else:
            feld = FELD_KUNDENKENNUNG.match(bereinigt)
            if feld:
                # Kommas trennen; eine leere Kennung bleibt stehen, damit die Prüfung sie melden kann.
                kundenkennung += [_wert(k) for k in feld.group(1).split(",")]
                continue
            feld = FELD_NEEDS.match(bereinigt)
            if feld:
                needs += [n.strip() for n in feld.group(1).split(",") if n.strip()]
            else:
                aussage.append(zeile.rstrip())
                pruefbar.append(CODE_SPANNE.sub("", zeile))
    return Teile(
        verbindlichkeit=tuple(verbindlichkeit),
        sichtbarkeit=tuple(sichtbarkeit),
        kundenkennung=tuple(kundenkennung),
        teil_von=tuple(teil_von),
        needs=tuple(needs),
        aussage=re.sub(r"\n{3,}", "\n\n", "\n".join(aussage).strip("\n")),
        pruefbar="\n".join(pruefbar),
        szenarien=tuple(Szenario(titel, tuple(schritte)) for titel, schritte in szenarien),
    )


@dataclass(frozen=True)
class Anforderung:
    datei: Path
    zeile: int
    titel: str
    kennungen: tuple[str, ...]
    hat_needs: bool
    text: str = ""  # Block ohne Überschrift und ohne Kennungszeile: Text, Needs, Szenarien
    zeilen_teil_von: tuple[int, ...] = ()  # Zeilennummern der Zeilen ``Teil von:``
    zeilen_covers: tuple[int, ...] = ()  # Zeilennummern von Zeilen ``Covers:``, die hier nicht hingehören

    @property
    def faehigkeit(self) -> str:
        """Name der Fähigkeit (Ordner der spec.md)."""
        return self.datei.parent.name

    @property
    def teile(self) -> Teile:
        return zerlege(self.text)

    @property
    def stufe(self) -> str:
        """Verbindlichkeit; ohne (gültige) Zeile ``MUST`` – das meldet die Prüfung gesondert."""
        werte = self.teile.verbindlichkeit
        return werte[0] if len(werte) == 1 and werte[0] in STUFEN else ALTE_STUFE

    @property
    def intern(self) -> bool:
        return INTERN in self.teile.sichtbarkeit

    # [impl->req~KUN-0001~1]
    @property
    def kundenkennungen(self) -> tuple[str, ...]:
        """Die Kennungen aus dem Kundendokument in Lesereihenfolge, ohne leere und ohne Wiederholung."""
        return tuple(dict.fromkeys(k for k in self.teile.kundenkennung if k))

    # [impl->req~TEI-0001~1]
    @property
    def teil_von(self) -> str | None:
        """Die Oberanforderung mit Revision, ``req~FNC-0010~1``; None ohne (gültige) Zeile ``Teil von:``."""
        werte = self.teile.teil_von
        return werte[0].strip("`") if len(werte) == 1 and KENNUNG.fullmatch(werte[0]) else None

    @property
    def bezeichnung(self) -> str:
        """„Anforderung „Hellgrau“ (FNC-0011)“ für Befunde."""
        return f"Anforderung „{self.titel}“" + (f" ({kurzname(self.kennungen[0])})" if len(self.kennungen) == 1 else "")


@dataclass(frozen=True)
class Befund:
    datei: Path
    zeile: int
    text: str

    def __str__(self) -> str:
        return f"{self.datei.as_posix()}:{self.zeile}: {self.text}"


def anzahl_text(anzahl: int) -> str:
    """„1 Anforderung“ bzw. „n Anforderungen“ für Dokumente und Ausgaben."""
    return f"{anzahl} Anforderung" if anzahl == 1 else f"{anzahl} Anforderungen"


def ohne_revision(kennung: str) -> str:
    """``req~name~3`` -> ``req~name``."""
    return kennung.rsplit("~", 1)[0]


def kurzname(kennung: str) -> str:
    """``req~SEC-0001~1`` oder ``req~SEC-0001`` → ``SEC-0001``."""
    teile = kennung.split("~")
    return teile[1] if len(teile) > 1 else kennung


# [impl->req~TEI-0001~1]
def lies_anforderungen(text: str, datei: Path) -> list[Anforderung]:
    ergebnis: list[Anforderung] = []
    aktuell: dict | None = None
    im_codeblock = False

    def abschliessen() -> None:
        if aktuell is not None:
            ergebnis.append(
                Anforderung(
                    datei=datei,
                    zeile=aktuell["zeile"],
                    titel=aktuell["titel"],
                    kennungen=tuple(aktuell["kennungen"]),
                    hat_needs=aktuell["needs"],
                    text=re.sub(r"\n{3,}", "\n\n", "\n".join(aktuell["zeilen"]).strip("\n")),
                    zeilen_teil_von=tuple(aktuell["teil_von"]),
                    zeilen_covers=tuple(aktuell["covers"]),
                )
            )

    for nummer, zeile in enumerate(text.splitlines(), start=1):
        if ZAUN.match(zeile) or im_codeblock:
            if ZAUN.match(zeile):
                im_codeblock = not im_codeblock
            if aktuell is not None:
                aktuell["zeilen"].append(zeile)
            continue
        treffer = ANFORDERUNG.match(zeile)
        if treffer:
            abschliessen()
            aktuell = {
                "zeile": nummer, "titel": treffer.group(1), "kennungen": [], "needs": False, "zeilen": [],
                "teil_von": [], "covers": [], "szenario": False,
            }
            continue
        if NAECHSTE_UEBERSCHRIFT.match(zeile):
            abschliessen()
            aktuell = None
            continue
        if aktuell is None:
            continue
        aktuell["szenario"] = aktuell["szenario"] or bool(SZENARIO.match(zeile))
        # Eine Kennung in diesen Zeilen ist die einer anderen Anforderung, nicht die eigene.
        verweis = "covers" if FELD_COVERS.match(zeile.strip()) else ""
        if FELD_TEIL_VON.match(zeile.strip()) and not aktuell["szenario"]:
            verweis = "teil_von"
        if verweis:
            aktuell[verweis].append(nummer)
            aktuell["zeilen"].append(zeile.rstrip())
            continue
        gefunden = KENNUNG.findall(zeile)
        for typ, name, revision in gefunden:
            aktuell["kennungen"].append(f"{typ}~{name}~{revision}")
        if not gefunden:
            aktuell["zeilen"].append(zeile.rstrip())
        if NEEDS.match(zeile.strip()):
            aktuell["needs"] = True
    abschliessen()
    return ergebnis


def sammle(spezifikationen: Path) -> list[Anforderung]:
    """Alle Anforderungen aus ``<spezifikationen>/**/spec.md``, sortiert nach Datei."""
    anforderungen: list[Anforderung] = []
    for datei in sorted(spezifikationen.rglob("spec.md")):
        anforderungen += lies_anforderungen(datei.read_text(encoding="utf-8"), datei)
    return anforderungen


# [impl->req~KET-0007~1]
# [impl->req~KET-0008~1]
def pruefe_felder(a: Anforderung) -> list[Befund]:
    t = a.teile
    befunde: list[Befund] = []

    def melde(text: str) -> None:
        befunde.append(Befund(a.datei, a.zeile, f"Anforderung „{a.titel}“: {text}"))

    if len(t.verbindlichkeit) > 1:
        melde(f"mehrere Zeilen Verbindlichkeit ({', '.join(t.verbindlichkeit)}); erlaubt ist genau eine")
    for wert in t.verbindlichkeit:
        if wert not in STUFEN:
            melde(f"Verbindlichkeit „{wert}“ ist unbekannt; erlaubt sind {', '.join(STUFEN)}")
    if t.verbindlichkeit:
        for wort in sorted(set(SCHLUESSELWORT.findall(t.pruefbar))):
            melde(
                f"die Aussage enthält das Schlüsselwort {wort}; es gehört nur in die Zeile Verbindlichkeit "
                "(als Wort im Text in Backticks setzen)"
            )
    if len(t.sichtbarkeit) > 1:
        melde(f"mehrere Zeilen Sichtbarkeit ({', '.join(t.sichtbarkeit)}); erlaubt ist höchstens eine")
    for wert in t.sichtbarkeit:
        if wert != INTERN:
            melde(f"Sichtbarkeit „{wert}“ ist unbekannt; erlaubt ist nur „{INTERN}“")
    befunde += pruefe_kundenkennung(a)
    return befunde


# [impl->req~KUN-0001~1]
def pruefe_kundenkennung(a: Anforderung) -> list[Befund]:
    """Leere und doppelt genannte Kundenkennungen; eine Kundenkennung an einer internen Anforderung."""
    t = a.teile
    if not t.kundenkennung:
        return []
    name = a.bezeichnung
    befunde: list[Befund] = []
    if "" in t.kundenkennung:
        befunde.append(Befund(a.datei, a.zeile, f"{name}: leere Kundenkennung in der Zeile Kundenkennung"))
    gesehen: set[str] = set()
    for k in t.kundenkennung:
        if k and k in gesehen:
            befunde.append(Befund(a.datei, a.zeile, f"{name}: Kundenkennung {k} ist mehrfach genannt"))
        gesehen.add(k)
    if INTERN in t.sichtbarkeit:
        befunde.append(Befund(
            a.datei, a.zeile,
            f"{name}: Kundenkennung und „Sichtbarkeit: {INTERN}“ schließen sich aus – eine Anforderung mit Bezug "
            "zum Kundendokument gehört in jeden Auszug für den Kunden",
        ))
    return befunde


TEIL_VON_BEISPIEL = "Teil von: `req~FNC-0010~1`"


# [impl->req~TEI-0002~1]
def _pruefe_zeilen(a: Anforderung) -> list[Befund]:
    """Die Zeilen ``Teil von:`` und ``Covers:`` für sich, ohne Blick auf andere Anforderungen."""
    befunde = [
        Befund(a.datei, zeile, f"{a.bezeichnung}: die Zeile „Covers:“ gehört nicht in eine Anforderung; eine "
               f"Teilanforderung nennt ihre Oberanforderung so: {TEIL_VON_BEISPIEL}")
        for zeile in a.zeilen_covers
    ]
    werte = a.teile.teil_von
    zeilen = a.zeilen_teil_von or (a.zeile,) * len(werte)
    if len(werte) > 1:
        befunde.append(Befund(a.datei, zeilen[1], f"{a.bezeichnung}: mehrere Zeilen „Teil von:“; erlaubt ist höchstens eine"))
    for wert, zeile in zip(werte, zeilen):
        if KENNUNG.fullmatch(wert):
            continue
        if KENNUNG_OHNE_BACKTICKS.fullmatch(wert):
            grund = f"in der Zeile „Teil von:“ steht die Kennung ohne Backticks; richtig ist: Teil von: `{wert}`"
        else:
            grund = (
                f"die Zeile „Teil von:“ nennt nicht genau eine Kennung mit Revision in Backticks („{wert}“); richtig "
                f"ist etwa: {TEIL_VON_BEISPIEL}"
            )
        befunde.append(Befund(a.datei, zeile, f"{a.bezeichnung}: {grund}"))
    return befunde


def _kreise(ober: dict[str, str]) -> list[list[str]]:
    """Jeder Kreis einmal, als Kennungen in der Folge „ist Teil von“."""
    kreise: list[list[str]] = []
    fertig: set[str] = set()
    for beginn in ober:
        pfad: list[str] = []
        k = beginn
        while k in ober and k not in fertig and k not in pfad:
            pfad.append(k)
            k = ober[k]
        if k in pfad:
            kreise.append(pfad[pfad.index(k):])
        fertig.update(pfad)
    return kreise


# [impl->req~TEI-0002~1]
# [impl->req~TEI-0003~1]
# [impl->req~TEI-0004~1]
def pruefe_zerlegung(anforderungen: list[Anforderung]) -> list[Befund]:
    """Teilanforderungen und ihre Oberanforderungen: Schreibweise, Bezug, Revision, Kreis und Nachweisart ``req``."""
    befunde: list[Befund] = []
    verzeichnis: dict[str, tuple[str, Anforderung]] = {}
    for a in anforderungen:
        for k in a.kennungen:
            verzeichnis.setdefault(ohne_revision(k), (k, a))
    ober: dict[str, str] = {}
    teile: dict[str, list[str]] = defaultdict(list)
    for a in anforderungen:
        befunde += _pruefe_zeilen(a)
        eigene = a.kennungen[0] if len(a.kennungen) == 1 else ""
        # Auch aus einer fehlerhaften Zeile: Ihr Fehler ist gemeldet, die Oberanforderung ist deshalb nicht ohne Teile.
        for wert in a.teile.teil_von:
            for k in KENNUNG_OHNE_BACKTICKS.findall(wert):
                teile[ohne_revision(k)].append(kurzname(eigene) if eigene else f"„{a.titel}“")
        if a.teil_von is None:
            continue
        zeile = a.zeilen_teil_von[0] if a.zeilen_teil_von else a.zeile
        genannt = ohne_revision(a.teil_von)
        if genannt not in verzeichnis:
            befunde.append(Befund(
                a.datei, zeile, f"{a.bezeichnung}: die Oberanforderung {kurzname(genannt)} aus der Zeile „Teil von:“ gibt es nicht"
            ))
            continue
        kennung, b = verzeichnis[genannt]
        if eigene:
            ober[ohne_revision(eigene)] = genannt
        if b.datei != a.datei:
            befunde.append(Befund(
                a.datei, zeile,
                f"{a.bezeichnung}: die Oberanforderung {kurzname(genannt)} steht in einer anderen Spezifikation "
                f"({b.datei.as_posix()}); Teil und Oberanforderung gehören in dieselbe spec.md",
            ))
        if a.intern != b.intern:
            befunde.append(Befund(
                a.datei, zeile,
                f"{a.bezeichnung}: andere Sichtbarkeit als die Oberanforderung {kurzname(genannt)} – beide sind intern "
                "oder beide für den Kunden bestimmt",
            ))
        alt, neu = a.teil_von.rsplit("~", 1)[1], kennung.rsplit("~", 1)[1]
        if alt != neu:
            befunde.append(Befund(
                a.datei, zeile,
                f"{a.bezeichnung}: die Zeile „Teil von:“ nennt {kurzname(genannt)} in Revision {alt}, gültig ist Revision "
                f"{neu} – prüfen, ob der Teil noch passt, dann den Verweis anpassen",
            ))
    for kreis in _kreise(ober):
        _, a = verzeichnis[kreis[0]]
        kette = ", ".join(f"{kurzname(k)} ist Teil von {kurzname(ober[k])}" for k in kreis)
        befunde.append(Befund(a.datei, a.zeilen_teil_von[0] if a.zeilen_teil_von else a.zeile, f"Kreis in der Zerlegung: {kette}"))
    for a in anforderungen:
        eigene_teile = [t for k in a.kennungen for t in teile.get(ohne_revision(k), [])]
        verlangt = NEEDS_TEILE in a.teile.needs
        if eigene_teile and a.hat_needs and not verlangt:
            befunde.append(Befund(
                a.datei, a.zeile,
                f"{a.bezeichnung} hat Teilanforderungen ({', '.join(eigene_teile)}), aber ihre Needs-Zeile nennt "
                f"„{NEEDS_TEILE}“ nicht",
            ))
        if verlangt and not eigene_teile:
            befunde.append(Befund(
                a.datei, a.zeile,
                f"{a.bezeichnung} verlangt mit „{NEEDS_TEILE}“ in der Needs-Zeile Teilanforderungen, aber keine Anforderung ist "
                "Teil von ihr",
            ))
    return befunde


# [impl->req~KET-0001~1]
# [impl->req~KET-0002~1]
# [impl->req~KET-0003~1]
def pruefe(anforderungen: list[Anforderung]) -> list[Befund]:
    befunde: list[Befund] = []
    fundorte: dict[str, list[Anforderung]] = defaultdict(list)

    for a in anforderungen:
        befunde += pruefe_felder(a)
        if not a.kennungen:
            befunde.append(Befund(a.datei, a.zeile, f"Anforderung „{a.titel}“ hat keine OpenFastTrace-Kennung"))
        elif len(a.kennungen) > 1:
            befunde.append(
                Befund(a.datei, a.zeile, f"Anforderung „{a.titel}“ hat mehrere Kennungen: {', '.join(a.kennungen)}")
            )
        if not a.hat_needs:
            befunde.append(Befund(a.datei, a.zeile, f"Anforderung „{a.titel}“ hat keine Needs-Zeile"))
        for kennung in set(ohne_revision(k) for k in a.kennungen):
            fundorte[kennung].append(a)

    for kennung, orte in sorted(fundorte.items()):
        if len(orte) > 1:
            liste = ", ".join(f"{o.datei.as_posix()}:{o.zeile}" for o in orte)
            befunde.append(Befund(orte[0].datei, orte[0].zeile, f"Kennung {kennung} ist mehrfach vergeben: {liste}"))
    return befunde + pruefe_zerlegung(anforderungen)


def erwartete_kennungen(anforderungen: list[Anforderung]) -> set[str]:
    return {k for a in anforderungen for k in a.kennungen}
