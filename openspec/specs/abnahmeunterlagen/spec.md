# abnahmeunterlagen Specification

## Purpose

Die Abnahmeunterlagen begleiten ein Kundenprojekt an seinen drei formalen Zeitpunkten: Freigabe des
Anforderungsstands, Änderung danach und Abnahme der Lieferung. Sie entstehen aus dem Repository, damit
Kennungen, Texte, Commit und Ergebnisse im Dokument immer zum Repository passen.

## Requirements

### Requirement: Freigabedokument mit vollständigem Anforderungsstand
`req~ABN-0001~2`

Verbindlichkeit: MUST

Der Generator erzeugt ein Freigabedokument als PDF, das jede gültige Anforderung mit Kennung, Revision, Titel, Text und Szenarien aufführt und Projekt, Baseline-Bezeichnung, Commit, Erstellungszeitpunkt sowie ein Unterschriftsfeld für den Auftraggeber enthält.

Needs: impl, utest

#### Scenario: Vollständiger Stand
- **WHEN** das Freigabedokument für einen Stand mit drei gültigen Anforderungen erzeugt wird
- **THEN** enthält die PDF alle drei mit Kennung, Revision, Titel, Text und Szenarien sowie Baseline-Bezeichnung, Commit und Unterschriftsfeld

#### Scenario: Änderungen gegenüber der vorigen Baseline
- **WHEN** es eine frühere Baseline mit gültigem Freigabedatensatz gibt
- **THEN** führt das Dokument vor den Anforderungen die Änderungen gegenüber dieser Baseline auf

#### Scenario: Nicht committete Änderungen
- **WHEN** das Arbeitsverzeichnis nicht committete Änderungen hat
- **THEN** trägt das Dokument sichtbar den Vermerk „Entwurf – nicht freigabefähig“

### Requirement: Baseline nur mit belegter Freigabe
`req~ABN-0002~1`

Verbindlichkeit: MUST

Die Prüfung meldet jeden Git-Tag `baseline/*` als Befund, zu dem unter `freigaben/` kein Freigabedatensatz vorliegt, dessen Freigabedatensatz einen anderen Commit nennt als den, auf den der Tag zeigt, oder dessen genanntes Freigabedokument fehlt.

Needs: impl, utest, itest

#### Scenario: Tag ohne Freigabedatensatz
- **WHEN** der Tag `baseline/1.0` existiert und kein Freigabedatensatz ihn nennt
- **THEN** meldet die Prüfung einen Befund mit dem Namen des Tags und endet mit Rückgabewert 1

#### Scenario: Verschobener Tag
- **WHEN** der Freigabedatensatz einen anderen Commit nennt als den, auf den der Tag zeigt
- **THEN** meldet die Prüfung einen Befund, der beide Commits nennt

#### Scenario: Fehlendes Freigabedokument
- **WHEN** die im Freigabedatensatz genannte Datei nicht neben dem Datensatz liegt
- **THEN** meldet die Prüfung einen Befund, der Datensatz und Datei nennt

#### Scenario: Belegte Baseline
- **WHEN** Tag, Freigabedatensatz und Dokument zusammenpassen
- **THEN** meldet die Prüfung zu dieser Baseline keinen Befund

### Requirement: Änderungen gegenüber der vorigen Baseline
`req~ABN-0003~2`

Verbindlichkeit: MUST

Das Freigabedokument weist gegenüber der jüngsten früheren Baseline mit gültigem Freigabedatensatz jede Anforderung als neu, geändert (mit alter und neuer Revision) oder entfallen aus und zählt unveränderte Anforderungen nur; gibt es keine frühere Baseline, fehlt der Teil.

Needs: impl, utest, itest

#### Scenario: Neue, geänderte und entfallene Anforderung
- **WHEN** zwischen `baseline/1.0` und dem aktuellen Stand eine Anforderung hinzukam, eine von Revision 1 auf 2 stieg und eine entfiel
- **THEN** führt das Freigabedokument für `baseline/1.1` sie als neu, geändert (Rev. 1 → Rev. 2) und entfallen auf und zählt die übrigen als unverändert

#### Scenario: Arbeitsverzeichnis bleibt unberührt
- **WHEN** das Freigabedokument mit dem Vergleich gegen eine frühere Baseline erzeugt wird
- **THEN** sind danach im Arbeitsverzeichnis keine Dateien verändert

#### Scenario: Erste Baseline
- **WHEN** es keine frühere Baseline mit gültigem Freigabedatensatz gibt
- **THEN** enthält das Freigabedokument keinen Teil mit Änderungen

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

### Requirement: Abnahmeprotokoll aus demselben Lauf wie die Matrix
`req~ABN-0005~3`

Verbindlichkeit: MUST

