# nachweismatrix Specification

## Purpose

Die Nachweismatrix belegt für einen benannten Stand, welche Anforderung womit, wann und mit welchem Ergebnis
nachgewiesen ist. Sie ist das Dokument, das dem Kunden zur Abnahme vorgelegt wird.

## Requirements

### Requirement: Durchgefallener Test macht die Anforderung unerfüllt
`req~MAT-0001~1`

Verbindlichkeit: MUST

Der Generator weist eine Anforderung als „nicht erfüllt“ aus, wenn mindestens ein mit ihr verknüpfter Test im Testergebnis als fehlgeschlagen oder als Fehler steht.

Needs: impl, utest

#### Scenario: Ein Test von zweien schlägt fehl
- **WHEN** eine Anforderung zwei verknüpfte Tests hat und einer davon fehlschlägt
- **THEN** steht die Anforderung als „nicht erfüllt“ in der Matrix und der fehlgeschlagene Test ist genannt

### Requirement: Fehlendes Ergebnis gilt nie als bestanden
`req~MAT-0002~1`

Verbindlichkeit: MUST

Der Generator weist eine Anforderung als „nicht geprüft“ aus, wenn für einen verknüpften Test kein Ergebnis vorliegt oder der Test übersprungen wurde.

Needs: impl, utest

#### Scenario: Test ohne Ergebnis
- **WHEN** ein Test mit der Anforderung verknüpft ist, im Testergebnis aber nicht vorkommt
- **THEN** steht die Anforderung als „nicht geprüft“ in der Matrix

#### Scenario: Übersprungener Test
- **WHEN** der verknüpfte Test im Testergebnis als übersprungen steht
- **THEN** steht die Anforderung als „nicht geprüft“ in der Matrix

### Requirement: Manuelle Nachweise zählen gleichwertig
`req~MAT-0003~1`

Verbindlichkeit: MUST

Der Generator liest manuelle Nachweise aus Nachweisdatensätzen und lehnt einen Datensatz ab, dem Kennung mit Revision, Methode, geprüfte Version, Datum, Prüfer oder Urteil fehlt.

Needs: impl, utest

#### Scenario: Vollständiges Messprotokoll
- **WHEN** ein Datensatz mit Methode „Messung“, Urteil „bestanden“ und allen Pflichtangaben vorliegt
- **THEN** steht die Anforderung mit diesem Beleg, Prüfer und Datum als „erfüllt“ in der Matrix

#### Scenario: Unvollständiger Datensatz
- **WHEN** einem Datensatz der Prüfer fehlt
- **THEN** bricht der Generator mit einer Meldung ab, die Datei und fehlende Angabe nennt

### Requirement: Beleg zu einer alten Revision ist veraltet
`req~MAT-0004~1`

Verbindlichkeit: MUST

Der Generator wertet einen Beleg, der auf eine ältere Revision der Anforderung verweist, nicht als Nachweis und weist ihn als „veraltet“ aus.

Needs: impl, utest

#### Scenario: Anforderung wurde geändert
- **WHEN** die Anforderung auf Revision 2 steht und ein Messprotokoll auf Revision 1 verweist
- **THEN** steht die Anforderung als „nicht geprüft“ und der Beleg als „veraltet“ in der Matrix

### Requirement: Jede Matrix nennt ihren Stand
`req~MAT-0005~3`

Verbindlichkeit: MUST

Der Generator versieht jede Nachweismatrix mit dem Namen der Baseline, dem geprüften Commit mit seinen Tags und dem Erstellungszeitpunkt und kennzeichnet sie als „Entwurf – nicht abnahmefähig“, wenn das Arbeitsverzeichnis nicht committete Änderungen enthält.

Needs: impl, utest

#### Scenario: Sauberer Stand
- **WHEN** die Matrix auf einem Commit ohne nicht committete Änderungen erzeugt wird
- **THEN** nennt ihre erste Seite Baseline, Commit und Zeitpunkt ohne Entwurfsvermerk

#### Scenario: Tag am Commit
- **WHEN** der geprüfte Commit den Tag `v1.0.0` trägt
- **THEN** nennt die Matrix ihn neben dem Commit, und ohne Tag steht dort keiner

#### Scenario: Nicht committete Änderungen
- **WHEN** das Arbeitsverzeichnis geänderte Dateien enthält
- **THEN** trägt die Matrix gut sichtbar den Vermerk „Entwurf – nicht abnahmefähig“

### Requirement: Ausgabe als PDF und CSV
`req~MAT-0006~8`

