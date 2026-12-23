"""Teilanforderungen (ab 1.9.0): Feldzeile, Prüfung der Zerlegung, Nachweiskette mit OpenFastTrace, Ergebnis der
Oberanforderung und Darstellung in Dokumenten, Matrix und Bericht."""

import csv
import json
import re
from dataclasses import replace
from pathlib import Path

import pytest

from hilfen import anforderung_neu, echtes_oft, messprotokoll, pdf_text, spec_md
from nachweis import (
    __version__, aenderungen, ausgabe, dokumente, generator, gliederung, grundausstattung, junit, kennungen,
    kundendokument, manuell, matrix, oft, pdf, pruefung, pruefzeugnis, satz,
)
from nachweis.__main__ import main
from nachweis.gestaltung import Gestaltung
from nachweis.stand import Stand

WURZEL = Path(__file__).resolve().parents[1]
DATEI = Path("openspec/specs/gehaeuse/spec.md")
SAUBER = Stand("baseline/1.0", "abc123def456", "2026-12-22T10:00:00+01:00", False)
PROJEKT = dokumente.Projekt("Gehäuse", "Muster GmbH", "")
OBER = "req~FNC-0010~1"
BEREICHE = {"FNC": "Funktion", "SAF": "Safety"}


def verweis(inhalt: str) -> str:
    """Ein Verweis als Testdatum, nie wörtlich mit Klammern: OpenFastTrace liest auch diesen Quelltext."""
    return "[" + inhalt + "]"


def ober(revision: int = 1, needs: str = "req", **felder) -> str:
    return anforderung_neu(f"req~FNC-0010~{revision}", "Grautöne", needs=needs, **felder)


def teil(nummer: int, titel: str, revision: int = 1, von: str = OBER, needs: str = "utest", **felder) -> str:
    return anforderung_neu(f"req~FNC-{nummer:04}~{revision}", titel, needs=needs, teil_von=von, **felder)


def lies(*bloecke: str, datei: Path = DATEI) -> list[kennungen.Anforderung]:
    return kennungen.lies_anforderungen(spec_md(*bloecke), datei)


def befunde(*bloecke: str) -> list[str]:
    return [str(b) for b in kennungen.pruefe(lies(*bloecke))]


def zeile_von(text: str, *bloecke: str) -> int:
    """Zeilennummer der ersten Zeile mit ``text`` in der Spezifikation."""
    return next(i for i, z in enumerate(spec_md(*bloecke).splitlines(), start=1) if text in z)


DREI = (ober(), teil(11, "Hellgrau"), teil(12, "Mittelgrau"))


# ---------------------------------------------------------------- Feldzeile


# [utest~test_teilanforderung_nennt_ihre_oberanforderung~1->req~TEI-0001~1]
def test_teilanforderung_nennt_ihre_oberanforderung():
    a, b, _ = lies(*DREI)
    assert a.teil_von is None and b.teil_von == OBER
    assert b.kennungen == ("req~FNC-0011~1",)  # die Oberanforderung zählt nicht als eigene Kennung
    assert b.teile.aussage == "Das System speichert den Wert."
    assert kennungen.pruefe([a, b]) == []


# [utest~test_teil_von_nur_vor_dem_ersten_szenario~1->req~TEI-0001~1]
def test_teil_von_nur_vor_dem_ersten_szenario():
    (a,) = lies(anforderung_neu("req~a~1", "A") + "- **AND** Teil von: x\n")
    assert a.teil_von is None and a.zeilen_teil_von == ()
    (b,) = lies("### Requirement: B\n`req~b~1`\n\nVerbindlichkeit: MUST\n\n```\nTeil von: `req~x~1`\n```\n\nB.\n\nNeeds: impl\n")
    assert b.teil_von is None and b.kennungen == ("req~b~1",)


# [utest~test_verweis_nachgezogen_behaelt_die_revision~1->req~TEI-0001~1]
def test_verweis_nachgezogen_behaelt_die_revision():
    alt = lies(ober(), teil(11, "Hellgrau"))
    neu = lies(ober(revision=2, aussage="Vier Töne."), teil(11, "Hellgrau", von="req~FNC-0010~2"))
    assert kennungen.pruefe(neu) == []
    a = aenderungen.vergleiche(alt, neu, "baseline/1.0", "abc")
    assert [x.kennung for x in a.text_geaendert] == ["req~FNC-0011"] and [x.kennung for x in a.geaendert] == ["req~FNC-0010"]


# ---------------------------------------------------------------- Prüfung der Zerlegung


# [utest~test_zwei_kennungen_oder_zwei_zeilen~1->req~TEI-0002~1]
def test_zwei_kennungen_oder_zwei_zeilen():
    zwei = teil(11, "Hellgrau").replace(f"`{OBER}`", f"`{OBER}`, `req~FNC-0012~1`")
    (b,) = befunde(ober(), zwei)
    assert f"spec.md:{zeile_von('Teil von:', ober(), zwei)}" in b and "„Hellgrau“ (FNC-0011)" in b and "nicht genau eine Kennung" in b
    zeile = f"Teil von: `{OBER}`\n\n"
    doppelt = teil(11, "Hellgrau").replace(zeile, zeile * 2)
    (b,) = befunde(ober(), doppelt)
    assert "mehrere Zeilen „Teil von:“" in b and f"spec.md:{zeile_von('Teil von:', ober(), doppelt) + 2}" in b


