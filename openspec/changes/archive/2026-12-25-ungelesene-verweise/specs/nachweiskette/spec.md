## RENAMED Requirements

- FROM: `### Requirement: Verweis mit doppeltem Doppelpunkt`
- TO: `### Requirement: Kein Verweis fällt still weg`

## MODIFIED Requirements

### Requirement: Kein Verweis fällt still weg
`req~KET-0015~2`

Verbindlichkeit: MUST

Die Prüfung meldet jeden gemeinten Verweis unter den Quellen, der nicht gelesen wird, als Befund mit Datei, Zeile und richtiger Schreibweise. Gemeint ist eine Stelle, an der nach `[` oder `(` eine Nachweisart und nach einem Pfeil der Kurzname einer Anforderung des Projekts steht, und jeder Verweis mit `::` im Namen. Dateien mit den Endungen `.md`, `.txt` und `.rst` bleiben außer Betracht, wenn auch sonst niemand Verweise daraus liest.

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

#### Scenario: Schreibfehler
- **WHEN** ein `utest`-Verweis auf eine Anforderung des Projekts ein Leerzeichen im Namen, keine Revision, `=>` statt `->` oder keine schließende Klammer hat und ein zweiter Test dieselbe Anforderung belegt
- **THEN** endet die Prüfung mit einem Befund, der Datei, Zeile und die richtige Schreibweise mit Nachweisart, Anforderung und gültiger Revision nennt

#### Scenario: Verweis über zwei Zeilen
- **WHEN** ein Verweis am Zeilenende nach dem Pfeil aufhört und die Anforderung in der nächsten Kommentarzeile steht
- **THEN** meldet die Prüfung ihn mit der ersten Zeile

#### Scenario: Ungelesener Dateityp
- **WHEN** ein richtig geschriebener Verweis in `app/alarm.rb` steht und `nachweis.toml` die Endung `.rb` nicht nennt
- **THEN** meldet die Prüfung ihn und nennt die Einstellung `weitere_dateitypen`

#### Scenario: Muster im Kommentar
- **WHEN** ein Kommentar die Schreibweise mit Platzhaltern wie `<testname>` erklärt oder einen Test nur erwähnt, ohne Pfeil auf eine Anforderung des Projekts
- **THEN** gibt es dazu keinen Befund

#### Scenario: Gelesene Textdatei
- **WHEN** ein Verweis mit einem Leerzeichen im Namen in `CMakeLists.txt` steht
- **THEN** meldet die Prüfung ihn

## ADDED Requirements

### Requirement: Listen und Umlaute in selbst gelesenen Dateien
`req~KET-0016~1`

Verbindlichkeit: MUST

In Dateien, die OpenFastTrace nicht liest und die Prüfung deshalb selbst liest, darf ein Verweis wie in jeder anderen Datei mehrere Anforderungen nennen, durch Kommas getrennt, und Umlaute im Namen haben.

Needs: impl, utest, itest

#### Scenario: Mehrere Anforderungen in einem Verweis
- **WHEN** eine Assemblerdatei einen `utest`-Verweis mit dem Namen `prüfe_start` auf `start` und `ton` enthält, durch ein Komma getrennt
- **THEN** zählt der Test für beide Anforderungen, und OpenFastTrace meldet kein Duplikat
