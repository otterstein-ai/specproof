## ADDED Requirements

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
