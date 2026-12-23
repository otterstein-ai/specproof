"""Genaue Tests zu ``pruefung``: jede Teilprüfung für sich mit ganzen Ergebnissen und ein Projekt, in dem jede etwas
meldet. Abgeleitet aus Mutanten, die kein anderer Test bemerkt hat (#24)."""

import datetime as dt
import subprocess
import tomllib
from dataclasses import replace
from pathlib import Path

import pytest

from hilfen import anforderung_neu, messprotokoll, spec_md
from nachweis import freigaben, gestaltung, historie, kennungen, klaerungen, kuerzel, kundendokument, manuell, oft, pfade, pruefung
from nachweis.dokumente import Projekt
from test_aenderungen import freigegeben

SPEZIFIKATION = "openspec/specs/x/spec.md"
HEUTE = dt.date(2027, 1, 15)


def verweis(inhalt: str) -> str:
    """Ein Verweis als Testdatum, nie wörtlich mit Klammern: OpenFastTrace liest auch diesen Quelltext."""
    return "[" + inhalt + "]"


def lauf(stdout: str, rueckgabe: int = 0, stderr: str = "") -> subprocess.CompletedProcess:
    return subprocess.CompletedProcess([], rueckgabe, stdout, stderr)


def lies(*bloecke: str) -> list[kennungen.Anforderung]:
    return kennungen.lies_anforderungen(spec_md(*bloecke), Path(SPEZIFIKATION))


def element(name: str, *abdeckungen: oft.Abdeckung, fehlt: tuple[str, ...] = (), abgedeckt: bool = False, zeile: int = 0) -> oft.Element:
    return oft.Element(f"req~{name}~1", SPEZIFIKATION, abgedeckt, fehlt, (), abdeckungen, zeile)


def durch(name: str, art: str = "req", abgedeckt: bool = False, passend: bool = True) -> oft.Abdeckung:
    return oft.Abdeckung(art, name, "1", passend, abgedeckt)


# ---------------------------------------------------------------- Konfiguration


def test_konfiguration_im_ganzen(tmp_path):
    text = """
[trace]
spezifikationen = "anf"
quellen = ["anf", "code"]
weitere_dateitypen = [".vhi", "LIESMICH"]
[matrix]
junit = ["a.xml", "b.xml"]
ausgabe = "aus"
titel = "Matrix"
nachweise = "n"
[projekt]
name = "Logger"
auftraggeber = "Muster GmbH"
auftragnehmer = "Wir"
freigaben = "f"
[mutation]
berichte = ["m.json"]
mutmut = ["mutants"]
vermerk = "v.json"
[kuerzel]
SAF = "Safety"
[pruefzeugnis]
unbekannt = 1
[kundendokument]
name = "Lastenheft"
[klaerungen]
datei = "k.md"
[historie]
umstellungen = ["u.csv"]
"""
    (tmp_path / "nachweis.toml").write_text(text, encoding="utf-8")
    inhalt = tomllib.loads(text)
    konfig = pruefung.lies_konfiguration(tmp_path)
    assert konfig == pruefung.Konfiguration(
        spezifikationen="anf",
        quellen=("anf", "code"),
        junit=("a.xml", "b.xml"),
        pfade=pfade.Pfade("n", "f"),
        ausgabe="aus",
        titel="Matrix",
        projekt=Projekt("Logger", "Muster GmbH", "Wir"),
        weitere_dateitypen=(".vhi", "LIESMICH"),
        mutation_berichte=("m.json",),
        mutation_mutmut=("mutants",),
        mutation_vermerk="v.json",
        legende=kuerzel.Legende((("SAF", "Safety"),)),
        gestaltung=gestaltung.aus_toml(inhalt),
        kundendokument=kundendokument.Einstellung("Lastenheft", ""),
        klaerungen=klaerungen.Einstellung("k.md"),
        historie=historie.Einstellung(("u.csv",)),
    )
    assert konfig.gestaltung.unbekannt == ("unbekannt",) and (konfig.nachweise, konfig.freigaben) == ("n", "f")


def test_konfiguration_ohne_angaben(tmp_path):
    """Ohne Datei und mit leerer Datei gelten dieselben Vorgaben."""
    vorgabe = pruefung.Konfiguration(
        "openspec/specs", ("openspec/specs", "src", "tests"), ("ausgabe/junit.xml",), pfade.Pfade(), "ausgabe", "Nachweismatrix",
        Projekt("", "", ""), (), (), (), "nachweise/mutation.json", None, gestaltung.Einstellungen(), None, None, historie.Einstellung(),
    )
    assert pruefung.lies_konfiguration(tmp_path) == vorgabe == pruefung.Konfiguration("openspec/specs", ("openspec/specs", "src", "tests"))
    (tmp_path / "nachweis.toml").write_text("", encoding="utf-8")
    assert pruefung.lies_konfiguration(tmp_path) == vorgabe


