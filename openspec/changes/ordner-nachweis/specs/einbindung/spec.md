## MODIFIED Requirements

### Requirement: Grundausstattung ohne Überschreiben
`req~EIN-0005~5`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis init` legt `nachweis.toml` mit Standardlegende, die Ordner der Nachweise und Freigaben, die Konventionen mit Werkzeugversion und die OpenSpec-Regeln an, ohne vorhandene `nachweis.toml` unter `nachweis/`, sonst an deren Pfaden; er ändert keine vorhandene Datei außer veralteten Anweisungen, nennt bei vorhandenen Dateien, was fehlt, und als nächsten Schritt `openspec init`.

Needs: impl, utest

#### Scenario: Leeres Projekt
- **WHEN** `init` in einem Ordner ohne diese Dateien läuft
- **THEN** sind `nachweis.toml`, `nachweis/konventionen.md`, `nachweis/nachweise/README.md`, `nachweis/freigaben/README.md`, `openspec/config.yaml` und `.gitignore` angelegt, und die Ausgabe nennt jede als „angelegt“

#### Scenario: Pfade in der Vorlage
- **WHEN** `init` in einem Ordner ohne `nachweis.toml` läuft, mit oder ohne `--ohne-code`
- **THEN** nennt `nachweis.toml` `nachweis/nachweise` als Ordner der Nachweise, `nachweis/freigaben` als Ordner der Freigaben, `nachweis/konventionen.md` als Konventionen und `nachweis/nachweise/mutation.json` als Mutationsvermerk

#### Scenario: Bestehendes Projekt mit bisherigen Pfaden
- **WHEN** `init` in einem Ordner läuft, dessen `nachweis.toml` die Schlüssel `nachweise`, `freigaben` und `konventionen` nicht enthält
- **THEN** legt `init` fehlende Konventionen unter `docs/konventionen.md` und fehlende README unter `nachweise/` und `freigaben/` an und nichts unter `nachweis/`

#### Scenario: Standardlegende
- **WHEN** `init` in einem Ordner ohne `nachweis.toml` läuft, mit oder ohne `--ohne-code`
- **THEN** enthält `nachweis.toml` den Abschnitt `[kuerzel]` mit den Kürzeln `FNC`, `PFM`, `INF`, `SAF`, `SEC`, `REL`, `USE`, `MNT` und `REG` und je einem Bereich, und `python -m nachweis pruefen` meldet zur Legende keinen Befund

#### Scenario: Vorhandene Datei
- **WHEN** `nachweis.toml` oder `openspec/config.yaml` schon existiert
- **THEN** bleibt die Datei unverändert, und die Ausgabe nennt sie als „vorhanden, unverändert“, auch wenn `nachweis.toml` keinen Abschnitt `[kuerzel]` hat

#### Scenario: OpenSpec-Regeln fehlen
- **WHEN** `openspec/config.yaml` existiert und eine Regel aus der Vorlage nicht enthält
- **THEN** gibt die Ausgabe die Regeln zum Übernehmen aus

#### Scenario: OpenSpec-Regeln vorhanden
- **WHEN** `openspec/config.yaml` existiert und jede Regel aus der Vorlage enthält
- **THEN** gibt die Ausgabe zu dieser Datei keinen Hinweis

#### Scenario: Vorhandene .gitignore
- **WHEN** `.gitignore` existiert und die Zeile `ausgabe/` oder `.cache/` fehlt
- **THEN** nennt die Ausgabe die fehlenden Zeilen zum Aufnehmen, und enthält die Datei beide, gibt es zu ihr keinen Hinweis

#### Scenario: Zweiter Aufruf
- **WHEN** `init` zweimal nacheinander in einem leeren Ordner läuft
- **THEN** nennt der zweite Aufruf jede Datei als „vorhanden, unverändert“ und gibt außer den nächsten Schritten keinen Hinweis

#### Scenario: Projekt ohne Software
- **WHEN** `init --ohne-code` läuft
- **THEN** nennt `nachweis.toml` als Quellen nur die Spezifikationen und keine JUnit-Dateien, und eine Beispielanforderung mit dem Kurznamen `FNC-0001` verlangt `Needs: meas`

#### Scenario: Nächster Schritt OpenSpec
- **WHEN** `init` läuft
- **THEN** nennt die Ausgabe `openspec init --tools` mit fester Version als nächsten Schritt, ohne `--language`, und begründet das mit der Sprache in `openspec/config.yaml`

### Requirement: Anweisungen für KI-Assistenten
`req~EIN-0009~2`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis init` legt `AGENTS.md` mit einem Abschnitt zu `nachweis`, eine `CLAUDE.md`, die sie einbindet, und den Skill `nachweis` unter `.claude/skills/` und `.agents/skills/` an; der Abschnitt nennt Regeln für Anforderungen und Verweise und die Prüfbefehle, verbietet, Nachweis- und Freigabedatensätze anzulegen oder zu ändern und Tags zu setzen, und nennt Ordner und Konventionen mit den Pfaden aus `nachweis.toml`.

