"""Das Prüfzeugnis als maschinenlesbarer Bericht: Inhalt, Format, Prüfsumme und der Befehl ``sichte``."""

import json
import re
import subprocess
import sys
import textwrap
from dataclasses import replace
from pathlib import Path

import pytest

from hilfen import anforderung_neu, pdf_seiten, spec_md
from nachweis import __version__, dokumente, generator, kennungen, kundendokument, matrix, pruefzeugnis, stand
from nachweis.__main__ import main
from nachweis.stand import Stand

WURZEL = Path(__file__).resolve().parents[1]
KONVENTIONEN = WURZEL / "docs" / "konventionen.md"
SAUBER = Stand("baseline/1.0", "abc123def456", "2026-12-14T10:00:00+01:00", False)
PROJEKT = dokumente.Projekt("Temperaturlogger", "Muster GmbH", "")


def beispiel_matrix(s: Stand = SAUBER) -> matrix.Matrix:
    test = matrix.Beleg("utest", "test_alarm", matrix.B_BESTANDEN, "abc123def456", "2026-12-14")
    messung = matrix.Beleg("meas", "mp-01.toml", matrix.B_DURCHGEFALLEN, "Muster 1", "2026-12-03", "M. Muster")
    begruendung = matrix.Beleg(
        "anal", "an-01.toml", matrix.B_UNUMSETZBAR, "Muster 1", "2026-12-04", "M. Muster", "Reicht nur sieben Monate"
    )
    return matrix.Matrix(
        s,
        [
            matrix.Zeile("req~messung", "2", "Messgenauigkeit", ("Messung",), (messung,), matrix.NICHT_ERFUELLT),
            matrix.Zeile("req~alarm", "1", "Alarm über 28 °C", ("Test",), (test,), matrix.ERFUELLT),
            matrix.Zeile("req~hilfe", "1", "Interne Prüfhilfe", ("Test",), (), matrix.NICHT_GEPRUEFT, intern=True),
            matrix.Zeile("req~knopfzelle", "1", "Knopfzelle", ("Messung",), (begruendung,), matrix.BEGRUENDET, stufe="SHOULD"),
            matrix.Zeile("req~fahrenheit", "1", "Fahrenheit", ("Test",), (), matrix.OPTIONAL, stufe="MAY"),
        ],
        hinweise=["mp-09.toml: Nachweis zu unbekannter Anforderung req~alt~1"],
    )


def beispiel_bericht(vorbehalte: list[str] | None = None) -> dict:
    """Mit Wortlaut der Anforderung req~alarm, damit jedes Feld des Berichts vorkommt."""
    wortlaut = kennungen.lies_anforderungen(spec_md(anforderung_neu("req~alarm~1", "Alarm")), Path("openspec/specs/t/spec.md"))
    return pruefzeugnis.bericht(beispiel_matrix(), PROJEKT, vorbehalte or [], __version__, wortlaut)


def beispiel_bericht_mit_kunde() -> dict:
    """Wie ``beispiel_bericht``, dazu ein Kundendokument: Erst damit kommt jedes Feld der Formatversion 3 vor."""
    m = beispiel_matrix()
    m.zeilen[1] = replace(m.zeilen[1], kundenkennungen=("LH-017",))
    dokument = kundendokument.Kundendokument("Lastenheft", Path("kunde/lh.csv"), (
        kundendokument.Eintrag("LH-017", "Alarm", zeile=2),
        kundendokument.Eintrag("LH-001", "Allgemeines", "Kapitelüberschrift", zeile=3),
        kundendokument.Eintrag("LH-002", "Quittieren", zeile=4),
    ))
    m.kundendokument = kundendokument.abdeckung(dokument, m.zeilen)
    wortlaut = kennungen.lies_anforderungen(spec_md(anforderung_neu("req~alarm~1", "Alarm")), Path("openspec/specs/t/spec.md"))
    return pruefzeugnis.bericht(m, PROJEKT, [], __version__, wortlaut)


def schreibe_json(datei: Path, daten, **format_angaben) -> Path:
    datei.write_text(json.dumps(daten, ensure_ascii=False, **format_angaben), encoding="utf-8")
    return datei


# ---------------------------------------------------------------- Bericht


SPEC = spec_md(
    anforderung_neu("req~alarm~1", "Alarm"),
    anforderung_neu("req~hilfe~1", "Interne Prüfhilfe", needs="meas", sichtbarkeit="intern"),
    name="t",
)
ASPEC = (
    '<specdocument><specobjects doctype="req">'
    "<specobject><id>alarm</id><version>1</version><sourcefile>openspec/specs/t/spec.md</sourcefile><coverage>"
    "<needscoverage><needsobj>impl</needsobj><needsobj>utest</needsobj></needscoverage>"
    "<coveringSpecObjects><coveringSpecObject><id>test_alarm</id><version>1</version><doctype>utest</doctype>"
    "<coveringStatus>COVERING</coveringStatus></coveringSpecObject></coveringSpecObjects></coverage></specobject>"
    "<specobject><id>hilfe</id><version>1</version><sourcefile>openspec/specs/t/spec.md</sourcefile><coverage>"
    "<needscoverage><needsobj>meas</needsobj></needscoverage><coveringSpecObjects/></coverage></specobject>"
    "</specobjects></specdocument>"
)


