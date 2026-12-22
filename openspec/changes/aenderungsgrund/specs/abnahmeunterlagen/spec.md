## MODIFIED Requirements

### Requirement: Textänderung ohne Revisionssprung wird sichtbar
`req~ABN-0004~3`

Verbindlichkeit: MUST

Der Generator weist eine Anforderung, deren Titel, Text, Needs-Zeile oder Szenarien sich gegenüber der vorigen Baseline geändert haben, deren Revision aber gleich geblieben ist, im Freigabedokument gesondert als „Text geändert, Revision gleich“ aus; eine geänderte Zeile `Änderungsgrund:` allein ist keine Änderung.

Needs: impl, utest

#### Scenario: Umformulierung
- **WHEN** der Text einer Anforderung geändert wurde und die Revision gleich blieb
- **THEN** steht die Anforderung im Freigabedokument unter „Text geändert, Revision gleich“

#### Scenario: Nur Leerraum geändert
- **WHEN** sich nur Zeilenumbrüche oder Leerzeichen geändert haben
- **THEN** gilt die Anforderung als unverändert

#### Scenario: Nur der Änderungsgrund geändert
- **WHEN** seit der vorigen Baseline nur eine Zeile `Änderungsgrund:` hinzukam, wegfiel oder anders lautet
- **THEN** gilt die Anforderung als unverändert

## ADDED Requirements

### Requirement: Änderungsgrund je Anforderung
`req~ABN-0014~1`

Verbindlichkeit: MUST

Eine Anforderung nennt vor dem ersten Szenario in der Feldzeile `Änderungsgrund:`, warum sie geändert wurde; der Text reicht bis zur nächsten Leerzeile oder Feldzeile, mehrere solche Felder sind erlaubt, sie zählen weder zur Aussage noch zu den eigenen Kennungen, und ihre Änderung erhöht die Revision nicht.

Needs: impl, utest

#### Scenario: Grund über zwei Zeilen
- **WHEN** eine Anforderung das Feld `Änderungsgrund:` mit einem Text über zwei Zeilen und danach eine Leerzeile und die Aussage enthält
- **THEN** ist der ganze Text ihr Änderungsgrund, und die Aussage enthält nichts davon

#### Scenario: Schlüsselwort im Grund
- **WHEN** der Änderungsgrund „vorher SHOULD, jetzt MUST“ lautet
- **THEN** meldet die Prüfung dazu keinen Befund

#### Scenario: Kennung im Grund
- **WHEN** der Änderungsgrund von `FNC-0010` die Kennung von `FNC-0012` in Backticks nennt
- **THEN** hat `FNC-0010` weiter genau ihre eigene Kennung, und die Prüfung meldet dazu keinen Befund

### Requirement: Prüfung des Änderungsgrunds
`req~ABN-0020~1`

Verbindlichkeit: MUST

`python -m nachweis pruefen` meldet mit Datei und Zeile ein Feld `Änderungsgrund:` ohne Text und eine Anforderung, die einen Änderungsgrund, aber keine Aussage hat, und scheitert.

Needs: impl, utest

#### Scenario: Leeres Feld
- **WHEN** hinter `Änderungsgrund:` kein Text steht
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile und Titel der Anforderung und scheitert

#### Scenario: Fehlende Leerzeile
- **WHEN** die Aussage ohne Leerzeile auf den Änderungsgrund folgt und deshalb zu ihm zählt
- **THEN** meldet die Prüfung einen Befund, dass die Aussage fehlt und nach dem Änderungsgrund eine Leerzeile stehen soll, und scheitert

### Requirement: Grund der Änderung im Freigabedokument
`req~ABN-0015~1`

Verbindlichkeit: MUST

Das Freigabedokument nennt bei jeder Anforderung unter „Geändert“ und „Text geändert, Revision gleich“ jeden Änderungsgrund, der in der vorigen Baseline noch nicht bei ihr stand, und sonst „kein Grund angegeben“; haben sich nur die Zeilen `Kundenkennung:` oder `Teil von:` geändert, entfällt die Angabe „kein Grund angegeben“.