Der Generator erzeugt ein Abnahmeprotokoll als PDF, das Projekt, Baseline, Commit mit seinen Tags und die Zusammenfassung der im selben Lauf erzeugten Nachweismatrix nennt, jede nicht erfüllte oder nicht geprüfte Anforderung als offenen Punkt aufführt und Felder für weitere Mängel, die Abnahmeerklärung und die Unterschriften beider Seiten enthält.

Needs: impl, utest

#### Scenario: Offene Punkte
- **WHEN** die Matrix eine Anforderung als „nicht erfüllt“ und eine als „nicht geprüft“ ausweist
- **THEN** stehen beide mit Kennung, Titel und Ergebnis als offene Punkte im Protokoll

#### Scenario: Gleicher Stand wie die Matrix
- **WHEN** das Abnahmeprotokoll erzeugt wird
- **THEN** wird im selben Lauf die Nachweismatrix geschrieben, und beide nennen denselben Commit, dieselben Tags und denselben Zeitpunkt

#### Scenario: Felder zum Ausfüllen
- **WHEN** das Abnahmeprotokoll erzeugt ist
- **THEN** enthält es eine Tabelle für weitere Mängel mit Einstufung und Frist, die drei Abnahmeerklärungen zum Ankreuzen und für Auftraggeber und Auftragnehmer je Ort und Datum, Name und Unterschrift

### Requirement: Kein abnahmefähiges Protokoll ohne sauberen, freigegebenen Stand
`req~ABN-0006~1`

Verbindlichkeit: MUST

Das Abnahmeprotokoll trägt sichtbar den Vermerk „Entwurf – nicht abnahmefähig“, wenn das Arbeitsverzeichnis nicht committete Änderungen hat oder die genannte Baseline keinen gültigen Freigabedatensatz hat.

Needs: impl, utest

#### Scenario: Baseline ohne Freigabe
- **WHEN** das Protokoll für eine Baseline erzeugt wird, zu der kein gültiger Freigabedatensatz vorliegt
- **THEN** trägt es den Vermerk und nennt den Grund

#### Scenario: Sauberer, freigegebener Stand
- **WHEN** alles committet ist und die Baseline einen gültigen Freigabedatensatz hat
- **THEN** trägt das Protokoll keinen Entwurfsvermerk

### Requirement: Entwurfsvermerk nennt seine Ursache
`req~ABN-0007~1`

Verbindlichkeit: MUST

Falls nicht committete Änderungen einen Stand zum Entwurf machen, dann nennt das Werkzeug in der Konsolenausgabe, in der Nachweismatrix, im Freigabedokument und im Abnahmeprotokoll die betroffenen Pfade, höchstens zehn in sortierter Reihenfolge, und zählt die übrigen.

Needs: impl, utest

#### Scenario: Liegengebliebene Testdateien
- **WHEN** nach dem Testlauf der nicht versionierte Ordner `__pycache__/` im Arbeitsverzeichnis liegt
- **THEN** nennt der Entwurfsvermerk den Pfad `__pycache__/`

#### Scenario: Viele Pfade
- **WHEN** 24 Pfade geändert oder nicht versioniert sind
- **THEN** nennt der Vermerk die ersten zehn und „und 14 weitere“

#### Scenario: Sauberer Stand
- **WHEN** das Arbeitsverzeichnis keine Änderungen hat
- **THEN** gibt es keinen Entwurfsvermerk und keine Pfadliste

### Requirement: Begründete Abweichungen im Abnahmeprotokoll
`req~ABN-0008~1`

Verbindlichkeit: MUST

Das Abnahmeprotokoll führt jede Anforderung, die „begründet nicht umgesetzt“ ist, in einem eigenen Abschnitt „Begründete Abweichungen“ mit Kennung, Titel, Begründung, Methode, Prüfer und Datum auf und nennt die Anforderungen mit dem Ergebnis „optional“ nur als Anzahl.

Needs: impl, utest

#### Scenario: Eine begründete Abweichung
- **WHEN** die Matrix eine Anforderung als „begründet nicht umgesetzt“ ausweist
- **THEN** steht sie mit Kennung, Titel, Begründung, Methode, Prüfer und Datum im Abschnitt „Begründete Abweichungen“ und nicht unter den offenen Punkten

#### Scenario: Optionale Anforderungen
- **WHEN** die Matrix zwei Anforderungen als „optional“ ausweist
- **THEN** nennt das Protokoll „2 optionale Anforderungen nicht umgesetzt“ und führt sie nicht einzeln auf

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

### Requirement: Alle Dokumente als PDF
`req~ABN-0012~1`

Verbindlichkeit: MUST

Das Werkzeug schreibt jedes Dokument für Menschen – Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis – als PDF und keines als HTML; die erste Seite nennt Art des Dokuments, Projekt, Auftraggeber, Auftragnehmer, Stand und Zeitpunkt, die Fußzeile jeder Seite Stand und Seite, und Kennungen und Ergebnisse stehen in der Schreibweise und mit den Symbolen des Prüfzeugnisses.