def abnahme_im_projekt(tmp_path: Path, git_antworten: dict[str, str], spec: str = SPEC):
    (tmp_path / "openspec/specs/t").mkdir(parents=True)
    (tmp_path / "openspec/specs/t/spec.md").write_text(spec, encoding="utf-8")
    (tmp_path / "junit.xml").write_text(
        '<testsuite timestamp="2026-12-14T09:00:00"><testcase classname="t" name="test_alarm"/></testsuite>',
        encoding="utf-8",
    )

    def oft_lauf(args):
        return subprocess.CompletedProcess(args, 0, ASPEC, "")

    def git(args):
        antworten = {"rev-parse": "abc123def456\n", "status": "", "describe": "", "for-each-ref": "", "tag": "", **git_antworten}
        return subprocess.CompletedProcess(args, 0, antworten[args[0]], "")

    return generator.abnahme(tmp_path, oft_lauf, git, tmp_path / "aus", [tmp_path / "junit.xml"])


# [utest~test_bericht_und_matrix_aus_demselben_lauf~1->req~PRZ-0001~5]
def test_bericht_und_matrix_aus_demselben_lauf(tmp_path):
    m, gruende, dateien = abnahme_im_projekt(tmp_path, {"describe": "baseline/1.0\n", "tag": "v1.0.0\nbaseline/1.0\n"})
    (bericht_datei,) = [d for d in dateien if d.name == "pruefzeugnis.json"]
    daten = json.loads(bericht_datei.read_text(encoding="utf-8"))

    assert daten["stand"]["commit"] == m.stand.commit == "abc123def456"
    assert daten["stand"]["zeitpunkt"] == m.stand.zeitpunkt
    assert daten["stand"]["tags"] == list(m.stand.tags) == ["v1.0.0"]  # ohne Baseline
    assert {a["kennung"]: (a["ergebnis"], a["bereich"]) for a in daten["anforderungen"]} == {
        z.kennung: (z.ergebnis, z.bereich) for z in m.zeilen
    }
    assert daten["erzeugt_mit"] == f"nachweis {__version__}" and daten["format"] == pruefzeugnis.FORMAT
    (alarm,) = [a for a in daten["anforderungen"] if a["kennung"] == "req~alarm"]
    assert alarm["revision"] == 1 and alarm["stufe"] == "MUST" and alarm["titel"] == "Alarm"
    assert alarm["belege"] == [
        {"art": "utest", "name": "test_alarm", "ergebnis": "bestanden", "version": "abc123def456",
         "datum": "2026-12-14", "pruefer": "", "begruendung": ""}
    ]
    protokoll = pdf_seiten(tmp_path / "aus" / "abnahmeprotokoll.pdf")[0]
    assert gruende[0] in protokoll and "v1.0.0 Commit abc123def456" in protokoll


# [utest~test_interne_anforderung_im_bericht_gekennzeichnet~1->req~PRZ-0001~5]
def test_interne_anforderung_im_bericht_gekennzeichnet(tmp_path):
    _, _, dateien = abnahme_im_projekt(tmp_path, {})
    daten = json.loads(next(d for d in dateien if d.name == "pruefzeugnis.json").read_text(encoding="utf-8"))
    intern = {a["kennung"]: a["intern"] for a in daten["anforderungen"]}
    assert intern == {"req~alarm": False, "req~hilfe": True}


# [utest~test_stand_mit_vorbehalt_im_bericht~1->req~PRZ-0001~5]
def test_stand_mit_vorbehalt_im_bericht(tmp_path):
    ohne_baseline = Stand(stand.KEINE_BASELINE, "abc123def456", "t", True, ("nachweise/neu.toml",))
    gruende = generator.vorbehalte(ohne_baseline, [])
    assert len(gruende) == 2 and "nachweise/neu.toml" in gruende[0] and "keine Baseline" in gruende[1]
    m = beispiel_matrix(ohne_baseline)
    daten = pruefzeugnis.bericht(m, PROJEKT, gruende, __version__)
    assert daten["stand"]["entwurf"] is True and daten["stand"]["vorbehalte"] == gruende
    protokoll = pdf_seiten(dokumente.schreibe_abnahme(m, PROJEKT, gruende, tmp_path / "a.pdf"))[0]
    assert all(" ".join(g.split()) in protokoll for g in gruende)  # derselbe Wortlaut wie im Abnahmeprotokoll

    # Baseline ohne gültigen Freigabedatensatz – auch ohne Änderungen ein Entwurf.
    gruende = generator.vorbehalte(SAUBER, [])
    daten = pruefzeugnis.bericht(beispiel_matrix(), PROJEKT, gruende, __version__)
    assert daten["stand"]["entwurf"] is True and daten["stand"]["vorbehalte"] == [
        "Die Baseline baseline/1.0 hat keinen gültigen Freigabedatensatz."
    ]

    # Gegenprobe: ohne Vorbehalt kein Entwurf.
    daten = beispiel_bericht()
    assert daten["stand"]["entwurf"] is False and daten["stand"]["vorbehalte"] == []


def test_bericht_sortiert_und_zaehlt():
    daten = beispiel_bericht()
    assert [a["kennung"] for a in daten["anforderungen"]] == sorted(a["kennung"] for a in daten["anforderungen"])
    assert daten["zusammenfassung"] == {
        "anzahl": 5, "erfuellt": 1, "nicht_erfuellt": 1, "nicht_geprueft": 1, "begruendet": 1, "optional": 1
    }
    assert daten["projekt"] == {"name": "Temperaturlogger", "auftraggeber": "Muster GmbH", "auftragnehmer": ""}
    assert re.fullmatch(r"sha256:[0-9a-f]{64}", daten["pruefsumme"])