# [utest~test_ohne_backticks_nennt_die_schreibweise~1->req~TEI-0002~1]
@pytest.mark.parametrize("wert, hinweis", [
    (OBER, f"ohne Backticks; richtig ist: Teil von: `{OBER}`"),
    ("`req~FNC-0010`", "nicht genau eine Kennung mit Revision"),
    ("", "nicht genau eine Kennung mit Revision"),
])
def test_ohne_backticks_nennt_die_schreibweise(wert, hinweis):
    b = befunde(ober(), teil(11, "Hellgrau").replace(f"`{OBER}`", wert), teil(12, "Mittelgrau"))
    assert len(b) == 1 and hinweis in b[0] and "Backticks" in b[0]


# [utest~test_unbekannte_oberanforderung~1->req~TEI-0002~1]
def test_unbekannte_oberanforderung():
    (b,) = befunde(teil(11, "Hellgrau", von="req~FNC-0099~1"))
    assert "FNC-0011" in b and "FNC-0099" in b and "gibt es nicht" in b


# [utest~test_oberanforderung_in_anderer_spezifikation~1->req~TEI-0002~1]
def test_oberanforderung_in_anderer_spezifikation():
    andere = Path("openspec/specs/farben/spec.md")
    (b,) = kennungen.pruefe(lies(ober()) + lies(teil(11, "Hellgrau"), datei=andere))
    assert b.datei == andere and DATEI.as_posix() in str(b) and andere.as_posix() in str(b)


# [utest~test_andere_sichtbarkeit_als_die_oberanforderung~1->req~TEI-0002~1]
def test_andere_sichtbarkeit_als_die_oberanforderung():
    for a, b in ((ober(), teil(11, "H", sichtbarkeit="intern")), (ober(sichtbarkeit="intern"), teil(11, "H"))):
        (befund,) = befunde(a, b)
        assert "andere Sichtbarkeit" in befund and "FNC-0011" in befund
    assert befunde(ober(sichtbarkeit="intern"), teil(11, "H", sichtbarkeit="intern")) == []


# [utest~test_kreis_wird_mit_beiden_genannt~1->req~TEI-0002~1]
def test_kreis_wird_mit_beiden_genannt():
    kreis = (teil(11, "A", von="req~FNC-0012~1", needs="req"), teil(12, "B", von="req~FNC-0011~1", needs="req"))
    (b,) = befunde(*kreis)
    assert "Kreis" in b and "FNC-0011 ist Teil von FNC-0012" in b and "FNC-0012 ist Teil von FNC-0011" in b
    (b,) = befunde(teil(11, "A", von="req~FNC-0011~1", needs="req"))
    assert "FNC-0011 ist Teil von FNC-0011" in b
    # Ein Teil, der nur an einem Kreis hängt, gehört nicht dazu; der Kreis steht einmal da.
    (b,) = befunde(teil(13, "C", von="req~FNC-0011~1"), *kreis)
    assert "FNC-0013" not in b


# [utest~test_zeile_covers_ist_ein_befund~1->req~TEI-0002~1]
def test_zeile_covers_ist_ein_befund():
    (b,) = befunde(anforderung_neu("req~a~1", "A").replace("Needs:", "Covers: `req~b~1`\n\nNeeds:"))
    assert "Covers:" in b and "Teil von:" in b


# [utest~test_vier_ebenen_ohne_befund~1->req~TEI-0002~1]
def test_vier_ebenen_ohne_befund():
    kette = [ober()] + [teil(10 + i, f"E{i}", von=f"req~FNC-{9 + i:04}~1", needs="req" if i < 3 else "utest") for i in (1, 2, 3)]
    assert befunde(*kette) == []


# [utest~test_neue_revision_der_oberanforderung_meldet_jeden_teil~1->req~TEI-0003~1]
def test_neue_revision_der_oberanforderung_meldet_jeden_teil():
    bloecke = (ober(revision=2), *DREI[1:])
    b = befunde(*bloecke)
    assert len(b) == 2 and "FNC-0011" in b[0] and "FNC-0012" in b[1]
    assert all("in Revision 1, gültig ist Revision 2" in x for x in b)
    assert f"spec.md:{zeile_von('Teil von:', *bloecke)}" in b[0]
    # Verweise angepasst: kein Befund.
    assert befunde(ober(revision=2), *(teil(n, "T", von="req~FNC-0010~2") for n in (11, 12))) == []


# [utest~test_nachweisart_req_und_teile_gehoeren_zusammen~1->req~TEI-0004~1]
def test_nachweisart_req_und_teile_gehoeren_zusammen():
    assert befunde(*DREI) == [] and befunde(ober(needs="req, utest"), teil(11, "H")) == []
    (b,) = befunde(ober(needs="utest"), teil(11, "H"))
    assert "„req“ nicht" in b and "FNC-0011" in b and f"spec.md:{zeile_von('Grautöne', ober())}" in b
    (b,) = befunde(ober())
    assert "FNC-0010" in b and "„req“" in b and "keine Anforderung ist Teil von ihr" in b
    # Ist nur die Schreibweise falsch, hat die Oberanforderung trotzdem Teile: ein Befund, nicht zwei.
    assert len(befunde(ober(), teil(11, "H").replace(f"`{OBER}`", OBER))) == 1


# ---------------------------------------------------------------- Nachweiskette mit dem echten OpenFastTrace


def projekt(wurzel: Path, *bloecke: str, tests: tuple[str, ...] = (), toml: str = "", **dateien: str) -> Path:
    """Projekt mit einer Spezifikation; ``tests`` sind Kennungen, die je ein Test belegt."""
    (wurzel / DATEI).parent.mkdir(parents=True)
    (wurzel / DATEI).write_text(spec_md(*bloecke), encoding="utf-8", newline="\n")
    (wurzel / "nachweis.toml").write_text(toml, encoding="utf-8")
    (wurzel / "tests").mkdir()
    zeilen = [f"# {verweis(f'utest~test_{i}~1->{k}')}\ndef test_{i}(): pass\n" for i, k in enumerate(tests)]
    (wurzel / "tests/test_x.py").write_text("\n".join(zeilen), encoding="utf-8")
    for name, inhalt in dateien.items():
        (wurzel / "nachweise").mkdir(exist_ok=True)
        (wurzel / f"nachweise/{name}.toml").write_text(inhalt, encoding="utf-8")
    return wurzel


