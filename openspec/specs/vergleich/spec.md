# vergleich Specification

## Purpose

Wer Anforderungen überarbeitet hat oder mit dem Auftraggeber über Änderungen spricht, will sie lesen wie ein Dokument und
dabei jede Änderung sehen, bis auf den einzelnen Buchstaben. Das Werkzeug vergleicht dafür zwei beliebige Stände oder einen
offenen Änderungsvorschlag mit den gültigen Anforderungen und schreibt ein PDF, in dem Entferntes rot und Neues grün
hinterlegt ist. Das Dokument dient dem Lesen und Besprechen; freigegeben wird mit dem Freigabedokument.

## Requirements

### Requirement: Zwei frei wählbare Stände
`req~VGL-0001~1`

Verbindlichkeit: MUST

`python -m nachweis vergleich [VON] [BIS]` vergleicht die Anforderungen zweier Stände, jeder ein Tag, Branch oder Commit; ohne `BIS` ist der zweite der Arbeitsstand samt nicht eingecheckter Änderungen, ohne jede Angabe der erste der letzte Commit, und außer dem erzeugten Dokument ändert der Befehl keine Datei.

Needs: impl, utest, itest

#### Scenario: Zwei Baselines
- **WHEN** `vergleich baseline/1.0 baseline/1.1` läuft, während im Arbeitsverzeichnis eine weitere Änderung liegt
- **THEN** zeigt das Dokument die Unterschiede zwischen den beiden Baselines, und die weitere Änderung kommt nicht vor

#### Scenario: Ohne Angabe
- **WHEN** eine Anforderung geändert und nicht eingecheckt ist und `vergleich` ohne Angabe läuft
- **THEN** zeigt das Dokument genau diese Änderung gegenüber dem letzten Commit

#### Scenario: Branch und Tag mit gleichem Namen
- **WHEN** es einen Branch und einen Tag `baseline/1.0` auf verschiedenen Commits gibt und `vergleich baseline/1.0` läuft
- **THEN** gilt der Tag

#### Scenario: Unbekannter Stand
- **WHEN** ein angegebener Stand im Repository nicht vorkommt
- **THEN** nennt der Befehl ihn, schreibt kein Dokument und endet mit 2

#### Scenario: Kein Unterschied
- **WHEN** die Anforderungen und Begriffe beider Stände gleich sind
- **THEN** sagt der Befehl das, schreibt kein Dokument und endet mit 0

### Requirement: Offenen Vorschlag vergleichen
`req~VGL-0002~1`

Verbindlichkeit: MUST

`python -m nachweis vergleich --vorschlag NAME` vergleicht die gültigen Anforderungen des Arbeitsstands mit denen, die nach der Übernahme des Änderungsvorschlags `openspec/changes/NAME` gälten.

Needs: impl, utest

#### Scenario: Geänderte, neue und entfernte Anforderung
- **WHEN** der Vorschlag eine Anforderung ändert, eine hinzufügt und eine entfernt
- **THEN** zeigt das Dokument sie als geändert, neu und entfallen und alle übrigen als unverändert

#### Scenario: Umbenannte Anforderung
- **WHEN** der Vorschlag nur die Überschrift einer Anforderung umbenennt
- **THEN** zeigt das Dokument die Anforderung unter ihrer Kennung einmal, mit der Änderung in der Überschrift

#### Scenario: Vorschlag passt nicht
- **WHEN** der Vorschlag eine Anforderung ändert, die es unter den gültigen nicht gibt
- **THEN** nennt der Befehl sie, schreibt kein Dokument und endet mit 2

#### Scenario: Unbekannter Vorschlag
- **WHEN** es unter `openspec/changes/` keinen Vorschlag mit diesem Namen gibt
- **THEN** nennt der Befehl die offenen Vorschläge und endet mit 2

### Requirement: Dokument zum Lesen
`req~VGL-0003~1`

Verbindlichkeit: MUST

`vergleich.pdf` im Ausgabeordner nennt auf der ersten Seite beide Stände mit Name, Commit und Zeitpunkt, die Zahl der neuen, geänderten, entfallenen und unveränderten Anforderungen, die Bedeutung der Markierungen und dass es keine Freigabe ist, und führt danach alle Anforderungen beider Stände im Wortlaut auf, mit `--nur-geaenderte` nur die neuen, geänderten und entfallenen.

