"""Genaue Tests zu ``kennungen``: ganze Ergebnisse statt Stichproben und Befunde im Wortlaut samt der Zeile, auf die sie
zeigen. Abgeleitet aus Mutanten, die kein anderer Test bemerkt hat (#24)."""

from dataclasses import replace
from pathlib import Path

import pytest

from hilfen import anforderung_neu, spec_md
from nachweis import kennungen
from nachweis.kennungen import Szenario, Teile

DATEI = Path("openspec/specs/logger/spec.md")
ANDERE = Path("openspec/specs/farben/spec.md")
OBER = "req~o~1"


def lies(*bloecke: str, datei: Path = DATEI) -> list[kennungen.Anforderung]:
    return kennungen.lies_anforderungen(spec_md(*bloecke), datei)


def gemeldet(*bloecke: str) -> list[tuple[str, str]]:
    """(Zeile der Spezifikation, auf die der Befund zeigt; sein Text)."""
    zeilen = spec_md(*bloecke).splitlines()
    befunde = kennungen.pruefe(lies(*bloecke))
    assert {b.datei for b in befunde} <= {DATEI}
    return [(zeilen[b.zeile - 1], b.text) for b in befunde]


# ---------------------------------------------------------------- Lesen

TEXT = """\
  Eingerückt steht `MUST` in `Backticks`.\x20\x20
  Verbindlichkeit:  MUST  NOT
Sichtbarkeit: intern
Kundenkennung: K-1, ,  Kap.  4
Kundenkennung: K-1
Teil von: `req~o~1`
Änderungsgrund: erster  Grund
  zweite Zeile
Needs: impl, , utest
Änderungsgrund: zweiter
~~~
Needs: demo
Verbindlichkeit: MAY
~~~
Nach dem Block.



Needs: meas
Ende X

#### Scenario: Erstes
- **GIVEN** a
* when:  b\x20\x20
  freier Text

```
- **WHEN** im Block
```
#### Zweites
- __Then__ c
Änderungsgrund: Text
"""


# [utest~test_anforderung_zerlegt~1->req~KET-0007~2, req~KET-0008~1, req~KUN-0001~1, req~TEI-0001~1, req~ABN-0014~1]
def test_anforderung_zerlegt():
    assert kennungen.zerlege(TEXT) == Teile(
        verbindlichkeit=("MUST NOT",),
        sichtbarkeit=("intern",),
        kundenkennung=("K-1", "", "Kap. 4", "K-1"),
        teil_von=("`req~o~1`",),
        aenderungsgrund=("erster Grund zweite Zeile", "zweiter"),
        needs=("impl", "utest", "meas"),
        aussage=(
            "  Eingerückt steht `MUST` in `Backticks`.\n~~~\nNeeds: demo\nVerbindlichkeit: MAY\n~~~\nNach dem Block.\n\nEnde X"
        ),
        pruefbar="  Eingerückt steht  in .  \nNach dem Block.\n\n\n\nEnde X\n",
        szenarien=(
            Szenario("Erstes", (
                ("GIVEN", "a"), ("WHEN", "b"), ("", "freier Text"), ("", "```"), ("", "- **WHEN** im Block"), ("", "```"),
            )),
            Szenario("Zweites", (("THEN", "c"), ("", "Änderungsgrund: Text"))),
        ),
    )


# [utest~test_bilder_einer_zeile~1->req~ABN-0004~4]
@pytest.mark.parametrize("zeile, bild, andere", [
    ("  ![Start](a.png) ", kennungen.Bild("Start", "a.png"), ()),
    ("![Start]()", kennungen.Bild("Start", ""), ()),
    ("`![x](y)` dann ![Start](a.png) dazu", None, ("![Start](a.png)",)),
    ("![Start](a.png)![Ende][ziel]", None, ("![Start](a.png)", "![Start](a.png)![Ende][ziel]")),
])
def test_bilder_einer_zeile(zeile, bild, andere):
    """Code davor verschiebt nichts, und gleich hinter einem Bild fällt ein falsch geschriebenes auf."""
    assert kennungen.bilder_in(zeile) == (bild, andere)


# [utest~test_code_in_der_bildbeschreibung~1->req~KET-0007~2]
def test_code_in_der_bildbeschreibung():
    """Ein Schlüsselwort in Backticks ist erlaubt, auch in der Beschreibung eines Bilds."""
    teile = kennungen.zerlege("![Taste `MUST` drücken](a.png)")
    assert teile.pruefbar == "Taste  drücken" and "Taste `MUST` drücken" in teile.aussage


