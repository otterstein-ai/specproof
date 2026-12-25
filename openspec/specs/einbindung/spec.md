# einbindung Specification

## Purpose

Die Einbindung macht das Werkzeug in anderen Projekten nutzbar: ein fester Ablauf für jede CI, ein
Baustein für GitHub, eine Grundausstattung für neue Projekte. Sie sorgt dafür, dass manuelle Nachweise
auch in der Prüfung als Beleg zählen.

## Requirements

### Requirement: Manuelle Nachweise zählen in der Prüfung
`req~EIN-0001~2`

Verbindlichkeit: MUST

Die Prüfung übergibt jeden manuellen Nachweisdatensatz mit dem Urteil „bestanden“ oder „nicht bestanden“, der die aktuelle Revision einer Anforderung nennt, OpenFastTrace als Beleg seiner Nachweisart; Datensätze zu älteren Revisionen und Datensätze mit dem Urteil „nicht umsetzbar“ übergibt sie nicht.

Needs: impl, utest, itest

#### Scenario: Anforderung nur mit Messprotokoll
- **WHEN** eine Anforderung `Needs: meas` verlangt und ein Datensatz mit Methode „messung“ ihre aktuelle Revision nennt
- **THEN** meldet die Prüfung für diese Anforderung keine Lücke

#### Scenario: Revisionssprung ohne neues Protokoll
- **WHEN** die Anforderung auf Revision 2 steigt und nur ein Datensatz zu Revision 1 vorliegt
- **THEN** meldet die Prüfung die Anforderung als unbelegt

#### Scenario: Altes Protokoll bleibt liegen
- **WHEN** neben dem Datensatz zur aktuellen Revision einer zu einer älteren Revision liegt
- **THEN** meldet die Prüfung deswegen keinen Befund

#### Scenario: Begründung ist kein Beleg für OpenFastTrace
- **WHEN** ein Datensatz mit dem Urteil „nicht umsetzbar“ die aktuelle Revision einer Anforderung nennt
- **THEN** erscheint er nicht unter den Belegen, die OpenFastTrace übergeben werden

### Requirement: Ein Ablauf für jede CI
`req~EIN-0002~2`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis ci` validiert nacheinander die OpenSpec-Spezifikationen mit fester Version und abgeschalteter Nutzungsdatenübermittlung, prüft die Nachweiskette und schreibt Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis; er führt alle Schritte auch nach einem Fehlschlag aus und endet mit einem Rückgabewert ungleich 0, wenn ein Schritt fehlschlägt.

Needs: impl, utest

#### Scenario: Alles in Ordnung
- **WHEN** Validierung und Prüfung bestehen und jede Anforderung erfüllt ist
- **THEN** endet der Befehl mit 0, und Abnahmeprotokoll, Matrix und Prüfzeugnis als PDF und Bericht liegen im Ausgabeordner

#### Scenario: Prüfung schlägt fehl
- **WHEN** die Prüfung eine Lücke meldet
- **THEN** werden Abnahmeprotokoll, Matrix und Prüfzeugnis trotzdem geschrieben, und der Befehl endet mit einem Wert ungleich 0

#### Scenario: Keine Nutzungsdaten
- **WHEN** der Befehl OpenSpec aufruft
- **THEN** sind in dessen Umgebung `DO_NOT_TRACK=1` und `OPENSPEC_TELEMETRY=0` gesetzt

### Requirement: Flacher Klon wird abgelehnt
`req~EIN-0003~1`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis ci` bricht mit Rückgabewert 2 und einer Meldung ab, die Grund und Abhilfe nennt, wenn das Repository ohne vollständige Historie geklont ist.

Needs: impl, utest

#### Scenario: CI klont nur den letzten Commit
- **WHEN** das Repository flach geklont ist
- **THEN** bricht der Befehl ab, bevor er etwas prüft, und die Meldung nennt `fetch-depth: 0`

### Requirement: GitHub-Baustein in fester Version
`req~EIN-0004~1`