Needs: impl, utest

#### Scenario: Ganzes Dokument
- **WHEN** von drei Anforderungen eine geändert ist
- **THEN** stehen alle drei im Wortlaut da, und nur die geänderte enthält Markierungen

#### Scenario: Nur geänderte
- **WHEN** derselbe Vergleich mit `--nur-geaenderte` läuft
- **THEN** steht nur die geänderte im Wortlaut da, und das Dokument nennt zwei weggelassene

#### Scenario: Entfallene Anforderung
- **WHEN** eine Anforderung im zweiten Stand fehlt
- **THEN** steht sie als entfallen markiert an ihrer bisherigen Stelle

#### Scenario: Im Gespräch mit dem Auftraggeber
- **WHEN** der Vergleich eingecheckte Stände mit Autoren, Commit-Nachrichten und archivierten Vorschlägen umfasst
- **THEN** nennt das Dokument weder Autoren noch Commit-Nachrichten noch die Begründung aus einem Vorschlag

#### Scenario: Arbeitsstand
- **WHEN** der zweite Stand der Arbeitsstand mit nicht eingecheckten Änderungen ist
- **THEN** nennt die erste Seite ihn „Arbeitsstand, nicht eingecheckt“ mit dem Zeitpunkt der Erzeugung

### Requirement: Markierung bis auf den Buchstaben
`req~VGL-0004~1`

Verbindlichkeit: MUST

Beide Fassungen stehen in einem Text, Entferntes rot hinterlegt und durchgestrichen vor Neuem, das grün hinterlegt und unterstrichen ist; bei einem nur teilweise geänderten Wort sind die geänderten Zeichen kräftig und der Rest des Worts blass hinterlegt, eine Zahl ist mit ihrer Einheit immer ganz markiert, und Unverändertes trägt keine Markierung.

Needs: impl, utest

#### Scenario: Ein Buchstabe
- **WHEN** „Messwert“ zu „Messwerte“ wird
- **THEN** steht „Messwert“ blass rot, „Messwert“ blass grün und nur das „e“ kräftig grün da

#### Scenario: Zahl mit Einheit
- **WHEN** „28 °C“ zu „30 °C“ wird
- **THEN** ist „28 °C“ ganz kräftig rot und „30 °C“ ganz kräftig grün markiert

#### Scenario: Anderes Wort
- **WHEN** „Taste“ durch „Knopf“ ersetzt wird
- **THEN** sind beide Wörter ganz kräftig markiert

#### Scenario: Ergänzter Satz
- **WHEN** hinter einem unveränderten Satz ein neuer steht
- **THEN** ist der neue kräftig grün und der unveränderte ohne Markierung

#### Scenario: Weitgehend neu geschrieben
- **WHEN** weniger als die Hälfte der Wörter eines Satzes übereinstimmt
- **THEN** steht erst der ganze alte Satz kräftig rot da, dann der ganze neue kräftig grün

#### Scenario: Nur Leerraum
- **WHEN** sich nur Zeilenumbrüche oder Leerzeichen geändert haben
- **THEN** ist nichts markiert, und die Anforderung zählt als unverändert

### Requirement: Verschobener Text
`req~VGL-0005~1`

Verbindlichkeit: MUST

Ein Satz der Aussage, ein Schritt oder ein Szenario, das innerhalb derselben Anforderung wortgleich an anderer Stelle steht, ist am bisherigen Ort blass rot mit dem Hinweis „verschoben, war hier“ und am neuen blass grün mit „verschoben, steht jetzt hier“ gezeigt.

Needs: impl, utest

#### Scenario: Szenarien vertauscht
- **WHEN** zwei Szenarien einer Anforderung nur die Plätze tauschen
- **THEN** trägt ein Szenario an beiden Orten die blasse Markierung mit Hinweis, und nichts ist kräftig markiert

#### Scenario: In eine andere Anforderung gewandert
- **WHEN** ein Satz aus einer Anforderung in eine andere wandert
- **THEN** ist er in der einen kräftig als entfernt und in der anderen kräftig als neu markiert

#### Scenario: Anforderung an anderer Stelle
- **WHEN** eine Anforderung unverändert in eine andere `spec.md` wandert
- **THEN** zählt sie als unverändert