# [utest~test_block_ohne_felder~1->req~ABN-0004~4]
def test_block_ohne_felder():
    """Weg sind nur Felder vor dem ersten Szenario; in einem Codeblock beginnt weder ein Feld noch ein Szenario."""
    bleibt = "```\nÄnderungsgrund: a\n#### Scenario: im Block\n```\n"
    ende = "Danach.\n\n#### Scenario: S\nÄnderungsgrund: b\nCovers: c\n```\nCovers: d\n```\n- **THEN** e"
    text = f"Änderungsgrund: weg\n  auch weg\n\n{bleibt}  Covers: weg\nÄnderungsgrund: weg\n~~~\nText\n~~~\n{ende}"
    assert kennungen.ohne_felder(text, (kennungen.FELD_COVERS,)) == f"\n{bleibt}~~~\nText\n~~~\n{ende}"
    assert kennungen.ohne_felder(text) == f"\n{bleibt}  Covers: weg\n~~~\nText\n~~~\n{ende}"


# [utest~test_block_im_wortlaut_mit_zeilennummern~1->req~TEI-0001~1, req~ABN-0014~1]
def test_block_im_wortlaut_mit_zeilennummern():
    """Einzug bleibt, Leerraum am Zeilenende und die Zeile mit der Kennung nicht; Zeilennummern zählen ab 1."""
    text = (
        "Vorspann `req~fremd~1`\n### Requirement:  Ein  Titel \n\n  Einzug.  \n`req~a~1`\n  Teil von: `req~o~1`  \n\n\n\n"
        "  Covers: `req~p~1`  \n  Änderungsgrund: K-1  \n  weiter  \n\n  Needs: impl  \n```\n  Code  \n```\nEnde X\n\n"
        "### Requirement: Zwei\n`req~b~2` `req~c~3`\n#### Scenario: S\n- a\nÄnderungsgrund: b\nTeil von: c\n## Anhang\n"
        "`req~fremd~1`\n"
    )
    a, b = kennungen.lies_anforderungen(text, DATEI)
    assert a == kennungen.Anforderung(
        DATEI, 2, "Ein  Titel", ("req~a~1",), True,
        "  Einzug.\n  Teil von: `req~o~1`\n\n  Covers: `req~p~1`\n  Änderungsgrund: K-1\n  weiter\n\n  Needs: impl\n```\n"
        "  Code  \n```\nEnde X",
        zeilen_teil_von=(6,), zeilen_covers=(10,), zeilen_grund=((11, 12),),
    )
    szenario = "#### Scenario: S\n- a\nÄnderungsgrund: b\nTeil von: c"  # im Szenario ist beides gewöhnlicher Text
    assert b == kennungen.Anforderung(DATEI, 20, "Zwei", ("req~b~2", "req~c~3"), False, szenario)


def test_kurze_schreibweisen():
    assert [kennungen.anzahl_text(n) for n in (0, 1, 2)] == ["0 Anforderungen", "1 Anforderung", "2 Anforderungen"]
    assert [kennungen.kurzname(k) for k in ("req~A-1~2", "req~A-1", "A-1")] == ["A-1"] * 3


# ---------------------------------------------------------------- Befunde zu einer Anforderung


# [utest~test_befunde_zu_den_feldern_im_wortlaut~1->req~KET-0007~2, req~KET-0008~1, req~KUN-0001~1, req~ABN-0020~1]
@pytest.mark.parametrize("felder, texte", [
    ({"stufe": "MUST\nVerbindlichkeit: COULD"}, [
        "Anforderung „A“: mehrere Zeilen Verbindlichkeit (MUST, COULD); erlaubt ist genau eine",
        "Anforderung „A“: Verbindlichkeit „COULD“ ist unbekannt; erlaubt sind MUST, SHOULD, MAY",
    ]),
    ({"aussage": "Es SHALL und MAY, es SHALL.\n\n`MUST` nicht."}, [
        f"Anforderung „A“: die Aussage enthält das Schlüsselwort {wort}; es gehört nur in die Zeile Verbindlichkeit (als Wort "
        "im Text in Backticks setzen)" for wort in ("MAY", "SHALL")
    ]),
    ({"stufe": "MUST NOT"}, [
        "Anforderung „A“: Verbindlichkeit „MUST NOT“ gibt es seit 1.13.0 nicht mehr: als MUST schreiben und die Aussage "
        "umkehren („nur …“, „erst wenn …“ oder „kein …“). Nicht nur das Wort austauschen, sonst wird aus dem Verbot eine "
        "Pflicht",
    ]),
    ({"sichtbarkeit": "intern\nSichtbarkeit: geheim"}, [
        "Anforderung „A“: mehrere Zeilen Sichtbarkeit (intern, geheim); erlaubt ist höchstens eine",
        "Anforderung „A“: Sichtbarkeit „geheim“ ist unbekannt; erlaubt ist nur „intern“",
    ]),
    ({"kundenkennung": ("K-1, K-2, ", "K-1"), "sichtbarkeit": "intern"}, [
        "Anforderung „A“ (a): leere Kundenkennung in der Zeile Kundenkennung",
        "Anforderung „A“ (a): Kundenkennung K-1 ist mehrfach genannt",
        "Anforderung „A“ (a): Kundenkennung und „Sichtbarkeit: intern“ schließen sich aus – eine Anforderung mit Bezug zum "
        "Kundendokument gehört in jeden Auszug für den Kunden",
    ]),
])
def test_befunde_zu_den_feldern_im_wortlaut(felder, texte):
    assert gemeldet(anforderung_neu("req~a~1", "A", **felder)) == [("### Requirement: A", t) for t in texte]


