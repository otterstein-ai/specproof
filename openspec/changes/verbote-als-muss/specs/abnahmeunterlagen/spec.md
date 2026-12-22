## MODIFIED Requirements

### Requirement: Anforderungen erscheinen ohne Markdown
`req~ABN-0009~4`

Verbindlichkeit: MUST

Freigabedokument und Prüfzeugnis zeigen jede Anforderung ohne Markdown-Zeichen, die Verbindlichkeit in Worten fett unmittelbar vor der Aussage, die verlangten Nachweisarten in Worten und die Szenarien als Schritte mit Schlüsselwort und Text, und sie bezeichnen die Verbindlichkeit als „Verbindlichkeit“, nicht als „Stufe“.

Needs: impl, utest

#### Scenario: Feldformat
- **WHEN** eine Anforderung mit `Verbindlichkeit: MUST`, Aussage, `Needs: impl, utest` und einem Szenario im Freigabedokument erscheint
- **THEN** zeigt es „Verbindlichkeit MUST“, „Muss:“ unmittelbar vor der Aussage, „Umsetzung, automatischer Test“ und das Szenario als Tabelle mit den Schlüsselwörtern `WHEN` und `THEN`, ohne `**`, Backticks oder die Zeile `Needs:`

#### Scenario: Verbot
- **WHEN** eine Anforderung `Verbindlichkeit: MUST` und die Aussage „Das System versendet Erklärungen nur nach Freigabe durch einen Menschen.“ hat
- **THEN** steht im Freigabedokument und im Prüfzeugnis unmittelbar vor dieser Aussage „Muss:“

#### Scenario: Jede Verbindlichkeit
- **WHEN** je eine Anforderung mit `MUST`, `SHOULD` und `MAY` erscheint
- **THEN** steht vor ihren Aussagen in dieser Reihenfolge „Muss:“, „Soll:“ und „Darf:“

#### Scenario: Bezeichnung
- **WHEN** Freigabedokument und Prüfzeugnis erzeugt werden
- **THEN** nennen die Merkmalszeile jeder Anforderung und der Spaltenkopf der Übersicht im Prüfzeugnis „Verbindlichkeit“, und keine der beiden Stellen nennt „Stufe“

#### Scenario: Alte Schreibweise
- **WHEN** eine Anforderung ohne Zeile `Verbindlichkeit:` mit `SHALL` im Satz erscheint
- **THEN** zeigt das Dokument „Verbindlichkeit MUST“, „Muss:“ vor dem Satz und den Satz unverändert
