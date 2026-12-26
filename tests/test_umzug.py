"""Umzug eines bestehenden Projekts unter einen Ordner (ab 1.12.0): was verschoben wird, was bleibt, wann der Befehl
abbricht, ohne etwas zu ändern. Jeder Test arbeitet in einem echten Git-Repository."""

from __future__ import annotations

import subprocess
import tomllib
from pathlib import Path

import pytest
from hilfen import GitRepo, echtes_oft, kopiere_beispiel, messprotokoll
from nachweis import grundausstattung, historie, pfade, pruefung, stand, umzug
from nachweis.__main__ import main
from test_gestaltung import png

KLAERUNGEN = (
    "| Nr | Art | Punkt | Zuständig | Status | Antwort |\n|---|---|---|---|---|---|\n"
    "| K-001 | Frage | Welche Farbe? | Muster GmbH | offen | |\n"
)
EINSTELLUNGEN = """\
# Eigener Kommentar am Anfang (docs/konventionen.md)
[trace]
spezifikationen = "openspec/specs"
quellen = ["openspec/specs"]

[matrix]
junit = []
nachweise = "nachweise"  # Messprotokolle

[projekt]
name = "Altbestand"
# Pfad ab hier
freigaben = "freigaben"

[mutation]
vermerk = "nachweise/mutation.json"
"""
KUNDENDOKUMENT = """
# Kundendokument (docs/konventionen.md Abschnitt 13)
[kundendokument]
name = "Lastenheft"
liste = "kunde/lastenheft.csv"  # die Liste
"""


def altes_projekt(repo: GitRepo, einstellungen: str = EINSTELLUNGEN + KUNDENDOKUMENT) -> Path:
    """Projekt mit den Ordnern von vor 1.12.0, vollständig eingecheckt, ohne Lücke."""
    repo.schreibe("nachweis.toml", einstellungen)
    grundausstattung.lege_an(repo.wurzel)
    repo.schreibe(
        "openspec/specs/beispiel/spec.md",
        grundausstattung.vorlage("beispiel-spec.md").replace(
            "Verbindlichkeit: MUST\n", "Verbindlichkeit: MUST\n\nKundenkennung: LH-017\n", 1
        ),
    )
    repo.schreibe("kunde/lastenheft.csv", "Kennung;Titel;Entfällt\nLH-017;Genauigkeit;\n")
    repo.schreibe("nachweise/mp-01.toml", messprotokoll("req~FNC-0001~1"))
    repo.commit("Altbestand")
    return repo.wurzel


def ziehe_um(wurzel: Path, ordner: str = "nachweis") -> umzug.Ergebnis:
    return umzug.ziehe_um(wurzel, stand.git_lauf(wurzel), ordner)


def einstellungen(wurzel: Path) -> dict:
    return tomllib.loads((wurzel / "nachweis.toml").read_text(encoding="utf-8"))


def ergaenze(repo: GitRepo, text: str) -> None:
    """Weitere Zeilen am Ende von nachweis.toml."""
    repo.schreibe("nachweis.toml", (repo.wurzel / "nachweis.toml").read_text(encoding="utf-8") + text)


def abdruck(wurzel: Path) -> dict[str, bytes]:
    """Jede Datei und jeder Ordner außerhalb von .git: Vergleich für „ohne etwas zu ändern“."""
    return {
        p.relative_to(wurzel).as_posix(): p.read_bytes() if p.is_file() else b""
        for p in wurzel.rglob("*") if ".git" not in p.relative_to(wurzel).parts
    }


def bricht_ab(repo: GitRepo, *teile: str, ordner: str = "nachweis") -> str:
    davor, status = abdruck(repo.wurzel), repo.git("status", "--porcelain")
    with pytest.raises(umzug.UmzugFehler) as fehler:
        ziehe_um(repo.wurzel, ordner)
    assert abdruck(repo.wurzel) == davor and repo.git("status", "--porcelain") == status, "es hat sich etwas geändert"
    for teil in teile:
        assert teil in str(fehler.value)
    return str(fehler.value)