def test_bericht_als_datei_mit_sortierten_schluesseln(tmp_path):
    datei = pruefzeugnis.schreibe(beispiel_bericht(), tmp_path / "aus" / "pruefzeugnis.json")
    roh = datei.read_bytes()
    assert roh.endswith(b"}\n") and b"\r\n" not in roh and "Alarm über 28 °C".encode() in roh
    schluessel = re.findall(r'^  "([a-z_]+)":', roh.decode("utf-8"), re.MULTILINE)
    assert schluessel == sorted(schluessel) and len(schluessel) == 10


# ---------------------------------------------------------------- Format in den Konventionen


def felder_der_beschreibung(text: str) -> set[str]:
    """Feldnamen aus der ersten Spalte der Tabelle „| Feld | Inhalt |“. ``.x`` ersetzt den letzten Teil des Namens
    davor in derselben Zeile; ``….x[]`` setzt vor ``x`` den Pfad des zuletzt genannten Felds, das auf ``x`` endet."""
    zeilen = text.split("| Feld | Inhalt |\n", 1)[1].splitlines()[1:]
    felder: list[str] = []
    for zeile in zeilen:
        if not zeile.startswith("|"):
            break
        letzter = ""
        for name in re.findall(r"`([^`]+)`", zeile.split("|")[1]):
            if name.startswith("…"):
                rest = name[1:]
                erster = rest[1:].split(".")[0].removesuffix("[]")
                basis = next(f for f in reversed(felder) if f == erster or f.endswith("." + erster))
                name = basis.removesuffix(erster).rstrip(".") + rest
            elif name.startswith("."):
                name = letzter.rsplit(".", 1)[0] + name
            felder.append(name)
            letzter = name
    return set(felder)


def felder_des_berichts(daten: dict, praefix: str = "") -> set[str]:
    """Felder eines Berichts: verschachtelte mit Punkt, Einträge einer Liste mit ``[]``; Objekte selbst zählen nicht."""
    felder: set[str] = set()
    for schluessel, wert in daten.items():
        pfad = praefix + schluessel
        if isinstance(wert, dict):
            felder |= felder_des_berichts(wert, pfad + ".")
            continue
        felder.add(pfad)
        for eintrag in wert if isinstance(wert, list) else []:
            if isinstance(eintrag, dict):
                felder |= felder_des_berichts(eintrag, pfad + "[].")
    return felder


# [utest~test_bericht_enthaelt_genau_die_beschriebenen_felder~1->req~PRZ-0002~1]
def test_bericht_enthaelt_genau_die_beschriebenen_felder():
    beschrieben = felder_der_beschreibung(KONVENTIONEN.read_text(encoding="utf-8"))
    daten = beispiel_bericht_mit_kunde()
    # „kundendokument“ selbst ist beschrieben, weil es null sein kann; als Objekt zählen nur seine Felder.
    assert felder_des_berichts(daten) == beschrieben - {"kundendokument"}
    assert felder_des_berichts(beispiel_bericht()) == beschrieben - set(pruefzeugnis.KUNDENDOKUMENT)
    # dieselben Felder prüft sichte als Pflichtfelder, die des Kundendokuments, wenn es nicht null ist
    assert beschrieben == set(pruefzeugnis.FELDER) | set(pruefzeugnis.KUNDENDOKUMENT)
    assert {"anforderungen[].belege[].pruefer", "zusammenfassung.nicht_geprueft", "stand.vorbehalte"} <= beschrieben

    # Gegenprobe: ein Feld nur im Bericht oder nur in der Beschreibung fällt auf.
    assert felder_des_berichts({**daten, "neu": 1}) != beschrieben
    ohne = {k: v for k, v in daten.items() if k != "hinweise"}
    assert felder_des_berichts(ohne) != beschrieben


def test_feldnamen_der_beschreibung_werden_aufgeloest():
    tabelle = (
        "| Feld | Inhalt |\n|---|---|\n| `a.b`, `.c` | x |\n| `l` | y |\n| `l[].m` | z |\n| `….m[].n`, `.o` | w |\n\nEnde\n"
    )
    assert felder_der_beschreibung(tabelle) == {"a.b", "a.c", "l", "l[].m", "l[].m[].n", "l[].m[].o"}


# [utest~test_konventionen_in_beiden_fassungen_byte_gleich~1->req~PRZ-0002~1]
def test_konventionen_in_beiden_fassungen_byte_gleich():
    vorlage = WURZEL / "src" / "nachweis" / "vorlagen" / "konventionen.md.vorlage"
    assert vorlage.read_bytes() == KONVENTIONEN.read_bytes()


def verfahren_der_konventionen() -> str:
    """Die Zeilen Python, mit denen die Konventionen das Nachrechnen der Prüfsumme zeigen."""
    text = KONVENTIONEN.read_text(encoding="utf-8")
    block = text[text.index("    import hashlib, json"):].split("\n\n", 1)[0]
    return textwrap.dedent(block)


# [utest~test_verfahren_aus_den_konventionen_rechnet_dieselbe_pruefsumme~1->req~PRZ-0002~1, req~PRZ-0003~1]
def test_verfahren_aus_den_konventionen_rechnet_dieselbe_pruefsumme(tmp_path):
    def nachgerechnet() -> str:
        lauf = subprocess.run(
            [sys.executable, "-c", verfahren_der_konventionen()], cwd=tmp_path, capture_output=True, text=True,
            encoding="utf-8",
        )
        assert lauf.returncode == 0, lauf.stderr
        return lauf.stdout.strip()

    daten = beispiel_bericht()
    pruefzeugnis.schreibe(daten, tmp_path / "pruefzeugnis.json")
    assert nachgerechnet() == "passt"
    daten["zusammenfassung"]["erfuellt"] = 2
    pruefzeugnis.schreibe(daten, tmp_path / "pruefzeugnis.json")
    assert nachgerechnet() == "passt nicht"


