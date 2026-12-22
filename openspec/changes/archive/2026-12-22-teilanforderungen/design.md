# Design

## Context

Anforderungen stehen in `openspec/specs/<faehigkeit>/spec.md`, je Block eine Kennung `req~KÜRZEL-NNNN~N` und
Feldzeilen vor dem ersten Szenario (`Verbindlichkeit:`, `Sichtbarkeit:`, `Kundenkennung:`, `Needs:`). Die
Nachweiskette prüft OpenFastTrace 4.12.1 (`oft.py`, feste Version mit Prüfsumme); `nachweis` reicht ihm die
Spezifikationen und eine erzeugte Datei mit den Verweisen aus manuellen Nachweisen (`pruefung.trace_quellen`).
Ergebnisse je Anforderung berechnet `matrix.py`; das ungünstigste Ergebnis über mehrere Anforderungen gibt es
schon je Kennung des Kundendokuments (`kundendokument.py`).

Issue #15 und der Kommentar vom 17.12.2026 legen fest: feste Feldzeile `Teil von:` mit genau einer Kennung samt
Revision, feste Kennungen und Gliederungsnummer nur als Anzeige, Ergebnis der Oberanforderung als ungünstigstes
ihrer Teile, Prüfungen auf Format, unbekannte Oberanforderung, alte Revision und Kreis, eingerückte Darstellung,
freiwillig, Version 1.9.0.

## Goals / Non-Goals

**Goals**

- Eine Vorgabe aus mehreren Teilen wird zu einer Oberanforderung mit Teilanforderungen, jede für sich prüfbar.
- Man sieht in jedem Dokument, was zusammengehört und welcher Teil fehlt.
- Ändert sich die Bedeutung der Oberanforderung, muss jemand die Zerlegung ansehen, bevor die Prüfung besteht.
- Die Nachweiskette bleibt bei OpenFastTrace; `nachweis` baut keine zweite.

**Non-Goals**

- Gliederungsnummern als Kennung, Vererbung von Kundenkennungen, Teile über Spezifikationen hinweg, eine Grenze der
  Tiefe im Werkzeug (proposal.md).

## Decisions

### 1. Feldzeile `Teil von:` mit Kennung in Backticks

```markdown
### Requirement: Hellgrau
`req~FNC-0011~1`

Verbindlichkeit: MUST

Teil von: `req~FNC-0010~1`

Das Auto ist in Hellgrau lieferbar.

Needs: impl, utest
```

- *Name und Form* sind am 17.12.2026 festgelegt: eine feste Feldzeile wie `Verbindlichkeit:` und
  `Kundenkennung:`, höchstens eine je Anforderung, genau eine Kennung mit Revision, sonst nichts.
- *Backticks um die Kennung:* GitHub-Markdown liest einzelne Tilden als Durchstreichung; ohne Backticks erschiene
  `req~FNC-0010~1` im Repository teils durchgestrichen. Mit Backticks sieht die Zeile aus wie die Kennungszeile.
  Eine Schreibweise ohne Backticks ist ein Befund mit Hinweis – eine einzige Form ist für Skripte einfacher.
- *Nicht die eigene Kennung:* `kennungen.lies_anforderungen` zählt heute jede Kennung in Backticks im Block als
  Kennung der Anforderung. Die Zeile `Teil von:` wird davon ausgenommen. OpenFastTrace liest eine solche Zeile
  nicht als eigenes Element (Versuch in Entscheidung 2).
- *Revision der Teilanforderung:* Eine geänderte Zeile `Teil von:` ändert die Bedeutung des Teils nicht und
  erhöht seine Revision nicht, wie `Kundenkennung:`. Weil sie zum Text gehört, führt das nächste
  Freigabedokument den Teil unter „Text geändert, Revision gleich“ (`ABN-0004`).
- *Verworfen:* OpenFastTraces eigene Schreibweise `Covers:` in der Spezifikation. Sie ist ein Fachwort des
  Werkzeugs, verlangt eine Liste und widerspricht der Entscheidung für `Teil von:`. Eine Zeile `Covers:` in einer
  Anforderung ist deshalb ein Befund: eine Schreibweise, nicht zwei.

### 2. Nachweiskette über OpenFastTrace, Anforderung deckt Anforderung

**Versuch mit OpenFastTrace 4.12.1** (Windows, Programm aus dem Zwischenspeicher von `nachweis`), Oberanforderung
`req~FNC-0010~1` mit `Needs: req`, Teile `FNC-0011` und `FNC-0012` mit `Needs: impl, utest`:

