# klaerungsliste Specification

## Purpose

Offene Punkte, die nicht das Team erledigt, sondern ein anderer klären oder liefern muss – Fragen an den
Auftraggeber, Annahmen, Widersprüche und Zulieferungen –, stehen mit Zuständigem, Frist und Bezug auf
Anforderungen in einer Klärungsliste. Das Werkzeug prüft sie, zeigt je Zuständigem, was offen ist, und bringt
offene, bestätigte und geklärte Punkte in die Dokumente, die der Auftraggeber bekommt.

## Requirements

### Requirement: Klärungsliste als Tabelle
`req~KLA-0001~1`

Verbindlichkeit: MUST

Der Abschnitt `[klaerungen]` in `nachweis.toml` nennt mit `datei` eine Markdown-Datei; gelesen wird ihre erste Tabelle mit den Pflichtspalten `Nr`, `Art`, `Punkt`, `Zuständig` und `Status`, dazu wahlweise `Bezug`, `Frist` und `Antwort`, Spalten nach ihrem Namen, weitere Spalten übergangen.

Needs: impl, utest

#### Scenario: Liste lesen
- **WHEN** die Datei eine Einleitung und darunter eine Tabelle mit den Zeilen `K-001` und `K-002` enthält
- **THEN** gehören beide Punkte mit allen Angaben in dieser Reihenfolge zur Klärungsliste

#### Scenario: Andere Reihenfolge und weitere Spalten
- **WHEN** die Tabelle die Spalten in anderer Reihenfolge und zusätzlich eine Spalte `Quelle` hat
- **THEN** liest das Werkzeug dieselben Angaben, und die Spalte `Quelle` bleibt unbeachtet

#### Scenario: Senkrechter Strich im Text
- **WHEN** ein Punkt den Text `Spannung 12 V \| 24 V` enthält
- **THEN** lautet der Punkt „Spannung 12 V | 24 V“

#### Scenario: Ohne Abschnitt
- **WHEN** `nachweis.toml` keinen Abschnitt `[klaerungen]` hat
- **THEN** liest das Werkzeug keine Klärungsliste, und Prüfung und Dokumente verhalten sich wie ohne dieses Merkmal

### Requirement: Prüfung der Einträge
`req~KLA-0002~1`

Verbindlichkeit: MUST

`python -m nachweis pruefen` meldet mit Datei und Zeile eine fehlende Datei oder Pflichtspalte, eine leere oder doppelte Nummer, eine Art außer `Frage`, `Annahme`, `Widerspruch` und `Zulieferung`, einen Status außer `offen`, `geklärt` und `entfällt`, einen leeren Punkt oder Zuständigen und einen geklärten oder entfallenen Punkt ohne Antwort, und scheitert.

Needs: impl, utest

#### Scenario: Doppelte Nummer
- **WHEN** zwei Zeilen die Nummer `K-004` tragen
- **THEN** meldet die Prüfung einen Befund mit Datei, beiden Zeilen und `K-004` und scheitert

#### Scenario: Unbekannter Status
- **WHEN** ein Punkt den Status `erledigt` hat
- **THEN** meldet die Prüfung einen Befund, der die erlaubten Werte nennt, und scheitert

#### Scenario: Geklärt ohne Antwort
- **WHEN** ein Punkt den Status `geklärt` und keine Antwort hat
- **THEN** meldet die Prüfung einen Befund mit Datei und Zeile und scheitert

#### Scenario: Fehlende Pflichtspalte
- **WHEN** die Datei keine Tabelle mit einer Spalte `Zuständig` enthält
- **THEN** meldet die Prüfung einen Befund, der die fehlende Spalte nennt, und scheitert

#### Scenario: Fehlerfreie Liste
- **WHEN** jeder Punkt eine eindeutige Nummer, erlaubte Werte und, wo verlangt, eine Antwort hat
- **THEN** meldet die Prüfung zur Klärungsliste keinen Befund