Needs: impl, utest

#### Scenario: Leeres Projekt
- **WHEN** `init` in einem Ordner ohne `AGENTS.md`, `CLAUDE.md` und Skill läuft
- **THEN** sind `AGENTS.md`, `CLAUDE.md`, `.claude/skills/nachweis/SKILL.md` und `.agents/skills/nachweis/SKILL.md` angelegt, und `CLAUDE.md` enthält die Zeile `@AGENTS.md`

#### Scenario: Grenzen im Abschnitt
- **WHEN** der Abschnitt in `AGENTS.md` eines mit `init` neu eingerichteten Projekts gelesen wird
- **THEN** nennt er `python -m nachweis pruefen` und `python -m nachweis validiere`, verweist auf `nachweis/konventionen.md` und verbietet, Datensätze unter `nachweis/nachweise/` und `nachweis/freigaben/` anzulegen oder zu ändern und Tags zu setzen

#### Scenario: Eigene Pfade
- **WHEN** `nachweis.toml` `nachweise = "belege"`, `freigaben = "freigaben"` und `konventionen = "regeln.md"` nennt und `init` läuft
- **THEN** nennen Abschnitt und Skill `belege/`, `freigaben/` und `regeln.md`, und keiner von beiden nennt `nachweis/nachweise/` oder `nachweis/konventionen.md`

#### Scenario: Vorhandene AGENTS.md ohne Abschnitt
- **WHEN** `AGENTS.md` schon existiert und keinen Abschnitt zu `nachweis` enthält
- **THEN** bleibt die Datei unverändert, die Ausgabe nennt sie als „vorhanden, unverändert“ und gibt den Abschnitt zum Übernehmen aus

#### Scenario: Vorhandene CLAUDE.md
- **WHEN** `CLAUDE.md` schon existiert und `AGENTS.md` nicht einbindet
- **THEN** bleibt die Datei unverändert, und die Ausgabe nennt die Zeile `@AGENTS.md` zum Übernehmen

### Requirement: Anweisungen bleiben aktuell
`req~EIN-0011~2`

Verbindlichkeit: MUST

Abschnitt und Skill tragen die Werkzeugversion; stammen sie von einer älteren Version oder weichen sie vom Text ab, den die installierte Version mit den Pfaden aus `nachweis.toml` schreibt, ersetzt `python -m nachweis init` die Skill-Dateien und in `AGENTS.md` nur den Text zwischen den Marken, und `python -m nachweis pruefen` gibt einen Hinweis aus, ohne seinen Rückgabewert zu ändern.

Needs: impl, utest

#### Scenario: Ältere Version
- **WHEN** Skill und Abschnitt von Version 1.3.0 stammen und eine neuere Version installiert ist
- **THEN** ersetzt `init` beide, die Ausgabe nennt sie als „aktualisiert“, und der Text vor und nach den Marken in `AGENTS.md` bleibt unverändert

#### Scenario: Gleiche Version
- **WHEN** Skill und Abschnitt von der installierten Version stammen und die Pfade aus `nachweis.toml` nennen
- **THEN** bleiben beide unverändert und werden als „vorhanden, unverändert“ genannt

