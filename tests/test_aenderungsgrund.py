"""Änderungsgrund und beide Fassungen im Freigabedokument (ab 1.10.0): Feldzeile und ihre Prüfung, Vergleich mit der
vorigen Baseline, Markierung der Unterschiede, Hinweis der Prüfung, Skill und Konventionen."""

import re
import subprocess
from pathlib import Path

import pytest
from reportlab.platypus import KeepTogether, Paragraph, Table

from hilfen import anforderung_neu, echtes_oft, pdf_text, spec_md
from nachweis import (
    aenderungen, dokumente, fassungen, generator, grundausstattung, kennungen, pruefung, satz, stand, unterschiede,
)
from nachweis.__main__ import main
from test_aenderungen import freigegeben

WURZEL = Path(__file__).resolve().parents[1]
DATEI = Path("openspec/specs/logger/spec.md")
GRUND = "früherer Alarm (K-002)"
ALARM = "Wenn die Temperatur 28 °C überschreitet, löst das Gerät einen Alarm aus."
SZENARIO = "#### Scenario: S\n- **WHEN** a\n- **THEN** b\n"


def anforderung(kennung: str, *gruende: str, titel: str = "Alarm", aussage: str = ALARM, **felder) -> str:
    """Anforderung im Feldformat mit einem Feld ``Änderungsgrund:`` je Eintrag aus ``gruende``."""
    zeilen = "".join(f"Änderungsgrund: {g}\n\n" for g in gruende)
    return anforderung_neu(kennung, titel, aussage=zeilen + aussage, **felder)


def lies(*bloecke: str) -> list[kennungen.Anforderung]:
    return kennungen.lies_anforderungen(spec_md(*bloecke), DATEI)


def befunde(*bloecke: str) -> list[str]:
    return [str(b) for b in kennungen.pruefe(lies(*bloecke))]


def vergleiche(alt: list[str] | str, neu: list[str] | str) -> aenderungen.Aenderungen:
    a, b = ([x] if isinstance(x, str) else x for x in (alt, neu))
    return aenderungen.vergleiche(lies(*a), lies(*b), "baseline/1.0", "HEAD")


def absaetze(bausteine) -> list[Paragraph]:
    """Alle Absätze in Lesereihenfolge, auch die in Tabellen und zusammengehaltenen Blöcken."""
    ergebnis = []
    for b in bausteine:
        if isinstance(b, Paragraph):
            ergebnis.append(b)
        elif isinstance(b, KeepTogether):
            ergebnis += absaetze(b._content)
        elif isinstance(b, Table):
            zellen = [zelle for zeile in b._cellvalues for zelle in zeile]
            ergebnis += absaetze(z for zelle in zellen for z in (zelle if isinstance(zelle, list) else [zelle]))
    return ergebnis


def texte(a: aenderungen.Aenderungen) -> list[str]:
    return ["".join(f.text for f in x.frags) for x in absaetze(dokumente._aenderungen(a))]


def markiert(a: aenderungen.Aenderungen) -> tuple[list[str], list[str]]:
    """(durchgestrichen, unterstrichen) im Teil mit den Änderungen, ohne den Satz, der die Zeichen erklärt."""
    ergebnis: dict[str, list[str]] = {"strike": [], "underline": []}
    for x in absaetze(dokumente._aenderungen(a)):
        if "".join(f.text for f in x.frags).startswith("In der bisherigen Fassung"):
            continue
        for f in x.frags:
            for _, art, *_ in getattr(f, "us_lines", None) or []:
                ergebnis[art].append(f.text)
    return ergebnis["strike"], ergebnis["underline"]


# ---------------------------------------------------------------- Feldzeile


# [utest~test_grund_ueber_zwei_zeilen~1->req~ABN-0014~1]
def test_grund_ueber_zwei_zeilen():
    (a,) = lies(anforderung("req~SAF-0001~2", "Der Sensor weicht um 2 °C ab;\nder Alarm kommt früher (K-002)."))
    assert a.aenderungsgruende == ("Der Sensor weicht um 2 °C ab; der Alarm kommt früher (K-002).",)
    assert a.teile.aussage == ALARM and kennungen.pruefe([a]) == []


