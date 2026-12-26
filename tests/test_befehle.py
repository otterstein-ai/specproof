"""Die Befehle im Ganzen: Jede Angabe der Kommandozeile kommt dort an, wo sie wirkt, und die Ausgabe steht im Wortlaut.

Ergänzt die Referenztests (``test_referenz.py``) um Angaben und Fälle, die im Beispielprojekt nicht vorkommen (#24).
OpenFastTrace ist vorgetäuscht, Git echt. Die Befehle laufen nie im Ordner des Projekts: Ein vergessenes ``--wurzel``
und ein Pfad relativ zum falschen Ordner fallen so auf."""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import pytest

from hilfen import anforderung_neu, pdf_text, spec_md
from nachweis import __main__, __version__, ablauf, generator, grundausstattung, historie, matrix, mutation, oft, satz
from nachweis.__main__ import main
from test_generator import ASPEC
from test_pruefung import falsches_oft

EINSTELLUNGEN = (
    '[matrix]\njunit = ["rot.xml"]\nnachweise = "nachweise"\n\n[projekt]\nname = "Logger"\nfreigaben = "freigaben"\n'
)
OHNE_LOGO = 'logo_auftraggeber = "fehlt.png"\n'
LOGO_FEHLT = "  Gestaltung der Dokumente: „logo_auftraggeber“: Logo „fehlt.png“ nicht gefunden – die Dokumente entstehen ohne diese Angabe\n"


def junit_xml(inhalt: str = "") -> str:
    return f'<testsuite timestamp="2026-12-04T10:00:00"><testcase classname="t" name="test_alarm">{inhalt}</testcase></testsuite>'


