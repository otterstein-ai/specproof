"""Offenen Änderungsvorschlag im Speicher übernehmen (ab 1.16.0): umbenennen, entfernen, ersetzen, anhängen wie
``openspec archive`` – und abbrechen, wo der Vorschlag nicht passt."""

from __future__ import annotations

from pathlib import Path

import pytest

from hilfen import anforderung_neu, bild, spec_md
from nachweis import stand, vorschlag
from nachweis.vorschlag import VorschlagFehler, lies_delta, wende_an

ORT = "hoeher/specs/logger/spec.md"
ALARM = anforderung_neu("req~SAF-0001~1", "Alarm")
MESSEN = anforderung_neu("req~FNC-0001~1", "Messen")
ANZEIGE = anforderung_neu("req~USE-0001~1", "Anzeige")
BESTAND = spec_md(ALARM, MESSEN, ANZEIGE)


def delta(**abschnitte: str) -> str:
    return "".join(f"## {name.upper()} Requirements\n\n{text}\n\n" for name, text in abschnitte.items())


def titel(text: str) -> list[str]:
    return [z.removeprefix("### Requirement: ") for z in text.splitlines() if z.startswith("### Requirement: ")]


def danach(text: str, melde=lambda _: None, bestand: str = BESTAND) -> str:
    return wende_an(bestand, lies_delta(text, ORT), ORT, melde)


# [utest~test_neu_geaendert_entfernt~1->req~VGL-0002~1]
def test_neu_geaendert_entfernt():
    neu = anforderung_neu("req~SEC-0001~1", "Koppeln")
    hoeher = ALARM.replace("~1`", "~2`").replace("speichert", "löscht")
    text = danach(delta(added=neu, modified=hoeher, removed="### Requirement: Messen\n\n**Reason**: unnötig"))
    # Eine geänderte bleibt an ihrer Stelle, eine neue kommt ans Ende.
    assert titel(text) == ["Alarm", "Anzeige", "Koppeln"]
    assert "`req~SAF-0001~2`" in text and "löscht den Wert" in text and "`req~SAF-0001~1`" not in text
    assert "unnötig" not in text and text.startswith("# x Specification\n\n## Purpose\nZweck.\n")


# [utest~test_umbenannt_und_geaendert~1->req~VGL-0002~1]
def test_umbenannt_und_geaendert():
    umbenannt = "- FROM: `### Requirement: Alarm`\n- TO: `### Requirement: Warnung`"
    text = danach(delta(renamed=umbenannt))
    assert titel(text) == ["Warnung", "Messen", "Anzeige"]
    assert text == danach(delta(renamed=umbenannt), bestand=BESTAND.replace("Requirement: Alarm", "Requirement: Warnung"))
    # Wer zugleich ändert, nennt den neuen Namen.
    geaendert = ALARM.replace("Requirement: Alarm", "Requirement: Warnung").replace("~1`", "~2`")
    assert "`req~SAF-0001~2`" in danach(delta(modified=geaendert, renamed=umbenannt))


# [utest~test_neue_spezifikation~1->req~VGL-0002~1]
def test_neue_spezifikation():
    assert titel(danach(delta(added=ALARM), bestand="")) == ["Alarm"]
    assert titel(danach(delta(added=ALARM), bestand="# x\n\n## Purpose\nOhne Anforderungen.\n")) == ["Alarm"]


# [utest~test_codeblock_ist_keine_anforderung~1->req~VGL-0002~1]
def test_codeblock_ist_keine_anforderung():
    beispiel = "\n```markdown\n## REMOVED Requirements\n### Requirement: Messen\n```\n"
    text = danach(delta(modified=ALARM + beispiel))
    assert titel(text) == ["Alarm", "Messen", "Messen", "Anzeige"]  # die zweite steht im Codeblock
    assert "`req~FNC-0001~1`" in text and beispiel.strip() in text