# [utest~test_umzug~1->req~EIN-0018~1]
def test_umzug(git_repo):
    wurzel = altes_projekt(git_repo)
    kopf = git_repo.git("rev-parse", "HEAD")
    assert (wurzel / "docs/konventionen.md").is_file() and (wurzel / "freigaben/README.md").is_file()

    ergebnis = ziehe_um(wurzel)

    for ziel in ("nachweise/mp-01.toml", "nachweise/README.md", "freigaben/README.md", "konventionen.md", "kundendokument/lastenheft.csv"):
        assert (wurzel / "nachweis" / ziel).is_file(), ziel
    assert not any((wurzel / alt).exists() for alt in ("nachweise", "freigaben", "docs", "kunde"))  # auch keine leeren Ordner
    konfig = einstellungen(wurzel)
    assert konfig["matrix"]["nachweise"] == "nachweis/nachweise" and konfig["projekt"]["freigaben"] == "nachweis/freigaben"
    assert konfig["projekt"]["konventionen"] == "nachweis/konventionen.md"  # Schlüssel fehlte, die Vorgabe galt
    assert konfig["kundendokument"]["liste"] == "nachweis/kundendokument/lastenheft.csv"
    assert konfig["mutation"]["vermerk"] == "nachweis/nachweise/mutation.json"
    # Kein Commit; alles ist vorgemerkt, und Git führt die Dateien als umbenannt.
    assert git_repo.git("rev-parse", "HEAD") == kopf
    zeilen = git_repo.git("status", "--porcelain").splitlines()
    assert "R  nachweise/mp-01.toml -> nachweis/nachweise/mp-01.toml" in zeilen
    assert "R  docs/konventionen.md -> nachweis/konventionen.md" in zeilen
    assert all(z[1] == " " for z in zeilen), zeilen
    assert "nachweise/ → nachweis/nachweise/" in ergebnis.verschoben
    assert ergebnis.geaendert == ["nachweis.toml", "openspec/config.yaml", "AGENTS.md", *grundausstattung.SKILL_ORTE]
    git_repo.git("commit", "-q", "-m", "Umzug")
    assert "Altbestand" in git_repo.git("log", "--follow", "--format=%s", "--", "nachweis/nachweise/mp-01.toml")
    geprueft = pruefung.pruefe_projekt(wurzel, echtes_oft(wurzel))
    assert geprueft.ok and geprueft.hinweise == [], (geprueft.befunde, geprueft.hinweise)


# [utest~test_klaerungsliste_umstellungsliste_und_logos~1->req~EIN-0018~1]
def test_klaerungsliste_umstellungsliste_und_logos(git_repo):
    altes_projekt(git_repo)
    wurzel = git_repo.wurzel
    git_repo.schreibe("docs/klaerungen.md", KLAERUNGEN)
    git_repo.schreibe("docs/umstellung.csv", "alt;neu\nreq~genau;req~FNC-0001\n")
    png(wurzel / "docs/logos/kunde.png")
    png(wurzel / "docs/logos/wir.png", "green")
    toml = (wurzel / "nachweis.toml").read_text(encoding="utf-8").replace(
        '[projekt]\n', '[projekt]\nlogo_auftraggeber = "docs/logos/kunde.png"\nlogo_auftragnehmer = \'docs/logos/wir.png\'\n'
    )
    git_repo.schreibe(
        "nachweis.toml",
        toml + '\n[klaerungen]\ndatei = "docs/klaerungen.md"\n\n[historie]\numstellungen = [ "docs/umstellung.csv", ]  # Liste\n',
    )
    git_repo.commit("Klärungen, Umstellung, Logos")

    ziehe_um(wurzel)

    konfig = einstellungen(wurzel)
    assert konfig["klaerungen"]["datei"] == "nachweis/klaerungen.md"
    assert konfig["historie"]["umstellungen"] == ["nachweis/umstellung.csv"]
    assert konfig["projekt"]["logo_auftraggeber"] == "nachweis/logos/kunde.png"
    assert konfig["projekt"]["logo_auftragnehmer"] == "nachweis/logos/wir.png"
    for datei in ("klaerungen.md", "umstellung.csv", "logos/kunde.png", "logos/wir.png"):
        assert (wurzel / "nachweis" / datei).is_file(), datei
    assert not (wurzel / "docs").exists()
    git_repo.git("commit", "-q", "-m", "Umzug")
    ergebnis = pruefung.pruefe_projekt(wurzel, echtes_oft(wurzel))
    assert ergebnis.ok, ergebnis.befunde
    # Die Historie liest die Umstellungsliste am neuen Ort.
    assert historie.lies_umstellungen(wurzel, pruefung.lies_konfiguration(wurzel).historie) == {"req~genau": "req~FNC-0001"}


