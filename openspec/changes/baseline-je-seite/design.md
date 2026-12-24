# Design

## Context

- `satz.leinwand` schreibt die Fußzeile: links Entwurfsvermerk und Tags mit Commit, rechts die Seitenzahl, darunter die eigene
  Zeile des Projekts. Mit `Kopf.fuss` kann ein Dokument den linken Text seit 1.16.0 selbst bestimmen, bisher nur der Vergleich.
- Links ist auf A4 hoch Platz für 417 pt, mit Entwurfsvermerk für 370 pt. Der Text mit `baseline/1.0` und einem Tag braucht 328 pt.

## Goals / Non-Goals

**Goals**

- Jede Seite eines Dokuments, das jemand unterschreibt, sagt für sich, wozu sie gehört.

**Non-Goals**

- Fälschungen erkennen. Dafür gibt es das unterschriebene Dokument im Repository und seinen Commit.

## Decisions

### 1. Reihenfolge

- `Baseline baseline/1.0 · erstellt 05.12.2026, 14:43 Uhr · v1.0.0 · Commit 222222222222`: zuerst, was der Auftraggeber kennt.
- Der Zeitpunkt steht wie auf der ersten Seite, ohne die Zeitzone. Sie steht dort daneben.
- *Verworfen:* Baseline und Zeitpunkt in den Kopf ab Seite 2. Dort stehen schon Art, Projekt und Stand, und ein langer Projektname
  füllt die Zeile. Außerdem hätte Seite 1 dann als einzige eine andere Stelle dafür.

### 2. Zu wenig Platz

1. Die Tags entfallen, wenn die Zeile sonst in die Seitenzahl liefe. Ein Commit kann viele haben.
2. Reicht das nicht, wird die Schrift kleiner, bis höchstens 6 pt.
3. Reicht auch das nicht, endet der Name der Baseline mit „…“. Vollständig steht er auf der ersten Seite.

- Baseline, Zeitpunkt, Commit und Seitenzahl stehen damit immer da.

## Risks / Trade-offs

- **Zwei gleiche Dokumente, kurz nacheinander erzeugt,** tragen dieselbe Minute → Sie stammen aus demselben Commit für dieselbe
  Baseline. Nur geänderte Einstellungen könnten sie noch unterscheiden, und die machen das Dokument zum Entwurf, solange sie nicht
  eingecheckt sind.

## Migration Plan

- Keine Umstellung.

## Open Questions

Keine.