def inhalt(wurzel: Path) -> dict[str, bytes]:
    return {p.relative_to(wurzel).as_posix(): p.read_bytes() for p in wurzel.rglob("*") if p.is_file()}


BELEGT = ("req~FNC-0011~1", "req~FNC-0012~1")


# [itest~test_alles_belegt_laesst_das_projekt_unberuehrt~1->req~TEI-0005~1]
def test_alles_belegt_laesst_das_projekt_unberuehrt(tmp_path):
    p = projekt(tmp_path, *DREI, tests=BELEGT)
    vorher = inhalt(p)
    ergebnis = pruefung.pruefe_projekt(p, echtes_oft(p))
    assert ergebnis.ok, (ergebnis.befunde, ergebnis.oft_bericht)
    assert inhalt(p) == vorher and b"Covers:" not in vorher[DATEI.as_posix()]


# [itest~test_teil_ohne_test_macht_die_oberanforderung_lueckenhaft~1->req~TEI-0005~1]
def test_teil_ohne_test_macht_die_oberanforderung_lueckenhaft(tmp_path):
    p = projekt(tmp_path, *DREI, tests=BELEGT[1:])
    ergebnis = pruefung.pruefe_projekt(p, echtes_oft(p))
    assert not ergebnis.ok
    assert "req~FNC-0011~1" in ergebnis.oft_bericht and "1 direct, 1 transitive" in ergebnis.oft_bericht
    # Die Fundstelle ist die Spezifikation im Projekt mit der Zeile der Oberanforderung, nicht die Kopie.
    (befund,) = [b for b in ergebnis.befunde if "Oberanforderung FNC-0010" in b]
    assert "Teil FNC-0011 (ohne utest)" in befund and "FNC-0012" not in befund
    ort = re.match(r"(.+spec\.md):(\d+)", befund)
    assert ort and Path(p / ort.group(1)).resolve() == (p / DATEI).resolve()
    assert OBER in spec_md(*DREI).splitlines()[int(ort.group(2)) - 1]


# [itest~test_alte_revision_im_verweis_mit_openfasttrace~1->req~TEI-0005~1]
def test_alte_revision_im_verweis_mit_openfasttrace(tmp_path):
    p = projekt(tmp_path, ober(revision=2), *DREI[1:], tests=BELEGT)
    ergebnis = pruefung.pruefe_projekt(p, echtes_oft(p))
    assert not ergebnis.ok and "outdated" in ergebnis.oft_bericht


# [utest~test_quellen_mit_kopie_statt_spezifikation~1->req~TEI-0005~1]
def test_quellen_mit_kopie_statt_spezifikation(tmp_path):
    p = projekt(tmp_path, *DREI, toml='[trace]\nquellen = ["openspec", "tests"]\n')
    (p / "openspec/config.yaml").write_text("schema: spec-driven\n", encoding="utf-8")
    text = (p / DATEI).read_text(encoding="utf-8")
    (p / DATEI).write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
    konfig = pruefung.lies_konfiguration(p)
    anforderungen = kennungen.sammle(p / konfig.spezifikationen)
    with pruefung.trace_quellen(p, konfig, anforderungen, []) as quellen:
        kopien = [Path(q) for q in quellen if Path(q).is_absolute()]
        assert [q for q in quellen if not Path(q).is_absolute()] == ["openspec/config.yaml", "tests"]
        (kopie,) = [k / "gehaeuse/spec.md" for k in kopien]
        kopiert = kopie.read_bytes().decode("utf-8")
        assert kopiert == text.replace("Teil von:", "Covers:").replace("\n", "\r\n")  # gleiche Zeilen, gleiche Enden
        assert quellen.im_projekt(str(kopie)) == DATEI.as_posix()
        assert quellen.im_projekt("tests/test_x.py") == "tests/test_x.py"
    assert not kopie.exists()


# [utest~test_ohne_teile_keine_kopie~1->req~TEI-0005~1, req~TEI-0001~1]
def test_ohne_teile_keine_kopie(tmp_path):
    p = projekt(tmp_path, anforderung_neu("req~a~1", "A", needs="utest"))
    konfig = pruefung.lies_konfiguration(p)
    with pruefung.trace_quellen(p, konfig, kennungen.sammle(p / konfig.spezifikationen), []) as quellen:
        assert quellen == ["openspec/specs", "tests"]


OPTIONAL_DABEI = (*DREI, teil(13, "Mattgrau", stufe="MAY"))


# [itest~test_optionaler_teil_haelt_die_oberanforderung_nicht_offen~1->req~TEI-0005~1]
# [utest~test_optionaler_teil_haelt_die_oberanforderung_nicht_offen~1->req~TEI-0006~1]
def test_optionaler_teil_haelt_die_oberanforderung_nicht_offen(tmp_path):
    p = projekt(tmp_path, *OPTIONAL_DABEI, tests=BELEGT)
    ergebnis = pruefung.pruefe_projekt(p, echtes_oft(p))
    assert ergebnis.ok, (ergebnis.befunde, ergebnis.oft_bericht)
    assert dict(ergebnis.ausnahmen)["req~FNC-0013~1"] == matrix.OPTIONAL and OBER in dict(ergebnis.ausnahmen)
    # Gegenprobe: Fehlt daneben ein verlangter Beleg, scheitert die Prüfung.
    q = projekt(tmp_path / "luecke", *OPTIONAL_DABEI, tests=BELEGT[:1])
    ergebnis = pruefung.pruefe_projekt(q, echtes_oft(q))
    assert not ergebnis.ok and OBER not in dict(ergebnis.ausnahmen)