# [utest~test_glossar_zieht_um~1->req~GLO-0006~1]
def test_glossar_zieht_um(git_repo):
    wurzel = altes_projekt(git_repo, EINSTELLUNGEN + '\n[glossar]\ndatei = "docs/glossar.md"\n')
    git_repo.schreibe("docs/glossar.md", "| Begriff | Bedeutung |\n|---|---|\n| Alarm | Die Leuchte ist rot. |\n")
    git_repo.commit("Glossar")
    ergebnis = ziehe_um(wurzel)
    assert "docs/glossar.md → nachweis/glossar.md" in ergebnis.verschoben
    assert einstellungen(wurzel)["glossar"]["datei"] == "nachweis/glossar.md"
    assert (wurzel / "nachweis/glossar.md").is_file() and not (wurzel / "docs/glossar.md").exists()
    assert pruefung.pruefe_projekt(wurzel, echtes_oft(wurzel)).ok


# [utest~test_ein_bild_fuer_beide_logos~1->req~EIN-0018~1]
def test_ein_bild_fuer_beide_logos(git_repo):
    wurzel = altes_projekt(git_repo)
    toml = (wurzel / "nachweis.toml").read_text(encoding="utf-8").replace(
        "[projekt]\n", '[projekt]\nlogo_auftraggeber = "bilder/logo.png"\nlogo_auftragnehmer = "./bilder/logo.png"\n'
    )
    git_repo.schreibe("nachweis.toml", toml)
    git_repo.schreibe("bilder/logo.png", "Bild")
    git_repo.commit("Logo")
    ergebnis = ziehe_um(wurzel)
    assert [v for v in ergebnis.verschoben if "logo" in v] == ["bilder/logo.png → nachweis/logos/logo.png"]
    projekt = einstellungen(wurzel)["projekt"]
    assert projekt["logo_auftraggeber"] == projekt["logo_auftragnehmer"] == "nachweis/logos/logo.png"


# [utest~test_datei_unter_openspec_oder_ausserhalb_bleibt~1->req~EIN-0018~1]
def test_datei_unter_openspec_oder_ausserhalb_bleibt(git_repo):
    wurzel = altes_projekt(git_repo)
    umstellung = "openspec/changes/archive/2026-12-01-kuerzel/umstellung.csv"
    git_repo.schreibe(umstellung, "alt;neu\nreq~genau;req~FNC-0001\n")
    (wurzel.parent / "gemeinsam.png").write_bytes(b"Bild")
    toml = (wurzel / "nachweis.toml").read_text(encoding="utf-8").replace(
        "[projekt]\n", '[projekt]\nlogo_auftraggeber = "../gemeinsam.png"\n'
    )
    git_repo.schreibe("nachweis.toml", toml + f'\n[historie]\numstellungen = ["{umstellung}"]\n')
    git_repo.commit("Umstellung und gemeinsames Logo")

    ergebnis = ziehe_um(wurzel)

    assert (wurzel / umstellung).is_file() and (wurzel.parent / "gemeinsam.png").is_file()
    konfig = einstellungen(wurzel)
    assert konfig["historie"]["umstellungen"] == [umstellung] and konfig["projekt"]["logo_auftraggeber"] == "../gemeinsam.png"
    assert f"{umstellung} (gehört zu openspec/)" in ergebnis.bleibt
    assert "../gemeinsam.png (nicht innerhalb des Projektordners)" in ergebnis.bleibt


