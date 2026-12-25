import re
import tomllib
from importlib import resources
from pathlib import Path

import pytest
from hilfen import befehle_der_kommandozeile, echtes_oft, messprotokoll, schluessel_der_vorlage
from nachweis import (
    __version__, ablauf, generator, grundausstattung, kennungen, klaerungen, kuerzel, matrix, pfade, pruefung,
    pruefzeugnis, stand,
)
from test_pruefzeugnis import beispiel_bericht

WURZEL = Path(__file__).resolve().parents[1]
SKILLS = list(grundausstattung.SKILL_ORTE)
ALLE = [
    "nachweis.toml",
    "nachweis/konventionen.md",
    "nachweis/nachweise/README.md",
    "nachweis/freigaben/README.md",
    "openspec/config.yaml",
    ".gitignore",
    "AGENTS.md",
    "CLAUDE.md",
    *SKILLS,
]


def lies_text(datei: Path) -> str:
    return datei.read_text(encoding="utf-8").replace("\r\n", "\n")


# [utest~test_leeres_projekt_bekommt_die_grundausstattung~1->req~EIN-0005~5]
def test_leeres_projekt_bekommt_die_grundausstattung(tmp_path):
    ergebnis = grundausstattung.lege_an(tmp_path)
    assert ergebnis.angelegt == ALLE and ergebnis.vorhanden == []
    assert all((tmp_path / pfad).is_file() for pfad in ALLE)
    konfig = tomllib.loads(lies_text(tmp_path / "nachweis.toml"))
    assert konfig["trace"]["quellen"] == ["openspec/specs", "src", "tests"] and "projekt" in konfig
    assert f"nachweis {__version__}" in lies_text(tmp_path / "nachweis/konventionen.md")
    assert "ausgabe/" in lies_text(tmp_path / ".gitignore")


# [utest~test_vorhandene_dateien_bleiben_unveraendert~1->req~EIN-0005~5]
def test_vorhandene_dateien_bleiben_unveraendert(tmp_path):
    (tmp_path / "openspec").mkdir()
    (tmp_path / "nachweis.toml").write_text("# eigene Einstellungen\n", encoding="utf-8")
    (tmp_path / "openspec/config.yaml").write_text("schema: spec-driven\n", encoding="utf-8")

    ergebnis = grundausstattung.lege_an(tmp_path)

    assert lies_text(tmp_path / "nachweis.toml") == "# eigene Einstellungen\n"
    assert lies_text(tmp_path / "openspec/config.yaml") == "schema: spec-driven\n"
    assert ergebnis.vorhanden == ["nachweis.toml", "openspec/config.yaml"]
    regeln = next(h for h in ergebnis.hinweise if h.startswith("openspec/config.yaml"))
    assert "rules:" in regeln and "Needs:" in regeln


def _hinweise(ergebnis: grundausstattung.Ergebnis, datei: str) -> list[str]:
    return [h for h in ergebnis.hinweise if h.startswith(f"{datei} gibt es schon")]


# [utest~test_openspec_regeln_vorhanden_ohne_hinweis~1->req~EIN-0005~5]
def test_openspec_regeln_vorhanden_ohne_hinweis(tmp_path):
    vorlage = grundausstattung.vorlage("openspec-config.yaml")
    regeln = vorlage[vorlage.index("rules:"):]
    config = tmp_path / "openspec/config.yaml"
    config.parent.mkdir()
    # Eigener Kopf und Windows-Zeilenenden, aber jede Regel steht darin: kein Hinweis.
    config.write_bytes(("schema: spec-driven\ncontext: |\n  Eigenes Projekt\n" + regeln).replace("\n", "\r\n").encode())
    assert _hinweise(grundausstattung.lege_an(tmp_path), "openspec/config.yaml") == []

    # Gegenprobe: Fehlt eine Regel, erscheint der Hinweis mit allen Regeln.
    erste_regel = next(z for z in regeln.splitlines() if z.strip().startswith("- "))
    config.write_bytes(("schema: spec-driven\n" + regeln.replace(erste_regel + "\n", "")).encode())
    hinweis = _hinweise(grundausstattung.lege_an(tmp_path), "openspec/config.yaml")
    assert len(hinweis) == 1 and erste_regel.strip() in hinweis[0]


# [utest~test_vorhandene_gitignore_nennt_nur_fehlende_zeilen~1->req~EIN-0005~5]
def test_vorhandene_gitignore_nennt_nur_fehlende_zeilen(tmp_path):
    gitignore = tmp_path / ".gitignore"
    gitignore.write_bytes(b"node_modules/\nausgabe/\n")
    hinweis = _hinweise(grundausstattung.lege_an(tmp_path), ".gitignore")
    assert len(hinweis) == 1 and "`.cache/`" in hinweis[0] and "`ausgabe/`" not in hinweis[0]
    assert gitignore.read_bytes() == b"node_modules/\nausgabe/\n"  # unverändert

    # Eingerückt zählt nicht: Git liest das Leerzeichen als Teil des Musters.
    gitignore.write_bytes(b"  ausgabe/\n.cache/\n")
    hinweis = _hinweise(grundausstattung.lege_an(tmp_path), ".gitignore")
    assert len(hinweis) == 1 and "`ausgabe/`" in hinweis[0] and "`.cache/`" not in hinweis[0]

    # Beide Zeilen da, auch mit Windows-Zeilenende: kein Hinweis.
    gitignore.write_bytes(b"node_modules/\r\nausgabe/\r\n.cache/\r\n")
    assert _hinweise(grundausstattung.lege_an(tmp_path), ".gitignore") == []