### Requirement: Bezug auf Kennungen
`req~KLA-0003~1`

Verbindlichkeit: MUST

Die Spalte `Bezug` nennt, durch Kommas getrennt, Kurznamen gültiger Anforderungen wie `SAF-0001` oder Kennungen aus der Liste des Kundendokuments wie `LH-017`; `python -m nachweis pruefen` meldet jeden anderen Bezug mit Datei, Zeile und Bezug und scheitert, und ein leerer Bezug ist erlaubt.

Needs: impl, utest

#### Scenario: Anforderung und Kundenkennung
- **WHEN** ein Punkt den Bezug `SAF-0001, LH-017` hat, `SAF-0001` eine gültige Anforderung ist und `LH-017` in der Liste des Kundendokuments steht
- **THEN** meldet die Prüfung zu diesem Punkt keinen Befund

#### Scenario: Tippfehler
- **WHEN** ein Punkt den Bezug `SAF-001` hat und es keine Anforderung mit diesem Kurznamen gibt
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile und `SAF-001` und scheitert

#### Scenario: Ohne Kundendokument
- **WHEN** `nachweis.toml` keinen Abschnitt `[kundendokument]` hat und ein Punkt den Bezug `LH-017` nennt
- **THEN** meldet die Prüfung einen Befund für `LH-017`

#### Scenario: Allgemeiner Punkt
- **WHEN** ein Punkt keinen Bezug hat
- **THEN** meldet die Prüfung dazu keinen Befund

### Requirement: Liste der Beteiligten
`req~KLA-0004~1`

Verbindlichkeit: MUST

Nennt der Abschnitt `[klaerungen]` mit `beteiligte` eine Liste, meldet `python -m nachweis pruefen` jeden Zuständigen, der nicht darin steht, mit Datei und Zeile und scheitert; ohne diese Liste ist der Zuständige ein freier Text.

Needs: impl, utest

#### Scenario: Unbekannter Zuständiger
- **WHEN** `beteiligte` die Einträge „Muster GmbH“ und „Auftragnehmer“ hat und ein Punkt „Muster Gmbh“ als Zuständigen nennt
- **THEN** meldet die Prüfung einen Befund, der „Muster Gmbh“ und die erlaubten Einträge nennt, und scheitert

#### Scenario: Ohne Liste
- **WHEN** `[klaerungen]` keine Liste `beteiligte` hat
- **THEN** meldet die Prüfung zu keinem Zuständigen einen Befund

### Requirement: Fristen
`req~KLA-0005~1`

Verbindlichkeit: MUST

Die Spalte `Frist` nimmt ein Datum (`2027-01-15` oder `15.01.2027`), eine Baseline (`baseline/1.0`) oder freien Text; `python -m nachweis pruefen` meldet ein ungültiges Datum als Befund und nennt jeden offenen Punkt, dessen Datum vor heute liegt oder zu dessen Baseline ein Freigabedatensatz vorliegt, als Hinweis, ohne daran zu scheitern.

Needs: impl, utest

#### Scenario: Überfällig
- **WHEN** heute der 20.01.2027 ist und ein offener Punkt die Frist `2027-01-15` hat
- **THEN** nennt die Prüfung den Punkt als überfällig und endet erfolgreich

#### Scenario: Baseline schon freigegeben
- **WHEN** ein offener Punkt die Frist `baseline/1.0` hat und ein Freigabedatensatz zu `baseline/1.0` vorliegt
- **THEN** nennt die Prüfung den Punkt als verstrichen und endet erfolgreich

#### Scenario: Ungültiges Datum
- **WHEN** ein Punkt die Frist `2027-02-30` hat
- **THEN** meldet die Prüfung einen Befund mit Datei und Zeile und scheitert

#### Scenario: Freier Text
- **WHEN** ein Punkt die Frist „vor Projektstart“ hat
- **THEN** meldet die Prüfung dazu weder Befund noch Hinweis

