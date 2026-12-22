# teilanforderungen Specification

## Purpose

Eine Vorgabe mit mehreren unabhängig prüfbaren Teilen – drei Farbtöne, vier Betriebsarten – wird in
Teilanforderungen zerlegt: jede mit eigener Kennung, eigenem Beleg und eigenem Ergebnis, zusammengehalten von
einer Oberanforderung, die der Auftraggeber wiedererkennt. Das Werkzeug prüft die Zerlegung, fasst die Ergebnisse
der Teile an der Oberanforderung zusammen und zeigt beide in den Dokumenten im Zusammenhang.

## Requirements

### Requirement: Feldzeile Teil von
`req~TEI-0001~1`

Verbindlichkeit: MUST

Eine Teilanforderung nennt ihre Oberanforderung vor dem ersten Szenario in der Feldzeile `Teil von:` mit genau einer Kennung samt Revision in Backticks; die Zeile gehört weder zur Aussage noch zu den eigenen Kennungen, ihre Änderung erhöht die Revision der Teilanforderung nicht, und eine Anforderung ohne diese Zeile ist keine Teilanforderung.

Needs: impl, utest

#### Scenario: Teilanforderung
- **WHEN** die Anforderung `FNC-0011` die Zeile `Teil von:` mit der Kennung von `FNC-0010` in Revision 1 trägt
- **THEN** ist `FNC-0011` eine Teilanforderung von `FNC-0010`, ihre eigene Kennung bleibt `FNC-0011`, und die Zeile steht nicht in ihrer Aussage

#### Scenario: Verweis nachgezogen
- **WHEN** in `FNC-0011` nur die Zeile `Teil von:` von Revision 1 auf Revision 2 der Oberanforderung geändert wird
- **THEN** verlangt die Prüfung keine höhere Revision von `FNC-0011`, und das nächste Freigabedokument führt sie unter „Text geändert, Revision gleich“

#### Scenario: Ohne Teilanforderungen
- **WHEN** keine Anforderung eine Zeile `Teil von:` trägt
- **THEN** zeigen Prüfung und Dokumente nichts davon, und im Bericht ist `teil_von` bei jeder Anforderung `null`

### Requirement: Prüfung der Zerlegung
`req~TEI-0002~1`

Verbindlichkeit: MUST

`python -m nachweis pruefen` meldet mit Datei und Zeile eine zweite Zeile `Teil von:`, einen Wert, der nicht genau eine Kennung in Backticks ist, eine unbekannte Oberanforderung, eine Oberanforderung in einer anderen Spezifikation oder mit anderer Sichtbarkeit, einen Kreis und eine Zeile `Covers:` in einer Anforderung, und scheitert.

Needs: impl, utest

#### Scenario: Zwei Kennungen
- **WHEN** die Zeile `Teil von:` einer Anforderung zwei Kennungen nennt
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile und Titel der Anforderung und scheitert

#### Scenario: Ohne Backticks
- **WHEN** die Kennung in der Zeile `Teil von:` ohne Backticks steht
- **THEN** meldet die Prüfung einen Befund, der die Schreibweise mit Backticks nennt, und scheitert

#### Scenario: Unbekannte Oberanforderung
- **WHEN** `FNC-0011` als Oberanforderung `FNC-0099` nennt und es keine Anforderung `FNC-0099` gibt
- **THEN** meldet die Prüfung einen Befund mit `FNC-0011` und `FNC-0099` und scheitert

#### Scenario: Andere Spezifikation
- **WHEN** die Oberanforderung von `FNC-0011` in einer anderen Datei `spec.md` steht als `FNC-0011`
- **THEN** meldet die Prüfung einen Befund, der beide Dateien nennt, und scheitert

#### Scenario: Andere Sichtbarkeit
- **WHEN** die Oberanforderung für den Kunden bestimmt ist und die Teilanforderung die Zeile `Sichtbarkeit: intern` trägt
- **THEN** meldet die Prüfung einen Befund und scheitert