# [utest~test_feldzeile_beendet_den_grund~1->req~ABN-0014~1]
@pytest.mark.parametrize("feld", ["Needs: impl", "Kundenkennung: LH-1", "Sichtbarkeit: intern", "Änderungsgrund: zweiter"])
def test_feldzeile_beendet_den_grund(feld):
    t = kennungen.zerlege(f"Änderungsgrund: erster\n{feld}\n\nDas System speichert.\n")
    assert t.aenderungsgrund[0] == "erster" and t.aussage == "Das System speichert."
    assert (t.needs, t.kundenkennung, t.sichtbarkeit, t.aenderungsgrund[1:]) == (
        ("impl",) if "Needs" in feld else (), ("LH-1",) if "Kunden" in feld else (),
        ("intern",) if "Sichtbarkeit" in feld else (), ("zweiter",) if "zweiter" in feld else (),
    )


# [utest~test_mehrere_gruende~1->req~ABN-0014~1]
def test_mehrere_gruende():
    (a,) = lies(anforderung("req~SAF-0001~3", "erster", "zweiter", "erster"))
    assert a.teile.aenderungsgrund == ("erster", "zweiter", "erster") and a.aenderungsgruende == ("erster", "zweiter")
    assert a.teile.aussage == ALARM


# [utest~test_schluesselwort_im_grund~1->req~ABN-0014~1]
def test_schluesselwort_im_grund():
    assert befunde(anforderung("req~SAF-0001~2", "vorher SHOULD, jetzt MUST")) == []
    assert "Schlüsselwort MUST" in befunde(anforderung("req~SAF-0001~2", aussage="Das System MUST speichern."))[0]


# [utest~test_kennung_im_grund~1->req~ABN-0014~1]
def test_kennung_im_grund():
    grund = "folgt aus `req~FNC-0012~1`,\n`req~FNC-0012~1` nennt den Wert"
    a, b = lies(anforderung("req~FNC-0010~1", grund), anforderung("req~FNC-0012~1"))
    assert a.kennungen == ("req~FNC-0010~1",) and kennungen.pruefe([a, b]) == []
    assert a.aenderungsgruende == ("folgt aus `req~FNC-0012~1`, `req~FNC-0012~1` nennt den Wert",)


# [utest~test_openfasttrace_liest_den_grund_nicht~1->req~ABN-0014~1]
def test_openfasttrace_liest_den_grund_nicht(tmp_path):
    # Am Zeilenanfang hielte OpenFastTrace die Kennung für eine eigene Anforderung, der die Needs-Zeile gehört.
    text = spec_md(
        anforderung("req~FNC-0010~1", "folgt aus\n`req~FNC-0099~1` im alten Lastenheft", needs="insp"),
        anforderung("req~FNC-0012~1", needs="insp"),
    )
    datei = tmp_path / DATEI
    datei.parent.mkdir(parents=True)
    datei.write_text(text, encoding="utf-8", newline="\n")
    konfig = pruefung.lies_konfiguration(tmp_path)
    anforderungen = kennungen.sammle(tmp_path / konfig.spezifikationen)
    with pruefung.trace_quellen(tmp_path, konfig, anforderungen, []) as quellen:
        elemente = pruefung.lies_elemente(echtes_oft(tmp_path), quellen)
    assert pruefung.vergleiche_eingelesen(kennungen.erwartete_kennungen(anforderungen), elemente, konfig.spezifikationen) == []
    assert sorted((e.kennung, e.quellzeile) for e in elemente if e.kennung.startswith("req~")) == [
        (k, next(i for i, z in enumerate(text.splitlines(), start=1) if z == f"`{k}`"))
        for k in ("req~FNC-0010~1", "req~FNC-0012~1")
    ]
    assert datei.read_text(encoding="utf-8") == text


# [utest~test_grund_nur_vor_dem_ersten_szenario~1->req~ABN-0014~1]
def test_grund_nur_vor_dem_ersten_szenario():
    (a, b) = lies(
        anforderung("req~a~1") + "- **AND** c\nÄnderungsgrund: gehört zum Szenario\n",
        "### Requirement: B\n`req~b~1`\n\nVerbindlichkeit: MUST\n\n```\nÄnderungsgrund: Beispiel\n```\n\nB.\n\nNeeds: impl\n",
    )
    assert a.aenderungsgruende == b.aenderungsgruende == () and a.zeilen_grund == b.zeilen_grund == ()
    assert "Änderungsgrund: Beispiel" in b.teile.aussage


# ---------------------------------------------------------------- Prüfung der Feldzeile


