"""Referenztests: Jedes Dokument und die Ausgabe jedes Befehls gleichen der geprüften Vorlage unter ``tests/referenz/``.

So fällt jede Änderung an Text und Layout auf, gewollt oder nicht (#24). Grundlage ist das Beispielprojekt in zwei
Zuständen: ``abnahme`` ist der abnahmefähige Stand aus seiner Anleitung, ``aenderung`` steckt mitten in der nächsten
Änderung, mit offenen Anforderungen, gescheitertem Test, überfälligen Klärungen und nicht committeter Datei. Dazu
kommt ``anfang``, ein winziges Projekt ohne Baseline und mit Fehlern in Einstellungen und Klärungsliste.

Fest sind Datum, Uhrzeit, Version des Werkzeugs und Commit-Nummern. Ändert sich eine Ausgabe gewollt:

    python -m pytest tests/test_referenz.py --referenz-neu

Der Unterschied unter ``tests/referenz/`` gehört dann in denselben Pull Request und wird dort gelesen.
"""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from abbild import abbild
from hilfen import BEISPIEL, GitRepo, anforderung_neu, kopiere_beispiel, spec_md
from nachweis import __main__, generator, pruefung, stand

REPO = Path(__file__).resolve().parents[1]
REFERENZ = Path(__file__).resolve().parent / "referenz"
MEZ = dt.timezone(dt.timedelta(hours=1))
SPEZIFIKATION = "openspec/specs/temperaturlogger/spec.md"
VERMERK = "nachweis/nachweise/mutation.json"
HOECHSTENS = 60  # Zeilen Unterschied je Datei in der Fehlermeldung

FREIGABE = """baseline = "baseline/1.0"
commit = "{commit}"
datum = 2026-12-05
freigegeben_von = "M. Muster, Muster GmbH"
dokument = "baseline-1.0-unterschrieben.pdf"
"""
NEUE_ANFORDERUNG = """
### Requirement: Kopplung nur mit Bestätigung
`req~SEC-0002~1`

Verbindlichkeit: MUST

Das Gerät koppelt sich mit einem anderen Gerät erst, wenn der Nutzer das bestätigt:

- am Gerät mit der Taste oder
- in der App → „Koppeln“.

Needs: impl, negtest

#### Scenario: Ohne Bestätigung
- **WHEN** ein fremdes Gerät die Kopplung anfragt und niemand sie bestätigt
- **THEN** bleibt es ungekoppelt
"""
VORSCHLAG = """# Höhere Grenze

## Why

Im Sommer löst der Alarm in Lagerräumen zu früh aus.
"""
# Höher als eine Seite: Die Tabellenzeile muss sich teilen.
LANGE_FRAGE = " ".join(f"Gilt die neue Grenze auch in Lagerraum {n}?" for n in range(1, 121))
KLAERUNG = f"| K-006 | Frage | {LANGE_FRAGE} | SAF-0001 | Beispiel Entwicklung | 2027-01-15 | offen | |\n"
ANFANG = """[trace]
spezifikationen = "openspec/specs"
quellen = ["openspec/specs", "src", "tests"]

[matrix]
junit = ["ausgabe/junit.xml"]
nachweise = "nachweise"
ausgabe = "ausgabe"
titel = "Nachweismatrix"

[projekt]
name = "Schalter"
auftraggeber = "Muster GmbH"
auftragnehmer = "Muster GmbH"
freigaben = "freigaben"
logo_auftraggeber = "logo-fehlt.png"

[pruefzeugnis]
einzelheiten = "ja"

[klaerungen]
datei = "klaerungen.md"
"""


@dataclass
class Projekt:
    """Ein Zustand des Beispielprojekts mit festem Zeitpunkt; ``commits`` ordnet echten Nummern feste zu."""

    name: str
    repo: GitRepo
    jetzt: dt.datetime
    junit: str
    commits: dict[str, str] = field(default_factory=dict)

    @property
    def wurzel(self) -> Path:
        return self.repo.wurzel

    def commit(self, nachricht: str) -> str:
        """Committet alles und gibt die feste Nummer zurück."""
        return self.merke(self.repo.commit(nachricht))

    def merke(self, commit: str) -> str:
        """111…, 222…, …: So hängt keine Nummer in den Vorlagen am Inhalt des Beispiels."""
        self.commits[commit] = fest = f"{len(self.commits) + 1:x}" * 40
        return fest


