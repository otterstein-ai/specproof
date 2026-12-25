"""Das Beispielprojekt spielt die Anleitung durch: in einem frischen Git-Repository, mit den Befehlen aus
seinem README, bis zur Abnahme ohne Entwurfsvermerk und mit abnahmefähigem Prüfzeugnis."""

from __future__ import annotations

import csv
import importlib.util
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

from hilfen import GitRepo, kopiere_beispiel, pdf_text
from pypdf import PdfReader
from nachweis import grundausstattung, kennungen, kuerzel, manuell, matrix, mutation, pruefung, pruefzeugnis
from nachweis.dokumente import ohne_markdown

REPO = Path(__file__).resolve().parents[1]
BEISPIEL = REPO / "beispiel"
ANLEITUNG = (BEISPIEL / "README.md").read_text(encoding="utf-8")
BESTANDTEIL = "nachweis/nachweise/in-02-sensormodul-pruefzeugnis.json"


def _anforderungen() -> list[kennungen.Anforderung]:
    return kennungen.sammle(BEISPIEL / "openspec/specs")


def _begruendet() -> list[str]:
    return [n.kennung for n in manuell.lies(BEISPIEL / "nachweis/nachweise") if n.urteil == manuell.NICHT_UMSETZBAR]


def _umgesetzt() -> set[str]:
    """Kennungen, auf die ein Verweis für die Umsetzung zeigt."""
    code = "".join(d.read_text(encoding="utf-8") for d in (BEISPIEL / "src").glob("*.py"))
    return {k.strip() for ziele in re.findall(r"\[impl->([^\]]+)\]", code) for k in ziele.split(",")}


def _zusammenfassung() -> str:
    """Erwartetes Ergebnis aus der Spezifikation: alles erfüllt, außer den begründeten und den optionalen."""
    alle = _anforderungen()
    optional = [a for a in alle if a.stufe == kennungen.DARF_STUFE and a.kennungen[0] not in _umgesetzt()]
    erfuellt = len(alle) - len(_begruendet()) - len(optional)
    return (
        f"{erfuellt} erfüllt, 0 nicht erfüllt, 0 nicht geprüft, {len(_begruendet())} begründet nicht umgesetzt, "
        f"{len(optional)} optional (von {len(alle)})"
    )


def _matrix(projekt: Path) -> dict[str, list[str]]:
    """Zeilen der Nachweismatrix je Kennung ohne Revision."""
    with (projekt / "ausgabe/nachweismatrix.csv").open(encoding="utf-8-sig", newline="") as f:
        return {z[0]: z for z in csv.reader(f, delimiter=";") if z[0] != "Kennung"}


def _umgebung() -> dict[str, str]:
    umgebung = dict(os.environ)
    umgebung["PYTHONPATH"] = os.pathsep.join([str(REPO / "src"), umgebung.get("PYTHONPATH", "")]).rstrip(os.pathsep)
    umgebung.setdefault("NACHWEIS_CACHE", str(REPO / ".cache"))
    umgebung["DO_NOT_TRACK"] = "1"
    umgebung["PYTHONIOENCODING"] = "utf-8"  # mutmut gibt Emoji aus
    return umgebung


def _befehl(projekt: Path, befehl: str) -> subprocess.CompletedProcess[str]:
    """Führt einen Python-Befehl aus der Anleitung aus; er muss dort wörtlich stehen."""
    assert befehl in ANLEITUNG, f"Befehl steht nicht in beispiel/README.md: {befehl}"
    argumente = befehl.split()
    assert argumente[0] == "python"
    return subprocess.run(
        [sys.executable, *argumente[1:]], cwd=projekt, env=_umgebung(), capture_output=True, text=True, encoding="utf-8"
    )


def _mutmut(projekt: Path, befehl: str) -> subprocess.CompletedProcess[str]:
    """mutmut-Befehl aus der Anleitung. Über den Einstiegspunkt statt ``python -m mutmut``: Das scheitert unter
    Windows, weil die Arbeitsprozesse ihre Funktion nicht im Modul ``__main__`` finden."""
    assert befehl in ANLEITUNG, f"Befehl steht nicht in beispiel/README.md: {befehl}"
    assert importlib.util.find_spec("mutmut"), 'mutmut fehlt: pip install -e ".[test]"'
    einstieg = "import sys; from mutmut.__main__ import cli; sys.exit(cli())"
    return subprocess.run(
        [sys.executable, "-c", einstieg, *shlex.split(befehl)[1:]],
        cwd=projekt, env=_umgebung(), capture_output=True, text=True, encoding="utf-8", errors="replace",
    )


