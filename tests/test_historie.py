"""Historie je Anforderung (ab 1.11.0): Stände der ersten Elternkette, Änderung je Kennung, wer und wann, warum,
Freigaben, umgestellte Kennungen, Befehl, PDF und CSV."""

import csv
import datetime as dt
import re
import subprocess
from pathlib import Path

import pytest

from hilfen import GitRepo, anforderung_md, anforderung_neu, pdf_seiten, pdf_text, spec_md
from nachweis import ausgabe, dokumente, fassungen, historie, kennungen, satz, stand, unterschiede
from nachweis.__main__ import main
from test_aenderungen import freigegeben
from test_aenderungsgrund import absaetze

SPEC = "openspec/specs/logger/spec.md"
ALARM = "Wenn die Temperatur 28 °C überschreitet, löst das Gerät einen Alarm aus."
WARMER = ALARM.replace("28 °C", "30 °C")
MAIL = "@example.invalid"


class Projekt(GitRepo):
    """Ein Repository, in dem jeder Commit einen Autor und ein Datum hat."""

    def __init__(self, wurzel: Path, monkeypatch) -> None:
        self.monkeypatch = monkeypatch
        self.als("A. Autor", "2026-12-01")
        super().__init__(wurzel)
        self.schreibe(".gitignore", "ausgabe/\n")

    def als(self, name: str, tag: str) -> "Projekt":
        for rolle in ("AUTHOR", "COMMITTER"):
            self.monkeypatch.setenv(f"GIT_{rolle}_NAME", name)
            self.monkeypatch.setenv(f"GIT_{rolle}_EMAIL", name.replace(" ", "").lower() + MAIL)
            self.monkeypatch.setenv(f"GIT_{rolle}_DATE", f"{tag}T10:00:00+01:00")
        return self

    def stand(self, *bloecke: str, nachricht: str = "Stand", pfad: str = SPEC) -> str:
        """Schreibt die Spezifikation und checkt sie ein."""
        self.schreibe(pfad, spec_md(*bloecke))
        return self.commit(nachricht)

    def merge(self, zweig: str, nachricht: str) -> str:
        self.git("switch", "-q", "main")
        self.git("merge", "-q", "--no-ff", "-m", nachricht, zweig)
        return self.git("rev-parse", "HEAD").strip()

    def vorschlag(self, name: str, delta: str, warum: str = "Die Sonne scheint darauf.\n\nMehr dazu.", faehigkeit: str = "logger") -> None:
        ordner = f"openspec/changes/archive/{name}"
        self.schreibe(f"{ordner}/proposal.md", f"# Proposal\n\n## Why\n\n{warum}\n\n## What Changes\n\n- anderes\n")
        self.schreibe(f"{ordner}/specs/{faehigkeit}/spec.md", delta)


@pytest.fixture
def projekt(tmp_path, monkeypatch) -> Projekt:
    return Projekt(tmp_path / "projekt", monkeypatch)


def saf(revision: int = 1, aussage: str = ALARM, nummer: int = 1, titel: str = "Alarm", **felder) -> str:
    return anforderung_neu(f"req~SAF-{nummer:04d}~{revision}", titel, aussage=aussage, **felder)


def lies(repo: GitRepo, bis: str = "HEAD", umstellungen: tuple[str, ...] = ()) -> historie.Historie:
    einstellung = historie.Einstellung(umstellungen)
    return historie.erstelle(repo.wurzel, stand.git_lauf(repo.wurzel), einstellung, repo.wurzel / "freigaben", bis)


def verlauf(h: historie.Historie, kennung: str = "SAF-0001") -> historie.Verlauf:
    return next(v for v in h.verlaeufe if v.kennung == f"req~{kennung}")


def eintraege(repo: GitRepo, kennung: str = "SAF-0001", **angaben) -> list[historie.Eintrag]:
    return verlauf(lies(repo, **angaben), kennung).eintraege


def arten(repo: GitRepo, kennung: str = "SAF-0001", **angaben) -> list[str]:
    return [e.art for e in eintraege(repo, kennung, **angaben)]


def befehl(repo: GitRepo, *argumente: str) -> int:
    return main(["historie", *argumente, "--wurzel", str(repo.wurzel)])