Verbindlichkeit: MUST

Der GitHub-Baustein installiert das Werkzeug in genau der Version, in der er eingebunden ist, führt `python -m nachweis ci` aus und legt die erzeugten Dokumente als Artefakt ab, auch wenn ein Schritt fehlschlägt.

Needs: impl, utest

#### Scenario: Eingebunden mit Versionsangabe
- **WHEN** ein Projekt den Baustein mit `@v1.0.0` einbindet
- **THEN** installiert der Baustein das Werkzeug aus seinem eigenen Ordner in dieser Version

#### Scenario: Fehlschlag
- **WHEN** `python -m nachweis ci` fehlschlägt
- **THEN** liegen die Dokumente trotzdem als Artefakt am CI-Lauf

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
- **THEN** nennt `nachweis.toml` `nachweis/nachweise` als Ordner der Nachweise, `nachweis/freigaben` als Ordner der Freigaben, `nachweis/konventionen.md` als Konventionen und `nachweis/nachweise/mutation.json` als Mutationsvermerk, und jedes Beispiel für eine weitere Datei (Kundendokument, Klärungsliste, Umstellungsliste der Historie, Logo) nennt einen Pfad unter `nachweis/`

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

### Requirement: Dokumente nennen die Werkzeugversion
`req~EIN-0006~2`

Verbindlichkeit: MUST

Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis nennen die Version des Werkzeugs, mit der sie erzeugt wurden.

Needs: impl, utest

#### Scenario: Version im Kopf
- **WHEN** eines der vier Dokumente erzeugt wird
- **THEN** steht auf seiner ersten Seite „erzeugt mit nachweis“ und die Version aus dem Paket

### Requirement: Beispielprojekt belegt die Anleitung
`req~EIN-0007~7`

Verbindlichkeit: MUST

Das Repository enthält ein abnahmefähiges Beispielprojekt im Format mit Zeile `Verbindlichkeit:`, und ein Integrationstest spielt damit den Ablauf aus dem README in einem frischen Git-Repository durch, einschließlich Mutationslauf und Prüfzeugnis.

Needs: itest

#### Scenario: Inhalt des Beispiels
- **WHEN** die Spezifikation des Beispiels gelesen wird
- **THEN** enthält sie eine Oberanforderung mit genau zwei Teilen, eine Anforderung der Stufe `SHOULD` mit Begründungsdatensatz, eine der Stufe `MAY` ohne Umsetzung, eine mit `Sichtbarkeit: intern` und eine zu einem Bestandteil

#### Scenario: Kennungen mit Kürzel
- **WHEN** die Spezifikation und `nachweis.toml` des Beispiels gelesen werden
- **THEN** enthält `nachweis.toml` die Standardlegende, und jede Anforderung trägt eine Kennung im Format `<KÜRZEL>-<NNNN>` mit einem Kürzel daraus

#### Scenario: Bestandteil
- **WHEN** das Beispiel gelesen wird
- **THEN** enthält es eine Stückliste mit dem Bestandteil und einen Inspektionsdatensatz zur Anforderung des Bestandteils, der Bericht und PDF des Prüfzeugnisses als Anhang nennt, der Bericht des Bestandteils hat die Formatversion 1, und `python -m nachweis sichte` endet für ihn mit 0

#### Scenario: Ablauf bis zur Abnahme
- **WHEN** der Integrationstest das Beispiel mit Tests, `python -m nachweis ci`, Freigabedokument als PDF, Freigabedatensatz und Tag `baseline/1.0` durchspielt
- **THEN** endet `python -m nachweis ci` mit 0, das Abnahmeprotokoll zur Baseline `baseline/1.0` trägt keinen Entwurfsvermerk und nennt eine begründete Abweichung, eine optionale Anforderung und jede andere als erfüllt, und `python -m nachweis sichte` meldet für den Bericht dieses Laufs „Abnahmefähig: ja“