Verbindlichkeit: MUST

Der Generator gibt die Nachweismatrix als PDF im Querformat und als CSV aus, mit je einer Zeile pro Anforderung und den Spalten Kennung, Revision, Titel, Methode, Beleg, geprüfte Version, Datum, Ergebnis, Verbindlichkeit, Verlauf, Mutation, Bereich, Kundenkennung und Teil von; die Zusammenfassung zählt die Anforderungen je Ergebnis: erfüllt, nicht erfüllt, nicht geprüft, begründet nicht umgesetzt und optional.

Needs: impl, utest

#### Scenario: Beide Formate
- **WHEN** der Generator mit einem Ausgabeordner aufgerufen wird
- **THEN** liegen dort `nachweismatrix.pdf` und `nachweismatrix.csv` mit denselben Anforderungen, in der CSV in der Reihenfolge der Spezifikation und in der PDF nach Gruppen

#### Scenario: Bisherige Spalten bleiben vorn
- **WHEN** ein Programm die CSV einer früheren Version nach Spaltenposition liest
- **THEN** stehen die Spalten Kennung bis Kundenkennung an derselben Stelle wie zuvor, und Teil von folgt dahinter

#### Scenario: Bereich aus der Legende
- **WHEN** die Legende `SEC = "Security"` enthält und eine Anforderung den Kurznamen `SEC-0001` trägt
- **THEN** nennt die CSV bei dieser Anforderung in der Spalte Bereich „Security“, und die PDF hat statt der Spalte die Überschrift ihrer Gruppe

#### Scenario: Ohne Legende
- **WHEN** `nachweis.toml` keinen Abschnitt `[kuerzel]` hat
- **THEN** ist die Spalte Bereich in der CSV leer

#### Scenario: Kundenkennung
- **WHEN** eine Anforderung die Zeile `Kundenkennung: LH-017, LH-018` trägt
- **THEN** steht in ihrer Zeile der CSV in der Spalte Kundenkennung „LH-017, LH-018“

#### Scenario: Ohne Kundenkennungen
- **WHEN** keine Anforderung eine Zeile `Kundenkennung:` trägt
- **THEN** ist die Spalte Kundenkennung in der CSV leer, und die PDF hat keine Spalte Kundenkennung

#### Scenario: Zusammenfassung
- **WHEN** die Matrix erzeugt ist
- **THEN** nennt sie oben die Anzahl der Anforderungen je Ergebnis, auch „begründet nicht umgesetzt“ und „optional“

#### Scenario: Kennung in der PDF
- **WHEN** die PDF eine Anforderung zeigt
- **THEN** stehen Kennung und Revision in einer Spalte als „SAF-0001 Rev. 1“, und die CSV behält beide Spalten

#### Scenario: Lange Zeilen
- **WHEN** eine Anforderung zwölf Belege und fünf nicht erkannte Mutanten hat
- **THEN** bricht ihre Zeile in der PDF um, ohne Text abzuschneiden, und die Spaltenköpfe stehen auf jeder Seite

#### Scenario: Teil von
- **WHEN** `FNC-0011` die Zeile `Teil von:` mit der Kennung von `FNC-0010` in Revision 1 trägt
- **THEN** steht in ihrer Zeile der CSV in der Spalte Teil von diese Kennung mit Revision, und in PDF und CSV folgt sie unmittelbar auf `FNC-0010`

#### Scenario: Gliederung in der PDF
- **WHEN** die Matrix Teilanforderungen enthält
- **THEN** steht in der PDF vor jeder Kennung die Gliederungsnummer wie im Freigabedokument, und Teile sind eingerückt

#### Scenario: Ohne Teilanforderungen
- **WHEN** keine Anforderung eine Zeile `Teil von:` trägt
- **THEN** ist die Spalte Teil von in der CSV leer, und die PDF zeigt keine Gliederungsnummern

### Requirement: Testverweis nur auf eindeutige Testergebnisse
`req~MAT-0007~1`

Verbindlichkeit: MUST

Der Generator ordnet einen Testverweis den Testergebnissen zu, deren Gruppe und Name zusammen (`Gruppe.Name`) oder, wenn es solche nicht gibt, deren Name dem Namensteil des Verweises entspricht; gleichnamige Tests, auf die kein Verweis zielt, beanstandet er nicht, und einen Verweis, dessen Testergebnisse in mehr als einer Gruppe liegen, weist er als „mehrdeutig“ mit den Gruppen aus und wertet ihn nicht als bestanden.