# [utest~test_zweiter_aufruf_ohne_hinweise~1->req~EIN-0005~5]
def test_zweiter_aufruf_ohne_hinweise(tmp_path):
    grundausstattung.lege_an(tmp_path)
    zweite = grundausstattung.lege_an(tmp_path)
    assert sorted(zweite.vorhanden) == sorted(ALLE) and zweite.angelegt == []
    assert len(zweite.hinweise) == 1 and zweite.hinweise[0].startswith("Nächste Schritte:")

    # Gegenprobe im selben Lauf: Fehlt danach eine Zeile, kommt genau ihr Hinweis dazu.
    (tmp_path / ".gitignore").write_text("ausgabe/\n", encoding="utf-8")
    dritte = grundausstattung.lege_an(tmp_path)
    assert len(dritte.hinweise) == 2 and _hinweise(dritte, ".gitignore") == [dritte.hinweise[0]]


# [utest~test_vorlage_nennt_pfade_unter_nachweis~1->req~EIN-0005~5]
def test_vorlage_nennt_pfade_unter_nachweis(tmp_path):
    for ohne_code in (False, True):
        ziel = tmp_path / ("ohne-code" if ohne_code else "mit-code")
        ziel.mkdir()
        grundausstattung.lege_an(ziel, ohne_code=ohne_code)
        text = lies_text(ziel / "nachweis.toml")
        konfig = tomllib.loads(text)
        assert pfade.aus_toml(konfig) == pfade.NEU
        assert (konfig["matrix"]["nachweise"], konfig["projekt"]["freigaben"]) == ("nachweis/nachweise", "nachweis/freigaben")
        assert konfig["projekt"]["konventionen"] == "nachweis/konventionen.md"
        # Auskommentierte Abschnitte einschalten: So nutzt ein Projekt sie, also müssen ihre Beispiele stimmen.
        an = tomllib.loads(re.sub(r"^# (?=\[(?:kundendokument|klaerungen|glossar|historie)\]|[a-z_]+ = )", "", text, flags=re.MULTILINE))
        beispiele = [
            an["kundendokument"]["liste"], an["kundendokument"]["nicht_uebernommen"], an["klaerungen"]["datei"],
            an["glossar"]["datei"], *an["historie"]["umstellungen"], *re.findall(r'"([^"]*logos/[^"]*)"', text),
        ]
        assert len(beispiele) == 6 and all(b.startswith("nachweis/") for b in beispiele), beispiele
        assert "docs/" not in text and '"kunde/' not in text
        assert ohne_code or konfig["mutation"]["vermerk"] == "nachweis/nachweise/mutation.json"


# [utest~test_bestehendes_projekt_behaelt_seine_pfade~1->req~EIN-0005~5]
def test_bestehendes_projekt_behaelt_seine_pfade(tmp_path):
    (tmp_path / "nachweis.toml").write_text('[projekt]\nname = "Altbestand"\n', encoding="utf-8")
    ergebnis = grundausstattung.lege_an(tmp_path)
    assert {"docs/konventionen.md", "nachweise/README.md", "freigaben/README.md"} <= set(ergebnis.angelegt)
    assert not (tmp_path / "nachweis").exists()
    assert "binding rules are in docs/konventionen.md" in lies_text(tmp_path / "openspec/config.yaml")
    for datei in ("nachweise/README.md", "freigaben/README.md"):
        assert "`docs/konventionen.md`" in lies_text(tmp_path / datei)
    schritte = ergebnis.hinweise[-1]
    assert "Regeln: docs/konventionen.md" in schritte and "nachweis/" not in schritte.replace("nachweis/vorlagen", "")


# [utest~test_hinweise_nennen_die_pfade_des_projekts~1->req~EIN-0005~5]
def test_hinweise_nennen_die_pfade_des_projekts(tmp_path):
    neu = grundausstattung.lege_an(tmp_path, ohne_code=True).hinweise[-1]
    assert "Regeln: nachweis/konventionen.md" in neu and "nachweis/nachweise/" in neu
    assert 'datei = "nachweis/klaerungen.md"' in klaerungen.einrichten(pfade.NEU)
    assert "nachweis/konventionen.md Abschnitt 14" in klaerungen.einrichten(pfade.NEU)
    alt = klaerungen.einrichten(pfade.VORGABE)
    assert 'datei = "docs/klaerungen.md"' in alt and "(docs/konventionen.md Abschnitt 14)" in alt
    assert 'datei = "klaerungen.md"' in klaerungen.einrichten(pfade.Pfade(konventionen="regeln.md"))
    # Konventionen außerhalb des Projekts, wie im Beispiel: Vorgeschlagen wird trotzdem ein Ort im Projekt.
    geteilt = pfade.Pfade("nachweis/nachweise", "nachweis/freigaben", "../docs/konventionen.md")
    assert 'datei = "nachweis/klaerungen.md"' in klaerungen.einrichten(geteilt)
    assert "../docs/konventionen.md Abschnitt 14" in klaerungen.einrichten(geteilt)


def test_pfade_in_jeder_schreibweise(tmp_path):
    assert pfade.lies(tmp_path) == pfade.VORGABE  # keine nachweis.toml
    toml = tmp_path / "nachweis.toml"
    toml.write_bytes("\ufeff[matrix]\nnachweise = './belege/'\n[projekt]\nfreigaben = ''\nkonventionen = 'a\\b.md'\n".encode())
    assert pfade.lies(tmp_path) == pfade.Pfade("belege", "freigaben", "a/b.md")
    toml.write_bytes(b"[matrix\n")
    with pytest.raises(pfade.PfadFehler, match="nachweis.toml ist nicht lesbar"):
        pfade.lies(tmp_path)