Needs: impl, utest

#### Scenario: Neuer Grund
- **WHEN** eine Anforderung seit `baseline/1.0` von Revision 1 auf 2 stieg und dabei den Änderungsgrund „früherer Alarm (K-002)“ bekam
- **THEN** steht bei ihr unter „Geändert“ der Text „früherer Alarm (K-002)“

#### Scenario: Grund einer früheren Änderung
- **WHEN** eine Anforderung in `baseline/1.1` schon den Änderungsgrund „früherer Alarm (K-002)“ trug, danach auf Revision 3 stieg und keinen weiteren Grund bekam
- **THEN** steht bei ihr im Freigabedokument für `baseline/1.2` „kein Grund angegeben“ und nicht „früherer Alarm (K-002)“

#### Scenario: Zwei Änderungen seit der vorigen Baseline
- **WHEN** eine Anforderung seit der vorigen Baseline zweimal geändert wurde und zwei neue Änderungsgründe trägt
- **THEN** nennt das Freigabedokument beide in der Reihenfolge der Spezifikation

#### Scenario: Nur die Zuordnung geändert
- **WHEN** sich an einer Anforderung nur die Zeile `Kundenkennung:` geändert hat und sie keinen Änderungsgrund trägt
- **THEN** steht bei ihr nicht „kein Grund angegeben“

### Requirement: Alte und neue Fassung im Freigabedokument
`req~ABN-0016~1`

Verbindlichkeit: MUST

Das Freigabedokument zeigt unter „Geändert“ und „Text geändert, Revision gleich“ je Anforderung die Fassung der vorigen Baseline vollständig über der neuen und unter „Entfallen“ die letzte Fassung, jede mit Titel, Verbindlichkeit, Aussage, Nachweisarten und Szenarien; haben sich nur die Zeilen `Kundenkennung:` oder `Teil von:` geändert, steht statt der Fassungen die Zeile mit altem und neuem Wert.

Needs: impl, utest, itest

#### Scenario: Geänderte Anforderung
- **WHEN** eine Anforderung zwischen `baseline/1.0` und dem aktuellen Stand von „28 °C“ in Revision 1 auf „26 °C“ in Revision 2 geändert wurde
- **THEN** steht unter „Geändert“ zuerst die vollständige Fassung mit „28 °C“, bezeichnet mit `baseline/1.0` und Revision 1, und darunter die vollständige mit „26 °C“ und Revision 2

#### Scenario: Entfallene Anforderung
- **WHEN** eine Anforderung aus `baseline/1.0` im aktuellen Stand fehlt
- **THEN** steht unter „Entfallen“ ihre Fassung aus `baseline/1.0` mit Aussage und Szenarien

#### Scenario: Nur die Kundenkennung geändert
- **WHEN** sich nur die Zeile `Kundenkennung: LH-017` zu `Kundenkennung: LH-017, LH-018` geändert hat
- **THEN** steht bei der Anforderung „LH-017 → LH-017, LH-018“, und ihre Aussage steht im Teil mit den Änderungen nicht

#### Scenario: Nur der Verweis auf die Oberanforderung geändert
- **WHEN** sich an `FNC-0011` nur die Zeile `Teil von:` von Revision 1 auf Revision 2 der Anforderung `FNC-0010` geändert hat
- **THEN** steht bei `FNC-0011` „Teil von FNC-0010 Rev. 1 → Rev. 2“ ohne die beiden Fassungen

### Requirement: Unterschiede sind ohne Farbe erkennbar
`req~ABN-0017~1`

Verbindlichkeit: MUST

In den beiden Fassungen einer geänderten Anforderung ist Entferntes in der alten durchgestrichen und Neues in der neuen unterstrichen, bei einem weitgehend neu geschriebenen Feld das ganze Feld; ein Satz vor der ersten Anforderung erklärt beide Zeichen, und gibt es im Wortlaut keinen Unterschied, sagt das Dokument es.