Needs: impl, utest

#### Scenario: Gleichnamige Tests ohne Verweis
- **WHEN** zwei Tests `test_init` in den Gruppen `tests.a` und `tests.b` vorkommen und kein Verweis auf `test_init` zielt
- **THEN** entsteht die Matrix ohne Fehler, und keine Anforderung ist davon betroffen

#### Scenario: Mehrdeutiger Verweis
- **WHEN** ein Verweis `test_init` nennt und Tests dieses Namens in den Gruppen `tests.a` und `tests.b` vorkommen
- **THEN** steht der Beleg als „mehrdeutig“ mit beiden Gruppen in der Matrix, und die Anforderung ist „nicht geprüft“

#### Scenario: Verweis mit Gruppe
- **WHEN** ein Verweis `Zaehler.Init` nennt und Tests `Init` in den Gruppen `Zaehler` und `Alarm` vorkommen
- **THEN** zählt nur das Ergebnis des Tests `Init` in der Gruppe `Zaehler`

#### Scenario: Gruppe mit Instanzteil
- **WHEN** ein Verweis `FooTest.DoesBlah` nennt und der Test `DoesBlah` in der Gruppe `Inst/FooTest` vorkommt
- **THEN** zählt das Ergebnis dieses Tests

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

### Requirement: Eine Begründung nennt ihren Grund
`req~MAT-0009~1`

Verbindlichkeit: MUST

Der Generator nimmt einen Nachweisdatensatz mit dem Urteil „nicht umsetzbar“ nur an, wenn sein Feld `begruendung` Text enthält, und bricht sonst mit einer Meldung ab, die Datei und fehlende Angabe nennt.

Needs: impl, utest

#### Scenario: Begründung fehlt
- **WHEN** ein Datensatz das Urteil „nicht umsetzbar“ und kein Feld `begruendung` hat
- **THEN** bricht der Generator mit einer Meldung ab, die Datei und `begruendung` nennt

#### Scenario: Vollständige Begründung
- **WHEN** ein Datensatz mit Methode „analyse“, Urteil „nicht umsetzbar“, Begründung und allen übrigen Pflichtangaben vorliegt
- **THEN** nimmt der Generator ihn an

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

### Requirement: Darf-Anforderung zählt erst mit Umsetzung
`req~MAT-0011~1`

Verbindlichkeit: MUST

Für eine Anforderung der Stufe `MAY` ohne Umsetzungsverweis und ohne anderen Beleg zu ihrer aktuellen Revision weist der Generator „optional“ aus und wertet sie nicht als offen; sonst bewertet er sie wie eine Anforderung der Stufe `MUST`.

Needs: impl, utest

#### Scenario: Nicht umgesetzt
- **WHEN** eine Anforderung der Stufe `MAY` keinen Umsetzungsverweis und keinen Beleg hat
- **THEN** steht sie als „optional“ in der Matrix und nicht unter den offenen Punkten des Abnahmeprotokolls

#### Scenario: Umgesetzt, Test rot
- **WHEN** eine Anforderung der Stufe `MAY` einen Umsetzungsverweis und einen fehlgeschlagenen Test hat
- **THEN** steht sie als „nicht erfüllt“ in der Matrix

#### Scenario: Umgesetzt, ohne Test
- **WHEN** eine Anforderung der Stufe `MAY` mit `Needs: impl, utest` einen Umsetzungsverweis, aber keinen Test hat
- **THEN** steht sie als „nicht geprüft“ in der Matrix

### Requirement: Eine Muss-Anforderung lässt sich nicht wegbegründen
`req~MAT-0012~2`

Verbindlichkeit: MUST

Für eine Anforderung der Stufe `MUST` wertet der Generator einen Datensatz mit dem Urteil „nicht umsetzbar“ wie einen nicht bestandenen Beleg und zeigt die Begründung an.

Needs: impl, utest

#### Scenario: Unmögliche Muss-Anforderung
- **WHEN** eine Anforderung der Stufe `MUST` einen Datensatz mit dem Urteil „nicht umsetzbar“ hat
- **THEN** steht sie als „nicht erfüllt“ mit der Begründung in der Matrix

### Requirement: Das jüngste Protokoll einer Methode zählt
`req~MAT-0013~1`

Verbindlichkeit: MUST

Liegen zu einer Anforderung und einer Methode mehrere Datensätze zur aktuellen Revision vor, wertet der Generator nur die mit dem jüngsten Datum, bei mehreren am selben Tag das schlechteste Urteil in der Reihenfolge „nicht bestanden“, „nicht umsetzbar“, „bestanden“, und führt die übrigen in der Matrix als Verlauf mit Datum und Urteil auf.