def test_vorlage_gitignore_enthaelt_die_pflichtzeilen():
    assert grundausstattung.fehlende_zeilen(grundausstattung.vorlage("gitignore"), grundausstattung.GITIGNORE_PFLICHT) == []


# [utest~test_projekt_ohne_software~1->req~EIN-0005~5]
def test_projekt_ohne_software(tmp_path):
    ergebnis = grundausstattung.lege_an(tmp_path, ohne_code=True)
    assert "openspec/specs/beispiel/spec.md" in ergebnis.angelegt
    konfig = tomllib.loads(lies_text(tmp_path / "nachweis.toml"))
    assert konfig["trace"]["quellen"] == ["openspec/specs"] and konfig["matrix"]["junit"] == []
    (beispiel,) = kennungen.sammle(tmp_path / "openspec/specs")
    assert beispiel.kennungen == ("req~FNC-0001~1",) and "Needs: meas" in beispiel.text
    assert kennungen.pruefe([beispiel]) == []


def test_konventionen_verweisen_auf_die_passende_version(tmp_path):
    text = grundausstattung.konventionen()
    assert text.startswith(f"<!-- Stand: nachweis {__version__}.")
    assert "](../" not in text
    assert f"{grundausstattung.REPOSITORY}/blob/v{__version__}/tests/daten/" in text


def test_vorlagen_entsprechen_den_quellen_im_repository():
    # Die Vorlagen sind Kopien; die Quelle ist docs/konventionen.md bzw. openspec/config.yaml dieses Repositorys.
    # Schlägt der Test fehl: Datei nach src/nachweis/vorlagen/<name>.vorlage kopieren, in openspec-config.yaml mit dem
    # Platzhalter {{KONVENTIONEN}} statt des Pfads.
    orte = pfade.lies(WURZEL)
    assert orte.konventionen == "docs/konventionen.md"
    for vorlage, quelle in (("konventionen.md", "docs/konventionen.md"), ("openspec-config.yaml", "openspec/config.yaml")):
        text = orte.setze_ein(grundausstattung.vorlage(vorlage)).replace("\r\n", "\n")
        assert text == lies_text(WURZEL / quelle), quelle


def test_probe_ohne_software_mit_echtem_openfasttrace(git_repo, tmp_path):
    grundausstattung.lege_an(git_repo.wurzel, ohne_code=True)
    git_repo.schreibe("nachweis/nachweise/mp-01-genauigkeit.toml", messprotokoll("req~FNC-0001~1"))
    git_repo.commit("Grundausstattung und erstes Messprotokoll")
    oft_lauf = echtes_oft(git_repo.wurzel)
    git = stand.git_lauf(git_repo.wurzel)

    ergebnis = pruefung.pruefe_projekt(git_repo.wurzel, oft_lauf)
    assert ergebnis.ok, ergebnis.befunde

    m, gruende, dateien = generator.abnahme(git_repo.wurzel, oft_lauf, git, tmp_path / "aus")
    assert m.anzahl()[matrix.ERFUELLT] == 1 and len(m.zeilen) == 1
    assert gruende == ["Es gibt keine Baseline: Der Anforderungsstand ist nicht vom Auftraggeber freigegeben."]
    assert all(d.is_file() for d in dateien)


def _regeln_ohne_schluesselpaar(text: str) -> list[str]:
    """Listeneinträge unter rules:, die YAML als Schlüssel-Wert-Paar liest (ungequotet mit „: “ oder „:“ am Ende).
    OpenSpec verwirft dann alle Regeln des Abschnitts."""
    falsch = []
    for zeile in text[text.index("rules:"):].splitlines():
        eintrag = zeile.strip()
        if not eintrag.startswith("- "):
            continue
        wert = eintrag[2:]
        gequotet = len(wert) > 1 and wert[0] == wert[-1] and wert[0] in "'\""
        if not gequotet and (": " in wert or wert.endswith(":")):
            falsch.append(wert)
    return falsch


# [utest~test_openspec_regeln_sind_zeichenketten~1->req~EIN-0005~5]
def test_openspec_regeln_sind_zeichenketten():
    for datei in (
        WURZEL / "src/nachweis/vorlagen/openspec-config.yaml.vorlage",
        WURZEL / "openspec/config.yaml",
        WURZEL / "beispiel/openspec/config.yaml",
    ):
        assert _regeln_ohne_schluesselpaar(datei.read_text(encoding="utf-8")) == [], datei


def test_pruefung_der_regeln_erkennt_schluesselpaar():
    assert _regeln_ohne_schluesselpaar("rules:\n  specs:\n    - Zeile `Feld: wert` steht\n") == ["Zeile `Feld: wert` steht"]
    assert _regeln_ohne_schluesselpaar("rules:\n  specs:\n    - 'Zeile `Feld: wert` steht'\n") == []


# [utest~test_init_nennt_openspec_als_naechsten_schritt~1->req~EIN-0005~5]
def test_init_nennt_openspec_als_naechsten_schritt(tmp_path):
    schritte = grundausstattung.lege_an(tmp_path).hinweise[-1]
    befehl = next(z.strip() for z in schritte.splitlines() if "@fission-ai/openspec@" in z)
    assert befehl.startswith(f"npx --yes @fission-ai/openspec@{ablauf.OPENSPEC_VERSION} init --tools ")
    assert "--language" not in befehl and "--scope project" in befehl
    assert "Ohne --language: Die Sprache steht schon in openspec/config.yaml" in schritte


# ---------------------------------------------------------------- Anweisungen für KI-Assistenten (1.3.0)