def _git(repo: GitRepo, befehl: str) -> str:
    """Git-Befehl aus der Anleitung; die Testhilfe setzt nur Identität und Zeilenenden."""
    assert befehl in ANLEITUNG, f"Befehl steht nicht in beispiel/README.md: {befehl}"
    return repo.git(*shlex.split(befehl)[1:])


# [itest~test_beispiel_bis_zur_abnahme~1->req~EIN-0007~7]
def test_beispiel_bis_zur_abnahme(tmp_path):
    projekt = tmp_path / "temperaturlogger"
    shutil.copytree(BEISPIEL, projekt)
    repo = GitRepo(projekt)  # entspricht "git init"
    assert "git init" in ANLEITUNG

    # 1. Stand anlegen
    _git(repo, "git add -A")
    _git(repo, 'git commit -m "Anforderungen, Umsetzung und Nachweise"')
    freigegeben = repo.git("rev-parse", "--short=12", "HEAD").strip()
    assert "git rev-parse --short=12 HEAD" in ANLEITUNG

    # 2. Tests und Nachweis
    tests = _befehl(projekt, "python -m pytest --junitxml=ausgabe/junit.xml")
    assert tests.returncode == 0, tests.stdout + tests.stderr
    ci = _befehl(projekt, "python -m nachweis ci")
    assert ci.returncode == 0, ci.stdout + ci.stderr
    assert _zusammenfassung() in ci.stdout
    assert "keine Baseline" in ci.stdout

    kennung = _befehl(projekt, "python -m nachweis kennung SEC")
    assert kennung.stdout.strip() == "req~SEC-0002~1" and "`req~SEC-0002~1`" in ANLEITUNG

    # 3. Freigabe
    freigabe = _befehl(projekt, "python -m nachweis freigabe --baseline baseline/1.0")
    assert freigabe.returncode == 0, freigabe.stdout + freigabe.stderr
    assert "K-001 fällig mit dieser Freigabe" in freigabe.stdout
    assert "3 Begriffe gelten mit dieser Freigabe als bestätigt" in freigabe.stdout
    assert "3 Begriffe gelten mit dieser Freigabe als bestätigt" in " ".join(ANLEITUNG.split())
    klaerungen = _befehl(projekt, "python -m nachweis klaerungen")
    assert klaerungen.returncode == 0, klaerungen.stdout + klaerungen.stderr
    assert "Muster GmbH (2)" in klaerungen.stdout and (projekt / "ausgabe/klaerungen.pdf").is_file()
    (projekt / "nachweis/freigaben").mkdir()
    shutil.copy(projekt / "ausgabe/freigabe-baseline-1.0.pdf", projekt / "nachweis/freigaben/baseline-1.0-unterschrieben.pdf")
    assert "cp ausgabe/freigabe-baseline-1.0.pdf nachweis/freigaben/baseline-1.0-unterschrieben.pdf" in ANLEITUNG
    datensatz = ANLEITUNG.split("```toml\n", 1)[1].split("```", 1)[0].replace("<Commit aus Schritt 1>", freigegeben)
    (projekt / "nachweis/freigaben/baseline-1.0.toml").write_text(datensatz, encoding="utf-8", newline="\n")
    _git(repo, "git add -A")
    _git(repo, 'git commit -m "Freigabe baseline/1.0"')
    _git(repo, 'git tag -a baseline/1.0 -m "Freigabe baseline/1.0" HEAD~1')

    # 4. Abnahme
    abnahme = _befehl(projekt, "python -m nachweis ci")
    assert abnahme.returncode == 0, abnahme.stdout + abnahme.stderr
    assert "Abnahmeprotokoll · Baseline baseline/1.0" in abnahme.stdout
    assert _zusammenfassung() in abnahme.stdout
    assert "ENTWURF" not in abnahme.stdout
    protokoll = pdf_text(projekt / "ausgabe/abnahmeprotokoll.pdf")
    assert "Entwurf" not in protokoll and "ENTWURF" not in protokoll
    klaerungen = protokoll[protokoll.index("Offene Klärungen (ohne Einfluss auf das Urteil)"):]
    assert "K-001" in klaerungen and "K-002" in klaerungen and "K-003" not in klaerungen
    assert "Annahme K-002 ist mit der Freigabe von baseline/1.0 bestätigt" in abnahme.stdout
    sichte = _befehl(projekt, "python -m nachweis sichte ausgabe/pruefzeugnis.json")
    assert sichte.returncode == 0, sichte.stdout + sichte.stderr
    assert "Prüfsumme: passt (" in sichte.stdout and "Abnahmefähig: ja\n" in sichte.stdout
    assert "Offen: keine\n" in sichte.stdout  # jede Kennung des Lastenhefts aufgegriffen oder entfallen
    assert f"Ergebnis: {_zusammenfassung()}" in sichte.stdout and "Stand: Baseline baseline/1.0 · " in sichte.stdout
    abweichungen = protokoll[protokoll.index("Begründete Abweichungen"):protokoll.index("Weitere Mängel")]
    assert "PFM-0001 Rev. 1" in abweichungen and "sieben Monate" in abweichungen
    assert "1 optionale Anforderung nicht umgesetzt" in abweichungen
    deckblatt = PdfReader(projekt / "ausgabe/pruefzeugnis.pdf").pages[0]
    assert len(deckblatt.images) == 2  # Logos von Auftraggeber und Auftragnehmer
    assert "Muster GmbH" in deckblatt.extract_text() and "ENTWURF" not in deckblatt.extract_text()

    # 5. Dokumente: vier PDF, kein HTML; das Prüfzeugnis mit der Aussage jeder Anforderung
    ausgabe = projekt / "ausgabe"
    for name in ("freigabe-baseline-1.0.pdf", "abnahmeprotokoll.pdf", "nachweismatrix.pdf", "pruefzeugnis.pdf"):
        assert (ausgabe / name).is_file(), name
    assert not list(ausgabe.glob("*.html"))
    zeugnis = pdf_text(ausgabe / "pruefzeugnis.pdf").replace(" ", "")
    for aussage in (a.teile.aussage for a in _anforderungen()):
        assert "".join(ohne_markdown(aussage).split()) in zeugnis, aussage
    # Jedes abgeschlossene Ergebnis kommt vor, und die nicht bestandene erste Messung steht als Verlauf da.
    zeilen = _matrix(projekt)
    assert {z[7] for z in zeilen.values()} == set(matrix.ABGESCHLOSSEN)
    assert "mp-01-messgenauigkeit-vor-abgleich.toml" in zeilen["req~FNC-0001"][9]
    assert "nicht bestanden" in zeilen["req~FNC-0001"][9] and zeilen["req~FNC-0001"][7] == "erfüllt"
    # Das Lastenheft: Zuordnung im Prüfzeugnis und im Freigabedokument, LH-1 entfällt.
    for name in ("pruefzeugnis.pdf", "freigabe-baseline-1.0.pdf"):
        text = pdf_text(ausgabe / name)
        assert "Kundendokument: Lastenheft Muster GmbH, Fassung 1" in text and "Kunde LH-1.1" in text, name
    freigabe = pdf_text(ausgabe / "freigabe-baseline-1.0.pdf")
    assert "LH-1 Allgemeines Kapitelüberschrift ohne eigene Anforderung" in freigabe
    assert "LH-1.1 Akustischer Alarm zusätzlich zur Anzeige vom Auftraggeber einer späteren Phase zugeordnet" in freigabe
    # Die Klärungsliste: fällige Frage, bestätigte Annahme, geklärte Frage mit Antwort
    teil = freigabe[freigabe.index("Fällig mit dieser Freigabe"):]
    assert teil.index("K-001") < teil.index("Mit dieser Freigabe bestätigte Annahmen") < teil.index("K-002")
    assert "K-003 Frage Welche Knopfzelle ist vorgesehen? geklärt CR2032, laut Mail vom 01.12.2026" in teil

    # Das Glossar steht nach den Klärungen und vor dem Wortlaut, die Bestätigung bei der Unterschrift
    begriffe = teil[teil.index("Diese Begriffe gelten für alle Anforderungen in diesem Dokument."):]
    assert "Alarm Das Gerät zeigt ohne Ton an, dass es zu warm ist. Temperaturalarm SAF-0001 Alarm bei Übertemperatur" in begriffe
    assert "Wenn die gemessene Temperatur 28 °C überschreitet" in begriffe
    assert "als Baseline baseline/1.0 frei und bestätigt die Bedeutung der aufgeführten Begriffe." in begriffe

    # 7. Historie (die Nummern folgen der Anleitung; Schritt 6 spielt test_beispiel_mutationslauf durch)
    historie = _befehl(projekt, "python -m nachweis historie SAF-0001")
    assert historie.returncode == 0, historie.stdout + historie.stderr
    freigabezeile = "freigegeben in baseline/1.0 am 05.12.2026 von M. Muster, Muster GmbH, Revision 1"
    assert freigabezeile in historie.stdout and freigabezeile in " ".join(ANLEITUNG.split())
    assert "neu, Revision 1" in historie.stdout and freigegeben in historie.stdout and "SAF-0002" not in historie.stdout
    assert all((ausgabe / f"aenderungsprotokoll.{endung}").is_file() for endung in ("pdf", "csv"))
    _probiere_umzug(repo, projekt)
    _probiere_glossar(repo, projekt)
    _probiere_historie(repo, projekt)