Needs: impl, utest

#### Scenario: Nachbesserung
- **WHEN** eine Messung vom 01.03. „nicht bestanden“ und eine vom 15.03. „bestanden“ ist
- **THEN** steht die Anforderung als „erfüllt“ in der Matrix, und der Verlauf nennt die Messung vom 01.03.

#### Scenario: Rückfall
- **WHEN** eine Messung vom 01.03. „bestanden“ und eine vom 15.03. „nicht bestanden“ ist
- **THEN** steht die Anforderung als „nicht erfüllt“ in der Matrix

#### Scenario: Gleicher Tag
- **WHEN** zwei Messungen vom selben Tag vorliegen und eine davon „nicht bestanden“ ist
- **THEN** steht die Anforderung als „nicht erfüllt“ in der Matrix, und der Verlauf nennt die andere

#### Scenario: Verschiedene Methoden
- **WHEN** eine Messung „bestanden“ und eine jüngere Inspektion „nicht bestanden“ ist
- **THEN** zählen beide, und die Anforderung steht als „nicht erfüllt“ in der Matrix

### Requirement: Arbeitskopien von Mutationswerkzeugen zählen nicht
`req~MAT-0014~1`

Verbindlichkeit: MUST

Der Generator lässt Testergebnisse außer Betracht, deren Gruppe mit `.stryker-tmp/`, `mutants/` oder `mutants.` beginnt, und nennt ihre Zahl in der Konsole.

Needs: impl, utest

#### Scenario: Liegengebliebene Arbeitskopie von StrykerJS
- **WHEN** das Testergebnis neben der Gruppe `test/klima.test.js` dieselben Tests unter der Gruppe `.stryker-tmp/sandbox-A95eZ4/test/klima.test.js` enthält
- **THEN** zählen nur die Tests unter `test/klima.test.js`, und die Konsole nennt die Zahl der übergangenen Testergebnisse

#### Scenario: Mitgesammelte Kopie von mutmut
- **WHEN** das Testergebnis einen Test unter der Gruppe `tests.test_logger` und denselben Test unter `mutants.tests.test_logger` enthält
- **THEN** ist ein Verweis auf den Testnamen nicht mehrdeutig und zählt das Ergebnis aus `tests.test_logger`

### Requirement: Gliederung der Matrix in der PDF
`req~MAT-0015~1`

Verbindlichkeit: MUST

In der PDF der Nachweismatrix stehen die Anforderungen in denselben Gruppen und derselben Reihenfolge wie im Freigabedokument, jede Gruppe unter einer Überschrift mit ihrem Namen und der Zahl ihrer abgeschlossenen Anforderungen; ein Teil in der Gruppe eines anderen Bereichs nennt seinen eigenen.

Needs: impl, utest

#### Scenario: Überschrift je Bereich
- **WHEN** die Legende `FNC = "Funktion"` enthält und zwei der drei Anforderungen mit dem Kürzel `FNC` abgeschlossen sind
- **THEN** steht über ihren Zeilen die Überschrift „FNC Funktion“ mit „2 von 3 abgeschlossen“

#### Scenario: Gemischte Reihenfolge
- **WHEN** die Spezifikation `FNC-0001`, `SAF-0001` und `FNC-0002` in dieser Reihenfolge enthält
- **THEN** stehen in der PDF `FNC-0001` und `FNC-0002` unter einer Überschrift und danach `SAF-0001` unter der nächsten, und die CSV behält die Reihenfolge der Spezifikation

#### Scenario: Nach Fähigkeit
- **WHEN** `nachweis.toml` keinen Abschnitt `[kuerzel]` hat
- **THEN** nennen die Überschriften die Fähigkeiten wie im Freigabedokument

#### Scenario: Teil aus einem anderen Bereich
- **WHEN** `SAF-0005` Teil von `FNC-0010` ist und die Legende beide Kürzel enthält
- **THEN** steht `SAF-0005` in der Gruppe von `FNC-0010` unmittelbar nach ihr und nennt den Bereich „Safety“

#### Scenario: Zeile höher als eine Seite
- **WHEN** die erste Anforderung einer Gruppe so viele Belege hat, dass ihre Zeile auf keine Seite passt
- **THEN** entsteht die PDF ohne Fehler und mit allen Belegen, und die Überschrift steht auf derselben Seite wie der Anfang der Zeile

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