def _junit(gescheitert: tuple[str, ...] = (), uebersprungen: tuple[str, ...] = (), tests: Path = BEISPIEL / "tests") -> str:
    """Testergebnisse ohne Testlauf: Zeiten und Rechnername wären sonst jedes Mal andere."""
    faelle = []
    for datei in sorted(tests.glob("test_*.py")):
        for name in re.findall(r"^def (test_\w+)", datei.read_text(encoding="utf-8"), re.MULTILINE):
            inhalt = '<failure message="falsch"/>' if name in gescheitert else "<skipped/>" if name in uebersprungen else ""
            faelle.append(f'<testcase classname="tests.{datei.stem}" name="{name}">{inhalt}</testcase>')
    return f'<testsuites><testsuite name="pytest" timestamp="2026-12-05T10:00:00+01:00">{"".join(faelle)}</testsuite></testsuites>'


def _mutationsbericht(quelltext: str) -> dict:
    """Bericht im offenen Format: je Stelle ein erkannter Mutant, einer ohne Test und einige überlebende."""
    mutanten = []
    for nummer, zeile in enumerate(quelltext.splitlines(), 1):
        if "return" in zeile:
            for nr, zustand in enumerate(["Killed", "NoCoverage", *["Survived"] * 6], 1):
                ort = {"start": {"line": nummer, "column": 5}, "end": {"line": nummer, "column": len(zeile) + 1}}
                mutanten.append({"id": f"{nummer}-{nr}", "mutatorName": "Probe", "replacement": f"return {nr}", "status": zustand, "location": ort})
    return {
        "schemaVersion": "1.7", "thresholds": {"high": 80, "low": 60}, "framework": {"name": "Probe", "version": "1.0"},
        "files": {"src/temperaturlogger.py": {"language": "python", "source": quelltext, "mutants": mutanten}},
    }


def _abnahmefaehig(ordner: Path) -> Projekt:
    ziel = ordner / "temperaturlogger"
    kopiere_beispiel(ziel)
    (ziel / "README.md").unlink()  # steht in keinem Dokument, und der Umzug nennt sonst jede ihrer Zeilen mit einem Pfad
    p = Projekt("abnahme", GitRepo(ziel), dt.datetime(2026, 12, 7, 9, 30, tzinfo=MEZ), _junit())
    freigegeben = p.commit("Anforderungen, Umsetzung und Nachweise")
    p.repo.schreibe("nachweis/freigaben/baseline-1.0-unterschrieben.pdf", "unterschrieben\n")
    p.repo.schreibe("nachweis/freigaben/baseline-1.0.toml", FREIGABE.format(commit=freigegeben[:12]))
    p.commit("Freigabe baseline/1.0")
    p.repo.git("tag", "-a", "baseline/1.0", "-m", "Freigabe", "HEAD~1")
    p.repo.git("tag", "-a", "v1.0.0", "-m", "Version")
    return p


def _ersetze(text: str, *paare: tuple[str, str]) -> str:
    for alt, neu in paare:
        assert text.count(alt) == 1, f"steht nicht genau einmal im Beispiel: {alt}"
        text = text.replace(alt, neu)
    return text