# [utest~test_datei_neben_der_kundenliste~1->req~EIN-0018~1]
def test_datei_neben_der_kundenliste(git_repo, capsys):
    wurzel = altes_projekt(git_repo)
    git_repo.schreibe("kunde/lastenheft.pdf", "das Lastenheft selbst")
    git_repo.commit("Lastenheft")
    assert main(["umziehen", "--wurzel", str(wurzel)]) == 0
    assert (wurzel / "kunde/lastenheft.pdf").is_file() and not (wurzel / "kunde/lastenheft.csv").exists()
    ausgabe = capsys.readouterr().out
    assert (
        "\n\nNeben der Liste des Kundendokuments liegen weitere Dateien. Sie bleiben; bitte selbst entscheiden:\n"
        "  kunde/lastenheft.pdf\n"
    ) in ausgabe


# [utest~test_baseline_bleibt_belegt~1->req~EIN-0018~1]
def test_baseline_bleibt_belegt(git_repo):
    wurzel = altes_projekt(git_repo)
    freigegeben = git_repo.git("rev-parse", "HEAD").strip()
    git_repo.schreibe("freigaben/unterschrieben.pdf", "Unterschrift")
    git_repo.schreibe(
        "freigaben/baseline-1.0.toml",
        f'baseline = "baseline/1.0"\ncommit = "{freigegeben[:12]}"\ndatum = 2026-12-14\n'
        'freigegeben_von = "M. Muster"\ndokument = "unterschrieben.pdf"\n',
    )
    git_repo.commit("Freigabe")
    git_repo.git("tag", "-a", "baseline/1.0", "-m", "Freigabe", freigegeben)
    oft_lauf = echtes_oft(wurzel)
    assert pruefung.pruefe_projekt(wurzel, oft_lauf).ok

    ziehe_um(wurzel)
    git_repo.git("commit", "-q", "-m", "Umzug")

    ergebnis = pruefung.pruefe_projekt(wurzel, oft_lauf)
    assert ergebnis.ok, ergebnis.befunde
    # Gegenprobe: Ohne den umgezogenen Datensatz fiele die Baseline auf.
    (wurzel / "nachweis/freigaben/baseline-1.0.toml").unlink()
    assert any("baseline/1.0" in b for b in pruefung.pruefe_projekt(wurzel, oft_lauf).befunde)


# [utest~test_kommentare_bleiben~1->req~EIN-0018~1]
def test_kommentare_bleiben(git_repo):
    wurzel = altes_projekt(git_repo)
    ziehe_um(wurzel)
    erwartet = (EINSTELLUNGEN + KUNDENDOKUMENT).replace("docs/konventionen.md", "nachweis/konventionen.md")
    for alt, neu in (
        ('"nachweise"', '"nachweis/nachweise"'), ('"freigaben"\n', '"nachweis/freigaben"\nkonventionen = "nachweis/konventionen.md"\n'),
        ('"nachweise/mutation.json"', '"nachweis/nachweise/mutation.json"'),
        ('"kunde/lastenheft.csv"', '"nachweis/kundendokument/lastenheft.csv"'),
    ):
        assert erwartet.count(alt) == 1
        erwartet = erwartet.replace(alt, neu)
    assert (wurzel / "nachweis.toml").read_text(encoding="utf-8") == erwartet


# [utest~test_anweisungen_nennen_die_neuen_pfade~1->req~EIN-0018~1]
def test_anweisungen_nennen_die_neuen_pfade(git_repo):
    wurzel = altes_projekt(git_repo)
    dateien = ["AGENTS.md", "openspec/config.yaml", *grundausstattung.SKILL_ORTE]
    davor = {d: (wurzel / d).read_text(encoding="utf-8") for d in dateien}
    assert all("docs/konventionen.md" in t for t in davor.values())
    ziehe_um(wurzel)
    for datei in dateien:
        text = (wurzel / datei).read_text(encoding="utf-8")
        assert "nachweis/konventionen.md" in text and "docs/konventionen.md" not in text, datei
        assert "`nachweise/`" not in text and "`freigaben/`" not in text, datei
        if datei != "openspec/config.yaml":
            assert "`nachweis/nachweise/`" in text and "`nachweis/freigaben/`" in text, datei
    assert (wurzel / "openspec/config.yaml").read_text(encoding="utf-8") == davor["openspec/config.yaml"].replace(
        "docs/konventionen.md", "nachweis/konventionen.md"
    )


