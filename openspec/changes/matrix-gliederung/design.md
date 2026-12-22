# Design

## Context

`generator._mit_gliederung` holt Nummer und Ebene je Zeile aus `dokumente.gruppen`, der Gliederung des
Freigabedokuments. Name und Kürzel der Gruppe liefert dieselbe Funktion mit; die Matrix verwirft sie heute.
`ausgabe.schreibe_pdf` schreibt die Zeilen in der Reihenfolge der CSV. `satz.gruppenkopf` baut die Überschrift, die das
Prüfzeugnis in seiner Übersicht benutzt.

Erprobt am 22.12.2026 in einer Kopie außerhalb des Repositorys mit dem Beispielprojekt (13 Anforderungen, neun Bereiche):
Die Matrix passt weiter auf zwei Seiten, die CSV ist Byte für Byte gleich.

## Goals / Non-Goals

**Goals**

- Eine Gliederungsnummer bedeutet in jedem Dokument dasselbe, und man sieht, zu welcher Gruppe sie gehört.
- Wer die CSV auswertet, merkt nichts.

**Non-Goals**

- Andere Spalten, Breiten oder Farben der Matrix.
- Die Gruppierung in Freigabedokument oder Prüfzeugnis ändern.

## Decisions

### 1. Gruppen des Freigabedokuments, ohne Ausnahme

Gruppen, Reihenfolge und Nummern kommen aus `dokumente.gruppen`. Mit Legende sind es Bereiche, ohne Legende Fähigkeiten;
ein Teil steht in der Gruppe seiner Oberanforderung. Das gilt auch bei nur einer Gruppe: Eine Regel weniger, und das
Freigabedokument macht es genauso.

- *Verworfen:* Überschriften nur mit Teilanforderungen. Dann wechselt das Aussehen der Matrix mit der ersten Zeile
  `Teil von:`, und die Übersicht nach Bereich fehlt allen anderen.
- *Verworfen:* die Reihenfolge der CSV mitziehen. Eine Auswertung, die sich auf die Reihenfolge verlässt, bräche ohne
  Not.

### 2. Spalte Bereich entfällt in der PDF

Die Überschrift sagt es einmal je Gruppe. 25 mm mehr für die Spalte Beleg heißt weniger umgebrochene Testnamen. Steht ein
Teil in einer fremden Gruppe, stünde sein Bereich sonst nirgends; er kommt klein unter den Titel („Bereich Safety“), wie
in der Merkmalszeile des Freigabedokuments.

### 3. Überschrift und erste Zeile bleiben zusammen, auch bei hohen Zeilen

`gruppenkopf` hält Überschrift und erste Zeile einer Gruppe zusammen. In der Matrix kann eine Zeile höher sein als eine
Seite (viele Belege, nicht erkannte Mutanten); `satz.Tabelle` teilt sie dann. Beides zusammen bricht den Satz ab: In der
Erprobung scheiterte die PDF bei 60 Belegen in einer Anforderung.

**Entscheidung:** Passen Überschrift und erste Zeile zusammen nicht auf eine leere Seite, teilt `satz.Tabelle` die Zeile
hinter der Überschrift, statt beide als unteilbar zu behandeln. Erprobt mit 1 bis 200 Belegen, in der ersten und in einer
späteren Gruppe, dicht um die Grenze einer Seite in Einerschritten: kein Abbruch, kein Beleg fehlt, keine Überschrift
steht allein.

Der Test dafür braucht deshalb mehrere Höhen und nicht nur eine; bei 55 und 56 Belegen verhielt sich ein erster Versuch
anders als bei 54 und 57.

### 4. Kleinere Überschrift

Die Matrix ist in 6,5 pt gesetzt, die Übersicht des Prüfzeugnisses größer. Die Überschrift bekommt in der Matrix eine
kleinere Schrift und weniger Abstand, damit viele Bereiche die Tabelle nicht unnötig verlängern.

### 5. Version

Aussehen einer PDF, keine Prüfung und kein Format ändert sich: Teil von 1.10.0.

## Risks / Trade-offs

- **Andere Reihenfolge in PDF und CSV,** wenn die Spezifikation Bereiche mischt. Wer beide nebeneinander legt, sucht über
  die Kennung. Der Satz unter der Tabelle sagt weiter, dass die CSV dieselben Anforderungen enthält.
- **Längere PDF** bei vielen Bereichen mit je einer Anforderung: eine Zeile je Bereich.