# [itest~test_eigener_beleg_fehlt_trotz_belegter_teile~1->req~TEI-0005~1]
def test_eigener_beleg_fehlt_trotz_belegter_teile(tmp_path):
    p = projekt(tmp_path, ober(needs="req, utest"), *OPTIONAL_DABEI[1:], tests=BELEGT)
    ergebnis = pruefung.pruefe_projekt(p, echtes_oft(p))
    assert not ergebnis.ok and any("Nachweisart utest" in b for b in ergebnis.befunde)


# ---------------------------------------------------------------- Ergebnis der Oberanforderung


def ergebnisse(bloecke: tuple[str, ...], ausgang: dict[str, str | None], nachweise=()) -> dict[str, matrix.Zeile]:
    """Matrix aus Kennung → Ergebnis des Tests (``None``: kein Test verknüpft)."""
    anforderungen = lies(*bloecke)
    unter: dict[str, list[oft.Abdeckung]] = {}
    for a in anforderungen:
        if a.teil_von:
            name = kennungen.kurzname(a.teil_von)
            unter.setdefault(name, []).append(oft.Abdeckung("req", kennungen.kurzname(a.kennungen[0]), "1", True))
    elemente, tests = [], []
    for a in anforderungen:
        k = a.kennungen[0]
        name = kennungen.kurzname(k)
        abdeckungen = unter.get(name, [])
        if ausgang.get(name):
            abdeckungen = [*abdeckungen, oft.Abdeckung("utest", f"test_{name}", "1", True)]
            tests.append(junit.TestErgebnis(f"test_{name}", ausgang[name], "2026-12-22", "t"))
        elemente.append(oft.Element(k, DATEI.as_posix(), True, (), a.teile.needs, tuple(abdeckungen)))
    m = matrix.erzeuge(anforderungen, elemente, junit.Testergebnisse(tests), list(nachweise), SAUBER)
    return {kennungen.kurzname(z.kennung): z for z in m.zeilen}


GUT, ROT = junit.BESTANDEN, junit.FEHLGESCHLAGEN


# [utest~test_ergebnis_ist_das_unguenstigste_der_teile~1->req~TEI-0006~1]
@pytest.mark.parametrize("ausgang, erwartet", [
    ({"FNC-0011": GUT, "FNC-0012": GUT}, matrix.ERFUELLT),
    ({"FNC-0011": GUT, "FNC-0012": ROT}, matrix.NICHT_ERFUELLT),
    ({"FNC-0011": GUT, "FNC-0012": None}, matrix.NICHT_GEPRUEFT),
    ({"FNC-0011": ROT, "FNC-0012": None}, matrix.NICHT_ERFUELLT),
])
def test_ergebnis_ist_das_unguenstigste_der_teile(ausgang, erwartet):
    z = ergebnisse(DREI, ausgang)
    assert z["FNC-0010"].ergebnis == erwartet
    # Jeder Teil behält sein eigenes Ergebnis.
    eigene = {GUT: matrix.ERFUELLT, ROT: matrix.NICHT_ERFUELLT, None: matrix.NICHT_GEPRUEFT}
    assert all(z[k].ergebnis == eigene[v] for k, v in ausgang.items())
    assert z["FNC-0010"].hinweis == "siehe Teile FNC-0011, FNC-0012" and z["FNC-0011"].hinweis == ""


# [utest~test_eigener_beleg_zaehlt_neben_den_teilen~1->req~TEI-0006~1, req~TEI-0004~1]
def test_eigener_beleg_zaehlt_neben_den_teilen():
    bloecke = (ober(needs="req, utest"), *DREI[1:])
    gruen = {"FNC-0011": GUT, "FNC-0012": GUT}
    assert ergebnisse(bloecke, {**gruen, "FNC-0010": GUT})["FNC-0010"].ergebnis == matrix.ERFUELLT
    assert ergebnisse(bloecke, {**gruen, "FNC-0010": ROT})["FNC-0010"].ergebnis == matrix.NICHT_ERFUELLT
    assert ergebnisse(bloecke, gruen)["FNC-0010"].ergebnis == matrix.NICHT_GEPRUEFT


BEGRUENDUNG = manuell.ManuellerNachweis(
    Path("nachweise/an-01.toml"), "req~FNC-0012~1", "anal", "analyse", "v1", "2026-12-22", "M. Muster", "nicht umsetzbar", "",
    "Pigment nicht lieferbar",
)


# [utest~test_optionale_und_begruendete_teile~1->req~TEI-0006~1]
def test_optionale_und_begruendete_teile():
    z = ergebnisse(OPTIONAL_DABEI, {"FNC-0011": GUT, "FNC-0012": GUT})
    assert z["FNC-0010"].ergebnis == matrix.ERFUELLT and z["FNC-0013"].ergebnis == matrix.OPTIONAL
    nur_optional = (ober(), teil(11, "A", stufe="MAY"), teil(13, "B", stufe="MAY"))
    assert ergebnisse(nur_optional, {})["FNC-0010"].ergebnis == matrix.OPTIONAL
    beide = (ober(), teil(11, "A", stufe="MAY"), teil(12, "B", stufe="SHOULD"))
    z = ergebnisse(beide, {}, [BEGRUENDUNG])
    assert z["FNC-0012"].ergebnis == matrix.BEGRUENDET and z["FNC-0010"].ergebnis == matrix.BEGRUENDET


