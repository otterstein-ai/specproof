## MODIFIED Requirements

### Requirement: Sollte-Anforderung ist offen bis Umsetzung oder Begründung
`req~MAT-0010~2`

Verbindlichkeit: MUST

Eine Anforderung der Stufe `SHOULD` mit Datensatz „nicht umsetzbar“, aber ohne Umsetzungsverweis und ohne anderen Beleg weist der Generator als „begründet nicht umgesetzt“ aus; mit Umsetzungsverweis oder anderem Beleg bewertet er sie wie `MUST`, ohne alles ist sie „nicht geprüft“.

Needs: impl, utest

#### Scenario: Technisch nicht möglich
- **WHEN** die Anforderung „Die App läuft auf einem iPhone 11“ die Stufe `SHOULD` hat, keinen Umsetzungsverweis und ein Analyseprotokoll mit dem Urteil „nicht umsetzbar“
- **THEN** steht sie als „begründet nicht umgesetzt“ mit Begründung, Prüfer und Datum in der Matrix

#### Scenario: Doch umgesetzt
- **WHEN** eine Anforderung der Stufe `SHOULD` einen Umsetzungsverweis, einen fehlgeschlagenen Test und eine Begründung hat
- **THEN** steht sie als „nicht erfüllt“ in der Matrix

#### Scenario: Noch offen
- **WHEN** eine Anforderung der Stufe `SHOULD` weder Umsetzungsverweis noch Beleg noch Begründung hat
- **THEN** steht sie als „nicht geprüft“ in der Matrix

#### Scenario: Sollte-nicht eingehalten
- **WHEN** die Anforderung „Die Ladezeit übersteigt 5 Sekunden nicht“ die Stufe `SHOULD` hat, einen Umsetzungsverweis und einen bestandenen Test
- **THEN** steht sie als „erfüllt“ in der Matrix

### Requirement: Eine Muss-Anforderung lässt sich nicht wegbegründen
`req~MAT-0012~2`

Verbindlichkeit: MUST

Für eine Anforderung der Stufe `MUST` wertet der Generator einen Datensatz mit dem Urteil „nicht umsetzbar“ wie einen nicht bestandenen Beleg und zeigt die Begründung an.

Needs: impl, utest

#### Scenario: Unmögliche Muss-Anforderung
- **WHEN** eine Anforderung der Stufe `MUST` einen Datensatz mit dem Urteil „nicht umsetzbar“ hat
- **THEN** steht sie als „nicht erfüllt“ mit der Begründung in der Matrix
