# Design

## Context

- `junit.py` kennt je Test eine Gruppe (`classname`) und einen Namen (`name`). Ein Verweis nennt `Gruppe.Name` oder nur den Namen.
- cargo-nextest schreibt als `classname` die Kennung des Testprogramms und als `name` den Weg durch die Module. Aus einem echten
  Lauf (0.9.154, Paket `beispiel`):

  | Wo der Test steht | `classname` | `name` |
  |---|---|---|
  | `src/lib.rs`, `mod tests` | `beispiel` | `tests::alarm` |
  | `src/main.rs`, `mod tests` | `beispiel::bin/beispiel` | `tests::alarm` |
  | `tests/start.rs` | `beispiel::start` | `alarm` |
  | `rstest` mit `#[case]` | `beispiel` | `tests::grenze::case_1`, `…::case_2_kalt`, ab zehn Fällen `…::case_01` |
  | `rstest` mit `#[case]` und `#[values]` | `beispiel` | `tests::grenze::case_1::grad_1_27` |
  | `rstest` nur mit `#[values]` | `beispiel` | `tests::grenze::grad_1_27` |
  | `#[ignore]` | – | steht nicht im Bericht |

- `basisgruppe` nimmt bei Schrägstrichen nur den letzten Teil, wegen GoogleTest. Aus `beispiel::bin/beispiel` wird so `beispiel`:
  Heute gelten gleichnamige Tests aus Programm und Bibliothek als Varianten **eines** Tests.
- Das Datum erbt ein Testfall seit 1.13.1 auch vom äußersten Element (#43). Für cargo-nextest ist es damit nicht mehr leer, wie
  #49 es noch beschreibt; nur das genauere am Testfall wird nicht gelesen.

## Goals / Non-Goals

**Goals**

- Ein durchgefallener Rust-Test macht seine Anforderung „nicht erfüllt“, wo immer er steht.
- Kein Verweis fällt wegen `::` still weg, und nie wird unter mehreren Tests einer still ausgewählt.

**Non-Goals**

- Rust-Quelltext lesen. Zugeordnet wird nur über den Bericht.

## Decisions

### 1. Der Weg zählt zur Gruppe

- Enthält `classname` oder `name` ein `::`, ist der letzte Teil der Name und alles davor die Gruppe, mit Punkten verbunden:
  `beispiel.bin.beispiel.tests` und `alarm`. In einer Gruppe mit `::` trennt auch der Schrägstrich.
- Ohne `::` bleibt alles, wie es ist. `basisname` und `basisgruppe` ändern sich nicht, denn `mutation.py` nutzt sie mit.
- *Verworfen:* `::` im Verweis zulassen und für OpenFastTrace übersetzen. Dann gäbe es zwei Schreibweisen, und wer den Verweis im
  Code sucht, fände ihn in den Dokumenten anders geschrieben.

### 2. Suche

1. ganzer Weg (`beispiel.tests.alarm`), wie heute `Gruppe.Name`
2. Name allein (`alarm`), wie heute
3. Name mit dem Ende der Gruppe (`tests.alarm`, `start.gleicher_name`), nur für Tests mit `::`, nur ganze Teile

- Passen in einer Stufe mehrere Tests, ist der Verweis mehrdeutig. Die nächste Stufe kommt nur dran, wenn keiner passt.
- Der ganze Weg geht vor, sonst wäre `beispiel.tests.alarm` aus der Bibliothek nie eindeutig: Der Weg im Programm,
  `beispiel.bin.beispiel.tests.alarm`, endet genauso.
- **Zwei Tests mit demselben Weg:** `mod start` in der Bibliothek und die Datei `tests/start.rs` ergeben beide `beispiel.start`.
  Das bleibt mehrdeutig, auch mit ganzem Weg. Die Matrix nennt dann zur Gruppe dazu, wie sie im Bericht heißt; Abhilfe ist
  Umbenennen.
- *Verworfen:* Stufe 3 auch für Gruppen mit Punkten, etwa `test_alarm.test_init` bei pytest. Nützlich, aber ein eigenes Thema: Es
  änderte die Zuordnung bestehender Projekte.

### 3. Varianten von rstest

- Variantenteil ist `case_<Nummer>`, wahlweise mit `_<Name>`, wenn davor ein Funktionsname steht und danach nur noch Teile der Form
  `<Argument>_<Nummer>_<Wert>` kommen. So bleibt ein Modul `case_1_modul` mit eigenen Tests ein Modul.
- **Fehlende Nummer:** Sind `case_1` und `case_3` da und `case_2` nicht, kommt ein übersprungenes Ergebnis dazu. „Durchgefallen“
  geht weiter vor. Gezählt wird über alle Berichte zusammen, weil ein Lauf in Teilen mehrere schreibt.
- Folge: Eine gewöhnliche Funktion namens `case_1` in einem Modul lässt sich nicht belegen, der Verweis hat „kein Ergebnis“.

### 4. Datum

- `timestamp` am Testfall, sonst das der nächsten Suite darüber. Es zählt der Tag, wie er dasteht, ohne Umrechnung der Zeitzone.

### 5. Befund bei `::`

- `pruefen` sucht unter den Quellen nach Verweisen, deren Name `::` enthält, in allen Dateien außer Dokumentation (`.md`,
  `.txt`, `.rst`), wo Verweise als Beispiele stehen. Der Befund:

  ```text
  src/lib.rs:12: Verweis „tests::alarm“ wird nicht gelesen, „::“ ist darin nicht erlaubt. Mit Punkten schreiben: tests.alarm
  ```

- Nur `::`, keine allgemeine Suche nach unlesbaren Verweisen: In diesem Repository gibt es damit keinen Fehlalarm. Eine allgemeine
  träfe Muster wie `[utest~<testname>~1->…]` in Kommentaren.

### 6. Beispielprojekt

- Unter `beispiel/ausprobieren/rust/` liegen eine Testdatei mit Verweis und der Bericht von cargo-nextest dazu, mit einem
  durchgefallenen Test in einem Modul. Der Ordner gehört nicht zu den Quellen, der Stand des Beispiels bleibt vollständig.
- Der Versuch kopiert die Testdatei nach `tests/` und nennt den Bericht unter `[matrix] junit`: `req~SAF-0001` wird „nicht
  erfüllt“. Ein Integrationstest spielt ihn durch.
- *Verworfen:* Rust fest ins Beispiel aufnehmen. Dann brauchte jeder, der es durchspielt, die Rust-Werkzeuge.

## Risks / Trade-offs

- **cargo-nextest oder rstest ändern ihre Namen** → Ein Verweis hat dann „kein Ergebnis“, die Anforderung wird „nicht geprüft“, nie
  fälschlich „erfüllt“. Die Testdaten nennen die Fassungen, mit denen sie entstanden sind.
- **Andere Testrahmen schreiben auch `::`** → Dieselbe Regel gilt dort. Bestenfalls wird ein Test auffindbar, schlimmstenfalls ein
  Verweis mehrdeutig, und das steht in der Matrix.

## Migration Plan

- Keine Umstellung nötig. Wer einen Befund zu `::` bekommt, ersetzt es durch Punkte.

## Open Questions

Keine.