# ---------------------------------------------------------------- Prüfsumme und Sichten


# [utest~test_unveraenderter_bericht_passt~1->req~PRZ-0003~1]
def test_unveraenderter_bericht_passt(tmp_path, capsys):
    datei = pruefzeugnis.schreibe(beispiel_bericht(), tmp_path / "pruefzeugnis.json")
    assert main(["sichte", str(datei)]) == 0
    assert f"Prüfsumme: passt ({beispiel_bericht()['pruefsumme']})" in capsys.readouterr().out


# [utest~test_von_hand_geaenderter_wert_faellt_auf~1->req~PRZ-0003~1]
def test_von_hand_geaenderter_wert_faellt_auf(tmp_path, capsys):
    daten = beispiel_bericht()
    datei = pruefzeugnis.schreibe(daten, tmp_path / "pruefzeugnis.json")
    assert main(["sichte", str(datei)]) == 0  # Gegenprobe: unverändert passt sie
    assert "Prüfsumme: passt (" in capsys.readouterr().out

    text = datei.read_text(encoding="utf-8")
    assert text.count('"ergebnis": "nicht erfüllt"') == 1
    datei.write_text(text.replace('"ergebnis": "nicht erfüllt"', '"ergebnis": "erfüllt"'), encoding="utf-8")
    assert main(["sichte", str(datei)]) == 1
    ausgabe = capsys.readouterr().out
    berechnet = pruefzeugnis.pruefsumme(json.loads(datei.read_text(encoding="utf-8")))
    assert berechnet != daten["pruefsumme"]
    assert f"Prüfsumme: passt NICHT – im Bericht {daten['pruefsumme']}, berechnet {berechnet}" in ausgabe
    assert "Ergebnis: 1 erfüllt" in ausgabe  # die Angaben folgen trotzdem


# [utest~test_nur_anders_formatiert_passt_weiter~1->req~PRZ-0003~1]
def test_nur_anders_formatiert_passt_weiter(tmp_path, capsys):
    daten = beispiel_bericht()
    umgekehrt = dict(reversed(list(daten.items())))
    for name, format_angaben in (("eng.json", {}), ("weit.json", {"indent": 7}), ("ascii.json", {"indent": "\t"})):
        datei = schreibe_json(tmp_path / name, umgekehrt, **format_angaben)
        assert main(["sichte", str(datei)]) == 0, name
    ascii_datei = tmp_path / "escape.json"
    ascii_datei.write_text(json.dumps(umgekehrt, ensure_ascii=True), encoding="utf-8")
    assert main(["sichte", str(ascii_datei)]) == 0
    assert "passt NICHT" not in capsys.readouterr().out


# [utest~test_sichte_gibt_die_angaben_in_fester_reihenfolge_aus~1->req~PRZ-0004~5]
def test_sichte_gibt_die_angaben_in_fester_reihenfolge_aus():
    zeilen = pruefzeugnis.sichte(beispiel_bericht()).zeilen
    assert zeilen[0] == f"Prüfzeugnis Temperaturlogger · erzeugt mit nachweis {__version__} · Format 4"
    assert zeilen[2] == "Stand: Baseline baseline/1.0 · Commit abc123def456 (kein Tag) · 2026-12-14T10:00:00+01:00"
    assert zeilen[3] == "Abnahmefähig: ja"
    assert zeilen[4] == (
        "Ergebnis: 1 erfüllt, 1 nicht erfüllt, 1 nicht geprüft, 1 begründet nicht umgesetzt, 1 optional (von 5)"
    )
    koepfe = [z.split(":")[0] for z in zeilen if not z.startswith(" ")]
    assert koepfe == [
        zeilen[0].split(":")[0], "Prüfsumme", "Stand", "Abnahmefähig", "Ergebnis", "Offen", "Begründete Abweichungen",
        "Hinweise",
    ]
    assert "  - mp-09.toml: Nachweis zu unbekannter Anforderung req~alt~1" in zeilen


# [utest~test_sichte_nennt_offene_anforderungen~1->req~PRZ-0004~5]
def test_sichte_nennt_offene_anforderungen():
    zeilen = pruefzeugnis.sichte(beispiel_bericht()).zeilen
    offen = zeilen[zeilen.index("Offen:") + 1:zeilen.index("Begründete Abweichungen:")]
    assert offen == [
        "  req~hilfe~1  Interne Prüfhilfe: nicht geprüft (intern)",
        "  req~messung~2  Messgenauigkeit: nicht erfüllt",
    ]


# [utest~test_sichte_nennt_begruendete_abweichungen~1->req~PRZ-0004~5]
def test_sichte_nennt_begruendete_abweichungen():
    zeilen = pruefzeugnis.sichte(beispiel_bericht()).zeilen
    i = zeilen.index("Begründete Abweichungen:")
    assert zeilen[i + 1] == "  req~knopfzelle~1  Reicht nur sieben Monate (Analyse, M. Muster, 2026-12-04)"

    # Ohne Abweichung, offene Punkte und Hinweise: je „keine“.
    m = matrix.Matrix(SAUBER, [matrix.Zeile("req~a", "1", "A", ("Test",), (), matrix.ERFUELLT)])
    zeilen = pruefzeugnis.sichte(pruefzeugnis.bericht(m, PROJEKT, [], __version__)).zeilen
    assert {"Offen: keine", "Begründete Abweichungen: keine", "Hinweise: keine"} <= set(zeilen)


