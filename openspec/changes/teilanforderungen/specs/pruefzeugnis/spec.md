## MODIFIED Requirements

### Requirement: Maschinenlesbarer Bericht
`req~PRZ-0001~5`

Verbindlichkeit: MUST

`python -m nachweis abnahme` schreibt im Lauf von Nachweismatrix und Abnahmeprotokoll den Bericht `pruefzeugnis.json` in der Formatversion 4 mit Werkzeugversion, Projektangaben, Stand mit Tags und Vorbehalten, Zusammenfassung und je Anforderung Kennung, Revision, Titel, Bereich, Kundenkennungen, Oberanforderung, Stufe, Sichtbarkeit, Ergebnis und Belegen mit Art, Name, Ergebnis und geprüfter Version sowie dem Kundendokument.

Needs: impl, utest

#### Scenario: Derselbe Stand wie die Matrix
- **WHEN** `python -m nachweis abnahme` läuft
- **THEN** nennen Bericht und Matrix denselben Commit, dieselben Tags und denselben Zeitpunkt, und der Bericht enthält jede Anforderung der Matrix mit demselben Ergebnis und demselben Bereich

#### Scenario: Tag am Commit
- **WHEN** der geprüfte Commit die Tags `v1.0.0` und `baseline/1.0` trägt
- **THEN** nennt der Bericht unter `stand.tags` nur `v1.0.0`, und ohne Tag ist die Liste leer

#### Scenario: Bereich
- **WHEN** die Legende `SEC = "Security"` enthält und eine Anforderung den Kurznamen `SEC-0001` trägt
- **THEN** nennt der Bericht bei ihr den Bereich „Security“, und ohne Legende ist der Bereich jeder Anforderung leer

#### Scenario: Kundendokument
- **WHEN** `nachweis.toml` eine Liste des Kundendokuments nennt und `LH-017` von `SAF-0001` aufgegriffen wird
- **THEN** nennt der Bericht bei `SAF-0001` die Kundenkennung `LH-017` und unter `kundendokument` den Namen und bei `LH-017` Titel, `SAF-0001` und dasselbe Ergebnis wie das Prüfzeugnis

#### Scenario: Ohne Kundendokument
- **WHEN** `nachweis.toml` keinen Abschnitt `[kundendokument]` hat
- **THEN** ist `kundendokument` im Bericht `null`, und die Kundenkennungen jeder Anforderung stehen als Liste, leer, wenn sie keine trägt

#### Scenario: Interne Anforderung
- **WHEN** eine Anforderung die Zeile `Sichtbarkeit: intern` trägt
- **THEN** steht sie im Bericht und ist dort als intern gekennzeichnet

#### Scenario: Stand mit Vorbehalt
- **WHEN** es keine Baseline gibt, die Baseline keinen gültigen Freigabedatensatz hat oder nicht committete Änderungen bestehen
- **THEN** kennzeichnet der Bericht den Stand als Entwurf und nennt die Gründe mit demselben Wortlaut wie das Abnahmeprotokoll

#### Scenario: Teilanforderung
- **WHEN** `FNC-0011` die Zeile `Teil von:` mit der Kennung von `FNC-0010` in Revision 1 trägt
- **THEN** nennt der Bericht bei `FNC-0011` unter `teil_von` diese Kennung mit Revision und bei jeder Anforderung ohne diese Zeile `null`