def _in_aenderung(ordner: Path) -> Projekt:
    p = _abnahmefaehig(ordner)
    p.name, p.jetzt = "aenderung", dt.datetime(2027, 2, 1, 14, 5, tzinfo=MEZ)
    p.junit = _junit(("test_gruen_ohne_alarm",), ("test_rot_vom_sensor_bis_zur_leuchte",))
    datei = p.wurzel / SPEZIFIKATION
    text = _ersetze(
        datei.read_text(encoding="utf-8"),
        ("`req~SAF-0001~1`\n", "`req~SAF-0001~2`\n\nÄnderungsgrund: Im Sommer zu viele Alarme, siehe K-001.\n"),
        ("Temperatur 28 °C überschreitet, löst das Gerät einen Alarm aus", "Temperatur 30 °C überschreitet, löst das Gerät sofort einen Alarm aus"),
        ("trägt ein dauerhaft angebrachtes Typenschild", "trägt ein fest angebrachtes Typenschild"),
        ("Kundenkennung: LH-1.2", "Kundenkennung: LH-1"),
        ("`req~INF-0001~1`\n\nVerbindlichkeit: MUST\n", "`req~INF-0001~1`\n\nVerbindlichkeit: MUST\n\nSichtbarkeit: intern\n"),
        ("`req~USE-0005~1`\n\nVerbindlichkeit: SHOULD\n", "`req~USE-0005~1`\n\nVerbindlichkeit: SHOULD\n\nTeil von: `req~USE-0002~1`\n"),
    )
    entfallen = re.search(r"### Requirement: Anzeige in Fahrenheit\n.*?(?=### Requirement: )", text, re.DOTALL)
    p.repo.git("switch", "-q", "-c", "hoehere-grenze")
    datei.write_text(text.replace(entfallen.group(0), "") + NEUE_ANFORDERUNG, encoding="utf-8", newline="\n")
    archiv = "openspec/changes/archive/2026-12-14-hoehere-grenze"
    p.repo.schreibe(f"{archiv}/proposal.md", VORSCHLAG)
    alarm = re.search(r"### Requirement: Alarm bei Übertemperatur\n.*?(?=### Requirement: )", text, re.DOTALL)
    delta = f"## ADDED Requirements\n{NEUE_ANFORDERUNG}\n## MODIFIED Requirements\n\n{alarm.group(0)}\n## REMOVED Requirements\n\n{entfallen.group(0)}"
    p.repo.schreibe(f"{archiv}/specs/temperaturlogger/spec.md", delta)
    liste = p.wurzel / "nachweis/klaerungen.md"
    liste.write_text(liste.read_text(encoding="utf-8") + KLAERUNG, encoding="utf-8", newline="\n")
    begriffe = p.wurzel / "nachweis/glossar.md"
    begriffe.write_text(_ersetze(
        begriffe.read_text(encoding="utf-8"),
        ("zeigt ohne Ton an", "zeigt mit einem Ton an"), ("SAF-0001, USE-0004, LH-1.1", "SAF-0001, USE-0004, SEC-0002, LH-1.1"),
        ("| Messwert | Eine gemessene Temperatur in Grad Celsius. | | |", "| Übertemperatur | Mehr als 30 °C. | zu heiß | |"),
    ), encoding="utf-8", newline="\n")
    p.commit("Grenze auf 30 °C\n\nCo-Authored-By: E. Entwicklung <e@example.invalid>")
    p.repo.git("switch", "-q", "main")
    p.repo.git("merge", "-q", "--no-ff", "-m", "Merge pull request #7 from muster/hoehere-grenze\n\nHöhere Grenze", "hoehere-grenze")
    p.merke(p.repo.git("rev-parse", "HEAD").strip())
    p.repo.schreibe("notizen.txt", "nicht committet\n")
    return p


def _am_anfang(ordner: Path) -> Projekt:
    p = Projekt("anfang", GitRepo(ordner / "schalter"), dt.datetime(2026, 12, 7, 9, 30, tzinfo=MEZ), "")
    p.repo.schreibe("nachweis.toml", ANFANG)
    p.repo.schreibe(".gitignore", "ausgabe/\n")
    p.repo.schreibe("openspec/specs/schalter/spec.md", spec_md(anforderung_neu("req~FNC-0001~1", "Schalten"), name="schalter"))
    p.repo.schreibe("src/schalter.py", "# [impl" + "->req~FNC-0001~1]\ndef schalte():\n    return True\n")
    p.repo.schreibe("tests/test_schalter.py", "# [utest" + "~test_schaltet~1->req~FNC-0001~1]\ndef test_schaltet():\n    pass\n")
    p.repo.schreibe("klaerungen.md", "# Klärungen\n\n| Nr | Art | Punkt |\n|---|---|---|\n| K-001 | Frage | Welche Farbe? |\n")
    doppelt = '<testcase classname="mutants.tests.test_schalter" name="test_schaltet"/>'  # ergibt den Hinweis „übergangen“
    p.junit = _junit(tests=p.wurzel / "tests").replace("</testsuite>", f"{doppelt}</testsuite>")
    p.commit("Erster Stand")
    return p


def _kopie(p: Projekt, name: str, ordner: Path) -> Projekt:
    """Eigener Stand für Tests, die das Projekt verändern."""
    shutil.copytree(p.wurzel, ordner / "temperaturlogger")
    return replace(p, name=name, repo=GitRepo(ordner / "temperaturlogger"), commits=dict(p.commits))


BAU = {"abnahme": _abnahmefaehig, "aenderung": _in_aenderung, "anfang": _am_anfang}