#### Scenario: Kreis
- **WHEN** `FNC-0011` Teil von `FNC-0012` und `FNC-0012` Teil von `FNC-0011` ist
- **THEN** meldet die Prüfung einen Befund, der beide nennt, und scheitert

#### Scenario: Zeile Covers
- **WHEN** eine Anforderung eine Zeile `Covers:` enthält
- **THEN** meldet die Prüfung einen Befund, der stattdessen die Zeile `Teil von:` nennt, und scheitert

#### Scenario: Vier Ebenen
- **WHEN** eine Zerlegung vier Ebenen tief ist und sonst fehlerfrei
- **THEN** meldet die Prüfung zur Zerlegung keinen Befund

### Requirement: Revision im Verweis
`req~TEI-0003~1`

Verbindlichkeit: MUST

Nennt die Zeile `Teil von:` nicht die gültige Revision der Oberanforderung, meldet `python -m nachweis pruefen` das mit Datei, Zeile, genannter und gültiger Revision und scheitert; steigt die Revision einer Oberanforderung, wird so jede ihrer Teilanforderungen angesehen, bevor die Prüfung wieder besteht.

Needs: impl, utest

#### Scenario: Neue Revision der Oberanforderung
- **WHEN** `FNC-0010` von Revision 1 auf Revision 2 steigt und `FNC-0011` und `FNC-0012` in der Zeile `Teil von:` noch Revision 1 nennen
- **THEN** meldet die Prüfung beide Teilanforderungen mit Revision 1 und Revision 2 und scheitert

#### Scenario: Verweise angepasst
- **WHEN** beide Teilanforderungen Revision 2 nennen
- **THEN** meldet die Prüfung zur Revision der Oberanforderung keinen Befund

### Requirement: Nachweisart der Oberanforderung
`req~TEI-0004~1`

Verbindlichkeit: MUST

Eine Oberanforderung nennt in ihrer Needs-Zeile die Nachweisart `req`, die ihre Teilanforderungen belegen, und wahlweise weitere für eigene Belege; `python -m nachweis pruefen` meldet eine Anforderung mit Teilen ohne `req` und eine Anforderung mit `req` ohne Teile mit Datei und Zeile und scheitert.

Needs: impl, utest

#### Scenario: Nur über die Teile belegt
- **WHEN** `FNC-0010` die Needs-Zeile `req` hat und ihre Teilanforderungen belegt sind
- **THEN** meldet die Prüfung an `FNC-0010` keine Lücke

#### Scenario: Mit eigenem Beleg
- **WHEN** `FNC-0010` die Nachweisarten `req` und `utest` verlangt und ein Test sie belegt
- **THEN** zählen für `FNC-0010` der Test und die Teilanforderungen

#### Scenario: Teile ohne req
- **WHEN** `FNC-0010` Teilanforderungen hat und ihre Needs-Zeile `req` nicht nennt
- **THEN** meldet die Prüfung einen Befund, der `req` nennt, und scheitert

#### Scenario: req ohne Teile
- **WHEN** eine Anforderung `req` verlangt und keine Anforderung Teil von ihr ist
- **THEN** meldet die Prüfung einen Befund und scheitert

### Requirement: Übergabe an OpenFastTrace
`req~TEI-0005~1`

Verbindlichkeit: MUST

`python -m nachweis pruefen` gibt OpenFastTrace jede Zeile `Teil von:` als Abdeckung der Oberanforderung durch die Teilanforderung weiter, ohne Dateien im Arbeitsverzeichnis zu ändern; OpenFastTrace führt eine Oberanforderung erst als belegt, wenn ihre Teile belegt sind, und Fundstellen im Ergebnis zeigen auf die Spezifikation im Projekt.

Needs: impl, utest, itest