# [utest~test_leerer_grund_ist_ein_befund~1->req~ABN-0020~1]
def test_leerer_grund_ist_ein_befund():
    block = anforderung("req~SAF-0001~2", "erster", "")
    zeile = [i for i, z in enumerate(spec_md(block).splitlines(), start=1) if z.startswith("Änderungsgrund:")][1]
    assert befunde(block) == [
        f"{DATEI.as_posix()}:{zeile}: Anforderung „Alarm“ (SAF-0001): hinter „Änderungsgrund:“ steht kein Text"
    ]


# [utest~test_fehlende_leerzeile_nach_dem_grund~1->req~ABN-0020~1]
def test_fehlende_leerzeile_nach_dem_grund():
    block = anforderung("req~SAF-0001~2", GRUND).replace(f"{GRUND}\n\n", f"{GRUND}\n")
    zeile = next(i for i, z in enumerate(spec_md(block).splitlines(), start=1) if z.startswith("Änderungsgrund:"))
    (befund,) = befunde(block)
    assert befund.startswith(f"{DATEI.as_posix()}:{zeile}: ") and "die Aussage fehlt" in befund and "Leerzeile" in befund
    assert befunde(anforderung("req~SAF-0001~2", GRUND)) == []  # Gegenprobe


# ---------------------------------------------------------------- Vergleich


# [utest~test_nur_der_grund_ist_keine_aenderung~1->req~ABN-0004~4]
@pytest.mark.parametrize("alt, neu", [((), (GRUND,)), ((GRUND,), ()), ((GRUND,), ("ein anderer\nüber zwei Zeilen",))])
def test_nur_der_grund_ist_keine_aenderung(alt, neu):
    a = vergleiche(anforderung("req~a~1", *alt), anforderung("req~a~1", *neu))
    assert a.leer and a.unveraendert == 1
    # Gegenprobe: Ein anderer Text ist mit und ohne Grund eine Änderung.
    b = vergleiche(anforderung("req~a~1", *alt), anforderung("req~a~1", *neu, aussage="Etwas anderes."))
    assert [x.kennung for x in b.text_geaendert] == ["req~a"]


# [utest~test_neuer_grund_steht_im_dokument~1->req~ABN-0015~1]
def test_neuer_grund_steht_im_dokument():
    a = vergleiche(anforderung("req~a~1"), anforderung("req~a~2", GRUND, aussage=ALARM.replace("28", "26")))
    assert a.geaendert[0].gruende == (GRUND,) and f"Änderungsgrund: {GRUND}" in texte(a)
    assert not any(dokumente.KEIN_GRUND in t for t in texte(a))


# [utest~test_grund_einer_frueheren_aenderung_zaehlt_nicht~1->req~ABN-0015~1]
def test_grund_einer_frueheren_aenderung_zaehlt_nicht():
    # Anders umbrochen ist es derselbe Grund.
    a = vergleiche(anforderung("req~a~2", GRUND), anforderung("req~a~3", GRUND.replace(" ", "\n"), aussage="Neu."))
    assert "Änderungsgrund: kein Grund angegeben" in texte(a) and not any(GRUND in t for t in texte(a))


# [utest~test_zwei_neue_gruende_in_ihrer_reihenfolge~1->req~ABN-0015~1]
def test_zwei_neue_gruende_in_ihrer_reihenfolge():
    a = vergleiche(anforderung("req~a~1", "alt"), anforderung("req~a~3", "alt", "zweiter Wunsch", "Anfang Mai", aussage="Neu."))
    gruende = [t for t in texte(a) if t.startswith("Änderungsgrund:")]
    assert gruende == ["Änderungsgrund: zweiter Wunsch", "Änderungsgrund: Anfang Mai"]


# [utest~test_text_geaendert_ohne_grund~1->req~ABN-0015~1]
def test_text_geaendert_ohne_grund():
    a = vergleiche(anforderung("req~a~1"), anforderung("req~a~1", aussage=ALARM.replace("löst", "meldet")))
    assert a.text_geaendert[0].ohne_grund and "Änderungsgrund: kein Grund angegeben" in texte(a)


