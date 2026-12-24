"""Erzeugt die Dokumente eines Projekts: Nachweismatrix, Abnahmeprotokoll und Prüfzeugnis aus einem Lauf und das
Freigabedokument – alle als PDF (ADR 0004), dazu ``nachweismatrix.csv`` und ``pruefzeugnis.json`` für Werkzeuge.
Das Änderungsprotokoll entsteht aus Git."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable

from . import (
    __version__, aenderungen, ausgabe, bilder, dokumente, freigaben, gestaltung, glossar, historie, junit, kennungen,
    klaerungen, kuerzel, kundendokument, manuell, matrix, mutation, oft, pdf, pruefung, pruefzeugnis, staende, stand,
    vergleich, vergleichsdokument,
)


def erzeuge(
    wurzel: Path,
    oft_lauf: pruefung.OftLauf,
    git: stand.GitLauf,
    junit_dateien: list[Path] | None = None,
    baseline: str | None = None,
) -> matrix.Matrix:
    konfig = pruefung.lies_konfiguration(wurzel)
    anforderungen = kennungen.sammle(wurzel / konfig.spezifikationen)
    nachweise = manuell.lies(wurzel / konfig.nachweise)
    # Dieselben Quellen wie die Prüfung, damit Umsetzungsverweise aus weiteren Dateitypen zählen.
    with pruefung.trace_quellen(wurzel, konfig, anforderungen, nachweise) as quellen:
        elemente = pruefung.lies_elemente(oft_lauf, quellen)

    dateien = junit_dateien if junit_dateien is not None else [wurzel / j for j in konfig.junit]
    fehlend = [d for d in dateien if not d.is_file()]
    if fehlend:
        raise junit.JunitFehler(f"Testergebnis nicht gefunden: {', '.join(str(d) for d in fehlend)}")
    ergebnisse = junit.lies(dateien)

    m = matrix.erzeuge(anforderungen, elemente, ergebnisse, nachweise, stand.ermittle(git, baseline))
    if ergebnisse.uebergangen:
        m.hinweise.append(
            f"{ergebnisse.uebergangen} Testergebnis(se) aus Arbeitskopien von Mutationswerkzeugen "
            f"({', '.join(junit.ARBEITSKOPIEN)}) übergangen"
        )
    m = _mit_kundendokument(_mit_gliederung(_mit_bereich(m, konfig), anforderungen, konfig), wurzel, konfig)
    return _mit_mutation(m, wurzel, konfig, elemente)


# [impl->req~MAT-0006~8]
# [impl->req~PRZ-0001~5]
def _mit_bereich(m: matrix.Matrix, konfig: pruefung.Konfiguration) -> matrix.Matrix:
    """Bereich je Anforderung aus der Legende der Bereichskürzel; ohne Legende bleibt er leer."""
    if konfig.legende is None:
        return m
    bereiche = konfig.legende.bereiche
    m.zeilen = [replace(z, bereich=kuerzel.bereich(z.kennung, bereiche)) for z in m.zeilen]
    return m


# [impl->req~MAT-0006~8]
# [impl->req~MAT-0015~1]
def _mit_gliederung(
    m: matrix.Matrix, anforderungen: list[kennungen.Anforderung], konfig: pruefung.Konfiguration
) -> matrix.Matrix:
    """Gruppe, Platz, Gliederungsnummer und Einrückung je Zeile wie im Freigabedokument. Die Zeilen behalten ihre
    Reihenfolge; ohne Teilanforderungen bleiben Nummer und Einrückung leer."""
    _, gruppen = dokumente.gruppen(anforderungen, konfig.legende.bereiche if konfig.legende is not None else None)
    angaben: dict[str, dict] = {}
    for name, kurz, liste in gruppen:
        for x in liste:
            angaben[kennungen.ohne_revision(x.eintrag.kennungen[0])] = {
                "nummer": x.nummer, "ebene": x.ebene, "gruppe": name, "gruppe_kuerzel": kurz, "platz": len(angaben),
            }
    m.zeilen = [replace(z, **angaben.get(z.kennung, {})) for z in m.zeilen]
    return m


LISTE_FEHLERHAFT = (
    "Liste des Kundendokuments fehlerhaft – die Dokumente zeigen keine Zuordnung; die Befunde nennt "
    "python -m nachweis pruefen"
)


def lies_kundendokument(
    wurzel: Path, konfig: pruefung.Konfiguration
) -> tuple[kundendokument.Kundendokument | None, bool]:
    """(Kundendokument, fehlerhaft): ohne Abschnitt (None, False), mit fehlerhafter Liste (None, True)."""
    if konfig.kundendokument is None:
        return None, False
    dokument, befunde = kundendokument.lies(konfig.kundendokument, wurzel, wurzel / pruefung.KONFIGDATEI)
    return dokument, bool(befunde)


# [impl->req~KUN-0004~1]
# [impl->req~KUN-0006~1]
def _mit_kundendokument(m: matrix.Matrix, wurzel: Path, konfig: pruefung.Konfiguration) -> matrix.Matrix:
    """Die Zuordnung der Kennungen des Kundendokuments mit dem Ergebnis dieses Laufs; ohne Abschnitt keine."""
    dokument, fehlerhaft = lies_kundendokument(wurzel, konfig)
    if fehlerhaft:
        m.hinweise.append(LISTE_FEHLERHAFT)
    if dokument is not None:
        m.kundendokument = kundendokument.abdeckung(dokument, m.zeilen)
    return m


# [impl->req~MUT-0012~2]
# [impl->req~MUT-0013~1]
def _mit_mutation(m: matrix.Matrix, wurzel: Path, konfig: pruefung.Konfiguration, elemente: list[oft.Element]) -> matrix.Matrix:
    """Spalte Mutation aus dem Vermerk; ohne Vermerkdatei bleibt sie leer. Das Ergebnis bleibt unberührt."""
    daten = mutation.lies_vermerk(wurzel / konfig.mutation_vermerk)
    if daten is None:
        return m
    je_anforderung = mutation.stellen(elemente, wurzel)
    quellen = mutation.Quelltexte(wurzel)
    m.zeilen = [
        replace(z, mutation=mutation.matrixtext(daten, k, je_anforderung.get(k, []), quellen, konfig.mutation_vermerk))
        for z in m.zeilen
        for k in [f"{z.kennung}~{z.revision}"]
    ]
    return m


@dataclass
class Mutationslauf:
    vermerk: dict
    datei: Path
    auswertungen: list[mutation.Auswertung]
    berichte: list[mutation.Bericht] = field(default_factory=list)


# [impl->req~MUT-0001~1]
# [impl->req~MUT-0010~1]
# [impl->req~MUT-0014~1]
def mutationsvermerk(
    wurzel: Path,
    oft_lauf: pruefung.OftLauf,
    git: stand.GitLauf,
    berichte: list[Path] | None = None,
    mutmut: list[Path] | None = None,
    vermerk_datei: Path | None = None,
) -> Mutationslauf:
    """Liest alle Mutationsergebnisse, wertet sie je Anforderung aus und schreibt den Vermerk. Ein unbrauchbarer
    Bericht bricht ab, bevor etwas geschrieben ist."""
    konfig = pruefung.lies_konfiguration(wurzel)
    berichte = berichte if berichte is not None else [wurzel / b for b in konfig.mutation_berichte]
    mutmut = mutmut if mutmut is not None else [wurzel / o for o in konfig.mutation_mutmut]
    if not berichte and not mutmut:
        raise mutation.MutationFehler(
            "Keine Mutationsergebnisse angegeben: --bericht oder --mutmut, oder [mutation] in nachweis.toml"
        )
    dateien = mutation.Dateien(wurzel)
    gelesen = [mutation.lies_bericht(b, dateien) for b in berichte]
    gelesen += [mutation.lies_mutmut(o, wurzel) for o in mutmut]

    anforderungen = kennungen.sammle(wurzel / konfig.spezifikationen)
    nachweise = manuell.lies(wurzel / konfig.nachweise)
    with pruefung.trace_quellen(wurzel, konfig, anforderungen, nachweise) as quellen:
        elemente = pruefung.lies_elemente(oft_lauf, quellen)
    auswertungen = mutation.werte_aus(gelesen, mutation.stellen(elemente, wurzel), mutation.Quelltexte(wurzel))
    s = stand.ermittle(git, None)
    daten = mutation.vermerk(auswertungen, [b.werkzeug for b in gelesen], s.commit, s.zeitpunkt, __version__)
    datei = vermerk_datei or wurzel / konfig.mutation_vermerk
    mutation.schreibe_vermerk(daten, datei)
    return Mutationslauf(daten, datei, auswertungen, gelesen)


MATRIX_PDF, MATRIX_CSV, ABNAHMEPROTOKOLL = "nachweismatrix.pdf", "nachweismatrix.csv", "abnahmeprotokoll.pdf"


# [impl->req~MAT-0006~8]
def schreibe(
    m: matrix.Matrix,
    ordner: Path,
    konfig: pruefung.Konfiguration,
    vorbehalte: list[str],
    form: gestaltung.Gestaltung = gestaltung.Gestaltung(),
) -> tuple[Path, Path]:
    """Die Nachweismatrix als PDF und CSV mit denselben Zeilen in derselben Reihenfolge."""
    pdf_datei, csv_datei = ordner / MATRIX_PDF, ordner / MATRIX_CSV
    ausgabe.schreibe_pdf(m, pdf_datei, konfig.titel, konfig.projekt, vorbehalte, form)
    ausgabe.schreibe_csv(m, csv_datei)
    return pdf_datei, csv_datei


def gestaltung_der_dokumente(
    wurzel: Path, konfig: pruefung.Konfiguration, melde: Callable[[str], None]
) -> gestaltung.Gestaltung:
    """Die Gestaltung aus ``nachweis.toml``; eine fehlerhafte Angabe fällt weg, und ``melde`` bekommt den Grund."""
    form, fehler = gestaltung.anwenden(konfig.gestaltung, wurzel)
    for grund in fehler:
        melde(grund)
    return form


# [impl->req~MAT-0005~3]
# [impl->req~ABN-0012~1]
def matrix_dokumente(
    wurzel: Path,
    oft_lauf: pruefung.OftLauf,
    git: stand.GitLauf,
    ordner: Path,
    junit_dateien: list[Path] | None = None,
    baseline: str | None = None,
    melde: Callable[[str], None] = lambda _: None,
) -> tuple[matrix.Matrix, list[str], tuple[Path, Path]]:
    """Nur die Nachweismatrix, als PDF und CSV; Vorbehalte wie bei der Abnahme."""
    konfig = pruefung.lies_konfiguration(wurzel)
    m = erzeuge(wurzel, oft_lauf, git, junit_dateien, baseline)
    gruende = vorbehalte(m.stand, gueltige_baselines(wurzel, git))
    return m, gruende, schreibe(m, ordner, konfig, gruende, gestaltung_der_dokumente(wurzel, konfig, melde))


def gueltige_baselines(wurzel: Path, git: stand.GitLauf) -> list[freigaben.Baseline]:
    konfig = pruefung.lies_konfiguration(wurzel)
    return freigaben.gueltige(freigaben.baselines(git), freigaben.lies(wurzel / konfig.freigaben))


# [impl->req~ABN-0006~1]
# [impl->req~ABN-0007~1]
def vorbehalte(s: stand.Stand, gueltig: list[freigaben.Baseline]) -> list[str]:
    """Gründe, warum ein Abnahmeprotokoll nur Entwurf ist. Leer heißt: abnahmefähig."""
    gruende = []
    if s.entwurf:
        gruende.append(stand.entwurfsgrund(s))
    if s.baseline == stand.KEINE_BASELINE:
        gruende.append("Es gibt keine Baseline: Der Anforderungsstand ist nicht vom Auftraggeber freigegeben.")
    elif s.baseline not in {b.name for b in gueltig}:
        gruende.append(f"Die Baseline {s.baseline} hat keinen gültigen Freigabedatensatz.")
    return gruende


# [impl->req~ABN-0005~3]
# [impl->req~PRZ-0001~5]
# [impl->req~PRZ-0005~4]
# [impl->req~PRZ-0008~2]
# [impl->req~PRZ-0010~1]
# [impl->req~PRZ-0011~1]
# [impl->req~KLA-0012~1]
def abnahme(
    wurzel: Path,
    oft_lauf: pruefung.OftLauf,
    git: stand.GitLauf,
    ordner: Path,
    junit_dateien: list[Path] | None = None,
    baseline: str | None = None,
    melde: Callable[[str], None] = lambda _: None,
    melde_klaerungen: Callable[[str], None] = lambda _: None,
) -> tuple[matrix.Matrix, list[str], list[Path]]:
    """Schreibt Nachweismatrix, Abnahmeprotokoll und Prüfzeugnis aus EINEM Lauf, also mit demselben Stand.

    Die Gestaltung aus ``nachweis.toml`` ändert den Bericht nicht – bis auf ``interne = false``, das ihn zum Auszug
    macht; eine fehlerhafte Angabe fällt weg, und ``melde`` bekommt den Grund. Die offenen Punkte der Klärungsliste
    stehen nur im Abnahmeprotokoll; was dazu zu sagen ist, bekommt ``melde_klaerungen``."""
    konfig = pruefung.lies_konfiguration(wurzel)
    m = erzeuge(wurzel, oft_lauf, git, junit_dateien, baseline)
    gruende = vorbehalte(m.stand, gueltige_baselines(wurzel, git))
    form = gestaltung_der_dokumente(wurzel, konfig, melde)
    matrix_pdf, csv_datei = schreibe(m, ordner, konfig, gruende, form)
    anforderungen = kennungen.sammle(wurzel / konfig.spezifikationen)
    offen = offene_klaerungen(wurzel, konfig, anforderungen, melde_klaerungen)
    protokoll = dokumente.schreibe_abnahme(m, konfig.projekt, gruende, ordner / ABNAHMEPROTOKOLL, form, offen)
    daten = pruefzeugnis.bericht(m, konfig.projekt, gruende, __version__, anforderungen, form.interne)
    bericht_datei = pruefzeugnis.schreibe(daten, ordner / pruefzeugnis.DATEI)
    pdf_datei = pdf.schreibe(daten, ordner / pdf.DATEI, form, [z.kennung for z in m.zeilen])
    return m, gruende, [pdf_datei, bericht_datei, protokoll, matrix_pdf, csv_datei]


# [impl->req~ABN-0001~2]
# [impl->req~ABN-0003~2]
# [impl->req~PRZ-0009~2]
# [impl->req~KUN-0007~1]
# [impl->req~KLA-0008~1]
# [impl->req~GLO-0005~1]
def freigabe(
    wurzel: Path, git: stand.GitLauf, baseline: str, ordner: Path, melde: Callable[[str], None] = lambda _: None
) -> tuple[Path, stand.Stand, aenderungen.Aenderungen | None]:
    """Freigabedokument als PDF für den aktuellen Stand; mit den Änderungen gegenüber der jüngsten früheren Baseline
    mit gültigem Freigabedatensatz. Die Stände vergleicht es ohne Checkout. Hat das Glossar einen Befund, entsteht
    kein Dokument (``glossar.GlossarFehler``): Lieber keines als eines, in dem ein Begriff fehlt."""
    konfig = pruefung.lies_konfiguration(wurzel)
    anforderungen = kennungen.sammle(wurzel / konfig.spezifikationen)
    begriffe = glossar_der_freigabe(wurzel, git, baseline, konfig, anforderungen)
    anforderungen = bilder.im_arbeitsverzeichnis(anforderungen, wurzel, git)
    s = stand.ermittle(git, baseline)
    vorige = next((b for b in gueltige_baselines(wurzel, git) if b.name != baseline), None)
    aend = None
    frueher: list[kennungen.Anforderung] = []
    if vorige is not None:
        frueher = staende.lies_stand(git, vorige.name)
        aend = aenderungen.vergleiche(frueher, anforderungen, vorige.name, s.commit)
    name = "freigabe-" + baseline.replace("/", "-") + ".pdf"
    form = gestaltung_der_dokumente(wurzel, konfig, melde)
    bereiche = konfig.legende.bereiche if konfig.legende is not None else None
    dokument, _ = lies_kundendokument(wurzel, konfig)  # eine fehlerhafte Liste meldet die Kommandozeile
    abdeckung = kundendokument.abdeckung_der_freigabe(dokument, anforderungen) if dokument is not None else None
    teil, _ = klaerungen_der_freigabe(wurzel, git, baseline, konfig, anforderungen)  # Befunde meldet die Kommandozeile
    bestand = dokumente.Bilder({k: bilder.lies(x) for k, x in bilder.inhalte(wurzel, anforderungen, frueher).items()})
    for a in anforderungen:
        for abbildung in bestand.von(a):
            if abbildung.bild is None:
                melde(f"{a.bezeichnung}: {abbildung.hinweis} – den Grund nennt python -m nachweis pruefen")
    datei = dokumente.schreibe_freigabe(
        anforderungen, s, baseline, konfig.projekt, ordner / name, aend, form, bereiche, abdeckung, teil,
        bezugstitel(wurzel, konfig, anforderungen) if teil is not None or begriffe is not None else None,
        bestand, begriffe,
    )
    return datei, s, aend


# ---------------------------------------------------------------- Klärungsliste

KLAERUNGEN_FEHLERHAFT = (
    "Klärungsliste fehlerhaft – die Dokumente zeigen keine Klärungen; die Befunde nennt python -m nachweis pruefen"
)


def lies_klaerungen(
    wurzel: Path, konfig: pruefung.Konfiguration, anforderungen: list[kennungen.Anforderung]
) -> tuple[klaerungen.Liste | None, list[kennungen.Befund]]:
    """Die Klärungsliste mit allen Befunden; ohne Abschnitt [klaerungen] (None, [])."""
    if konfig.klaerungen is None:
        return None, []
    dokument, _ = lies_kundendokument(wurzel, konfig)
    return klaerungen.lies_und_pruefe(
        konfig.klaerungen, wurzel, wurzel / pruefung.KONFIGDATEI, anforderungen, pruefung.kunden_der_liste(dokument, konfig)
    )


def bezugstitel(wurzel: Path, konfig: pruefung.Konfiguration, anforderungen: list[kennungen.Anforderung]) -> dict[str, str]:
    """Titel je möglichem Bezug: Kurzname der Anforderung oder Kennung des Kundendokuments."""
    dokument, _ = lies_kundendokument(wurzel, konfig)
    titel = {e.kennung: e.titel for e in dokument.eintraege if e.titel} if dokument is not None else {}
    return titel | klaerungen.titel_der_anforderungen(anforderungen)


@dataclass
class Uebersicht:
    gruppen: list[tuple[str, list[klaerungen.Punkt]]]
    zustaende: dict[str, str]  # Nummer → „überfällig“ oder „verstrichen“
    stand: stand.Stand
    befunde: list[str] = field(default_factory=list)  # mit Befunden gibt es keine PDF
    datei: Path | None = None


def _zustaendiger(angabe: str, liste: klaerungen.Liste, beteiligte: tuple[str, ...] | None) -> str:
    """Der Name, wie er in der Liste steht; Groß- und Kleinschreibung und Leerraum egal."""
    namen = sorted({klaerungen.einfach(x.zustaendig) for x in liste.punkte if x.zustaendig} | set(beteiligte or ()))
    gesucht = klaerungen.einfach(angabe).casefold()
    treffer = next((n for n in namen if n.casefold() == gesucht), None)
    if treffer is None:
        raise klaerungen.KlaerungenFehler(
            f"„{angabe}“ ist für keinen Punkt der Klärungsliste zuständig (zuständig: {', '.join(namen) or 'niemand'})"
        )
    return treffer


# [impl->req~KLA-0006~1]
# [impl->req~KLA-0007~1]
def klaerungen_uebersicht(
    wurzel: Path,
    git: stand.GitLauf,
    ordner: Path,
    zustaendig: str = "",
    heute: dt.date | None = None,
    melde: Callable[[str], None] = lambda _: None,
) -> Uebersicht | None:
    """Die offenen Punkte je Zuständigem und ihre PDF; None ohne Abschnitt [klaerungen]. Mit Befunden in der Liste
    entsteht keine PDF – eine fehlerhafte Liste soll niemand verschicken."""
    konfig = pruefung.lies_konfiguration(wurzel)
    if konfig.klaerungen is None:
        return None
    anforderungen = kennungen.sammle(wurzel / konfig.spezifikationen)
    liste, befunde = lies_klaerungen(wurzel, konfig, anforderungen)
    s = stand.ermittle(git, None)
    if befunde or liste is None:
        return Uebersicht([], {}, s, [str(b) for b in befunde])
    heute = heute or dt.date.today()
    freigegeben = {f.baseline for f in freigaben.lies(wurzel / konfig.freigaben)}
    gruppen = klaerungen.gruppen(liste, heute, freigegeben, konfig.klaerungen.beteiligte)
    name = ""
    if zustaendig:
        name = _zustaendiger(zustaendig, liste, konfig.klaerungen.beteiligte)
        gruppen = [g for g in gruppen if g[0] == name]
    zustaende = {
        x.nr: z for _, punkte in gruppen for x in punkte for z in [klaerungen.zustand(x, heute, freigegeben)] if z
    }
    datei = ordner / (klaerungen.dateiname(name) if name else klaerungen.DATEI)
    form = gestaltung_der_dokumente(wurzel, konfig, melde)
    dokumente.schreibe_klaerungen(gruppen, zustaende, bezugstitel(wurzel, konfig, anforderungen), s, konfig.projekt, datei, form, name)
    return Uebersicht(gruppen, zustaende, s, [], datei)


# [impl->req~KLA-0008~1]
# [impl->req~KLA-0010~1]
# [impl->req~KLA-0011~1]
def klaerungen_der_freigabe(
    wurzel: Path,
    git: stand.GitLauf,
    baseline: str,
    konfig: pruefung.Konfiguration | None = None,
    anforderungen: list[kennungen.Anforderung] | None = None,
) -> tuple[klaerungen.Freigabeteil | None, bool]:
    """(Teil des Freigabedokuments, fehlerhaft): ohne Abschnitt (None, False), mit Befunden in der Liste (None,
    True). Geklärt heißt: seit der Klärungsliste zum Tag der vorigen Baseline mit gültigem Freigabedatensatz."""
    konfig = konfig or pruefung.lies_konfiguration(wurzel)
    if konfig.klaerungen is None:
        return None, False
    if anforderungen is None:
        anforderungen = kennungen.sammle(wurzel / konfig.spezifikationen)
    liste, befunde = lies_klaerungen(wurzel, konfig, anforderungen)
    if befunde or liste is None:
        return None, True
    vorige = next((b for b in gueltige_baselines(wurzel, git) if b.name != baseline), None)
    if vorige is None:
        return klaerungen.fuer_freigabe(liste, baseline), False
    return klaerungen.fuer_freigabe(liste, baseline, vorige.name, klaerungen.liste_im_stand(git, vorige.name)), False


# [impl->req~GLO-0003~1]
# [impl->req~GLO-0004~1]
# [impl->req~GLO-0005~1]
def glossar_der_freigabe(
    wurzel: Path,
    git: stand.GitLauf,
    baseline: str,
    konfig: pruefung.Konfiguration | None = None,
    anforderungen: list[kennungen.Anforderung] | None = None,
) -> glossar.Freigabeteil | None:
    """Die Begriffe und ihre Änderungen seit der vorigen Baseline mit gültigem Freigabedatensatz; ohne Abschnitt
    [glossar] None. Mit Befunden ``glossar.GlossarFehler``."""
    konfig = konfig or pruefung.lies_konfiguration(wurzel)
    if konfig.glossar is None:
        return None
    if anforderungen is None:
        anforderungen = kennungen.sammle(wurzel / konfig.spezifikationen)
    dokument, _ = lies_kundendokument(wurzel, konfig)
    gelesen, befunde = pruefung.pruefe_glossar(wurzel, konfig, anforderungen, pruefung.kunden_der_liste(dokument, konfig))
    if befunde or gelesen is None:
        raise glossar.GlossarFehler(befunde)
    vorige = next((b for b in gueltige_baselines(wurzel, git) if b.name != baseline), None)
    if vorige is None:
        return glossar.Freigabeteil(tuple(gelesen.sortiert()))
    alt = glossar.glossar_im_stand(git, vorige.name)
    vergleich = glossar.vergleiche(alt, gelesen, vorige.name, staende.lies_stand(git, vorige.name), anforderungen)
    return glossar.Freigabeteil(tuple(gelesen.sortiert()), vergleich)


# [impl->req~KLA-0012~1]
def offene_klaerungen(
    wurzel: Path, konfig: pruefung.Konfiguration, anforderungen: list[kennungen.Anforderung],
    melde: Callable[[str], None] = lambda _: None,
) -> list[klaerungen.Punkt] | None:
    """Die offenen Punkte der Klärungsliste für das Abnahmeprotokoll; None ohne Abschnitt oder mit Befunden."""
    liste, befunde = lies_klaerungen(wurzel, konfig, anforderungen)
    if befunde:
        melde(KLAERUNGEN_FEHLERHAFT)
        return None
    if liste is None:
        return None
    offen = liste.offene()
    if offen:
        anzahl = "1 offene Klärung" if len(offen) == 1 else f"{len(offen)} offene Klärungen"
        melde(f"Klärungsliste: {anzahl} im Abnahmeprotokoll, ohne Einfluss auf das Urteil: " + ", ".join(x.nr for x in offen))
    return offen


# ---------------------------------------------------------------- Historie

HISTORIE_PDF, HISTORIE_CSV = "aenderungsprotokoll.pdf", "aenderungsprotokoll.csv"


# [impl->req~HIS-0006~1]
def schreibe_historie(
    wurzel: Path,
    git: stand.GitLauf,
    ordner: Path,
    auswahl: list[str],
    bis: str = historie.VORGABE,
    melde: Callable[[str], None] = lambda _: None,
) -> tuple[historie.Historie, list[str], tuple[Path, ...]]:
    """(Historie, unbekannte Kennungen, Dateien): Kam eine genannte Kennung in keinem Stand vor, entsteht keine Datei."""
    konfig = pruefung.lies_konfiguration(wurzel)
    alle = historie.erstelle(wurzel, git, konfig.historie, wurzel / konfig.freigaben, bis)
    h, unbekannt = historie.waehle(alle, auswahl)
    if unbekannt:
        return h, unbekannt, ()
    bereiche = konfig.legende.bereiche if konfig.legende is not None else None
    dateien = ordner / HISTORIE_PDF, ordner / HISTORIE_CSV
    dokumente.schreibe_historie(h, konfig.projekt, dateien[0], gestaltung_der_dokumente(wurzel, konfig, melde), bereiche)
    ausgabe.schreibe_historie_csv(h, dateien[1])
    return h, [], dateien


# ---------------------------------------------------------------- Vergleich zweier Stände

VERGLEICH_PDF = "vergleich.pdf"


# [impl->req~VGL-0001~1]
# [impl->req~VGL-0002~1]
# [impl->req~VGL-0003~1]
def schreibe_vergleich(
    wurzel: Path,
    git: stand.GitLauf,
    ordner: Path,
    von: str | None = None,
    bis: str | None = None,
    vorschlag: str | None = None,
    nur_geaenderte: bool = False,
    melde: Callable[[str], None] = lambda _: None,
) -> tuple[vergleich.Vergleich, Path | None]:
    """(Vergleich, PDF). Ohne Unterschied entsteht keine Datei."""
    konfig = pruefung.lies_konfiguration(wurzel)
    v = vergleich.erstelle(wurzel, git, von, bis, vorschlag, melde)
    if v.leer:
        return v, None
    bereiche = konfig.legende.bereiche if konfig.legende is not None else None
    form = gestaltung_der_dokumente(wurzel, konfig, melde)
    return v, vergleichsdokument.schreibe(v, konfig.projekt, ordner / VERGLEICH_PDF, form, bereiche, nur_geaenderte)