#### Scenario: Geklärter Punkt
- **WHEN** ein geklärter Punkt eine verstrichene Frist hat
- **THEN** nennt die Prüfung ihn nicht

### Requirement: Übersicht je Zuständigem
`req~KLA-0006~1`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis klaerungen` gibt die offenen Punkte nach Zuständigem gruppiert aus, je Gruppe überfällige und verstrichene zuerst, dann nach Frist und Nummer, und schreibt sie als PDF in den Ausgabeordner, mit `--zustaendig` nur die Punkte dieses Zuständigen in eine eigene PDF; bei Befunden in der Liste schreibt er keine PDF und endet mit 1.

Needs: impl, utest

#### Scenario: Gruppen
- **WHEN** zwei offene Punkte „Muster GmbH“ und einer „Auftragnehmer“ als Zuständigen haben
- **THEN** nennt die Ausgabe zwei Gruppen mit zwei und einem Punkt, und `ausgabe/klaerungen.pdf` enthält alle drei

#### Scenario: Überfällig zuerst
- **WHEN** ein Zuständiger einen überfälligen Punkt `K-009` und einen Punkt `K-002` mit späterer Frist hat
- **THEN** steht `K-009` in seiner Gruppe vor `K-002`

#### Scenario: Ein Zuständiger
- **WHEN** der Befehl mit `--zustaendig "Muster GmbH"` läuft
- **THEN** entsteht `ausgabe/klaerungen-muster-gmbh.pdf` nur mit den offenen Punkten der Muster GmbH

#### Scenario: Befunde in der Liste
- **WHEN** die Klärungsliste einen Befund hat
- **THEN** entsteht keine PDF, die Ausgabe nennt den Befund, und der Befehl endet mit 1

#### Scenario: Nicht eingerichtet
- **WHEN** `nachweis.toml` keinen Abschnitt `[klaerungen]` hat
- **THEN** endet der Befehl mit 2 und nennt, wie man die Klärungsliste einrichtet

#### Scenario: Nichts offen
- **WHEN** kein Punkt offen ist
- **THEN** entsteht die PDF mit dem Satz „Keine offenen Punkte.“, und der Befehl endet mit 0

### Requirement: PDF der offenen Klärungen
`req~KLA-0007~1`

Verbindlichkeit: MUST

Die PDF der offenen Klärungen nennt auf der ersten Seite die Art des Dokuments, Projekt, Auftraggeber, Auftragnehmer, Stand und Zeitpunkt wie die übrigen Dokumente, führt je Zuständigem und Art die Punkte mit Nummer, Text, Bezug samt Titel und Frist auf und kennzeichnet überfällige und verstrichene Punkte mit Wort und Symbol.

Needs: impl, utest

#### Scenario: Erste Seite
- **WHEN** die PDF erzeugt wird
- **THEN** nennt ihre erste Seite „Offene Klärungen“, Projekt, Auftraggeber, Auftragnehmer, Commit und Zeitpunkt

#### Scenario: Was zu tun ist
- **WHEN** ein Zuständiger eine Frage und eine Annahme offen hat
- **THEN** stehen sie unter „Fragen – bitte beantworten“ und „Annahmen – bitte bestätigen oder berichtigen“

#### Scenario: Bezug mit Titel
- **WHEN** ein Punkt den Bezug `SAF-0001` hat und die Anforderung „Alarm bei Übertemperatur“ heißt
- **THEN** zeigt die PDF „SAF-0001 Alarm bei Übertemperatur“

#### Scenario: Überfällig
- **WHEN** ein offener Punkt überfällig ist
- **THEN** steht in seiner Frist „überfällig“ mit dem Symbol für „nicht erfüllt“

#### Scenario: Entwurf
- **WHEN** das Arbeitsverzeichnis nicht committete Änderungen hat
- **THEN** steht in der Fußzeile jeder Seite „ENTWURF“

### Requirement: Klärungen im Freigabedokument
`req~KLA-0008~1`

Verbindlichkeit: MUST

Gibt es eine Klärungsliste, nennt das Freigabedokument auf der ersten Seite die Zahl der offenen Punkte außer Annahmen und führt sie im Abschnitt „Klärungen“ vor dem Wortlaut der Anforderungen auf, alle unabhängig von ihrem Bezug, die mit der Frist dieser Baseline vorn unter eigener Überschrift; offene Punkte machen das Dokument nicht zum Entwurf.

Needs: impl, utest

#### Scenario: Fällig mit dieser Freigabe
- **WHEN** das Freigabedokument für `baseline/1.0` erzeugt wird und `K-001` offen ist mit der Frist `baseline/1.0`
- **THEN** steht `K-001` unter „Fällig mit dieser Freigabe“ vor den übrigen offenen Punkten, und die Ausgabe des Befehls nennt `K-001`

#### Scenario: Punkt ohne Bezug
- **WHEN** ein offener Punkt keinen Bezug auf eine Anforderung oder Kundenkennung hat
- **THEN** steht er im Abschnitt „Klärungen“ unter den offenen Punkten

#### Scenario: Zahl auf der ersten Seite
- **WHEN** drei Punkte offen sind, keiner davon eine Annahme, einer mit der Frist dieser Baseline
- **THEN** steht auf der ersten Seite „3 offene Klärungen, davon 1 vor dieser Freigabe fällig.“

#### Scenario: Kein Entwurf
- **WHEN** alles committet ist und Punkte offen sind
- **THEN** trägt das Freigabedokument keinen Entwurfsvermerk

#### Scenario: Ohne Klärungsliste
- **WHEN** `nachweis.toml` keinen Abschnitt `[klaerungen]` hat
- **THEN** enthält das Freigabedokument weder den Abschnitt noch den Satz auf der ersten Seite

### Requirement: Annahmen gelten mit der Freigabe als bestätigt
`req~KLA-0010~1`

Verbindlichkeit: MUST

Das Freigabedokument führt jede offene Annahme im Abschnitt „Klärungen“ unter „Mit dieser Freigabe bestätigte Annahmen“ auf, mit dem Satz, dass der Auftraggeber sie mit seiner Unterschrift bestätigt, und nennt ihre Zahl auf der ersten Seite; `python -m nachweis pruefen` nennt jede Annahme, die zum Tag einer freigegebenen Baseline offen war und es noch ist, als Hinweis.

Needs: impl, utest

#### Scenario: Annahme im Freigabedokument
- **WHEN** `K-003` eine offene Annahme ist
- **THEN** steht `K-003` unter „Mit dieser Freigabe bestätigte Annahmen“ mit dem Satz zur Unterschrift und nicht unter den offenen Punkten

#### Scenario: Erste Seite
- **WHEN** zwei Annahmen und sonst kein Punkt offen sind
- **THEN** steht auf der ersten Seite „Keine offenen Klärungen. 2 Annahmen gelten mit dieser Freigabe als bestätigt.“

#### Scenario: Nach der Freigabe
- **WHEN** `K-003` zum Tag `baseline/1.0` eine offene Annahme war, zu `baseline/1.0` ein Freigabedatensatz vorliegt und `K-003` noch offen ist
- **THEN** nennt die Prüfung `K-003` als Hinweis, dass die Annahme mit der Freigabe von `baseline/1.0` bestätigt ist und ihr Status nachzutragen ist, und endet erfolgreich

#### Scenario: Keine offene Annahme
- **WHEN** keine Annahme offen ist
- **THEN** fehlt die Überschrift „Mit dieser Freigabe bestätigte Annahmen“

### Requirement: Geklärte Punkte im Freigabedokument
`req~KLA-0011~1`

Verbindlichkeit: MUST

Das Freigabedokument führt im Abschnitt „Klärungen“ mit Antwort jeden Punkt auf, der geklärt ist oder entfällt und in der Klärungsliste zum Tag der vorigen Baseline offen war oder fehlte, unter „Seit <Baseline> geklärt“; ohne vorige Baseline oder ohne Klärungsliste dort jeden geklärten und entfallenen Punkt unter „Geklärt“.

Needs: impl, utest

#### Scenario: Seit der vorigen Baseline geklärt
- **WHEN** das Freigabedokument für `baseline/1.1` erzeugt wird und `K-002` in der Klärungsliste zum Tag `baseline/1.0` offen war und jetzt mit der Antwort „24 V“ geklärt ist
- **THEN** steht `K-002` mit der Antwort „24 V“ unter „Seit baseline/1.0 geklärt“

#### Scenario: Schon früher geklärt
- **WHEN** `K-001` schon in der Klärungsliste zum Tag `baseline/1.0` geklärt war
- **THEN** erscheint `K-001` im Freigabedokument für `baseline/1.1` nicht

#### Scenario: Erste Freigabe
- **WHEN** das erste Freigabedokument erzeugt wird und `K-001` geklärt ist
- **THEN** steht `K-001` mit seiner Antwort unter „Geklärt“

#### Scenario: Entfallen
- **WHEN** `K-005` seit der vorigen Baseline entfällt
- **THEN** steht `K-005` mit dem Wort „entfällt“ und seiner Antwort unter den geklärten Punkten

### Requirement: Offene Klärungen im Abnahmeprotokoll
`req~KLA-0012~1`

Verbindlichkeit: MUST

Gibt es eine Klärungsliste, nennt das Abnahmeprotokoll unter den offenen Punkten jeden offenen Punkt mit Nummer, Art, Text, Zuständigem und Frist, gekennzeichnet als ohne Einfluss auf das Urteil; Urteil, Rückgabewert, Prüfzeugnis und der Bericht `pruefzeugnis.json` bleiben davon unberührt.

Needs: impl, utest

#### Scenario: Offene Zulieferung
- **WHEN** `K-004` eine offene Zulieferung der Muster GmbH ist
- **THEN** nennt das Abnahmeprotokoll `K-004` mit Text und Zuständigem unter den offenen Punkten

#### Scenario: Urteil unberührt
- **WHEN** alle Anforderungen erfüllt sind und `K-004` offen ist
- **THEN** lautet das Urteil „abgeschlossen“, `python -m nachweis abnahme --streng` endet mit 0, und das Prüfzeugnis nennt `K-004` nicht

#### Scenario: Nichts offen
- **WHEN** kein Punkt der Klärungsliste offen ist
- **THEN** nennt das Abnahmeprotokoll keine Klärungen

#### Scenario: Ohne Klärungsliste
- **WHEN** `nachweis.toml` keinen Abschnitt `[klaerungen]` hat
- **THEN** ist das Abnahmeprotokoll wie ohne dieses Merkmal

### Requirement: Skill erklärt die Klärungsliste
`req~KLA-0009~1`

Verbindlichkeit: MUST

Der Skill `nachweis` ordnet Klärungen mit Dritten der Klärungsliste und eigene Aufgaben des Teams einem Issue zu, beschreibt den Ablauf „Klärungen führen“ und verbietet einem KI-Assistenten, eine Antwort einzutragen, die nicht ein Mensch gegeben hat.

Needs: impl, utest

#### Scenario: Zuordnung
- **WHEN** der Skill gelesen wird
- **THEN** nennt er für eine Frage an den Auftraggeber die Klärungsliste und für eine Aufgabe des Teams ein Issue

#### Scenario: Grenze
- **WHEN** der Abschnitt Grenzen des Skills gelesen wird
- **THEN** sagt er, dass ein KI-Assistent Punkte anlegen darf, eine Antwort aber nur mit Quelle einträgt, wenn ein Mensch sie gegeben hat

#### Scenario: Nach einer Freigabe
- **WHEN** der Ablauf „Klärungen führen“ gelesen wird
- **THEN** sagt er, dass nach einer Freigabe die mit ihr bestätigten Annahmen auf `geklärt` gesetzt werden, mit der Freigabe als Quelle
