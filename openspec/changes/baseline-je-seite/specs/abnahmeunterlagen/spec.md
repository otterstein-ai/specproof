## ADDED Requirements

### Requirement: Baseline und Zeitpunkt auf jeder Seite
`req~ABN-0024~1`

Verbindlichkeit: MUST

Die Fußzeile jeder Seite von Freigabedokument und Abnahmeprotokoll nennt neben Commit und Seite die Baseline und den Zeitpunkt, zu dem das Dokument erzeugt wurde. Reicht der Platz nicht, entfallen dort zuerst die Tags des Commits, dann wird die Schrift kleiner, und zuletzt wird der Name der Baseline mit „…“ gekürzt.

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
- **WHEN** der Commit so viele Tags trägt, dass die Zeile in die Seitenzahl liefe
- **THEN** fehlen die Tags in der Fußzeile, und die erste Seite nennt sie weiter

#### Scenario: Sehr langer Name der Baseline
- **WHEN** der Name der Baseline auch in kleinerer Schrift nicht passt
- **THEN** endet er in der Fußzeile mit „…“, Zeitpunkt, Commit und Seitenzahl stehen vollständig da, und die erste Seite nennt den ganzen Namen
