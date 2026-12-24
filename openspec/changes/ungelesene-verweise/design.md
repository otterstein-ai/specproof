# Design

## Context

- OpenFastTrace übergeht alles, was nicht seiner Schreibweise entspricht, ohne Hinweis. Sein Bericht nennt aber zu jedem gelesenen
  Verweis Datei und Zeile.
- `pruefung.verweise_mit_doppelpunkten` (1.17.0) sucht nur nach `::` und lässt `.md`, `.txt` und `.rst` aus. Damit bleibt auch
  `CMakeLists.txt` außen vor, obwohl `nachweis` Verweise daraus liest.
- `pruefung.VERWEIS`, das Muster für die eigenen Dateitypen, kennt nur ein Ziel je Verweis und keine Umlaute.

## Goals / Non-Goals

**Goals**

- Kein gemeinter Verweis fällt still weg.
- Kein Fehlalarm bei Mustern und Beispielen, sonst schaltet jemand die Prüfung ab.

**Non-Goals**

- Prüfen, ob ein Verweis an der richtigen Stelle steht.

## Decisions

### 1. Was ein gemeinter Verweis ist

- Nach `[` oder `(` folgt eine Nachweisart (`impl`, `utest`, `itest`, `negtest`, `insp`, `meas`, `demo`, `anal`), auch groß
  geschrieben.
- Danach kommt ein Pfeil in irgendeiner Schreibweise und dahinter der Kurzname einer Anforderung, die es im Projekt gibt. Fehlt der
  Pfeil, muss `req~` vor dem Kurznamen stehen.
- Fehlt am Zeilenende das Ziel oder die Klammer, zählt die nächste Zeile ohne ihr Kommentarzeichen mit.
- Eine geschlossene Klammer mit Leerraum dahinter beendet die Stelle. So wird aus `[utest~alarm~1] belegt …` kein Verweis.
- Verweise mit `::` im Namen bleiben wie bisher ein Befund, auch ohne bekannte Anforderung.
- *Verworfen:* alles melden, was mit `[utest~` beginnt. Das träfe jede Erklärung der Schreibweise in einem Kommentar.

### 2. Ob er gelesen wurde

- Maßgeblich ist der Bericht von OpenFastTrace: Steht dort zu Datei und Zeile ein Beleg mit dieser Art und diesem Namen, ist der
  Verweis gelesen. In den eigenen Dateitypen entscheidet, was `nachweis` dort gelesen hat.
- *Verworfen:* die Schreibweise von OpenFastTrace nachbauen und danach entscheiden. Zwei Regeln für dasselbe laufen auseinander,
  spätestens mit der nächsten Version.

### 3. Der Befund

```text
tests/alarm.rs:12: Verweis „[utest~zu warm~1->req~SAF-0001~1]“ wird nicht gelesen. Richtig: [utest~<testname>~1->req~SAF-0001~1]
app/alarm.rb:7: Verweis „[utest~zu_warm~1->req~SAF-0001~1]“ wird nicht gelesen, weil „.rb“ kein bekannter Dateityp ist. In
nachweis.toml unter [trace] weitere_dateitypen = [".rb"] ergänzen
```

- Die richtige Schreibweise nennt Art und Anforderung aus dem Verweis und ihre gültige Revision. Der Testname bleibt ein
  Platzhalter: Welcher Test gemeint war, weiß nur, wer ihn geschrieben hat. Bei `::` steht wie bisher der Name mit Punkten.

### 4. Dokumentation

- `.md`, `.txt` und `.rst` bleiben außen vor, außer wenn `nachweis` die Datei liest: `CMakeLists.txt` und was unter
  `weitere_dateitypen` steht.

### 5. Eigene Dateitypen

- Ein Verweis darf mehrere Ziele nennen, durch Kommas getrennt, und Umlaute im Namen haben. Die Langform geht mit allen Zielen als
  eine Zeile an OpenFastTrace, sonst wäre der Testname doppelt vergeben. Bei der Kurzform entsteht je Ziel eine Zeile.

## Risks / Trade-offs

- **Fehlalarm bei einem Beispiel, das eine echte Anforderung nennt** → An einer Probe mit dieser Regel gab es in diesem Repository
  (1536 gelesene Stellen, 153 Anforderungen) und im Beispielprojekt keinen. Wer so ein Beispiel im Code braucht, schreibt einen
  Platzhalter statt der Kennung.
- **Kurznamen ohne Legende sind gewöhnliche Wörter** (`alarm`) → Ohne Klammer, Nachweisart und Pfeil davor zählt keines.

## Migration Plan

- Keine Umstellung. Wer einen Befund bekommt, übernimmt die genannte Schreibweise oder ergänzt den Dateityp.

## Open Questions

Keine.