| Fall | Ergebnis von `oft trace` |
|---|---|
| Teile mit `Covers:` (Liste) auf `req~FNC-0010~1`, alles belegt | `ok - 7 total`; Oberanforderung „covered shallow ← req~FNC-0011~1“ |
| ein Teil ohne Test | Teil „not ok“, Oberanforderung „not ok (transitive)“: tiefe Abdeckung wirkt |
| Oberanforderung auf Revision 2, Teile zeigen auf 1 | „outdated coverage“ an der Oberanforderung, „outdated“ an jedem Teil |
| Kreis (Oberanforderung deckt auch einen Teil) | „unwanted coverage“, `not ok`; kein eigener Hinweis auf einen Kreis |
| nur `Teil von: req~…~1` in der Spezifikation | Oberanforderung `-req`, `not ok` – OpenFastTrace kennt die Zeile nicht |
| erzeugte Verweisdatei `[req~FNC-0011~1->req~FNC-0010~1]` | doppelte Kennung („has 1 duplicate“), Umsetzung „ambiguous“ – unbrauchbar |
| einzeilig `Covers: req~FNC-0010~1` und `` Covers: `req~FNC-0010~1` `` | wie die Liste, `ok - 7 total`, Zeilennummern unverändert |
| `` Teil von: `req~FNC-0010~1` `` mit Backticks | kein zusätzliches Element, Oberanforderung `-req` |

**Entscheidung:** Die Verknüpfung läuft über OpenFastTrace als Abdeckung einer Anforderung durch eine
Anforderung. `nachweis` übergibt OpenFastTrace statt des Ordners der Spezifikationen eine temporäre Kopie, in der
jede Zeile `Teil von:` mit `Covers:` beginnt – in derselben Zeile, sodass jede Zeilennummer stimmt. Im Ergebnis
führt `nachweis` die Pfade der Kopie auf die Spezifikation im Projekt zurück (`vergleiche_eingelesen`, Bericht).
Das Arbeitsverzeichnis bleibt unberührt.

- *Warum OpenFastTrace:* Es liefert die tiefe Abdeckung (ein Teil ohne Test macht die Oberanforderung lückenhaft),
  erkennt Verweise auf eine alte Revision und zeigt beides im Bericht, den Projekte schon lesen. Eine zweite
  Kette in `nachweis` würde das nachbauen.
- *Verworfen – eigener Artefakttyp* für Oberanforderungen (etwa `feat~…`): Die Kennung einer Anforderung würde
  sich ändern, sobald sie Teile bekommt. Feste Kennungen sind gesetzt.
- *Verworfen – erzeugte Verweisdatei* wie bei manuellen Nachweisen: doppelte Kennungen (Versuch).
- *Verworfen – nur `nachweis`, ohne OpenFastTrace:* Die Oberanforderung bräuchte eine Sonderrolle in der Kette, und
  der Bericht von OpenFastTrace zeigte keinen Zusammenhang.
- *Risiko:* Die einzeilige Form `Covers: …` ist in OpenFastTrace nicht beschrieben, aber in 4.12.1 verlässlich.
  Die Version ist fest; ein Test mit dem echten OpenFastTrace sichert das Verhalten bei jedem Versionswechsel ab
  (`TEI-0005`, `itest`). Ändert es sich, schreibt die Kopie die Listenform und rechnet Zeilennummern um.
- *Kreis:* OpenFastTrace meldet ihn nur als „unwanted coverage“. `nachweis` prüft ihn selbst und nennt beide
  Anforderungen (`TEI-0002`).

### 3. Die Oberanforderung verlangt `req`

- Die Needs-Zeile sagt, was eine Anforderung belegen muss. Für eine Oberanforderung sind das ihre Teile:
  `Needs: req` – in OpenFastTrace heißt das „Abdeckung durch Anforderungen“. Weitere Arten wahlweise, etwa
  `Needs: req, utest` für einen Test „genau diese drei Farbtöne, kein weiterer“.
- `pruefen` meldet Teile ohne `req` an der Oberanforderung (OpenFastTrace sagte nur „unwanted coverage“) und
  `req` ohne Teile, beide mit Datei und Zeile.
- *Verworfen:* `req` automatisch ergänzen. Die Needs-Zeile sagte dann nicht mehr, was belegt sein muss.
- *Verworfen:* Oberanforderung ohne Needs-Zeile. Jede Anforderung hat eine (`KET-0001`).
- In Dokumenten heißt die Nachweisart `req` „Teilanforderungen“.