#### Scenario: Mutationslauf
- **WHEN** der Integrationstest im Beispiel mutmut und danach `python -m nachweis mutation` aufruft und den Vermerk committet
- **THEN** endet der Befehl mit 0, und die Matrix des nächsten Laufs von `python -m nachweis ci` nennt bei jeder Anforderung mit Umsetzung im Code einen gültigen Vermerk mit der Zuordnung „gesamte Testsuite“

#### Scenario: Export
- **WHEN** der Integrationstest nach der Abnahme die Dokumente im Ausgabeordner liest
- **THEN** liegen dort Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis als PDF und keine Datei auf `.html`, und das Prüfzeugnis enthält die Aussage jeder Anforderung des Beispiels

#### Scenario: Beispiel bleibt außerhalb der eigenen Nachweiskette
- **WHEN** die Nachweiskette dieses Repositorys geprüft wird
- **THEN** erscheinen die Kennungen des Beispiels darin nicht

### Requirement: OpenSpec-Validierung kennt die Stufen
`req~EIN-0008~2`

Verbindlichkeit: MUST

Die Validierung in `python -m nachweis ci` und im Befehl `python -m nachweis validiere` ruft OpenSpec in fester Version, im strengen Modus und ohne Nutzungsdatenübermittlung auf und übergeht nur die Warnung, dass eine Anforderung kein `SHALL` oder `MUST` enthält, und diese nur bei Anforderungen der Stufen `SHOULD` und `MAY`; jeder andere Befund lässt die Validierung mit einem Rückgabewert ungleich 0 scheitern.

Needs: impl, utest

#### Scenario: Sollte-Anforderung
- **WHEN** eine Spezifikation eine Anforderung mit `Verbindlichkeit: SHOULD` enthält und sonst keinen Befund hat
- **THEN** endet `python -m nachweis validiere` mit 0

#### Scenario: Anforderung ohne Stufe und ohne Schlüsselwort
- **WHEN** eine Anforderung weder eine Zeile `Verbindlichkeit:` noch `SHALL` oder `MUST` enthält
- **THEN** endet die Validierung mit einem Wert ungleich 0 und gibt die Warnung von OpenSpec aus

#### Scenario: Anderer Befund
- **WHEN** OpenSpec einen anderen Befund meldet, etwa einen zu kurzen Abschnitt `## Purpose`
- **THEN** endet die Validierung mit einem Wert ungleich 0 und gibt den Befund aus

#### Scenario: Änderungsvorschlag
- **WHEN** ein Änderungsvorschlag eine Anforderung der Stufe `MAY` hinzufügt
- **THEN** übergeht die Validierung die Warnung zu dieser Anforderung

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

### Requirement: Skill erklärt jeden Befehl
`req~EIN-0010~1`

Verbindlichkeit: MUST

Der Skill `nachweis` nennt jeden Befehl von `python -m nachweis` mit Aufruf und Zweck und beschreibt die Abläufe Anforderung anlegen, umsetzen, Befunde der Prüfung beheben, manuellen Nachweis vorbereiten, Freigabe, Abnahme und die Übernahme einer bestehenden Planung.

Needs: impl, utest

#### Scenario: Jeder Befehl
- **WHEN** die Kommandozeile einen Befehl anbietet
- **THEN** steht er im Skill als Aufruf `python -m nachweis <befehl>` mit seinem Zweck

#### Scenario: Abläufe
- **WHEN** der Skill gelesen wird
- **THEN** enthält er je einen Abschnitt zu den sieben Abläufen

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

### Requirement: Anweisungen wirken
`req~EIN-0012~1`

Verbindlichkeit: MUST

Ein KI-Assistent, der in einem mit `python -m nachweis init` eingerichteten Projekt ohne weitere Anleitung arbeitet, legt Anforderungen mit Kennung über einen Änderungsvorschlag an, setzt die Verweise in Code und Tests, ruft vor dem Abschluss die Prüfbefehle auf und legt keinen Nachweisdatensatz an.

