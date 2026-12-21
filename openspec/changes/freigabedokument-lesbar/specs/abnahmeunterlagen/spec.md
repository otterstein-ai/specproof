## MODIFIED Requirements

### Requirement: Anforderungen erscheinen ohne Markdown
`req~ABN-0009~3`

Verbindlichkeit: MUST

Freigabedokument und Prüfzeugnis zeigen jede Anforderung ohne Markdown-Zeichen, die Verbindlichkeit in Worten fett unmittelbar vor der Aussage, die verlangten Nachweisarten in Worten und die Szenarien als Schritte mit Schlüsselwort und Text, und sie bezeichnen die Verbindlichkeit als „Verbindlichkeit“, nicht als „Stufe“.

Needs: impl, utest

#### Scenario: Feldformat
- **WHEN** eine Anforderung mit `Verbindlichkeit: MUST`, Aussage, `Needs: impl, utest` und einem Szenario im Freigabedokument erscheint
- **THEN** zeigt es „Verbindlichkeit MUST“, „Muss:“ unmittelbar vor der Aussage, „Umsetzung, automatischer Test“ und das Szenario als Tabelle mit den Schlüsselwörtern `WHEN` und `THEN`, ohne `**`, Backticks oder die Zeile `Needs:`

#### Scenario: Verbot
- **WHEN** eine Anforderung `Verbindlichkeit: MUST NOT` und die Aussage „Das System versendet Erklärungen automatisch.“ hat
- **THEN** steht im Freigabedokument und im Prüfzeugnis unmittelbar vor dieser Aussage „Darf nicht:“

#### Scenario: Jede Verbindlichkeit
- **WHEN** je eine Anforderung mit `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT` und `MAY` erscheint
- **THEN** steht vor ihren Aussagen in dieser Reihenfolge „Muss:“, „Darf nicht:“, „Soll:“, „Soll nicht:“ und „Darf:“

#### Scenario: Bezeichnung
- **WHEN** Freigabedokument und Prüfzeugnis erzeugt werden
- **THEN** nennen die Merkmalszeile jeder Anforderung und der Spaltenkopf der Übersicht im Prüfzeugnis „Verbindlichkeit“, und keine der beiden Stellen nennt „Stufe“

#### Scenario: Alte Schreibweise
- **WHEN** eine Anforderung ohne Zeile `Verbindlichkeit:` mit `SHALL` im Satz erscheint
- **THEN** zeigt das Dokument „Verbindlichkeit MUST“, „Muss:“ vor dem Satz und den Satz unverändert

## ADDED Requirements

### Requirement: Szenario ohne Seitenumbruch
`req~ABN-0013~1`

Verbindlichkeit: MUST

Freigabedokument und Prüfzeugnis trennen ein Szenario, das auf eine Seite passt, nicht durch einen Seitenumbruch; ein Szenario, das länger als eine Seite ist, erscheint vollständig über mehrere Seiten.

Needs: impl, utest

#### Scenario: Szenario am Seitenende
- **WHEN** ein Szenario mit den Schritten `WHEN` und `THEN` am Ende einer Seite nicht mehr vollständig Platz hat
- **THEN** stehen sein Name, `WHEN` und `THEN` zusammen auf der nächsten Seite

#### Scenario: Langes Szenario
- **WHEN** ein Szenario länger als eine Seite ist
- **THEN** wird das Dokument erzeugt, und jeder Schritt des Szenarios erscheint darin
