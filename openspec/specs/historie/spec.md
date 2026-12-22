# historie Specification

## Purpose

Wer wissen will, wann eine Anforderung zu dem wurde, was sie heute ist, fragt die Git-Historie. Das Werkzeug liest
sie aus und zeigt je Anforderung jede Änderung: was sich am Wortlaut geändert hat, wer es war, wann es ankam, aus
welchem Änderungsvorschlag und in welcher Baseline die Fassung freigegeben ist. Das Protokoll ist eine interne
Unterlage; was der Auftraggeber über Änderungen erfährt, steht im Freigabedokument.

## Requirements

### Requirement: Stände der ersten Elternkette
`req~HIS-0001~1`

Verbindlichkeit: MUST

`python -m nachweis historie` geht die erste Elternkette des Stands `--bis` (Vorgabe `HEAD`) durch und wertet nur Stände aus, die einen Ordner mit Spezifikationen berühren; jeder ist ein übernommener Merge oder ein direkter Commit, wird mit seinem ersten Elternteil verglichen und mit der `nachweis.toml` dieses Stands gelesen.

Needs: impl, utest

#### Scenario: Übernommener Zweig
- **WHEN** ein Zweig mit drei Commits, von denen zwei die Anforderung `req~SAF-0001` ändern, per Merge-Commit in den Hauptzweig übernommen wird
- **THEN** hat `SAF-0001` für diese Übernahme genau einen Eintrag, und er nennt den Merge-Commit

#### Scenario: Direkter Commit
- **WHEN** ein Commit ohne Merge auf der ersten Elternkette die Spezifikation ändert
- **THEN** ist er ein eigener Stand mit eigenen Einträgen

#### Scenario: Stand ohne Spezifikation
- **WHEN** ein Stand nur Code und Tests ändert
- **THEN** entsteht zu ihm kein Eintrag

#### Scenario: Ordner der Spezifikationen umgezogen
- **WHEN** ein Stand `[trace] spezifikationen` in `nachweis.toml` ändert und die Dateien dorthin verschiebt
- **THEN** erscheint keine Anforderung deswegen als entfallen oder neu

#### Scenario: Bis zu einem Stand
- **WHEN** der Befehl mit `--bis baseline/1.0` läuft
- **THEN** endet die Historie mit dem Stand, auf den `baseline/1.0` zeigt

### Requirement: Änderung je Kennung
`req~HIS-0002~1`

Verbindlichkeit: MUST

Je Stand und Kennung ohne Revision entsteht höchstens ein Eintrag mit der Art neu, wieder aufgenommen, Revision alt → neu, Text geändert bei gleicher Revision, Feldzeile geändert oder entfallen, dazu jede geänderte Feldzeile mit altem und neuem Wert und der Unterschied im Wortlaut; Datei, Reihenfolge und Leerraum zählen nicht.

Needs: impl, utest

#### Scenario: Revision gestiegen
- **WHEN** ein Stand `SAF-0001` von Revision 1 auf Revision 2 hebt und dabei „28 °C“ durch „30 °C“ ersetzt
- **THEN** hat `SAF-0001` einen Eintrag „Revision 1 → 2“, dessen Unterschied „28 °C“ als entfernt und „30 °C“ als hinzugefügt zeigt

#### Scenario: Andere Datei
- **WHEN** eine Anforderung unverändert in eine andere `spec.md` wandert
- **THEN** entsteht zu ihr kein Eintrag

#### Scenario: Feldzeile
- **WHEN** die Zeile `Kundenkennung: LH-017` zu `Kundenkennung: LH-017, LH-018` wird und die Revision gleich bleibt
- **THEN** hat die Anforderung einen Eintrag „Feldzeile geändert“ mit „Kundenkennung: LH-017 → LH-017, LH-018“

#### Scenario: Nur Leerraum
- **WHEN** sich nur Zeilenumbrüche oder Leerzeichen einer Anforderung ändern
- **THEN** entsteht zu ihr kein Eintrag

#### Scenario: Wieder aufgenommen
- **WHEN** `SAF-0002` in einem Stand entfällt und in einem späteren wieder erscheint
- **THEN** hat `SAF-0002` die Einträge „entfallen“ und „wieder aufgenommen“

#### Scenario: Alte Schreibweise
- **WHEN** eine Anforderung ohne Zeile `Verbindlichkeit:` bei gleicher Revision die Zeile `Verbindlichkeit: MUST` bekommt
- **THEN** hat sie einen Eintrag „Feldzeile geändert“ mit „Verbindlichkeit: – → MUST“

### Requirement: Wer und wann
`req~HIS-0003~1`

Verbindlichkeit: MUST

Jeder Eintrag nennt das Datum des Stands, Commit, die Namen ohne Mailadresse aller Autoren und Mitautoren (`Co-Authored-By`) der Commits des Stands, die Spezifikationen berühren, bei einem Merge dessen Autor als den, der übernommen hat, und die PR-Nummer, wenn die Betreffzeile sie in der Form von GitHub nennt.