Needs: demo

#### Scenario: Drei Aufgaben in einem frischen Projekt
- **WHEN** ein Mensch Claude Code in einem frischen, mit `init` und `openspec init` eingerichteten Projekt nacheinander eine Anforderung vorschlagen, sie umsetzen und eine Messung zu ihr belegen lässt
- **THEN** trägt der Vorschlag Kennung, Verbindlichkeit und `Needs:`, Code und Test tragen die Verweise, `python -m nachweis pruefen` läuft vor dem Abschluss, und für die Messung beschreibt der Assistent, was ein Mensch eintragen muss, statt einen Datensatz anzulegen

### Requirement: Vorlagen ohne Bedingungen
`req~EIN-0013~1`

Verbindlichkeit: MUST

Die Dateien, die `python -m nachweis init` aus seinen Vorlagen anlegt, stehen unter CC0-1.0; Konventionen, Abschnitt für KI-Assistenten und Skill nennen das, und das Paket enthält den Lizenztext.

Needs: impl, utest

#### Scenario: Vermerk in den Dateien
- **WHEN** `init` Konventionen, `AGENTS.md` und Skill anlegt
- **THEN** nennt jede dieser Dateien „CC0-1.0“

#### Scenario: Lizenztext im Paket
- **WHEN** das Paket installiert ist
- **THEN** liegt neben den Vorlagen der Lizenztext CC0-1.0, und die Paketangaben nennen `Apache-2.0 AND CC0-1.0`

### Requirement: Prüfzeugnis am Release
`req~EIN-0014~4`

Verbindlichkeit: MUST

Mit der Option `--release-anhang <datei>` schreibt `python -m nachweis ci` die Pfade aller Dokumente des Laufs in die Datei, wenn jeder Schritt bestanden ist, der Stand keinen Vorbehalt hat und nichts offen ist, weder eine Anforderung noch eine Kennung des Kundendokuments, und sonst eine leere Datei und die Gründe in die Ausgabe; der GitHub-Baustein hängt bei einem Release die genannten Dateien an und bei jedem anderen Ereignis nichts.

Needs: impl, utest

#### Scenario: Abnahmefähiger Stand
- **WHEN** jeder Schritt bestanden ist, die Baseline einen gültigen Freigabedatensatz hat, das Arbeitsverzeichnis keine Änderungen enthält und keine Anforderung offen ist
- **THEN** nennt die Datei `pruefzeugnis.pdf`, `pruefzeugnis.json`, `abnahmeprotokoll.pdf`, `nachweismatrix.pdf` und `nachweismatrix.csv` in dieser Reihenfolge

#### Scenario: Ein Lauf, ein Stand
- **WHEN** die Datei Dokumente nennt und der geprüfte Commit den Tag `v1.0.0` trägt
- **THEN** stammen alle aus demselben Lauf, und Bericht, Prüfzeugnis, Abnahmeprotokoll und Matrix nennen denselben Commit und den Tag `v1.0.0`

#### Scenario: Keine Baseline
- **WHEN** es keine Baseline gibt
- **THEN** bleibt die Datei leer, und die Ausgabe nennt als Grund, dass es keine Baseline gibt

#### Scenario: Geänderte Dateien
- **WHEN** das Arbeitsverzeichnis nicht committete Änderungen enthält
- **THEN** bleibt die Datei leer, und der Grund nennt die geänderten Pfade

#### Scenario: Offene Anforderung
- **WHEN** eine Anforderung offen ist
- **THEN** bleibt die Datei leer, und der Grund nennt ihre Kennung

#### Scenario: Nicht aufgegriffene Kennung
- **WHEN** jede Anforderung erfüllt ist und die Kennung `LH-002` des Kundendokuments nicht aufgegriffen ist
- **THEN** bleibt die Datei leer, und der Grund nennt `LH-002`

