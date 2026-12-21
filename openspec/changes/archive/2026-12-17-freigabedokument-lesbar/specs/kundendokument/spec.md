## ADDED Requirements

### Requirement: Datei der nicht übernommenen Vorgaben
`req~KUN-0008~1`

Verbindlichkeit: MUST

Der Abschnitt `[kundendokument]` nennt mit `nicht_uebernommen` wahlweise eine CSV-Datei im Format der Liste mit den Spalten `Kennung`, `Vorgabe` und `Grund`, und `python -m nachweis pruefen` meldet mit Datei und Zeile jeden Fehler der Datei, eine leere Vorgabe, einen leeren Grund und eine Kennung, die nicht in der Liste des Kundendokuments steht.

Needs: impl, utest

#### Scenario: Vorgabe mit Kennung
- **WHEN** die Datei die Zeile `LH-017;Akustischer Alarm zusätzlich zur Anzeige;spätere Phase` enthält und `LH-017` in der Liste steht
- **THEN** meldet die Prüfung zu dieser Zeile keinen Befund

#### Scenario: Vorgabe ohne Kennung
- **WHEN** die Datei die Zeile `;Schnittstelle zum Altsystem;nicht Teil des Auftrags` enthält
- **THEN** meldet die Prüfung zu dieser Zeile keinen Befund

#### Scenario: Unbekannte Kennung
- **WHEN** eine Zeile der Datei die Kennung `LH-099` nennt und die Liste des Kundendokuments `LH-099` nicht enthält
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile und `LH-099` und scheitert

#### Scenario: Grund fehlt
- **WHEN** eine Zeile der Datei eine Vorgabe, aber keinen Grund nennt
- **THEN** meldet die Prüfung einen Befund mit Datei und Zeile und scheitert

#### Scenario: Fehlerhafte Datei
- **WHEN** die Datei fehlt, nicht in UTF-8 vorliegt oder keine Spalte `Vorgabe` oder `Grund` hat
- **THEN** meldet die Prüfung einen Befund mit Datei und Grund und scheitert

#### Scenario: Ohne Liste
- **WHEN** der Abschnitt `[kundendokument]` `nicht_uebernommen` nennt, aber keine `liste`
- **THEN** meldet die Prüfung einen Befund und scheitert

### Requirement: Bewusst nicht übernommen im Freigabedokument
`req~KUN-0009~1`

Verbindlichkeit: MUST

Nennt der Abschnitt `[kundendokument]` eine Datei der nicht übernommenen Vorgaben, führt das Freigabedokument bei jeder Baseline im Abschnitt des Kundendokuments jede ihrer Zeilen mit Kennung, Vorgabe und Grund in der Reihenfolge der Datei unter „Bewusst nicht übernommen“ auf.

Needs: impl, utest

#### Scenario: Aufgeführt
- **WHEN** die Datei die Zeile `LH-017;Akustischer Alarm zusätzlich zur Anzeige;spätere Phase` enthält
- **THEN** nennt das Freigabedokument unter „Bewusst nicht übernommen“ `LH-017`, die Vorgabe und den Grund

#### Scenario: Erste Baseline
- **WHEN** es keine frühere Baseline mit gültigem Freigabedatensatz gibt
- **THEN** enthält das Freigabedokument den Teil „Bewusst nicht übernommen“

#### Scenario: Vorgabe ohne Kennung
- **WHEN** die Datei die Zeile `;Schnittstelle zum Altsystem;nicht Teil des Auftrags` enthält
- **THEN** führt das Freigabedokument die Vorgabe mit leerer Kennung auf

#### Scenario: Leere Datei
- **WHEN** die Datei nur die Kopfzeile enthält
- **THEN** steht im Freigabedokument unter „Bewusst nicht übernommen“ „Keine.“

#### Scenario: Ohne Schlüssel
- **WHEN** der Abschnitt `[kundendokument]` keinen Schlüssel `nicht_uebernommen` hat
- **THEN** fehlt im Freigabedokument der Teil „Bewusst nicht übernommen“
