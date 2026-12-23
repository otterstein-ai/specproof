## ADDED Requirements

### Requirement: Maßgeblich ist das Freigabedokument
`req~ABN-0021~1`

Verbindlichkeit: MUST

Das Freigabedokument nennt auf der ersten Seite seinen eigenen Wortlaut, bei Anforderungen mit Bildern auch diese, als maßgeblich und den Commit als den Stand im Repository, aus dem es erzeugt wurde.

Needs: impl, utest

#### Scenario: Erste Seite
- **WHEN** das Freigabedokument für einen Stand ohne Bilder erzeugt wird
- **THEN** steht auf der ersten Seite „Maßgeblich ist der Wortlaut in diesem Dokument; der Commit nennt den Stand im Repository, aus dem es erzeugt wurde.“

#### Scenario: Stand mit Bildern
- **WHEN** mindestens eine Anforderung des Stands ein Bild nennt
- **THEN** steht auf der ersten Seite „Maßgeblich sind Wortlaut und Bilder in diesem Dokument“

### Requirement: Bilder im Freigabedokument
`req~ABN-0022~1`

Verbindlichkeit: MUST

Das Freigabedokument zeigt jedes Bild, das eine Anforderung vor dem ersten Szenario in einer eigenen Zeile `![Beschreibung](Pfad)` nennt, an dieser Stelle der Aussage unverzerrt, höchstens so breit wie der Text und mit der Beschreibung darunter auf derselben Seite; das Prüfzeugnis nennt an dieser Stelle die Beschreibung.

Needs: impl, utest

#### Scenario: Bild zwischen zwei Absätzen
- **WHEN** eine Anforderung einen Absatz, die Zeile `![Startbild](bilder/start.png)` und einen weiteren Absatz enthält
- **THEN** zeigt das Freigabedokument zwischen den beiden Absätzen das Bild und darunter „Startbild“, und die Zeichenfolge `![` kommt nicht vor

#### Scenario: Großes Bild
- **WHEN** das Bild breiter ist als der Text
- **THEN** erscheint es verkleinert mit gleichem Seitenverhältnis innerhalb der Seitenränder

#### Scenario: Bild am Seitenende
- **WHEN** Bild und Beschreibung nicht mehr auf die Seite passen
- **THEN** stehen beide zusammen auf der nächsten Seite

#### Scenario: Prüfzeugnis
- **WHEN** das Prüfzeugnis eine Anforderung mit dem Bild „Startbild“ aufführt
- **THEN** steht an der Stelle des Bilds „Bild: Startbild“

### Requirement: Bilder in alter und neuer Fassung
`req~ABN-0023~1`

Verbindlichkeit: MUST

In den Fassungen einer geänderten oder entfallenen Anforderung zeigt das Freigabedokument die Bilder des jeweiligen Stands, ein geändertes in der neuen Fassung mit dem Vermerk „Bild geändert“, und an der Stelle eines nicht lesbaren alten Bilds einen Hinweis.

Needs: impl, utest

#### Scenario: Bild ersetzt
- **WHEN** das Bild „Startbild“ einer Anforderung gegenüber `baseline/1.0` einen anderen Inhalt hat
- **THEN** zeigt die alte Fassung das Bild aus `baseline/1.0` und die neue das aktuelle mit dem Vermerk „Bild geändert“

#### Scenario: Entfallene Anforderung
- **WHEN** eine Anforderung mit Bild aus `baseline/1.0` im aktuellen Stand fehlt
- **THEN** zeigt ihre Fassung unter „Entfallen“ das Bild aus `baseline/1.0`

#### Scenario: Altes Bild nicht lesbar
- **WHEN** sich das Bild aus `baseline/1.0` nicht lesen lässt
- **THEN** entsteht das Dokument, und an der Stelle des alten Bilds steht „Bild aus baseline/1.0 nicht lesbar“

## MODIFIED Requirements

### Requirement: Textänderung ohne Revisionssprung wird sichtbar
`req~ABN-0004~4`

Verbindlichkeit: MUST

Der Generator weist eine Anforderung, deren Titel, Text, Bilder, Needs-Zeile oder Szenarien sich gegenüber der vorigen Baseline geändert haben, deren Revision aber gleich geblieben ist, im Freigabedokument gesondert als „Text geändert, Revision gleich“ aus; eine geänderte Zeile `Änderungsgrund:` allein ist keine Änderung.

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

#### Scenario: Bild unter gleichem Namen ersetzt
- **WHEN** seit der vorigen Baseline nur der Inhalt der Bilddatei `bilder/start.png` einer Anforderung ein anderer ist und Text und Revision gleich blieben
- **THEN** steht die Anforderung im Freigabedokument unter „Text geändert, Revision gleich“

#### Scenario: Bild unverändert
- **WHEN** Text und Inhalt der Bilddatei gleich geblieben sind
- **THEN** gilt die Anforderung als unverändert