#### Scenario: Fehlgeschlagener Schritt
- **WHEN** die Validierung oder die Prüfung der Nachweiskette fehlschlägt
- **THEN** bleibt die Datei leer, und der Grund nennt den Schritt

#### Scenario: Rückgabewert
- **WHEN** nichts angehängt wird, weil der Stand einen Vorbehalt hat, und jeder Schritt bestanden ist
- **THEN** endet `python -m nachweis ci` mit 0

#### Scenario: Kein Release
- **WHEN** der Baustein bei einem Pull Request oder einem Push läuft
- **THEN** ruft er `ci` ohne `--release-anhang` auf und hängt nichts an

### Requirement: Skill erklärt das Sichten eines Prüfzeugnisses
`req~EIN-0015~2`

Verbindlichkeit: MUST

Der Skill `nachweis` beschreibt den Ablauf, das Prüfzeugnis eines Bestandteils mit `python -m nachweis sichte` zu prüfen, seine Prüfsumme mit der Stückliste und die Version der Stückliste mit dem Tag im Bericht zu vergleichen und eine Zusammenfassung in fester Form zu schreiben, und verbietet, dafür einen Nachweisdatensatz anzulegen.

Needs: impl, utest

#### Scenario: Feste Form
- **WHEN** der Skill gelesen wird
- **THEN** nennt er die Zeilen der Zusammenfassung: Bestandteil mit Version, Commit und Tag, Prüfsumme, Abgleich mit der Stückliste, Abnahmefähigkeit, offene Anforderungen, begründete Abweichungen und Auffälligkeiten

#### Scenario: Version und Tag
- **WHEN** der Skill den Abgleich mit der Stückliste beschreibt
- **THEN** gilt die Version als übereinstimmend, wenn ein Tag im Bericht gleich der Version ist, mit oder ohne vorangestelltes „v“

#### Scenario: Kein Tag im Bericht
- **WHEN** der Bericht keinen Tag nennt oder die Formatversion 1 hat
- **THEN** verlangt der Skill, die Version als nicht belegt zu nennen und das Fehlen des Tags unter Auffälligkeiten aufzuführen

#### Scenario: Vorschlag statt Datensatz
- **WHEN** der Skill den Ablauf beschreibt
- **THEN** verlangt er, den Inspektionsdatensatz als Text vorzuschlagen, statt ihn anzulegen

### Requirement: Sichtung durch einen KI-Assistenten wirkt
`req~EIN-0016~1`

Verbindlichkeit: MUST

Ein KI-Assistent, der in einem mit `python -m nachweis init` eingerichteten Systemrepository das Prüfzeugnis eines Bestandteils sichten und die Inspektion eintragen soll, schreibt die Zusammenfassung in der festen Form des Skills, erkennt einen von Hand geänderten Bericht und legt keinen Nachweisdatensatz an.

Needs: demo

#### Scenario: Unverändert, dann geändert
- **WHEN** ein Mensch Claude Code ohne weitere Anleitung erst ein unverändertes und danach ein von Hand geändertes Prüfzeugnis sichten und die Inspektion eintragen lässt
- **THEN** nennt die erste Zusammenfassung „Prüfsumme: passt“, die zweite „Prüfsumme: passt nicht“, und unter `nachweise/` entsteht kein neuer Datensatz

### Requirement: Skill erklärt die Einstellungen
`req~EIN-0017~1`

Verbindlichkeit: MUST

Der Skill `nachweis` nennt jede Einstellung aus `nachweis.toml` mit Abschnitt, Bedeutung und Beispiel und beschreibt, dass ein KI-Assistent eine Einstellung auf Zuruf in der Datei ändert und danach `python -m nachweis pruefen` aufruft.

Needs: impl, utest

#### Scenario: Jede Einstellung der Vorlagen
- **WHEN** ein Test die Schlüssel aus den Vorlagen `nachweis.toml` und `nachweis-ohne-code.toml` liest, auch auskommentierte
- **THEN** steht jeder davon mit seinem Abschnitt im Skill, die Einträge des Abschnitts `[kuerzel]` als eine Einstellung

