# Design

## Context

- Das Muster gibt es zweimal: Kundendokument und Klärungsliste. Beide sind freiwillig, stehen mit einem Abschnitt in
  `nachweis.toml`, werden mit Datei und Zeile geprüft und haben einen Abschnitt im Freigabedokument.
- `klaerungen.py` liest die erste Markdown-Tabelle mit allen Pflichtspalten, prüft Bezüge und liest die Liste zum Tag einer
  Baseline. Alle drei Teile braucht das Glossar genauso.
- `unterschiede.vergleiche` markiert Unterschiede zweier Texte ohne Farbe lesbar (`ABN-0017`).
- Bei einer fehlerhaften Klärungsliste lässt `freigabe` den Abschnitt weg und gibt einen Hinweis aus.

## Goals / Non-Goals

**Goals**

- Der Auftraggeber liest die Begriffe, bevor er die Anforderungen liest, und bestätigt beides mit einer Unterschrift.
- Keine Bedeutung ändert sich zwischen zwei Baselines, ohne dass das Freigabedokument es zeigt.

**Non-Goals**

- Prüfen, ob eine Bedeutung stimmt oder ob ein Begriff einheitlich benutzt wird. Das kann nur ein Mensch.

## Decisions

### 1. Eine Markdown-Tabelle

```toml
[glossar]
datei = "nachweis/glossar.md"
```

```markdown
| Begriff | Bedeutung | Kundenwort | Bezug |
|---|---|---|---|
| Alarm | Die Statusleuchte ist rot, bis die Temperatur wieder unter der Grenze liegt. | Warnung | SAF-0001, USE-0004 |
| Normalbetrieb | Das Gerät misst, und es besteht kein Alarm. | | USE-0003 |
```

- Aus denselben Gründen wie bei der Klärungsliste: Man liest sie im Repository, und ein Pull Request zeigt eine geänderte
  Bedeutung als eine geänderte Zeile. Text vor und nach der Tabelle ist erlaubt, `\|` steht für einen senkrechten Strich.
- `Kundenwort` steht für den Fall, dass der Auftraggeber dasselbe anders nennt. Leer heißt: Er sagt es auch so.
- *Verworfen:* Begriffe als Zeilen der Klärungsliste mit der Art „Begriff“. Eine Klärung wird einmal erledigt und
  verschwindet; ein Begriff gilt in jeder Baseline weiter.
- *Verworfen:* Begriffe als Anforderungen. Sie lassen sich nicht umsetzen und nicht testen.
- *Verworfen:* eine eigene Nummer je Begriff. Der Begriff selbst ist der Schlüssel.

### 2. Wann zwei Begriffe derselbe sind

- Groß- und Kleinschreibung und mehrfache Leerzeichen zählen nicht: „Alarm“ und „alarm“ sind doppelt und ein Befund. So
  werden auch die Begriffe zweier Baselines einander zugeordnet.
- Ein Kundenwort darf mehrfach vorkommen und auch gleich einem anderen Begriff sein. Genau diese Fälle soll das Glossar
  zeigen: Der Auftraggeber sagt „Freigabe“ und meint, was hier „Abnahme“ heißt.

### 3. Bezug wie in der Klärungsliste

- Kurznamen gültiger Anforderungen oder Kennungen des Kundendokuments, durch Kommas getrennt; alles andere ist ein Befund.
  Eine Regel für beide Listen. Leer heißt: gilt allgemein.

### 4. Der Abschnitt im Freigabedokument

- **Ort:** letzter Abschnitt vor dem Wortlaut der Anforderungen, nach „Klärungen“.
- **Reihenfolge:** alphabetisch, Umlaute wie der Grundbuchstabe (ä wie a, ß wie ss). Man schlägt darin nach.
  *Verworfen:* Reihenfolge der Datei; sie ist für Leser zufällig.
- **Text:** „Diese Begriffe gelten für alle Anforderungen in diesem Dokument. Mit seiner Unterschrift bestätigt der
  Auftraggeber ihre Bedeutung.“
- **Erste Seite:** „12 Begriffe gelten mit dieser Freigabe als bestätigt.“
- **Unterschrift:** Der Satz „Der Auftraggeber gibt den oben aufgeführten Anforderungsstand … frei“ endet mit „und bestätigt
  die Bedeutung der aufgeführten Begriffe“.
- Bezüge stehen mit Titel, weil der Leser das Repository nicht hat. Ein Glossar ohne Begriffe ergibt keinen Abschnitt.
- Die Sätze sind Formulierungsvorschläge, keine Rechtsberatung; das sagen Konventionen und CHANGELOG.

### 5. Änderungen seit der vorigen Baseline

- Sie stehen unter „Änderungen gegenüber <Baseline>“, weil der Auftraggeber dort nach Änderungen sucht, in einem eigenen Teil
  „Begriffe“ nach den Anforderungen. Auch ohne geänderte Anforderung erscheint er.
- **Geändert** ist ein Begriff mit anderer Bedeutung oder anderem Kundenwort. Nur Leerraum oder ein anderer `Bezug` ist
  keine Änderung.
- **Betroffene Anforderungen:** Bei einem geänderten Begriff steht jede Anforderung aus dem neuen `Bezug` mit „Rev. 1 →
  Rev. 2“, „Revision gleich“ oder „neu“. „Revision gleich“ ist kein Fehler, aber die Stelle, an der beide Seiten nachdenken
  sollen. Ohne Bezug steht „gilt allgemein“.
- **Vorige Baseline ohne lesbares Glossar:** ein Satz „In <Baseline> gab es noch kein Glossar; alle Begriffe sind neu.“ statt
  einer Liste, die den ganzen Abschnitt wiederholt.
- Das Glossar der Baseline liest das Werkzeug nach der `nachweis.toml` ihres Tags, wie die Klärungsliste.
- `python -m nachweis freigabe` nennt in der Ausgabe, wie viele Begriffe neu, geändert und entfallen sind, und die
  geänderten einzeln.

### 6. Fehler im Glossar verhindern das Dokument

- Bei der Klärungsliste ist ein fehlender Abschnitt ärgerlich, beim Glossar wäre er falsch: Der Auftraggeber
  unterschriebe Anforderungen, deren Begriffe er nicht gesehen hat. `freigabe` nennt deshalb die Befunde und endet mit 1.
- *Verworfen:* ein Dokument mit Entwurfsvermerk. Der Vermerk steht für nicht committete Änderungen; ein zweiter Grund
  machte ihn unschärfer.

### 7. Gemeinsamer Code

- Tabelle lesen, Bezüge prüfen und Datei zum Tag einer Baseline lesen ziehen aus `klaerungen.py` in ein gemeinsames Modul.
  Das ist eine Umstellung ohne neues Verhalten und kommt als eigener Commit vor allem anderen; die Tests der Klärungsliste
  bleiben dabei unverändert grün.

## Risks / Trade-offs

- **`Bezug` veraltet:** Eine neue Anforderung benutzt den Begriff, niemand trägt sie ein. Das Glossar gilt trotzdem für
  alle Anforderungen, und der Skill sieht bei einer geänderten Bedeutung alle durch, nicht nur die eingetragenen.
- **Zweite Stelle für Regeln:** In einer Bedeutung kann eine Vorgabe stecken („Alarm: … spätestens nach 2 Sekunden“), die
  niemand testet. Die Konventionen sagen: Was das System leisten soll, gehört in eine Anforderung.
- **Längeres Dokument:** Jeder Begriff ist eine Zeile. Wer sein Glossar groß werden lässt, macht das Dokument lang.

## Open Questions

Keine.