# [utest~test_erwaehnung_in_einer_datei_des_projekts~1->req~EIN-0018~1]
def test_erwaehnung_in_einer_datei_des_projekts(git_repo, capsys):
    wurzel = altes_projekt(git_repo)
    text = "@AGENTS.md\n\nIn freigaben/ legt nur Muster etwas ab.\nMeine freigaben sind etwas anderes.\n"
    git_repo.schreibe("CLAUDE.md", text)
    git_repo.schreibe("ci.yml", "a: ../docs/konventionen.md\nb: nachweis/freigaben/x\nc: docs/konventionen.md.bak-2\n")
    git_repo.schreibe("lies.md", "Alles in `docs/` lesen.\nEntscheidungen: docs/adr/0001.md\n- kunde/**\n")
    git_repo.schreibe("openspec/changes/archive/2026-12-01-alt/proposal.md", "freigaben/ lag damals dort.\n")
    git_repo.commit("Eigene Regel")
    assert main(["umziehen", "--wurzel", str(wurzel)]) == 0
    ausgabe = capsys.readouterr().out
    stellen = [z.strip() for z in ausgabe[ausgabe.index("nennen noch einen alten Pfad"):].splitlines()]
    assert "CLAUDE.md:3: In freigaben/ legt nur Muster etwas ab." in stellen
    assert (wurzel / "CLAUDE.md").read_text(encoding="utf-8") == text
    assert [z for z in stellen if z.startswith("CLAUDE.md")] == ["CLAUDE.md:3: In freigaben/ legt nur Muster etwas ab."]
    assert "ci.yml:1: a: ../docs/konventionen.md" in stellen and not any(z.startswith("ci.yml:2") for z in stellen)
    # docs/ und kunde/ gibt es nicht mehr: Der Ordner selbst zählt als alter Pfad, ein anderer Pfad darunter nicht.
    assert [z for z in stellen if z.startswith("lies.md")] == ["lies.md:1: Alles in `docs/` lesen.", "lies.md:3: - kunde/**"]
    assert "archive" not in ausgabe


def test_alte_kopien_der_vorlage_werden_genannt(git_repo, capsys):
    wurzel = altes_projekt(git_repo)
    assert main(["umziehen", "--wurzel", str(wurzel)]) == 0
    ausgabe = capsys.readouterr().out
    # Die Konventionen dieser Version nennen in Abschnitt 17 auch die alten Orte; das ist keine verbliebene Stelle.
    assert "nachweis/konventionen.md:" not in ausgabe
    assert (
        "\nAus der Vorlage von nachweis stammen nachweis/nachweise/README.md, nachweis/freigaben/README.md. Hat das Projekt "
        "sie nicht geändert: löschen und\n`python -m nachweis init` aufrufen, dann entstehen sie neu mit den heutigen Pfaden.\n"
    ) in ausgabe
    for datei in ("nachweise", "freigaben"):
        (wurzel / "nachweis" / datei / "README.md").unlink()
    assert main(["init", "--wurzel", str(wurzel)]) == 0
    assert "`nachweis/konventionen.md`" in (wurzel / "nachweis/freigaben/README.md").read_text(encoding="utf-8")


def test_veraltete_konventionen_werden_genannt(git_repo, capsys):
    wurzel = altes_projekt(git_repo)
    git_repo.schreibe("docs/konventionen.md", "Datensätze liegen unter `nachweise/`.\n")
    git_repo.commit("Konventionen einer älteren Version")
    assert main(["umziehen", "--wurzel", str(wurzel)]) == 0
    ausgabe = capsys.readouterr().out
    assert "\n  nachweis/konventionen.md:1: Datensätze liegen" in ausgabe
    assert "Aus der Vorlage von nachweis stammen nachweis/konventionen.md, nachweis/nachweise/README.md" in ausgabe


