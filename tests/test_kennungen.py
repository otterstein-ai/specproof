from pathlib import Path

import pytest

from nachweis import kennungen

DATEI = Path("openspec/specs/beispiel/spec.md")


def anforderung(titel: str, rumpf: str) -> str:
    return f"### Requirement: {titel}\nDas System SHALL etwas tun.\n\n{rumpf}\n\n#### Scenario: S\n- **WHEN** a\n- **THEN** b\n"


def spezifikation(*bloecke: str) -> str:
    return "# beispiel Specification\n\n## Purpose\nZweck.\n\n## Requirements\n\n" + "\n".join(bloecke)


def befunde(text: str) -> list[str]:
    return [b.text for b in kennungen.pruefe(kennungen.lies_anforderungen(text, DATEI))]


def test_gueltige_anforderung_ohne_befund():
    text = spezifikation(anforderung("A", "`req~a~1`\n\nNeeds: impl, utest"))
    assert befunde(text) == []


# [utest~test_anforderung_ohne_kennung_wird_gemeldet~1->req~KET-0001~1]
def test_anforderung_ohne_kennung_wird_gemeldet():
    text = spezifikation(anforderung("Ohne", "Needs: impl"))
    assert befunde(text) == ["Anforderung „Ohne“ hat keine OpenFastTrace-Kennung"]


# [utest~test_anforderung_mit_zwei_kennungen_wird_gemeldet~1->req~KET-0001~1]
def test_anforderung_mit_zwei_kennungen_wird_gemeldet():
    text = spezifikation(anforderung("Zwei", "`req~a~1` `req~b~1`\n\nNeeds: impl"))
    (befund,) = befunde(text)
    assert "mehrere Kennungen" in befund and "req~a~1" in befund and "req~b~1" in befund


# [utest~test_doppelte_kennung_auch_mit_anderer_revision_wird_gemeldet~1->req~KET-0002~1]
def test_doppelte_kennung_auch_mit_anderer_revision_wird_gemeldet():
    text = spezifikation(
        anforderung("Erste", "`req~gleich~1`\n\nNeeds: impl"),
        anforderung("Zweite", "`req~gleich~2`\n\nNeeds: impl"),
    )
    (befund,) = befunde(text)
    assert befund.startswith("Kennung req~gleich ist mehrfach vergeben")
    assert befund.count("spec.md:") == 2


# [utest~test_verschiedene_kennungen_sind_kein_befund~1->req~KET-0002~1]
def test_verschiedene_kennungen_sind_kein_befund():
    text = spezifikation(
        anforderung("Erste", "`req~eins~1`\n\nNeeds: impl"),
        anforderung("Zweite", "`req~zwei~1`\n\nNeeds: impl"),
    )
    assert befunde(text) == []


# [utest~test_anforderung_ohne_needs_wird_gemeldet~1->req~KET-0003~1]
def test_anforderung_ohne_needs_wird_gemeldet():
    text = spezifikation(anforderung("Ohne Needs", "`req~a~1`"))
    assert befunde(text) == ["Anforderung „Ohne Needs“ hat keine Needs-Zeile"]


def test_kennung_im_codeblock_zaehlt_nicht():
    text = spezifikation(anforderung("Code", "```\n`req~beispiel~1`\nNeeds: impl\n```"))
    assert set(befunde(text)) == {
        "Anforderung „Code“ hat keine OpenFastTrace-Kennung",
        "Anforderung „Code“ hat keine Needs-Zeile",
    }


def test_block_endet_an_naechster_ueberschrift():
    text = spezifikation(anforderung("A", "`req~a~1`\n\nNeeds: impl")) + "\n## Anhang\n`req~fremd~1`\n"
    (a,) = kennungen.lies_anforderungen(text, DATEI)
    assert a.kennungen == ("req~a~1",)


def test_sammle_liest_alle_spezifikationen(tmp_path):
    for name, kennung in (("eins", "req~eins~1"), ("zwei", "req~zwei~3")):
        ordner = tmp_path / name
        ordner.mkdir()
        (ordner / "spec.md").write_text(spezifikation(anforderung(name, f"`{kennung}`\n\nNeeds: impl")), encoding="utf-8")
    alle = kennungen.sammle(tmp_path)
    assert kennungen.erwartete_kennungen(alle) == {"req~eins~1", "req~zwei~3"}
    assert [a.datei for a in alle] == [tmp_path / "eins" / "spec.md", tmp_path / "zwei" / "spec.md"]


def test_anforderungstext_ohne_kennungszeile():
    text = spezifikation(anforderung("A", "`req~a~1`\n\nNeeds: impl, utest"))
    (a,) = kennungen.lies_anforderungen(text, DATEI)
    assert a.text.splitlines() == [
        "Das System SHALL etwas tun.",
        "",
        "Needs: impl, utest",
        "",
        "#### Scenario: S",
        "- **WHEN** a",
        "- **THEN** b",
    ]
    assert a.faehigkeit == "beispiel"


# ---------------------------------------------------------------- Feldzeilen (1.1.0)


def neu(titel: str, felder: str, aussage: str = "Das Gerät speichert den Wert.") -> str:
    return (
        f"### Requirement: {titel}\n`req~{titel.lower()}~1`\n\n{felder}\n\n{aussage}\n\nNeeds: impl, utest\n\n"
        "#### Scenario: S\n- **GIVEN** x\n- **WHEN** a\n- **THEN** b\n- **AND** c\n"
    )


