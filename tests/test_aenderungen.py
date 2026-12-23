import subprocess
from pathlib import Path

import pytest

from hilfen import anforderung_md, anforderung_neu, pdf_text, spec_md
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


# [utest~test_umformulierung_ohne_revisionssprung~1->req~ABN-0004~4]
def test_umformulierung_ohne_revisionssprung():
    neu = lies(
        anforderung_md("req~a~1", "A", "Das System SHALL etwas Bestimmtes tun."),
        anforderung_md("req~b~1", "B"),
        anforderung_md("req~c~1", "C"),
    )
    a = aenderungen.vergleiche(ALT, neu, "baseline/1.0", "HEAD")
    assert a.text_geaendert == [aenderungen.Eintrag("req~a", "A", "1", "1")]
    assert a.geaendert == [] and a.unveraendert == 2


# [utest~test_geaenderte_nachweisart_ohne_revisionssprung~1->req~ABN-0004~4]
def test_geaenderte_nachweisart_ohne_revisionssprung():
    neu = lies(
        anforderung_md("req~a~1", "A", needs="impl, utest, meas"),
        anforderung_md("req~b~1", "B"),
        anforderung_md("req~c~1", "C"),
    )
    assert [x.kennung for x in aenderungen.vergleiche(ALT, neu, "v", "b").text_geaendert] == ["req~a"]


# [utest~test_nur_leerraum_ist_keine_aenderung~1->req~ABN-0004~4]
def test_nur_leerraum_ist_keine_aenderung():
    neu = lies(
        anforderung_md("req~a~1", "A", "Das System\nSHALL    etwas tun."),
        anforderung_md("req~b~1", "B"),
        anforderung_md("req~c~1", "C"),
    )
    a = aenderungen.vergleiche(ALT, neu, "baseline/1.0", "HEAD")
    assert a.leer and a.unveraendert == 3


# [utest~test_verglichener_inhalt~1->req~ABN-0004~4]
def test_verglichener_inhalt():
    [a] = lies(anforderung_neu(
        "req~a~1", "Titel", aussage="Änderungsgrund: neu\n\nEine\n  Aussage.", kundenkennung="LH-1", teil_von="req~o~1"
    ))
    rest = "Eine Aussage. Needs: impl, utest #### Scenario: S - **WHEN** a - **THEN** b"
    assert aenderungen.inhalt(a) == f"Titel Verbindlichkeit: MUST Kundenkennung: LH-1 Teil von: `req~o~1` {rest}"
    assert aenderungen.inhalt(a, False) == f"Titel Verbindlichkeit: MUST {rest}"


# [utest~test_alle_angaben_des_vergleichs~1->req~ABN-0003~2, req~ABN-0015~1, req~ABN-0016~1, req~KUN-0005~1, req~TEI-0008~1]
def test_alle_angaben_des_vergleichs():
    """Jede Angabe eines Eintrags, dazu die Fassungen, die ``==`` nicht vergleicht; die Reihenfolge ist die der Kennungen."""
    n = anforderung_neu
    alt = lies(
        n("req~weg~2", "Weg", kundenkennung="K-1"), n("req~anders~1", "Anders", aussage="Alt.", kundenkennung="K-2"),
        n("req~ober~1", "Ober", needs="req"), n("req~teil~1", "Teil", teil_von="req~ober~1"), n("req~bezug~1", "Bezug"),
        n("req~grund~1", "Grund", aussage="Änderungsgrund: eins\n\nAlt."), n("req~bleibt~1", "Bleibt"), n("req~aus~1", "Aus"),
        n("req~ober2~1", "Ober 2", needs="req"), n("req~teil2~1", "Teil 2", teil_von="req~ober2~1"),
    )
    neu = lies(
        n("req~zu~1", "Zu", kundenkennung="K-3"), n("req~dazu~1", "Dazu", teil_von="req~ober~1"),
        n("req~anders~2", "Anders neu", aussage="Neu.", kundenkennung="K-4"), n("req~ober~1", "Ober", needs="req"),
        n("req~teil~1", "Teil", teil_von="req~ober~1"), n("req~bezug~1", "Bezug", kundenkennung="K-5"),
        n("req~grund~1", "Grund", aussage="Änderungsgrund: eins\n\nÄnderungsgrund: zwei\n\nNeu."), n("req~bleibt~1", "Bleibt"),
        n("req~ober2~1", "Ober 2", needs="req"), n("req~teil2~1", "Teil 2"),
    )
    a = aenderungen.vergleiche(alt, neu, "baseline/1.0", "HEAD")
    e = aenderungen.Eintrag
    assert (a.von, a.bis, a.unveraendert) == ("baseline/1.0", "HEAD", 2)
    assert a.neu == [e("req~dazu", "Dazu", revision_neu="1"), e("req~zu", "Zu", revision_neu="1", kunde=("K-3",))]
    assert a.geaendert == [e("req~anders", "Anders neu", "1", "2", ("K-4",), ("K-2",))]
    assert a.entfallen == [e("req~aus", "Aus", "1"), e("req~weg", "Weg", "2", kunde=("K-1",))]
    assert a.text_geaendert == [
        e("req~bezug", "Bezug", "1", "1", ("K-5",), nur_zuordnung=True), e("req~grund", "Grund", "1", "1", gruende=("zwei",)),
        e("req~ober", "Ober", "1", "1", teile_neu=("req~dazu",)), e("req~ober2", "Ober 2", "1", "1", teile_weg=("req~teil2",)),
        e("req~teil2", "Teil 2", "1", "1", nur_zuordnung=True),
    ]

    def fassungen(liste: list[aenderungen.Eintrag]) -> list[tuple]:
        return [tuple(x and x.kennungen[0] for x in (y.fassung_alt, y.fassung_neu)) for y in liste]

    assert fassungen(a.neu) == [(None, None)] * 2 and fassungen(a.geaendert) == [("req~anders~1", "req~anders~2")]
    assert fassungen(a.entfallen) == [("req~aus~1", None), ("req~weg~2", None)]
    assert fassungen(a.text_geaendert) == [(f"req~{n}~1",) * 2 for n in ("bezug", "grund", "ober", "ober2", "teil2")]


