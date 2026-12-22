from pathlib import Path

import pytest

from hilfen import anforderung_md, pdf_text, spec_md
from nachweis import aenderungen, generator, kennungen, staende, stand

DATEI = Path("openspec/specs/x/spec.md")


def lies(*bloecke: str) -> list[kennungen.Anforderung]:
    return kennungen.lies_anforderungen(spec_md(*bloecke), DATEI)


ALT = lies(
    anforderung_md("req~a~1", "A"),
    anforderung_md("req~b~1", "B"),
    anforderung_md("req~c~1", "C"),
)


# [utest~test_neu_geaendert_entfallen~1->req~ABN-0003~2]
def test_neu_geaendert_entfallen():
    neu = lies(
        anforderung_md("req~a~2", "A", "Das System SHALL etwas anderes tun."),
        anforderung_md("req~c~1", "C"),
        anforderung_md("req~d~1", "D"),
    )
    a = aenderungen.vergleiche(ALT, neu, "baseline/1.0", "HEAD")
    assert a.neu == [aenderungen.Eintrag("req~d", "D", revision_neu="1")]
    assert a.geaendert == [aenderungen.Eintrag("req~a", "A", "1", "2")]
    assert a.entfallen == [aenderungen.Eintrag("req~b", "B", revision_alt="1")]
    assert a.text_geaendert == [] and a.unveraendert == 1


# [utest~test_umformulierung_ohne_revisionssprung~1->req~ABN-0004~3]
def test_umformulierung_ohne_revisionssprung():
    neu = lies(
        anforderung_md("req~a~1", "A", "Das System SHALL etwas Bestimmtes tun."),
        anforderung_md("req~b~1", "B"),
        anforderung_md("req~c~1", "C"),
    )
    a = aenderungen.vergleiche(ALT, neu, "baseline/1.0", "HEAD")
    assert a.text_geaendert == [aenderungen.Eintrag("req~a", "A", "1", "1")]
    assert a.geaendert == [] and a.unveraendert == 2


# [utest~test_geaenderte_nachweisart_ohne_revisionssprung~1->req~ABN-0004~3]
def test_geaenderte_nachweisart_ohne_revisionssprung():
    neu = lies(
        anforderung_md("req~a~1", "A", needs="impl, utest, meas"),
        anforderung_md("req~b~1", "B"),
        anforderung_md("req~c~1", "C"),
    )
    assert [x.kennung for x in aenderungen.vergleiche(ALT, neu, "v", "b").text_geaendert] == ["req~a"]


# [utest~test_nur_leerraum_ist_keine_aenderung~1->req~ABN-0004~3]
def test_nur_leerraum_ist_keine_aenderung():
    neu = lies(
        anforderung_md("req~a~1", "A", "Das System\nSHALL    etwas tun."),
        anforderung_md("req~b~1", "B"),
        anforderung_md("req~c~1", "C"),
    )
    a = aenderungen.vergleiche(ALT, neu, "baseline/1.0", "HEAD")
    assert a.leer and a.unveraendert == 3


def test_bloecke_ohne_eindeutige_kennung_werden_uebergangen():
    neu = ALT + kennungen.lies_anforderungen(spec_md("### Requirement: Ohne\nDas System SHALL.\n"), DATEI)
    assert aenderungen.vergleiche(ALT, neu, "v", "b").leer


def freigegeben(git_repo, baseline: str = "baseline/1.0") -> None:
    """Tag und gültiger Freigabedatensatz für den aktuellen Commit."""
    commit = git_repo.git("rev-parse", "--short=12", "HEAD").strip()
    git_repo.tag(baseline)
    name = baseline.replace("/", "-")
    git_repo.schreibe(
        f"freigaben/{name}.toml",
        f'baseline = "{baseline}"\ncommit = "{commit}"\ndatum = 2026-12-10\n'
        f'freigegeben_von = "M. Muster"\ndokument = "{name}.pdf"\n',
    )
    git_repo.schreibe(f"freigaben/{name}.pdf", "%PDF-1.4 Platzhalter")


