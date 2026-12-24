# glossar Specification

## Purpose

Auftraggeber und Auftragnehmer verstehen unter denselben Wörtern dasselbe und halten das mit der Freigabe fest. Ein
Glossar erklärt die Begriffe des Projekts; das Werkzeug prüft es, führt die Begriffe im Freigabedokument vor den
Anforderungen auf und zeigt, welche Bedeutung sich seit der vorigen Baseline geändert hat.

## Requirements

### Requirement: Glossar als Tabelle
`req~GLO-0001~1`

Verbindlichkeit: MUST

Der Abschnitt `[glossar]` in `nachweis.toml` nennt mit `datei` eine Markdown-Datei; gelesen wird ihre erste Tabelle mit den Pflichtspalten `Begriff` und `Bedeutung`, dazu wahlweise `Kundenwort` und `Bezug`, Spalten nach ihrem Namen, weitere Spalten übergangen.

Needs: impl, utest

#### Scenario: Glossar lesen
- **WHEN** die Datei eine Einleitung und darunter eine Tabelle mit den Begriffen „Alarm“ und „Normalbetrieb“ enthält
- **THEN** gehören beide Begriffe mit allen Angaben zum Glossar

#### Scenario: Andere Reihenfolge und weitere Spalten
- **WHEN** die Tabelle die Spalten in anderer Reihenfolge und zusätzlich eine Spalte `Quelle` hat
- **THEN** liest das Werkzeug dieselben Angaben, und die Spalte `Quelle` bleibt unbeachtet

#### Scenario: Ohne Abschnitt
- **WHEN** `nachweis.toml` keinen Abschnitt `[glossar]` hat
- **THEN** liest das Werkzeug kein Glossar, und Prüfung und Dokumente verhalten sich wie ohne dieses Merkmal

### Requirement: Prüfung des Glossars
`req~GLO-0002~1`

Verbindlichkeit: MUST

`python -m nachweis pruefen` meldet mit Datei und Zeile eine fehlende Datei oder Pflichtspalte, einen leeren oder doppelten Begriff, eine leere Bedeutung und einen Bezug, der weder Kurzname einer gültigen Anforderung noch Kennung aus der Liste des Kundendokuments ist, und scheitert; Groß- und Kleinschreibung unterscheidet Begriffe nicht.

Needs: impl, utest

#### Scenario: Doppelter Begriff
- **WHEN** das Glossar in einer Zeile „Alarm“ und in einer anderen „alarm“ führt
- **THEN** meldet die Prüfung einen Befund mit Datei, beiden Zeilen und dem Begriff und scheitert

#### Scenario: Leere Bedeutung
- **WHEN** ein Begriff keine Bedeutung hat
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile und Begriff und scheitert

#### Scenario: Bezug auf eine unbekannte Kennung
- **WHEN** ein Begriff den Bezug `SAF-001` hat und es keine Anforderung mit diesem Kurznamen gibt
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile und `SAF-001` und scheitert

#### Scenario: Kundenwort gleich einem anderen Begriff
- **WHEN** „Abnahme“ das Kundenwort „Freigabe“ hat und „Freigabe“ selbst ein Begriff ist
- **THEN** meldet die Prüfung dazu keinen Befund

#### Scenario: Fehlerfreies Glossar
- **WHEN** jeder Begriff einmal vorkommt, eine Bedeutung hat und jeder Bezug eine bekannte Kennung ist
- **THEN** meldet die Prüfung zum Glossar keinen Befund

### Requirement: Begriffe im Freigabedokument
`req~GLO-0003~1`

Verbindlichkeit: MUST

Enthält das Glossar Begriffe, führt das Freigabedokument sie unmittelbar vor dem Wortlaut der Anforderungen im Abschnitt „Begriffe“ alphabetisch mit Bedeutung, Kundenwort und Bezug samt Titel auf und sagt dort, auf der ersten Seite und bei der Unterschrift, dass der Auftraggeber ihre Bedeutung mit der Freigabe bestätigt.

Needs: impl, utest

#### Scenario: Abschnitt Begriffe
- **WHEN** das Glossar „Normalbetrieb“ und „Alarm“ in dieser Reihenfolge führt und „Alarm“ das Kundenwort „Warnung“ und den Bezug `SAF-0001` hat
- **THEN** steht im Abschnitt „Begriffe“ zuerst „Alarm“ mit Bedeutung, „Warnung“ und „SAF-0001“ samt Titel der Anforderung, danach „Normalbetrieb“

#### Scenario: Umlaut in der Reihenfolge
- **WHEN** das Glossar „Azubi“, „Änderung“ und „Alarm“ führt
- **THEN** stehen sie in der Reihenfolge „Alarm“, „Änderung“, „Azubi“

#### Scenario: Erste Seite und Unterschrift
- **WHEN** das Glossar zwei Begriffe führt
- **THEN** steht auf der ersten Seite „2 Begriffe gelten mit dieser Freigabe als bestätigt.“, und der Satz über dem Unterschriftsfeld bestätigt die Bedeutung der aufgeführten Begriffe