Needs: impl, utest

#### Scenario: Ein Wert geändert
- **WHEN** in der Aussage nur „28“ durch „26“ ersetzt wurde
- **THEN** ist in der alten Fassung nur „28“ durchgestrichen und in der neuen nur „26“ unterstrichen

#### Scenario: Verbindlichkeit geändert
- **WHEN** eine Anforderung von `SHOULD` auf `MUST` wechselt
- **THEN** ist in der alten Fassung „Soll“ durchgestrichen und in der neuen „Muss“ unterstrichen

#### Scenario: Neues Szenario
- **WHEN** die neue Fassung ein Szenario enthält, dessen Namen die alte nicht kennt
- **THEN** ist dieses Szenario in der neuen Fassung mit Namen und allen Schritten unterstrichen

#### Scenario: Weitgehend neu geschrieben
- **WHEN** weniger als die Hälfte der Wörter der Aussage übereinstimmt
- **THEN** ist die ganze alte Aussage durchgestrichen und die ganze neue unterstrichen

#### Scenario: Nur die Reihenfolge geändert
- **WHEN** sich nur die Reihenfolge der Szenarien geändert hat
- **THEN** sagt das Dokument bei der Anforderung, dass der Wortlaut gleich ist und sich nur Reihenfolge oder Auszeichnung geändert haben

### Requirement: Hinweis auf fehlenden Änderungsgrund
`req~ABN-0018~1`

Verbindlichkeit: MUST

`python -m nachweis pruefen` nennt die Anforderungen, die das Freigabedokument gegenüber der jüngsten Baseline mit gültigem Freigabedatensatz mit „kein Grund angegeben“ zeigte, in einem Hinweis, höchstens zehn in sortierter Reihenfolge, zählt die übrigen und scheitert daran nicht.

Needs: impl, utest

#### Scenario: Grund fehlt
- **WHEN** `SAF-0001` seit `baseline/1.0` auf Revision 2 stieg und keinen neuen Änderungsgrund trägt
- **THEN** nennt die Prüfung `SAF-0001` in einem Hinweis und endet mit dem Rückgabewert, den sie ohne diesen Hinweis hätte

#### Scenario: Viele ohne Grund
- **WHEN** 24 geänderte Anforderungen keinen neuen Änderungsgrund tragen
- **THEN** nennt ein einziger Hinweis die ersten zehn und „und 14 weitere“

#### Scenario: Grund vorhanden
- **WHEN** jede seit der Baseline geänderte Anforderung einen neuen Änderungsgrund trägt
- **THEN** gibt es diesen Hinweis nicht

#### Scenario: Ohne frühere Baseline
- **WHEN** es keine Baseline mit gültigem Freigabedatensatz gibt
- **THEN** gibt es diesen Hinweis nicht

### Requirement: Skill und Konventionen erklären den Änderungsgrund
`req~ABN-0019~1`

Verbindlichkeit: MUST

Der Skill `nachweis` und die Konventionen erklären, dass jede Änderung einer schon freigegebenen Anforderung einen Änderungsgrund in der Sprache des Auftraggebers bekommt, dass ein Grund aus einer früheren Baseline nicht zählt und dass ein KI-Assistent keinen Grund erfindet, sondern nachfragt.

Needs: impl, utest

#### Scenario: Ablauf zum Ändern
- **WHEN** der Ablauf zum Ändern einer Anforderung im Skill gelesen wird
- **THEN** verlangt er bei einer schon freigegebenen Anforderung die Zeile `Änderungsgrund:` und sagt, dass der Assistent nach dem Grund fragt, wenn ihn niemand genannt hat

#### Scenario: Beispiel in den Konventionen
- **WHEN** der Abschnitt der Konventionen zu den Feldzeilen gelesen wird
- **THEN** zeigt er ein Beispiel mit `Änderungsgrund:` über mehr als eine Zeile und sagt, dass danach eine Leerzeile steht