#### Scenario: Andere Pfade
- **WHEN** Skill und Abschnitt von der installierten Version stammen, `nachweise/` nennen und `nachweis.toml` `nachweise = "nachweis/nachweise"` einstellt
- **THEN** ersetzt `init` beide mit dem Pfad `nachweis/nachweise/`, die Ausgabe nennt sie als „aktualisiert“, und der Text vor und nach den Marken in `AGENTS.md` bleibt unverändert

#### Scenario: Hinweis in der Prüfung
- **WHEN** der Skill von einer älteren Version stammt oder andere Pfade nennt als `nachweis.toml`
- **THEN** gibt `python -m nachweis pruefen` einen Hinweis aus, der `python -m nachweis init` nennt, und endet mit demselben Rückgabewert wie ohne den veralteten Skill

## ADDED Requirements

### Requirement: Umzug unter einen Ordner
`req~EIN-0018~1`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis umziehen` verschiebt in einem Projekt ohne nicht committete Änderungen Nachweise, Freigaben, Konventionen und die Dateien des Kundendokuments mit `git mv` unter einen Ordner, Vorgabe `nachweis/`, stellt die Pfade in `nachweis.toml` und `openspec/config.yaml` um, erneuert die Anweisungen für KI-Assistenten, nennt Dateien, die einen alten Pfad noch erwähnen, und committet nicht.

Needs: impl, utest

#### Scenario: Umzug
- **WHEN** ein Projekt `nachweise/`, `freigaben/`, `docs/konventionen.md` und die Liste `kunde/lastenheft.csv` hat und `umziehen` läuft
- **THEN** liegen sie unter `nachweis/nachweise/`, `nachweis/freigaben/`, `nachweis/konventionen.md` und `nachweis/kundendokument/lastenheft.csv`, `nachweis.toml` nennt diese Pfade, Git führt die Dateien als umbenannt, und es ist kein Commit entstanden

#### Scenario: Baseline bleibt belegt
- **WHEN** vor dem Umzug Tag `baseline/1.0`, Freigabedatensatz und unterschriebenes Dokument zusammenpassen und nach dem Umzug `python -m nachweis pruefen` läuft
- **THEN** meldet die Prüfung zu `baseline/1.0` keinen Befund

#### Scenario: Kommentare bleiben
- **WHEN** `nachweis.toml` vor dem Umzug Kommentare enthält
- **THEN** enthält sie dieselben Kommentare danach, bis auf den Pfad der Konventionen

#### Scenario: Anweisungen
- **WHEN** der Umzug abgeschlossen ist
- **THEN** nennen der Abschnitt in `AGENTS.md`, der Skill und `openspec/config.yaml` die neuen Pfade und keinen der alten

#### Scenario: Erwähnung in einer Datei des Projekts
- **WHEN** die `CLAUDE.md` des Projekts in einer eigenen Regel `freigaben/` erwähnt
- **THEN** nennt die Ausgabe `CLAUDE.md` mit der Zeile, und die Datei bleibt unverändert

#### Scenario: Nicht committete Änderungen
- **WHEN** das Arbeitsverzeichnis nicht committete Änderungen hat
- **THEN** bricht der Befehl ab, ohne etwas zu ändern, nennt den Grund und endet mit einem Rückgabewert ungleich 0

#### Scenario: Ziel gibt es schon
- **WHEN** `freigaben/` und `nachweis/freigaben/` beide existieren
- **THEN** bricht der Befehl ab, ohne etwas zu ändern, und nennt beide Pfade

#### Scenario: Zweiter Aufruf
- **WHEN** `umziehen` nach einem abgeschlossenen und committeten Umzug noch einmal läuft
- **THEN** ändert er keine Datei, sagt, dass nichts zu verschieben ist, und endet mit 0

#### Scenario: Anderer Ordner
- **WHEN** `umziehen --ordner anforderungen` läuft
- **THEN** liegen Nachweise, Freigaben und Konventionen unter `anforderungen/`, und `nachweis.toml` nennt diese Pfade
