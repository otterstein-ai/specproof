## ADDED Requirements

### Requirement: Frühere Verbotsstufen bleiben lesbar
`req~KET-0013~1`

Verbindlichkeit: MUST

Eine Anforderung mit der früheren Stufe `MUST NOT` oder `SHOULD NOT` erscheint in jedem Dokument und jeder Ausgabe mit dieser Stufe, und vor ihrer Aussage steht „Darf nicht:“ oder „Soll nicht:“; Prüfung, Generator und OpenSpec-Validierung werten sie wie eine Anforderung der Stufe `MUST` oder `SHOULD`.

Needs: impl, utest

#### Scenario: Verbot in der vorigen Baseline
- **WHEN** eine Anforderung in der vorigen Baseline die Stufe `MUST NOT` hatte und jetzt bei gleicher Revision die Stufe `MUST` mit umgekehrter Aussage hat
- **THEN** führt das Freigabedokument sie unter „Text geändert, Revision gleich“, die alte Fassung mit „Darf nicht“ und die neue mit „Muss“ vor der Aussage

#### Scenario: Historie über die Umstellung hinweg
- **WHEN** die Historie einer Anforderung den Wechsel von `MUST NOT` zu `MUST` enthält
- **THEN** nennt der Eintrag „Verbindlichkeit: MUST NOT → MUST“

#### Scenario: Noch nicht umgestellt
- **WHEN** eine Anforderung im geprüften Stand `Verbindlichkeit: MUST NOT` und die Aussage „Das Gerät überträgt Messdaten an Dritte.“ hat
- **THEN** steht im Freigabedokument und im Prüfzeugnis „Darf nicht:“ vor dieser Aussage und „Verbindlichkeit MUST NOT“ in der Merkmalszeile

#### Scenario: Begründung bei früherer Stufe
- **WHEN** eine Anforderung der Stufe `SHOULD NOT` ohne Umsetzungsverweis einen Datensatz mit dem Urteil „nicht umsetzbar“ hat
- **THEN** steht sie als „begründet nicht umgesetzt“ in der Matrix

## MODIFIED Requirements

### Requirement: Eine Lücke lässt die Prüfung scheitern
`req~KET-0006~3`

Verbindlichkeit: MUST

Die Prüfung endet mit einem Fehler, wenn OpenFastTrace eine Lücke in der Nachweiskette meldet, und bricht ab, wenn OpenFastTrace kein Ergebnis liefert. Ausgenommen ist nur die fehlende Abdeckung einer Anforderung der Stufe `SHOULD`, die begründet nicht umgesetzt ist, und einer Anforderung der Stufe `MAY` ohne Umsetzung; diese Anforderungen nennt die Prüfung in ihrer Ausgabe.

Needs: impl, utest

#### Scenario: Fehlender Nachweis
- **WHEN** OpenFastTrace für eine Anforderung der Stufe `MUST` eine fehlende Abdeckung meldet
- **THEN** endet die Prüfung mit Befunden und zeigt den Bericht von OpenFastTrace

#### Scenario: Kein Ergebnis
- **WHEN** die Ausgabe von OpenFastTrace keine Zusammenfassung enthält
- **THEN** bricht die Prüfung mit einem Werkzeugfehler ab

#### Scenario: Begründete Abweichung
- **WHEN** eine Anforderung der Stufe `SHOULD` `Needs: impl, utest` verlangt, keinen Verweis hat und ein Datensatz mit dem Urteil „nicht umsetzbar“ zu ihrer aktuellen Revision vorliegt
- **THEN** endet die Prüfung ohne Befund und nennt die Anforderung als begründet nicht umgesetzt

#### Scenario: Offene Sollte-Anforderung
- **WHEN** eine Anforderung der Stufe `SHOULD` weder Verweis noch Begründung hat
- **THEN** endet die Prüfung mit einem Befund

#### Scenario: Optionale Anforderung
- **WHEN** eine Anforderung der Stufe `MAY` keinen Verweis hat
- **THEN** endet die Prüfung ohne Befund und nennt die Anforderung als optional

#### Scenario: Anderer Mangel bei optionaler Anforderung
- **WHEN** ein Verweis auf eine ältere Revision einer Anforderung der Stufe `MAY` zeigt
- **THEN** endet die Prüfung mit einem Befund

### Requirement: Verbindlichkeit steht in einer eigenen Zeile
`req~KET-0007~2`

Verbindlichkeit: MUST

Die Prüfung meldet jede Anforderung, die mehr als eine Zeile `Verbindlichkeit:` hat, dort einen anderen Wert als `MUST`, `SHOULD` oder `MAY` nennt oder in ihrer Aussage außerhalb von Backticks eines der Wörter `MUST`, `SHALL`, `SHOULD`, `MAY`, `REQUIRED`, `RECOMMENDED` oder `OPTIONAL` in Großbuchstaben enthält. Eine Anforderung ohne diese Zeile gilt als alte Schreibweise mit der Stufe `MUST`.

Needs: impl, utest

#### Scenario: Unbekannter Wert
- **WHEN** eine Anforderung die Zeile `Verbindlichkeit: COULD` enthält
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile, Titel und den erlaubten Werten `MUST`, `SHOULD` und `MAY`

#### Scenario: Verbot in früherer Schreibweise
- **WHEN** eine Anforderung die Zeile `Verbindlichkeit: MUST NOT` oder `Verbindlichkeit: SHOULD NOT` enthält
- **THEN** endet die Prüfung mit einem Befund, der Datei, Zeile und Titel nennt, `MUST` oder `SHOULD` mit umgekehrter Aussage verlangt und davor warnt, nur das Wort auszutauschen

#### Scenario: Verbot in neuer Schreibweise
- **WHEN** eine Anforderung `Verbindlichkeit: MUST` und die Aussage „Das Gerät überträgt Messdaten an Dritte nur mit Zustimmung des Nutzers.“ hat
- **THEN** meldet die Prüfung zu ihr keinen Befund

#### Scenario: Zwei Zeilen
- **WHEN** eine Anforderung die Zeilen `Verbindlichkeit: MUST` und `Verbindlichkeit: SHOULD` enthält
- **THEN** meldet die Prüfung einen Befund, der beide Werte nennt

#### Scenario: Schlüsselwort zusätzlich in der Aussage
- **WHEN** eine Anforderung mit `Verbindlichkeit: SHOULD` den Satz „Das Gerät MUST den Wert speichern“ enthält
- **THEN** meldet die Prüfung einen Befund, der das Wort nennt

#### Scenario: Schlüsselwort in Backticks
- **WHEN** die Aussage einer Anforderung das Wort `MAY` in Backticks enthält
- **THEN** meldet die Prüfung deswegen keinen Befund

#### Scenario: Alte Schreibweise
- **WHEN** eine Anforderung keine Zeile `Verbindlichkeit:` hat und ihr Satz `SHALL` enthält
- **THEN** meldet die Prüfung keinen Befund, und die Anforderung hat die Stufe `MUST`