# [utest~test_text_hinter_den_anforderungen_bleibt~1->req~VGL-0002~1]
def test_text_hinter_den_anforderungen_bleibt():
    text = danach(delta(added=anforderung_neu("req~SEC-0001~1", "Koppeln")), bestand=f"{BESTAND}\n## Anhang\n\nNoch etwas.\n")
    assert text.index("Koppeln") < text.index("## Anhang") < text.index("Noch etwas.")


# [utest~test_vorschlag_passt_nicht~1->req~VGL-0002~1]
@pytest.mark.parametrize("text, meldung", [
    (delta(modified=ALARM.replace("Requirement: Alarm", "Requirement: Ton")), "„Ton“ soll geändert werden, gehört aber nicht zu den"),
    (delta(modified=ALARM.replace("Requirement: Alarm", "Requirement: ALARM")), "gemeint ist wohl „Alarm“"),
    (delta(removed="### Requirement: alarm"), "„alarm“ soll entfernt werden, gehört aber nicht zu den"),
    (delta(renamed="FROM: ### Requirement: Ton\nTO: ### Requirement: Klang"), "„Ton“ soll umbenannt werden"),
    (delta(renamed="FROM: ### Requirement: Alarm\nTO: ### Requirement: Messen"), "„Alarm“ soll „Messen“ heißen, die Anforderung gibt es"),
    (delta(renamed="FROM: ### Requirement: Alarm"), "gehört zu jedem FROM: unmittelbar danach ein TO:"),
    (delta(renamed="TO: ### Requirement: Ton\nFROM: ### Requirement: Alarm"), "gehört zu jedem FROM: unmittelbar danach ein TO:"),
    (delta(added=ALARM.replace("speichert", "löscht")), "„Alarm“ soll neu sein, die Anforderung gibt es aber schon"),
    (delta(added=ALARM, removed="### Requirement: Alarm"), "„Alarm“ ist mehrfach genannt"),
    (delta(modified=ALARM + "\n" + ALARM), "„Alarm“ ist mehrfach genannt"),
    (delta(modified=ALARM, renamed="FROM: ### Requirement: Alarm\nTO: ### Requirement: Ton"), "„Alarm“ ist mehrfach genannt"),
    (delta(added=ALARM.replace("Alarm", "Ton"), renamed="FROM: ### Requirement: Alarm\nTO: ### Requirement: Ton"), "„Ton“ ist mehrfach"),
    ("## Neue Anforderungen\n\n" + ALARM, "„Alarm“ steht nicht unter ADDED, MODIFIED, REMOVED oder RENAMED"),
    ("# Nur Text\n", "nennt keine Anforderung unter ADDED, MODIFIED, REMOVED oder RENAMED"),
])
def test_vorschlag_passt_nicht(text, meldung):
    with pytest.raises(VorschlagFehler) as fehler:
        danach(text)
    assert meldung in str(fehler.value) and str(fehler.value).startswith(ORT)


# [utest~test_hinweis_statt_abbruch~1->req~VGL-0002~1]
def test_hinweis_statt_abbruch():
    """Fehlt ein bisheriges Szenario oder ist eine Anforderung schon entfernt, zeigt der Vergleich trotzdem alles."""
    gemeldet: list[str] = []
    ohne = ALARM.replace("#### Scenario: S\n", "#### Scenario: Neu\n")
    text = danach(delta(modified=ohne, removed="- `### Requirement: Längst weg`"), gemeldet.append)
    assert "#### Scenario: Neu" in text
    assert gemeldet == [
        f"{ORT}: „Längst weg“ soll entfernt werden, gehört aber schon nicht mehr zu den gültigen Anforderungen",
        f"{ORT}: In „Alarm“ fehlen bisherige Szenarien („S“); openspec archive lehnt das ab. Der Vergleich zeigt sie als entfernt",
    ]
    # Schon übernommen: nichts zu tun und nichts zu melden.
    umbenannt = delta(renamed="FROM: ### Requirement: Ton\nTO: ### Requirement: Alarm", added=MESSEN)
    assert titel(danach(umbenannt, gemeldet.append)) == ["Alarm", "Messen", "Anzeige"]
    assert len(gemeldet) == 2