# [utest~test_nicht_committete_aenderungen~1->req~EIN-0018~1]
def test_nicht_committete_aenderungen(git_repo, capsys):
    wurzel = altes_projekt(git_repo)
    git_repo.schreibe("notiz.txt", "neu")
    bricht_ab(git_repo, "nicht committete Änderungen: notiz.txt")
    davor = abdruck(wurzel)
    assert main(["umziehen", "--wurzel", str(wurzel)]) == 1
    fehler = capsys.readouterr().err
    assert fehler.startswith("Kein Umzug: Es gibt nicht committete Änderungen: notiz.txt") and abdruck(wurzel) == davor


# [utest~test_ziel_gibt_es_schon~1->req~EIN-0018~1]
def test_ziel_gibt_es_schon(git_repo):
    altes_projekt(git_repo)
    git_repo.schreibe("nachweis/freigaben/README.md", "schon da")
    git_repo.commit("Neuer Ordner")
    bricht_ab(git_repo, "freigaben kann nicht umziehen", "nachweis/freigaben gibt es schon")


# [utest~test_zwei_dateien_mit_gleichem_namen~1->req~EIN-0018~1]
def test_zwei_dateien_mit_gleichem_namen(git_repo):
    wurzel = altes_projekt(git_repo)
    toml = (wurzel / "nachweis.toml").read_text(encoding="utf-8").replace(
        "[projekt]\n", '[projekt]\nlogo_auftraggeber = "kunde/logo.png"\nlogo_auftragnehmer = "wir/Logo.png"\n'
    )
    git_repo.schreibe("nachweis.toml", toml)
    git_repo.schreibe("kunde/logo.png", "Kunde")
    git_repo.schreibe("wir/Logo.png", "wir")  # Windows und macOS unterscheiden Groß und Klein nicht
    git_repo.commit("Logos")
    bricht_ab(git_repo, "kunde/logo.png und wir/Logo.png")


# [utest~test_datei_nicht_eingecheckt~1->req~EIN-0018~1]
def test_datei_nicht_eingecheckt(git_repo):
    wurzel = altes_projekt(git_repo)
    toml = (wurzel / "nachweis.toml").read_text(encoding="utf-8").replace(
        "[projekt]\n", '[projekt]\nlogo_auftraggeber = "bilder/logo.png"\n'
    )
    git_repo.schreibe("nachweis.toml", toml)
    git_repo.schreibe(".gitignore", "ausgabe/\n.cache/\nbilder/\n")
    git_repo.schreibe("bilder/logo.png", "Bild")
    git_repo.commit("Logo ausgenommen")
    bricht_ab(git_repo, "bilder/logo.png ist nicht eingecheckt")


# [utest~test_zweiter_aufruf~1->req~EIN-0018~1]
def test_zweiter_aufruf(git_repo, capsys):
    wurzel = altes_projekt(git_repo)
    ziehe_um(wurzel)
    git_repo.git("commit", "-q", "-m", "Umzug")
    davor = abdruck(wurzel)
    capsys.readouterr()
    assert main(["umziehen", "--wurzel", str(wurzel)]) == 0
    assert "Nichts zu verschieben" in capsys.readouterr().out
    assert abdruck(wurzel) == davor and git_repo.git("status", "--porcelain") == ""


# [utest~test_anderer_ordner~1->req~EIN-0018~1]
def test_anderer_ordner(git_repo):
    altes_projekt(git_repo)
    wurzel = git_repo.wurzel
    toml = (wurzel / "nachweis.toml").read_text(encoding="utf-8").replace("[projekt]\n", '[projekt]\nlogo_auftraggeber = "logo.png"\n')
    git_repo.schreibe("nachweis.toml", toml + '\n[klaerungen]\ndatei = "klaerungen.md"\n')
    git_repo.schreibe("klaerungen.md", KLAERUNGEN)
    git_repo.schreibe("logo.png", "Bild")
    git_repo.commit("Liste und Logo im Wurzelordner")
    assert main(["umziehen", "--ordner", "anforderungen", "--wurzel", str(wurzel)]) == 0
    assert pfade.lies(wurzel) == pfade.Pfade("anforderungen/nachweise", "anforderungen/freigaben", "anforderungen/konventionen.md")
    konfig = einstellungen(wurzel)
    assert konfig["klaerungen"]["datei"] == "anforderungen/klaerungen.md"
    assert konfig["projekt"]["logo_auftraggeber"] == "anforderungen/logos/logo.png"
    for datei in ("nachweise/mp-01.toml", "freigaben/README.md", "konventionen.md", "klaerungen.md", "logos/logo.png"):
        assert (wurzel / "anforderungen" / datei).is_file(), datei
    assert not (wurzel / "nachweis").exists()