ALTER_ABSCHNITT = "<!-- nachweis:anfang 0.9.0 · alt -->\nalter Text\n<!-- nachweis:ende -->"
ALTER_SKILL = '---\nname: nachweis\nmetadata:\n  version: "0.9.0"\n---\n\nalter Skill\n'


def lege_alten_skill_an(wurzel: Path, text: str = ALTER_SKILL) -> None:
    for ort in SKILLS:
        (wurzel / ort).parent.mkdir(parents=True, exist_ok=True)
        (wurzel / ort).write_bytes(text.encode("utf-8"))


# [utest~test_leeres_projekt_bekommt_ki_anweisungen~1->req~EIN-0009~2]
def test_leeres_projekt_bekommt_ki_anweisungen(tmp_path):
    grundausstattung.lege_an(tmp_path)
    assert "@AGENTS.md" in lies_text(tmp_path / "CLAUDE.md").splitlines()
    agents = lies_text(tmp_path / "AGENTS.md")
    assert agents.startswith(f"<!-- nachweis:anfang {__version__} ")
    assert agents.rstrip("\n").endswith("<!-- nachweis:ende -->")
    for ort in SKILLS:
        assert lies_text(tmp_path / ort) == grundausstattung.skill()


# [utest~test_abschnitt_nennt_pruefbefehle_und_grenzen~1->req~EIN-0009~2]
def test_abschnitt_nennt_pruefbefehle_und_grenzen():
    text = grundausstattung.agents_abschnitt()
    assert "`python -m nachweis pruefen`" in text and "`python -m nachweis validiere`" in text
    grenze = next(punkt for punkt in text.split("\n- ") if punkt.startswith("Nie anlegen oder ändern"))
    assert "`nachweis/nachweise/`" in grenze and "`nachweis/freigaben/`" in grenze
    assert "`nachweis/konventionen.md`" in text
    assert "\n- Keine Tags setzen" in text


# [utest~test_anweisungen_mit_eigenen_pfaden~1->req~EIN-0009~2]
def test_anweisungen_mit_eigenen_pfaden(tmp_path):
    (tmp_path / "nachweis.toml").write_text(
        '[matrix]\nnachweise = "belege"\n[projekt]\nfreigaben = "freigaben"\nkonventionen = "regeln.md"\n', encoding="utf-8"
    )
    grundausstattung.lege_an(tmp_path)
    for pfad in ("AGENTS.md", *SKILLS):
        text = lies_text(tmp_path / pfad)
        assert "`belege/`" in text and "`freigaben/`" in text and "`regeln.md`" in text, pfad
        assert "nachweis/nachweise/" not in text and "nachweis/konventionen.md" not in text, pfad
        assert "nachweis/freigaben/" not in text and "{{" not in text, pfad


# [utest~test_vorhandene_agents_md_ohne_abschnitt_bleibt_unveraendert~1->req~EIN-0009~2]
def test_vorhandene_agents_md_ohne_abschnitt_bleibt_unveraendert(tmp_path):
    (tmp_path / "AGENTS.md").write_bytes(b"# Eigene Regeln\n")
    ergebnis = grundausstattung.lege_an(tmp_path)
    assert (tmp_path / "AGENTS.md").read_bytes() == b"# Eigene Regeln\n"
    assert "AGENTS.md" in ergebnis.vorhanden and ergebnis.aktualisiert == []
    hinweis = next(h for h in ergebnis.hinweise if h.startswith("AGENTS.md"))
    assert grundausstattung.agents_abschnitt().rstrip("\n") in hinweis


# [utest~test_vorhandene_claude_md_bleibt_unveraendert~1->req~EIN-0009~2]
def test_vorhandene_claude_md_bleibt_unveraendert(tmp_path):
    (tmp_path / "CLAUDE.md").write_bytes(b"Eigene Anweisungen\n")
    ergebnis = grundausstattung.lege_an(tmp_path)
    assert (tmp_path / "CLAUDE.md").read_bytes() == b"Eigene Anweisungen\n"
    assert "CLAUDE.md" in ergebnis.vorhanden
    assert any(h.startswith("CLAUDE.md") and "@AGENTS.md" in h for h in ergebnis.hinweise)


def test_claude_md_mit_einbindung_ohne_hinweis(tmp_path):
    (tmp_path / "CLAUDE.md").write_bytes(b"# Projekt\n\n@AGENTS.md\n")
    ergebnis = grundausstattung.lege_an(tmp_path)
    assert not any(h.startswith("CLAUDE.md") for h in ergebnis.hinweise)


# [utest~test_skill_nennt_jeden_befehl~1->req~EIN-0010~1]
def test_skill_nennt_jeden_befehl():
    zeilen = [z for z in grundausstattung.skill().splitlines() if z.startswith("| `python -m nachweis ")]
    befehle = befehle_der_kommandozeile()
    assert "init" in befehle and "oft" in befehle
    for befehl in befehle:
        zeile = next((z for z in zeilen if z.split("`")[1].split()[3] == befehl), None)
        assert zeile is not None, f"Befehl {befehl} fehlt im Skill"
        assert len(zeile.split("|")[2].strip()) > 15, f"Zweck von {befehl} fehlt im Skill"


# [utest~test_skill_beschreibt_die_ablaeufe~1->req~EIN-0010~1]
def test_skill_beschreibt_die_ablaeufe():
    assert re.findall(r"^### \d\. (.+)$", grundausstattung.skill(), re.MULTILINE) == [
        "Anforderung anlegen",
        "Umsetzen",
        "Befunde der Prüfung beheben",
        "Manuellen Nachweis vorbereiten",
        "Freigabe",
        "Abnahme",
        "Bestehende Planung übernehmen",
        "Prüfzeugnis eines Bestandteils sichten",
        "Kundendokument übernehmen",
    ]


