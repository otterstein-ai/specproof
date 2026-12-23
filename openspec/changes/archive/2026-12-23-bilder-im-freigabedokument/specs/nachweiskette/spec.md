## ADDED Requirements

### Requirement: Bilder, die das Freigabedokument nicht zeigen kann
`req~KET-0014~1`

Verbindlichkeit: MUST

Die Prüfung meldet in jeder gültigen Anforderung ein Bild `![Beschreibung](Pfad)` als Befund, wenn es nicht vor dem ersten Szenario in einer eigenen Zeile steht, keine Beschreibung hat, eine Webadresse nennt oder seine Datei fehlt, außerhalb des Repositorys liegt, von Git ignoriert wird oder kein lesbares PNG oder JPG ist.

Needs: impl, utest

#### Scenario: Datei fehlt
- **WHEN** eine Anforderung `![Startbild](bilder/start.png)` nennt und neben ihrer Spezifikation keine Datei `bilder/start.png` liegt
- **THEN** meldet die Prüfung einen Befund mit Anforderung und Pfad und endet mit Rückgabewert 1

#### Scenario: Webadresse
- **WHEN** eine Anforderung `![Startbild](https://example.org/start.png)` nennt
- **THEN** meldet die Prüfung einen Befund und ruft die Adresse nicht ab

#### Scenario: Anderes Format
- **WHEN** die Datei eine SVG-Zeichnung ist oder nur den Namen `start.png` trägt, ohne ein Bild zu sein
- **THEN** meldet die Prüfung einen Befund, der PNG und JPG als erlaubt nennt

#### Scenario: Von Git ignorierte Datei
- **WHEN** die Bilddatei da ist, `.gitignore` sie aber ausschließt
- **THEN** meldet die Prüfung einen Befund, weil die Baseline das Bild nicht enthielte

#### Scenario: Bild im Szenario oder im Satz
- **WHEN** ein Bild in einem Szenario oder zwischen zwei Wörtern der Aussage steht
- **THEN** meldet die Prüfung einen Befund, der eine eigene Zeile vor dem ersten Szenario verlangt

#### Scenario: Schreibweise als Beispiel
- **WHEN** `![Startbild](bilder/start.png)` in einem Codeblock oder zwischen Backticks steht
- **THEN** meldet die Prüfung dazu keinen Befund

#### Scenario: Vorhandenes Bild
- **WHEN** eine Anforderung ein lesbares PNG mit Beschreibung in einer eigenen Zeile vor dem ersten Szenario nennt
- **THEN** meldet die Prüfung dazu keinen Befund
