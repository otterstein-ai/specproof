## ADDED Requirements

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

## MODIFIED Requirements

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
