"""Kommandozeile.

    python -m nachweis pruefen [--wurzel PFAD]
    python -m nachweis matrix  [--wurzel PFAD] [--junit DATEI ...] [--baseline NAME] [--ausgabe ORDNER] [--streng]
    python -m nachweis abnahme [--wurzel PFAD] [--junit DATEI ...] [--baseline NAME] [--ausgabe ORDNER] [--streng]
    python -m nachweis freigabe --baseline NAME [--wurzel PFAD] [--ausgabe ORDNER]
    python -m nachweis klaerungen [--wurzel PFAD] [--ausgabe ORDNER] [--zustaendig NAME]   # offene Klärungen
    python -m nachweis historie [KENNUNG ...] [--bis STAND] [--wurzel PFAD] [--ausgabe ORDNER]   # wer hat wann was geändert
    python -m nachweis vergleich [VON] [BIS] [--vorschlag NAME] [--nur-geaenderte] [--wurzel PFAD] [--ausgabe ORDNER]
    python -m nachweis ci      [--wurzel PFAD] [--junit DATEI ...] [--baseline NAME] [--ausgabe ORDNER] [--release-anhang DATEI]
    python -m nachweis sichte DATEI            # Prüfzeugnis pruefzeugnis.json prüfen und ausgeben
    python -m nachweis kennung KÜRZEL [--wurzel PFAD]   # nächste freie Kennung, etwa req~SEC-0004~1
    python -m nachweis validiere [--wurzel PFAD]   # OpenSpec in fester Version, streng, Stufen-Warnung übergangen
    python -m nachweis mutation [--wurzel PFAD] [--bericht DATEI ...] [--mutmut ORDNER ...] [--vermerk DATEI]
    python -m nachweis init    [--wurzel PFAD] [--ohne-code]
    python -m nachweis umziehen [--wurzel PFAD] [--ordner NAME]   # bestehendes Projekt nach nachweis/ umziehen
    python -m nachweis oft [ARGUMENTE ...]     # OpenFastTrace in der festgelegten Version

Rückgabewerte: 0 = in Ordnung, 1 = Befunde (bei matrix und abnahme nur mit --streng; bei sichte: Prüfsumme passt
nicht; bei klaerungen: Befunde in der Klärungsliste; bei freigabe: Befunde im Glossar; bei historie: unbekannte
Kennung; bei umziehen: Umzug nicht möglich, nichts geändert), 2 = Werkzeug- oder Eingabefehler.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from . import (
    __version__,
    ablauf,
    anhang,
    freigaben,
    generator,
    glossar,
    grundausstattung,
    historie,
    junit,
    kennungen,
    klaerungen,
    dokumente,
    kuerzel,
    manuell,
    matrix,
    mutation,
    oft,
    pfade,
    pruefung,
    pruefzeugnis,
    satz,
    staende,
    stand,
    umzug,
    vergleich,
    vorschlag,
)

FEHLER = (
    oft.OftFehler, junit.JunitFehler, manuell.ManuellFehler, freigaben.FreigabeFehler, staende.StandFehler,
    mutation.MutationFehler, pruefzeugnis.PruefzeugnisFehler, kuerzel.KuerzelFehler, klaerungen.KlaerungenFehler,
    historie.HistorieFehler, pfade.PfadFehler, vergleich.VergleichFehler, vorschlag.VorschlagFehler,
)


def _zwischenspeicher(wurzel: Path) -> Path:
    return Path(os.environ.get("NACHWEIS_CACHE", wurzel / ".cache"))


def _pruefen(argumente: argparse.Namespace) -> int:
    wurzel = Path(argumente.wurzel).resolve()
    programm = oft.hole(_zwischenspeicher(wurzel))

    def lauf(args: list[str]):
        return oft.fuehre_aus(programm, args, wurzel)

    ergebnis = pruefung.pruefe_projekt(wurzel, lauf)

    print(f"OpenFastTrace {oft.VERSION} · {kennungen.anzahl_text(ergebnis.anforderungen)}\n")
    if ergebnis.oft_bericht:
        print(ergebnis.oft_bericht + "\n")
    for hinweis in ergebnis.hinweise:
        print(f"Hinweis: {hinweis}\n")
    if ergebnis.ok:
        print("Nachweiskette in Ordnung.")
        return 0
    print(f"{len(ergebnis.befunde)} Befund(e):")
    for befund in ergebnis.befunde:
        print(f"  - {befund}")
    return 1


# [impl->req~ABN-0007~1]
# [impl->req~PRZ-0009~2]
def _matrix(argumente: argparse.Namespace) -> int:
    wurzel = Path(argumente.wurzel).resolve()
    junit_dateien = [Path(j).resolve() for j in argumente.junit] if argumente.junit else None
    gestaltung: list[str] = []
    m, gruende, (pdf_datei, csv_datei) = generator.matrix_dokumente(
        wurzel, _oft_lauf(wurzel), stand.git_lauf(wurzel), _ordner(argumente, wurzel), junit_dateien,
        argumente.baseline, gestaltung.append,
    )

    anzahl = m.anzahl()
    print(f"Nachweismatrix · {stand.baseline_in_worten(m.stand.baseline)} · Commit {m.stand.commit}" + (" · ENTWURF" if gruende else ""))
    for g in gruende:
        print(f"  {g}")
    print(", ".join(f"{anzahl[e]} {e}" for e in matrix.ERGEBNISSE) + f" (von {len(m.zeilen)})")
    for z in m.zeilen:
        if z.ergebnis != matrix.ERFUELLT:
            print(f"  - {z.kennung}~{z.revision}: {z.ergebnis}" + (f" ({z.hinweis})" if z.hinweis else ""))
    _nicht_aufgegriffen_ausgeben(m)
    for h in m.hinweise:
        print(f"  Hinweis: {h}")
    for g in gestaltung:
        print(f"  Gestaltung der Dokumente: {g}")
    print(f"\n{pdf_datei}\n{csv_datei}")
    if argumente.streng and m.nicht_abgeschlossen():
        return 1
    return 0


# [impl->req~KUN-0004~1]
def _nicht_aufgegriffen_ausgeben(m: matrix.Matrix) -> None:
    offen = m.nicht_aufgegriffen()
    if offen:
        print(f"Kundendokument „{m.kundendokument.name}“, nicht aufgegriffen (offen):")
        for z in offen:
            print(f"  - {z.eintrag.kennung}" + (f" ({z.eintrag.titel})" if z.eintrag.titel else ""))


def _ordner(argumente: argparse.Namespace, wurzel: Path) -> Path:
    if argumente.ausgabe:
        return Path(argumente.ausgabe).resolve()
    return wurzel / pruefung.lies_konfiguration(wurzel).ausgabe


def _oft_lauf(wurzel: Path):
    """OpenFastTrace erst beim ersten Aufruf holen: Ein Eingabefehler bricht so vor dem Herunterladen ab."""
    programm: Path | None = None

    def lauf(args: list[str]):
        nonlocal programm
        if programm is None:
            programm = oft.hole(_zwischenspeicher(wurzel))
        return oft.fuehre_aus(programm, args, wurzel)

    return lauf


def _abnahme(argumente: argparse.Namespace) -> int:
    return _abnahme_lauf(argumente)[0]


def _abnahme_lauf(argumente: argparse.Namespace) -> tuple[int, matrix.Matrix, list[str]]:
    """Rückgabewert, Matrix und Vorbehalte; ``ci`` braucht die beiden letzten für den Release-Anhang."""
    wurzel = Path(argumente.wurzel).resolve()
    junit_dateien = [Path(j).resolve() for j in argumente.junit] if argumente.junit else None
    gestaltung: list[str] = []
    zu_klaerungen: list[str] = []
    m, gruende, dateien = generator.abnahme(
        wurzel, _oft_lauf(wurzel), stand.git_lauf(wurzel), _ordner(argumente, wurzel), junit_dateien, argumente.baseline,
        gestaltung.append, zu_klaerungen.append,
    )
    anzahl = m.anzahl()
    print(f"Abnahmeprotokoll · {stand.baseline_in_worten(m.stand.baseline)} · Commit {m.stand.commit}")
    print(", ".join(f"{anzahl[x]} {x}" for x in matrix.ERGEBNISSE) + f" (von {len(m.zeilen)})")
    if gruende:
        print("ENTWURF – nicht abnahmefähig:")
        for g in gruende:
            print(f"  - {g}")
    _nicht_aufgegriffen_ausgeben(m)
    for h in m.hinweise:
        print(f"  Hinweis: {h}")
    # [impl->req~KLA-0012~1]
    for k in zu_klaerungen:
        print(f"  {k}")
    # [impl->req~PRZ-0009~2]
    for g in gestaltung:
        print(f"  Gestaltung der Dokumente: {g}")
    print()
    for d in dateien:
        print(d)
    return (1 if argumente.streng and m.nicht_abgeschlossen() else 0), m, gruende


# [impl->req~ABN-0007~1]
# [impl->req~PRZ-0009~2]
# [impl->req~KLA-0008~1]
# [impl->req~GLO-0004~1]
# [impl->req~GLO-0005~1]
def _freigabe(argumente: argparse.Namespace) -> int:
    wurzel = Path(argumente.wurzel).resolve()
    gestaltung: list[str] = []
    git = stand.git_lauf(wurzel)
    try:
        datei, s, aend = generator.freigabe(wurzel, git, argumente.baseline, _ordner(argumente, wurzel), gestaltung.append)
    except glossar.GlossarFehler as fehler:
        print(f"Glossar mit {len(fehler.befunde)} Befund(en) – kein Freigabedokument erzeugt:")
        for befund in fehler.befunde:
            print(f"  - {befund}")
        return 1
    begriffe = generator.glossar_der_freigabe(wurzel, git, argumente.baseline)
    teil, fehlerhaft = generator.klaerungen_der_freigabe(wurzel, git, argumente.baseline)
    print(f"Freigabedokument · {argumente.baseline} · Commit {s.commit}" + (" · ENTWURF" if s.entwurf else ""))
    if s.entwurf:
        print(f"  {stand.entwurfsgrund(s)}")
    if aend is not None:
        print(f"Änderungen gegenüber {aend.von}: {dokumente.aenderungen_text(aend)}")
        for x in aend.text_geaendert:
            genauer = [dokumente.zerlegung_text(x), *(f"{dokumente.BILD_GEAENDERT}: „{b}“" for b in x.geaenderte_bilder)]
            print(f"  ! {x.kennung}~{x.revision_neu}: Text geändert bei gleicher Revision – Bedeutung prüfen"
                  + "".join(f" ({g})" for g in genauer if g))
    else:
        print("Erste Baseline: keine frühere Baseline mit gültigem Freigabedatensatz")
    if fehlerhaft:
        print(f"  Hinweis: {generator.KLAERUNGEN_FEHLERHAFT}")
    if teil is not None:
        print(f"Klärungen: {klaerungen.satz_der_ersten_seite(teil)}")
        for x in teil.faellig:
            print(f"  ! {x.nr} fällig mit dieser Freigabe: {x.punkt} ({x.zustaendig})")
    if begriffe is not None:
        _begriffe_ausgeben(begriffe)
    for g in gestaltung:
        print(f"  Gestaltung der Dokumente: {g}")
    print()
    print(datei)
    return 0


# [impl->req~GLO-0004~1]
def _begriffe_ausgeben(teil: glossar.Freigabeteil) -> None:
    """Zahl der Begriffe, was sich an ihnen geändert hat, und jeder geänderte mit den betroffenen Anforderungen."""
    if teil.begriffe:
        print(f"Glossar: {glossar.satz_der_ersten_seite(len(teil.begriffe))}")
    a = teil.aenderungen
    if a is None or a.leer:
        return
    if a.ohne_glossar:
        print(f"  {glossar.ohne_glossar_text(a)}")
        return
    print(f"Begriffe gegenüber {a.von}: {glossar.aenderungen_text(a)}")
    for g in a.geaendert:
        betroffen = ", ".join(f"{x.bezug}: {x.revision}" if x.revision else x.bezug for x in g.betroffen)
        print(f"  ! {g.neu.begriff} geändert – betroffen: {betroffen or 'alle Anforderungen, die den Begriff benutzen'}")


# [impl->req~KLA-0006~1]
def _klaerungen(argumente: argparse.Namespace) -> int:
    wurzel = Path(argumente.wurzel).resolve()
    gestaltung: list[str] = []
    u = generator.klaerungen_uebersicht(
        wurzel, stand.git_lauf(wurzel), _ordner(argumente, wurzel), argumente.zustaendig or "", melde=gestaltung.append
    )
    if u is None:
        print(f"Fehler: {klaerungen.einrichten(pfade.lies(wurzel))}", file=sys.stderr)
        return 2
    if u.befunde:
        print(f"Klärungsliste mit {len(u.befunde)} Befund(en) – keine PDF erzeugt:")
        for befund in u.befunde:
            print(f"  - {befund}")
        return 1
    anzahl = sum(len(punkte) for _, punkte in u.gruppen)
    print(f"Offene Klärungen · Commit {u.stand.commit}" + (" · ENTWURF" if u.stand.entwurf else "") + f" · {anzahl} offen")
    if not anzahl:
        print("Keine offenen Punkte.")
    for name, punkte in u.gruppen:
        print(f"\n{name} ({len(punkte)})")
        for x in punkte:
            frist = f" · Frist {x.frist.anzeige}" + (f" {u.zustaende[x.nr]}" if x.nr in u.zustaende else "") if x.frist.text else ""
            print(f"  - {x.nr} {x.art}: {x.punkt}{frist}")
    for g in gestaltung:
        print(f"  Gestaltung der Dokumente: {g}")
    print()
    print(u.datei)
    return 0


# Unterschiede wie `git diff --word-diff`
WORTDIFF = str.maketrans(dict(zip((*satz.ENTFERNT, *satz.NEU), ("[-", "-]", "{+", "+}"))))


# [impl->req~HIS-0006~1]
def _eintrag_ausgeben(e: historie.Eintrag) -> None:
    """Eine Zeile mit Datum, Commit, PR, Art, Autoren und Vorschlag; darunter Grund, Feldzeilen und Unterschied."""
    u = e.uebernahme
    pr = f"#{u.pr}" + (f" ({u.zweig})" if u.zweig else "") if u.pr else ""
    wer = ", ".join(u.autoren) + (f" (übernommen: {u.uebernommen})" if u.uebernommen else "")
    vorschlag = ", ".join(f"{v.name} ({satz.datum(v.datum)})" for v in e.vorschlaege) or historie.OHNE_VORSCHLAG
    print("  " + "  ".join(x for x in (satz.datum(u.datum[:10]), u.commit[:12], pr, e.art_text, wer, vorschlag) if x))
    darunter = [f"Warum: {v.warum}" for v in e.vorschlaege if v.warum]
    darunter += [f"{name}: {davor} → {danach}" for name, davor, danach in e.felder]
    darunter += [f"{name}: {text}".translate(WORTDIFF) for name, text in e.unterschied]
    for text in darunter + e.hinweise:
        print("      " + "\n        ".join(z for z in text.splitlines() if z.strip()))


# [impl->req~HIS-0006~1]
def _historie(argumente: argparse.Namespace) -> int:
    wurzel = Path(argumente.wurzel).resolve()
    gestaltung: list[str] = []
    h, unbekannt, dateien = generator.schreibe_historie(
        wurzel, stand.git_lauf(wurzel), _ordner(argumente, wurzel), argumente.kennung, argumente.bis, gestaltung.append
    )
    if unbekannt:
        print(f"In keinem Stand kam vor: {', '.join(unbekannt)} – keine Dateien geschrieben", file=sys.stderr)
        return 1
    print(" · ".join(x for x in (
        "Änderungsprotokoll", f"Commit {h.stand.commit}", h.zweig, kennungen.anzahl_text(len(h.verlaeufe)),
        "ENTWURF" if h.stand.entwurf else "",
    ) if x))
    if h.stand.entwurf:
        print(f"  {stand.entwurfsgrund(h.stand)}")
    for v in h.verlaeufe:
        print(f"\n{kennungen.kurzname(v.kennung)}  {v.letzte.titel}  ({v.zustand})")
        for e in v.ereignisse:
            if isinstance(e, historie.Eintrag):
                _eintrag_ausgeben(e)
            else:
                print(f"  {e.text}")
    print()
    for x in h.hinweise:
        print(f"Hinweis: {x}")
    for g in gestaltung:
        print(f"Gestaltung der Dokumente: {g}")
    for d in dateien:
        print(d)
    return 0


# [impl->req~VGL-0001~1]
# [impl->req~VGL-0008~1]
def _vergleich(argumente: argparse.Namespace) -> int:
    if argumente.vorschlag is not None and (argumente.von or argumente.bis):
        print("Fehler: --vorschlag steht allein, ohne VON und BIS", file=sys.stderr)
        return 2
    wurzel = Path(argumente.wurzel).resolve()
    hinweise: list[str] = []
    v, datei = generator.schreibe_vergleich(
        wurzel, stand.git_lauf(wurzel), _ordner(argumente, wurzel), argumente.von, argumente.bis, argumente.vorschlag,
        argumente.nur_geaenderte, hinweise.append,
    )
    print("Vergleich zweier Stände")
    for wort, seite in (("bisher", v.von), ("neu", v.bis)):
        print(f"  {wort + ':':8}{seite.name} · {seite.commit_text} · {satz.zeitpunkt(seite.zeitpunkt)[0]}")
    for x in hinweise:
        print(f"  Hinweis: {x}")
    if datei is None:
        print("Kein Unterschied: Anforderungen und Begriffe sind gleich – kein Dokument geschrieben")
        frueher = _ordner(argumente, wurzel) / generator.VERGLEICH_PDF
        if frueher.is_file():
            print(f"Von einem früheren Vergleich liegt noch da: {frueher}")
        return 0
    print(f"Anforderungen: {vergleich.anzahl_text(v.eintraege)}")
    for e in v.eintraege:
        if e.art != vergleich.UNVERAENDERT:
            print("  " + "  ".join(x for x in (f"{e.art:<9}", vergleich.kurzname(e.jetzt), e.revisionen, e.jetzt.titel) if x))
    if v.begriffe:
        print(f"Begriffe: {vergleich.anzahl_text(v.begriffe)}")
        for b in v.begriffe:
            if b.art != vergleich.UNVERAENDERT:
                print(f"  {b.art:<9}  {b.name}")
    print()
    print(datei)
    return 0


def _oft(rest: list[str]) -> int:
    programm = oft.hole(_zwischenspeicher(Path.cwd()))
    return subprocess.run([str(programm), *rest]).returncode


ABNAHME_SCHRITT = "Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis"


def _ci(argumente: argparse.Namespace) -> int:
    wurzel = Path(argumente.wurzel).resolve()
    meldung = ablauf.pruefe_klon(stand.git_lauf(wurzel))
    if meldung:
        print(f"Fehler: {meldung}", file=sys.stderr)
        return 2
    ordner = _ordner(argumente, wurzel)
    pruefen = argparse.Namespace(wurzel=str(wurzel))
    abnahme = argparse.Namespace(
        wurzel=str(wurzel), junit=argumente.junit, baseline=argumente.baseline, ausgabe=str(ordner), streng=True
    )
    lauf: dict = {}

    def abnahme_schritt() -> int:
        code, lauf["matrix"], lauf["vorbehalte"] = _abnahme_lauf(abnahme)
        return code

    print(f"nachweis {__version__} · {wurzel}")
    ergebnisse: list[tuple[str, int]] = []
    code = ablauf.fuehre_aus(
        [
            ablauf.Schritt("OpenSpec validieren", lambda: ablauf.validiere_openspec(wurzel)),
            ablauf.Schritt("Nachweiskette prüfen", lambda: _pruefen(pruefen)),
            ablauf.Schritt(ABNAHME_SCHRITT, abnahme_schritt),
        ],
        FEHLER,
        ergebnisse,
    )
    if argumente.release_anhang:
        _release_anhang(Path(argumente.release_anhang).resolve(), ordner, ergebnisse, lauf)
    return code  # Ein Release ohne Anhang ist kein Fehler der CI.


# [impl->req~EIN-0014~4]
def _release_anhang(datei: Path, ordner: Path, ergebnisse: list[tuple[str, int]], lauf: dict) -> None:
    m: matrix.Matrix | None = lauf.get("matrix")
    # Mit Matrix scheitert der letzte Schritt nur an offenen Anforderungen oder nicht aufgegriffenen Kennungen des
    # Kundendokuments (--streng); die nennt die Entscheidung selbst, mit Kennung. Ohne Matrix ist er an einem Fehler
    # gescheitert.
    fehlgeschlagen = [name for name, code in ergebnisse if code != 0 and not (name == ABNAHME_SCHRITT and m is not None)]
    entscheidung = anhang.entscheide(
        fehlgeschlagen, lauf.get("vorbehalte", []), m.offene() if m is not None else [],
        m.nicht_aufgegriffen() if m is not None else [],
    )
    anhaenge = [ordner / name for name in anhang.DATEIEN]
    anhang.schreibe(entscheidung, datei, anhaenge)
    print("\n== Release-Anhang ==")
    if entscheidung.anhaengen:
        print("Release-Anhang: " + ", ".join(a.name for a in anhaenge))
        return
    print("Kein Release-Anhang:")
    for grund in entscheidung.gruende:
        print(f"  - {grund}")


# [impl->req~MUT-0010~1]
# [impl->req~MUT-0014~1]
# [impl->req~MUT-0005~1]
def _anzeige(pfad: Path, wurzel: Path) -> str:
    """Pfad relativ zum Projekt, wenn er darin liegt, mit Schrägstrichen wie in der Matrix."""
    try:
        return pfad.relative_to(wurzel).as_posix()
    except ValueError:
        return str(pfad)


def _mutation(argumente: argparse.Namespace) -> int:
    wurzel = Path(argumente.wurzel).resolve()
    lauf = generator.mutationsvermerk(
        wurzel,
        _oft_lauf(wurzel),
        stand.git_lauf(wurzel),
        [Path(b).resolve() for b in argumente.bericht] if argumente.bericht else None,
        [Path(o).resolve() for o in argumente.mutmut] if argumente.mutmut else None,
        Path(argumente.vermerk).resolve() if argumente.vermerk else None,
    )
    v = lauf.vermerk
    print(f"Mutationsvermerk · Commit {v['commit']} · {', '.join(v['werkzeuge'])}")
    for b in lauf.berichte:
        for datei in b.verworfen:
            print(f"  Verworfen: {datei} – Quelltext im Bericht passt nicht zum Stand ({b.quelle})")
    if not lauf.auswertungen:
        print("  Keine Anforderung hat Code in einer untersuchten Datei.")
    for a in lauf.auswertungen:
        kopf = f"{a.erkannt} von {a.gueltig} erkannt ({a.zuordnung})" if a.gueltig else "keine Mutanten"
        print(f"  {a.kennung}: {kopf}")
        erste, weitere = mutation.auszug(a.nicht_erkannt)
        for n in erste:
            print("    " + mutation.nicht_erkannt_text(n))
        if weitere:
            print("    " + mutation.weitere_text(weitere, _anzeige(lauf.datei, wurzel)))
    ohne = [(a.kennung, s) for a in lauf.auswertungen for s in a.ohne_mutanten]
    if ohne:
        print("Stellen ohne Mutanten:")
        for kennung, s in ohne:
            print(f"  {s.datei}:{s.zeile} ({kennung})")
    print()
    print(lauf.datei)
    return 0


# [impl->req~PRZ-0004~5]
# [impl->req~PRZ-0003~1]
def _sichte(argumente: argparse.Namespace) -> int:
    sichtung = pruefzeugnis.sichte(pruefzeugnis.lies(Path(argumente.datei)))
    for zeile in sichtung.zeilen:
        print(zeile)
    return 0 if sichtung.passt else 1


# [impl->req~KET-0012~1]
def _kennung(argumente: argparse.Namespace) -> int:
    wurzel = Path(argumente.wurzel).resolve()
    konfig = pruefung.lies_konfiguration(wurzel)
    print(kuerzel.naechste(argumente.kuerzel, konfig.legende, kuerzel.suchorte(wurzel / konfig.spezifikationen)))
    return 0


def _validiere(argumente: argparse.Namespace) -> int:
    return ablauf.validiere_openspec(Path(argumente.wurzel).resolve())


def _init(argumente: argparse.Namespace) -> int:
    wurzel = Path(argumente.wurzel).resolve()
    ergebnis = grundausstattung.lege_an(wurzel, argumente.ohne_code)
    print(f"Grundausstattung für nachweis {__version__} in {wurzel}")
    for pfad in ergebnis.angelegt:
        print(f"  angelegt:               {pfad}")
    for pfad in ergebnis.aktualisiert:
        print(f"  aktualisiert:           {pfad}")
    for pfad in ergebnis.vorhanden:
        print(f"  vorhanden, unverändert: {pfad}")
    for hinweis in ergebnis.hinweise:
        print(f"\n{hinweis}")
    return 0


# [impl->req~EIN-0018~1]
def _umziehen(argumente: argparse.Namespace) -> int:
    wurzel = Path(argumente.wurzel).resolve()
    try:
        ergebnis = umzug.ziehe_um(wurzel, stand.git_lauf(wurzel), argumente.ordner)
    except umzug.UmzugFehler as fehler:
        print(f"Kein Umzug: {fehler}.", file=sys.stderr)
        return 1
    if not ergebnis.geaendert:
        print("Nichts zu verschieben: Alles, was umziehen kann, liegt schon am Ziel. Es hat sich nichts geändert.")
    else:
        print(f"Umzug in {wurzel}")
    for titel, zeilen in (
        ("verschoben", ergebnis.verschoben), ("geändert", ergebnis.geaendert), ("bleibt", ergebnis.bleibt),
    ):
        for zeile in zeilen:
            print(f"  {titel + ':':<12}{zeile}")
    if ergebnis.daneben:
        print("\nNeben der Liste des Kundendokuments liegen weitere Dateien. Sie bleiben; bitte selbst entscheiden:")
        for pfad in ergebnis.daneben:
            print(f"  {pfad}")
    if ergebnis.erwaehnungen:
        print("\nDiese Stellen nennen noch einen alten Pfad; bitte ansehen und anpassen:")
        for zeile in ergebnis.erwaehnungen:
            print(f"  {zeile}")
        orte = pfade.lies(wurzel)
        kopien = [p for p in (orte.konventionen, f"{orte.nachweise}/README.md", f"{orte.freigaben}/README.md")
                  if any(z.startswith(f"{p}:") for z in ergebnis.erwaehnungen)]
        if kopien:
            print(
                f"Aus der Vorlage von nachweis stammen {', '.join(kopien)}. Hat das Projekt sie nicht geändert: löschen und\n"
                "`python -m nachweis init` aufrufen, dann entstehen sie neu mit den heutigen Pfaden."
            )
    if ergebnis.geaendert:
        print(
            "\nNächste Schritte:\n"
            "  1. Änderung ansehen: git diff --cached\n"
            "  2. Prüfen: python -m nachweis pruefen\n"
            "  3. Committen und als Pull Request einreichen. Offene Branches am besten vorher zusammenführen: Legt einer "
            "noch\n     etwas am alten Ort ab, findet die Prüfung es nicht."
        )
    return 0


def main(argv: list[str] | None = None) -> int:
    for strom in (sys.stdout, sys.stderr):
        if hasattr(strom, "reconfigure"):
            strom.reconfigure(encoding="utf-8")
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["oft"]:
        try:
            return _oft(argv[1:])
        except oft.OftFehler as fehler:
            print(f"Fehler: {fehler}", file=sys.stderr)
            return 2
    argumente = parser().parse_args(argv)

    befehle = {
        "pruefen": _pruefen,
        "matrix": _matrix,
        "abnahme": _abnahme,
        "freigabe": _freigabe,
        "ci": _ci,
        "validiere": _validiere,
        "sichte": _sichte,
        "kennung": _kennung,
        "mutation": _mutation,
        "klaerungen": _klaerungen,
        "historie": _historie,
        "vergleich": _vergleich,
        "init": _init,
        "umziehen": _umziehen,
    }
    try:
        return befehle[argumente.befehl](argumente)
    except FEHLER as fehler:
        print(f"Fehler: {fehler}", file=sys.stderr)
        return 2


def parser() -> argparse.ArgumentParser:
    """Die Befehle der Kommandozeile; der Skill nachweis nennt jeden (Test in test_grundausstattung.py)."""
    parser = argparse.ArgumentParser(prog="python -m nachweis", description="Prüft die Nachweiskette eines Projekts.")
    parser.add_argument("--version", action="version", version=f"nachweis {__version__}")
    unter = parser.add_subparsers(dest="befehl", required=True)
    c = unter.add_parser(
        "ci", help="fester Ablauf für jede CI: OpenSpec validieren, prüfen, Abnahmeprotokoll, Matrix und Prüfzeugnis"
    )
    c.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    c.add_argument("--junit", action="append", help="JUnit-XML-Datei (mehrfach möglich; Vorgabe aus nachweis.toml)")
    c.add_argument("--baseline", help="Name der Baseline (Vorgabe: jüngster vom aktuellen Commit aus erreichbarer Tag baseline/*)")
    c.add_argument("--ausgabe", help="Ausgabeordner (Vorgabe aus nachweis.toml)")
    c.add_argument(
        "--release-anhang",
        metavar="DATEI",
        help="schreibt die Pfade aller Dokumente des Laufs in DATEI, wenn sie an ein Release gehören: jeder Schritt "
        "bestanden, kein Vorbehalt, nichts offen; sonst bleibt DATEI leer und die Ausgabe nennt die Gründe",
    )
    v = unter.add_parser("validiere", help="OpenSpec in fester Version streng validieren (Stufen SHOULD und MAY erlaubt)")
    v.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    s = unter.add_parser("sichte", help="Prüfzeugnis prüfen (Format, Prüfsumme) und seine Angaben ausgeben")
    s.add_argument("datei", help="Bericht pruefzeugnis.json, etwa ausgabe/pruefzeugnis.json")
    k = unter.add_parser(
        "kennung", help="nächste freie Kennung eines Bereichskürzels ausgeben, etwa req~SEC-0004~1 (Legende in nachweis.toml)"
    )
    k.add_argument("kuerzel", help="Kürzel aus dem Abschnitt [kuerzel] in nachweis.toml, etwa SEC")
    k.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    mu = unter.add_parser("mutation", help="Ergebnisse von Mutationswerkzeugen lesen und den Mutationsvermerk schreiben")
    mu.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    mu.add_argument("--bericht", action="append", help="Bericht im offenen Format, z. B. von StrykerJS oder Mull (mehrfach möglich)")
    mu.add_argument("--mutmut", action="append", help="Arbeitsordner von mutmut 3.10, z. B. mutants (mehrfach möglich)")
    mu.add_argument("--vermerk", help="Vermerkdatei (Vorgabe: vermerk unter [mutation] in nachweis.toml)")
    i = unter.add_parser(
        "init", help="Grundausstattung anlegen (überschreibt nichts außer veralteten Anweisungen für KI-Assistenten)"
    )
    i.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    i.add_argument("--ohne-code", action="store_true", help="für Projekte ohne Software (nur manuelle Nachweise)")
    um = unter.add_parser(
        "umziehen",
        help="bestehendes Projekt: Nachweise, Freigaben, Konventionen und weitere Dateien aus nachweis.toml unter einen Ordner "
        "verschieben (git mv, ohne Commit)",
    )
    um.add_argument("--ordner", default=umzug.ORDNER, metavar="NAME", help=f"Ordner im Projekt (Vorgabe: {umzug.ORDNER})")
    um.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    p = unter.add_parser("pruefen", help="Kennungen prüfen und OpenFastTrace laufen lassen")
    p.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    m = unter.add_parser("matrix", help="Nachweismatrix als PDF und CSV erzeugen")
    m.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    m.add_argument("--junit", action="append", help="JUnit-XML-Datei (mehrfach möglich; Vorgabe aus nachweis.toml)")
    m.add_argument("--baseline", help="Name der Baseline (Vorgabe: jüngster vom aktuellen Commit aus erreichbarer Tag baseline/*)")
    m.add_argument("--ausgabe", help="Ausgabeordner (Vorgabe aus nachweis.toml)")
    m.add_argument("--streng", action="store_true", help="mit 1 enden, wenn eine Anforderung oder eine Kennung des Kundendokuments offen ist")
    a = unter.add_parser("abnahme", help="Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis als PDF, dazu CSV und Bericht, aus einem Lauf")
    a.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    a.add_argument("--junit", action="append", help="JUnit-XML-Datei (mehrfach möglich; Vorgabe aus nachweis.toml)")
    a.add_argument("--baseline", help="Name der Baseline (Vorgabe: jüngster vom aktuellen Commit aus erreichbarer Tag baseline/*)")
    a.add_argument("--ausgabe", help="Ausgabeordner (Vorgabe aus nachweis.toml)")
    a.add_argument("--streng", action="store_true", help="mit 1 enden, wenn eine Anforderung oder eine Kennung des Kundendokuments offen ist")
    f = unter.add_parser(
        "freigabe", help="Freigabedokument des aktuellen Anforderungsstands als PDF, mit den Änderungen seit der vorigen Baseline"
    )
    f.add_argument("--baseline", required=True, help="Bezeichnung der neuen Baseline, z. B. baseline/1.0")
    f.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    f.add_argument("--ausgabe", help="Ausgabeordner (Vorgabe aus nachweis.toml)")
    kl = unter.add_parser(
        "klaerungen", help="offene Punkte der Klärungsliste je Zuständigem ausgeben und als PDF zum Verschicken schreiben"
    )
    kl.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    kl.add_argument("--ausgabe", help="Ausgabeordner (Vorgabe aus nachweis.toml)")
    kl.add_argument("--zustaendig", metavar="NAME", help="nur die Punkte dieses Zuständigen, in eine eigene PDF")
    h = unter.add_parser(
        "historie", help="Änderungsprotokoll je Anforderung aus Git: wer hat wann was geändert, als PDF und CSV (intern)"
    )
    h.add_argument("kennung", nargs="*", metavar="KENNUNG", help="etwa SAF-0001 oder req~SAF-0001 (Vorgabe: alle, auch entfallene)")
    h.add_argument("--bis", default=historie.VORGABE, metavar="STAND", help="Tag, Zweig oder Commit, mit dem die Historie endet (Vorgabe: HEAD)")
    h.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    h.add_argument("--ausgabe", help="Ausgabeordner (Vorgabe aus nachweis.toml)")
    ve = unter.add_parser(
        "vergleich", help="zwei Stände der Anforderungen als ein PDF zum Lesen, Änderungen farbig bis auf den Buchstaben"
    )
    ve.add_argument("von", nargs="?", metavar="VON", help="Tag, Branch oder Commit (Vorgabe: letzter Commit)")
    ve.add_argument("bis", nargs="?", metavar="BIS", help="Tag, Branch oder Commit (Vorgabe: Arbeitsstand, auch nicht eingecheckt)")
    ve.add_argument(
        "--vorschlag", metavar="NAME",
        help="statt zweier Stände: die gültigen Anforderungen und was nach Übernahme von openspec/changes/NAME gälte",
    )
    ve.add_argument("--nur-geaenderte", action="store_true", help="unveränderte Anforderungen und Begriffe weglassen")
    ve.add_argument("--wurzel", default=".", help="Projektordner (Vorgabe: aktueller Ordner)")
    ve.add_argument("--ausgabe", help="Ausgabeordner (Vorgabe aus nachweis.toml)")
    unter.add_parser("oft", help="OpenFastTrace in der festgelegten Version direkt aufrufen")
    return parser


if __name__ == "__main__":
    sys.exit(main())