# [utest~test_ergebnis_ueber_mehrere_ebenen~1->req~TEI-0006~1]
def test_ergebnis_ueber_mehrere_ebenen():
    tief = (ober(), teil(11, "A", needs="req"), teil(12, "B", von="req~FNC-0011~1"), teil(13, "C"))
    assert ergebnisse(tief, {"FNC-0012": GUT, "FNC-0013": GUT})["FNC-0010"].ergebnis == matrix.ERFUELLT
    z = ergebnisse(tief, {"FNC-0012": ROT, "FNC-0013": GUT})
    assert [z[k].ergebnis for k in ("FNC-0010", "FNC-0011")] == [matrix.NICHT_ERFUELLT] * 2


# [utest~test_fehlerhafte_zerlegung_ist_nie_erfuellt~1->req~TEI-0006~1]
def test_fehlerhafte_zerlegung_ist_nie_erfuellt():
    gruen = {"FNC-0011": GUT, "FNC-0012": GUT}
    assert ergebnisse((ober(revision=2), *DREI[1:]), gruen)["FNC-0010"].ergebnis == matrix.NICHT_GEPRUEFT  # alter Verweis
    for allein, ausgang in ((ober(), {}), (ober(needs="req, utest"), {"FNC-0010": GUT})):  # req ohne Teile
        assert ergebnisse((allein,), ausgang)["FNC-0010"].ergebnis == matrix.NICHT_GEPRUEFT


# [utest~test_kreis_ist_nie_erfuellt~1->req~TEI-0006~1]
@pytest.mark.parametrize("needs", ["req", "utest", "req, utest"])
def test_kreis_ist_nie_erfuellt(needs):
    """Auch bei bestandenen Tests und gleich, was ``Needs:`` nennt. Was am Kreis nur hängt, behält sein Ergebnis."""
    def im_kreis(*folge: int) -> tuple[str, ...]:
        """Jede Anforderung ist Teil der nächsten, die letzte der ersten."""
        return tuple(teil(n, f"T{n}", von=f"req~FNC-{m:04}~1", needs=needs) for n, m in zip(folge, folge[1:] + folge[:1]))

    gruen = {f"FNC-{n:04}": GUT for n in range(11, 16)}
    for folge in ((11,), (11, 12), (12, 11), (13, 11, 12)):
        z = ergebnisse(im_kreis(*folge), gruen)
        assert [x.ergebnis for x in z.values()] == [matrix.NICHT_GEPRUEFT] * len(folge), folge
    z = ergebnisse((*im_kreis(11, 12), teil(14, "Daran", von="req~FNC-0011~1"), anforderung_neu("req~FNC-0015~1", "Daneben", needs="utest")), gruen)
    assert {k: x.ergebnis for k, x in z.items()} == {
        "FNC-0011": matrix.NICHT_GEPRUEFT, "FNC-0012": matrix.NICHT_GEPRUEFT, "FNC-0014": matrix.ERFUELLT, "FNC-0015": matrix.ERFUELLT,
    }
    rot = ergebnisse(im_kreis(11, 12), {**gruen, "FNC-0012": ROT})
    assert rot["FNC-0012"].ergebnis == matrix.NICHT_ERFUELLT, "ein gescheiterter Test bleibt sichtbar"


# [utest~test_kundenkennung_der_oberanforderung_folgt_den_teilen~1->req~TEI-0006~1]
def test_kundenkennung_der_oberanforderung_folgt_den_teilen():
    bloecke = (ober(kundenkennung="2.3.2"), *DREI[1:])
    dokument = kundendokument.Kundendokument("Lastenheft", Path("lh.csv"), (kundendokument.Eintrag("2.3.2", "Farben", zeile=2),))
    for ausgang, erwartet in ((None, matrix.NICHT_GEPRUEFT), (GUT, matrix.ERFUELLT)):
        z = ergebnisse(bloecke, {"FNC-0011": GUT, "FNC-0012": ausgang})
        (eintrag,) = kundendokument.abdeckung(dokument, list(z.values())).zeilen
        assert eintrag.ergebnis == erwartet
        assert z["FNC-0011"].kundenkennungen == () and z["FNC-0012"].kundenkennungen == ()


# ---------------------------------------------------------------- Gliederung und Dokumente


def nummern(anforderungen, bereiche=BEREICHE) -> dict[str, tuple[str, int]]:
    _, gruppen = dokumente.gruppen(anforderungen, bereiche)
    return {kennungen.kurzname(x.eintrag.kennungen[0]): (x.nummer, x.ebene) for _, _, liste in gruppen for x in liste}


VOR = (anforderung_neu("req~FNC-0001~1", "Eins"), anforderung_neu("req~FNC-0002~1", "Zwei"))


def freigabe_text(tmp_path: Path, anforderungen, a: aenderungen.Aenderungen | None = None) -> str:
    return pdf_text(dokumente.schreibe_freigabe(
        anforderungen, SAUBER, "baseline/1.1", PROJEKT, tmp_path / "f.pdf", a, bereiche=BEREICHE
    ))


# [utest~test_gliederungsnummern_im_freigabedokument~1->req~TEI-0007~1]
def test_gliederungsnummern_im_freigabedokument(tmp_path):
    anforderungen = lies(*VOR, *DREI)
    assert nummern(anforderungen) == {
        "FNC-0001": ("1", 0), "FNC-0002": ("2", 0), "FNC-0010": ("3", 0), "FNC-0011": ("3.1", 1), "FNC-0012": ("3.2", 1),
    }
    t = freigabe_text(tmp_path, anforderungen)
    stellen = [t.index(x) for x in ("3 FNC-0010 Rev. 1 Grautöne", "3.1 FNC-0011 Rev. 1 Hellgrau", "3.2 FNC-0012 Rev. 1 Mittelgrau")]
    assert stellen == sorted(stellen)
    assert "Teile FNC-0011, FNC-0012" in t and t.count("Teil von FNC-0010") == 2
    assert satz.NACHWEISARTEN["req"] == "Teilanforderungen" and "Teilanforderungen" in t
    # Feste Kennung, verschobene Nummer: ein neuer Teil dazwischen.
    neu = nummern(lies(*VOR, *DREI[:2], teil(14, "Neu"), DREI[2]))
    assert neu["FNC-0014"] == ("3.2", 1) and neu["FNC-0012"] == ("3.3", 1)