def _probiere_umzug(repo: GitRepo, projekt: Path) -> None:
    """Der Versuch zu ``umziehen`` aus „Ausprobieren“: Danach nennt die Ausgabe die Stellen, die von Hand folgen."""
    umzug = _befehl(projekt, "python -m nachweis umziehen --ordner anforderungen")
    assert umzug.returncode == 0, umzug.stdout + umzug.stderr
    assert (projekt / "anforderungen/freigaben/baseline-1.0.toml").is_file() and not (projekt / "nachweis").exists()
    for datei in ("README.md", "pyproject.toml", "tests/test_bestandteile.py"):
        assert f"\n  {datei}:" in umzug.stdout, datei
    pruefen = _befehl(projekt, "python -m nachweis pruefen")
    assert pruefen.returncode == 0, pruefen.stdout + pruefen.stderr  # die Baseline ist weiter belegt
    _git(repo, "git reset --hard")
    assert (projekt / "nachweis/freigaben/baseline-1.0.toml").is_file() and repo.git("status", "--porcelain") == ""


def _probiere_glossar(repo: GitRepo, projekt: Path) -> None:
    """Die beiden Versuche zum Glossar aus „Ausprobieren“: geänderte und fehlende Bedeutung."""
    datei = projekt / "nachweis/glossar.md"
    text = datei.read_text(encoding="utf-8")
    freigabe = "python -m nachweis freigabe --baseline baseline/1.1"
    assert text.count("ohne Ton") == 1 and "„ohne Ton“ durch „mit einem Ton“" in ANLEITUNG and "„Alarm geändert“" in ANLEITUNG
    datei.write_text(text.replace("ohne Ton", "mit einem Ton"), encoding="utf-8", newline="\n")
    repo.commit("Bedeutung")
    geaendert = _befehl(projekt, freigabe)
    assert geaendert.returncode == 0, geaendert.stdout + geaendert.stderr
    betroffen = "SAF-0001: Revision gleich, USE-0004: Revision gleich, LH-1.1"
    assert f"  ! Alarm geändert – betroffen: {betroffen}\n" in geaendert.stdout
    dokument = projekt / "ausgabe/freigabe-baseline-1.1.pdf"
    seite = pdf_text(dokument)
    seite = seite[seite.index("0 neu, 1 geändert, 0 entfallen, 2 unverändert."):]
    assert "Das Gerät zeigt ohne Ton an" in seite and "Das Gerät zeigt mit einem Ton an" in seite

    dokument.unlink()
    datei.write_text(text.replace("Das Gerät zeigt ohne Ton an, dass es zu warm ist.", ""), encoding="utf-8", newline="\n")
    ohne = _befehl(projekt, freigabe)
    assert ohne.returncode == 1 and "Alarm: leere Bedeutung" in ohne.stdout and not dokument.exists()
    assert "„Alarm: leere Bedeutung“" in ANLEITUNG
    repo.git("reset", "-q", "--hard", "HEAD~1")