# [itest~test_freigabedokument_nennt_aenderungen_seit_der_baseline~1->req~ABN-0003~2]
def test_freigabedokument_nennt_aenderungen_seit_der_baseline(git_repo, tmp_path):
    git_repo.schreibe(
        "openspec/specs/x/spec.md",
        spec_md(anforderung_md("req~a~1", "A"), anforderung_md("req~b~1", "B"), anforderung_md("req~c~1", "C"),
                anforderung_md("req~e~1", "E")),
    )
    git_repo.commit()
    freigegeben(git_repo)
    git_repo.schreibe(
        "openspec/specs/x/spec.md",
        spec_md(
            anforderung_md("req~a~2", "A", "Das System SHALL mehr tun."),
            anforderung_md("req~c~1", "C", "Das System SHALL etwas anders tun."),
            anforderung_md("req~d~1", "D"),
            anforderung_md("req~e~1", "E"),
        ),
    )
    git_repo.commit()

    datei, s, a = generator.freigabe(git_repo.wurzel, stand.git_lauf(git_repo.wurzel), "baseline/1.1", tmp_path / "aus")
    assert not s.entwurf and a is not None and a.von == "baseline/1.0"
    assert [x.kennung for x in a.neu] == ["req~d"]
    assert [(x.kennung, x.revision_alt, x.revision_neu) for x in a.geaendert] == [("req~a", "1", "2")]
    assert [x.kennung for x in a.entfallen] == ["req~b"]
    assert [x.kennung for x in a.text_geaendert] == ["req~c"] and a.unveraendert == 1
    t = pdf_text(datei)
    assert "Änderungen gegenüber baseline/1.0" in t
    assert "1 neu, 1 geändert, 1 entfallen, 1 Text geändert bei gleicher Revision, 1 unverändert" in t
    assert "a Rev. 1 -> Rev. 2 A" in t and "Entfallen Kennung Revision Titel b Rev. 1 B" in t
    # Gegenprobe: Ein Tag ohne Freigabedatensatz ist keine frühere Baseline.
    git_repo.tag("baseline/1.1")
    _, _, ohne = generator.freigabe(git_repo.wurzel, stand.git_lauf(git_repo.wurzel), "baseline/1.2", tmp_path / "zwei")
    assert ohne is not None and ohne.von == "baseline/1.0"


# [itest~test_vergleich_laesst_arbeitsverzeichnis_unberuehrt~1->req~ABN-0003~2]
def test_vergleich_laesst_arbeitsverzeichnis_unberuehrt(git_repo, tmp_path):
    datei = git_repo.schreibe("openspec/specs/x/spec.md", spec_md(anforderung_md("req~a~1", "A")))
    git_repo.commit()
    freigegeben(git_repo)
    git_repo.commit()
    in_arbeit = spec_md(anforderung_md("req~a~2", "A", "Das System SHALL gerade umgebaut werden."))
    datei.write_text(in_arbeit, encoding="utf-8", newline="\n")
    vorher = git_repo.git("status", "--porcelain")

    _, s, a = generator.freigabe(git_repo.wurzel, stand.git_lauf(git_repo.wurzel), "baseline/1.1", tmp_path / "aus")

    assert s.entwurf and a is not None and [(x.kennung, x.revision_alt) for x in a.geaendert] == [("req~a", "1")]
    assert datei.read_text(encoding="utf-8") == in_arbeit
    assert git_repo.git("status", "--porcelain") == vorher


def test_umgezogener_spezifikationsordner(git_repo):
    git_repo.schreibe("openspec/specs/x/spec.md", spec_md(anforderung_md("req~a~1", "A")))
    git_repo.commit()
    git_repo.git("mv", "openspec/specs", "anforderungen")
    git_repo.schreibe("nachweis.toml", '[trace]\nspezifikationen = "anforderungen"\n')
    git_repo.commit()
    git = stand.git_lauf(git_repo.wurzel)
    a = aenderungen.vergleiche(staende.lies_stand(git, "HEAD~1"), staende.lies_stand(git, "HEAD"), "HEAD~1", "HEAD")
    assert a.leer and a.unveraendert == 1


def test_unbekannter_stand(git_repo):
    git_repo.schreibe("README.md", "x")
    git_repo.commit()
    with pytest.raises(staende.StandFehler, match="baseline/9.9"):
        staende.lies_stand(stand.git_lauf(git_repo.wurzel), "baseline/9.9")