### 4. Ergebnis der Oberanforderung

- Das ungünstigste aus den Ergebnissen ihrer Teile und ihren eigenen Belegen, in der Reihenfolge nicht erfüllt,
  nicht geprüft, erfüllt – wie je Kennung des Kundendokuments.
- **Optionale und begründete Teile halten nicht offen:** Ein Teil mit dem Ergebnis „optional“ (`MAY` ohne
  Umsetzung) oder „begründet nicht umgesetzt“ (`SHOULD` mit Begründung) zählt für die Oberanforderung nicht.
  Haben alle Teile ein solches Ergebnis, übernimmt sie das ungünstigere: „begründet nicht umgesetzt“ vor
  „optional“.
- **Ausnahmen in der Kette:** OpenFastTrace meldet die Oberanforderung eines nicht umgesetzten optionalen Teils als
  transitiven Mangel. `pruefung.ausnahmen` zählt sie dann ebenfalls als Ausnahme, damit `bewerte_trace` die Zahl
  der Mängel mit der Zahl der Ausnahmen vergleichen kann (`KET-0006`). Jeder andere transitive Mangel zählt.
- **Mehrere Ebenen:** Das Ergebnis eines Teils, der selbst Teile hat, ist schon zusammengefasst; die Rechnung
  läuft von unten nach oben.

### 5. Verbindlichkeit der Teile ist frei

- Ein Teil darf schwächer verbindlich sein als seine Oberanforderung (`MUST` mit einem Teil `MAY`: „auf Wunsch auch
  mattgrau“) und auch stärker (`SHOULD` mit einem Teil `MUST`). Entscheidung 4 regelt, wie das Ergebnis dann
  aussieht.
- *Verworfen:* Teile mindestens so verbindlich wie die Oberanforderung. Das verbietet den häufigen Fall „alles
  Pflicht, eine Variante optional“ und zwänge ihn zurück in eine eigene Anforderung ohne Zusammenhang.

### 6. Gleiche Spezifikation, gleiche Sichtbarkeit

- **Dieselbe `spec.md`:** Ein Änderungsvorschlag, der die Oberanforderung ändert, sieht ihre Teile im selben
  Abschnitt und ändert sie mit. Teile über Fähigkeiten hinweg machen die Zerlegung schwer überschaubar.
- **Dieselbe Sichtbarkeit:** Ein interner Teil unter einer Anforderung für den Kunden machte deren Ergebnis im
  Auszug für den Kunden unerklärlich; ein Teil für den Kunden unter einer internen Oberanforderung hinge im Auszug
  in der Luft.
- Beides ist ein Befund mit Datei und Zeile.
- Ein **anderes Kürzel** ist erlaubt (`SAF-0005` als Teil von `FNC-0010`). Gruppieren die Dokumente nach Bereich,
  steht der Teil unter seiner Oberanforderung in deren Gruppe; seine Merkmalszeile nennt seinen Bereich.

### 7. Tiefe

- Das Werkzeug begrenzt die Tiefe nicht; ein Kreis ist ein Befund. Die Konventionen empfehlen höchstens drei
  Ebenen: Darüber wird die Einrückung unlesbar, und meist steckt dann ein eigenes Thema in der Zerlegung.

### 8. Revision im Verweis und geänderte Zerlegung

- Die Zeile `Teil von:` nennt die Revision. Steigt die Revision der Oberanforderung, meldet `pruefen` jeden Teil
  mit alter Revision (OpenFastTrace: „outdated“; `nachweis` nennt genannte und gültige Revision im Klartext) und
  scheitert, bis jeder Teil nachgezogen ist. Das ist gewollt: Wer die Bedeutung der Oberanforderung ändert, sieht
  jede Teilanforderung an.
- Kommt ein Teil hinzu oder fällt einer weg, ändert sich meist die Bedeutung der Oberanforderung, und ihre
  Revision sollte steigen. Erzwingen kann das Werkzeug es nicht, denn ob die Bedeutung sich ändert, ist eine
  Frage des Inhalts. Es macht den Fall aber sichtbar: Das Freigabedokument führt eine Oberanforderung, deren Teile
  sich seit der vorigen Baseline geändert haben, ohne dass ihre Revision stieg, unter „Text geändert, Revision
  gleich“ mit den hinzugekommenen und weggefallenen Teilen (`TEI-0008`). Wer freigibt, sieht es.
- *Verworfen:* ein Befund für eine geänderte Zerlegung ohne neue Revision. Eine Umsortierung oder ein Teil, der
  nur präzisiert, braucht keine neue Revision.