def _probiere_historie(repo: GitRepo, projekt: Path) -> None:
    """Die beiden Versuche zur Historie aus „Ausprobieren“."""
    spezifikation = projekt / "openspec/specs/temperaturlogger/spec.md"
    text = spezifikation.read_text(encoding="utf-8")
    assert "28 °C" in text
    text = text.replace("28 °C", "30 °C").replace("req~SAF-0001~1", "req~SAF-0001~2")
    spezifikation.write_text(text, encoding="utf-8", newline="\n")
    repo.commit("Grenze")
    historie = _befehl(projekt, "python -m nachweis historie SAF-0001").stdout
    assert "Revision 1 → 2" in historie and "[-28 °C-]{+30 °C+}" in historie

    spezifikation.write_text(text.replace("req~USE-0001~1", "req~USE-0009~1"), encoding="utf-8", newline="\n")
    repo.commit("Umstellung")
    assert "(entfallen)" in _befehl(projekt, "python -m nachweis historie").stdout
    assert "`alt;neu` und `req~USE-0001;req~USE-0009`" in ANLEITUNG
    (projekt / "umstellung.csv").write_text("alt;neu\nreq~USE-0001;req~USE-0009\n", encoding="utf-8")
    einstellungen = projekt / "nachweis.toml"
    neu = 'umstellungen = ["umstellung.csv"]'
    assert f"`{neu}`" in ANLEITUNG
    einstellungen.write_text(
        einstellungen.read_text(encoding="utf-8").replace("umstellungen = []", neu), encoding="utf-8", newline="\n"
    )
    fortgefuehrt = _befehl(projekt, "python -m nachweis historie USE-0009").stdout
    assert "Kennung umgestellt: req~USE-0001 → req~USE-0009" in fortgefuehrt