# [utest~test_teil_steht_auch_dann_unter_der_oberanforderung~1->req~TEI-0007~1]
def test_teil_steht_auch_dann_unter_der_oberanforderung(tmp_path):
    saf = anforderung_neu("req~SAF-0005~1", "Ungiftig", needs="utest", teil_von=OBER)
    anforderungen = lies(saf, anforderung_neu("req~SAF-0001~1", "Alarm"), *DREI)
    _, gruppen = dokumente.gruppen(anforderungen, BEREICHE)
    je_gruppe = {name: [kennungen.kurzname(x.eintrag.kennungen[0]) for x in liste] for name, _, liste in gruppen}
    assert je_gruppe == {"Safety": ["SAF-0001"], "Funktion": ["FNC-0010", "SAF-0005", "FNC-0011", "FNC-0012"]}
    t = freigabe_text(tmp_path, anforderungen)
    assert re.search(r"1\.1 SAF-0005 Rev\. 1 Ungiftig Bereich Safety · .*?Teil von FNC-0010", t)


# [utest~test_gliederung_verliert_keinen_eintrag~1->req~TEI-0007~1]
def test_gliederung_verliert_keinen_eintrag():
    paare = [("a", "b~1"), ("b", "a~1"), ("c", "x~1"), ("d", "c~1"), ("e", None), ("f", "f~1")]
    ((_, plaetze),) = gliederung.gliedere(paare, lambda p: p[0], lambda p: p[1])
    assert sorted(x.eintrag[0] for x in plaetze) == list("abcdef")
    assert {x.eintrag[0]: x.nummer for x in plaetze}["d"] == "1.1"


# [utest~test_ohne_teilanforderungen_keine_nummern~1->req~TEI-0007~1, req~TEI-0001~1]
def test_ohne_teilanforderungen_keine_nummern(tmp_path):
    anforderungen = lies(*VOR)
    assert set(nummern(anforderungen).values()) == {("", 0)}
    t = freigabe_text(tmp_path, anforderungen)
    assert "Teil von" not in t and "Teile " not in t and "1 FNC-0001 Rev. 1" not in t.split("Bereich Funktion")[-1]
    m = matrix.Matrix(SAUBER, [matrix.Zeile("req~FNC-0001", "1", "Eins", ("Test",), (), matrix.NICHT_GEPRUEFT)])
    assert pruefzeugnis.bericht(m, PROJEKT, [], __version__)["anforderungen"][0]["teil_von"] is None


def matrix_mit_teilen(tmp_path: Path) -> tuple[matrix.Matrix, list[Path], Path]:
    """Ein ganzer Lauf ``abnahme`` mit dem echten OpenFastTrace; FNC-0012 hat kein Testergebnis."""
    p = projekt(tmp_path / "p", *VOR, *DREI, tests=BELEGT, toml='[kuerzel]\nFNC = "Funktion"\n')
    (p / "junit.xml").write_text(
        '<testsuite timestamp="2026-12-22T09:00:00"><testcase classname="t" name="test_0"/></testsuite>', encoding="utf-8"
    )
    import subprocess

    antworten = {"rev-parse": "abc123def456\n", "status": "", "describe": "", "for-each-ref": "", "tag": ""}
    git = lambda args: subprocess.CompletedProcess(args, 0, antworten[args[0]], "")  # noqa: E731
    m, _, dateien = generator.abnahme(p, echtes_oft(p), git, tmp_path / "aus", [p / "junit.xml"])
    return m, dateien, tmp_path / "aus"


# [utest~test_ein_lauf_mit_teilanforderungen~1->req~TEI-0007~1, req~MAT-0006~8, req~PRZ-0001~5]
def test_ein_lauf_mit_teilanforderungen(tmp_path):
    m, _, aus = matrix_mit_teilen(tmp_path)
    assert [(kennungen.kurzname(z.kennung), z.nummer, z.ebene) for z in m.zeilen][2:] == [
        ("FNC-0010", "3", 0), ("FNC-0011", "3.1", 1), ("FNC-0012", "3.2", 1),
    ]
    assert [z.ergebnis for z in m.zeilen][2:] == [matrix.NICHT_GEPRUEFT, matrix.ERFUELLT, matrix.NICHT_GEPRUEFT]

    with (aus / "nachweismatrix.csv").open(encoding="utf-8-sig", newline="") as f:
        kopf, *zeilen = csv.reader(f, delimiter=";")
    assert kopf[-1] == "Teil von" and [z[-1] for z in zeilen] == ["", "", "", OBER, OBER]
    t = pdf_text(aus / "nachweismatrix.pdf")
    assert "3 FNC-0010 Rev. 1" in t and "3.1 FNC-0011 Rev. 1" in t and "Teil von" not in t
    assert "siehe Teile FNC-0011, FNC-0012" in t and " Teilanforderungen " in t  # nicht im Wort umgebrochen

    daten = json.loads((aus / "pruefzeugnis.json").read_text(encoding="utf-8"))
    assert daten["format"] == 4
    assert {a["kennung"]: a["teil_von"] for a in daten["anforderungen"]} == {
        "req~FNC-0001": None, "req~FNC-0002": None, "req~FNC-0010": None, "req~FNC-0011": OBER, "req~FNC-0012": OBER,
    }

    t = pdf_text(aus / "pruefzeugnis.pdf")
    uebersicht = t[t.index("Übersicht"):t.index("Anforderungen im Einzelnen")]
    assert re.search(r"3 FNC-0010 Rev\. 1 Grautöne MUST 2 Teile \d+ nicht geprüft", uebersicht)
    assert re.search(r"3\.1 FNC-0011 Rev\. 1 Hellgrau MUST Test \d+ erfüllt", uebersicht)
    assert re.search(r"3\.2 FNC-0012 Rev\. 1 Mittelgrau MUST Test \d+ nicht geprüft", uebersicht)
    einzeln = t[t.index("Anforderungen im Einzelnen"):]
    assert "3.1 FNC-0011 Rev. 1 Hellgrau" in einzeln and "Teil von FNC-0010" in einzeln
    assert "Belegt durch die Teilanforderungen FNC-0011 Rev. 1, FNC-0012 Rev. 1" in einzeln