def test_feldformat_ohne_befund_und_mit_teilen():
    text = spezifikation(neu("A", "Verbindlichkeit: SHOULD\n\nSichtbarkeit: intern"))
    (a,) = kennungen.lies_anforderungen(text, DATEI)
    assert befunde(text) == []
    assert (a.stufe, a.intern, a.teile.aussage, a.teile.needs) == ("SHOULD", True, "Das Gerät speichert den Wert.", ("impl", "utest"))
    (s,) = a.teile.szenarien
    assert [k for k, _ in s.schritte] == ["GIVEN", "WHEN", "THEN", "AND"]


# [utest~test_unbekannte_verbindlichkeit_wird_gemeldet~1->req~KET-0007~2]
def test_unbekannte_verbindlichkeit_wird_gemeldet():
    (befund,) = befunde(spezifikation(neu("A", "Verbindlichkeit: COULD")))
    assert "„A“" in befund and "COULD" in befund and befund.endswith("erlaubt sind MUST, SHOULD, MAY")


# [utest~test_verbot_in_frueherer_schreibweise_wird_gemeldet~1->req~KET-0007~2]
@pytest.mark.parametrize("frueher, heute", [("MUST NOT", "MUST"), ("SHOULD NOT", "SHOULD"), ("MUST  NOT", "MUST")])
def test_verbot_in_frueherer_schreibweise_wird_gemeldet(frueher, heute):
    text = spezifikation(neu("A", f"Verbindlichkeit: {frueher}", "Das Gerät überträgt Messdaten an Dritte."))
    (gemeldet,) = kennungen.pruefe(kennungen.lies_anforderungen(text, DATEI))
    assert text.splitlines()[gemeldet.zeile - 1] == "### Requirement: A"
    befund = str(gemeldet)
    assert befund.startswith(f"{DATEI.as_posix()}:{gemeldet.zeile}: Anforderung „A“: ")
    assert f"„{heute} NOT“ gibt es seit 1.13.0 nicht mehr: als {heute} schreiben und die Aussage umkehren" in befund
    assert "Nicht nur das Wort austauschen, sonst wird aus dem Verbot eine Pflicht" in befund


# [utest~test_verbot_in_neuer_schreibweise_ohne_befund~1->req~KET-0007~2]
@pytest.mark.parametrize("aussage", [
    "Das Gerät überträgt Messdaten an Dritte nur mit Zustimmung des Nutzers.", "Das Gerät speichert keine Standortdaten.",
])
def test_verbot_in_neuer_schreibweise_ohne_befund(aussage):
    assert befunde(spezifikation(neu("A", "Verbindlichkeit: MUST", aussage))) == []


# [utest~test_fruehere_stufe_bleibt_lesbar~1->req~KET-0013~1]
@pytest.mark.parametrize("stufe", list(kennungen.FRUEHERE_STUFEN))
def test_fruehere_stufe_bleibt_lesbar(stufe):
    """Der Rückfall auf ``MUST`` machte aus dem Verbot eine Pflicht."""
    (a,) = kennungen.lies_anforderungen(spezifikation(neu("A", f"Verbindlichkeit: {stufe}")), DATEI)
    assert a.stufe == stufe


# [utest~test_zwei_zeilen_verbindlichkeit_werden_gemeldet~1->req~KET-0007~2]
def test_zwei_zeilen_verbindlichkeit_werden_gemeldet():
    (befund,) = befunde(spezifikation(neu("A", "Verbindlichkeit: MUST\nVerbindlichkeit: SHOULD")))
    assert "MUST, SHOULD" in befund


# [utest~test_schluesselwort_in_der_aussage_wird_gemeldet~1->req~KET-0007~2]
def test_schluesselwort_in_der_aussage_wird_gemeldet():
    (befund,) = befunde(spezifikation(neu("A", "Verbindlichkeit: SHOULD", "Das Gerät MUST den Wert speichern.")))
    assert "Schlüsselwort MUST" in befund


# [utest~test_schluesselwort_in_backticks_ist_erlaubt~1->req~KET-0007~2]
def test_schluesselwort_in_backticks_ist_erlaubt():
    assert befunde(spezifikation(neu("A", "Verbindlichkeit: MAY", "Die Stufe `MAY` gilt hier."))) == []


# [utest~test_alte_schreibweise_hat_stufe_must~1->req~KET-0007~2]
def test_alte_schreibweise_hat_stufe_must():
    text = spezifikation(anforderung("A", "`req~a~1`\n\nNeeds: impl, utest"))
    (a,) = kennungen.lies_anforderungen(text, DATEI)
    assert befunde(text) == [] and a.stufe == "MUST" and "SHALL" in a.teile.aussage


# [utest~test_unbekannte_sichtbarkeit_wird_gemeldet~1->req~KET-0008~1]
def test_unbekannte_sichtbarkeit_wird_gemeldet():
    (befund,) = befunde(spezifikation(neu("A", "Verbindlichkeit: MUST\n\nSichtbarkeit: geheim")))
    assert "geheim" in befund and "„intern“" in befund


# [utest~test_ohne_sichtbarkeit_fuer_den_kunden~1->req~KET-0008~1]
def test_ohne_sichtbarkeit_fuer_den_kunden():
    text = spezifikation(neu("A", "Verbindlichkeit: MUST"))
    (a,) = kennungen.lies_anforderungen(text, DATEI)
    assert befunde(text) == [] and not a.intern


def test_feldzeile_im_codeblock_zaehlt_nicht():
    text = spezifikation(neu("A", "Verbindlichkeit: MUST", "Beispiel:\n\n```\nVerbindlichkeit: COULD\n```"))
    assert befunde(text) == []