# [utest~test_beispiel_rust_versuch~1->req~MAT-0016~1, req~KET-0015~2, req~KET-0016~1]
def test_beispiel_rust_versuch(tmp_path):
    """Die Versuche zu Verweisen aus „Ausprobieren“: ein Rust-Test, durchgefallen im Modul, dann mit „::“ im Verweis und mit
    einem Schreibfehler; zuletzt ein Verweis in einem Dateityp, den niemand liest."""
    projekt = tmp_path / "temperaturlogger"
    kopiere_beispiel(projekt)
    GitRepo(projekt).commit("Beispiel")
    assert _befehl(projekt, "python -m pytest --junitxml=ausgabe/junit.xml").returncode == 0
    vorlage = projekt / "ausprobieren/rust"
    rust = (vorlage / "alarm.rs").read_text(encoding="utf-8")
    bericht = ET.parse(vorlage / "nextest.xml").getroot()
    funktionen = {f.get("name", "").removeprefix("tests::") for f in bericht.iter("testcase")}
    assert funktionen == set(re.findall(r"#\[test\]\n    fn (\w+)", rust))  # der Bericht gehört zur Datei

    einstellungen = projekt / "nachweis.toml"
    alt, neu = 'junit = ["ausgabe/junit.xml"]', 'junit = ["ausgabe/junit.xml", "ausprobieren/rust/nextest.xml"]'
    text = einstellungen.read_text(encoding="utf-8")
    assert text.count(alt) == 1 and f"`{neu}`" in ANLEITUNG and "`ausprobieren/rust/alarm.rs` nach `tests/`" in ANLEITUNG
    einstellungen.write_text(text.replace(alt, neu), encoding="utf-8", newline="\n")
    ziel = projekt / "tests/alarm.rs"
    ziel.write_text(rust, encoding="utf-8", newline="\n")
    pruefen = _befehl(projekt, "python -m nachweis pruefen")
    assert pruefen.returncode == 0, pruefen.stdout + pruefen.stderr
    _befehl(projekt, "python -m nachweis matrix")
    zeile = _matrix(projekt)["req~SAF-0001"]
    assert "tests.alarm_ueber_28_grad – nicht bestanden" in zeile[4] and zeile[7] == "nicht erfüllt"

    assert "`tests.alarm_ueber_28_grad` durch `tests::alarm_ueber_28_grad`" in ANLEITUNG
    falsch = rust.replace("tests.alarm_ueber_28_grad", "tests::alarm_ueber_28_grad")
    ziel.write_text(falsch, encoding="utf-8", newline="\n")
    pruefen = _befehl(projekt, "python -m nachweis pruefen")
    nummer = 1 + falsch[: falsch.index("utest~")].count("\n")
    assert pruefen.returncode == 1 and f"tests/alarm.rs:{nummer}: Verweis „tests::alarm_ueber_28_grad“" in pruefen.stdout
    assert "Mit Punkten schreiben: tests.alarm_ueber_28_grad" in pruefen.stdout

    assert "dort `->` durch `=>`" in ANLEITUNG and rust.count("->req~") == 1
    ziel.write_text(rust.replace("->req~", "=>req~"), encoding="utf-8", newline="\n")
    pruefen = _befehl(projekt, "python -m nachweis pruefen")
    richtig = "[utest~<testname>~1->req~SAF-0001~1]"
    assert pruefen.returncode == 1 and f"wird nicht gelesen. Richtig: {richtig}\n" in pruefen.stdout
    assert f"tests/alarm.rs:{nummer}: " in pruefen.stdout and f"`{richtig}`" in ANLEITUNG
    ziel.unlink()

    zeile = "# [" + "utest~alarm_geprüft~1->req~SAF-0001~1, req~USE-0003~1]"
    assert f"`tests/alarm.rb` mit der Zeile `{zeile}`" in ANLEITUNG
    (projekt / "tests/alarm.rb").write_text(zeile + "\n", encoding="utf-8")
    pruefen = _befehl(projekt, "python -m nachweis pruefen")
    neu = 'weitere_dateitypen = [".rb"]'
    assert pruefen.returncode == 1 and "tests/alarm.rb:1: " in pruefen.stdout and f"{neu} ergänzen" in pruefen.stdout
    text = einstellungen.read_text(encoding="utf-8")
    assert text.count("weitere_dateitypen = []") == 1 and f"`{neu}`" in ANLEITUNG
    einstellungen.write_text(text.replace("weitere_dateitypen = []", neu), encoding="utf-8", newline="\n")
    assert _befehl(projekt, "python -m nachweis pruefen").returncode == 0
    _befehl(projekt, "python -m nachweis matrix")
    assert [_matrix(projekt)[k][7] for k in ("req~SAF-0001", "req~USE-0003")] == ["nicht geprüft"] * 2