# [utest~test_nur_die_kundenkennung_geaendert~1->req~ABN-0015~1, req~ABN-0016~1]
def test_nur_die_kundenkennung_geaendert():
    a = vergleiche(anforderung("req~a~1", kundenkennung="LH-017"), anforderung("req~a~1", kundenkennung="LH-017, LH-018"))
    t = texte(a)
    assert a.text_geaendert[0].nur_zuordnung and not a.text_geaendert[0].ohne_grund
    assert "Kundenkennung LH-017 -> LH-017, LH-018" in t
    assert not any(x.startswith("Änderungsgrund:") or ALARM in x or "bisherigen Fassung" in x for x in t)
    # Steht trotzdem ein neuer Grund da, erscheint er.
    mit = vergleiche(anforderung("req~a~1"), anforderung("req~a~1", GRUND, kundenkennung="LH-1"))
    assert {f"Änderungsgrund: {GRUND}", "Kundenkennung keine -> LH-1"} <= set(texte(mit))


# [utest~test_nur_der_verweis_auf_die_oberanforderung_geaendert~1->req~ABN-0016~1]
def test_nur_der_verweis_auf_die_oberanforderung_geaendert():
    def mit(ober: str) -> str:
        return anforderung("req~FNC-0011~1", teil_von=ober)

    t = texte(vergleiche(mit("req~FNC-0010~1"), mit("req~FNC-0010~2")))
    assert "Teil von FNC-0010 Rev. 1 -> Rev. 2" in t and not any(ALARM in x or "kein Grund" in x for x in t)
    andere = texte(vergleiche(mit("req~FNC-0010~1"), mit("req~FNC-0020~1")))
    assert "Teil von FNC-0010 Rev. 1 -> FNC-0020 Rev. 1" in andere
    neu = texte(vergleiche(anforderung("req~FNC-0011~1"), mit("req~FNC-0010~1")))
    assert "Teil von keiner -> FNC-0010 Rev. 1" in neu


# [utest~test_beide_fassungen_vollstaendig~1->req~ABN-0016~1]
def test_beide_fassungen_vollstaendig():
    alt = anforderung("req~a~1", titel="Alarm", stufe="SHOULD", needs="impl, utest")
    neu = anforderung("req~a~2", titel="Früher Alarm", aussage=ALARM.replace("28", "26"), needs="impl, meas")
    t = texte(vergleiche(alt, neu))
    bisher, danach = t.index("Bisher (baseline/1.0, Rev. 1)"), t.index("Neu (Rev. 2)")
    assert t[bisher + 1:danach] == [
        "Alarm", f"Soll: {ALARM}", "Nachweis: Umsetzung, automatischer Test", "Szenario: S", "WHEN", "a", "THEN", "b",
    ]
    assert t[danach + 1:] == [
        "Früher Alarm", f"Muss: {ALARM.replace('28', '26')}", "Nachweis: Umsetzung, Messung", "Szenario: S", "WHEN", "a",
        "THEN", "b",
    ]


# [utest~test_entfallene_mit_letzter_fassung~1->req~ABN-0016~1]
def test_entfallene_mit_letzter_fassung():
    a = vergleiche([anforderung("req~a~1"), anforderung("req~b~4", titel="Druck", aussage="Das Gerät druckt.")], anforderung("req~a~1"))
    t = texte(a)
    assert t[t.index("Bisher (baseline/1.0, Rev. 4)") + 1:] == [
        "Druck", "Muss: Das Gerät druckt.", "Nachweis: Umsetzung, automatischer Test", "Szenario: S", "WHEN", "a", "THEN", "b",
    ]
    assert markiert(a) == ([], []) and not any("Grund" in x or "bisherigen Fassung" in x for x in t)


# [utest~test_andere_sichtbarkeit_wird_genannt~1->req~ABN-0016~1]
def test_andere_sichtbarkeit_wird_genannt():
    t = texte(vergleiche(anforderung("req~a~1"), anforderung("req~a~1", sichtbarkeit="intern")))
    assert "Sichtbarkeit für den Auftraggeber -> intern" in t and "Wortlaut gleich." in t