def werte(inhalt: object) -> list[str]:
    """Jede Zeichenkette aus nachweis.toml, auch in Listen."""
    if isinstance(inhalt, dict):
        return [w for v in inhalt.values() for w in werte(v)]
    if isinstance(inhalt, list):
        return [w for v in inhalt for w in werte(v)]
    return [inhalt] if isinstance(inhalt, str) else []


# [utest~test_beispielprojekt_zieht_vollstaendig_um~1->req~EIN-0018~1]
def test_beispielprojekt_zieht_vollstaendig_um(tmp_path):
    """Das Beispiel zeigt jede Einstellung (EIN-0019). Nennt eine künftige eine weitere Datei, fällt hier auf, dass
    ``umziehen`` sie nicht kennt."""
    repo = GitRepo(tmp_path / "beispiel")
    kopiere_beispiel(repo.wurzel)
    repo.schreibe(f"{pfade.lies(repo.wurzel).freigaben}/README.md", "Freigaben")
    repo.commit("Beispiel")
    ziehe_um(repo.wurzel, "anforderungen")
    dateien = repo.git("ls-files").splitlines()
    genannt = {w for w in werte(einstellungen(repo.wurzel)) if w in dateien or any(d.startswith(f"{w}/") for d in dateien)}
    assert {"anforderungen/klaerungen.md", "anforderungen/nachweise", "anforderungen/freigaben", "src"} <= genannt
    quellen = set(einstellungen(repo.wurzel)["trace"]["quellen"])
    assert [w for w in genannt - quellen if not w.startswith(("anforderungen/", "openspec/"))] == []


# ---------------------------------------------------------------- Randfälle


@pytest.mark.parametrize("ordner", ["", "..", "../daneben", ".", "/abs", "C:/abs", "openspec", "openspec/x"])
def test_ungeeigneter_ordner(git_repo, ordner):
    altes_projekt(git_repo)
    bricht_ab(git_repo, "--ordner", ordner=ordner)


def test_voraussetzungen(tmp_path, git_repo):
    with pytest.raises(umzug.UmzugFehler, match="in keinem Git-Repository"):
        umzug.plane(tmp_path, lambda args: subprocess.CompletedProcess(args, 128, "", "fatal: not a git repository"))
    git_repo.schreibe("a.txt", "a")
    git_repo.commit()
    bricht_ab(git_repo, "Kein nachweis.toml")


@pytest.mark.parametrize("zeilen", [
    '[historie]\numstellungen = [\n  "docs/a.csv",\n]\n',  # über mehrere Zeilen
    '[ "historie" ]\numstellungen = ["docs/a.csv"]\n',  # Abschnitt in Anführungszeichen
    'historie.umstellungen = ["docs/a.csv"]\n',  # Punktschreibweise
])
def test_ungewoehnliche_schreibweise_bricht_ab(git_repo, zeilen):
    wurzel = altes_projekt(git_repo)
    text = (wurzel / "nachweis.toml").read_text(encoding="utf-8")
    git_repo.schreibe("nachweis.toml", zeilen + text if zeilen.startswith("historie.") else text + zeilen)
    git_repo.schreibe("docs/a.csv", "alt;neu\n")
    git_repo.commit("Umstellung")
    assert "umstellungen" in bricht_ab(git_repo, "nachweis.toml: [historie] umstellungen ist anders geschrieben")


def test_ohne_abschnitte_und_mit_windows_zeilenenden(git_repo):
    wurzel = altes_projekt(git_repo, "# nur ein Kommentar\n")
    (wurzel / "nachweis.toml").write_bytes(b'[trace]\r\nquellen = ["openspec/specs"]\r\n')
    git_repo.commit("Windows")
    ziehe_um(wurzel)
    roh = (wurzel / "nachweis.toml").read_bytes()
    assert b"\n" not in roh.replace(b"\r\n", b"") and roh.startswith(b'[trace]\r\nquellen = ["openspec/specs"]\r\n\r\n[matrix]\r\n')
    assert pfade.lies(wurzel) == pfade.NEU
    assert einstellungen(wurzel)["mutation"]["vermerk"] == "nachweis/nachweise/mutation.json"