# [utest~test_beispiel_offen_und_fehler~1->req~KET-0017~1, req~KET-0018~1]
def test_beispiel_offen_und_fehler(tmp_path):
    """Die Versuche zu fehlendem Beleg und Tippfehler aus „Ausprobieren“, mit der Ergebniszeile aus der Anleitung."""
    projekt = tmp_path / "temperaturlogger"
    kopiere_beispiel(projekt)
    GitRepo(projekt).commit("Beispiel")

    def zeilen() -> list[str]:
        pruefen = _befehl(projekt, "python -m nachweis pruefen")
        assert pruefen.returncode == 1 and f"`{pruefen.stdout.splitlines()[-1]}`" in ANLEITUNG, pruefen.stdout
        return pruefen.stdout.splitlines()

    assert "| Beide Messprotokolle `mp-01-*.toml` löschen |" in ANLEITUNG
    protokolle = list((projekt / "nachweis/nachweise").glob("mp-01-*.toml"))
    assert len(protokolle) == 2
    for protokoll in protokolle:
        protokoll.unlink()
    offen = zeilen()
    assert offen[-4:-1] == ["Offen (1 von 13 Anforderungen):", "  - ohne meas (1): FNC-0001", ""] and "Fehler (1):" not in offen

    assert "im Verweis `req~SEC-0001~1` durch `req~SEC-0010~1`" in ANLEITUNG
    code = projekt / "src/temperaturlogger.py"
    text = code.read_text(encoding="utf-8")
    assert text.count("req~SEC-0001~1") == 1
    code.write_text(text.replace("req~SEC-0001~1", "req~SEC-0010~1"), encoding="utf-8", newline="\n")
    nummer = 1 + text[: text.index("req~SEC-0001~1")].count("\n")
    assert zeilen()[-8:-1] == [
        "Fehler (1):", f"  - src/temperaturlogger.py:{nummer}: Verweis auf req~SEC-0010~1 – diese Anforderung gibt es nicht", "",
        "Offen (2 von 13 Anforderungen):", "  - ohne meas (1): FNC-0001", "  - ohne impl (1): SEC-0001", "",
    ]