def test_sichte_bei_vorbehalt_nicht_abnahmefaehig():
    gruende = ["Es gibt keine Baseline: Der Anforderungsstand ist nicht vom Auftraggeber freigegeben."]
    zeilen = pruefzeugnis.sichte(beispiel_bericht(gruende)).zeilen
    i = zeilen.index("Abnahmefähig: nein")
    assert zeilen[i + 1] == f"  - {gruende[0]}"


def test_sichte_ohne_projektnamen():
    daten = pruefzeugnis.bericht(beispiel_matrix(), dokumente.Projekt(), [], "9.9.9")
    assert pruefzeugnis.sichte(daten).zeilen[0] == "Prüfzeugnis · erzeugt mit nachweis 9.9.9 · Format 4"


# [utest~test_unbekannte_formatversion_endet_mit_2~1->req~PRZ-0004~5]
def test_unbekannte_formatversion_endet_mit_2(tmp_path, capsys):
    daten = beispiel_bericht()
    daten["format"] = pruefzeugnis.FORMAT + 1
    datei = schreibe_json(tmp_path / "neu.json", daten)
    assert main(["sichte", str(datei)]) == 2
    fehler = capsys.readouterr().err
    assert str(datei) in fehler and f"Formatversion {pruefzeugnis.FORMAT + 1}" in fehler
    assert f"bekannte Formatversion {pruefzeugnis.FORMAT}" in fehler


# [utest~test_kein_bericht_endet_mit_2~1->req~PRZ-0004~5]
def test_kein_bericht_endet_mit_2(tmp_path, capsys):
    ohne_titel = beispiel_bericht()
    del ohne_titel["anforderungen"][0]["titel"]
    faelle = {
        tmp_path / "fehlt.json": "Datei nicht gefunden",
        schreibe_json(tmp_path / "liste.json", [1, 2]): "kein Prüfzeugnis",
        schreibe_json(tmp_path / "anderes.json", {"name": "x"}): "„format“ ist None",
        schreibe_json(tmp_path / "titel.json", ohne_titel): "Pflichtfeld „anforderungen[].titel“ fehlt",
        schreibe_json(tmp_path / "keine-liste.json", {**beispiel_bericht(), "hinweise": "x"}): "Feld „hinweise“ ist keine Liste",
        schreibe_json(tmp_path / "wahr.json", {**beispiel_bericht(), "format": True}): "„format“ ist True",
    }
    (tmp_path / "kaputt.json").write_text("{nicht json", encoding="utf-8")
    faelle[tmp_path / "kaputt.json"] = "kein JSON"
    for datei, grund in faelle.items():
        assert main(["sichte", str(datei)]) == 2, datei.name
        fehler = capsys.readouterr().err
        assert str(datei) in fehler and grund in fehler, fehler


# ---------------------------------------------------------------- Bereich und Formatversion 2 (1.5.0)

# Ein echter Bericht der Formatversion 1, erzeugt mit nachweis 1.4.0 (Bestandteil des Beispielprojekts).
BERICHT_1_4_0 = WURZEL / "beispiel" / "nachweis/nachweise" / "in-02-sensormodul-pruefzeugnis.json"


# [utest~test_bereich_im_bericht~1->req~PRZ-0001~5]
def test_bereich_im_bericht():
    m = matrix.Matrix(
        SAUBER,
        [
            matrix.Zeile("req~SEC-0001", "1", "Anmeldung", ("Test",), (), matrix.NICHT_GEPRUEFT, bereich="Security"),
            matrix.Zeile("req~SAF-0001", "1", "Alarm", ("Test",), (), matrix.NICHT_GEPRUEFT, bereich="Safety"),
        ],
    )
    daten = pruefzeugnis.bericht(m, PROJEKT, [], __version__)
    assert daten["format"] == 4
    assert {a["kennung"]: a["bereich"] for a in daten["anforderungen"]} == {"req~SEC-0001": "Security", "req~SAF-0001": "Safety"}
    # Ohne Legende ist der Bereich jeder Anforderung leer, das Feld aber da.
    assert {a["bereich"] for a in beispiel_bericht()["anforderungen"]} == {""}


# [utest~test_bericht_im_projekt_mit_legende~1->req~PRZ-0001~5]
def test_bericht_im_projekt_mit_legende(tmp_path):
    (tmp_path / "nachweis.toml").write_text('[kuerzel]\nFNC = "Funktion"\n', encoding="utf-8")
    m, _, dateien = abnahme_im_projekt(tmp_path, {})
    assert {z.bereich for z in m.zeilen} == {""}  # req~alarm trägt kein Kürzel
    daten = json.loads(next(d for d in dateien if d.name == "pruefzeugnis.json").read_text(encoding="utf-8"))
    assert all("bereich" in a for a in daten["anforderungen"])