@pytest.fixture(scope="module")
def zustaende(tmp_path_factory):
    """Die Zustände, je einmal gebaut. Hier läuft kein Code von nachweis: Ein Mutationslauf ordnet Code dem Test zu,
    der ihn ausführt, und das soll jeder Test sein, nicht nur der erste."""
    fertig: dict[str, Projekt] = {}
    with pytest.MonkeyPatch.context() as m:
        for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
            m.setenv(name, "2026-12-05T10:00:00+01:00")

        def hole(name: str) -> Projekt:
            if name not in fertig:
                fertig[name] = BAU[name](tmp_path_factory.mktemp(name))
            return fertig[name]

        yield hole


class Lauf:
    """Führt Befehle in einem Zustand aus und sammelt, was sie ausgeben und schreiben."""

    def __init__(self, projekt: Projekt, monkeypatch, capsys) -> None:
        self.projekt, self.capsys = projekt, capsys
        (projekt.wurzel / VERMERK).unlink(missing_ok=True)
        self.ausgaben: dict[str, str] = {}
        ausgabe = projekt.wurzel / "ausgabe"
        shutil.rmtree(ausgabe, ignore_errors=True)
        ausgabe.mkdir()
        (ausgabe / "junit.xml").write_text(projekt.junit, encoding="utf-8")
        monkeypatch.chdir(projekt.wurzel)
        monkeypatch.setenv("NACHWEIS_CACHE", os.environ.get("NACHWEIS_CACHE") or str(REPO / ".cache"))
        for modul in [m for name, m in sys.modules.items() if name.startswith("nachweis") and hasattr(m, "__version__")]:
            monkeypatch.setattr(modul, "__version__", "0.0.0")
        uhr = SimpleNamespace(
            datetime=SimpleNamespace(now=lambda: SimpleNamespace(astimezone=lambda: projekt.jetzt)),
            date=SimpleNamespace(today=projekt.jetzt.date),
        )
        for modul in (stand, generator, pruefung):
            monkeypatch.setattr(modul, "dt", uhr)
        echt = stand.git_lauf
        monkeypatch.setattr(stand, "git_lauf", lambda wurzel: self._mit_festen_nummern(echt(wurzel)))

    def _mit_festen_nummern(self, lauf):
        def ersetze(text: str, paare) -> str:
            for von, nach in paare:
                text = re.sub(rf"\b{von[:12]}(?:{von[12:]})?\b", lambda t: nach[:len(t.group(0))], text)
            return text

        hin = list(self.projekt.commits.items())
        zurueck = [(b, a) for a, b in hin]

        def fest(args: list[str]) -> subprocess.CompletedProcess[str]:
            r = lauf([ersetze(a, zurueck) for a in args])
            return subprocess.CompletedProcess(r.args, r.returncode, ersetze(r.stdout, hin), r.stderr)

        return fest

    def befehl(self, *argumente: str, ablage: str = "") -> None:
        self.capsys.readouterr()
        code = __main__.main(list(argumente))
        aus, fehler = self.capsys.readouterr()
        text = f"$ python -m nachweis {' '.join(argumente)}\n{aus}"
        text += f"== Fehlerausgabe\n{fehler}" if fehler else ""
        self.ausgaben[f"konsole-{ablage or argumente[0]}.txt"] = self._ohne_ordner(text) + f"== Rückgabewert {code}\n"

    def _ohne_ordner(self, text: str) -> str:
        for ordner in (self.projekt.wurzel, self.projekt.wurzel.resolve()):
            text = text.replace(str(ordner), "<Projekt>").replace(ordner.as_posix(), "<Projekt>")
        text = re.sub(r"<Projekt>\S*", lambda t: t.group(0).replace("\\", "/"), text)
        # OpenFastTrace benennt Umsetzungsverweise mit einer Prüfzahl, die unter Windows anders ausfällt.
        return re.sub(r"\b(impl~[A-Z]+-\d+-)\d+(~\d+)", r"\1<Zahl>\2", text)

    def datei(self, name: str) -> None:
        pfad = self.projekt.wurzel / "ausgabe" / name
        if not pfad.is_file():
            self.ausgaben[f"{name}.txt"] = "nicht erzeugt\n"
            return
        if pfad.suffix == ".pdf":
            self.ausgaben[f"{name}.txt"] = abbild(pfad)
            return
        roh = pfad.read_bytes().decode("utf-8")
        marke = "mit" if roh.startswith("\ufeff") else "ohne"
        ende = "CRLF" if "\r\n" in roh else "LF"
        self.ausgaben[f"{name}.txt"] = f"{marke} BOM, Zeilenende {ende}\n" + roh.lstrip("\ufeff").replace("\r\n", "\n")


