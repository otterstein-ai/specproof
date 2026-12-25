# Design

## Context

- `satz.leinwand` schreibt die Fußzeile auf 10,5 mm Höhe: links Entwurfsvermerk und Angaben, rechts die Seitenzahl. Darüber liegt
  bei 14,5 mm eine Linie, darunter bei 6,5 mm die eigene Zeile des Projekts. Der Text der Seite endet über 20 mm.
- `satz.fuss_links` wählt seit 1.17.2 für zwei Dokumente zwischen „ohne Tags“, „kleiner“ und „gekürzt“. Alle anderen Dokumente
  prüfen den Platz nicht. Der Vergleich kürzt vorab nach Zeichen.

## Goals / Non-Goals

**Goals**

- Eine Regel für alle Dokumente, bei der nichts verloren geht und nichts übereinander steht.

**Non-Goals**

- Die Kopfzeile. Dort steht nichts, was mit der Zahl der Tags wächst.

## Decisions

### 1. Keine Tags

- Eine einzelne Seite braucht einen Weg zum genauen Stand, und den gibt der Commit. Ein Tag lässt sich versetzen, ein Commit nicht.
- Im Freigabedokument und im Abnahmeprotokoll nennt die Baseline dem Auftraggeber den Stand mit einem Namen, den er kennt.
- *Verworfen:* Tags zeigen, solange sie passen. Dann fehlten sie in manchen Dokumenten ohne erkennbaren Grund.
- *Verworfen:* Tags auf weitere Zeilen umbrechen. Das füllt jede Seite mit einer Liste, die schon auf der ersten steht.

### 2. Mehrere Zeilen

1. Die Angaben stehen in fester Reihenfolge, getrennt mit „·“. Was nicht mehr in die Zeile passt, beginnt die nächste.
2. Nur eine Angabe, die allein länger ist als eine Zeile, wird mitten im Namen umbrochen, ohne eingefügtes Trennzeichen. Ein
   zusätzlicher Strich sähe aus wie ein Teil des Namens.
3. Entwurfsvermerk und Seitenzahl stehen in der ersten Zeile, die weiteren Zeilen beginnen unter der ersten Angabe.

- Die Fußzeile wächst nach oben, die eigene Zeile des Projekts bleibt an ihrem Platz. Zwei Zeilen passen in den heutigen Rand. Ab der
  dritten endet der Text der Seite entsprechend höher. Das braucht erst ein Name von rund 120 Zeichen.
- *Verworfen:* immer zwei Zeilen. Im Normalfall reicht eine, und jede Seite sähe unnötig voller aus.
- *Verworfen:* kleinere Schrift wie in 1.17.2. Mit einer zweiten Zeile ist sie nicht mehr nötig, und 6 pt liest sich im Scan schlecht.

## Risks / Trade-offs

- **Eine lose Seite des Prüfzeugnisses nennt nicht mehr den Versionsnamen** → Commit und Dokument-ID führen zum Bericht, und der nennt
  die Tags.
- **1.17.2 und 1.17.3 ändern dieselbe Zeile kurz nacheinander** → Mit einem Tag und kurzem Namen unterscheiden sie sich nur um den Tag.

## Migration Plan

- Keine Umstellung.

## Open Questions

Keine.