# [utest~test_sichte_liest_bericht_der_formatversion_1~1->req~PRZ-0004~5]
def test_sichte_liest_bericht_der_formatversion_1(capsys):
    daten = json.loads(BERICHT_1_4_0.read_text(encoding="utf-8"))
    assert daten["format"] == 1 and all("bereich" not in a for a in daten["anforderungen"])
    assert main(["sichte", str(BERICHT_1_4_0)]) == 0
    ausgabe = capsys.readouterr().out
    assert "erzeugt mit nachweis 1.4.0 · Format 1" in ausgabe and "Prüfsumme: passt" in ausgabe
    assert "(Tag nicht im Bericht, Formatversion 1)" in ausgabe


# [utest~test_feld_der_formatversion_2_fehlt~1->req~PRZ-0004~5]
def test_feld_der_formatversion_2_fehlt(tmp_path, capsys):
    daten = beispiel_bericht()
    del daten["anforderungen"][0]["bereich"]
    datei = schreibe_json(tmp_path / "ohne-bereich.json", daten)
    assert main(["sichte", str(datei)]) == 2
    assert "Pflichtfeld „anforderungen[].bereich“ fehlt" in capsys.readouterr().err
    ohne_tags = beispiel_bericht()
    del ohne_tags["stand"]["tags"]
    assert main(["sichte", str(schreibe_json(tmp_path / "ohne-tags.json", ohne_tags))]) == 2
    assert "Pflichtfeld „stand.tags“ fehlt" in capsys.readouterr().err

    # Gegenprobe: Derselbe Bericht als Formatversion 1 kennt das Feld nicht und ist vollständig.
    alt = {**daten, "format": 1}
    alt["pruefsumme"] = pruefzeugnis.pruefsumme(alt)
    assert main(["sichte", str(schreibe_json(tmp_path / "format-1.json", alt))]) == 0


# [utest~test_tag_im_bericht_und_in_der_sichtung~1->req~PRZ-0001~5, req~PRZ-0004~5]
def test_tag_im_bericht_und_in_der_sichtung():
    mit_tag = Stand("baseline/1.0", "abc123def456", "2026-12-14T10:00:00+01:00", False, tags=("v1.0.0", "v1.0"))
    daten = pruefzeugnis.bericht(beispiel_matrix(mit_tag), PROJEKT, [], __version__)
    assert daten["stand"]["tags"] == ["v1.0.0", "v1.0"]
    assert pruefzeugnis.sichte(daten).zeilen[2] == (
        "Stand: Baseline baseline/1.0 · Commit abc123def456 (v1.0.0, v1.0) · 2026-12-14T10:00:00+01:00"
    )
    # Gegenprobe: ohne Tag eine leere Liste und „kein Tag“.
    assert beispiel_bericht()["stand"]["tags"] == []
    assert "(kein Tag)" in pruefzeugnis.sichte(beispiel_bericht()).zeilen[2]


# ---------------------------------------------------------------- Kundendokument und Formatversion 3 (1.6.0)

# Ein echter Bericht der Formatversion 2, erzeugt mit nachweis 1.5.1.
BERICHT_1_5_1 = WURZEL / "tests" / "daten" / "pruefzeugnis-format-2.json"


# [utest~test_kundendokument_im_bericht~1->req~PRZ-0001~5]
def test_kundendokument_im_bericht(tmp_path):
    (tmp_path / "nachweis.toml").write_text(
        '[kundendokument]\nname = "Lastenheft"\nliste = "lh.csv"\n', encoding="utf-8"
    )
    (tmp_path / "lh.csv").write_text("Kennung;Titel\nLH-017;Alarm über 28 °C\n", encoding="utf-8")
    m, _, dateien = abnahme_im_projekt(tmp_path, {}, SPEC.replace(
        "Verbindlichkeit: MUST\n\nDas System speichert", "Verbindlichkeit: MUST\n\nKundenkennung: LH-017\n\nDas System speichert", 1
    ))
    daten = json.loads(next(d for d in dateien if d.name == "pruefzeugnis.json").read_text(encoding="utf-8"))
    assert daten["format"] == 4
    alarm = next(a for a in daten["anforderungen"] if a["kennung"] == "req~alarm")
    assert alarm["kundenkennungen"] == ["LH-017"] and alarm["ergebnis"] == matrix.ERFUELLT
    (lh017,) = daten["kundendokument"]["kennungen"]
    assert daten["kundendokument"]["name"] == "Lastenheft"
    assert (lh017["titel"], lh017["anforderungen"], lh017["ergebnis"]) == ("Alarm über 28 °C", ["req~alarm~1"], matrix.ERFUELLT)
    # Dasselbe Ergebnis wie im PDF des Prüfzeugnisses aus demselben Lauf.
    text = " ".join(pdf_seiten(next(d for d in dateien if d.name == "pruefzeugnis.pdf")))
    assert "LH-017 Alarm über 28 °C alarm Rev. 1 erfüllt" in text


# [utest~test_ohne_kundendokument_null_und_leere_listen~1->req~PRZ-0001~5]
def test_ohne_kundendokument_null_und_leere_listen():
    daten = beispiel_bericht()
    assert daten["kundendokument"] is None
    assert all(a["kundenkennungen"] == [] for a in daten["anforderungen"])