# [itest~test_fassungen_ueber_zwei_baselines~1->req~ABN-0016~1]
def test_fassungen_ueber_zwei_baselines(git_repo, tmp_path, monkeypatch):
    """Drei Freigaben: Der Grund der ersten Änderung erscheint in der zweiten Freigabe und in der dritten nicht mehr."""
    def freigabe(name: str, *bloecke: str) -> str:
        # Die jüngste Baseline ist die mit der spätesten Zeit, auf die Sekunde: Zwei Tags des Tests lägen sonst gleichauf.
        monkeypatch.setenv("GIT_COMMITTER_DATE", f"2026-12-2{name[-1]}T10:00:00+01:00")
        git_repo.schreibe("openspec/specs/x/spec.md", spec_md(*bloecke))
        git_repo.commit()
        datei, _, _ = generator.freigabe(git_repo.wurzel, stand.git_lauf(git_repo.wurzel), name, tmp_path / name)
        freigegeben(git_repo, name)
        git_repo.commit()
        return pdf_text(datei)

    druck = anforderung("req~b~1", titel="Druck", aussage="Das Gerät druckt auf Papier.")
    erste = freigabe("baseline/1.0", anforderung("req~a~1"), druck)
    zweite = freigabe("baseline/1.1", anforderung("req~a~2", GRUND, aussage=ALARM.replace("28", "26")))
    dritte = freigabe("baseline/1.2", anforderung("req~a~3", GRUND, aussage=ALARM.replace("28", "25")))

    assert "Änderungen gegenüber" not in erste and "Grund" not in erste
    assert f"Änderungsgrund: {GRUND}" in zweite
    bisher, neu = zweite.index("Bisher (baseline/1.0, Rev. 1)"), zweite.index("Neu (Rev. 2)")
    assert bisher < zweite.index("28 °C") < neu < zweite.index("26 °C")
    assert "Das Gerät druckt auf Papier." in zweite[zweite.index("Entfallen"):]
    assert "Änderungsgrund: kein Grund angegeben" in dritte and GRUND not in dritte
    assert "Bisher (baseline/1.1, Rev. 2)" in dritte and "Das Gerät druckt" not in dritte


# ---------------------------------------------------------------- Markierung


# [utest~test_ein_wert_geaendert~1->req~ABN-0017~1]
def test_ein_wert_geaendert():
    a = vergleiche(anforderung("req~a~1"), anforderung("req~a~2", aussage=ALARM.replace("28", "26")))
    assert markiert(a) == (["28"], ["26"])
    t = texte(a)
    satz_davor = "In der bisherigen Fassung ist Entferntes durchgestrichen, in der neuen Neues unterstrichen."
    assert t.index(satz_davor) < t.index("a Rev. 1 -> Rev. 2 Alarm")


# [utest~test_verbindlichkeit_geaendert~1->req~ABN-0017~1]
def test_verbindlichkeit_geaendert():
    assert markiert(vergleiche(anforderung("req~a~1", stufe="SHOULD"), anforderung("req~a~2"))) == (["Soll"], ["Muss"])
    schwaecher = vergleiche(anforderung("req~a~1"), anforderung("req~a~2", stufe="MAY"))
    assert markiert(schwaecher) == (["Muss"], ["Darf"])


# [utest~test_verbot_in_der_vorigen_baseline~1->req~KET-0013~1]
def test_verbot_in_der_vorigen_baseline():
    """Umgestellt mit gleicher Revision: Der Auftraggeber sieht das alte Verbot als Verbot und die neue Fassung daneben."""
    alt = anforderung("req~a~1", stufe="MUST NOT", aussage="Das Gerät überträgt Messdaten an Dritte.")
    neu = anforderung("req~a~1", stufe="MUST", aussage="Das Gerät überträgt Messdaten an Dritte nur mit Zustimmung des Nutzers.")
    a = vergleiche(alt, neu)
    assert (len(a.text_geaendert), a.geaendert, a.neu, a.entfallen) == (1, [], [], [])
    t = texte(a)
    ab = next(i for i, x in enumerate(t) if x.startswith("Text geändert, Revision gleich"))
    (bisher,) = [i for i, x in enumerate(t) if x == "Darf nicht: Das Gerät überträgt Messdaten an Dritte."]
    (jetzt,) = [i for i, x in enumerate(t) if x == "Muss: Das Gerät überträgt Messdaten an Dritte nur mit Zustimmung des Nutzers."]
    assert ab < bisher < jetzt
    assert markiert(a) == (["Darf nicht"], ["Muss", "nur mit Zustimmung des Nutzers"])


