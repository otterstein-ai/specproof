# Proposal

## Why

Mit Teilanforderungen (1.9.0) zeigt die Nachweismatrix als PDF vor jeder Kennung die Gliederungsnummer des
Freigabedokuments. Die Nummern beginnen in jedem Bereich neu. Freigabedokument und Prüfzeugnis zeigen dazu eine
Überschrift je Bereich, die Matrix nicht: Im Beispielprojekt mit neun Bereichen kommt die Nummer 1 dort neunmal vor, ohne
dass man sieht, warum. Aufgefallen ist das erst am größeren Beispiel, nach dem Release.

Dazu wiederholt die Spalte „Bereich“ in jeder Zeile einer Gruppe denselben Namen und nimmt der Spalte Beleg, der
längsten, 25 mm weg.

## What Changes

- **Überschriften je Gruppe:** Die PDF ordnet die Anforderungen in denselben Gruppen und derselben Reihenfolge wie das
  Freigabedokument: mit Legende nach Bereich, ohne nach Fähigkeit. Die Überschrift nennt Kürzel, Name und wie viele
  Anforderungen abgeschlossen sind, wie die Übersicht des Prüfzeugnisses.
- **Keine Spalte Bereich mehr in der PDF.** Der Platz geht an die Spalte Beleg. Ein Teil, der aus einem anderen Bereich
  stammt als seine Oberanforderung, nennt seinen Bereich unter dem Titel.
- **Die CSV bleibt, wie sie ist:** Reihenfolge, Spalten und Inhalt ändern sich nicht.

Bewusst nicht:

- **Durchlaufende Nummern** nur in der Matrix. Dieselbe Anforderung hätte dann in zwei Dokumenten zwei Nummern.
- **Eine Einstellung,** die die Gruppen abschaltet, wie `nach_bereich` beim Prüfzeugnis. Danach hat niemand gefragt; wer
  anders sortieren will, hat die CSV.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `nachweismatrix`: Revision 8 von `MAT-0006` (Reihenfolge der PDF, keine Spalte Bereich); neu `MAT-0015` (Gliederung
  der PDF).

## Impact

- **Code:** `generator.py` (Gruppe und Platz je Zeile), `matrix.py` (Felder der Zeile), `ausgabe.py` (Überschriften,
  Spalten), `satz.py` (Überschrift vor einer Zeile, die höher ist als eine Seite).
- **Dokumente:** Konventionen Abschnitt 6, CHANGELOG.
- **Beispielprojekt:** keine Änderung nötig; es hat Bereiche und Teile und zeigt die Gliederung von selbst.
- **Verträglichkeit:** Programme lesen die CSV unverändert weiter. Die PDF sieht anders aus: andere Reihenfolge, wenn die
  Spezifikation Bereiche mischt, und keine Spalte Bereich.
- **Reihenfolge:** eigener PR nach dem Merge dieses Vorschlags, erscheint mit 1.10.0. Unabhängig von `aenderungsgrund`.