# [utest~test_sichte_nennt_nicht_aufgegriffene_kennung~1->req~PRZ-0004~5]
def test_sichte_nennt_nicht_aufgegriffene_kennung():
    zeilen = pruefzeugnis.sichte(beispiel_bericht_mit_kunde()).zeilen
    offen = zeilen[zeilen.index("Offen:") + 1:zeilen.index("Begründete Abweichungen:")]
    assert offen[-1] == "  LH-002  Quittieren: nicht aufgegriffen (Kundendokument Lastenheft)"
    assert not any("LH-001" in z or "LH-017" in z for z in offen)  # entfällt bzw. aufgegriffen

    # Nur die Kennung offen: „Offen:“ statt „Offen: keine“.
    m = matrix.Matrix(SAUBER, [matrix.Zeile("req~a", "1", "A", ("Test",), (), matrix.ERFUELLT)])
    dokument = kundendokument.Kundendokument("Lastenheft", Path("lh.csv"), (kundendokument.Eintrag("LH-002", "Quittieren"),))
    m.kundendokument = kundendokument.abdeckung(dokument, m.zeilen)
    zeilen = pruefzeugnis.sichte(pruefzeugnis.bericht(m, PROJEKT, [], __version__)).zeilen
    assert "Offen:" in zeilen and "Offen: keine" not in zeilen


# [utest~test_sichte_liest_bericht_der_formatversion_2~1->req~PRZ-0004~5]
def test_sichte_liest_bericht_der_formatversion_2(capsys):
    daten = json.loads(BERICHT_1_5_1.read_text(encoding="utf-8"))
    assert daten["format"] == 2 and "kundendokument" not in daten
    assert all("kundenkennungen" not in a for a in daten["anforderungen"])
    assert main(["sichte", str(BERICHT_1_5_1)]) == 0
    ausgabe = capsys.readouterr().out
    assert "erzeugt mit nachweis 1.5.1 · Format 2" in ausgabe and "Prüfsumme: passt" in ausgabe
    assert "req~FNC-0001~1  Messgenauigkeit: nicht geprüft" in ausgabe


# [utest~test_feld_der_formatversion_3_fehlt~1->req~PRZ-0004~5]
def test_feld_der_formatversion_3_fehlt(tmp_path, capsys):
    ohne_kennungen = beispiel_bericht()
    del ohne_kennungen["anforderungen"][0]["kundenkennungen"]
    assert main(["sichte", str(schreibe_json(tmp_path / "a.json", ohne_kennungen))]) == 2
    assert "Pflichtfeld „anforderungen[].kundenkennungen“ fehlt" in capsys.readouterr().err
    ohne_dokument = beispiel_bericht()
    del ohne_dokument["kundendokument"]
    assert main(["sichte", str(schreibe_json(tmp_path / "b.json", ohne_dokument))]) == 2
    assert "Pflichtfeld „kundendokument“ fehlt" in capsys.readouterr().err
    ohne_ergebnis = beispiel_bericht_mit_kunde()
    del ohne_ergebnis["kundendokument"]["kennungen"][1]["ergebnis"]
    assert main(["sichte", str(schreibe_json(tmp_path / "c.json", ohne_ergebnis))]) == 2
    assert "Pflichtfeld „kundendokument.kennungen[].ergebnis“ fehlt" in capsys.readouterr().err

    # Gegenprobe: Derselbe Bericht als Formatversion 2 kennt die Felder nicht und ist vollständig.
    alt = {**ohne_dokument, "format": 2}
    alt["pruefsumme"] = pruefzeugnis.pruefsumme(alt)
    assert main(["sichte", str(schreibe_json(tmp_path / "format-2.json", alt))]) == 0


# ---------------------------------------------------------------- Ganze Ergebnisse statt Stichproben (#24)


def bericht_mit_interner_oberanforderung(interne: bool) -> dict:
    """Eine interne Oberanforderung mit einem nicht internen Teil (ein Befund der Prüfung) und eine Kennung ohne Titel."""
    beleg = matrix.Beleg("eigene", "x.toml", matrix.B_UNUMSETZBAR, "v1", "2026-12-04", "M. Muster", "zu teuer")
    m = matrix.Matrix(
        SAUBER,
        [
            matrix.Zeile("req~t", "2", "Teil", (), (beleg,), matrix.BEGRUENDET, stufe="SHOULD", bereich="Funktion",
                         teil_von="req~o~1", kundenkennungen=("K-1",)),
            matrix.Zeile("req~o", "1", "Ober", (), (), matrix.NICHT_GEPRUEFT, intern=True),
        ],
        hinweise=["Hinweis"],
    )
    dokument = kundendokument.Kundendokument("Lastenheft", Path("lh.csv"), (
        kundendokument.Eintrag("K-1", "Farben", zeile=2), kundendokument.Eintrag("K-2", "", zeile=3),
    ))
    m.kundendokument = kundendokument.abdeckung(dokument, m.zeilen)
    return pruefzeugnis.bericht(m, PROJEKT, [], "9.9", interne=interne)