# [utest~test_neues_und_entferntes_szenario~1->req~ABN-0017~1]
def test_neues_und_entferntes_szenario():
    drittes = SZENARIO.replace(": S", ": Sensor fehlt").replace(" a\n", " kein Wert kommt\n").replace(" b\n", " ertönt der Summer\n")
    ohne, mit = anforderung("req~a~1"), anforderung("req~a~2") + "\n" + drittes
    alles = ["Sensor fehlt", "WHEN", "kein Wert kommt", "THEN", "ertönt der Summer"]
    assert markiert(vergleiche(ohne, mit)) == ([], alles)
    assert markiert(vergleiche(mit.replace("~2", "~1"), ohne.replace("~1", "~2"))) == (alles, [])


# [utest~test_schritt_im_szenario_geaendert~1->req~ABN-0017~1]
def test_schritt_im_szenario_geaendert():
    alt = anforderung("req~a~1").replace("**WHEN** a", "**WHEN** der Wert 28,1 beträgt")
    neu = alt.replace("a~1", "a~2").replace("28,1", "26,1").replace("- **THEN**", "- **AND** der Sensor antwortet\n- **THEN**")
    assert markiert(vergleiche(alt, neu)) == (["28,1"], ["26,1", "AND", "der Sensor antwortet"])


# [utest~test_weitgehend_neu_geschrieben~1->req~ABN-0017~1]
def test_weitgehend_neu_geschrieben():
    alt, neu = "Das Gerät misst alle zehn Minuten die Temperatur.", "Bei Alarm blinkt die Leuchte rot und der Summer ertönt."
    assert markiert(vergleiche(anforderung("req~a~1", aussage=alt), anforderung("req~a~2", aussage=neu))) == ([alt], [neu])
    # Ein angehängter Satz macht den unveränderten davor nicht neu, auch wenn er viel länger ist.
    mehr = "Danach sendet es den Wert an die Leitstelle, sofern eine Verbindung besteht, und wartet auf die Quittung."
    ergaenzt = vergleiche(anforderung("req~a~1", aussage=alt), anforderung("req~a~2", aussage=f"{alt} {mehr}"))
    assert markiert(ergaenzt) == ([], [mehr])


# [utest~test_nur_die_reihenfolge_geaendert~1->req~ABN-0017~1]
def test_nur_die_reihenfolge_geaendert():
    eins, zwei = SZENARIO.replace(": S", ": Eins"), SZENARIO.replace(": S", ": Zwei").replace(" b\n", " c\n")
    rumpf = anforderung("req~a~1").replace(SZENARIO, "")
    a = vergleiche(rumpf + eins + "\n" + zwei, rumpf + zwei + "\n" + eins)
    assert markiert(a) == ([], []) and dokumente.NUR_REIHENFOLGE in texte(a)
    auszeichnung = vergleiche(anforderung("req~a~1"), anforderung("req~a~1", aussage=ALARM.replace("28 °C", "**28 °C**")))
    assert markiert(auszeichnung) == ([], []) and dokumente.NUR_REIHENFOLGE in texte(auszeichnung)
    # Gegenprobe: Wo etwas markiert ist, steht der Satz nicht; ist nur die Revision anders, sagt das Dokument das.
    assert not any("Wortlaut gleich" in t for t in texte(vergleiche(anforderung("req~a~1"), anforderung("req~a~2", aussage="Neu."))))
    assert dokumente.NUR_REVISION in texte(vergleiche(anforderung("req~a~1"), anforderung("req~a~2")))


# [utest~test_aufzaehlung_bleibt_aufzaehlung~1->req~ABN-0017~1]
def test_aufzaehlung_bleibt_aufzaehlung():
    alt = "Das Gerät speichert:\n\n- Temperatur\n- Uhrzeit"
    neu = alt.replace("- Uhrzeit", "- relative Luftfeuchte\n- Uhrzeit")
    a = vergleiche(anforderung("req~a~1", aussage=alt), anforderung("req~a~2", aussage=neu))
    assert markiert(a) == ([], ["relative Luftfeuchte"])
    x = a.geaendert[0]
    _, danach, _ = fassungen.gegenueber(fassungen.fassung(x.fassung_alt), fassungen.fassung(x.fassung_neu))
    assert danach.aussage.split("\n")[3] == f"- {satz.NEU[0]}relative Luftfeuchte{satz.NEU[1]}"