### Requirement: Bericht sichten
`req~PRZ-0004~5`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis sichte <datei>` gibt Projekt, Werkzeugversion, Formatversion, Prüfsumme, Stand mit Tags, Abnahmefähigkeit mit Vorbehalten, Zusammenfassung, offene Anforderungen und nicht aufgegriffene Kennungen des Kundendokuments, begründete Abweichungen und Hinweise eines Berichts der Formatversion 1, 2, 3 oder 4 in fester Reihenfolge aus und endet mit 2, wenn die Datei kein Bericht in einer dieser Formatversionen ist.

Needs: impl, utest

#### Scenario: Tag
- **WHEN** ein Bericht unter `stand.tags` den Tag `v1.0.0` nennt
- **THEN** nennt die Zeile Stand ihn in Klammern neben dem Commit, und bei leerer Liste steht dort „kein Tag“

#### Scenario: Offene Anforderung
- **WHEN** ein Bericht eine nicht erfüllte Anforderung enthält
- **THEN** nennt die Ausgabe sie unter „Offen“ mit Kennung, Revision, Titel und Ergebnis

#### Scenario: Nicht aufgegriffene Kennung
- **WHEN** ein Bericht der Formatversion 3 die Kennung `LH-002` des Kundendokuments als nicht aufgegriffen führt
- **THEN** nennt die Ausgabe sie unter „Offen“ mit Kennung, Titel und „nicht aufgegriffen“

#### Scenario: Begründete Abweichung
- **WHEN** ein Bericht eine Anforderung mit dem Ergebnis „begründet nicht umgesetzt“ enthält
- **THEN** nennt die Ausgabe sie unter „Begründete Abweichungen“ mit Begründung, Methode, Prüfer und Datum

#### Scenario: Bericht der Formatversion 1
- **WHEN** der Befehl einen unveränderten Bericht der Formatversion 1 liest, der kein Feld `bereich` und kein Feld `tags` hat
- **THEN** prüft er ihn nach den Feldern der Formatversion 1, meldet „Prüfsumme: passt“, sagt in der Zeile Stand, dass der Bericht keinen Tag enthält, und endet mit 0

#### Scenario: Feld der Formatversion 2 fehlt
- **WHEN** ein Bericht die Formatversion 2 nennt und einer Anforderung das Feld `bereich` oder dem Stand das Feld `tags` fehlt
- **THEN** endet der Befehl mit 2 und nennt das fehlende Feld

#### Scenario: Bericht der Formatversion 2
- **WHEN** der Befehl einen unveränderten Bericht der Formatversion 2 liest, der kein Feld `kundenkennungen` und kein Feld `kundendokument` hat
- **THEN** prüft er ihn nach den Feldern der Formatversion 2, meldet „Prüfsumme: passt“ und endet mit 0

#### Scenario: Feld der Formatversion 3 fehlt
- **WHEN** ein Bericht die Formatversion 3 nennt und einer Anforderung das Feld `kundenkennungen` oder dem Bericht das Feld `kundendokument` fehlt
- **THEN** endet der Befehl mit 2 und nennt das fehlende Feld

#### Scenario: Unbekannte Formatversion
- **WHEN** die Formatversion des Berichts größer ist als die höchste, die das Werkzeug kennt
- **THEN** endet der Befehl mit 2, und die Meldung nennt beide Versionen

#### Scenario: Kein Bericht
- **WHEN** die Datei fehlt, kein JSON enthält oder ein Pflichtfeld fehlt
- **THEN** endet der Befehl mit 2 und nennt Datei und Grund

#### Scenario: Bericht der Formatversion 3
- **WHEN** der Befehl einen unveränderten Bericht der Formatversion 3 liest, der kein Feld `teil_von` hat
- **THEN** prüft er ihn nach den Feldern der Formatversion 3, meldet „Prüfsumme: passt“ und endet mit 0

#### Scenario: Feld der Formatversion 4 fehlt
- **WHEN** ein Bericht die Formatversion 4 nennt und einer Anforderung das Feld `teil_von` fehlt
- **THEN** endet der Befehl mit 2 und nennt das fehlende Feld

#### Scenario: Offene Teilanforderung
- **WHEN** ein Bericht der Formatversion 4 die Teilanforderung `FNC-0012` von `FNC-0010` als nicht erfüllt enthält
- **THEN** nennt die Ausgabe sie unter „Offen“ mit dem Zusatz „Teil von FNC-0010“