# [utest~test_oberanforderung_mit_neuem_teil_und_neuer_zuordnung~1->req~ABN-0015~1, req~TEI-0008~1]
def test_oberanforderung_mit_neuem_teil_und_neuer_zuordnung():
    """Ein neuer Teil kann die Bedeutung ändern: Dann ist es keine bloße andere Zuordnung mehr."""
    n = anforderung_neu
    alt = lies(n("req~o~1", "O", needs="req"))
    neu = lies(n("req~o~1", "O", needs="req", kundenkennung="K-1"), n("req~t~1", "T", teil_von="req~o~1"))
    [x] = aenderungen.vergleiche(alt, neu, "a", "b").text_geaendert
    assert x == aenderungen.Eintrag("req~o", "O", "1", "1", ("K-1",), teile_neu=("req~t",)) and x.ohne_grund


def test_bloecke_ohne_eindeutige_kennung_werden_uebergangen():
    neu = ALT + kennungen.lies_anforderungen(spec_md("### Requirement: Ohne\nDas System SHALL.\n"), DATEI)
    assert aenderungen.vergleiche(ALT, neu, "v", "b").leer


def freigegeben(git_repo, baseline: str = "baseline/1.0", ordner: str = "freigaben") -> None:
    """Tag und gültiger Freigabedatensatz für den aktuellen Commit."""
    commit = git_repo.git("rev-parse", "--short=12", "HEAD").strip()
    git_repo.tag(baseline)
    name = baseline.replace("/", "-")
    git_repo.schreibe(
        f"{ordner}/{name}.toml",
        f'baseline = "{baseline}"\ncommit = "{commit}"\ndatum = 2026-12-10\n'
        f'freigegeben_von = "M. Muster"\ndokument = "{name}.pdf"\n',
    )
    git_repo.schreibe(f"{ordner}/{name}.pdf", "%PDF-1.4 Platzhalter")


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


# [itest~test_vergleich_mit_dem_tag_statt_dem_branch~1->req~ABN-0003~2]
def test_vergleich_mit_dem_tag_statt_dem_branch(git_repo, tmp_path):
    """Ein Branch auf dem heutigen Stand heißt wie die Baseline: Verglichen wird mit dem freigegebenen Tag."""
    git_repo.schreibe("openspec/specs/x/spec.md", spec_md(anforderung_md("req~a~1", "A")))
    git_repo.commit()
    freigegeben(git_repo)
    git_repo.schreibe("openspec/specs/x/spec.md", spec_md(anforderung_md("req~a~2", "A", "Das System SHALL mehr tun.")))
    git_repo.commit()
    git_repo.git("branch", "baseline/1.0")
    git = stand.git_lauf(git_repo.wurzel)
    _, _, a = generator.freigabe(git_repo.wurzel, git, "baseline/1.1", tmp_path / "aus")
    assert a is not None and a.von == "baseline/1.0"
    assert [(x.kennung, x.revision_alt, x.revision_neu) for x in a.geaendert] == [("req~a", "1", "2")]
    assert stand.ermittle(git).baseline == "baseline/1.0"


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


