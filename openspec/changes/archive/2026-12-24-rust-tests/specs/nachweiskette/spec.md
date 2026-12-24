## ADDED Requirements

### Requirement: Verweis mit doppeltem Doppelpunkt
`req~KET-0015~1`

Verbindlichkeit: MUST

Die Prüfung meldet jeden Verweis unter den Quellen, dessen Name `::` enthält, als Befund mit Datei, Zeile und der Schreibweise mit Punkten; Dateien mit den Endungen `.md`, `.txt` und `.rst` lässt sie dabei außer Betracht.

Needs: impl, utest

#### Scenario: Rust-Test mit Modul im Verweis
- **WHEN** `src/lib.rs` in Zeile 12 einen `utest`-Verweis mit dem Namen `tests::alarm` auf `SAF-0001` enthält und ein zweiter Test dieselbe Anforderung belegt
- **THEN** endet die Prüfung mit einem Befund, der `src/lib.rs`, die Zeile 12 und `tests.alarm` nennt

#### Scenario: Schreibweise mit Punkten
- **WHEN** derselbe Verweis den Namen `tests.alarm` nennt
- **THEN** gibt es dazu keinen Befund

#### Scenario: Doppelter Doppelpunkt außerhalb des Verweises
- **WHEN** eine Zeile neben einem gültigen Verweis den Code `use super::*;` enthält
- **THEN** gibt es dazu keinen Befund

#### Scenario: Beispiel in der Dokumentation
- **WHEN** eine Datei `src/LIESMICH.md` einen Verweis mit dem Namen `tests::alarm` enthält
- **THEN** gibt es dazu keinen Befund