# [utest~test_nummern_wie_im_freigabedokument~1->req~TEI-0007~1]
def test_nummern_wie_im_freigabedokument(tmp_path):
    """Der Bericht ist nach Kennung sortiert, die Spezifikation nicht: Die Nummern folgen ihr trotzdem."""
    test = matrix.Beleg("utest", "test_x", matrix.B_BESTANDEN, "abc123def456", "2026-12-22")
    zeilen = [
        matrix.Zeile(f"req~{k}", "1", k, ("Test",), (test,), matrix.ERFUELLT, teil_von=von)
        for k, von in (("FNC-0020", ""), ("FNC-0010", ""), ("FNC-0012", OBER), ("FNC-0011", OBER))
    ]
    daten = pruefzeugnis.bericht(matrix.Matrix(SAUBER, zeilen), PROJEKT, [], __version__)
    assert [a["kennung"] for a in daten["anforderungen"]] == sorted(z.kennung for z in zeilen)
    datei = pdf.schreibe(daten, tmp_path / "p.pdf", Gestaltung(einzelheiten=False), [z.kennung for z in zeilen])
    t = pdf_text(datei)
    stellen = [t.index(x) for x in ("1 FNC-0020 Rev. 1", "2 FNC-0010 Rev. 1", "2.1 FNC-0012 Rev. 1", "2.2 FNC-0011 Rev. 1")]
    assert stellen == sorted(stellen)


# [utest~test_tiefe_zerlegung_passt_auf_die_seite~1->req~TEI-0007~1, req~MAT-0006~8]
def test_tiefe_zerlegung_passt_auf_die_seite(tmp_path):
    """Neun Ebenen: Der Einzug ist begrenzt, jedes Dokument entsteht vollständig."""
    kette = [ober()] + [teil(10 + i, f"Ebene {i}", von=f"req~FNC-{9 + i:04}~1", needs="req", aussage="Lang " * 60) for i in range(1, 9)]
    anforderungen = lies(*kette)
    assert "1.1.1.1.1.1.1.1.1 FNC-0018 Rev. 1 Ebene 8" in freigabe_text(tmp_path, anforderungen)
    m = matrix.erzeuge(anforderungen, [], junit.Testergebnisse([]), [], SAUBER)
    m = generator._mit_gliederung(m, anforderungen, pruefung.lies_konfiguration(tmp_path))
    t = pdf_text(ausgabe.schreibe_pdf(m, tmp_path / "m.pdf")).replace(" ", "")
    assert "1.1.1.1.1.1.1.1.1" in t and "FNC-0018" in t
    # Auch mit allen Spalten bleibt der Spalte Beleg Platz.
    m.zeilen[0] = replace(m.zeilen[0], kundenkennungen=("LH-017",))
    breiten = ausgabe._breiten(m, list(ausgabe.BREITEN))
    assert satz.BREITE_QUER / satz.mm - sum(b for b in breiten if b) >= ausgabe.MINDESTENS_BELEG - 0.01
    assert breiten[0] >= 36  # genug für Einzug, Nummer und Kennung der ersten Ebene in einer Zeile
    assert "FNC-0018" in pdf_text(ausgabe.schreibe_pdf(m, tmp_path / "alle.pdf")).replace(" ", "")
    daten = pruefzeugnis.bericht(m, PROJEKT, [], __version__, anforderungen)
    assert "FNC-0018 Rev. 1 Ebene 8" in pdf_text(pdf.schreibe(daten, tmp_path / "p.pdf", Gestaltung(), [z.kennung for z in m.zeilen]))


# ---------------------------------------------------------------- Geänderte Zerlegung


# [utest~test_neuer_teil_ohne_neue_revision~1->req~TEI-0008~1]
def test_neuer_teil_ohne_neue_revision(tmp_path):
    neu = lies(ober(), teil(12, "Mittelgrau"), teil(14, "Anthrazit"))
    a = aenderungen.vergleiche(lies(*DREI), neu, "baseline/1.0", "abc123def456")
    (x,) = a.text_geaendert
    assert (x.kennung, x.teile_neu, x.teile_weg) == ("req~FNC-0010", ("req~FNC-0014",), ("req~FNC-0011",))
    assert [e.kennung for e in a.neu] == ["req~FNC-0014"] and [e.kennung for e in a.entfallen] == ["req~FNC-0011"]
    t = freigabe_text(tmp_path, neu, a)
    assert "Teile hinzugekommen: FNC-0014; weggefallen: FNC-0011" in t and "Zerlegung in Teile" in t