# [utest~test_ordner_mit_umlaut_oder_leerzeichen~1->req~ABN-0003~2, req~ABN-0004~4]
@pytest.mark.parametrize("ordner", ["gerät", "zwei worte", "größe & maße"])
def test_ordner_mit_umlaut_oder_leerzeichen(git_repo, ordner):
    """Git schreibt solche Pfade in einer Liste umschrieben und in Anführungszeichen, wenn man es nicht anders verlangt."""
    datei = f"openspec/specs/{ordner}/spec.md"
    a, c = anforderung_neu("req~a~1", "A"), anforderung_neu("req~c~1", "C")
    git_repo.schreibe(datei, spec_md(a, anforderung_neu("req~b~1", "B"), c))
    git_repo.commit()
    git_repo.schreibe(datei, spec_md(a, anforderung_neu("req~b~2", "B", aussage="Das System speichert zwei Werte.")))
    git = stand.git_lauf(git_repo.wurzel)
    aktuell = kennungen.sammle(git_repo.wurzel / "openspec/specs")
    v = aenderungen.vergleiche(staende.lies_stand(git, "HEAD"), aktuell, "HEAD", "")
    assert ([x.kennung for x in v.geaendert], [x.kennung for x in v.entfallen]) == (["req~b"], ["req~c"])
    assert v.neu == [] and v.unveraendert == 1


# [utest~test_ordner_der_spezifikationen_eines_stands~1->req~ABN-0003~2]
@pytest.mark.parametrize(
    "konfig, ordner",
    [
        ("", "openspec/specs"), ("[trace]\n", "openspec/specs"), ("kaputt", "openspec/specs"), ("trace = 1\n", "openspec/specs"),
        ('[trace]\nspezifikationen = "anforderungen"\n', "anforderungen"),
    ],
)
def test_ordner_der_spezifikationen_eines_stands(konfig, ordner):
    assert staende.ordner_aus(konfig) == ordner


# [itest~test_stand_aus_mehreren_dateien~1->req~ABN-0003~2]
@pytest.mark.parametrize("ordner", ["openspec/specs", "-specs", "anf/"])
def test_stand_aus_mehreren_dateien(git_repo, ordner):
    git_repo.schreibe("nachweis.toml", f'[trace]\nspezifikationen = "{ordner}"\n')
    for name in "ab":
        git_repo.schreibe(f"{ordner}/{name}/spec.md", spec_md(anforderung_md(f"req~{name}~1", name)))
        git_repo.schreibe(f"{ordner}/{name}/design.md", spec_md(anforderung_md(f"req~{name}~2", name)))
    git_repo.commit()
    git = stand.git_lauf(git_repo.wurzel)
    assert [(a.kennungen, a.datei.as_posix()) for a in staende.lies_stand(git, "HEAD")] == [
        ((f"req~{n}~1",), f"{ordner.strip('/')}/{n}/spec.md") for n in "ab"
    ]
    for unbekannt in ("baseline/9.9", "--alles"):
        with pytest.raises(staende.StandFehler) as fehler:
            staende.lies_stand(git, unbekannt)
        assert str(fehler.value) == f"Stand {unbekannt} gibt es im Repository nicht"


# [utest~test_unlesbarer_stand_im_wortlaut~1->req~ABN-0003~2]
@pytest.mark.parametrize(
    "scheitert, text",
    [("ls-tree", "Spezifikationen im Stand HEAD nicht lesbar: defekt"), ("show", "openspec/specs/x/spec.md im Stand HEAD nicht lesbar: defekt")],
)
def test_unlesbarer_stand_im_wortlaut(scheitert, text):
    def git(args):
        code = int(args[0] == scheitert)
        return subprocess.CompletedProcess(args, code, "openspec/specs/x/spec.md\0" if args[0] == "ls-tree" else "", "defekt\n")

    with pytest.raises(staende.StandFehler) as fehler:
        staende.lies_stand(git, "HEAD")
    assert str(fehler.value) == text