# [utest~test_markierung_bleibt_in_der_zeile~1->req~ABN-0017~1]
def test_markierung_bleibt_in_der_zeile():
    """Über einen Umbruch reichende Markierung wäre im Satz ein Fehler; jedes Zeichen des Texts bleibt erhalten."""
    alt, neu = ["a b\n\nc"], ["x y\n\n- z\n1. w <&> req~SAF-0001~2"]
    for stuecke, original in zip(unterschiede.vergleiche(alt, neu), (alt, neu)):
        assert ["".join(t for t, _ in s) for s in stuecke] == original
        assert not any("\n" in t for s in stuecke for t, nur_hier in s if nur_hier)
    html = satz.markup(f"{satz.ENTFERNT[0]}a < req~SAF-0001~2{satz.ENTFERNT[1]} {satz.NEU[0]}offen")
    assert "<strike>a &lt; SAF-0001 Rev. 2</strike>" in html and "<u>" not in html  # ein einzelnes Zeichen markiert nichts


# ---------------------------------------------------------------- Hinweis der Prüfung


def hinweise(git_repo, alt: list[str], neu: list[str], freigeben: bool = True) -> list[str]:
    """Die Hinweise zum Änderungsgrund, nachdem ``alt`` als baseline/1.0 freigegeben und ``neu`` committet ist."""
    git_repo.schreibe("openspec/specs/x/spec.md", spec_md(*alt))
    git_repo.commit()
    if freigeben:
        freigegeben(git_repo)
    git_repo.schreibe("openspec/specs/x/spec.md", spec_md(*neu))
    git_repo.commit()
    ergebnis = pruefung.pruefe_projekt(git_repo.wurzel, ohne_oft, stand.git_lauf(git_repo.wurzel))
    return [h for h in ergebnis.hinweise if "Änderungsgr" in h]


def ohne_oft(args: list[str]) -> subprocess.CompletedProcess[str]:
    leer = '<?xml version="1.0" encoding="UTF-8"?><specdocument></specdocument>' if "aspec" in args else "ok - 0 total"
    return subprocess.CompletedProcess(args, 0, leer, "")


# [utest~test_hinweis_auf_fehlenden_grund~1->req~ABN-0018~1]
def test_hinweis_auf_fehlenden_grund(git_repo):
    (hinweis,) = hinweise(
        git_repo,
        [anforderung("req~SAF-0001~1"), anforderung("req~b~1"), anforderung("req~c~1"), anforderung("req~d~1")],
        [anforderung("req~SAF-0001~2", aussage="Neu."), anforderung("req~b~2", GRUND, aussage="Neu."),
         anforderung("req~c~1", kundenkennung="LH-1"), anforderung("req~d~1")],
    )
    assert hinweis.startswith("1 Anforderung seit baseline/1.0 geändert, ohne neuen Änderungsgrund: SAF-0001 – ")


# [utest~test_hinweis_aendert_den_rueckgabewert_nicht~1->req~ABN-0018~1]
def test_hinweis_aendert_den_rueckgabewert_nicht(git_repo, monkeypatch, capsys):
    monkeypatch.setenv("NACHWEIS_CACHE", str(WURZEL / ".cache"))
    marke = "# [" + "impl->req~SAF-0001~{0}]\n"  # nie wörtlich: OpenFastTrace liest auch diesen Quelltext
    ergebnisse = {}
    for name, grund in (("ohne", ()), ("mit", (GRUND,))):
        git_repo.schreibe("src/a.py", marke.format(1))
        git_repo.schreibe("openspec/specs/x/spec.md", spec_md(anforderung("req~SAF-0001~1", needs="impl")))
        git_repo.commit()
        if name == "ohne":
            freigegeben(git_repo)
        git_repo.schreibe("src/a.py", marke.format(2))
        git_repo.schreibe("openspec/specs/x/spec.md", spec_md(anforderung("req~SAF-0001~2", *grund, aussage="Neu.", needs="impl")))
        git_repo.commit()
        rueckgabe = main(["pruefen", "--wurzel", str(git_repo.wurzel)])
        ergebnisse[name] = (rueckgabe, "ohne neuen Änderungsgrund: SAF-0001" in capsys.readouterr().out)
    assert ergebnisse == {"ohne": (0, True), "mit": (0, False)}


# [utest~test_hinweis_nennt_hoechstens_zehn~1->req~ABN-0018~1]
def test_hinweis_nennt_hoechstens_zehn(git_repo):
    nummern = list(range(24, 0, -1))
    (hinweis,) = hinweise(
        git_repo, [anforderung(f"req~FNC-{n:04}~1") for n in nummern],
        [anforderung(f"req~FNC-{n:04}~2", aussage="Neu.") for n in nummern],
    )
    genannt = ", ".join(f"FNC-{n:04}" for n in range(1, 11))
    assert hinweis.startswith("24 Anforderungen") and f": {genannt} und 14 weitere – " in hinweis