### Requirement: Angaben und Bilder im Vergleich
`req~VGL-0006~1`

Verbindlichkeit: MUST

Titel, Revision, Verbindlichkeit, Nachweisarten, Änderungsgrund und die übrigen Feldzeilen folgen denselben Regeln wie der Wortlaut, ein ausgetauschtes Bild steht mit dem bisherigen rot und dem neuen grün gerahmt und beschriftet da, und umgestellte Kennungen aus `[historie] umstellungen` gelten als dieselbe Anforderung.

Needs: impl, utest

#### Scenario: Neue Revision
- **WHEN** `SAF-0001` von Revision 1 auf Revision 2 steigt
- **THEN** steht bei der Anforderung „Rev. 1“ als entfernt und „Rev. 2“ als neu

#### Scenario: Andere Verbindlichkeit
- **WHEN** eine Anforderung von `SHOULD` auf `MUST` wechselt
- **THEN** ist „Soll“ als entfernt und „Muss“ als neu markiert

#### Scenario: Bild ausgetauscht
- **WHEN** ein Bild unter gleichem Namen einen anderen Inhalt hat
- **THEN** stehen beide Bilder da, das bisherige rot gerahmt mit „bisher“, das neue grün gerahmt mit „neu“, und die Anforderung zählt als geändert

#### Scenario: Umgestellte Kennung
- **WHEN** `req~alarm` nach der Umstellungsliste zu `req~SAF-0001` wurde und der Wortlaut gleich ist
- **THEN** steht die Anforderung einmal da, mit der Änderung an der Kennung

### Requirement: Begriffe im Vergleich
`req~VGL-0007~1`

Verbindlichkeit: MUST

Hat einer der beiden Stände ein lesbares Glossar, stehen vor den Anforderungen dessen Begriffe mit Bedeutung und Kundenwort nach denselben Regeln markiert, mit `--nur-geaenderte` nur die neuen, geänderten und entfallenen.

Needs: impl, utest

#### Scenario: Geänderte Bedeutung
- **WHEN** sich zwischen den Ständen nur die Bedeutung von „Alarm“ ändert
- **THEN** zeigt das Dokument „Alarm“ mit der markierten Änderung, auch wenn keine Anforderung geändert ist

#### Scenario: Ohne Glossar
- **WHEN** keiner der Stände ein Glossar hat
- **THEN** enthält das Dokument keinen Abschnitt „Begriffe“

### Requirement: Ausgabe des Vergleichs
`req~VGL-0008~1`

Verbindlichkeit: MUST

Der Befehl gibt beide Stände mit Name, Commit und Zeitpunkt aus, die Zahl der neuen, geänderten, entfallenen und unveränderten Anforderungen, jede davon außer den unveränderten mit Kurzname, Titel und Art der Änderung und den Pfad des Dokuments.

Needs: impl, utest

#### Scenario: Stände und Änderungen
- **WHEN** zwischen `baseline/1.0` und dem Arbeitsstand `SAF-0001` von Revision 1 auf 2 stieg und `USE-0001` entfiel
- **THEN** nennt die Ausgabe `baseline/1.0` mit Commit und Datum, den Arbeitsstand, `SAF-0001` mit „Rev. 1 → Rev. 2“ und `USE-0001` als entfallen

### Requirement: Stände mit freien Worten nennen
`req~VGL-0009~1`

Verbindlichkeit: MUST

Der Skill `nachweis` beschreibt, wie ein KI-Assistent aus einer Beschreibung in freien Worten zwei Stände oder einen Vorschlag bestimmt, und verlangt, dass er sie mit Name, Commit und Datum nennt, bevor er das Dokument erzeugt, und bei mehreren passenden Deutungen fragt.

Needs: impl, utest

#### Scenario: Die neuesten Änderungen
- **WHEN** der Ablauf „Stände vergleichen“ gelesen wird
- **THEN** sagt er für „die neuesten Änderungen“, in welcher Reihenfolge nicht eingecheckte Änderungen, ein offener Vorschlag und der letzte Commit mit geänderten Anforderungen gelten

#### Scenario: Mehrere Deutungen
- **WHEN** der Ablauf „Stände vergleichen“ gelesen wird
- **THEN** verlangt er eine Rückfrage, wenn eine Beschreibung auf mehrere Stände passt