@pytest.fixture
def wurzel(git_repo, tmp_path, monkeypatch) -> Path:
    """Zwei Anforderungen und zwei Baselines ohne Freigabedatensatz, was die Prüfung bemängelt. Das Testergebnis aus
    nachweis.toml ist rot."""
    git_repo.schreibe("nachweis.toml", EINSTELLUNGEN)
    git_repo.schreibe(".gitignore", "ausgabe/\n")
    git_repo.schreibe("rot.xml", junit_xml("<failure/>"))
    git_repo.schreibe("openspec/specs/t/spec.md", spec_md(
        anforderung_neu("req~alarm~1", "Alarm"), anforderung_neu("req~genau~1", "Genauigkeit", needs="meas"), name="t",
    ))
    git_repo.commit()
    git_repo.tag("baseline/1.0")
    git_repo.schreibe("notiz.txt", "zweiter Stand")
    git_repo.commit()
    git_repo.tag("baseline/1.1")
    (tmp_path / "gruen.xml").write_text(junit_xml(), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(oft, "hole", lambda ordner: Path("oft"))
    antworte = falsches_oft(ASPEC, "ok - 2 total", 0)
    monkeypatch.setattr(oft, "fuehre_aus", lambda programm, args, ordner: antworte(args))
    return git_repo.wurzel


def commit(wurzel: Path) -> str:
    return subprocess.run(
        ["git", "rev-parse", "--short=12", "HEAD"], cwd=wurzel, capture_output=True, text=True, encoding="utf-8", check=True
    ).stdout.strip()


ANGABEN = ("--junit", "gruen.xml", "--baseline", "baseline/1.0", "--ausgabe", "aus")
GRUEN = "1 erfüllt, 0 nicht erfüllt, 1 nicht geprüft, 0 begründet nicht umgesetzt, 0 optional (von 2)\n"
ROT = "0 erfüllt, 1 nicht erfüllt, 1 nicht geprüft, 0 begründet nicht umgesetzt, 0 optional (von 2)\n"
MATRIX = ("nachweismatrix.pdf", "nachweismatrix.csv")
ABNAHME = ("pruefzeugnis.pdf", "pruefzeugnis.json", "abnahmeprotokoll.pdf", *MATRIX)


def zeilen(ordner: Path, namen: tuple[str, ...]) -> str:
    return "".join(f"{ordner / name}\n" for name in namen)


# ---------------------------------------------------------------- matrix und abnahme


def test_matrix_mit_eigenen_angaben(wurzel, tmp_path, capsys):
    assert main(["matrix", "--wurzel", str(wurzel), *ANGABEN]) == 0
    assert capsys.readouterr().out == (
        f"Nachweismatrix · Baseline baseline/1.0 · Commit {commit(wurzel)} · ENTWURF\n"
        "  Die Baseline baseline/1.0 hat keinen gültigen Freigabedatensatz.\n"
        f"{GRUEN}  - req~genau~1: nicht geprüft\n\n{zeilen(tmp_path / 'aus', MATRIX)}"
    )
    # Gegenprobe: Ohne Angaben gilt nachweis.toml, und die Baseline ist die jüngste.
    assert main(["matrix", "--wurzel", str(wurzel)]) == 0
    ausgabe = capsys.readouterr().out
    assert ausgabe.startswith("Nachweismatrix · Baseline baseline/1.1 · ") and ROT in ausgabe
    assert ausgabe.endswith(f"\n\n{zeilen(wurzel / 'ausgabe', MATRIX)}")


def test_abnahme_mit_eigenen_angaben(wurzel, tmp_path, capsys):
    assert main(["abnahme", "--wurzel", str(wurzel), *ANGABEN]) == 0
    assert capsys.readouterr().out == (
        f"Abnahmeprotokoll · Baseline baseline/1.0 · Commit {commit(wurzel)}\n{GRUEN}"
        "ENTWURF – nicht abnahmefähig:\n  - Die Baseline baseline/1.0 hat keinen gültigen Freigabedatensatz.\n"
        f"\n{zeilen(tmp_path / 'aus', ABNAHME)}"
    )
    assert main(["abnahme", "--wurzel", str(wurzel)]) == 0
    ausgabe = capsys.readouterr().out
    assert ausgabe.startswith("Abnahmeprotokoll · Baseline baseline/1.1 · ") and ROT in ausgabe
    assert ausgabe.endswith(f"\n\n{zeilen(wurzel / 'ausgabe', ABNAHME)}")


def test_mehrere_testergebnisse(wurzel, tmp_path, capsys):
    """--junit gilt mehrfach, und jede fehlende Datei steht in der Meldung."""
    assert main(["matrix", "--wurzel", str(wurzel), "--junit", "a.xml", "--junit", "gruen.xml", "--junit", "b.xml"]) == 2
    aus, fehler = capsys.readouterr()
    assert aus == "" and fehler == f"Fehler: Testergebnis nicht gefunden: {tmp_path / 'a.xml'}, {tmp_path / 'b.xml'}\n"


def test_nicht_aufgegriffene_kennung_ohne_titel(wurzel, git_repo, capsys):
    git_repo.schreibe("nachweis.toml", EINSTELLUNGEN + '\n[kundendokument]\nname = "Lastenheft"\nliste = "liste.csv"\n')
    git_repo.schreibe("liste.csv", "Kennung;Titel;Entfällt\nLH-1;Ton;\nLH-2;;\n")
    assert main(["matrix", "--wurzel", str(wurzel)]) == 0
    assert "Kundendokument „Lastenheft“, nicht aufgegriffen (offen):\n  - LH-1 (Ton)\n  - LH-2\n" in capsys.readouterr().out


# ---------------------------------------------------------------- ci


@pytest.fixture
def openspec(monkeypatch) -> list[Path]:
    """OpenSpec besteht; die Liste nennt die geprüften Ordner."""
    gesehen: list[Path] = []
    monkeypatch.setattr(ablauf, "validiere_openspec", lambda wurzel: gesehen.append(wurzel) or 0)
    return gesehen


def test_ci_mit_eigenen_angaben(wurzel, tmp_path, openspec, capsys):
    assert main(["ci", "--wurzel", str(wurzel), *ANGABEN, "--release-anhang", "anhang.txt"]) == 1
    ausgabe = capsys.readouterr().out
    assert openspec == [wurzel]
    assert ausgabe.startswith(
        f"nachweis {__version__} · {wurzel}\n\n== OpenSpec validieren ==\n\n== Nachweiskette prüfen ==\nOpenFastTrace {oft.VERSION} · "
    )
    assert f"== {__main__.ABNAHME_SCHRITT} ==\nAbnahmeprotokoll · Baseline baseline/1.0 · Commit {commit(wurzel)}\n{GRUEN}" in ausgabe
    assert zeilen(tmp_path / "aus", ABNAHME) in ausgabe and not (wurzel / "ausgabe").exists()
    assert ausgabe.endswith(
        "\n== Release-Anhang ==\nKein Release-Anhang:\n  - Schritt fehlgeschlagen: Nachweiskette prüfen\n"
        "  - Die Baseline baseline/1.0 hat keinen gültigen Freigabedatensatz.\n  - 1 Anforderung(en) offen: req~genau~1\n"
    )
    assert (tmp_path / "anhang.txt").read_bytes() == b""


def test_ci_mit_eingabefehler_im_letzten_schritt(wurzel, tmp_path, openspec, capsys):
    """Der Fehler gehört zu seinem Schritt; der Ablauf endet mit der Zusammenfassung und nicht mit einem Absturz."""
    assert main(["ci", "--wurzel", str(wurzel), "--junit", "fehlt.xml"]) == 2
    ausgabe = capsys.readouterr().out
    assert ausgabe.endswith(
        f"\n== {__main__.ABNAHME_SCHRITT} ==\nFehler: Testergebnis nicht gefunden: {tmp_path / 'fehlt.xml'}\n"
        "\n== Zusammenfassung ==\n  OpenSpec validieren: in Ordnung\n  Nachweiskette prüfen: fehlgeschlagen (Rückgabewert 1)\n"
        f"  {__main__.ABNAHME_SCHRITT}: fehlgeschlagen (Rückgabewert 2)\n"
    )


# ---------------------------------------------------------------- freigabe, klaerungen, historie, vergleich

KLAERUNGEN = "| Nr | Art | Punkt | Zuständig | Frist | Status | Antwort |\n|---|---|---|---|---|---|---|\n"


def test_freigabe_ohne_klaerungen_und_glossar(wurzel, tmp_path, capsys):
    """Was das Projekt nicht hat, erwähnt der Befehl nicht."""
    assert main(["freigabe", "--baseline", "baseline/2.0", "--wurzel", str(wurzel), "--ausgabe", "aus"]) == 0
    assert capsys.readouterr().out == (
        f"Freigabedokument · baseline/2.0 · Commit {commit(wurzel)}\n"
        f"Erste Baseline: keine frühere Baseline mit gültigem Freigabedatensatz\n\n{tmp_path / 'aus' / 'freigabe-baseline-2.0.pdf'}\n"
    )


def test_uebersicht_der_klaerungen_im_wortlaut(wurzel, git_repo, tmp_path, capsys):
    git_repo.schreibe("nachweis.toml", EINSTELLUNGEN + OHNE_LOGO + '\n[klaerungen]\ndatei = "k.md"\n')
    git_repo.schreibe("k.md", KLAERUNGEN + "| K-1 | Frage | Wer? | Wir | 2099-01-01 | offen | |\n| K-2 | Frage | Wo? | Wir | | offen | |\n")
    git_repo.commit()
    assert main(["klaerungen", "--wurzel", str(wurzel), "--ausgabe", "aus"]) == 0
    assert capsys.readouterr().out == (
        f"Offene Klärungen · Commit {commit(wurzel)} · 2 offen\n\nWir (2)\n"
        f"  - K-1 Frage: Wer? · Frist 01.01.2099\n  - K-2 Frage: Wo?\n{LOGO_FEHLT}\n{tmp_path / 'aus' / 'klaerungen.pdf'}\n"
    )
    git_repo.schreibe("k.md", KLAERUNGEN)
    git_repo.commit()
    assert main(["klaerungen", "--wurzel", str(wurzel), "--ausgabe", "aus"]) == 0
    assert capsys.readouterr().out == (
        f"Offene Klärungen · Commit {commit(wurzel)} · 0 offen\nKeine offenen Punkte.\n{LOGO_FEHLT}\n{tmp_path / 'aus' / 'klaerungen.pdf'}\n"
    )


def test_eintrag_mit_zwei_vorschlaegen(capsys):
    """Beide Vorschläge in einer Zeile, darunter der Grund; seine Leerzeile fällt weg."""
    vorschlaege = (historie.Vorschlag("a", "2026-12-01", "Erstens.\n\nZweitens."), historie.Vorschlag("b", "2026-12-02", ""))
    uebernahme = historie.Uebernahme("1" * 40, "2026-12-03T10:00:00+01:00", 0, ("A. Autor",))
    e = historie.Eintrag(historie.NEU, uebernahme, vorschlaege=vorschlaege)
    __main__._eintrag_ausgeben(e)
    assert capsys.readouterr().out == (
        f"  03.12.2026  {'1' * 12}  {e.art_text}  A. Autor  a ({satz.datum('2026-12-01')}), b ({satz.datum('2026-12-02')})\n"
        "      Warum: Erstens.\n        Zweitens.\n"
    )


def test_historie_mit_unbekannten_kennungen(wurzel, capsys):
    assert main(["historie", "SAF-0009", "alarm", "FNC-0009", "--wurzel", str(wurzel), "--ausgabe", "aus"]) == 1
    aus, fehler = capsys.readouterr()
    assert aus == "" and fehler == "In keinem Stand kam vor: SAF-0009, FNC-0009 – keine Dateien geschrieben\n"
    assert not Path("aus").exists()


def test_vergleich_ohne_legende_der_kuerzel(wurzel, git_repo, tmp_path):
    """Ohne [kuerzel] gliedert das Dokument nach Fähigkeit; von sich aus zeigt es auch die unveränderten Anforderungen."""
    git_repo.schreibe("openspec/specs/t/spec.md", spec_md(
        anforderung_neu("req~alarm~2", "Alarm", aussage="Das Gerät warnt."), anforderung_neu("req~genau~1", "Genauigkeit", needs="meas"), name="t",
    ))
    _, datei = generator.schreibe_vergleich(wurzel, __main__.stand.git_lauf(wurzel), tmp_path / "aus")
    text = pdf_text(datei)
    assert "Alarm" in text and "Genauigkeit" in text


# ---------------------------------------------------------------- mutation


def test_mutation_mit_eigenen_angaben(wurzel, tmp_path, monkeypatch, capsys):
    """Berichte, Arbeitsordner und Vermerk gehen als volle Pfade weiter; die Ausgabe nennt jeden Fall."""
    gesehen: list[tuple] = []
    nicht_erkannt = [{"datei": "a.py", "zeile": z, "beschreibung": "x", "grund": mutation.UEBERLEBT} for z in range(1, 7)]
    stelle = mutation.Stelle("impl", "b", "b.py", 7)

    def lauf(*args):
        gesehen.append(args)
        return generator.Mutationslauf(
            {"commit": "abc", "werkzeuge": ["Mull 1", "mutmut"]}, tmp_path / "v.json",
            [
                mutation.Auswertung("req~a~1", mutation.TESTSUITE, 7, 1, nicht_erkannt),
                mutation.Auswertung("req~b~1", mutation.TESTSUITE, ohne_mutanten=[stelle]),
            ],
            [mutation.Bericht("b.json", "Mull 1", True, verworfen=["c.py", "d.py"])],
        )

    monkeypatch.setattr(generator, "mutationsvermerk", lauf)
    assert main([
        "mutation", "--wurzel", str(wurzel), "--bericht", "a.json", "--bericht", "b.json", "--mutmut", "mutants", "--vermerk", "v.json",
    ]) == 0
    ((ordner, oft_lauf, git, *angaben),) = gesehen
    assert ordner == wurzel and oft_lauf(["aspec"]).stdout == ASPEC
    assert git(["rev-parse", "--short=12", "HEAD"]).stdout.strip() == commit(wurzel)
    assert angaben == [[tmp_path / "a.json", tmp_path / "b.json"], [tmp_path / "mutants"], tmp_path / "v.json"]
    erste = "".join(f"    nicht erkannt: a.py:{z} x – {mutation.UEBERLEBT}\n" for z in range(1, 6))
    assert capsys.readouterr().out == (
        "Mutationsvermerk · Commit abc · Mull 1, mutmut\n"
        "  Verworfen: c.py – Quelltext im Bericht passt nicht zum Stand (b.json)\n"
        "  Verworfen: d.py – Quelltext im Bericht passt nicht zum Stand (b.json)\n"
        f"  req~a~1: 1 von 7 erkannt (gesamte Testsuite)\n{erste}"
        f"    … und 1 weitere nicht erkannt, vollständig in {tmp_path / 'v.json'}\n"
        "  req~b~1: keine Mutanten\nStellen ohne Mutanten:\n  b.py:7 (req~b~1)\n"
        f"\n{tmp_path / 'v.json'}\n"
    )


def test_mutation_ohne_angaben(wurzel, monkeypatch, capsys):
    """Ohne Angaben gilt nachweis.toml. Hat keine Anforderung Code in einer untersuchten Datei, steht das da."""
    gesehen: list[tuple] = []
    leer = generator.Mutationslauf({"commit": "abc", "werkzeuge": ["mutmut"]}, wurzel / "v.json", [])
    monkeypatch.setattr(generator, "mutationsvermerk", lambda *args: gesehen.append(args[3:]) or leer)
    assert main(["mutation", "--wurzel", str(wurzel)]) == 0
    assert gesehen == [(None, None, None)]
    assert capsys.readouterr().out == (
        "Mutationsvermerk · Commit abc · mutmut\n  Keine Anforderung hat Code in einer untersuchten Datei.\n"
        f"\n{wurzel / 'v.json'}\n"
    )


# ---------------------------------------------------------------- init und oft


def test_init_ohne_code_und_mit_alten_anweisungen(tmp_path, capsys):
    assert main(["init", "--wurzel", str(tmp_path), "--ohne-code"]) == 0
    assert "  angelegt:               openspec/specs/beispiel/spec.md\n" in capsys.readouterr().out
    for ort in grundausstattung.SKILL_ORTE:
        datei = tmp_path / ort
        datei.write_text(datei.read_text(encoding="utf-8").replace('version: "', 'version: "0.'), encoding="utf-8")
    assert main(["init", "--wurzel", str(tmp_path)]) == 0
    aktualisiert = [z for z in capsys.readouterr().out.splitlines() if z.startswith("  aktualisiert:")]
    assert aktualisiert == [f"  aktualisiert:           {ort}" for ort in grundausstattung.SKILL_ORTE]


def test_openfasttrace_direkt(tmp_path, monkeypatch, capsys):
    """Alles nach „oft“ geht unverändert weiter, auch --help; der Rückgabewert kommt zurück."""
    gesehen: list = []
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("NACHWEIS_CACHE", raising=False)
    monkeypatch.setattr(oft, "hole", lambda ordner: gesehen.append(ordner) or Path("programm"))
    monkeypatch.setattr(subprocess, "run", lambda befehl: gesehen.append(befehl) or subprocess.CompletedProcess(befehl, 3))
    assert main(["oft", "trace", "--help"]) == 3
    assert gesehen == [Path.cwd() / ".cache", ["programm", "trace", "--help"]]

    def scheitert(ordner: Path) -> Path:
        raise oft.OftFehler("kein Netz")

    monkeypatch.setattr(oft, "hole", scheitert)
    assert main(["oft"]) == 2 and capsys.readouterr().err == "Fehler: kein Netz\n"


def test_ausgabe_immer_in_utf8(monkeypatch):
    """Auch wenn die Konsole einen anderen Zeichensatz vorgibt; ein Strom, der keinen annimmt, stört nicht."""
    def scheitert(ordner: Path) -> Path:
        raise oft.OftFehler("Größe → 1")

    monkeypatch.setattr(oft, "hole", scheitert)
    monkeypatch.setattr(sys, "argv", ["nachweis", "oft"])
    aus, fehler = (io.TextIOWrapper(io.BytesIO(), encoding="cp1252", newline="\n") for _ in range(2))
    monkeypatch.setattr(sys, "stdout", aus)
    monkeypatch.setattr(sys, "stderr", fehler)
    assert main() == 2
    fehler.flush()
    assert (aus.encoding, fehler.encoding, fehler.buffer.getvalue()) == ("utf-8", "utf-8", "Fehler: Größe → 1\n".encode("utf-8"))
    monkeypatch.setattr(sys, "stderr", io.StringIO())
    assert main() == 2 and sys.stderr.getvalue() == "Fehler: Größe → 1\n"


def test_zwischenspeicher(tmp_path, monkeypatch):
    monkeypatch.delenv("NACHWEIS_CACHE", raising=False)
    assert str(__main__._zwischenspeicher(tmp_path)) == str(tmp_path / ".cache")
    monkeypatch.setenv("NACHWEIS_CACHE", str(tmp_path / "anderswo"))
    assert __main__._zwischenspeicher(tmp_path) == tmp_path / "anderswo"