def ablauf_sichten() -> str:
    text = grundausstattung.skill()
    return text[text.index("### 8. Prüfzeugnis eines Bestandteils sichten"):text.index("### 9. Kundendokument übernehmen")]


def _abschnitt(text: str, titel: str) -> str:
    """Der Abschnitt mit dieser Überschrift, Zeilenumbrüche als Leerzeichen."""
    beginn = text.index(titel)
    return " ".join(re.split(r"\n#{2,4} ", text[beginn + len(titel):])[0].split())


# [utest~test_skill_baseline_vor_der_umsetzung~1->req~EIN-0020~1]
def test_skill_baseline_vor_der_umsetzung():
    skill = grundausstattung.skill()
    ablauf = _abschnitt(skill, "### 17. Baseline vor der Umsetzung\n")
    assert re.findall(r"\d\. \*\*(\w+):\*\*", ablauf) == ["Archivieren", "Prüfen", "Freigeben", "Umsetzen"]
    for titel in ("### 2. Umsetzen\n", "### 5. Freigabe\n", "### 7. Bestehende Planung übernehmen\n"):
        assert "Ablauf 17" in _abschnitt(skill, titel), titel
    # Die rote Prüfung ist angekündigt, bevor jemand diesen Weg geht.
    assert "`python -m nachweis pruefen` endet jetzt mit 1" in ablauf and "Bis alles umgesetzt ist, bleibt die Prüfung rot" in ablauf
    assert "sperrt sie in dieser Zeit jeden Merge. Wie das Projekt damit umgeht, entscheidet ein Mensch." in ablauf


# [utest~test_beide_wege_zu_archivieren_stehen_ueberall~1->req~EIN-0020~1]
def test_beide_wege_zu_archivieren_stehen_ueberall():
    """Wo das Archivieren mit der Umsetzung verlangt wird, steht auch die Ausnahme."""
    konventionen = grundausstattung.konventionen()
    for titel in ("### Baseline vor der Umsetzung\n", "## 16. Historie\n"):
        assert "Baseline vor der Umsetzung" in titel + _abschnitt(konventionen, titel), titel
    assert "im selben Pull Request archiviert, der ihn umsetzt" in _abschnitt(konventionen, "### Baseline vor der Umsetzung\n")
    repo = Path(__file__).resolve().parents[1]
    regeln = [grundausstattung.vorlage("openspec-config.yaml"), *(lies_text(repo / o / "openspec/config.yaml") for o in ("", "beispiel"))]
    for text in regeln:
        assert "Archivieren im selben PR wie die Umsetzung" in text
        assert "Ausnahme ist eine Baseline, die vor der Umsetzung freigegeben wird." in text


# [utest~test_skill_sichten_mit_fester_form~1->req~EIN-0015~2]
def test_skill_sichten_mit_fester_form():
    ablauf = ablauf_sichten()
    assert "`python -m nachweis sichte <bericht>`" in ablauf and "Nichts selbst nachrechnen" in ablauf
    assert "`bestandteile.toml`" in ablauf and "mit dem Wert `pruefsumme`" in ablauf
    form = ablauf.split("   ```\n", 2)[1]
    zeilen = [z.strip().split(":", 1)[0] for z in form.splitlines() if z.strip()]
    assert zeilen == [
        "Bestandteil", "Prüfsumme", "Stückliste", "Abnahmefähig", "Offene Anforderungen", "Begründete Abweichungen",
        "Auffälligkeiten",
    ]
    assert "<name> <version> (Commit <commit>, Tag <Tags> | kein Tag)" in form
    assert "passt | passt nicht" in form and "stimmt überein | weicht ab: <was> | kein Eintrag" in form
    # Die Zeile Prüfsumme übernimmt das Wort aus der Ausgabe von sichte.
    assert pruefzeugnis.sichte(beispiel_bericht()).zeilen[1].startswith("Prüfsumme: passt (")


# [utest~test_skill_sichten_schlaegt_den_datensatz_nur_vor~1->req~EIN-0015~2]
def test_skill_sichten_schlaegt_den_datensatz_nur_vor():
    ablauf = ablauf_sichten()
    assert "**Keinen Nachweisdatensatz anlegen**" in ablauf
    assert "Inspektionsdatensatz als Text vorschlagen" in ablauf
    vorschlag = ablauf.split("   ```\n", 4)[3]
    assert 'methode  = "inspektion"' in vorschlag and "anhaenge = [" in vorschlag
    assert "Anlegen tut ihn der Mensch" in ablauf
    # Die Grenze des Skills gilt weiter für jeden Ablauf.
    assert "Datensätze unter `nachweis/nachweise/` und `nachweis/freigaben/` legt nur ein Mensch an." in grundausstattung.skill()


# [utest~test_skill_gleicht_version_und_tag_ab~1->req~EIN-0015~2]
def test_skill_gleicht_version_und_tag_ab():
    ablauf = " ".join(ablauf_sichten().split())
    assert "Die Version der Stückliste ist belegt, wenn ein Tag in der Zeile Stand gleich der Version ist, mit oder " \
        "ohne vorangestelltes „v“" in ablauf
    assert "Version `2.1.0` passt zu `v2.1.0` und zu `2.1.0`" in ablauf
    # Ohne Tag: nicht belegt und eine Auffälligkeit – mit den Wörtern, die sichte ausgibt.
    assert "„weicht ab: Version nicht belegt“" in ablauf and "„Bericht nennt keinen Tag“" in ablauf
    assert f"„{pruefzeugnis.KEIN_TAG}“" in ablauf and "„Tag nicht im Bericht“" in ablauf
    assert pruefzeugnis.TAG_NICHT_IM_BERICHT.startswith("Tag nicht im Bericht")


