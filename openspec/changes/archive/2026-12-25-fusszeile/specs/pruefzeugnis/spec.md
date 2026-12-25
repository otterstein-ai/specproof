## MODIFIED Requirements

### Requirement: Prüfzeugnis als PDF
`req~PRZ-0005~5`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis abnahme` schreibt im selben Lauf die PDF `pruefzeugnis.pdf`: ein Deckblatt mit Projekt, Parteien, Urteil, Soll und Ist, Zählung je Ergebnis, offenen Punkten und der Prüfsumme des Berichts, dann eine Übersicht mit einer Zeile je Anforderung samt Nachweis und Seite, die begründeten Abweichungen und die Einzelheiten je Anforderung; Kopf- und Fußzeile jeder Seite nennen Stand, Dokument-ID und Seite.

Needs: impl, utest

#### Scenario: Urteil in zwei Aussagen
- **WHEN** von sechs Anforderungen eine nicht erfüllt ist und der Stand keinen Vorbehalt hat
- **THEN** nennt das Deckblatt „1 von 6 Anforderungen offen“ und getrennt davon „Abnahmefähiger Stand“

#### Scenario: Entwurf
- **WHEN** der Stand einen Vorbehalt hat
- **THEN** steht auf dem Deckblatt „Entwurf – nicht abnahmefähig“ mit den Gründen und in der Fußzeile jeder Seite der Vermerk „ENTWURF“, und bei einem Stand ohne Vorbehalt steht keiner der beiden Vermerke in der PDF

#### Scenario: Soll und Ist
- **WHEN** der Bericht die Baseline `baseline/1.0`, den Tag `v1.0.0` und einen Commit nennt
- **THEN** nennt das Deckblatt alle drei und die Fußzeile jeder Seite den Commit, und ohne Tag steht beim Ist „ohne Tag“

#### Scenario: Lesbarer Zeitpunkt
- **WHEN** der Bericht den Zeitpunkt `2026-12-15T14:43:10+01:00` nennt
- **THEN** steht auf dem Deckblatt „15.12.2026, 14:43 Uhr“ und die Zeitzone „UTC+1“

#### Scenario: Offenes zuerst
- **WHEN** eine Anforderung offen ist
- **THEN** steht sie auf dem Deckblatt unter den offenen Punkten, und bei mehr als acht offenen nennt das Deckblatt acht und die Zahl der übrigen

#### Scenario: Übersicht nach Bereich
- **WHEN** die Anforderungen Bereiche haben und die Gruppierung nicht abgeschaltet ist
- **THEN** steht die Übersicht vor den Einzelheiten, gruppiert unter Überschriften mit Kürzel und Bereich wie „FNC Funktion“ und der Zahl der abgeschlossenen Anforderungen der Gruppe

#### Scenario: Bereich je Anforderung
- **WHEN** der Bericht bei einer Anforderung den Bereich „Security“ nennt
- **THEN** steht „Security“ in den Einzelheiten dieser Anforderung, und bei leerem Bereich steht dort keine Angabe zum Bereich

#### Scenario: Nachweis und Seite in der Übersicht
- **WHEN** eine Anforderung mit zwei Tests belegt ist und ihre Einzelheiten auf Seite 3 stehen
- **THEN** nennt ihre Zeile in der Übersicht als Nachweis „2 Tests“ und als Seite „3“, und ein Klick auf die Seitenzahl führt zu den Einzelheiten

#### Scenario: Übersicht ohne Einzelheiten
- **WHEN** `einzelheiten = false` gesetzt ist
- **THEN** hat die Übersicht keine Spalte Seite, und über ihr steht „Wortlaut im Freigabedokument der Baseline“

#### Scenario: Belege aus Tests
- **WHEN** eine Anforderung mit automatischen Tests belegt ist
- **THEN** nennen die Einzelheiten je Test nur Name und Ergebnis, und Commit und Datum des Testlaufs stehen einmal über der Übersicht

#### Scenario: Eine Schreibweise der Kennung
- **WHEN** die PDF eine Anforderung nennt
- **THEN** in der Form „SAF-0001 Rev. 1“, und die Form mit `req~` und Tilde kommt in der PDF nicht vor

#### Scenario: Prüfsumme auf dem Deckblatt
- **WHEN** Bericht und PDF im selben Lauf entstehen
- **THEN** enthält das Deckblatt die Prüfsumme des Berichts in einer Zeile, und die Fußzeile jeder Seite nennt ihre ersten zwölf Zeichen nach `sha256:` als Dokument-ID

#### Scenario: Deutsche Zeichen
- **WHEN** eine Anforderung Umlaute, „Anführungszeichen“ oder das Zeichen → enthält
- **THEN** gibt der Text der PDF Umlaute und Anführungszeichen unverändert wieder und → als „->“

#### Scenario: Bericht der Formatversion 1
- **WHEN** die PDF aus einem Bericht der Formatversion 1 entsteht
- **THEN** entsteht sie ohne Fehler und ohne Angaben zum Bereich, und beim Ist steht „Tag nicht im Bericht“
