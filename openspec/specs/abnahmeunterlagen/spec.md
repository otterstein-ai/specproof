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
`req~ABN-0004~2`

Verbindlichkeit: MUST

Der Generator weist eine Anforderung, deren Titel, Text, Needs-Zeile oder Szenarien sich gegenüber der vorigen Baseline geändert haben, deren Revision aber gleich geblieben ist, im Freigabedokument gesondert als „Text geändert, Revision gleich“ aus.

Needs: impl, utest

#### Scenario: Umformulierung
- **WHEN** der Text einer Anforderung geändert wurde und die Revision gleich blieb
- **THEN** steht die Anforderung im Freigabedokument unter „Text geändert, Revision gleich“

#### Scenario: Nur Leerraum geändert
- **WHEN** sich nur Zeilenumbrüche oder Leerzeichen geändert haben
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
`req~ABN-0009~3`

Verbindlichkeit: MUST

Freigabedokument und Prüfzeugnis zeigen jede Anforderung ohne Markdown-Zeichen, die Verbindlichkeit in Worten fett unmittelbar vor der Aussage, die verlangten Nachweisarten in Worten und die Szenarien als Schritte mit Schlüsselwort und Text, und sie bezeichnen die Verbindlichkeit als „Verbindlichkeit“, nicht als „Stufe“.

Needs: impl, utest

#### Scenario: Feldformat
- **WHEN** eine Anforderung mit `Verbindlichkeit: MUST`, Aussage, `Needs: impl, utest` und einem Szenario im Freigabedokument erscheint
- **THEN** zeigt es „Verbindlichkeit MUST“, „Muss:“ unmittelbar vor der Aussage, „Umsetzung, automatischer Test“ und das Szenario als Tabelle mit den Schlüsselwörtern `WHEN` und `THEN`, ohne `**`, Backticks oder die Zeile `Needs:`

#### Scenario: Verbot
- **WHEN** eine Anforderung `Verbindlichkeit: MUST NOT` und die Aussage „Das System versendet Erklärungen automatisch.“ hat
- **THEN** steht im Freigabedokument und im Prüfzeugnis unmittelbar vor dieser Aussage „Darf nicht:“

#### Scenario: Jede Verbindlichkeit
- **WHEN** je eine Anforderung mit `MUST`, `MUST NOT`, `SHOULD`, `SHOULD NOT` und `MAY` erscheint
- **THEN** steht vor ihren Aussagen in dieser Reihenfolge „Muss:“, „Darf nicht:“, „Soll:“, „Soll nicht:“ und „Darf:“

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