Needs: impl, utest

#### Scenario: Kein HTML
- **WHEN** `python -m nachweis ci` und `python -m nachweis freigabe` gelaufen sind
- **THEN** liegen im Ausgabeordner Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis als PDF, und keine Datei endet auf `.html`

#### Scenario: Was das Dokument ist
- **WHEN** eines der vier Dokumente erzeugt wird
- **THEN** nennt seine erste Seite die Art des Dokuments, Projekt, Auftraggeber, Auftragnehmer, Baseline, Commit mit seinen Tags und den Zeitpunkt

#### Scenario: Entwurf auf jeder Seite
- **WHEN** der Stand einen Vorbehalt hat
- **THEN** steht in der Fußzeile jeder Seite jedes der vier Dokumente „ENTWURF“

#### Scenario: Eine Schreibweise
- **WHEN** Abnahmeprotokoll oder Nachweismatrix eine Anforderung nennen
- **THEN** in der Form „SAF-0001 Rev. 1“ und ihr Ergebnis als Wort mit Symbol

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

### Requirement: Baseline und Zeitpunkt auf jeder Seite
`req~ABN-0024~2`

Verbindlichkeit: MUST

Die Fußzeile jeder Seite von Freigabedokument und Abnahmeprotokoll nennt neben Commit und Seite die Baseline und den Zeitpunkt, zu dem das Dokument erzeugt wurde.

Needs: impl, utest

#### Scenario: Einzelne Seite des Freigabedokuments
- **WHEN** ein Freigabedokument mit mehreren Seiten für `baseline/1.0` am 05.12.2026 um 14:43 Uhr entsteht
- **THEN** steht auf jeder Seite „Baseline baseline/1.0“, „05.12.2026, 14:43 Uhr“, der Commit und die Seitenzahl

#### Scenario: Entwurf mit eigener Fußzeile
- **WHEN** der Stand einen Vorbehalt hat und `nachweis.toml` eine eigene Fußzeile nennt
- **THEN** stehen auf jeder Seite auch der Vermerk „ENTWURF“ und die eigene Fußzeile, und kein Text überdeckt einen anderen

#### Scenario: Abnahmeprotokoll ohne Baseline
- **WHEN** ein Abnahmeprotokoll entsteht und das Projekt keine Baseline hat
- **THEN** steht auf jeder Seite „keine Baseline“ mit dem Zeitpunkt

#### Scenario: Viele Tags
- **WHEN** der Commit viele Tags trägt
- **THEN** fehlen die Tags in der Fußzeile, und die erste Seite nennt sie weiter

#### Scenario: Sehr langer Name der Baseline
- **WHEN** der Name der Baseline 200 Zeichen hat
- **THEN** steht er in der Fußzeile jeder Seite ganz und ohne eingefügte Zeichen über mehrere Zeilen verteilt, ebenso vollständig Zeitpunkt, Commit und Seitenzahl

### Requirement: Fußzeile vollständig und ohne Tags
`req~ABN-0025~1`

Verbindlichkeit: MUST

Die Fußzeile jedes Dokuments nennt jede ihrer Angaben ungekürzt und in gleicher Schriftgröße und den Commit ohne seine Tags. Was nicht in eine Zeile passt, steht in der nächsten, und kein Text der Seite überdeckt einen anderen.

Needs: impl, utest

#### Scenario: Viele Tags in jedem Dokument
- **WHEN** der Commit sechs Tags wie `geraet-0/v1.0.0` trägt
- **THEN** nennt die Fußzeile von Freigabedokument, Abnahmeprotokoll, Nachweismatrix, Prüfzeugnis, Klärungsliste und Änderungsprotokoll keinen davon, und die erste Seite nennt alle

#### Scenario: Zweite Zeile
- **WHEN** Baseline, Zeitpunkt und Commit nicht in eine Zeile passen
- **THEN** hat die Fußzeile zwei Zeilen mit allen drei Angaben, die Seitenzahl steht in der ersten, und die Seitenumbrüche sind dieselben wie bei einer Zeile

#### Scenario: Mehr als zwei Zeilen
- **WHEN** die Fußzeile drei oder mehr Zeilen braucht, der Stand einen Vorbehalt hat und `nachweis.toml` eine eigene Fußzeile nennt
- **THEN** endet der Text jeder Seite über der Fußzeile, und Entwurfsvermerk, Seitenzahl und eigene Fußzeile stehen frei

#### Scenario: Langer Name im Vergleich
- **WHEN** ein verglichener Stand einen Namen mit 56 Zeichen und ohne Bindestrich hat
- **THEN** nennt die Fußzeile des Vergleichs beide Namen ganz