@pytest.fixture
def lauf(zustaende, monkeypatch, capsys):
    return lambda zustand: Lauf(zustaende(zustand) if isinstance(zustand, str) else zustand, monkeypatch, capsys)


@pytest.fixture
def vergleiche(request):
    def tue(l: Lauf) -> None:
        ordner = REFERENZ / l.projekt.name
        if request.config.getoption("--referenz-neu"):
            ordner.mkdir(parents=True, exist_ok=True)
            for name, text in l.ausgaben.items():
                (ordner / name).write_text(text, encoding="utf-8", newline="\n")
            return
        meldungen = []
        for name, text in l.ausgaben.items():
            datei = ordner / name
            soll = datei.read_text(encoding="utf-8") if datei.is_file() else ""
            if text != soll:
                zeilen = list(difflib.unified_diff(soll.splitlines(), text.splitlines(), "Referenz", "jetzt", lineterm="", n=1))
                rest = len(zeilen) - HOECHSTENS
                meldungen.append("\n".join([f"{l.projekt.name}/{name}", *zeilen[:HOECHSTENS], *([f"… {rest} weitere Zeilen"] if rest > 0 else [])]))
        assert not meldungen, (
            "\n\n".join(meldungen) + "\n\nGewollt? Dann: python -m pytest tests/test_referenz.py --referenz-neu, und den Unterschied "
            "unter tests/referenz/ im Pull Request lesen."
        )

    return tue


jeder = pytest.mark.parametrize("zustand", list(BAU))


# [utest~test_referenz_freigabedokument~1->req~ABN-0001~2, req~ABN-0003~2, req~ABN-0012~1]
@jeder
def test_referenz_freigabedokument(lauf, vergleiche, zustand):
    l = lauf(zustand)
    baseline = {"abnahme": "1.0", "aenderung": "1.1", "anfang": "0.1"}[zustand]
    l.befehl("freigabe", "--baseline", f"baseline/{baseline}")
    l.datei(f"freigabe-baseline-{baseline}.pdf")
    vergleiche(l)


# [utest~test_referenz_abnahmeprotokoll_matrix_und_pruefzeugnis~1->req~ABN-0005~3, req~MAT-0006~8, req~PRZ-0005~5, req~PRZ-0004~5]
@jeder
def test_referenz_abnahmeprotokoll_matrix_und_pruefzeugnis(lauf, vergleiche, zustand):
    l = lauf(zustand)
    l.befehl("abnahme")
    for name in ("abnahmeprotokoll.pdf", "nachweismatrix.pdf", "nachweismatrix.csv", "pruefzeugnis.pdf"):
        l.datei(name)
    l.befehl("sichte", "ausgabe/pruefzeugnis.json")
    vergleiche(l)


# [utest~test_referenz_matrix_mit_mutationsvermerk~1->req~MUT-0010~1, req~MUT-0014~1]
def test_referenz_matrix_mit_mutationsvermerk(lauf, vergleiche, zustaende, tmp_path):
    p = _kopie(zustaende("abnahme"), "mutation", tmp_path)
    datei = p.wurzel / "nachweis.toml"
    datei.write_text(_ersetze(datei.read_text(encoding="utf-8"), ('mutmut = ["mutants"]', "mutmut = []")), encoding="utf-8", newline="\n")
    p.commit("Mutationsergebnisse nur aus Berichten")
    l = lauf(p)
    quelltext = (p.wurzel / "src/temperaturlogger.py").read_text(encoding="utf-8")
    p.repo.schreibe("ausgabe/mutationsbericht.json", json.dumps(_mutationsbericht(quelltext)))
    l.befehl("mutation", "--bericht", "ausgabe/mutationsbericht.json")
    l.befehl("matrix")
    l.datei("nachweismatrix.pdf")
    l.datei("nachweismatrix.csv")
    vergleiche(l)


# [utest~test_referenz_klaerungen~1->req~KLA-0006~1, req~KLA-0007~1]
@jeder
def test_referenz_klaerungen(lauf, vergleiche, zustand):
    l = lauf(zustand)
    l.befehl("klaerungen")
    l.datei("klaerungen.pdf")
    vergleiche(l)