def test_fehlende_quelle_laesst_die_einstellung(git_repo):
    wurzel = altes_projekt(git_repo)
    git_repo.git("rm", "-r", "-q", "freigaben", "kunde", "docs")
    git_repo.commit("Weniger")
    ergebnis = ziehe_um(wurzel)
    assert ergebnis.verschoben == ["nachweise/ → nachweis/nachweise/"]
    assert ergebnis.bleibt == [
        f"{p} (nicht gefunden, die Einstellung bleibt)" for p in ("freigaben/", "docs/konventionen.md", "kunde/lastenheft.csv")
    ]
    konfig = einstellungen(wurzel)
    assert konfig["projekt"] == {"name": "Altbestand", "freigaben": "freigaben"}
    assert konfig["kundendokument"]["liste"] == "kunde/lastenheft.csv"
    assert "docs/konventionen.md Abschnitt 13" in (wurzel / "nachweis.toml").read_text(encoding="utf-8")


def test_datei_im_ordner_der_nachweise_zieht_getrennt_um(git_repo):
    wurzel = altes_projekt(git_repo, EINSTELLUNGEN + '\n[klaerungen]\ndatei = "nachweise/klaerungen.md"\n')
    git_repo.schreibe("nachweise/klaerungen.md", KLAERUNGEN)
    git_repo.commit("Klärungen")
    ziehe_um(wurzel)
    assert (wurzel / "nachweis/klaerungen.md").is_file() and (wurzel / "nachweis/nachweise/mp-01.toml").is_file()
    assert not (wurzel / "nachweise").exists() and not (wurzel / "nachweis/nachweise/klaerungen.md").exists()


def test_ordner_der_nachweise_heisst_wie_das_ziel(git_repo):
    altes_projekt(git_repo, EINSTELLUNGEN.replace('nachweise = "nachweise"', 'nachweise = "nachweis"'))
    git_repo.git("mv", "nachweise", "nachweis/alt")
    git_repo.commit("Nachweise direkt unter nachweis/")
    bricht_ab(git_repo, "läge im Ordner nachweis/, der selbst umzieht", "--ordner")
    ziehe_um(git_repo.wurzel, "ablage")
    assert (git_repo.wurzel / "ablage/nachweise/README.md").is_file()


def test_gescheitertes_git_mv_nimmt_alles_zurueck(git_repo):
    wurzel = altes_projekt(git_repo)
    davor = abdruck(wurzel)
    echt = stand.git_lauf(wurzel)
    aufrufe = []

    def git(args):
        if args[0] == "mv":
            aufrufe.append(args)
            if len(aufrufe) == 3:
                return subprocess.CompletedProcess(args, 128, "", "fatal: Datei gesperrt")
        return echt(args)

    with pytest.raises(umzug.UmzugFehler, match="Datei gesperrt. Es hat sich nichts geändert"):
        umzug.ziehe_um(wurzel, git)
    assert abdruck(wurzel) == davor and git_repo.git("status", "--porcelain") == ""


def test_projekt_im_unterordner_des_repositorys(tmp_path):
    repo = GitRepo(tmp_path / "mono")
    wurzel = repo.wurzel / "geraet"
    repo.schreibe("geraet/nachweis.toml", EINSTELLUNGEN)
    grundausstattung.lege_an(wurzel)
    repo.schreibe("nachweise/fremd.toml", "gehört einem anderen Projekt")
    repo.commit("Mono")
    ergebnis = ziehe_um(wurzel)
    assert (wurzel / "nachweis/nachweise/README.md").is_file() and (repo.wurzel / "nachweise/fremd.toml").is_file()
    assert "nachweise/ → nachweis/nachweise/" in ergebnis.verschoben
    assert all(z.startswith(("R  geraet/", "M  geraet/")) for z in repo.git("status", "--porcelain").splitlines())