# [utest~test_befunde_zum_aenderungsgrund_im_wortlaut~1->req~ABN-0020~1]
def test_befunde_zum_aenderungsgrund_im_wortlaut():
    fehlt = (
        "Anforderung „A“ (a): die Aussage fehlt; nach dem Änderungsgrund soll eine Leerzeile stehen, sonst zählt der folgende "
        "Text zu ihm"
    )
    leer = "Anforderung „A“ (a): hinter „Änderungsgrund:“ steht kein Text"
    block = anforderung_neu("req~a~1", "A", aussage="Änderungsgrund: \n\nÄnderungsgrund: K-1\n\nÄnderungsgrund: K-2\nText.")
    assert gemeldet(block) == [("Änderungsgrund: ", leer), ("Änderungsgrund: K-2", fehlt)]
    for aussage in ("", "Änderungsgrund: K-1\n\nText."):
        assert gemeldet(anforderung_neu("req~a~1", "A", aussage=aussage)) == []
    [a] = lies(block)
    ohne = kennungen.pruefe([replace(a, zeilen_grund=())])
    assert [(b.zeile, b.text) for b in ohne] == [(a.zeile, leer), (a.zeile, fehlt)]


# [utest~test_befunde_zu_kennung_und_needs_im_wortlaut~1->req~KET-0001~1, req~KET-0002~1, req~KET-0003~1]
def test_befunde_zu_kennung_und_needs_im_wortlaut():
    zwei = "### Requirement: Zwei\n`req~b~1` `req~c~1`\n\nVerbindlichkeit: MUST\n\nText.\n"
    ohne = "### Requirement: Ohne\nVerbindlichkeit: MUST\n\nText.\n\nNeeds: impl\n"
    assert gemeldet(zwei, ohne) == [
        ("### Requirement: Zwei", "Anforderung „Zwei“ hat mehrere Kennungen: req~b~1, req~c~1"),
        ("### Requirement: Zwei", "Anforderung „Zwei“ hat keine Needs-Zeile"),
        ("### Requirement: Ohne", "Anforderung „Ohne“ hat keine OpenFastTrace-Kennung"),
    ]
    n = anforderung_neu
    alle = lies(n("req~x~1", "X"), n("req~b~1", "B")) + lies(n("req~b~2", "B2"), n("req~a~1", "A"), datei=ANDERE)
    alle += lies(n("req~a~1", "A2"))
    x, b, b2, a, a2 = alle
    assert [str(f) for f in kennungen.pruefe(alle)] == [
        f"{ANDERE.as_posix()}:{a.zeile}: Kennung req~a ist mehrfach vergeben: "
        f"{ANDERE.as_posix()}:{a.zeile}, {DATEI.as_posix()}:{a2.zeile}",
        f"{DATEI.as_posix()}:{b.zeile}: Kennung req~b ist mehrfach vergeben: "
        f"{DATEI.as_posix()}:{b.zeile}, {ANDERE.as_posix()}:{b2.zeile}",
    ]


# ---------------------------------------------------------------- Befunde zur Zerlegung


def teil(name: str, von: str = OBER, **felder) -> str:
    return anforderung_neu(f"req~{name}~1", name.upper(), teil_von=von, **felder)


def ober(**felder) -> str:
    return anforderung_neu("req~o~1", "O", **{"needs": "req", **felder})