# [utest~test_referenz_historie~1->req~HIS-0006~1, req~HIS-0007~1, req~HIS-0008~1]
@jeder
def test_referenz_historie(lauf, vergleiche, zustand):
    l = lauf(zustand)
    l.befehl("historie")
    l.datei("aenderungsprotokoll.pdf")
    l.datei("aenderungsprotokoll.csv")
    vergleiche(l)


# [utest~test_referenz_vergleich~1->req~VGL-0003~1, req~VGL-0008~1]
@jeder
def test_referenz_vergleich(lauf, vergleiche, zustand):
    """„aenderung“ zeigt jede Markierung; in den beiden anderen Zuständen gibt es keinen Unterschied und kein Dokument."""
    l = lauf(zustand)
    l.befehl("vergleich", *([] if zustand == "anfang" else ["baseline/1.0"]))
    l.datei("vergleich.pdf")
    l.befehl("vergleich", "HEAD~1", "HEAD", "--nur-geaenderte", ablage="vergleich-nur-geaenderte")
    vergleiche(l)


# [utest~test_referenz_pruefen_matrix_und_kennung~1->req~KET-0012~1]
@jeder
def test_referenz_pruefen_matrix_und_kennung(lauf, vergleiche, zustand):
    l = lauf(zustand)
    l.befehl("pruefen")
    l.befehl("matrix", "--streng")
    l.befehl("kennung", "SEC")
    vergleiche(l)


# [utest~test_referenz_umziehen~1->req~EIN-0018~1]
def test_referenz_umziehen(lauf, vergleiche, zustaende, tmp_path):
    """Dreimal: Umzug, zweiter Aufruf ohne Commit (abgelehnt), dritter nach dem Commit (nichts mehr zu tun)."""
    p = _kopie(zustaende("abnahme"), "einrichten", tmp_path)
    l = lauf(p)
    l.befehl("umziehen", "--ordner", "belege")
    l.befehl("umziehen", "--ordner", "belege", ablage="umziehen-ohne-commit")
    p.commit("Umzug")
    l.befehl("umziehen", "--ordner", "belege", ablage="umziehen-erneut")
    vergleiche(l)


# [utest~test_referenz_init~1->req~EIN-0005~5]
def test_referenz_init(lauf, vergleiche, zustaende, tmp_path):
    """In einem leeren Projekt; der zweite Aufruf lässt alles stehen."""
    l = lauf(replace(zustaende("abnahme"), name="einrichten", repo=GitRepo(tmp_path / "neu")))
    l.befehl("init")
    l.befehl("init", ablage="init-erneut")
    vergleiche(l)


def test_referenz_angaben_der_kommandozeile(vergleiche):
    """Jeder Befehl mit jeder Angabe, ihrer Vorgabe und ihrem Hilfetext. Nicht der Text von ``--help``: Dessen Umbruch
    hängt an der Version von Python und an der Breite des Fensters."""
    merkmale = {"dest": "Ziel", "nargs": "Anzahl", "default": "Vorgabe", "metavar": "Platzhalter"}

    def angabe(a: argparse.Action) -> str:
        art = type(a).__name__.strip("_").removesuffix("Action")
        werte = [f"{wort} {getattr(a, k)}" for k, wort in merkmale.items() if getattr(a, k) not in (None, False)]
        pflicht = ["Pflicht"] if a.option_strings and a.required else []  # ohne -- sagt es die Anzahl
        return f"  {' '.join(a.option_strings) or a.dest} [{', '.join([art, *werte, *pflicht])}]\n    {a.help}\n"

    ganz = __main__.parser()
    version, befehle = [a for a in ganz._actions if a.dest != "help"]
    hilfe = {a.dest: a.help for a in befehle._choices_actions}
    text = f"{ganz.prog}: {ganz.description}\n  {version.option_strings[0]}: {version.version.replace(__main__.__version__, '0.0.0')}\n"
    text += f"  {befehle.dest}{', Pflicht' if befehle.required else ''}\n"
    for name, unter in befehle.choices.items():
        text += f"\n{name}: {hilfe[name]}\n" + "".join(angabe(a) for a in unter._actions if a.dest != "help")
    vergleiche(SimpleNamespace(projekt=SimpleNamespace(name="kommandozeile"), ausgaben={"angaben.txt": text}))
