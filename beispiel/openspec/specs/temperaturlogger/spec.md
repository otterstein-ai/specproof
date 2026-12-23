# temperaturlogger Specification

## Purpose

Ein Temperaturlogger misst die Umgebungstemperatur und warnt bei Übertemperatur. Das Beispiel zeigt jede
Stufe der Verbindlichkeit und jede Nachweisart mindestens einmal, dazu eine Oberanforderung mit zwei Teilen,
eine begründete Abweichung, eine optionale Anforderung ohne Umsetzung, eine interne Anforderung und einen
Bestandteil aus einem anderen Repository, belegt durch die Inspektion seines Prüfzeugnisses.

## Requirements

### Requirement: Alarm bei Übertemperatur
`req~SAF-0001~1`

Verbindlichkeit: MUST

Kundenkennung: LH-1.1

Wenn die gemessene Temperatur 28 °C überschreitet, löst das Gerät einen Alarm aus.

Needs: impl, utest

#### Scenario: Über der Grenze
- **WHEN** die gemessene Temperatur 28,5 °C beträgt
- **THEN** ist der Alarm aktiv

#### Scenario: Genau an der Grenze
- **WHEN** die gemessene Temperatur 28,0 °C beträgt
- **THEN** ist der Alarm nicht aktiv

### Requirement: Messgenauigkeit
`req~FNC-0001~1`

Verbindlichkeit: MUST

Kundenkennung: LH-1.2

Das Gerät misst die Temperatur im Bereich 0 °C bis 40 °C auf ±0,5 K genau.

Needs: meas

#### Scenario: Vergleich mit einem Referenzthermometer
- **WHEN** das Gerät neben einem kalibrierten Referenzthermometer misst
- **THEN** weicht sein Messwert höchstens 0,5 K vom Referenzwert ab

### Requirement: Typenschild
`req~REG-0001~1`

Verbindlichkeit: MUST

Das Gerät trägt ein dauerhaft angebrachtes Typenschild mit Hersteller, Typ und Seriennummer.

Needs: insp

#### Scenario: Sichtprüfung
- **WHEN** ein Prüfer das Gerät von außen ansieht
- **THEN** sind Hersteller, Typ und Seriennummer lesbar

### Requirement: Ein Jahr mit einer Knopfzelle
`req~PFM-0001~1`

Verbindlichkeit: SHOULD

Das Gerät läuft mit einer Knopfzelle CR2032 mindestens ein Jahr lang.

Needs: meas

#### Scenario: Dauerbetrieb
- **WHEN** das Gerät mit einer neuen CR2032 jede Minute misst
- **THEN** arbeitet es nach einem Jahr noch

### Requirement: Anzeige in Fahrenheit
`req~USE-0001~1`

Verbindlichkeit: MAY

Auf Wunsch zeigt das Gerät die Temperatur in Grad Fahrenheit an.

Needs: impl, utest

#### Scenario: Umschalten
- **WHEN** der Nutzer die Einheit auf Fahrenheit umstellt
- **THEN** zeigt das Gerät 20 °C als 68 °F an

### Requirement: Sensormodul
`req~INF-0001~1`

Verbindlichkeit: MUST

Das Sensormodul ist in der Version der Stückliste eingebunden, und sein Prüfzeugnis ist abnahmefähig, ohne
offene Anforderung.

Needs: insp

#### Scenario: Prüfzeugnis sichten
- **WHEN** ein Prüfer das Prüfzeugnis des Sensormoduls in der Version der Stückliste mit `python -m nachweis sichte` prüft
- **THEN** passt die Prüfsumme und stimmt mit der Stückliste überein, und das Prüfzeugnis nennt den Stand abnahmefähig, ohne offene Anforderung

### Requirement: Statusleuchte
`req~USE-0002~1`

Verbindlichkeit: MUST

Eine Statusleuchte zeigt den Zustand des Geräts in zwei Farben.

![Gerät von vorn: grün ohne Alarm, rot bei Alarm](bilder/statusleuchte.png)

Needs: req

#### Scenario: Zwei Zustände
- **WHEN** das Gerät misst
- **THEN** leuchtet die Statusleuchte in genau einer der beiden Farben

### Requirement: Grün im Normalbetrieb
`req~USE-0003~1`

Verbindlichkeit: MUST

Teil von: `req~USE-0002~1`

Ohne Alarm leuchtet die Statusleuchte grün.

Needs: impl, utest

#### Scenario: Unter der Grenze
- **WHEN** die gemessene Temperatur 20 °C beträgt
- **THEN** leuchtet die Statusleuchte grün

### Requirement: Rot bei Alarm
`req~USE-0004~1`

Verbindlichkeit: MUST

Teil von: `req~USE-0002~1`

Bei Alarm leuchtet die Statusleuchte rot.

Needs: impl, itest

#### Scenario: Vom Sensor bis zur Leuchte
- **WHEN** der Sensor 28,5 °C liefert und das Gerät einen Messzyklus durchläuft
- **THEN** leuchtet die Statusleuchte rot

### Requirement: Keine Messwerte an fremde Geräte
`req~SEC-0001~1`

Verbindlichkeit: MUST

Das Gerät sendet Messwerte nur an ein gekoppeltes Gerät.

Needs: impl, negtest

#### Scenario: Fremdes Gerät fragt an
- **WHEN** ein nicht gekoppeltes Gerät Messwerte anfordert
- **THEN** erhält es keine

### Requirement: Kein Blenden im Dunkeln
`req~USE-0005~1`

Verbindlichkeit: SHOULD

Die Statusleuchte blendet im abgedunkelten Raum nicht.

Needs: demo

#### Scenario: Gerät am Nachttisch
- **WHEN** das Gerät im abgedunkelten Raum einen Meter neben dem Betrachter steht
- **THEN** empfindet er die Statusleuchte nicht als störend

### Requirement: Messwerte von 30 Tagen
`req~REL-0001~1`

Verbindlichkeit: MUST

Der Speicher fasst die Messwerte von 30 Tagen bei einer Messung je Minute.

Needs: anal

#### Scenario: Speicherbedarf
- **WHEN** das Gerät 30 Tage lang jede Minute misst
- **THEN** ist kein Messwert überschrieben

### Requirement: Grenzwert an einer Stelle
`req~MNT-0001~1`

Verbindlichkeit: MUST

Sichtbarkeit: intern

Der Grenzwert des Alarms steht im Code an genau einer Stelle.

Needs: insp

#### Scenario: Durchsicht
- **WHEN** ein Entwickler den Code nach dem Grenzwert durchsucht
- **THEN** findet er genau eine Festlegung