#### Scenario: Teil ohne Test
- **WHEN** `FNC-0011` die Nachweisart `utest` verlangt und kein Test sie belegt
- **THEN** meldet die Nachweiskette `FNC-0011` und `FNC-0010` als lückenhaft, und die Prüfung scheitert

#### Scenario: Alles belegt
- **WHEN** jede Teilanforderung belegt ist
- **THEN** meldet die Prüfung „Nachweiskette in Ordnung“

#### Scenario: Arbeitsverzeichnis bleibt unberührt
- **WHEN** die Prüfung mit Teilanforderungen läuft
- **THEN** sind danach im Arbeitsverzeichnis keine Dateien verändert, und keine Spezifikation enthält eine Zeile `Covers:`

#### Scenario: Fundstelle
- **WHEN** OpenFastTrace an `FNC-0010` eine Lücke meldet
- **THEN** nennt die Prüfung die Spezifikation im Projekt mit der Zeile von `FNC-0010`, nicht eine Kopie

### Requirement: Ergebnis der Oberanforderung
`req~TEI-0006~1`

Verbindlichkeit: MUST

Das Ergebnis einer Oberanforderung ist das ungünstigste ihrer Teile und eigenen Belege in der Reihenfolge nicht erfüllt, nicht geprüft, erfüllt; ein Teil mit dem Ergebnis optional oder begründet nicht umgesetzt hält sie nicht offen, und haben alle Teile ein solches Ergebnis, erhält sie das ungünstigere der beiden.

Needs: impl, utest

#### Scenario: Alle Teile erfüllt
- **WHEN** `FNC-0011` und `FNC-0012` erfüllt sind und `FNC-0010` keine eigenen Belege verlangt
- **THEN** ist `FNC-0010` erfüllt

#### Scenario: Ein Teil nicht erfüllt
- **WHEN** `FNC-0012` nicht erfüllt ist
- **THEN** ist `FNC-0010` nicht erfüllt, und `FNC-0011` behält ihr eigenes Ergebnis

#### Scenario: Optionaler Teil
- **WHEN** `FNC-0010` die Verbindlichkeit `MUST` hat, der Teil `FNC-0013` die Verbindlichkeit `MAY` und keine Umsetzung, und die übrigen Teile erfüllt sind
- **THEN** ist `FNC-0010` erfüllt, `FNC-0013` optional, und die Prüfung besteht

#### Scenario: Eigener Beleg nicht erfüllt
- **WHEN** alle Teile erfüllt sind und der eigene Test von `FNC-0010` scheitert
- **THEN** ist `FNC-0010` nicht erfüllt

#### Scenario: Kundenkennung an der Oberanforderung
- **WHEN** `FNC-0010` die Kundenkennung `2.3.2` trägt, ihre Teile keine, und `FNC-0012` nicht geprüft ist
- **THEN** ist `2.3.2` im Prüfzeugnis nicht geprüft, und die Teilanforderungen tragen die Kundenkennung nicht

### Requirement: Darstellung in Freigabedokument und Prüfzeugnis
`req~TEI-0007~1`

Verbindlichkeit: MUST

In Freigabedokument und Prüfzeugnis stehen Teilanforderungen eingerückt unmittelbar unter ihrer Oberanforderung, in der Reihenfolge der Spezifikation und mit Gliederungsnummern wie 3 und 3.1 je Gruppe; die Oberanforderung nennt ihre Teile, jeder Teil seine Oberanforderung, die Nachweisart `req` heißt „Teilanforderungen“, und ohne Teilanforderungen bleiben die Dokumente wie bisher.

Needs: impl, utest

#### Scenario: Eingerückt mit Gliederungsnummer
- **WHEN** `FNC-0010` die Teile `FNC-0011` und `FNC-0012` hat und in ihrer Gruppe an dritter Stelle steht
- **THEN** zeigt das Freigabedokument `FNC-0010` mit der Nummer 3 und darunter eingerückt `FNC-0011` als 3.1 und `FNC-0012` als 3.2

