## ADDED Requirements

### Requirement: Tests in Modulen
`req~MAT-0016~1`

Verbindlichkeit: MUST

Enthält die Gruppe oder der Name eines Testergebnisses `::`, gilt für die Zuordnung der letzte Teil des Namens als Name und alles davor als Gruppe, getrennt an `::`, in einer Gruppe mit `::` auch an Schrägstrichen, und verbunden mit Punkten. Passt weder `Gruppe.Name` noch der Name allein, genügt im Verweis das Ende der Gruppe aus ganzen Teilen. Ein Verweis, auf den zwei Tests mit gleicher Gruppe und gleichem Namen passen, ist mehrdeutig.

Needs: impl, utest

#### Scenario: Durchgefallener Rust-Test in einem Modul
- **WHEN** ein Verweis `alarm_ueber_28_grad` nennt und der Test `tests::alarm_ueber_28_grad` in der Gruppe `beispiel` fehlgeschlagen ist
- **THEN** zählt dieses Ergebnis, und die Anforderung ist „nicht erfüllt“

#### Scenario: Gleicher Name in zwei Testdateien
- **WHEN** der Test `gleicher_name` in den Gruppen `beispiel::start` und `beispiel::betrieb` vorkommt
- **THEN** ist ein Verweis auf `gleicher_name` mehrdeutig mit den Gruppen `beispiel.betrieb` und `beispiel.start`, und für einen Verweis auf `start.gleicher_name` zählt nur das Ergebnis aus `beispiel::start`

#### Scenario: Gleicher Name in Bibliothek und Programm
- **WHEN** der Test `tests::alarm` in den Gruppen `beispiel` und `beispiel::bin/beispiel` vorkommt
- **THEN** ist ein Verweis auf `tests.alarm` mehrdeutig, für `beispiel.tests.alarm` zählt der Test der Gruppe `beispiel` und für `bin.beispiel.tests.alarm` der andere

#### Scenario: Nur ganze Teile
- **WHEN** ein Verweis `spiel.tests.alarm` nennt und der Test `tests::alarm` in der Gruppe `beispiel` vorkommt
- **THEN** steht der Beleg als „kein Ergebnis“ in der Matrix

#### Scenario: Zwei Tests mit demselben Weg
- **WHEN** der Test `start::init` in der Gruppe `beispiel` und der Test `init` in der Gruppe `beispiel::start` vorkommt
- **THEN** ist auch ein Verweis auf `beispiel.start.init` mehrdeutig

### Requirement: Varianten von rstest zählen gemeinsam
`req~MAT-0017~1`

Verbindlichkeit: MUST

Der Generator fasst die Varianten eines mit rstest parametrisierten Tests unter seiner Funktion zusammen und wertet das schlechteste Ergebnis. Der Variantenteil steht nach einem `::` am Ende des Namens: `case_<Nummer>`, wahlweise mit `_<Name>`, samt den Teilen `<Argument>_<Nummer>_<Wert>` dahinter. Fehlt eine kleinere Nummer als die höchste vorhandene, zählt sie als übersprungen.

Needs: impl, utest

#### Scenario: Parametrisierter Rust-Test
- **WHEN** die Tests `tests::grenze::case_1` und `tests::grenze::case_2_kalt` in der Gruppe `beispiel` vorliegen und `case_2_kalt` fehlschlägt
- **THEN** gilt der Test `grenze` in der Gruppe `beispiel.tests` als fehlgeschlagen

#### Scenario: Rust-Test mit Fällen und Werten
- **WHEN** die Tests `tests::grenze::case_1::grad_1_27` und `tests::grenze::case_1::grad_2_28` bestanden sind
- **THEN** gilt ein Verweis auf `grenze` als bestanden

#### Scenario: Ausgelassene Variante
- **WHEN** `tests::grenze::case_1` und `tests::grenze::case_3` bestanden sind und `case_2` in den Testergebnissen fehlt
- **THEN** gilt der Test `grenze` als übersprungen, und die Anforderung ist „nicht geprüft“

#### Scenario: Funktionsname mit Zahl
- **WHEN** der Test `tests::alarm_ueber_28_grad` vorliegt
- **THEN** ist er ein eigener Test und keine Variante von `tests`

#### Scenario: Modul mit dem Namen einer Variante
- **WHEN** der Test `start::case_1_modul::innen` vorliegt
- **THEN** heißt der Test `innen`, und sein Modul zählt zur Gruppe

### Requirement: Datum eines Testergebnisses
`req~MAT-0018~1`

Verbindlichkeit: MUST

Der Generator nennt als Datum eines Testergebnisses den Tag aus `timestamp` am Testfall, sonst den der nächsten Suite darüber, die einen nennt, jeweils ohne Umrechnung der Zeitzone; ohne solche Angabe bleibt das Datum leer.

Needs: impl, utest

#### Scenario: Lauf über Mitternacht
- **WHEN** das äußere Element `timestamp="2026-12-22T23:59:58+01:00"` und ein Testfall darin `timestamp="2026-12-23T00:00:03+01:00"` nennt
- **THEN** ist das Datum dieses Testergebnisses der 23.12.2026

#### Scenario: Datum nur an der Suite
- **WHEN** nur das Element `testsuite` ein `timestamp` nennt, wie bei pytest
- **THEN** gilt sein Tag für alle Testfälle darin

#### Scenario: Kein Datum
- **WHEN** weder Testfall noch Suite ein `timestamp` nennt
- **THEN** bleibt das Datum in der Matrix leer

## MODIFIED Requirements

### Requirement: Varianten eines Tests zählen gemeinsam
`req~MAT-0008~2`

Verbindlichkeit: MUST

Der Generator entfernt vor der Zuordnung im Testnamen einen Parameterteil in eckigen Klammern am Ende und alles ab dem ersten Schrägstrich, verwendet von einer Gruppe mit Schrägstrichen und ohne `::` nur den letzten Teil, der nicht nur aus Ziffern besteht, und wertet für die so zusammengefassten Varianten eines Tests das schlechteste Ergebnis.

Needs: impl, utest

#### Scenario: pytest-Parameter
- **WHEN** die Varianten `test_x[a]` und `test_x[b]` vorliegen und `test_x[b]` fehlschlägt
- **THEN** gilt der Test `test_x` als fehlgeschlagen

#### Scenario: Parametrisierter GoogleTest
- **WHEN** die Tests `DoesBlah/0` und `DoesBlah/kalt` in der Gruppe `Inst/FooTest` bestanden sind
- **THEN** gilt ein Verweis auf `DoesBlah` oder `FooTest.DoesBlah` als bestanden

#### Scenario: Typisierter GoogleTest
- **WHEN** der Test `Init` in den Gruppen `FooTest/0` und `FooTest/1` vorliegt
- **THEN** sind beide Varianten desselben Tests in der Gruppe `FooTest`, und ein Verweis auf `Init` ist nicht mehrdeutig

#### Scenario: Programm und Bibliothek in Rust
- **WHEN** der Test `tests::alarm` in den Gruppen `beispiel` und `beispiel::bin/beispiel` vorliegt
- **THEN** sind das zwei verschiedene Tests und keine Varianten