# ---------------------------------------------------------------- Bericht von OpenFastTrace


# [utest~test_abgleich_mit_dem_eingelesenen~1->req~KET-0005~1]
@pytest.mark.parametrize("ordner", ["openspec/specs", "openspec\\specs", "/openspec/specs/"])
def test_abgleich_mit_dem_eingelesenen(ordner):
    def aus(name: str, datei: str) -> oft.Element:
        return oft.Element(f"req~{name}~1", datei, True, ())

    elemente = [
        aus("a", "openspec/specs/x/spec.md"), aus("b", ".\\openspec\\specs\\x\\spec.md"), aus("z", "./openspec/specs/x/spec.md"),
        aus("y", "openspec/specs/spec.md"), aus("quelle", "src/a.py"), aus("aehnlich", "openspec/specs2/spec.md"),
    ]
    erwartet = {f"req~{n}~1" for n in "abdc"}
    assert pruefung.vergleiche_eingelesen(erwartet, elemente, ordner) == [
        "OpenFastTrace hat die Anforderung req~c~1 nicht eingelesen (Format in der Spezifikation prüfen)",
        "OpenFastTrace hat die Anforderung req~d~1 nicht eingelesen (Format in der Spezifikation prüfen)",
        "OpenFastTrace hat die Kennung req~y~1 eingelesen, die in keinem Requirement-Block steht",
        "OpenFastTrace hat die Kennung req~z~1 eingelesen, die in keinem Requirement-Block steht",
    ]
    assert pruefung.vergleiche_eingelesen({"req~x~1"}, [aus("x", "X/anfX/spec.md")], "/X/anfX/") == []


# [utest~test_urteil_von_openfasttrace~1->req~KET-0006~3]
def test_urteil_von_openfasttrace():
    """Es zählt das letzte Urteil; der Bericht enthält jede nicht leere Zeile."""
    def bewerte(*zeilen: str, ausgenommen: int = 0, code: int = 0) -> tuple[bool, str]:
        return pruefung.bewerte_trace(lauf("\n".join(zeilen), code), ausgenommen)

    vier, zwei = "not ok - 9 total, 3 direct, 1 transitive defects", "ok - 2 total"
    assert bewerte(vier, "", "  ", zwei, "Ende") == (True, f"{vier}\n{zwei}\nEnde")
    assert bewerte(zwei, vier, ausgenommen=4, code=1) == (True, f"{zwei}\n{vier}")
    assert [bewerte(vier, ausgenommen=n)[0] for n in (0, 2, 3, 5)] == [False] * 4
    assert bewerte("not ok - 9 total", ausgenommen=1) == (False, "not ok - 9 total")
    assert not pruefung.bewerte_trace(lauf("not ok - 9 total, 1 direct, 0 transitive defects"))[0]
    with pytest.raises(oft.OftFehler) as fehler:
        pruefung.bewerte_trace(lauf("Text\n", 3, " kaputt \n"))
    assert str(fehler.value) == "OpenFastTrace hat kein Ergebnis gemeldet (Rückgabewert 3): kaputt"


# ---------------------------------------------------------------- Quellen


# [utest~test_verweise_aus_weiteren_dateien_im_ganzen~1->req~KET-0009~1]
def test_verweise_aus_weiteren_dateien_im_ganzen(tmp_path):
    def schreibe(pfad: str, inhalt: str | bytes) -> None:
        (tmp_path / pfad).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / pfad).write_bytes(inhalt if isinstance(inhalt, bytes) else inhalt.encode())

    ziel = "->req~a~1"
    schreibe("fw/.git/x.s", verweis("impl" + ziel))
    schreibe("fw/a.c", verweis("impl" + ziel))
    drei = " ".join(verweis(x + ziel) for x in ("impl", "utest", "itest~lang.name~2"))
    schreibe("fw/b.s", b"\xff\n" + f"; {drei} {verweis('impl' + ziel)}\n".encode())
    schreibe("fw/venv", verweis("impl" + ziel))
    schreibe("fw/venv.s", verweis("impl" + ziel))
    schreibe("fw/z/Makefile", f"\n\n# {verweis('impl' + ziel)}\n")
    schreibe("einzeln/LIESMICH", verweis("impl" + ziel))
    schreibe("solo/regs.vhi", verweis("impl" + ziel))
    schreibe("solo/.vhi", verweis("impl" + ziel))  # ein Dateiname, keine Endung
    zeilen = pruefung.weitere_verweise(tmp_path, ["fw", "fw/b.s", "einzeln/LIESMICH", "solo", "fehlt"], ("LIESMICH", ".vhi"))
    assert zeilen == ["# " + verweis(x + ziel) for x in (
        "impl~fw-b.s-2~1", "utest~fw-b.s-2-2~1", "itest~lang.name~2", "impl~fw-b.s-2-4~1", "impl~fw-venv.s-1~1",
        "impl~fw-z-Makefile-3~1", "impl~einzeln-LIESMICH-1~1", "impl~solo-regs.vhi-1~1",
    )]