#### Scenario: Übersicht des Prüfzeugnisses
- **WHEN** das Prüfzeugnis die Übersicht zeigt
- **THEN** steht `FNC-0010` mit ihrem Ergebnis und darunter eingerückt jeder Teil mit seinem eigenen Ergebnis

#### Scenario: Teil aus einem anderen Bereich
- **WHEN** `SAF-0005` Teil von `FNC-0010` ist und die Dokumente nach Bereich gruppieren
- **THEN** steht `SAF-0005` unter `FNC-0010` in deren Gruppe, und ihre Merkmalszeile nennt ihren eigenen Bereich

#### Scenario: Feste Kennung, verschobene Nummer
- **WHEN** zwischen `FNC-0011` und `FNC-0012` ein neuer Teil eingefügt wird
- **THEN** ändert sich die Gliederungsnummer von `FNC-0012`, ihre Kennung nicht

#### Scenario: Ohne Teilanforderungen
- **WHEN** keine Anforderung eine Zeile `Teil von:` trägt
- **THEN** zeigen Freigabedokument und Prüfzeugnis keine Gliederungsnummern und keine Einrückung

### Requirement: Geänderte Zerlegung im Freigabedokument
`req~TEI-0008~1`

Verbindlichkeit: MUST

Hat eine Oberanforderung gegenüber der vorigen Baseline Teilanforderungen gewonnen oder verloren, ohne dass ihre Revision stieg, führt das Freigabedokument sie unter „Text geändert, Revision gleich“ mit den hinzugekommenen und den weggefallenen Teilen auf.

Needs: impl, utest

#### Scenario: Teil hinzugekommen
- **WHEN** seit `baseline/1.0` die Anforderung `FNC-0014` als Teil von `FNC-0010` hinzukam und die Revision von `FNC-0010` gleich blieb
- **THEN** steht `FNC-0010` unter „Text geändert, Revision gleich“ mit dem Vermerk, dass `FNC-0014` als Teil hinzukam, und `FNC-0014` steht unter „Neu“

#### Scenario: Mit neuer Revision
- **WHEN** `FNC-0010` mit dem neuen Teil auf Revision 2 stieg
- **THEN** steht `FNC-0010` unter „Geändert“ und nicht zusätzlich unter „Text geändert, Revision gleich“

#### Scenario: Zerlegung gleich
- **WHEN** sich an den Teilen einer Oberanforderung seit der vorigen Baseline nichts geändert hat
- **THEN** führt das Freigabedokument sie deswegen nicht auf

### Requirement: Skill und Konventionen erklären Teilanforderungen
`req~TEI-0009~1`

Verbindlichkeit: MUST

Der Skill `nachweis` und die Konventionen erklären, wann eine Anforderung in Teilanforderungen zerlegt wird, wie Oberanforderung und Teile geschrieben werden und dass nach einer neuen Revision der Oberanforderung jeder Teil angesehen und sein Verweis angepasst wird; die Konventionen empfehlen höchstens drei Ebenen.

Needs: impl, utest

#### Scenario: Beispiel im Skill
- **WHEN** der Skill gelesen wird
- **THEN** zeigt er eine Oberanforderung mit der Nachweisart `req` und drei Teilanforderungen mit der Zeile `Teil von:`

#### Scenario: Neue Revision der Oberanforderung
- **WHEN** der Ablauf zum Ändern einer Anforderung im Skill gelesen wird
- **THEN** sagt er, dass nach einer neuen Revision der Oberanforderung jeder Teil angesehen und als Vorschlag für einen Menschen angepasst wird

#### Scenario: Tiefe
- **WHEN** der Abschnitt der Konventionen zu Teilanforderungen gelesen wird
- **THEN** empfiehlt er höchstens drei Ebenen und sagt, dass das Werkzeug die Tiefe nicht begrenzt