def abschnitt_einstellungen() -> str:
    text = grundausstattung.skill()
    return text[text.index("## Einstellungen"):text.index("## Die Matrix lesen")]


# [utest~test_skill_nennt_jede_einstellung_der_vorlagen~1->req~EIN-0017~1]
def test_skill_nennt_jede_einstellung_der_vorlagen():
    zeilen = [z.split("|") for z in abschnitt_einstellungen().splitlines() if z.startswith("| `[")]
    im_skill = {(z[1].strip().strip("`[]"), s) for z in zeilen for s in re.findall(r"`([a-z_]+)`", z[2])}
    im_skill |= {("kuerzel", "") for z in zeilen if z[1].strip() == "`[kuerzel]`"}
    assert all(len(z[3].strip()) > 15 and z[4].strip() for z in zeilen)  # Bedeutung und Beispiel
    vorlagen = schluessel_der_vorlage("nachweis.toml") | schluessel_der_vorlage("nachweis-ohne-code.toml")
    assert {("projekt", "kopfzeile"), ("pruefzeugnis", "interne"), ("projekt", "logo_auftraggeber"), ("kuerzel", ""), ("mutation", "vermerk")} <= vorlagen
    assert vorlagen - im_skill == set()
    # Gegenprobe: Ein neuer Schlüssel in einer Vorlage fiele auf.
    assert ("matrix", "neu") not in im_skill


# [utest~test_skill_aendert_einstellung_auf_zuruf~1->req~EIN-0017~1]
def test_skill_aendert_einstellung_auf_zuruf():
    text = " ".join(abschnitt_einstellungen().split())
    schritte = re.findall(r"\d\. ([^.]*)", text)
    assert "Den Schlüssel im genannten Abschnitt von `nachweis.toml` setzen" in text
    assert "`python -m nachweis pruefen` aufrufen" in text and "Die Änderung committen" in text
    assert text.index("`nachweis.toml` setzen") < text.index("`python -m nachweis pruefen` aufrufen") < text.index(
        "Die Änderung committen"
    )
    assert len(schritte) >= 3


def ablauf_vergleichen() -> str:
    text = grundausstattung.skill()
    return " ".join(text[text.index("### 16. Stände vergleichen"):text.index("## Befehle")].split())


# [utest~test_skill_uebersetzt_freie_worte~1->req~VGL-0009~1]
def test_skill_uebersetzt_freie_worte():
    """Für „die neuesten Änderungen“ steht die Reihenfolge fest, jede andere Umschreibung hat ihren Aufruf."""
    text = ablauf_vergleichen()
    neueste = text[text.index("| „die neuesten Änderungen“ |"):text.index("| „was du gerade gemacht hast“ |")]
    folge = ["nicht eingecheckte Änderungen", "`vergleich`", "offener Vorschlag", "`vergleich --vorschlag NAME`",
             "letzte Commit, der Anforderungen geändert hat", "`vergleich COMMIT~1 COMMIT`"]
    stellen = [neueste.index(x) for x in folge]
    assert "der erste Fall, der zutrifft" in neueste and stellen == sorted(stellen)
    for worte in ("seit der letzten Freigabe", "letzte Woche gegen heute", "was dieser Pull Request ändert"):
        assert f"| „{worte}“ |" in text


# [utest~test_skill_nennt_staende_und_fragt~1->req~VGL-0009~1]
def test_skill_nennt_staende_und_fragt():
    text = ablauf_vergleichen()
    nennen, fragen = "**Beide Stände nennen, bevor das Dokument entsteht,** mit Name, Commit und Datum", "**Passen mehrere Deutungen, fragen,**"
    assert text.index(nennen) < text.index(fragen) < text.index("4. Den Befehl aufrufen.")


# [utest~test_skill_beschreibung_nicht_zu_lang~1->req~EIN-0010~1]
def test_skill_beschreibung_nicht_zu_lang():
    """Assistenten lesen von der Beschreibung höchstens 1024 Zeichen; was danach steht, löst den Skill nicht aus."""
    beschreibung = re.search(r"^description: (.+)$", grundausstattung.skill(), re.MULTILINE).group(1)
    assert len(beschreibung) <= 1024
    assert ": " not in beschreibung and " #" not in beschreibung  # sonst wäre es kein einfacher YAML-Text


def test_skill_kopf_traegt_name_und_version():
    text = grundausstattung.skill()
    assert text.startswith("---\nname: nachweis\n") and "{{" not in text
    assert grundausstattung.skill_version(text) == grundausstattung.INSTALLIERT
    assert f"@fission-ai/openspec@{ablauf.OPENSPEC_VERSION} " in text


# [utest~test_aeltere_anweisungen_werden_ersetzt~1->req~EIN-0011~2]
def test_aeltere_anweisungen_werden_ersetzt(tmp_path):
    vorher, nachher = "# Projekt\n\nEigene Regel.\n\n", "\n\n## Weiteres\n"
    (tmp_path / "AGENTS.md").write_bytes((vorher + ALTER_ABSCHNITT + nachher).encode("utf-8"))
    lege_alten_skill_an(tmp_path)

    ergebnis = grundausstattung.lege_an(tmp_path)

    assert ergebnis.aktualisiert == ["AGENTS.md", *SKILLS]
    neu = (tmp_path / "AGENTS.md").read_bytes().decode("utf-8")
    assert neu == vorher + grundausstattung.agents_abschnitt().rstrip("\n") + nachher
    for ort in SKILLS:
        assert lies_text(tmp_path / ort) == grundausstattung.skill()