# [utest~test_bericht_im_ganzen~1->req~PRZ-0001~5, req~PRZ-0002~1, req~PRZ-0010~1, req~PRZ-0011~1, req~KUN-0006~1]
def test_bericht_im_ganzen():
    ohne_wortlaut = {"aussage": "", "nachweisarten": [], "szenarien": []}
    beleg = {
        "art": "eigene", "name": "x.toml", "ergebnis": "nicht umsetzbar", "version": "v1", "datum": "2026-12-04",
        "pruefer": "M. Muster", "begruendung": "zu teuer",
    }
    ober = {
        "kennung": "req~o", "revision": 1, "titel": "Ober", "bereich": "", "kundenkennungen": [], "teil_von": None,
        "stufe": "MUST", "intern": True, **ohne_wortlaut, "ergebnis": "nicht geprüft", "belege": [],
    }
    teil = {
        "kennung": "req~t", "revision": 2, "titel": "Teil", "bereich": "Funktion", "kundenkennungen": ["K-1"],
        "teil_von": "req~o~1", "stufe": "SHOULD", "intern": False, **ohne_wortlaut, "ergebnis": "begründet nicht umgesetzt",
        "belege": [beleg],
    }
    zahlen = {"erfuellt": 0, "nicht_erfuellt": 0, "begruendet": 1, "optional": 0}
    erwartet = {
        "format": 4,
        "erzeugt_mit": "nachweis 9.9",
        "projekt": {"name": "Temperaturlogger", "auftraggeber": "Muster GmbH", "auftragnehmer": ""},
        "stand": {
            "baseline": "baseline/1.0", "commit": "abc123def456", "tags": [], "zeitpunkt": "2026-12-14T10:00:00+01:00",
            "entwurf": False, "vorbehalte": [],
        },
        "auszug": False,
        "zusammenfassung": {"anzahl": 2, "nicht_geprueft": 1, **zahlen},
        "anforderungen": [ober, teil],
        "hinweise": ["Hinweis"],
        "kundendokument": {"name": "Lastenheft", "kennungen": [
            {"kennung": "K-1", "titel": "Farben", "entfaellt": "", "anforderungen": ["req~t~2"],
             "ergebnis": "begründet nicht umgesetzt"},
            {"kennung": "K-2", "titel": "", "entfaellt": "", "anforderungen": [], "ergebnis": "nicht aufgegriffen"},
        ]},
    }
    assert bericht_mit_interner_oberanforderung(True) == {**erwartet, "pruefsumme": pruefzeugnis.pruefsumme(erwartet)}
    # Der Auszug nennt die interne Oberanforderung nirgends, auch nicht am Teil.
    erwartet |= {
        "auszug": True, "zusammenfassung": {"anzahl": 1, "nicht_geprueft": 0, **zahlen}, "anforderungen": [{**teil, "teil_von": None}],
    }
    assert bericht_mit_interner_oberanforderung(False) == {**erwartet, "pruefsumme": pruefzeugnis.pruefsumme(erwartet)}


# [utest~test_sichtung_im_ganzen~1->req~PRZ-0004~5, req~PRZ-0003~1, req~KUN-0004~1]
def test_sichtung_im_ganzen():
    daten = bericht_mit_interner_oberanforderung(True)
    daten["stand"]["entwurf"] = True  # auch ohne Vorbehalt nicht abnahmefähig; die Prüfsumme passt damit nicht mehr
    alt, neu = daten["pruefsumme"], pruefzeugnis.pruefsumme(daten)
    assert pruefzeugnis.sichte(daten) == pruefzeugnis.Sichtung([
        "Prüfzeugnis Temperaturlogger · erzeugt mit nachweis 9.9 · Format 4",
        f"Prüfsumme: passt NICHT – im Bericht {alt}, berechnet {neu}",
        "Stand: Baseline baseline/1.0 · Commit abc123def456 (kein Tag) · 2026-12-14T10:00:00+01:00",
        "Abnahmefähig: nein",
        "Ergebnis: 0 erfüllt, 0 nicht erfüllt, 1 nicht geprüft, 1 begründet nicht umgesetzt, 0 optional (von 2)",
        "Offen:",
        "  req~o~1  Ober: nicht geprüft (intern)",
        "  K-2  (ohne Titel): nicht aufgegriffen (Kundendokument Lastenheft)",
        "Begründete Abweichungen:",
        "  req~t~2  zu teuer (eigene, M. Muster, 2026-12-04)",
        "Hinweise:",
        "  - Hinweis",
    ], False)


# [utest~test_unbrauchbarer_bericht_im_wortlaut~1->req~PRZ-0004~5]
def test_unbrauchbarer_bericht_im_wortlaut(tmp_path):
    datei = tmp_path / "tief" / "im" / "ordner" / "p.json"

    def meldung(**angaben) -> str:
        pruefzeugnis.schreibe({**bericht_mit_interner_oberanforderung(True), **angaben}, datei)
        with pytest.raises(pruefzeugnis.PruefzeugnisFehler) as fehler:
            pruefzeugnis.lies(datei)
        return str(fehler.value).removeprefix(f"{datei}: ")

    assert meldung(format=5) == (
        "Formatversion 5 ist neuer als die bekannte Formatversion 4 – eine neuere Version von nachweis verwenden"
    )
    assert meldung(format="2") == "kein Prüfzeugnis im Format 1 oder 2 oder 3 oder 4 – „format“ ist '2'"
    unvollstaendig = "kein vollständiges Prüfzeugnis – "
    assert meldung(kundendokument=[]) == unvollstaendig + "Feld „kundendokument“ ist weder null noch ein Objekt"
    anforderungen = bericht_mit_interner_oberanforderung(True)["anforderungen"]
    del anforderungen[1]["belege"][0]["datum"]
    text = unvollstaendig + "Pflichtfeld „anforderungen[].belege[].datum“ fehlt"
    assert [meldung(anforderungen=x) for x in (anforderungen, anforderungen[::-1])] == [text] * 2
    datei.write_bytes(b"\xff")
    with pytest.raises(pruefzeugnis.PruefzeugnisFehler) as fehler:
        pruefzeugnis.lies(datei)
    assert str(fehler.value) == f"{datei}: nicht lesbar ('utf-8' codec can't decode byte 0xff in position 0: invalid start byte)"


def test_reihenfolge_der_felder():
    assert pruefzeugnis._danach(("a", "b", "c"), "b", "x", "y") == ("a", "b", "x", "y", "c")