Needs: impl, utest

#### Scenario: Merge eines Pull Requests
- **WHEN** A. Autor und B. Autor auf einem Zweig die Spezifikation ändern und M. Merger den Zweig mit der Nachricht „Merge pull request #7 from org/zweig“ übernimmt
- **THEN** nennt der Eintrag A. Autor und B. Autor, „übernommen von M. Merger“ und „#7“

#### Scenario: Zusammengefasster Pull Request
- **WHEN** ein Commit auf der ersten Elternkette die Betreffzeile „Alarm schärfer (#12)“ hat
- **THEN** nennt der Eintrag „#12“ und den Autor des Commits

#### Scenario: Mitautor
- **WHEN** ein Commit die Zeile `Co-Authored-By: K. Assistent <k@example.com>` trägt
- **THEN** nennt der Eintrag K. Assistent unter den Autoren

#### Scenario: Keine Mailadresse
- **WHEN** die Historie auf Konsole, als PDF und als CSV ausgegeben wird
- **THEN** steht in keiner Ausgabe eine Mailadresse aus Git

### Requirement: Grund aus dem Änderungsvorschlag
`req~HIS-0004~1`

Verbindlichkeit: MUST

Legt ein Stand einen archivierten Änderungsvorschlag an, dessen Deltas eine Anforderung nennen, führt ihr Eintrag Name und Datum des Vorschlags und den ersten Absatz seines Abschnitts `## Why`; ein entfernter Block ohne Kennung wird über seinen Titel zugeordnet, und ohne passenden Vorschlag steht „ohne Änderungsvorschlag“.

Needs: impl, utest

#### Scenario: Vorschlag nennt die Anforderung
- **WHEN** ein Stand `openspec/changes/archive/2027-01-10-alarm-schaerfer/` anlegt und dessen Delta `SAF-0001` in Revision 2 unter `MODIFIED` führt
- **THEN** nennt der Eintrag von `SAF-0001` „alarm-schaerfer“, den 10.01.2027 und den ersten Absatz von `## Why`

#### Scenario: Zwei Vorschläge in einem Stand
- **WHEN** ein Stand zwei Vorschläge archiviert und nur einer `SAF-0001` nennt
- **THEN** nennt der Eintrag von `SAF-0001` nur diesen einen

#### Scenario: Entfernt ohne Kennung
- **WHEN** ein Delta unter `REMOVED` nur die Überschrift „Alarm quittieren“ führt und `req~SAF-0002` diesen Titel hatte
- **THEN** nennt der Eintrag „entfallen“ von `SAF-0002` diesen Vorschlag

#### Scenario: Ohne Vorschlag
- **WHEN** ein Stand eine Anforderung ändert, ohne einen Vorschlag zu archivieren
- **THEN** steht in ihrem Eintrag „ohne Änderungsvorschlag“

### Requirement: Freigaben in der Historie
`req~HIS-0005~1`

Verbindlichkeit: MUST

Für jede Baseline mit gültigem Freigabedatensatz, in deren Stand eine Anforderung vorkommt, führt deren Historie an der Stelle der Baseline eine Zeile mit Baseline, Datum der Freigabe, Unterzeichner und der Revision der Anforderung in diesem Stand.

Needs: impl, utest

#### Scenario: Freigegebene Fassung
- **WHEN** `baseline/1.0` einen gültigen Freigabedatensatz vom 10.12.2026 mit „M. Muster“ hat und `SAF-0001` dort in Revision 1 vorkommt
- **THEN** steht in der Historie von `SAF-0001` nach den Einträgen bis zu diesem Stand „freigegeben in baseline/1.0 am 10.12.2026 von M. Muster, Revision 1“

#### Scenario: Tag ohne Freigabedatensatz
- **WHEN** es den Tag `baseline/1.1` gibt, aber keinen gültigen Freigabedatensatz dazu
- **THEN** erscheint `baseline/1.1` in keiner Historie

#### Scenario: Später hinzugekommen
- **WHEN** `SAF-0003` erst nach `baseline/1.0` neu ist
- **THEN** nennt ihre Historie `baseline/1.0` nicht

### Requirement: Befehl historie
`req~HIS-0006~1`

Verbindlichkeit: MUST

`python -m nachweis historie [KENNUNG …]` nimmt Kennungen mit oder ohne `req~` und Revision, ohne Kennung alle, die je vorkamen, gibt je Anforderung ihre Einträge zeitlich geordnet aus und schreibt PDF und CSV in den Ausgabeordner; eine Kennung, die in keinem Stand vorkommt, beendet ihn mit 1, ein flacher Klon oder ein fehlendes Git-Repository mit 2 und einer Abhilfe.

Needs: impl, utest

#### Scenario: Eine Anforderung
- **WHEN** der Befehl mit `SAF-0001` oder mit der vollen Kennung samt `req~` und Revision läuft
- **THEN** gibt er nur die Historie von `SAF-0001` aus, und PDF und CSV enthalten nur sie

#### Scenario: Alle Anforderungen
- **WHEN** der Befehl ohne Kennung läuft und `SAF-0002` inzwischen entfallen ist
- **THEN** enthält die Ausgabe jede Anforderung, die in einem Stand vorkam, auch `SAF-0002`

#### Scenario: Unbekannte Kennung
- **WHEN** der Befehl mit `SAF-0099` läuft und es diese Kennung in keinem Stand gab
- **THEN** nennt er `SAF-0099`, schreibt keine Dateien und endet mit 1

#### Scenario: Flacher Klon
- **WHEN** das Repository flach geklont ist
- **THEN** schreibt der Befehl keine Dateien, nennt die Abhilfe `git fetch --unshallow --tags` und endet mit 2

#### Scenario: Arbeitsverzeichnis bleibt unberührt
- **WHEN** der Befehl gelaufen ist
- **THEN** sind im Arbeitsverzeichnis außer im Ausgabeordner keine Dateien verändert

### Requirement: PDF Änderungsprotokoll
`req~HIS-0007~1`

Verbindlichkeit: MUST

Die PDF `aenderungsprotokoll.pdf` hat die erste Seite der übrigen Dokumente mit dem Vermerk „Interne Unterlage“, danach eine Übersicht mit aktueller Revision, Zahl der Einträge und letzter Änderung je Anforderung und je Anforderung ihre Einträge und Freigaben, älteste zuerst; entfernte Wörter stehen durchgestrichen, hinzugefügte unterstrichen.

Needs: impl, utest

#### Scenario: Erste Seite
- **WHEN** die PDF erzeugt wird
- **THEN** nennt ihre erste Seite „Änderungsprotokoll“, „Interne Unterlage“, Projekt, Stand mit Commit und Zweig und den Zeitpunkt

#### Scenario: Übersicht
- **WHEN** `SAF-0001` drei Einträge hat, zuletzt am 10.01.2027, und `SAF-0002` entfallen ist
- **THEN** zeigt die Übersicht `SAF-0001` mit aktueller Revision, „3“ und dem 10.01.2027 und `SAF-0002` als entfallen

#### Scenario: Unterschied im Wortlaut
- **WHEN** ein Eintrag „28 °C“ durch „30 °C“ ersetzt
- **THEN** steht „28 °C“ durchgestrichen und „30 °C“ unterstrichen, lesbar auch in Graustufen

#### Scenario: Entwurf
- **WHEN** das Arbeitsverzeichnis nicht committete Änderungen hat
- **THEN** steht in der Fußzeile jeder Seite „ENTWURF“

### Requirement: CSV Änderungsprotokoll
`req~HIS-0008~1`

Verbindlichkeit: MUST

Die Datei `aenderungsprotokoll.csv` hat je Eintrag und je Freigabe eine Zeile mit den Spalten Kennung, Datum, Art, Revision vorher, Revision nachher, Titel, Wer, Übernommen von, Commit, PR, Baseline, Änderungsvorschlag, Wortlaut vorher und Wortlaut nachher, in UTF-8 mit Byte-Order-Mark und Semikolon wie die CSV der Nachweismatrix.

Needs: impl, utest

#### Scenario: Eintrag
- **WHEN** `SAF-0001` in einem Stand von Revision 1 auf 2 steigt
- **THEN** hat die CSV dazu eine Zeile mit Art „Revision“, „1“, „2“ und beiden Fassungen des Wortlauts

#### Scenario: Freigabe
- **WHEN** `SAF-0001` in `baseline/1.0` freigegeben ist
- **THEN** hat die CSV dazu eine Zeile mit Art „freigegeben“, Baseline `baseline/1.0` und dem Unterzeichner unter „Wer“

### Requirement: Umgestellte Kennungen
`req~HIS-0009~1`

Verbindlichkeit: MUST

Nennt der Abschnitt `[historie]` mit `umstellungen` CSV-Dateien mit den Spalten `alt` und `neu`, führt die Historie eine alte Kennung unter der neuen fort, mit dem Eintrag „Kennung umgestellt“ im Stand der Umstellung; ohne diese Angabe erscheint die alte Kennung als entfallen und die neue als neu.

Needs: impl, utest

#### Scenario: Umgestellt
- **WHEN** eine Umstellungsdatei die Zeile `req~alarm;req~SAF-0001` hat und ein Stand `req~alarm` durch `req~SAF-0001` ersetzt, beide in Revision 1
- **THEN** beginnt die Historie von `SAF-0001` mit den Einträgen von `req~alarm` und enthält „Kennung umgestellt: req~alarm → req~SAF-0001“

#### Scenario: Ohne Angabe
- **WHEN** `nachweis.toml` keinen Abschnitt `[historie]` hat
- **THEN** zeigt die Historie `req~alarm` als entfallen und `SAF-0001` als neu

#### Scenario: Datei fehlt
- **WHEN** eine in `umstellungen` genannte Datei fehlt oder keine Spalten `alt` und `neu` hat
- **THEN** nennt der Befehl die Datei, schreibt keine Dateien und endet mit 2