def csv_zeilen(repo: GitRepo) -> list[dict[str, str]]:
    with (repo.wurzel / "ausgabe/aenderungsprotokoll.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=";"))


# ---------------------------------------------------------------- Stände


# [utest~test_uebernommener_zweig_ist_ein_eintrag~1->req~HIS-0001~1]
def test_uebernommener_zweig_ist_ein_eintrag(projekt):
    projekt.stand(saf())
    projekt.git("switch", "-q", "-c", "alarm")
    projekt.stand(saf(aussage=ALARM.replace("28", "29")))
    projekt.schreibe("src/a.py", "x = 1\n")
    projekt.commit()
    projekt.stand(saf(2, WARMER))
    merge = projekt.merge("alarm", "Merge branch 'alarm'")
    neu, geaendert = eintraege(projekt)
    assert (geaendert.uebernahme.commit, geaendert.art_text) == (merge, "Revision 1 → 2")
    assert neu.art == historie.NEU


# [utest~test_direkter_commit_ist_ein_stand~1->req~HIS-0001~1]
def test_direkter_commit_ist_ein_stand(projekt):
    commits = [projekt.stand(saf()), projekt.stand(saf(2, WARMER)), projekt.stand(saf(3))]
    assert [e.uebernahme.commit for e in eintraege(projekt)] == commits


# [utest~test_stand_ohne_spezifikation~1->req~HIS-0001~1]
def test_stand_ohne_spezifikation(projekt):
    projekt.stand(saf())
    projekt.schreibe("src/a.py", "x = 1\n")
    projekt.schreibe("tests/test_a.py", "x = 1\n")
    projekt.commit()
    assert arten(projekt) == [historie.NEU]


# [utest~test_umgezogene_spezifikationen~1->req~HIS-0001~1]
def test_umgezogene_spezifikationen(projekt):
    projekt.stand(saf())
    projekt.schreibe("nachweis.toml", '[trace]\nspezifikationen = "anforderungen/gueltig"\n')
    (projekt.wurzel / SPEC).unlink()
    projekt.stand(saf(), pfad="anforderungen/gueltig/logger/spec.md")
    projekt.stand(saf(2, WARMER), pfad="anforderungen/gueltig/logger/spec.md")
    assert arten(projekt) == [historie.NEU, historie.REVISION]
    # Das Archiv zieht mit um; dadurch ist kein Vorschlag ein zweites Mal archiviert.
    delta = "## MODIFIED Requirements\n\n" + saf(3)
    projekt.vorschlag("2027-01-10-alarm", delta)
    projekt.schreibe("anforderungen/changes/archive/2027-01-11-drei/specs/logger/spec.md", delta)
    projekt.stand(saf(3), pfad="anforderungen/gueltig/logger/spec.md")
    assert [v.name for v in eintraege(projekt)[-1].vorschlaege] == ["drei"]
    projekt.schreibe("nachweis.toml", '[trace]\nspezifikationen = "neu/gueltig"\n')
    projekt.schreibe("neu/changes/archive/2027-01-11-drei/specs/logger/spec.md", delta)
    (projekt.wurzel / "anforderungen/gueltig/logger/spec.md").unlink()
    projekt.stand(saf(4), pfad="neu/gueltig/logger/spec.md")
    assert eintraege(projekt)[-1].art_text == "Revision 3 → 4" and eintraege(projekt)[-1].vorschlaege == ()
    # Was im alten Ordner liegen bleibt, gilt nicht mehr.
    projekt.stand(saf(nummer=9))
    assert [v.kennung for v in lies(projekt).verlaeufe] == ["req~SAF-0001"]


# [utest~test_einstellungen_des_nutzers_aendern_nichts~1->req~HIS-0001~1]
def test_einstellungen_des_nutzers_aendern_nichts(projekt):
    projekt.stand(saf())
    projekt.stand(saf(2, WARMER))
    davor = [(e.art, e.uebernahme) for e in eintraege(projekt)]
    for name, wert in (("log.showroot", "false"), ("log.showSignature", "true"), ("color.ui", "always"), ("diff.renames", "copies"),
                       ("log.diffMerges", "off"), ("format.pretty", "oneline"), ("core.abbrev", "7"), ("diff.relative", "true")):
        projekt.git("config", name, wert)
        assert [(e.art, e.uebernahme) for e in eintraege(projekt)] == davor, name
        projekt.git("config", "--unset", name)


# [utest~test_projekt_im_unterordner~1->req~HIS-0001~1]
def test_projekt_im_unterordner(projekt, capsys):
    """Gelesen wird ab der Wurzel des Repositorys; ein Hinweis verhindert, dass jemand das falsche Projekt vor sich hat."""
    projekt.schreibe("teil/openspec/specs/logger/spec.md", spec_md(saf(nummer=7)))
    projekt.stand(saf())
    assert lies(projekt).hinweise == ()
    assert main(["historie", "--wurzel", str(projekt.wurzel / "teil")]) == 0
    konsole = capsys.readouterr().out
    pdf = pdf_text(projekt.wurzel / "teil/ausgabe/aenderungsprotokoll.pdf")
    assert "SAF-0001" in konsole and "SAF-0007" not in konsole
    assert all("Hinweis: Das Projekt liegt im Unterordner teil/ des Repositorys." in text for text in (konsole, pdf))


# [utest~test_bis_zu_einem_stand~1->req~HIS-0001~1]
def test_bis_zu_einem_stand(projekt):
    projekt.stand(saf())
    freigegeben(projekt)
    projekt.als("A. Autor", "2027-01-10").stand(saf(2, WARMER))
    freigegeben(projekt, "baseline/1.1")
    h = lies(projekt, bis="baseline/1.0")
    assert [getattr(e, "baseline", e.titel) for e in verlauf(h).ereignisse] == ["Alarm", "baseline/1.0"]
    assert h.zweig == "baseline/1.0" and not h.stand.entwurf  # das Arbeitsverzeichnis spielt keine Rolle
    assert h.stand.commit == projekt.git("rev-parse", "--short=12", "baseline/1.0^{commit}").strip()
    assert lies(projekt).zweig == "main" and lies(projekt).stand.entwurf


# [utest~test_zahl_der_git_aufrufe_unabhaengig_von_den_staenden~1->req~HIS-0001~1]
def test_zahl_der_git_aufrufe_unabhaengig_von_den_staenden(projekt, monkeypatch):
    aufrufe = []
    ausfuehren = subprocess.run

    def zaehle(args, **angaben):
        aufrufe.append(args)
        return ausfuehren(args, **angaben)

    zahlen = []
    for revision in range(1, 9):
        projekt.schreibe("nachweis.toml", f'[matrix]\ntitel = "Matrix {revision}"\n')
        projekt.stand(saf(revision))
        if revision in (2, 8):
            with monkeypatch.context() as m:
                m.setattr(stand.subprocess, "run", zaehle)
                assert len(eintraege(projekt)) == revision
            zahlen.append(len(aufrufe))
            aufrufe.clear()
    assert zahlen[0] == zahlen[1] <= 20


# ---------------------------------------------------------------- Änderung je Kennung


# [utest~test_revision_gestiegen~1->req~HIS-0002~1]
def test_revision_gestiegen(projekt):
    projekt.stand(saf())
    projekt.stand(saf(2, WARMER))
    e = eintraege(projekt)[-1]
    assert e.art_text == "Revision 1 → 2" and e.felder == [] and e.hinweise == []
    [(name, text)] = e.unterschied
    assert name == "Aussage"
    assert f"{satz.ENTFERNT[0]}28 °C{satz.ENTFERNT[1]}{satz.NEU[0]}30 °C{satz.NEU[1]}" in text


# [utest~test_andere_datei_ist_keine_aenderung~1->req~HIS-0002~1]
def test_andere_datei_ist_keine_aenderung(projekt):
    projekt.stand(saf(), saf(nummer=2))
    projekt.schreibe("openspec/specs/anderes/spec.md", spec_md(saf()))
    projekt.stand(saf(nummer=2))
    assert arten(projekt) == [historie.NEU]
    projekt.stand(saf(nummer=3), saf(nummer=2))  # andere Reihenfolge in der Datei
    assert arten(projekt, "SAF-0002") == [historie.NEU]


# [utest~test_feldzeile_geaendert~1->req~HIS-0002~1]
def test_feldzeile_geaendert(projekt):
    projekt.stand(saf(kundenkennung="LH-017"))
    projekt.stand(saf(kundenkennung="LH-017, LH-018"))
    e = eintraege(projekt)[-1]
    assert e.art_text == "Feldzeile geändert" and e.unterschied == []
    assert e.felder == [("Kundenkennung", "LH-017", "LH-017, LH-018")]


# [utest~test_nur_leerraum~1->req~HIS-0002~1]
def test_nur_leerraum(projekt):
    projekt.stand(saf())
    projekt.stand(saf(aussage=ALARM.replace(" löst", "\n  löst")))
    assert arten(projekt) == [historie.NEU]


# [utest~test_wieder_aufgenommen~1->req~HIS-0002~1]
def test_wieder_aufgenommen(projekt):
    projekt.stand(saf(), saf(nummer=2))
    projekt.stand(saf())
    projekt.stand(saf(), saf(2, WARMER, nummer=2))
    projekt.stand(saf())
    h = lies(projekt)
    v = verlauf(h, "SAF-0002")
    assert [e.art for e in v.eintraege] == [historie.NEU, historie.ENTFALLEN, historie.WIEDER, historie.ENTFALLEN]
    assert v.zustand == "entfallen" and v.letzte.kennungen == ("req~SAF-0002~2",)
    assert v.eintraege[2].art_text == "wieder aufgenommen, Revision 2" and len(v.eintraege[2].unterschied) == 1
    assert len(verlauf(h).eintraege) == 1


# [utest~test_alte_schreibweise_bekommt_verbindlichkeit~1->req~HIS-0002~1]
def test_alte_schreibweise_bekommt_verbindlichkeit(projekt):
    alt = anforderung_md("req~SAF-0001~1", "Alarm", ALARM)
    projekt.stand(alt)
    projekt.stand(alt.replace("### Requirement: Alarm\n", "### Requirement: Alarm\nVerbindlichkeit: MUST\n\n"))
    e = eintraege(projekt)[-1]
    assert (e.art_text, e.felder) == ("Feldzeile geändert", [("Verbindlichkeit", "–", "MUST")])


# [utest~test_umstellung_eines_verbots~1->req~KET-0013~1]
def test_umstellung_eines_verbots(projekt, capsys):
    projekt.stand(saf(aussage="Das Gerät überträgt Messdaten an Dritte.", stufe="MUST NOT"))
    projekt.stand(saf(aussage="Das Gerät überträgt keine Messdaten an Dritte.", stufe="MUST"))
    e = eintraege(projekt)[-1]
    assert (e.art, e.felder) == (historie.TEXT, [("Verbindlichkeit", "MUST NOT", "MUST")])
    assert main(["historie", "SAF-0001", "--wurzel", str(projekt.wurzel)]) == 0
    assert "Verbindlichkeit: MUST NOT → MUST" in capsys.readouterr().out
    assert "Verbindlichkeit: MUST NOT -> MUST" in pdf_text(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")


# [utest~test_staerkste_art_gewinnt~1->req~HIS-0002~1]
@pytest.mark.parametrize("neu, art, hinweis", [
    (saf(2, WARMER, stufe="SHOULD"), historie.REVISION, ""),
    (saf(aussage=WARMER, stufe="SHOULD"), historie.TEXT, ""),
    (saf(titel="Warnung", stufe="SHOULD"), historie.TEXT, ""),
    (saf(stufe="SHOULD"), historie.FELDZEILE, ""),
    (saf(2), historie.REVISION, historie.NUR_REVISION),
    (saf(2, stufe="SHOULD"), historie.REVISION, ""),
    (saf(aussage=ALARM.replace("28 °C", "**28 °C**")), historie.TEXT, historie.NUR_AUSZEICHNUNG),
])
def test_staerkste_art_gewinnt(projekt, neu, art, hinweis):
    projekt.stand(saf())
    projekt.stand(neu)
    e = eintraege(projekt)[-1]
    assert e.art == art and e.hinweise == ([hinweis] if hinweis else [])
    assert e.felder == ([("Verbindlichkeit", "MUST", "SHOULD")] if "SHOULD" in neu else [])


# [utest~test_jede_feldzeile_wird_verglichen~1->req~HIS-0002~1]
def test_jede_feldzeile_wird_verglichen():
    """Eine neue Feldzeile in ``kennungen`` fällt hier auf, bis die Historie sie kennt."""
    muster = {re.match(r"\^([^:]+):", f.pattern).group(1) for f in kennungen.FELDER}
    a = kennungen.Anforderung(Path(SPEC), 1, "T", ("req~a~1",), True, "Änderungsgrund: Sonne\n\nTeil von: `req~b~1`\n")
    felder = historie.feldzeilen(a)
    assert set(felder) == muster - {"Covers"}
    assert (felder["Änderungsgrund"], felder["Teil von"], felder["Needs"]) == ("Sonne", "req~b~1", "")


# [utest~test_kennung_in_einem_stand_mehrfach~1->req~HIS-0002~1]
def test_kennung_in_einem_stand_mehrfach(projekt):
    projekt.stand(saf())
    projekt.stand(saf(2, WARMER), saf(3))
    e = eintraege(projekt)[-1]
    assert e.art_text == "Revision 1 → 2" and e.hinweise == [historie.MEHRFACH]
    projekt.stand(saf(2, WARMER), anforderung_md("req~SAF-0007~1", "Zwei").replace("Needs:", "`req~SAF-0008~1`\n\nNeeds:"))
    assert [v.kennung for v in lies(projekt).verlaeufe] == ["req~SAF-0001"]  # zwei Kennungen: Das meldet die Prüfung


# [utest~test_unterschied_in_einem_text~1->req~HIS-0002~1]
@pytest.mark.parametrize("alt, neu, erwartet", [
    ("bei 28 °C an", "bei 30 °C an", "bei -28 °C-+30 °C+ an"),
    ("bei 5 % an", "bei 7 % an", "bei -5 %-+7 %+ an"),
    ("a x b", "a b", "a -x- b"),
    ("a, b c d", "a b c d", "a-,- b c d"),
    ("a b", "a b, neu", "a b+, neu+"),
    ("a b c", "a b c", "a b c"),
    ("ganz anders war das", "neu ist hier alles", "-ganz anders war das-+neu ist hier alles+"),
    ("eins zwei\ndrei", "eins zwei\nvier drei", "eins zwei\n+vier+ drei"),
    ("", "ganz neu", "+ganz neu+"),
    ("a  b", "a b", "a b"),
])
def test_unterschied_in_einem_text(alt, neu, erwartet):
    zeichen = {unterschiede.GLEICH: "", unterschiede.ENTFERNT: "-", unterschiede.NEU: "+"}
    assert "".join(f"{zeichen[a]}{t}{zeichen[a]}" for t, a in unterschiede.in_einem(alt, neu)) == erwartet


# [utest~test_unterschied_nennt_nur_geaenderte_teile~1->req~HIS-0002~1]
def test_unterschied_nennt_nur_geaenderte_teile():
    def fassung(*szenarien: str, titel: str = "Alarm") -> fassungen.Fassung:
        text = anforderung_neu("req~a~1", titel, aussage=ALARM)
        text = text[:text.index("#### Scenario")] + "\n".join(f"#### Scenario: {s}" for s in szenarien)
        return fassungen.fassung(kennungen.lies_anforderungen(text, Path(SPEC))[0])

    alt = fassung("Warm\n- **WHEN** 28 Grad\n- **THEN** Alarm\n", "Kalt\n- **WHEN** null Grad\n", "Gleich\n- **THEN** ruhig\n")
    neu = fassung("Warm\n- **WHEN** 30 Grad\n- **THEN** Alarm\n", "Heiß\n- **WHEN** sechzig Grad\n", "Gleich\n- **THEN** ruhig\n",
                  titel="Alarm laut")
    teile = dict(fassungen.unterschied(alt, neu))
    assert list(teile) == ["Titel", "Szenario „Warm“", "Szenario „Heiß“ (neu)", "Szenario „Kalt“ (entfallen)"]
    assert teile["Szenario „Heiß“ (neu)"] == f"{satz.NEU[0]}WHEN sechzig Grad{satz.NEU[1]}"
    assert teile["Szenario „Kalt“ (entfallen)"] == f"{satz.ENTFERNT[0]}WHEN null Grad{satz.ENTFERNT[1]}"
    assert teile["Szenario „Warm“"].splitlines()[1] == "THEN Alarm"


# ---------------------------------------------------------------- Wer und wann


# [utest~test_merge_eines_pull_requests~1->req~HIS-0003~1]
def test_merge_eines_pull_requests(projekt):
    projekt.stand(saf())
    projekt.git("switch", "-q", "-c", "zweig")
    projekt.als("A. Autor", "2027-01-08").stand(saf(aussage=ALARM.replace("28", "29")))
    projekt.als("B. Autor", "2027-01-09").stand(saf(2, WARMER))
    projekt.schreibe("src/a.py", "x = 1\n")
    projekt.als("C. Coder", "2027-01-09").commit()  # hat nur Code geschrieben
    projekt.als("M. Merger", "2027-01-10")
    merge = projekt.merge("zweig", "Merge pull request #7 from org/zweig/alarm\n\nAlarm schärfer")
    u = eintraege(projekt)[-1].uebernahme
    assert (u.commit, u.autoren, u.uebernommen) == (merge, ("A. Autor", "B. Autor"), "M. Merger")
    assert (u.pr, u.zweig, u.datum) == ("7", "zweig/alarm", "2027-01-10T10:00:00+01:00")


# [utest~test_hauptzweig_im_arbeitszweig_macht_keinen_autor~1->req~HIS-0003~1]
def test_hauptzweig_im_arbeitszweig_macht_keinen_autor(projekt):
    """Wer den Hauptzweig in seinen Zweig holt, schreibt nicht mit; dessen Commits gehören schon zu früheren Ständen."""
    projekt.stand(saf())
    projekt.git("switch", "-q", "-c", "zweig")
    projekt.als("B. Autor", "2027-01-09").stand(saf(2, WARMER))
    projekt.git("switch", "-q", "main")
    projekt.schreibe("openspec/specs/anderes/spec.md", spec_md(saf(nummer=2)))
    projekt.als("D. Direkt", "2027-01-09").commit()
    projekt.git("switch", "-q", "zweig")
    projekt.als("E. Eilig", "2027-01-10").git("merge", "-q", "--no-ff", "-m", "Merge branch 'main'", "main")
    projekt.als("M. Merger", "2027-01-11").merge("zweig", "Merge branch 'zweig'")
    assert eintraege(projekt)[-1].uebernahme.autoren == ("B. Autor",)


# [utest~test_merge_mit_eigener_aenderung~1->req~HIS-0003~1]
def test_merge_mit_eigener_aenderung(projekt):
    """Steckt die Änderung erst im Merge-Commit, hat sie geschrieben, wer ihn angelegt hat."""
    projekt.stand(saf())
    projekt.git("switch", "-q", "-c", "zweig")
    projekt.schreibe("src/a.py", "x = 1\n")
    projekt.commit()
    projekt.git("switch", "-q", "main")
    projekt.als("M. Merger", "2027-01-11").git("merge", "-q", "--no-ff", "--no-commit", "zweig")
    projekt.stand(saf(2, WARMER), nachricht="Merge branch 'zweig'")
    u = eintraege(projekt)[-1].uebernahme
    assert (u.autoren, u.uebernommen) == (("M. Merger",), "M. Merger")


# [utest~test_zusammengefasster_pull_request~1->req~HIS-0003~1]
@pytest.mark.parametrize("nachricht, nummer", [
    ("Alarm schärfer (#12)\n\nText", "12"), ('Revert "Alarm schärfer (#12)" (#13)', "13"), ("Alarm (#12) schärfer", ""),
])
def test_zusammengefasster_pull_request(projekt, nachricht, nummer):
    projekt.als("A. Autor", "2027-01-10").stand(saf(), nachricht=nachricht)
    u = eintraege(projekt)[-1].uebernahme
    assert (u.pr, u.zweig, u.autoren, u.uebernommen) == (nummer, "", ("A. Autor",), "")


# [utest~test_datum_der_uebernahme~1->req~HIS-0003~1]
def test_datum_der_uebernahme(projekt, monkeypatch):
    """Ein umgesetzter Commit behält das Datum, an dem er geschrieben wurde; angekommen ist er später."""
    projekt.als("A. Autor", "2027-01-20")
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2027-01-05T10:00:00+01:00")
    projekt.stand(saf())
    assert eintraege(projekt)[-1].uebernahme.datum == "2027-01-20T10:00:00+01:00"


# [utest~test_mitautor~1->req~HIS-0003~1]
def test_mitautor(projekt):
    projekt.stand(saf(), nachricht=(
        "Alarm\n\nCo-Authored-By: K. Assistent <k@example.com>\nCo-authored-by: A. Autor <a@example.com>\n\nSigned-off-by: X <x@example.com>"
    ))
    assert eintraege(projekt)[-1].uebernahme.autoren == ("A. Autor", "K. Assistent")


# [utest~test_keine_mailadresse_in_einer_ausgabe~1->req~HIS-0003~1]
def test_keine_mailadresse_in_einer_ausgabe(projekt, capsys):
    projekt.als("max@example.com", "2027-01-08")
    projekt.stand(saf(), nachricht="Alarm\n\nCo-Authored-By: K. Assistent <k@example.com>\nCo-Authored-By: eva@example.com")
    freigegeben(projekt)
    assert befehl(projekt) == 0
    konsole = capsys.readouterr().out
    csv_text = (projekt.wurzel / "ausgabe/aenderungsprotokoll.csv").read_text(encoding="utf-8-sig")
    for text in (konsole, csv_text, pdf_text(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")):
        assert "max, K. Assistent, eva" in text and "example.com" not in text and MAIL not in text


# ---------------------------------------------------------------- Warum


# [utest~test_vorschlag_nennt_die_anforderung~1->req~HIS-0004~1]
def test_vorschlag_nennt_die_anforderung(projekt, capsys):
    projekt.stand(saf())
    projekt.vorschlag("2027-01-10-alarm-schaerfer", "## MODIFIED Requirements\n\n" + saf(2, WARMER),
                      "Das Gerät hängt\njetzt in der **Sonne**.\n\nZweiter Absatz.")
    projekt.als("A. Autor", "2027-01-12").stand(saf(2, WARMER))
    [v] = eintraege(projekt)[-1].vorschlaege
    assert (v.name, v.datum, v.warum) == ("alarm-schaerfer", "2027-01-10", "Das Gerät hängt jetzt in der Sonne.")
    assert befehl(projekt) == 0
    for text in (capsys.readouterr().out, pdf_text(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")):
        assert "alarm-schaerfer (10.01.2027)" in text and "Das Gerät hängt jetzt in der Sonne." in text
        assert "Zweiter Absatz" not in text
    assert [z["Änderungsvorschlag"] for z in csv_zeilen(projekt)] == [historie.OHNE_VORSCHLAG, "2027-01-10-alarm-schaerfer"]


# [utest~test_zwei_vorschlaege_in_einem_stand~1->req~HIS-0004~1]
def test_zwei_vorschlaege_in_einem_stand(projekt):
    projekt.stand(saf(), saf(nummer=2))
    projekt.vorschlag("2027-01-10-eins", "## MODIFIED Requirements\n\n" + saf(2, WARMER))
    projekt.vorschlag("2027-01-11-zwei", "## MODIFIED Requirements\n\n" + saf(2, WARMER, nummer=2))
    projekt.stand(saf(2, WARMER), saf(2, WARMER, nummer=2))
    assert [v.name for v in eintraege(projekt)[-1].vorschlaege] == ["eins"]
    assert [v.name for v in eintraege(projekt, "SAF-0002")[-1].vorschlaege] == ["zwei"]


# [utest~test_entfernt_ohne_kennung~1->req~HIS-0004~1]
@pytest.mark.parametrize("delta", [
    "## REMOVED Requirements\n\n### Requirement: Alarm quittieren\n**Reason**: ersetzt durch `req~SAF-0005~1`\n",
    "## REMOVED Requirements\n\n- `### Requirement: Alarm quittieren`\n",
])
def test_entfernt_ohne_kennung(projekt, delta):
    projekt.stand(saf(), saf(nummer=2, titel="Alarm quittieren"))
    projekt.schreibe("openspec/specs/anderes/spec.md", spec_md(saf(nummer=3, titel="Alarm quittieren")))
    projekt.commit()
    projekt.vorschlag("2027-01-10-ohne-quittung", delta)
    projekt.schreibe("openspec/specs/anderes/spec.md", spec_md(saf(2, nummer=3, titel="Alarm quittieren")))
    projekt.stand(saf())
    e = eintraege(projekt, "SAF-0002")[-1]
    assert e.art == historie.ENTFALLEN and [v.name for v in e.vorschlaege] == ["ohne-quittung"]
    # Gleicher Titel in einer anderen Fähigkeit: Der Vorschlag meint sie nicht.
    assert eintraege(projekt, "SAF-0003")[-1].vorschlaege == ()


# [utest~test_umbenannt_ohne_kennung~1->req~HIS-0004~1]
def test_umbenannt_ohne_kennung(projekt):
    projekt.stand(saf())
    projekt.vorschlag("2027-01-10-name", "## RENAMED Requirements\n\n- FROM: `### Requirement: Alarm`\n- TO: `### Requirement: Warnung`\n")
    projekt.stand(saf(titel="Warnung"))
    e = eintraege(projekt)[-1]
    assert e.art == historie.TEXT and [v.name for v in e.vorschlaege] == ["name"]


# [utest~test_ohne_vorschlag~1->req~HIS-0004~1]
def test_ohne_vorschlag(projekt, capsys):
    delta = "## MODIFIED Requirements\n\n" + saf(2, WARMER)
    projekt.vorschlag("2027-01-10-alarm", delta)
    projekt.stand(saf())  # archiviert einen Vorschlag, der diese Anforderung nennt
    projekt.schreibe("openspec/changes/archive/2027-01-10-alarm/specs/weiteres/spec.md", delta)
    projekt.schreibe("openspec/changes/archive/notizen/specs/logger/spec.md", delta)
    projekt.stand(saf(2, WARMER))  # ergänzt nur eine Datei in einem alten Archiv
    assert [[v.name for v in e.vorschlaege] for e in eintraege(projekt)] == [["alarm"], []]
    assert befehl(projekt) == 0
    assert "Revision 1 → 2  A. Autor  ohne Änderungsvorschlag" in capsys.readouterr().out
    assert "ohne Änderungsvorschlag" in pdf_text(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")


# [utest~test_langer_grund_in_der_pdf_gekuerzt~1->req~HIS-0004~1]
def test_langer_grund_in_der_pdf_gekuerzt(projekt, capsys):
    projekt.vorschlag("2027-01-10-lang", "## ADDED Requirements\n\n" + saf(), "Wort " * 100 + "Schluss.")
    projekt.stand(saf())
    assert befehl(projekt) == 0
    assert "Schluss." in capsys.readouterr().out
    text = pdf_text(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")
    assert "Wort …" in text and "Schluss." not in text


# ---------------------------------------------------------------- Freigaben


# [utest~test_freigegebene_fassung~1->req~HIS-0005~1]
def test_freigegebene_fassung(projekt):
    projekt.stand(saf())
    freigegeben(projekt)
    projekt.stand(saf(2, WARMER), saf(nummer=3))
    projekt.tag("baseline/1.1")  # ohne Freigabedatensatz
    h = lies(projekt)
    erster, freigabe, zweiter = verlauf(h).ereignisse
    assert freigabe.text == "freigegeben in baseline/1.0 am 10.12.2026 von M. Muster, Revision 1"
    assert (erster.art, zweiter.art) == (historie.NEU, historie.REVISION)
    assert [type(e) for e in verlauf(h, "SAF-0003").ereignisse] == [historie.Eintrag]  # kam erst danach


# [utest~test_branch_heisst_wie_die_freigegebene_baseline~1->req~HIS-0005~1, req~HIS-0001~1]
def test_branch_heisst_wie_die_freigegebene_baseline(projekt):
    projekt.stand(saf())
    freigegeben(projekt)
    projekt.stand(saf(2, WARMER))
    projekt.git("switch", "-q", "-c", "baseline/1.0")
    h = lies(projekt)
    assert [getattr(e, "revision", "") or e.art_text for e in verlauf(h).ereignisse] == ["neu, Revision 1", "1", "Revision 1 → 2"]
    assert h.zweig == "baseline/1.0"
    assert arten(projekt, bis="baseline/1.0") == [historie.NEU], "mit --bis gilt der Tag"


# [utest~test_baseline_abseits_der_kette~1->req~HIS-0005~1]
def test_baseline_abseits_der_kette(projekt):
    """Eine Baseline auf einem Seitenzweig steht nach dem Datum ihres Commits und zeigt dessen Fassung."""
    projekt.stand(saf())
    projekt.git("switch", "-q", "-c", "wartung")
    projekt.als("A. Autor", "2027-01-05").stand(saf(2, WARMER), saf(nummer=8))
    freigegeben(projekt)
    projekt.git("stash", "-u", "-q")
    projekt.git("switch", "-q", "main")
    projekt.als("A. Autor", "2027-01-04").stand(saf(3))
    projekt.als("A. Autor", "2027-01-06").stand(saf(4))
    projekt.git("stash", "pop", "-q")
    h = lies(projekt)
    assert [getattr(e, "revision", "") or e.art_text for e in verlauf(h).ereignisse] == [
        "neu, Revision 1", "Revision 1 → 3", "2", "Revision 3 → 4",
    ]
    assert [v.kennung for v in h.verlaeufe] == ["req~SAF-0001"]  # SAF-0008 stand nie auf der Kette
    assert len(verlauf(lies(projekt, bis="HEAD~1")).ereignisse) == 2  # am 04.01. gab es die Baseline noch nicht


# ---------------------------------------------------------------- Umgestellte Kennungen


def _umgestellt(projekt, inhalt: str = "\ufeffalt;Titel;neu\nreq~alarm;Alarm;req~SAF-0001\n;;\n") -> None:
    projekt.stand(anforderung_neu("req~alarm~1", "Alarm", aussage=ALARM))
    freigegeben(projekt)
    projekt.commit("Freigabe")
    projekt.stand(saf(aussage=WARMER))
    projekt.stand(saf(2, WARMER))
    projekt.schreibe("umstellung.csv", inhalt)
    projekt.schreibe("nachweis.toml", '[historie]\numstellungen = ["umstellung.csv"]\n')


# [utest~test_umgestellte_kennung~1->req~HIS-0009~1]
def test_umgestellte_kennung(projekt, capsys):
    _umgestellt(projekt)
    h = lies(projekt, umstellungen=("umstellung.csv",))
    assert [v.kennung for v in h.verlaeufe] == ["req~SAF-0001"] and h.hinweise == ()
    v = verlauf(h)
    assert [getattr(e, "baseline", "") or e.art_text for e in v.ereignisse] == [
        "neu, Revision 1", "baseline/1.0", "Kennung umgestellt: req~alarm → req~SAF-0001", "Revision 1 → 2",
    ]
    assert len(v.eintraege[1].unterschied) == 1
    # Die alte Kennung meint heute die neue.
    assert befehl(projekt, "alarm") == 0
    assert "SAF-0001  Alarm  (Revision 2)" in capsys.readouterr().out
    umgestellt = next(z for z in csv_zeilen(projekt) if z["Art"] == historie.UMGESTELLT)
    assert umgestellt["Kennung"] == "SAF-0001" and "req~alarm~1" in umgestellt["Wortlaut vorher"]


# [utest~test_ohne_umstellung_entfallen_und_neu~1->req~HIS-0009~1]
def test_ohne_umstellung_entfallen_und_neu(projekt):
    _umgestellt(projekt)
    h = lies(projekt)
    assert [e.art for e in verlauf(h, "alarm").eintraege] == [historie.NEU, historie.ENTFALLEN]
    assert [e.art for e in verlauf(h).eintraege] == [historie.NEU, historie.REVISION]


# [utest~test_umstellung_ueber_zwei_schritte~1->req~HIS-0009~1]
def test_umstellung_ueber_zwei_schritte(projekt):
    for kennung in ("alarm", "warnung", "SAF-0001"):
        projekt.stand(anforderung_neu(f"req~{kennung}~1", "Alarm", aussage=ALARM))
    projekt.stand(anforderung_neu("req~alarm~1", "Alarm", aussage=ALARM), saf())
    projekt.stand(saf())
    projekt.schreibe("u.csv", "alt;neu\nalarm;warnung\nreq~warnung~1;req~SAF-0001\n")
    h = lies(projekt, umstellungen=("u.csv",))
    assert [e.art for e in verlauf(h).eintraege] == [historie.NEU, historie.UMGESTELLT, historie.UMGESTELLT]
    # Eine alte Kennung, die danach noch einmal auftaucht, hat ihre eigene Historie.
    assert [e.art for e in verlauf(h, "alarm").eintraege] == [historie.NEU, historie.ENTFALLEN]


# [utest~test_umstellung_ohne_gemeinsamen_stand~1->req~HIS-0009~1]
def test_umstellung_ohne_gemeinsamen_stand(projekt):
    projekt.stand(anforderung_neu("req~alarm~1", "Alarm", aussage=ALARM), saf(nummer=5))
    projekt.stand(anforderung_neu("req~alarm~1", "Alarm", aussage=ALARM), saf(), saf(nummer=5))
    projekt.stand(saf(), saf(nummer=5))
    projekt.schreibe("u.csv", "alt;neu\nreq~alarm;req~SAF-0001\nreq~nie-im-hauptzweig;req~SAF-0005\n")
    [hinweis] = lies(projekt, umstellungen=("u.csv",)).hinweise
    assert "req~alarm → req~SAF-0001" in hinweis and "nie-im-hauptzweig" not in hinweis


# [utest~test_fehlerhafte_umstellungsdatei~1->req~HIS-0009~1]
@pytest.mark.parametrize("inhalt, meldung", [
    (None, "nicht gefunden"),
    ("von;nach\na;b\n", "Kopfzeile ohne Spalte „alt“ und „neu“"),
    ("alt;neu\nreq~a;\n", "umstellung.csv:2: alte und neue Kennung"),
    ("alt;neu\nreq~a;req~b\nreq~a;req~c\n", "umstellung.csv:3: req~a ist schon einmal"),
    ("alt;neu\nreq~a;req~c\nreq~b;req~c\n", "umstellung.csv:3: req~c ist schon einmal"),
])
def test_fehlerhafte_umstellungsdatei(projekt, capsys, inhalt, meldung):
    _umgestellt(projekt, inhalt or "")
    if inhalt is None:
        (projekt.wurzel / "umstellung.csv").unlink()
    assert befehl(projekt) == 2
    fehler = capsys.readouterr().err
    assert "umstellung.csv" in fehler and meldung in fehler
    assert not (projekt.wurzel / "ausgabe").exists()


# [utest~test_fehlerhafte_einstellung~1->req~HIS-0009~1]
@pytest.mark.parametrize("text", ['[historie]\numstellungen = "umstellung.csv"\n', "[historie]\numstellungen = [1]\n", "historie = 1\n"])
def test_fehlerhafte_einstellung(projekt, capsys, text):
    projekt.stand(saf())
    projekt.schreibe("nachweis.toml", text)
    assert befehl(projekt) == 2 and "[historie]" in capsys.readouterr().err


# ---------------------------------------------------------------- Befehl


# [utest~test_befehl_fuer_eine_anforderung~1->req~HIS-0006~1]
@pytest.mark.parametrize("angabe", ["SAF-0001", "req~SAF-0001", "req~SAF-0001~2"])
def test_befehl_fuer_eine_anforderung(projekt, capsys, angabe):
    projekt.stand(saf(), saf(nummer=2, titel="Quittieren"))
    projekt.als("B. Autor", "2027-01-10").stand(saf(2, WARMER, kundenkennung="LH-1"), saf(nummer=2, titel="Quittieren"),
                                               nachricht="Alarm (#12)")
    freigegeben(projekt)
    projekt.commit("Freigabe")
    assert befehl(projekt, angabe) == 0
    konsole = capsys.readouterr().out
    commit = projekt.git("rev-parse", "--short=12", "HEAD~1").strip()
    zeilen = konsole.splitlines()
    ab = zeilen.index("SAF-0001  Alarm  (Revision 2)")
    assert zeilen[ab + 2:ab + 6] == [
        f"  10.01.2027  {commit}  #12  Revision 1 → 2  B. Autor  ohne Änderungsvorschlag",
        "      Kundenkennung: – → LH-1",
        "      Aussage: Wenn die Temperatur [-28 °C-]{+30 °C+} überschreitet, löst das Gerät einen Alarm aus.",
        "  freigegeben in baseline/1.0 am 10.12.2026 von M. Muster, Revision 2",
    ]
    assert "ENTWURF" not in konsole and "Zweig" not in zeilen[0] and "main" in zeilen[0]
    pdf = pdf_text(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")
    assert "Auswahl: SAF-0001." in pdf
    assert "SAF-0002" not in konsole + pdf and {z["Kennung"] for z in csv_zeilen(projekt)} == {"SAF-0001"}


# [utest~test_befehl_fuer_alle_anforderungen~1->req~HIS-0006~1]
def test_befehl_fuer_alle_anforderungen(projekt, capsys):
    projekt.stand(saf(), saf(nummer=2, titel="Quittieren"))
    projekt.stand(saf())
    assert befehl(projekt) == 0
    assert "SAF-0002  Quittieren  (entfallen)" in capsys.readouterr().out
    assert {z["Kennung"] for z in csv_zeilen(projekt)} == {"SAF-0001", "SAF-0002"}
    assert "SAF-0002" in pdf_text(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")


# [utest~test_unbekannte_kennung~1->req~HIS-0006~1]
def test_unbekannte_kennung(projekt, capsys):
    projekt.stand(saf())
    assert befehl(projekt, "SAF-0001", "SAF-0099") == 1
    ausgabe_ = capsys.readouterr()
    assert "SAF-0099" in ausgabe_.err and "SAF-0001" not in ausgabe_.err and ausgabe_.out == ""
    assert not (projekt.wurzel / "ausgabe").exists()


# [utest~test_historie_braucht_den_ganzen_klon~1->req~HIS-0006~1]
def test_historie_braucht_den_ganzen_klon(projekt, tmp_path, capsys):
    projekt.stand(saf())
    projekt.stand(saf(2))
    flach = tmp_path / "flach"
    subprocess.run(["git", "clone", "-q", "--depth", "1", projekt.wurzel.as_uri(), str(flach)], check=True, capture_output=True)
    assert main(["historie", "--wurzel", str(flach)]) == 2
    assert "git fetch --unshallow --tags" in capsys.readouterr().err and not (flach / "ausgabe").exists()


# [utest~test_ohne_repository_commit_oder_stand~1->req~HIS-0006~1]
def test_ohne_repository_commit_oder_stand(projekt, tmp_path, monkeypatch, capsys):
    assert befehl(projekt) == 2 and "Abhilfe: den Stand einchecken" in capsys.readouterr().err
    projekt.stand(saf())
    assert befehl(projekt, "--bis", "v9.9") == 2 and "v9.9" in capsys.readouterr().err
    leer = tmp_path / "ohne"
    leer.mkdir()
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    assert main(["historie", "--wurzel", str(leer)]) == 2
    fehler = capsys.readouterr().err
    assert "kein Git-Repository" in fehler and "--wurzel" in fehler
    assert not (projekt.wurzel / "ausgabe").exists() and not (leer / "ausgabe").exists()


# [utest~test_arbeitsverzeichnis_bleibt_unberuehrt~1->req~HIS-0006~1]
def test_arbeitsverzeichnis_bleibt_unberuehrt(projekt, tmp_path):
    projekt.stand(saf())
    projekt.stand(saf(2, WARMER))
    projekt.schreibe("offen.txt", "nicht eingecheckt\n")

    def bild() -> dict[str, bytes]:
        dateien = (d for d in projekt.wurzel.rglob("*") if d.is_file() and ".git" not in d.parts)
        return {d.relative_to(projekt.wurzel).as_posix(): d.read_bytes() for d in dateien}

    davor, kopf = bild(), projekt.git("rev-parse", "HEAD")
    assert befehl(projekt, "--bis", "HEAD~1", "--ausgabe", str(tmp_path / "raus")) == 0
    assert bild() == davor and projekt.git("rev-parse", "HEAD") == kopf
    assert sorted(d.name for d in (tmp_path / "raus").iterdir()) == ["aenderungsprotokoll.csv", "aenderungsprotokoll.pdf"]


# [utest~test_repository_ohne_anforderungen~1->req~HIS-0006~1]
def test_repository_ohne_anforderungen(projekt):
    projekt.commit()
    assert befehl(projekt) == 0
    assert "gab es keine Anforderung" in pdf_text(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")


# ---------------------------------------------------------------- PDF


def _drei_eintraege(projekt) -> None:
    projekt.schreibe("nachweis.toml", (
        '[projekt]\nname = "Logger"\nauftraggeber = "Muster GmbH"\n[kuerzel]\nSAF = "Safety"\nFNC = "Funktion"\n'
    ))
    projekt.stand(saf(), saf(nummer=2, titel="Quittieren"), anforderung_neu("req~FNC-0001~1", "Messen"), anforderung_neu("req~frei~1", "Frei"))
    projekt.als("B. Autor", "2027-01-08").stand(saf(aussage=WARMER), anforderung_neu("req~FNC-0001~1", "Messen"), anforderung_neu("req~frei~1", "Frei"))
    projekt.als("B. Autor", "2027-01-10").stand(saf(2), anforderung_neu("req~FNC-0001~1", "Messen"), anforderung_neu("req~frei~1", "Frei"))


# [utest~test_erste_seite_des_protokolls~1->req~HIS-0007~1]
def test_erste_seite_des_protokolls(projekt):
    _drei_eintraege(projekt)
    freigegeben(projekt)
    projekt.commit("Freigabe")
    assert befehl(projekt) == 0
    seiten = pdf_seiten(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")
    commit = projekt.git("rev-parse", "--short=12", "HEAD").strip()
    for text in ("ÄNDERUNGSPROTOKOLL", "Interne Unterlage", "Logger", "Muster GmbH", f"Commit {commit}", "main", "alle Anforderungen",
                 f"{dt.date.today():%d.%m.%Y}"):
        assert text in seiten[0]
    assert "ENTWURF" not in " ".join(seiten)
    assert all("Änderungsprotokoll Logger" in s and "intern – nicht für den Auftraggeber" in s for s in seiten[1:])


# [utest~test_uebersicht_des_protokolls~1->req~HIS-0007~1]
def test_uebersicht_des_protokolls(projekt):
    _drei_eintraege(projekt)
    freigegeben(projekt)  # eine Freigabe ist kein Eintrag
    assert befehl(projekt) == 0
    erste = pdf_seiten(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")[0]
    assert "SAF-0001 Alarm Revision 2 3 10.01.2027" in erste
    assert "SAF-0002 Quittieren entfallen 2 08.01.2027" in erste
    assert erste.index("FNC Funktion") < erste.index("SAF Safety") < erste.index("Ohne Bereich")


# [utest~test_uebersicht_ohne_legende_nach_faehigkeit~1->req~HIS-0007~1]
def test_uebersicht_ohne_legende_nach_faehigkeit(projekt):
    projekt.schreibe("openspec/specs/zubehoer/spec.md", spec_md(anforderung_neu("req~akku~1", "Akku")))
    projekt.stand(anforderung_neu("req~messen~1", "Messen"))
    gruppen = dokumente._gruppen_der_historie(lies(projekt), None)
    assert [(name, kurz, [v.kennung for v in liste]) for name, kurz, liste in gruppen] == [
        ("logger", "", ["req~messen"]), ("zubehoer", "", ["req~akku"]),
    ]


# [utest~test_eintraege_aelteste_zuerst~1->req~HIS-0007~1]
def test_eintraege_aelteste_zuerst(projekt):
    _drei_eintraege(projekt)
    freigegeben(projekt)
    assert befehl(projekt, "SAF-0001") == 0
    text = " ".join(pdf_seiten(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")[1:])
    stellen = [text.index(x) for x in (
        "01.12.2026 neu, Revision 1", "Muss: Wenn die Temperatur 28 °C", "08.01.2027 Text geändert, Revision gleich",
        "10.01.2027 Revision 1 -> 2", "freigegeben in baseline/1.0 am 10.12.2026 von M. Muster, Revision 2",
    )]
    assert stellen == sorted(stellen)


# [utest~test_unterschied_in_der_pdf~1->req~HIS-0007~1]
def test_unterschied_in_der_pdf(projekt):
    projekt.stand(saf())
    projekt.stand(saf(2, WARMER))
    marken: dict[str, list[str]] = {"strike": [], "underline": []}
    for absatz in absaetze(dokumente._verlauf(verlauf(lies(projekt)))):
        for f in absatz.frags:
            for _, art, *_ in getattr(f, "us_lines", None) or []:
                marken[art].append(f.text)
    assert marken == {"strike": ["28 °C"], "underline": ["30 °C"]}
    assert befehl(projekt) == 0
    seiten = pdf_seiten(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")
    assert "Temperatur 28 °C 30 °C überschreitet" in seiten[1]
    assert "Entferntes ist durchgestrichen, Neues unterstrichen." in seiten[1]


# [utest~test_entwurf_auf_jeder_seite~1->req~HIS-0007~1]
def test_entwurf_auf_jeder_seite(projekt, capsys):
    _drei_eintraege(projekt)
    projekt.schreibe("offen.txt", "nicht eingecheckt\n")
    assert befehl(projekt) == 0
    assert "ENTWURF" in capsys.readouterr().out
    seiten = pdf_seiten(projekt.wurzel / "ausgabe/aenderungsprotokoll.pdf")
    assert len(seiten) > 1 and all(re.search(r"ENTWURF Commit \w+ Seite|ENTWURF Commit", s) for s in seiten)
    assert "offen.txt" in seiten[0]


# ---------------------------------------------------------------- CSV


# [utest~test_csv_des_protokolls~1->req~HIS-0008~1]
def test_csv_des_protokolls(projekt):
    projekt.stand(saf(titel="Alarm; laut"))
    projekt.git("switch", "-q", "-c", "zweig")
    projekt.als("B. Autor", "2027-01-09").stand(saf(2, WARMER, titel="Alarm"))
    projekt.als("M. Merger", "2027-01-10")
    merge = projekt.merge("zweig", "Merge pull request #7 from org/zweig")
    freigegeben(projekt)
    assert befehl(projekt) == 0
    roh = (projekt.wurzel / "ausgabe/aenderungsprotokoll.csv").read_bytes()
    assert roh.startswith(b"\xef\xbb\xbf")
    assert roh.decode("utf-8-sig").splitlines()[0] == (
        "Kennung;Datum;Art;Revision vorher;Revision nachher;Titel;Wer;Übernommen von;Commit;PR;Baseline;Änderungsvorschlag;"
        "Wortlaut vorher;Wortlaut nachher"
    )
    neu, geaendert, freigabe = csv_zeilen(projekt)
    assert (neu["Art"], neu["Titel"], neu["Revision vorher"], neu["Wortlaut vorher"]) == ("neu", "Alarm; laut", "", "")
    wortlaut = geaendert.pop("Wortlaut vorher"), geaendert.pop("Wortlaut nachher")
    assert geaendert == {
        "Kennung": "SAF-0001", "Datum": "2027-01-10T10:00:00+01:00", "Art": "Revision", "Revision vorher": "1",
        "Revision nachher": "2", "Titel": "Alarm", "Wer": "B. Autor", "Übernommen von": "M. Merger", "Commit": merge[:12],
        "PR": "7", "Baseline": "", "Änderungsvorschlag": historie.OHNE_VORSCHLAG,
    }
    assert "28 °C" in wortlaut[0] and "30 °C" in wortlaut[1]
    assert all("Verbindlichkeit: MUST" in w and "- WHEN a" in w and "**" not in w and "`" not in w for w in wortlaut)
    assert {k: v for k, v in freigabe.items() if v} == {
        "Kennung": "SAF-0001", "Datum": "2026-12-10", "Art": "freigegeben", "Revision nachher": "2", "Titel": "Alarm",
        "Wer": "M. Muster", "Commit": merge[:12], "Baseline": "baseline/1.0",
    }


# [utest~test_jede_art_hat_ihren_namen~1->req~HIS-0008~1]
def test_jede_art_hat_ihren_namen():
    u = historie.Uebernahme("a" * 40, "2027-01-10T10:00:00+01:00", 0)
    alt, neu = (kennungen.lies_anforderungen(spec_md(saf(r)), Path(SPEC))[0] for r in (1, 2))
    faelle = {
        "neu": (None, neu), "wieder aufgenommen": (alt, neu), "Revision": (alt, neu), "Text": (alt, alt), "Feldzeile": (alt, alt),
        "entfallen": (alt, None), "umgestellt": (alt, neu),
    }
    for art, (vorher, nachher) in faelle.items():
        e = historie.Eintrag(art, u, vorher, nachher)
        assert ausgabe._zeile_der_historie("req~SAF-0001", e)[2] == art and e.art_text
    assert "Revision 1 → 2" in historie.Eintrag("umgestellt", u, alt, neu).art_text


# ---------------------------------------------------------------- Git-Objekte


# [utest~test_objekte_in_einem_prozess~1->req~HIS-0001~1]
def test_objekte_in_einem_prozess(projekt):
    (projekt.wurzel / "alt.txt").write_bytes("Größe\r\n".encode("latin-1"))
    projekt.schreibe("leer.txt", "")
    projekt.schreibe("neu.txt", "Größe\n\nEnde")
    projekt.commit()
    namen = projekt.git("ls-tree", "HEAD", "--format=%(objectname) %(path)").split()
    objekte = dict(zip(namen[1::2], namen[::2]))
    gelesen = stand.lies_objekte(projekt.wurzel, [objekte["neu.txt"], "0" * 40, objekte["leer.txt"], objekte["alt.txt"], objekte["neu.txt"]])
    assert gelesen == {objekte["neu.txt"]: "Größe\n\nEnde", objekte["leer.txt"]: "", objekte["alt.txt"]: "Gr\ufffd\ufffde\r\n"}
    assert stand.lies_objekte(projekt.wurzel, []) == {}