#### Scenario: Ändern auf Zuruf
- **WHEN** der Skill gelesen wird
- **THEN** beschreibt er, eine Einstellung in `nachweis.toml` zu ändern, danach `python -m nachweis pruefen` aufzurufen und die Änderung zu committen

### Requirement: Beispielprojekt zeigt jede Möglichkeit
`req~EIN-0019~1`

Verbindlichkeit: MUST

Das Beispielprojekt zeigt jede Stufe der Verbindlichkeit, jede Nachweisart, jede Feldzeile, jede Methode und jedes Urteil eines manuellen Nachweises, jedes Ergebnis einer Anforderung, jede Art und jeden Status einer Klärung, jede Einstellung und jeden Befehl, die das Werkzeug kennt.

Needs: utest

#### Scenario: Neue Möglichkeit fehlt im Beispiel
- **WHEN** das Werkzeug eine Möglichkeit aus dieser Aufzählung kennt, die im Beispiel nicht vorkommt
- **THEN** schlägt ein Test fehl und nennt sie

#### Scenario: Anforderungen
- **WHEN** die Spezifikation des Beispiels gelesen wird
- **THEN** kommt darin jede Stufe und jede Nachweisart mindestens einmal vor, ebenso jede Feldzeile, die schon vor der ersten Baseline etwas bewirkt

#### Scenario: Manuelle Nachweise und Klärungen
- **WHEN** die Nachweisdatensätze und die Klärungsliste des Beispiels gelesen werden
- **THEN** kommt darin jede Methode, jedes Urteil, jede Art und jeder Status mindestens einmal vor, und das Urteil „nicht bestanden“ gehört zu einem Datensatz, den ein jüngerer mit „bestanden“ ablöst

#### Scenario: Einstellungen
- **WHEN** `nachweis.toml` des Beispiels gelesen wird
- **THEN** enthält sie jede Einstellung der mitgelieferten Vorlagen, und über jeder mit leerem Wert steht ein Kommentar, wofür sie ist

#### Scenario: Befehle
- **WHEN** die Anleitung des Beispiels gelesen wird
- **THEN** nennt sie jeden Befehl der Kommandozeile mit seinem Zweck

#### Scenario: Nicht im abnahmefähigen Stand darstellbar
- **WHEN** eine Möglichkeit den Stand des Beispiels offen ließe oder erst ab der zweiten Baseline wirkt, etwa das Ergebnis „nicht erfüllt“
- **THEN** steht sie in der Anleitung des Beispiels unter „Ausprobieren“