def test_zeilenenden_um_den_abschnitt_bleiben(tmp_path):
    vorher, nachher = "# Projekt\r\n\r\n", "\r\nEnde\r\n"
    (tmp_path / "AGENTS.md").write_bytes((vorher + ALTER_ABSCHNITT.replace("\n", "\r\n") + nachher).encode("utf-8"))
    grundausstattung.lege_an(tmp_path)
    neu = (tmp_path / "AGENTS.md").read_bytes().decode("utf-8")
    assert neu.startswith(vorher) and neu.endswith(nachher) and "\n" not in neu.replace("\r\n", "")
    assert f"nachweis:anfang {__version__}" in neu


# [utest~test_anweisungen_gleicher_version_bleiben~1->req~EIN-0011~2]
def test_anweisungen_gleicher_version_bleiben(tmp_path):
    grundausstattung.lege_an(tmp_path)
    agents = tmp_path / "AGENTS.md"
    # Eigener Text um den Abschnitt und Windows-Zeilenenden, etwa aus einem Checkout, sind keine Abweichung.
    agents.write_bytes(b"# Projekt\r\n\r\n" + agents.read_bytes().replace(b"\n", b"\r\n") + b"\r\n## Weiteres\r\n")
    skill = tmp_path / SKILLS[0]
    skill.write_bytes(skill.read_bytes().replace(b"\n", b"\r\n"))
    davor = {pfad: (tmp_path / pfad).read_bytes() for pfad in ALLE}

    ergebnis = grundausstattung.lege_an(tmp_path)

    assert ergebnis.angelegt == [] and ergebnis.aktualisiert == [] and ergebnis.vorhanden == ALLE
    assert {pfad: (tmp_path / pfad).read_bytes() for pfad in ALLE} == davor
    assert grundausstattung.veraltete_anweisungen(tmp_path) == []


# [utest~test_andere_pfade_erneuern_die_anweisungen~1->req~EIN-0011~2]
def test_andere_pfade_erneuern_die_anweisungen(tmp_path):
    vorher, nachher = "# Projekt\n\nEigene Regel.\n\n", "\n## Weiteres\n"
    toml = tmp_path / "nachweis.toml"
    toml.write_text("[projekt]\n", encoding="utf-8")  # Vorgaben: nachweise/, freigaben/, docs/konventionen.md
    grundausstattung.lege_an(tmp_path)
    agents = tmp_path / "AGENTS.md"
    agents.write_bytes((vorher + lies_text(agents) + nachher).encode("utf-8"))
    assert "`nachweise/`" in lies_text(agents) and grundausstattung.veraltete_anweisungen(tmp_path) == []

    toml.write_text('[matrix]\nnachweise = "nachweis/nachweise"\n', encoding="utf-8")
    (hinweis,) = grundausstattung.veraltete_anweisungen(tmp_path)
    assert "andere Pfade als nachweis.toml" in hinweis and "`python -m nachweis init`" in hinweis
    assert "Abschnitt in AGENTS.md" in hinweis and all(ort in hinweis for ort in SKILLS)

    ergebnis = grundausstattung.lege_an(tmp_path)
    assert ergebnis.aktualisiert == ["AGENTS.md", *SKILLS]
    neu = lies_text(agents)
    assert neu.startswith(vorher + "<!-- nachweis:anfang") and neu.endswith("<!-- nachweis:ende -->\n" + nachher)
    for pfad in ("AGENTS.md", *SKILLS):
        text = lies_text(tmp_path / pfad)
        assert "`nachweis/nachweise/`" in text and "`nachweise/`" not in text, pfad
    assert grundausstattung.veraltete_anweisungen(tmp_path) == []


def test_von_hand_geaenderter_abschnitt_wird_erneuert(tmp_path):
    # Die Anfangsmarke sagt es: „Änderungen hier gehen verloren“.
    grundausstattung.lege_an(tmp_path)
    agents = tmp_path / "AGENTS.md"
    davor = agents.read_bytes()
    agents.write_bytes(davor.replace(b"Keine Tags setzen", b"Tags setzen"))
    assert "von Hand geändert: Abschnitt in AGENTS.md" in grundausstattung.veraltete_anweisungen(tmp_path)[0]
    assert grundausstattung.lege_an(tmp_path).aktualisiert == ["AGENTS.md"] and agents.read_bytes() == davor


def test_neuere_anweisungen_bleiben(tmp_path):
    (tmp_path / "AGENTS.md").write_bytes(ALTER_ABSCHNITT.replace("0.9.0", "99.0.0").encode("utf-8"))
    lege_alten_skill_an(tmp_path, ALTER_SKILL.replace("0.9.0", "99.0.0"))
    ergebnis = grundausstattung.lege_an(tmp_path)
    assert ergebnis.aktualisiert == []
    assert lies_text(tmp_path / "AGENTS.md") == ALTER_ABSCHNITT.replace("0.9.0", "99.0.0")
    assert grundausstattung.veraltete_anweisungen(tmp_path) == []


def test_abschnitt_ohne_endmarke_bleibt_unveraendert(tmp_path):
    text = "<!-- nachweis:anfang 0.9.0 · alt -->\nvom Projekt geändert\n"
    (tmp_path / "AGENTS.md").write_bytes(text.encode("utf-8"))
    ergebnis = grundausstattung.lege_an(tmp_path)
    assert lies_text(tmp_path / "AGENTS.md") == text and "AGENTS.md" in ergebnis.vorhanden
    assert any("Endmarke" in h for h in ergebnis.hinweise)