def lege_an(wurzel: Path, **dateien: str) -> Path:
    for pfad, text in {"openspec/specs/logger/spec.md": BESTAND, **dateien}.items():
        (wurzel / pfad).parent.mkdir(parents=True, exist_ok=True)
        (wurzel / pfad).write_text(text, encoding="utf-8")
    return wurzel / "openspec/specs"


# [utest~test_alle_spezifikationen_nach_der_uebernahme~1->req~VGL-0002~1]
def test_alle_spezifikationen_nach_der_uebernahme(tmp_path):
    specs = lege_an(tmp_path, **{
        "openspec/specs/zeit/spec.md": spec_md(anforderung_neu("req~FNC-0002~1", "Uhr")),
        "openspec/changes/hoeher/specs/logger/spec.md": delta(removed="### Requirement: Messen"),
        "openspec/changes/hoeher/specs/funk/spec.md": delta(added=anforderung_neu("req~SEC-0001~1", "Koppeln")),
        "openspec/changes/archive/2026-12-01-alt/proposal.md": "alt",
    })
    ergebnis = vorschlag.anforderungen_danach(specs, "hoeher")
    assert [(a.faehigkeit, a.titel) for a in ergebnis] == [("funk", "Koppeln"), ("logger", "Alarm"), ("logger", "Anzeige"), ("zeit", "Uhr")]
    assert vorschlag.offene(specs) == ["hoeher"]


# [utest~test_unbekannter_vorschlag~1->req~VGL-0002~1]
def test_unbekannter_vorschlag(tmp_path):
    specs = lege_an(tmp_path)
    with pytest.raises(VorschlagFehler, match="Den Vorschlag x gibt es nicht. Es gibt keinen offenen Vorschlag"):
        vorschlag.anforderungen_danach(specs, "x")
    lege_an(tmp_path, **{"openspec/changes/b/proposal.md": "", "openspec/changes/a/proposal.md": "", "openspec/changes/archive/c/proposal.md": ""})
    with pytest.raises(VorschlagFehler, match="Den Vorschlag archive gibt es nicht. Offen sind: a, b"):
        vorschlag.anforderungen_danach(specs, "archive")
    with pytest.raises(VorschlagFehler, match="Der Vorschlag a ändert keine Anforderung"):
        vorschlag.anforderungen_danach(specs, "a")


# [utest~test_bild_aus_dem_vorschlag~1->req~VGL-0002~1]
def test_bild_aus_dem_vorschlag(tmp_path):
    """Bis zur Übernahme liegt ein neues Bild neben dem Vorschlag; ohne neues gilt das bisherige."""
    mit_bild = anforderung_neu("req~USE-0002~1", "Leuchte", aussage="So sieht sie aus:\n\n![Leuchte](bilder/leuchte.png)")
    specs = lege_an(tmp_path, **{
        "openspec/specs/logger/spec.md": spec_md(mit_bild),
        "openspec/changes/hoeher/specs/logger/spec.md": delta(modified=mit_bild.replace("~1`", "~2`")),
    })
    alt, neu = bild("red"), bild("green")
    (specs / "logger/bilder").mkdir()
    (specs / "logger/bilder/leuchte.png").write_bytes(alt)
    git = stand.git_lauf(tmp_path)

    def inhalt() -> bytes:
        danach_, inhalte = vorschlag.mit_bildern(vorschlag.anforderungen_danach(specs, "hoeher"), tmp_path, specs, "hoeher", git)
        return inhalte[danach_[0].bildkennungen[0]]

    assert inhalt() == alt
    ordner = tmp_path / "openspec/changes/hoeher/specs/logger/bilder"
    ordner.mkdir()
    (ordner / "leuchte.png").write_bytes(neu)
    assert inhalt() == neu
    (ordner / "leuchte.png").unlink()
    (specs / "logger/bilder/leuchte.png").unlink()
    danach_, inhalte = vorschlag.mit_bildern(vorschlag.anforderungen_danach(specs, "hoeher"), tmp_path, specs, "hoeher", git)
    assert danach_[0].bildkennungen == ("",) and inhalte == {}