# [itest~test_beispiel_mutationslauf~1->req~EIN-0007~7]
def test_beispiel_mutationslauf(tmp_path):
    projekt = tmp_path / "temperaturlogger"
    shutil.copytree(BEISPIEL, projekt)
    repo = GitRepo(projekt)
    _git(repo, "git add -A")
    _git(repo, 'git commit -m "Anforderungen, Umsetzung und Nachweise"')

    # 6. Mutation
    lauf = _mutmut(projekt, "mutmut run")
    assert lauf.returncode == 0, lauf.stdout + lauf.stderr
    vermerk = _befehl(projekt, "python -m nachweis mutation")
    assert vermerk.returncode == 0, vermerk.stdout + vermerk.stderr
    assert "req~SAF-0001~1: 1 von 1 erkannt (gesamte Testsuite)" in vermerk.stdout
    _git(repo, "git add nachweis/nachweise/mutation.json")
    _git(repo, 'git commit -m "Mutationsvermerk"')
    assert repo.git("status", "--porcelain") == "", "mutants/ steht in der .gitignore"

    # Der nächste Lauf wie in Schritt 2
    tests = _befehl(projekt, "python -m pytest --junitxml=ausgabe/junit.xml")
    assert tests.returncode == 0, tests.stdout + tests.stderr
    ci = _befehl(projekt, "python -m nachweis ci")
    assert ci.returncode == 0, ci.stdout + ci.stderr
    assert _zusammenfassung() in ci.stdout, "der Vermerk ändert kein Ergebnis"
    zeilen = _matrix(projekt)
    mit_code = {kennungen.ohne_revision(k) for k in _umgesetzt()}
    assert "req~SAF-0001" in mit_code and zeilen["req~SAF-0001"][7] == "erfüllt"
    for kennung, zeile in zeilen.items():
        if kennung in mit_code:
            assert re.match(rf"(\d+) von \1 erkannt \({mutation.TESTSUITE}, Lauf vom ", zeile[10]), zeile[10]
        else:
            assert zeile[10] == "", kennung


# [itest~test_beispiel_zeigt_jeden_abschluss~1->req~EIN-0007~7]
def test_beispiel_zeigt_jeden_abschluss():
    anforderungen = _anforderungen()
    je_kennung = {a.kennungen[0]: a for a in anforderungen}
    assert all(len(a.teile.verbindlichkeit) == 1 for a in anforderungen)  # alle im Feldformat
    assert kennungen.pruefe(anforderungen) == []
    ober = [k for k, a in je_kennung.items() if kennungen.NEEDS_TEILE in a.teile.needs]
    assert ober == ["req~USE-0002~1"]
    assert [k for k, a in je_kennung.items() if a.teil_von == ober[0]] == ["req~USE-0003~1", "req~USE-0004~1"]
    assert _begruendet() == ["req~PFM-0001~1"] and je_kennung["req~PFM-0001~1"].stufe == "SHOULD"
    offen_gelassen = [k for k, a in je_kennung.items() if a.stufe == "MAY" and k not in _umgesetzt()]
    assert offen_gelassen == ["req~USE-0001~1"]
    assert [k for k, a in je_kennung.items() if a.intern] == ["req~MNT-0001~1"]
    assert "req~INF-0001~1" in je_kennung  # der Bestandteil, siehe test_beispiel_mit_bestandteil


# [itest~test_beispiel_bleibt_ausserhalb_der_eigenen_nachweiskette~1->req~EIN-0007~7]
def test_beispiel_bleibt_ausserhalb_der_eigenen_nachweiskette():
    konfig = pruefung.lies_konfiguration(REPO)
    assert not any(q == "beispiel" or q.startswith("beispiel/") for q in konfig.quellen)
    eigene = {k for a in kennungen.sammle(REPO / konfig.spezifikationen) for k in a.kennungen}
    beispiel = {k for a in kennungen.sammle(BEISPIEL / "openspec/specs") for k in a.kennungen}
    assert eigene and beispiel and not eigene & beispiel


# [itest~test_beispiel_mit_kennungen_aus_der_standardlegende~1->req~EIN-0007~7]
def test_beispiel_mit_kennungen_aus_der_standardlegende():
    konfig = pruefung.lies_konfiguration(BEISPIEL)
    standard = tomllib.loads(grundausstattung.vorlage("nachweis.toml"))["kuerzel"]
    assert konfig.legende is not None and konfig.legende.bereiche == standard
    anforderungen = kennungen.sammle(BEISPIEL / "openspec/specs")
    assert kuerzel.pruefe_legende(konfig.legende, BEISPIEL / "nachweis.toml") == []
    assert kuerzel.pruefe_kurznamen(anforderungen, konfig.legende) == []
    bereiche = {a.kennungen[0]: kuerzel.bereich(a.kennungen[0], konfig.legende.bereiche) for a in anforderungen}
    assert bereiche["req~SAF-0001~1"] == "Safety" and set(bereiche.values()) == set(standard.values())