def test_skill_ohne_lesbare_version_bleibt_unveraendert(tmp_path):
    lege_alten_skill_an(tmp_path, "Eigener Skill ohne Kopf\n")
    ergebnis = grundausstattung.lege_an(tmp_path)
    assert all(lies_text(tmp_path / ort) == "Eigener Skill ohne Kopf\n" for ort in SKILLS)
    assert sum("nicht lesbar" in h for h in ergebnis.hinweise) == 2


# [utest~test_angelegte_anweisungen_nennen_cc0~1->req~EIN-0013~1]
def test_angelegte_anweisungen_nennen_cc0(tmp_path):
    grundausstattung.lege_an(tmp_path)
    for pfad in ("nachweis/konventionen.md", "AGENTS.md", *SKILLS):
        assert "CC0-1.0" in lies_text(tmp_path / pfad), pfad


# [utest~test_paket_enthaelt_den_lizenztext_cc0~1->req~EIN-0013~1]
def test_paket_enthaelt_den_lizenztext_cc0():
    text = (resources.files("nachweis") / "vorlagen" / "LICENSE").read_text(encoding="utf-8")
    assert text.startswith("Creative Commons Legal Code\n\nCC0 1.0 Universal\n")
    pyproject = tomllib.loads(lies_text(WURZEL / "pyproject.toml"))
    assert pyproject["project"]["license"] == "Apache-2.0 AND CC0-1.0"
    assert pyproject["project"]["license-files"] == ["LICENSE", "src/nachweis/vorlagen/LICENSE"]
    assert "vorlagen/LICENSE" in pyproject["tool"]["setuptools"]["package-data"]["nachweis"]


def test_bytes_ausserhalb_von_utf8_bleiben(tmp_path):
    vorher = "# Règles\n".encode("cp1252")  # kein UTF-8
    (tmp_path / "AGENTS.md").write_bytes(vorher + ALTER_ABSCHNITT.encode("utf-8") + b"\n")
    assert grundausstattung.veraltete_anweisungen(tmp_path) != []
    grundausstattung.lege_an(tmp_path)
    neu = (tmp_path / "AGENTS.md").read_bytes()
    assert neu.startswith(vorher) and f"nachweis:anfang {__version__}".encode() in neu


# ---------------------------------------------------------------- Standardlegende der Bereichskürzel (1.5.0)

STANDARDLEGENDE = {
    "FNC": "Funktion", "PFM": "Leistung", "INF": "Schnittstellen", "SAF": "Safety", "SEC": "Security",
    "REL": "Zuverlässigkeit", "USE": "Bedienbarkeit", "MNT": "Wartbarkeit", "REG": "Normen und Recht",
}


def legende_der_konventionen(text: str) -> dict[str, str]:
    abschnitt = text[text.index("**Standardlegende**"):]
    abschnitt = abschnitt[:abschnitt.index("\n\n", abschnitt.index("| Kürzel |"))]
    return dict(re.findall(r"^\| `([A-Z]{3})` \| ([^|]+?) \|", abschnitt, re.MULTILINE))


# [utest~test_init_legt_die_standardlegende_an~1->req~EIN-0005~5]
def test_init_legt_die_standardlegende_an(tmp_path):
    for ohne_code in (False, True):
        ziel = tmp_path / ("ohne-code" if ohne_code else "mit-code")
        ziel.mkdir()
        grundausstattung.lege_an(ziel, ohne_code=ohne_code)
        konfig = pruefung.lies_konfiguration(ziel)
        assert konfig.legende is not None and konfig.legende.bereiche == STANDARDLEGENDE, ohne_code
        assert kuerzel.pruefe_legende(konfig.legende, ziel / "nachweis.toml") == []


def test_standardlegende_in_vorlagen_und_konventionen_gleich():
    # Drei Stellen nennen die Standardlegende; weicht eine ab, fällt es hier auf.
    for vorlage in ("nachweis.toml", "nachweis-ohne-code.toml"):
        assert tomllib.loads(grundausstattung.vorlage(vorlage))["kuerzel"] == STANDARDLEGENDE, vorlage
    assert legende_der_konventionen(grundausstattung.konventionen()) == STANDARDLEGENDE
    assert legende_der_konventionen("**Standardlegende**\n\n| Kürzel |\n| `ABC` | X |\n\nEnde") == {"ABC": "X"}


def test_beispielanforderung_passt_zur_standardlegende(tmp_path):
    grundausstattung.lege_an(tmp_path, ohne_code=True)
    konfig = pruefung.lies_konfiguration(tmp_path)
    anforderungen = kennungen.sammle(tmp_path / "openspec/specs")
    assert kuerzel.pruefe_kurznamen(anforderungen, konfig.legende) == []
    assert kuerzel.naechste("FNC", konfig.legende, kuerzel.suchorte(tmp_path / "openspec/specs")) == "req~FNC-0002~1"


def test_vorlagen_nennen_genau_die_erlaubten_stufen():
    """Was der Assistent liest, erlaubt auch die Prüfung; frühere Stufen stehen nur dort, wo sie erklärt werden."""
    stufen = ", ".join(kennungen.STUFEN)
    for text in (
        grundausstattung.vorlage("openspec-config.yaml"), lies_text(WURZEL / "openspec/config.yaml"),
        lies_text(WURZEL / "beispiel/openspec/config.yaml"),
    ):
        assert f"Binding keywords ({stufen}) appear only" in text and f"mit genau einer Stufe ({stufen}), dann" in text
    tabelle = grundausstattung.vorlage("konventionen.md").split("### Die drei Stufen und ihr Abschluss", 1)[1].split("\n- ", 1)[0]
    assert re.findall(r"^\| `([A-Z ]+)` \|", tabelle, re.MULTILINE) == list(kennungen.STUFEN)