#### Scenario: Ohne Glossar
- **WHEN** `nachweis.toml` keinen Abschnitt `[glossar]` hat oder das Glossar keinen Begriff führt
- **THEN** enthält das Freigabedokument weder den Abschnitt noch einen der Sätze

### Requirement: Geänderte Begriffe seit der vorigen Baseline
`req~GLO-0004~1`

Verbindlichkeit: MUST

Unter den Änderungen gegenüber der vorigen Baseline nennt das Freigabedokument jeden neuen und entfallenen Begriff und jeden mit anderer Bedeutung oder anderem Kundenwort, diesen mit bisheriger und neuer Fassung, markierten Unterschieden und je Anforderung aus seinem Bezug alter und neuer Revision oder „Revision gleich“; hatte die Baseline kein Glossar, steht dort ein Satz statt der Liste.

Needs: impl, utest, itest

#### Scenario: Geänderte Bedeutung bei gleicher Anforderung
- **WHEN** „Alarm“ seit `baseline/1.0` eine andere Bedeutung hat, sein Bezug `SAF-0001` nennt und `SAF-0001` unverändert ist
- **THEN** stehen im Freigabedokument für `baseline/1.1` beide Bedeutungen mit markierten Unterschieden und bei `SAF-0001` „Revision gleich“, und die Ausgabe des Befehls nennt „Alarm“

#### Scenario: Anforderung mit erhöhter Revision
- **WHEN** zugleich mit der Bedeutung von „Alarm“ die Revision von `SAF-0001` von 1 auf 2 stieg
- **THEN** steht beim Begriff „SAF-0001“ mit „Rev. 1 → Rev. 2“

#### Scenario: Neuer und entfallener Begriff
- **WHEN** seit der vorigen Baseline „Normalbetrieb“ hinzukam und „Ruhezustand“ wegfiel
- **THEN** steht „Normalbetrieb“ als neu und „Ruhezustand“ mit seiner letzten Bedeutung als entfallen da

#### Scenario: Nur Leerraum oder Bezug geändert
- **WHEN** sich an einem Begriff nur Leerzeichen, die Groß- und Kleinschreibung des Begriffs oder die Spalte `Bezug` geändert haben
- **THEN** gilt er als unverändert

#### Scenario: Vorige Baseline ohne Glossar
- **WHEN** das Projekt sein Glossar erst nach `baseline/1.0` angelegt hat
- **THEN** steht unter den Änderungen „In baseline/1.0 gab es noch kein Glossar; alle Begriffe sind neu.“, und die Begriffe sind dort nicht einzeln aufgeführt

### Requirement: Kein Freigabedokument mit fehlerhaftem Glossar
`req~GLO-0005~1`

Verbindlichkeit: MUST

`python -m nachweis freigabe` erzeugt das Freigabedokument nur, wenn die Prüfung zum Glossar keinen Befund hat; sonst nennt der Befehl die Befunde und endet mit Rückgabewert 1.

Needs: impl, utest

#### Scenario: Begriff ohne Bedeutung
- **WHEN** ein Begriff keine Bedeutung hat und `freigabe` aufgerufen wird
- **THEN** entsteht keine PDF-Datei, und die Ausgabe nennt den Befund mit Datei und Zeile

#### Scenario: Fehlerfrei
- **WHEN** das Glossar keinen Befund hat
- **THEN** entsteht das Freigabedokument, und der Befehl endet mit Rückgabewert 0

### Requirement: Glossar beim Umzug
`req~GLO-0006~1`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis umziehen` verschiebt auch die Datei des Glossars unter den gemeinsamen Ordner und stellt ihren Pfad in `nachweis.toml` um.

Needs: impl, utest

#### Scenario: Glossar an einem anderen Ort
- **WHEN** `nachweis.toml` das Glossar `docs/glossar.md` nennt und `umziehen` läuft
- **THEN** liegt es als `nachweis/glossar.md`, und `nachweis.toml` nennt diesen Pfad

### Requirement: Begriffe mit KI-Assistenten pflegen
`req~GLO-0007~1`

Verbindlichkeit: MUST

Der Skill `nachweis` beschreibt den Ablauf „Begriffe führen“, lässt einen KI-Assistenten nur Bedeutungen eintragen, die ein Mensch oder eine Unterlage genannt hat, und verlangt bei einer geänderten Bedeutung die Durchsicht aller Anforderungen, die den Begriff benutzen.

Needs: impl, utest

#### Scenario: Unbekannte Bedeutung
- **WHEN** der Ablauf „Begriffe führen“ gelesen wird
- **THEN** sagt er, dass ein Begriff ohne bekannte Bedeutung als Frage in die Klärungsliste kommt und nicht mit einer erfundenen Bedeutung ins Glossar

#### Scenario: Geänderte Bedeutung
- **WHEN** der Ablauf „Begriffe führen“ gelesen wird
- **THEN** sagt er, dass bei einer geänderten Bedeutung jede Anforderung mit dem Begriff durchgesehen wird und ihre Revision steigt, wenn sie dadurch etwas anderes verlangt