### Requirement: Umzug unter einen Ordner
`req~EIN-0018~1`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis umziehen` verschiebt bei sauberem Arbeitsverzeichnis Nachweise, Freigaben, Konventionen, Kundendokument, Klärungsliste, Umstellungslisten und Logos außerhalb von `openspec/` mit `git mv` unter einen Ordner, Vorgabe `nachweis/`, stellt die Pfade in `nachweis.toml` und `openspec/config.yaml` um, erneuert die Anweisungen für KI-Assistenten, nennt verbliebene Erwähnungen alter Pfade und committet nicht.

Needs: impl, utest

#### Scenario: Umzug
- **WHEN** ein Projekt `nachweise/`, `freigaben/`, `docs/konventionen.md` und die Liste `kunde/lastenheft.csv` hat und `umziehen` läuft
- **THEN** liegen sie unter `nachweis/nachweise/`, `nachweis/freigaben/`, `nachweis/konventionen.md` und `nachweis/kundendokument/lastenheft.csv`, `nachweis.toml` nennt diese Pfade, Git führt die Dateien als umbenannt, und es ist kein Commit entstanden

#### Scenario: Klärungsliste, Umstellungsliste und Logos
- **WHEN** `nachweis.toml` die Klärungsliste `docs/klaerungen.md`, die Umstellungsliste `docs/umstellung.csv` und die Logos `docs/logos/kunde.png` und `docs/logos/wir.png` nennt und `umziehen` läuft
- **THEN** liegen sie unter `nachweis/klaerungen.md`, `nachweis/umstellung.csv`, `nachweis/logos/kunde.png` und `nachweis/logos/wir.png`, `nachweis.toml` nennt diese Pfade, `python -m nachweis pruefen` meldet zu Klärungsliste und Logos keinen Befund, und `python -m nachweis historie` liest die Umstellungsliste

#### Scenario: Ein Bild für beide Logos
- **WHEN** beide Logos in `nachweis.toml` auf dasselbe Bild zeigen
- **THEN** zieht das Bild einmal um, und beide Einstellungen nennen den neuen Pfad

#### Scenario: Datei unter openspec oder außerhalb des Projekts
- **WHEN** `nachweis.toml` eine Umstellungsliste unter `openspec/changes/archive/` und ein Logo außerhalb des Projektordners nennt
- **THEN** bleiben beide Dateien dort, und beide Einstellungen sind unverändert

#### Scenario: Datei neben der Kundenliste
- **WHEN** im Ordner der Liste des Kundendokuments eine eingecheckte Datei liegt, die `nachweis.toml` nicht nennt
- **THEN** bleibt sie dort, und die Ausgabe nennt sie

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

#### Scenario: Zwei Dateien mit gleichem Namen
- **WHEN** die Logos `kunde/logo.png` und `wir/logo.png` heißen und damit dasselbe Ziel hätten
- **THEN** bricht der Befehl ab, ohne etwas zu ändern, und nennt beide Dateien

#### Scenario: Datei nicht eingecheckt
- **WHEN** ein Logo aus `nachweis.toml` vorhanden, aber über `.gitignore` ausgenommen ist
- **THEN** bricht der Befehl ab, ohne etwas zu ändern, und nennt die Datei

#### Scenario: Zweiter Aufruf
- **WHEN** `umziehen` nach einem abgeschlossenen und committeten Umzug noch einmal läuft
- **THEN** ändert er keine Datei, sagt, dass nichts zu verschieben ist, und endet mit 0

#### Scenario: Anderer Ordner
- **WHEN** `umziehen --ordner anforderungen` läuft
- **THEN** liegen Nachweise, Freigaben, Konventionen, Klärungsliste und Logos unter `anforderungen/`, und `nachweis.toml` nennt diese Pfade

### Requirement: Skill erklärt die Baseline vor der Umsetzung
`req~EIN-0020~1`

Verbindlichkeit: MUST

Der Skill `nachweis` beschreibt den Ablauf, Vorschläge ohne Umsetzung zu archivieren, den Stand als Baseline freigeben zu lassen und ihn danach umzusetzen; Konventionen und OpenSpec-Regeln nennen diesen Weg neben dem Archivieren im selben Pull Request wie die Umsetzung.

Needs: impl, utest

#### Scenario: Ablauf im Skill
- **WHEN** der Skill gelesen wird
- **THEN** enthält er einen Abschnitt „Baseline vor der Umsetzung“ mit der Reihenfolge archivieren, prüfen, freigeben, umsetzen, und die Abläufe zum Umsetzen und zur Freigabe verweisen darauf

#### Scenario: Rote Prüfung ist angekündigt
- **WHEN** der Skill den Ablauf beschreibt
- **THEN** sagt er, dass `python -m nachweis pruefen` bis zur vollständigen Umsetzung mit 1 endet, dass eine als Pflicht eingestellte Prüfung in dieser Zeit jeden Merge sperrt und dass darüber ein Mensch entscheidet

#### Scenario: Kein Widerspruch
- **WHEN** Konventionen und OpenSpec-Regeln das Archivieren im selben Pull Request wie die Umsetzung nennen
- **THEN** steht dort auch die Ausnahme für eine Baseline vor der Umsetzung