def stueckliste() -> dict[str, dict]:
    with (BEISPIEL / "bestandteile.toml").open("rb") as f:
        return {b["name"]: b for b in tomllib.load(f)["bestandteil"]}


# [itest~test_beispiel_mit_bestandteil~1->req~EIN-0007~7]
def test_beispiel_mit_bestandteil(tmp_path):
    sensormodul = stueckliste()["sensormodul"]
    assert sensormodul["version"] == "2.1.0" and sensormodul["pruefzeugnis"].endswith("/pruefzeugnis.json")

    (inspektion,) = [n for n in manuell.lies(BEISPIEL / "nachweis/nachweise") if n.kennung == "req~INF-0001~1"]
    assert inspektion.methode == "inspektion" and inspektion.urteil == manuell.BESTANDEN
    assert inspektion.version == "sensormodul 2.1.0"
    with (BEISPIEL / "nachweis/nachweise" / "in-02-sensormodul.toml").open("rb") as f:
        anhaenge = tomllib.load(f)["anhaenge"]
    assert anhaenge == ["in-02-sensormodul-pruefzeugnis.json", "in-02-sensormodul-pruefzeugnis.pdf"]
    assert all((BEISPIEL / "nachweis/nachweise" / a).is_file() for a in anhaenge)

    # Der Bericht stammt aus nachweis 1.4.0 und bleibt in Formatversion 1; sichte liest ihn weiter.
    assert pruefzeugnis.lies(BEISPIEL / BESTANDTEIL)["format"] == 1
    sichte = _befehl(BEISPIEL, f"python -m nachweis sichte {BESTANDTEIL}")
    assert sichte.returncode == 0, sichte.stdout + sichte.stderr
    assert "· Format 1\n" in sichte.stdout
    assert f"Prüfsumme: passt ({sensormodul['pruefsumme']})" in sichte.stdout
    assert "Abnahmefähig: ja\n" in sichte.stdout and "Offen: keine\n" in sichte.stdout

    # Gegenprobe wie im README unter „Ausprobieren“: von Hand geändert, passt die Prüfsumme nicht mehr.
    daten = pruefzeugnis.lies(BEISPIEL / BESTANDTEIL)
    daten["anforderungen"][0]["ergebnis"] = "nicht erfüllt"
    pruefzeugnis.schreibe(daten, tmp_path / "geaendert.json")
    geaendert = subprocess.run(
        [sys.executable, "-m", "nachweis", "sichte", str(tmp_path / "geaendert.json")],
        env=_umgebung(), capture_output=True, text=True, encoding="utf-8",
    )
    assert geaendert.returncode == 1 and "Prüfsumme: passt NICHT" in geaendert.stdout


def test_beispiel_im_skill_passt_zum_bericht_des_bestandteils():
    """Die Beispiel-Zusammenfassung im Skill ist aus diesem Bericht erzeugt; ändert er sich, zieht sie mit."""
    daten = pruefzeugnis.lies(BEISPIEL / BESTANDTEIL)
    sichtung = pruefzeugnis.sichte(daten)
    assert sichtung.passt and "Abnahmefähig: ja" in sichtung.zeilen and "Offen: keine" in sichtung.zeilen
    skill = grundausstattung.skill()
    beispiel = skill[skill.index("Beispiel – das Prüfzeugnis des Sensormoduls"):skill.index("## Befehle")]
    sensormodul = stueckliste()["sensormodul"]
    assert sensormodul["pruefsumme"] == daten["pruefsumme"]
    assert f"Bestandteil:              sensormodul {sensormodul['version']} (Commit {daten['stand']['commit']}, " \
        f"kein Tag)" in beispiel
    # Formatversion 1 kennt keinen Tag: Die Version der Stückliste ist nicht belegt.
    assert "(Tag nicht im Bericht, Formatversion 1)" in sichtung.zeilen[2]
    assert "Stückliste:               weicht ab: Version nicht belegt" in beispiel
    assert f"Auffälligkeiten:          Bericht nennt keinen Tag (Formatversion 1, erzeugt mit {daten['erzeugt_mit']})" in beispiel