# [utest~test_befunde_zur_zeile_teil_von_im_wortlaut~1->req~TEI-0002~1]
def test_befunde_zur_zeile_teil_von_im_wortlaut():
    beispiel = "Teil von: `req~FNC-0010~1`"
    a = teil("a").replace(f"Teil von: `{OBER}`", f"Teil von: `{OBER}`\nTeil von: o\nTeil von: req~o~1\nCovers: x\nCovers: y")
    covers = (
        f"Anforderung „A“ (a): die Zeile „Covers:“ gehört nicht in eine Anforderung; eine Teilanforderung nennt ihre "
        f"Oberanforderung so: {beispiel}"
    )
    texte = [
        ("Covers: x", covers), ("Covers: y", covers),
        ("Teil von: o", "Anforderung „A“ (a): mehrere Zeilen „Teil von:“; erlaubt ist höchstens eine"),
        ("Teil von: o", "Anforderung „A“ (a): die Zeile „Teil von:“ nennt nicht genau eine Kennung mit Revision in Backticks "
         f"(„o“); richtig ist etwa: {beispiel}"),
        ("Teil von: req~o~1", "Anforderung „A“ (a): in der Zeile „Teil von:“ steht die Kennung ohne Backticks; richtig ist: "
         "Teil von: `req~o~1`"),
    ]
    assert gemeldet(ober(), a) == texte
    o, a = lies(ober(), a)
    ohne = kennungen.pruefe([o, replace(a, zeilen_teil_von=())])
    assert [(b.zeile, b.text) for b in ohne[2:]] == [(a.zeile, t) for _, t in texte[2:]], "ohne Zeilennummern: die Überschrift"


# [utest~test_befunde_zur_zerlegung_im_wortlaut~1->req~TEI-0002~1, req~TEI-0003~1, req~TEI-0004~1]
def test_befunde_zur_zerlegung_im_wortlaut():
    bloecke = (
        ober(needs="impl"), teil("a", von="req~fehlt~1"), teil("b", von="req~o~7", sichtbarkeit="intern"),
        teil("c").replace("`req~c~1`", "`req~c~1` `req~d~1`"), anforderung_neu("req~e~1", "E", needs="req"),
    )
    assert gemeldet(*bloecke) == [
        ("### Requirement: C", "Anforderung „C“ hat mehrere Kennungen: req~c~1, req~d~1"),
        ("Teil von: `req~fehlt~1`", "Anforderung „A“ (a): die Oberanforderung fehlt aus der Zeile „Teil von:“ gibt es nicht"),
        ("Teil von: `req~o~7`", "Anforderung „B“ (b): andere Sichtbarkeit als die Oberanforderung o – beide sind intern oder "
         "beide für den Kunden bestimmt"),
        ("Teil von: `req~o~7`", "Anforderung „B“ (b): die Zeile „Teil von:“ nennt o in Revision 7, gültig ist Revision 1 – "
         "prüfen, ob der Teil noch passt, dann den Verweis anpassen"),
        ("### Requirement: O", "Anforderung „O“ (o) hat Teilanforderungen (b, „C“), aber ihre Needs-Zeile nennt „req“ nicht"),
        ("### Requirement: E", "Anforderung „E“ (e) verlangt mit „req“ in der Needs-Zeile Teilanforderungen, aber keine "
         "Anforderung ist Teil von ihr"),
    ]


# [utest~test_oberanforderung_in_anderer_datei_im_wortlaut~1->req~TEI-0002~1]
def test_oberanforderung_in_anderer_datei_im_wortlaut():
    [o], [a] = lies(ober()), lies(teil("a"), datei=ANDERE)
    text = (
        "Anforderung „A“ (a): die Oberanforderung o steht in einer anderen Spezifikation "
        f"({DATEI.as_posix()}); Teil und Oberanforderung gehören in dieselbe spec.md"
    )
    assert kennungen.pruefe([o, a]) == [kennungen.Befund(ANDERE, a.zeilen_teil_von[0], text)]
    assert kennungen.pruefe([o, replace(a, zeilen_teil_von=())]) == [kennungen.Befund(ANDERE, a.zeile, text)]


# [utest~test_kreis_im_wortlaut~1->req~TEI-0002~1]
def test_kreis_im_wortlaut():
    kreis = (teil("a", von="req~b~1", needs="req"), teil("b", von="req~a~1", needs="req"))
    text = "Kreis in der Zerlegung: a ist Teil von b, b ist Teil von a"
    assert gemeldet(*kreis) == [("Teil von: `req~b~1`", text)]
    a, b = lies(*kreis)
    assert kennungen.pruefe([replace(a, zeilen_teil_von=()), b]) == [kennungen.Befund(DATEI, a.zeile, text)]