### 9. Darstellung

- **Freigabedokument und Prüfzeugnis:** Teile stehen eingerückt unmittelbar unter ihrer Oberanforderung, in der
  Reihenfolge der Spezifikation. Davor eine Gliederungsnummer je Gruppe des Dokuments (Bereich oder Fähigkeit):
  Anforderungen ohne Oberanforderung zählen 1, 2, 3, Teile 3.1, 3.2, deren Teile 3.1.1. Die Merkmalszeile der
  Oberanforderung nennt „Teile FNC-0011, FNC-0012“, die eines Teils „Teil von FNC-0010“.
- **Übersicht des Prüfzeugnisses:** Die Oberanforderung mit ihrem zusammengefassten Ergebnis, darunter eingerückt
  jeder Teil mit seinem eigenen.
- **Nachweismatrix:** In der PDF die Gliederungsnummer vor der Kennung, Teile eingerückt und unmittelbar nach ihrer
  Oberanforderung. In der CSV dieselbe Reihenfolge und hinten die Spalte „Teil von“ mit der Kennung samt Revision
  (`req~FNC-0010~1`). Die Gliederungsnummer steht nicht in der CSV: Sie verschiebt sich, eine Auswertung soll sich
  auf die Kennung stützen.
- **Abnahmeprotokoll:** unverändert. Eine Oberanforderung mit offenem Teil ist selbst nicht erfüllt oder nicht
  geprüft und steht wie heute unter den offenen Punkten, neben dem Teil.
- **Ohne Teilanforderungen** keine Gliederungsnummern und keine Einrückung: Bestehende Projekte sehen ihre
  Dokumente wie bisher.

### 10. Bericht in Formatversion 4

- Neu `anforderungen[].teil_von`: die Kennung der Oberanforderung mit Revision, wie in der Zeile, oder `null`.
- Keine Gliederungsnummer im Bericht: Sie ist abgeleitet und verschiebt sich; wer sie braucht, rechnet sie aus
  `teil_von` und der Reihenfolge.
- `sichte` liest die Formatversionen 1 bis 4 und nennt bei einem offenen Teil „Teil von FNC-0010“.
- Wie beim Schritt auf Formatversion 3 in 1.6.0: Ein neues Pflichtfeld heißt eine neue Formatversion, damit
  `sichte` jede Version nach ihren eigenen Feldern prüft.

### 11. Kundenkennung

- Keine Vererbung: Die Oberanforderung trägt die Kennung des Kapitels (`2.3.2`), ihre Teile auf Wunsch die der
  Unterpunkte. Das Ergebnis je Kundenkennung ist schon heute das ungünstigste der aufgreifenden Anforderungen; weil
  das Ergebnis der Oberanforderung ihre Teile einschließt, ist `2.3.2` erst erfüllt, wenn alle Teile es sind.

### 12. Version

Neu sind eine Feldzeile, Prüfungen, die nur mit dieser Zeile greifen, und eine Spalte hinten in der CSV. Der
Bericht steigt auf Formatversion 4 wie in 1.6.0 auf 3. Ohne Zeile `Teil von:` ändert sich für ein Projekt nichts
außer dem Feld `teil_von` (`null`) im Bericht. Das ist eine Nebenversion: 1.9.0.

## Risks / Trade-offs

- **Undokumentierte Form von `Covers:`** (Entscheidung 2): abgesichert durch die feste Version und einen Test mit
  dem echten OpenFastTrace.
- **Kopie der Spezifikationen bei jeder Prüfung:** Bei hunderten Anforderungen sind das wenige Dateien; die Kopie
  entsteht nur, wenn eine Zeile `Teil von:` vorkommt.
- **Gliederungsnummern verschieben sich:** gewollt; wer auf eine Anforderung verweist, nennt die Kennung.
- **Pflicht zum Nachziehen der Teile:** Eine neue Revision der Oberanforderung macht die Prüfung rot, bis jeder
  Teil angepasst ist. Das kostet bei zehn Teilen zehn Zeilen und ist der Zweck.

## Open Questions

Keine. Entschieden am 22.12.2026, jeweils wie empfohlen: Verbindlichkeit der Teile frei (Entscheidung 5), Tiefe
unbegrenzt mit Empfehlung (7), gleiche Spezifikation und Sichtbarkeit (6), `Needs: req` ausdrücklich (3), Backticks
Pflicht (1), geänderte Zerlegung sichtbar statt Befund (8), Formatversion 4 (10).