# [utest~test_neue_revision_oder_gleiche_zerlegung~1->req~TEI-0008~1]
def test_neue_revision_oder_gleiche_zerlegung(tmp_path):
    zwei = "req~FNC-0010~2"
    neu = lies(ober(revision=2), *(teil(n, t, von=zwei) for n, t in ((11, "Hellgrau"), (12, "Mittelgrau"), (14, "Neu"))))
    a = aenderungen.vergleiche(lies(*DREI), neu, "baseline/1.0", "abc")
    assert [e.kennung for e in a.geaendert] == ["req~FNC-0010"]
    assert "req~FNC-0010" not in [e.kennung for e in a.text_geaendert]
    # Zerlegung gleich, nur anders gereiht: nicht aufgeführt.
    gleich = aenderungen.vergleiche(lies(*DREI), lies(DREI[0], DREI[2], DREI[1]), "baseline/1.0", "abc")
    assert gleich.leer and gleich.unveraendert == 3
    # Ohne geänderte Zerlegung bleibt der Satz im Dokument, wie er war.
    text = aenderungen.vergleiche(lies(*VOR), lies(VOR[0], VOR[1].replace("den Wert", "ihn")), "baseline/1.0", "abc")
    assert "Zerlegung" not in freigabe_text(tmp_path, lies(*VOR), text)


# ---------------------------------------------------------------- Bericht


def bericht_mit_teilen(ober_intern: bool = False) -> dict:
    zeilen = [
        matrix.Zeile("req~FNC-0010", "1", "Grautöne", ("Teilanforderungen",), (), matrix.NICHT_GEPRUEFT, intern=ober_intern),
        matrix.Zeile("req~FNC-0011", "1", "Hellgrau", ("Test",), (), matrix.NICHT_GEPRUEFT, teil_von=OBER),
    ]
    return pruefzeugnis.bericht(matrix.Matrix(SAUBER, zeilen), PROJEKT, [], __version__, interne=not ober_intern)


# [utest~test_sichte_nennt_die_oberanforderung~1->req~PRZ-0004~5]
def test_sichte_nennt_die_oberanforderung():
    zeilen = pruefzeugnis.sichte(bericht_mit_teilen()).zeilen
    assert "  req~FNC-0011~1  Hellgrau: nicht geprüft (Teil von FNC-0010)" in zeilen
    assert "  req~FNC-0010~1  Grautöne: nicht geprüft" in zeilen


# [utest~test_feld_der_formatversion_4~1->req~PRZ-0004~5]
def test_feld_der_formatversion_4(tmp_path, capsys):
    def sichte(daten: dict) -> int:
        daten = {**daten, "pruefsumme": pruefzeugnis.pruefsumme(daten)}
        (tmp_path / "b.json").write_text(json.dumps(daten, ensure_ascii=False), encoding="utf-8")
        return main(["sichte", str(tmp_path / "b.json")])

    daten = bericht_mit_teilen()
    assert sichte(daten) == 0
    daten["anforderungen"][0]["teil_von"] = 7
    assert sichte(daten) == 2 and "anforderungen[].teil_von" in capsys.readouterr().err
    del daten["anforderungen"][0]["teil_von"]
    assert sichte(daten) == 2 and "Pflichtfeld „anforderungen[].teil_von“ fehlt" in capsys.readouterr().err
    # Gegenprobe: Die Formatversion 3 kennt das Feld nicht.
    assert sichte({**daten, "format": 3}) == 0


# [utest~test_auszug_verraet_keine_interne_oberanforderung~1->req~PRZ-0001~5]
def test_auszug_verraet_keine_interne_oberanforderung():
    (teil_,) = bericht_mit_teilen(ober_intern=True)["anforderungen"]
    assert teil_["kennung"] == "req~FNC-0011" and teil_["teil_von"] is None


# ---------------------------------------------------------------- Skill und Konventionen


def abschnitt(text: str, anfang: str, ende: str = "\n## ") -> str:
    ab = text[text.index(anfang):]
    return ab[:ab.find(ende, 1)] if ende in ab[1:] else ab


# [utest~test_beispiel_im_skill_ist_fehlerfrei~1->req~TEI-0009~1]
def test_beispiel_im_skill_ist_fehlerfrei():
    ablauf = abschnitt(grundausstattung.skill(), "### 11. Anforderung in Teile zerlegen")
    assert "unabhängig voneinander erfüllt oder verfehlt" in ablauf
    beispiel = "\n".join(z.removeprefix("   ") for z in ablauf.split("   ```\n")[1].splitlines())
    anforderungen = kennungen.lies_anforderungen(beispiel, DATEI)
    assert [a.teil_von for a in anforderungen] == [None, OBER, OBER, OBER]
    assert anforderungen[0].teile.needs == ("req",) and kennungen.pruefe(anforderungen) == []


# [utest~test_skill_neue_revision_der_oberanforderung~1->req~TEI-0009~1]
def test_skill_neue_revision_der_oberanforderung():
    skill = " ".join(grundausstattung.skill().split())
    assert "Nach einer neuen Revision der Oberanforderung** jeden Teil ansehen" in skill
    assert "dem Menschen vorschlagen" in skill
    assert "hat die Anforderung Teile, gilt dazu Ablauf 11, Schritt 5" in skill  # im Ablauf zum Umsetzen einer Änderung


# [utest~test_konventionen_zu_teilanforderungen~1->req~TEI-0009~1]
def test_konventionen_zu_teilanforderungen():
    text = (WURZEL / "docs/konventionen.md").read_text(encoding="utf-8")
    teile = " ".join(abschnitt(text, "## 15. Teilanforderungen").split())
    assert "höchstens drei Ebenen" in teile and "Das Werkzeug begrenzt die Tiefe nicht" in teile
    assert "bis er angesehen und angepasst ist" in teile and "Teil von: `req~FNC-0010~1`" in teile