def test_fundstelle_im_projekt():
    """Vor dem temporären Ordner darf ein beliebiger Weg stehen, OpenFastTrace schreibt ihn mitunter anders."""
    quellen = pruefung.Quellen(["a", "b"], Path("C:/tmp/nachweis-trace-7/spezifikationen"), "openspec\\specsX/")
    assert list(quellen) == ["a", "b"]
    assert quellen.im_projekt("D:\\kurz~1\\nachweis-trace-7\\spezifikationen\\x\\spec.md") == "openspec/specsX/x/spec.md"
    assert quellen.im_projekt("src\\a.py") == "src\\a.py"
    ohne = pruefung.Quellen(["a"], None, "openspec/specs")
    assert list(ohne) == ["a"] and ohne.im_projekt("src/a.py") == "src/a.py"


# [utest~test_quellen_mit_kopie_im_ganzen~1->req~TEI-0005~1, req~ABN-0014~1, req~KET-0009~1, req~EIN-0001~2]
def test_quellen_mit_kopie_im_ganzen(tmp_path):
    """Teilanforderung und Änderungsgrund ersetzt nur die Kopie, Zeile für Zeile und mit dem Zeilenende der Datei."""
    def schreibe(pfad: str, text: str) -> None:
        (tmp_path / pfad).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / pfad).write_bytes(text.encode())

    ober = spec_md(anforderung_neu("req~o~1", "Größe", needs="req"))
    teil = spec_md(anforderung_neu("req~t~1", "T", teil_von="req~o~1", aussage="Änderungsgrund: K-1\nweiter\n\nText."))
    schreibe("alles/anf/a/spec.md", ober)
    schreibe("alles/anf/b/spec.md", teil.replace("\n", "\r\n"))
    offen = "### Requirement: C\n`req~c~1`\nTeil von: unklar\nNeeds: impl\nText.\nÄnderungsgrund: "  # ohne Zeilenende am Schluss
    schreibe("alles/anf/c/spec.md", offen + "Ende")
    schreibe("alles/code/x.py", "")
    schreibe("alles/start.s", f"; {verweis('impl->req~t~1')}\n")
    schreibe("nachweise/größe.toml", messprotokoll("req~t~1"))
    schreibe("src/y.py", "")
    konfig = pruefung.Konfiguration("alles/anf", ("src", "alles", "alles/anf/b", "fehlt"))
    vorher = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    anforderungen = kennungen.sammle(tmp_path / "alles/anf")
    nachweise = manuell.lies(tmp_path / "nachweise")
    with pruefung.trace_quellen(tmp_path, konfig, anforderungen, nachweise) as quellen:
        kopie = Path(quellen[1])
        temporaer = kopie.parent
        assert temporaer.name.startswith("nachweis-trace-") and kopie.name == "spezifikationen"
        assert list(quellen) == ["src", str(kopie), "alles/code", "alles/start.s", str(kopie / "b"), str(temporaer / "verweise")]
        assert (kopie / "a/spec.md").read_bytes() == ober.encode()
        ersetzt = teil.replace("Teil von: `req~o~1`", "Covers: `req~o~1`").replace("Änderungsgrund: K-1\nweiter\n", "\n\n")
        assert (kopie / "b/spec.md").read_bytes() == ersetzt.replace("\n", "\r\n").encode()
        assert (kopie / "c/spec.md").read_bytes() == offen.removesuffix("Änderungsgrund: ").encode()
        assert quellen.im_projekt(str(kopie / "b" / "spec.md")) == "alles/anf/b/spec.md"
        [datei] = (temporaer / "verweise").iterdir()
        assert datei.name == "manuell.py" and datei.read_text(encoding="utf-8") == (
            "# Von python -m nachweis erzeugt: Verweise aus manuellen Nachweisen und weiteren Dateitypen.\n"
            f"# {verweis('meas~gr-e~1->req~t~1')}\n# {verweis('impl~alles-start.s-1~1->req~t~1')}\n"
        )
    assert not temporaer.exists() and {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == vorher

    with pruefung.trace_quellen(tmp_path, konfig, anforderungen[:1], []) as quellen:  # ohne Teile keine Kopie
        assert quellen[:3] == ["src", "alles", "alles/anf/b"] and quellen.im_projekt("a/b") == "a/b"
    ohne_verweise = pruefung.Konfiguration("alles/anf", ("src",))
    with pruefung.trace_quellen(tmp_path, ohne_verweise, anforderungen[:1], []) as quellen:
        assert list(quellen) == ["src"]


# ---------------------------------------------------------------- Ausnahmen und Lücken

BEGRUENDUNG = manuell.ManuellerNachweis(
    Path("nachweise/an-01.toml"), "req~s~1", "anal", "analyse", "v1", "2026-12-22", "M. Muster", "nicht umsetzbar", "", "Grund"
)


def ausnahmen(bloecke: dict[str, str], *elemente: oft.Element, nachweise=()) -> dict[str, str]:
    """Kurzname → Ausnahme aus Kurzname → Stufe und den Elementen von OpenFastTrace."""
    anforderungen = lies(*(anforderung_neu(f"req~{n}~1", n, stufe) for n, stufe in bloecke.items()))
    gefunden = pruefung.ausnahmen(anforderungen, list(elemente), list(nachweise))
    assert len(gefunden) == len(dict(gefunden))
    return {kennungen.kurzname(k): art for k, art in gefunden}


# [utest~test_ausnahme_einer_anforderung~1->req~KET-0006~3]
def test_ausnahme_einer_anforderung():
    stufen = {"m": "MUST", "s": "SHOULD", "k": "MAY"}
    fehlt = [element(n, fehlt=("impl",)) for n in stufen]
    assert ausnahmen(stufen, *fehlt) == {"k": "optional"}
    beide = {"s": "begründet nicht umgesetzt", "k": "optional"}
    assert ausnahmen(stufen, *fehlt, nachweise=[BEGRUENDUNG]) == beide
    assert ausnahmen(stufen, *fehlt[::-1], nachweise=[BEGRUENDUNG]) == beide
    k = {"k": "MAY"}
    assert ausnahmen(k) == {}, "nicht eingelesen"
    assert ausnahmen(k, element("k", abgedeckt=True)) == {}
    assert ausnahmen(k, element("k", durch("test_a", "utest", True, passend=False))) == {}, "Verweis auf eine andere Revision"
    assert ausnahmen(k, element("k", durch("test_a", "utest", True), fehlt=("impl",))) == {}, "umgesetzt"
    gemessen = replace(BEGRUENDUNG, kennung="req~k~1", art="meas", urteil="bestanden")
    assert ausnahmen(k, element("k", fehlt=("impl",)), nachweise=[gemessen]) == {}, "durch einen Nachweis umgesetzt"
    zwei = lies(anforderung_neu("req~k~1", "K", "MAY").replace("`req~k~1`", "`req~k~1` `req~l~1`"))
    assert pruefung.ausnahmen(zwei, [element("k", fehlt=("impl",))], []) == []


# [utest~test_ausnahme_einer_oberanforderung~1->req~TEI-0006~1, req~KET-0006~3]
def test_ausnahme_einer_oberanforderung():
    """Nur ausgenommene Teile offen: Die Oberanforderung zählt OpenFastTrace als eigenen Mangel."""
    stufen = {"o": "MUST", "k": "MAY", "l": "MAY", "m": "MUST"}
    k, l_, m = (element(n, fehlt=("impl",)) for n in "klm")
    nur_teile = {"o": pruefung.NUR_AUSGENOMMENE_TEILE, "k": "optional", "l": "optional"}
    assert ausnahmen(stufen, element("o", durch("k"), durch("l")), k, l_) == nur_teile
    assert ausnahmen(stufen, element("o", durch("k"), durch("m", abgedeckt=True)), k, element("m", abgedeckt=True)) == {
        "o": pruefung.NUR_AUSGENOMMENE_TEILE, "k": "optional"
    }
    assert ausnahmen(stufen, element("o", durch("k"), durch("m")), k, m) == {"k": "optional"}, "ein Teil fehlt wirklich"
    assert ausnahmen(stufen, element("o", durch("k"), fehlt=("utest",)), k) == {"k": "optional"}, "ein eigener Beleg fehlt"
    assert ausnahmen(stufen, element("o", durch("k"), durch("fremd")), k) == {"k": "optional"}
    assert ausnahmen(stufen, element("o", fehlt=("req",))) == {}


# [utest~test_oberanforderung_ueber_ihre_teile_umgesetzt~1->req~TEI-0006~1]
def test_oberanforderung_ueber_ihre_teile_umgesetzt():
    stufen = {"o": "MAY", "p": "MAY", "k": "MAY"}
    test, ohne = element("k", durch("test_k", "utest", True), abgedeckt=True), element("k", abgedeckt=True)
    p = element("p", durch("k", abgedeckt=True), abgedeckt=True)
    o = element("o", durch("p", abgedeckt=True), fehlt=("utest",))
    assert ausnahmen(stufen, o, p, test) == {} and ausnahmen(stufen, o, p, ohne) == {"o": "optional"}
    assert ausnahmen(stufen, o) == {"o": "optional"}, "Teil nicht eingelesen"


# [utest~test_kreis_ohne_endlosschleife~1->req~TEI-0006~1]
def test_kreis_ohne_endlosschleife():
    stufen = {"a": "MAY", "b": "MAY"}
    offen = [element("a", durch("b")), element("b", durch("a"))]
    assert ausnahmen(stufen, *offen) == {}
    belegt = [element("a", durch("b", abgedeckt=True)), element("b", durch("a", abgedeckt=True))]
    assert ausnahmen(stufen, *belegt) == {"a": "optional", "b": "optional"}


# [utest~test_luecken_der_oberanforderungen_im_wortlaut~1->req~TEI-0005~1]
def test_luecken_der_oberanforderungen_im_wortlaut():
    def teil(name: str, von: str) -> str:
        return anforderung_neu(f"req~{name}~1", name, teil_von=f"req~{von}~1")

    obere = "nabcdefg"  # n ist nicht eingelesen, a belegt, b ausgenommen, x keine Anforderung
    anforderungen = lies(
        *(anforderung_neu(f"req~{n}~1", n) for n in obere if n != "g"), *(teil(f"{n}-{i}", n) for n in (*obere, "x") for i in (1, 2)),
    )
    elemente = [
        element("a", abgedeckt=True), element("b", fehlt=("utest",)), element("x", fehlt=("utest",)),
        element("c", durch("c-1"), durch("c-2"), fehlt=("utest", "impl"), zeile=7), element("c-1", fehlt=("impl", "meas")), element("c-2"),
        element("d", durch("d-1", abgedeckt=True), durch("d-2"), durch("fremd"), zeile=8), element("d-2", fehlt=("impl",)),
        element("e", durch("e-1"), durch("e-2"), zeile=9), element("f", zeile=10), element("g", zeile=11),
    ]
    befunde = pruefung.luecken_der_oberanforderungen(anforderungen, elemente, {"req~b~1", "req~e-2~1"})
    assert befunde == [kennungen.Befund(Path(SPEZIFIKATION), zeile, f"Oberanforderung {n} ist nicht vollständig belegt{rest}") for n, zeile, rest in (
        ("c", 7, "; offen: Nachweisart utest, Nachweisart impl, Teil c-1 (ohne impl, meas), Teil c-2"),
        ("d", 8, "; offen: Teil d-2 (ohne impl)"), ("e", 9, "; offen: Teil e-1"), ("f", 10, ""),
    )]


# ---------------------------------------------------------------- Teilprüfungen


# [utest~test_kennungen_fuer_die_bezuege~1->req~KLA-0003~1]
def test_kennungen_fuer_die_bezuege():
    dokument = kundendokument.Kundendokument("L", Path("l.csv"), (kundendokument.Eintrag("K-1"), kundendokument.Eintrag("K-2")))
    ohne = pruefung.Konfiguration("s", ())
    mit = pruefung.Konfiguration("s", (), kundendokument=kundendokument.Einstellung("L", "l.csv"))
    assert pruefung.kunden_der_liste(None, ohne) == set()
    assert pruefung.kunden_der_liste(dokument, mit) == {"K-1", "K-2"} and pruefung.kunden_der_liste(None, mit) is None


KLAERUNGEN = "| Nr | Art | Punkt | Bezug | Zuständig | Frist | Status | Antwort |\n|---|---|---|---|---|---|---|---|\n"
TOML = """[kuerzel]
SAF = "Safety"
fnc = "Funktion"

[kundendokument]
name = "Lastenheft"
liste = "lh.csv"

[klaerungen]
datei = "k.md"

[projekt]
logo_auftraggeber = "fehlt.png"

[pruefzeugnis]
unbekannt = 1
"""


def projekt_mit_vielen_befunden(git_repo) -> None:
    """Zwei Baselines, davon eine ohne Freigabedatensatz, danach in jeder Teilprüfung ein Befund und ein Hinweis."""
    git_repo.schreibe("nachweis.toml", TOML)
    git_repo.schreibe("k.md", KLAERUNGEN + "| K-1 | Annahme | So. | | Wir | | offen | |\n")
    git_repo.schreibe(SPEZIFIKATION, spec_md(anforderung_neu("req~SAF-0001~1", "Alarm")))
    git_repo.commit()
    freigegeben(git_repo)
    git_repo.tag("baseline/2.0")
    git_repo.schreibe("lh.csv", "Kennung;Titel\nLH-1;Farben\n")
    git_repo.schreibe("k.md", KLAERUNGEN + (
        "| K-1 | Annahme | So. | | Wir | | offen | |\n| K-2 | Frage | Wer? | X-9 | Wir | 2020-01-01 | offen | |\n"
        "| K-3 | Frage | Was? | SAF-0001 | Wir | baseline/1.0 | offen | |\n"
    ))
    git_repo.schreibe(SPEZIFIKATION, spec_md(
        anforderung_neu("req~SAF-0001~1", "Alarm", aussage="Anders."), anforderung_neu("req~SAF-0002~1", "Neu", needs="req"),
        anforderung_neu("req~SAF-0003~1", "Teil", teil_von="req~SAF-0002~1", kundenkennung="LH-9"), anforderung_neu("req~x~1", "X"),
    ))
    git_repo.schreibe("nachweise/mp-01.toml", messprotokoll("req~SAF-0001~1"))
    git_repo.schreibe("src/a.py", "")
    git_repo.schreibe(".claude/skills/nachweis/SKILL.md", '---\nname: nachweis\nmetadata:\n  version: "0.9.0"\n---\n')


# [utest~test_jede_teilpruefung_steht_im_ergebnis~1->req~KET-0001~1, req~KET-0005~1, req~KET-0006~3, req~ABN-0018~1, req~KUN-0003~1, req~KLA-0005~1, req~KLA-0010~1, req~PRZ-0009~2]
def test_jede_teilpruefung_steht_im_ergebnis(git_repo):
    projekt_mit_vielen_befunden(git_repo)
    aufrufe: list[list[str]] = []
    aspec = '<specdocument><specobjects doctype="req">' + "".join(
        f"<specobject><id>{n}</id><version>1</version><sourcefile>KOPIE/x/spec.md</sourcefile><sourceline>21</sourceline><coverage>"
        "<deepCoverageStatus>UNCOVERED</deepCoverageStatus><uncoveredTypes><uncoveredType>utest</uncoveredType></uncoveredTypes>"
        "</coverage></specobject>" for n in ("SAF-0001", "SAF-0002", "SAF-0003")
    ) + "</specobjects></specdocument>"
    klartext = "Bericht\n\nnot ok - 3 total, 3 direct, 0 transitive defects\n"

    def oft_lauf(args: list[str]) -> subprocess.CompletedProcess:
        aufrufe.append(args)
        return lauf(aspec.replace("KOPIE", args[3]) if "aspec" in args else klartext, 1)

    ergebnis = pruefung.pruefe_projekt(git_repo.wurzel, oft_lauf)
    wurzel = git_repo.wurzel.as_posix()
    spec = f"{wurzel}/{SPEZIFIKATION}"
    a, neu, teil, x = kennungen.sammle(git_repo.wurzel / "openspec/specs")
    assert ergebnis.befunde == [
        "Baseline-Tag baseline/2.0 hat keinen Freigabedatensatz – ein Tag ohne Freigabe ist keine Baseline",
        *(str(b) for b in kuerzel.pruefe_legende(pruefung.lies_konfiguration(git_repo.wurzel).legende, git_repo.wurzel / "nachweis.toml")),
        f"{spec}:{x.zeile}: Kennung req~x~1 hat nicht das Format <KÜRZEL>-<NNNN> der Legende, etwa req~SAF-0001~1",
        f"{spec}:{teil.zeile}: Anforderung SAF-0003~1: Kundenkennung LH-9 steht nicht im Kundendokument „Lastenheft“ (lh.csv)",
        f"{wurzel}/k.md:4: K-2: Bezug X-9 ist weder eine Anforderung noch eine Kennung des Kundendokuments",
        f"{wurzel}/nachweis.toml:13: „logo_auftraggeber“: Logo „fehlt.png“ nicht gefunden",
        "OpenFastTrace hat die Anforderung req~x~1 nicht eingelesen (Format in der Spezifikation prüfen)",
        "OpenFastTrace meldet Lücken in der Nachweiskette (Bericht siehe oben)",
        f"{spec}:21: Oberanforderung SAF-0002 ist nicht vollständig belegt; offen: Nachweisart utest",
    ]
    assert ergebnis.hinweise[1:] == [
        "1 Anforderung seit baseline/1.0 geändert, ohne neuen Änderungsgrund: SAF-0001 – das Freigabedokument zeigt dort „kein Grund "
        "angegeben“",
        "Kundendokument „Lastenheft“: 1 Kennung von keiner Anforderung aufgegriffen – LH-1 (Farben). Bis zur Abnahme aufgreifen oder in "
        "der Liste mit Grund als entfallen markieren.",
        "Klärungsliste: 2 offene Punkte mit verstrichener Frist – K-2 überfällig seit 01.01.2020 (Wir); K-3 verstrichen: baseline/1.0 ist "
        "schon freigegeben (Wir).",
        "Klärungsliste: Annahme K-1 ist mit der Freigabe von baseline/1.0 bestätigt – Status auf geklärt setzen, Antwort „bestätigt mit "
        "der Freigabe von baseline/1.0“",
        *gestaltung.hinweise(gestaltung.Einstellungen(unbekannt=("unbekannt",))),
    ]
    assert "SKILL.md (0.9.0)" in ergebnis.hinweise[0]
    assert (ergebnis.anforderungen, ergebnis.ausnahmen) == (4, [])
    assert ergebnis.oft_bericht == "Bericht\nnot ok - 3 total, 3 direct, 0 transitive defects" and not ergebnis.ok
    kopie, src, verweise = aufrufe[0][3:]
    assert (Path(kopie).name, src, Path(verweise).name) == ("spezifikationen", "src", "verweise")
    assert aufrufe == [["trace", "-o", "aspec", kopie, src, verweise], [
        "trace", "-c", "BLACK_AND_WHITE", "-v", "FAILURE_DETAILS", kopie, src, verweise,
    ]]


def gepruefte(wurzel: Path, urteil: str = "ok - 0 total", aspec: str = "<specdocument/>") -> pruefung.Ergebnis:
    """Die Prüfung mit vorgegebener Ausgabe von OpenFastTrace und ohne Tags."""
    return pruefung.pruefe_projekt(wurzel, lambda args: lauf(aspec if "aspec" in args else urteil), lambda args: lauf(""), HEUTE)


# [utest~test_befunde_der_eingelesenen_dateien~1->req~KET-0001~1, req~KUN-0002~1, req~KLA-0002~1]
def test_befunde_der_eingelesenen_dateien(tmp_path):
    """Anforderung, Kundendokument und Klärungsliste: Jeder Befund nennt Datei und Zeile."""
    def befunde(toml: str) -> list[str]:
        (tmp_path / "nachweis.toml").write_text(toml, encoding="utf-8")
        return [b.replace(tmp_path.as_posix() + "/", "") for b in gepruefte(tmp_path).befunde]

    (tmp_path / "openspec/specs").mkdir(parents=True)
    assert befunde("[kundendokument]\n[klaerungen]\n") == [
        "nachweis.toml:0: [kundendokument] nennt keinen Namen (name = \"…\")",
        "nachweis.toml:0: [kundendokument] nennt keine Liste (liste = \"…\")",
        "nachweis.toml:0: [klaerungen] nennt keine Datei (datei = \"…\")",
    ]
    (tmp_path / "openspec/specs/spec.md").write_text("### Requirement: Ohne Kennung\nText.\n", encoding="utf-8")
    assert befunde("") == [
        "openspec/specs/spec.md:1: Anforderung „Ohne Kennung“ hat keine OpenFastTrace-Kennung",
        "openspec/specs/spec.md:1: Anforderung „Ohne Kennung“ hat keine Needs-Zeile",
    ]


# [utest~test_ausgenommene_zaehlen_nicht_als_luecke~1->req~KET-0006~3]
def test_ausgenommene_zaehlen_nicht_als_luecke(tmp_path):
    (tmp_path / "openspec/specs").mkdir(parents=True)
    (tmp_path / "openspec/specs/spec.md").write_text(spec_md(anforderung_neu("req~k~1", "K", "MAY")), encoding="utf-8")
    aspec = (
        '<specdocument><specobjects doctype="req"><specobject><id>k</id><version>1</version><sourcefile>openspec/specs/spec.md</sourcefile>'
        "<coverage><deepCoverageStatus>UNCOVERED</deepCoverageStatus><uncoveredTypes><uncoveredType>impl</uncoveredType></uncoveredTypes>"
        "</coverage></specobject></specobjects></specdocument>"
    )
    urteil = "not ok - 1 total, {} direct, 0 transitive defects"
    ergebnis = gepruefte(tmp_path, urteil.format(1), aspec)
    assert ergebnis == pruefung.Ergebnis(1, [], urteil.format(1), [("req~k~1", "optional")]) and ergebnis.ok
    assert gepruefte(tmp_path, urteil.format(2), aspec).befunde == [
        "OpenFastTrace meldet Lücken in der Nachweiskette (Bericht siehe oben)"
    ]


# [utest~test_genau_zehn_ohne_grund~1->req~ABN-0018~1]
def test_genau_zehn_ohne_grund(git_repo):
    nummern = range(1, 11)
    git_repo.schreibe(SPEZIFIKATION, spec_md(*(anforderung_neu(f"req~SAF-{n:04}~1", "A") for n in nummern)))
    git_repo.commit()
    freigegeben(git_repo)
    neu = lies(*(anforderung_neu(f"req~SAF-{n:04}~2", "A", aussage="Neu.") for n in nummern))
    hinweis = pruefung.hinweis_ohne_grund(
        pruefung.stand.git_lauf(git_repo.wurzel), freigaben.lies(git_repo.wurzel / "freigaben"), neu
    )
    assert hinweis.startswith("10 Anforderungen seit baseline/1.0 geändert") and "SAF-0009, SAF-0010 – das" in hinweis


# [utest~test_pruefung_mit_vorgegebenem_tag_und_git~1->req~KLA-0005~1]
def test_pruefung_mit_vorgegebenem_tag_und_git(tmp_path):
    """Der Tag für die Fristen und der Zugang zu Git kommen von außen; ohne Abschnitte keine Teilprüfung."""
    (tmp_path / "openspec/specs").mkdir(parents=True)
    leer = "<specdocument/>"
    aufrufe: list[list[str]] = []

    def git(args: list[str]) -> subprocess.CompletedProcess:
        aufrufe.append(args)
        return lauf("")

    def pruefe(**angaben) -> pruefung.Ergebnis:
        return pruefung.pruefe_projekt(tmp_path, lambda args: lauf(leer if "aspec" in args else "ok - 0 total"), git, **angaben)

    assert pruefe() == pruefung.Ergebnis(0, [], "ok - 0 total") and pruefe().ok and aufrufe
    (tmp_path / "nachweis.toml").write_text('[klaerungen]\ndatei = "k.md"\n', encoding="utf-8")
    (tmp_path / "k.md").write_text(KLAERUNGEN + "| K-1 | Frage | ? | | Wir | 2027-01-15 | offen | |\n", encoding="utf-8")
    assert pruefe(heute=HEUTE).hinweise == []
    text = "Klärungsliste: 1 offener Punkt mit verstrichener Frist – K-1 überfällig seit 15.01.2027 (Wir)."
    assert pruefe(heute=HEUTE + dt.timedelta(1)).hinweise == [text]
    (tmp_path / "nachweis.toml").write_text('[klaerungen]\ndatei = "fehlt.md"\n', encoding="utf-8")
    ergebnis = pruefe(heute=HEUTE)
    assert (ergebnis.befunde, ergebnis.hinweise) == ([f"{(tmp_path / 'fehlt.md').as_posix()}:0: Klärungsliste nicht gefunden"], [])


# [utest~test_annahmen_je_baseline~1->req~KLA-0010~1]
def test_annahmen_je_baseline(git_repo, monkeypatch):
    """Die älteste Baseline zuerst; eine Baseline ohne Klärungsliste oder ohne gültige Freigabe zählt nicht."""
    zeile = "| {} | Annahme | So. | | Wir | | offen | |\n"
    git_repo.schreibe("nachweis.toml", '[klaerungen]\ndatei = "k.md"\n')
    for i, nummern in enumerate(((), ("K-1",), ("K-1", "K-2"), ("K-1", "K-2", "K-3"))):
        if nummern:
            git_repo.schreibe("k.md", KLAERUNGEN + "".join(zeile.format(n) for n in nummern))
        monkeypatch.setenv("GIT_COMMITTER_DATE", f"2026-12-0{i + 1}T10:00:00+01:00")
        git_repo.commit()
        freigegeben(git_repo, f"baseline/{i}.0") if i < 3 else git_repo.tag("baseline/3.0")
    konfig = pruefung.lies_konfiguration(git_repo.wurzel)
    git = pruefung.stand.git_lauf(git_repo.wurzel)
    befunde, hinweise = pruefung.pruefe_klaerungen(
        git_repo.wurzel, konfig, [], set(), git, freigaben.lies(git_repo.wurzel / "freigaben"), HEUTE
    )
    assert befunde == [] and [h.split(" – ")[0] for h in hinweise] == [
        f"Klärungsliste: Annahme K-{i} ist mit der Freigabe von baseline/{i}.0 bestätigt" for i in (1, 2)
    ]