# [utest~test_kein_hinweis_wenn_jeder_grund_da_ist~1->req~ABN-0018~1]
def test_kein_hinweis_wenn_jeder_grund_da_ist(git_repo):
    assert hinweise(git_repo, [anforderung("req~a~1")], [anforderung("req~a~2", GRUND, aussage="Neu.")]) == []


# [utest~test_kein_hinweis_ohne_gueltige_baseline~1->req~ABN-0018~1]
def test_kein_hinweis_ohne_gueltige_baseline(git_repo):
    git_repo.schreibe("README.md", "x")
    git_repo.commit()
    git_repo.tag("baseline/0.9")  # ein Tag ohne Freigabedatensatz ist keine Baseline
    assert hinweise(git_repo, [anforderung("req~a~1")], [anforderung("req~a~2", aussage="Neu.")], freigeben=False) == []


# [utest~test_unlesbarer_stand_wird_genannt~1->req~ABN-0018~1]
def test_unlesbarer_stand_wird_genannt(git_repo, monkeypatch):
    def unlesbar(*_):
        raise pruefung.staende.StandFehler("Spezifikationen im Stand baseline/1.0 nicht lesbar: kaputt")

    monkeypatch.setattr(pruefung.staende, "lies_stand", unlesbar)
    (hinweis,) = hinweise(git_repo, [anforderung("req~a~1")], [anforderung("req~a~2", aussage="Neu.")])
    assert hinweis == "Änderungsgründe nicht geprüft: Spezifikationen im Stand baseline/1.0 nicht lesbar: kaputt"


# ---------------------------------------------------------------- Skill und Konventionen


def abschnitt(text: str, ueberschrift: str) -> str:
    """Von dieser Überschrift bis zur nächsten gleicher oder höherer Ebene, außerhalb von Codeblöcken eingerückt."""
    ebene = len(ueberschrift) - len(ueberschrift.lstrip("#"))
    rest = text[text.index(ueberschrift) + len(ueberschrift):]
    ende = re.search(rf"^#{{1,{ebene}}} ", rest, re.MULTILINE)
    return rest[:ende.start()] if ende else rest


# [utest~test_skill_verlangt_grund_und_fragt_nach~1->req~ABN-0019~1]
def test_skill_verlangt_grund_und_fragt_nach():
    ablauf = abschnitt(grundausstattung.skill(), "### 12. Anforderung ändern")
    fliesstext = " ".join(ablauf.split())
    assert "Steht die Anforderung schon in einer freigegebenen Baseline, bekommt sie eine Zeile `Änderungsgrund:`" in fliesstext
    assert "in der Sprache des Auftraggebers" in fliesstext
    assert "Hat ihn niemand genannt, fragt der Assistent danach" in fliesstext
    assert "Ein Grund aus einer früheren Baseline zählt nicht noch einmal" in fliesstext
    beispiel = "\n".join(z.removeprefix("   ") for z in ablauf.split("   ```\n")[1].splitlines())
    (a,) = kennungen.lies_anforderungen(beispiel, DATEI)
    assert len(a.aenderungsgruende) == 1 and a.teile.aussage.startswith("Wenn die") and kennungen.pruefe([a]) == []


# [utest~test_konventionen_zum_aenderungsgrund~1->req~ABN-0019~1]
def test_konventionen_zum_aenderungsgrund():
    text = (WURZEL / "docs/konventionen.md").read_text(encoding="utf-8")
    felder = abschnitt(text, "## 2. Kennung, Feldzeilen und Nachweisarten")
    beispiel = felder[felder.index("      Änderungsgrund:"):].split("\n\n")[0]
    assert len(beispiel.splitlines()) == 2 and "Danach steht eine **Leerzeile**" in felder
    revision = " ".join(abschnitt(text, "## 3. Revision").split())
    for aussage in (
        "die schon in einer freigegebenen Baseline steht, bekommt sie im selben Vorschlag eine Zeile `Änderungsgrund:`",
        "in der Sprache des Auftraggebers", "**zählt nicht** noch einmal", "Ein KI-Assistent **erfindet keinen Grund**",
        "fragt er nach",
    ):
        assert aussage in revision, aussage
