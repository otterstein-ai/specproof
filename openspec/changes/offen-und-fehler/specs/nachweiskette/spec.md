## ADDED Requirements

### Requirement: Fehler und offene Anforderungen getrennt
`req~KET-0017~1`

Verbindlichkeit: MUST

`python -m nachweis pruefen` nennt Fehler und offene Anforderungen in zwei Gruppen mit ihrer Anzahl und fasst beides in der letzten Zeile zusammen. Offen ist eine Anforderung, der eine verlangte Nachweisart oder ein vollständiger Teil fehlt; jeder andere Befund ist ein Fehler. Eine offene Anforderung führt ebenso zum Rückgabewert 1 wie ein Fehler.

Needs: impl, utest, itest

#### Scenario: Nur Umsetzung fehlt
- **WHEN** 64 von 66 Anforderungen keinen Verweis haben und sonst nichts zu beanstanden ist
- **THEN** nennt die Ausgabe 64 offene Anforderungen mit ihren Kennungen und keine Gruppe „Fehler“, die letzte Zeile lautet „Ergebnis: kein Fehler, 64 Anforderungen offen“, und der Rückgabewert ist 1

#### Scenario: Fehler neben offenen Anforderungen
- **WHEN** im selben Projekt ein Verweis auf eine Anforderung zeigt, die es nicht gibt
- **THEN** steht er allein unter „Fehler“, und die letzte Zeile lautet „Ergebnis: 1 Fehler, 64 Anforderungen offen“

#### Scenario: Nur ein Fehler
- **WHEN** jede Anforderung belegt ist und die Klärungsliste einen Befund hat
- **THEN** steht der Befund unter „Fehler“, es gibt keine Gruppe „Offen“, und der Rückgabewert ist 1

#### Scenario: Was fehlt
- **WHEN** `SAF-0001` weder Umsetzung noch Test hat und `SAF-0002` nur der Test fehlt
- **THEN** steht `SAF-0001` unter „ohne impl, utest“ und `SAF-0002` unter „ohne utest“

#### Scenario: Oberanforderung mit offenem Teil
- **WHEN** einer Teilanforderung der Test fehlt
- **THEN** stehen Teil und Oberanforderung unter „Offen“, die Oberanforderung mit Datei, Zeile und offenem Teil

#### Scenario: Ausgenommene Anforderung
- **WHEN** eine Anforderung der Stufe `MAY` keine Umsetzung hat und sonst nichts fehlt
- **THEN** zählt sie nicht als offen, und die Prüfung meldet „Nachweiskette in Ordnung“

### Requirement: Fehlerhafter Verweis mit Fundstelle
`req~KET-0018~1`

Verbindlichkeit: MUST

Die Prüfung meldet als eigenen Fehler mit Datei und Zeile jeden Verweis auf eine Anforderung oder Revision, die nicht gilt, jeden Verweis mit einer Nachweisart, die die Anforderung nicht verlangt, und jeden Namen, der in mehreren Verweisen steht. Meldet OpenFastTrace mehr oder weniger Mängel, als die Prüfung zuordnen kann, ist auch das ein Fehler.

Needs: impl, utest, itest

#### Scenario: Unbekannte Anforderung
- **WHEN** `src/alarm.py` in Zeile 14 auf `FNC-0190` verweist und es diese Anforderung nicht gibt
- **THEN** nennt ein Fehler `src/alarm.py`, die Zeile 14 und `FNC-0190`, auch wenn daneben Anforderungen offen sind

#### Scenario: Andere Revision
- **WHEN** ein Verweis Revision 1 von `SAF-0002` nennt und Revision 2 gilt
- **THEN** nennt ein Fehler Datei, Zeile und die gültige Revision 2

#### Scenario: Nicht verlangte Nachweisart
- **WHEN** ein `itest`-Verweis auf eine Anforderung zeigt, die nur `impl` und `utest` verlangt
- **THEN** nennt ein Fehler Datei, Zeile und die Nachweisart `itest`

#### Scenario: Doppelter Testname
- **WHEN** `tests/test_a.py` und `tests/test_b.py` je einen Verweis mit dem Namen `test_alarm` enthalten
- **THEN** nennt je ein Fehler die eine Stelle und verweist auf die andere

#### Scenario: Verweis aus einer selbst gelesenen Datei
- **WHEN** ein Verweis ins Leere in einer Assemblerdatei steht oder ein Nachweisdatensatz eine nicht verlangte Nachweisart belegt
- **THEN** nennt der Fehler die Assemblerdatei mit Zeile oder den Datensatz, keine temporäre Datei

#### Scenario: Mangel ohne Zuordnung
- **WHEN** OpenFastTrace einen Mangel mehr zählt, als die Prüfung zugeordnet hat
- **THEN** nennt ein Fehler beide Zahlen und verweist auf den Bericht

## MODIFIED Requirements

### Requirement: Eine Lücke lässt die Prüfung scheitern
`req~KET-0006~3`

Verbindlichkeit: MUST

Die Prüfung schlägt fehl, wenn OpenFastTrace eine Lücke in der Nachweiskette meldet, und bricht ab, wenn OpenFastTrace kein Ergebnis liefert. Ausgenommen ist nur die fehlende Abdeckung einer Anforderung der Stufe `SHOULD`, die begründet nicht umgesetzt ist, und einer Anforderung der Stufe `MAY` ohne Umsetzung; diese Anforderungen nennt die Prüfung in ihrer Ausgabe.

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
