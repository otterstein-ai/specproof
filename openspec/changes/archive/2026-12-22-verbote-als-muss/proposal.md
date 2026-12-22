# Proposal

## Why

Bei `MUST NOT` und `SHOULD NOT` beschreibt die Aussage das verbotene Verhalten (#23):

```text
Verbindlichkeit: MUST NOT

Das Gerät überträgt Messdaten an Dritte.
```

Für sich gelesen sagt der Satz das Gegenteil dessen, was gemeint ist. Freigabedokument und Prüfzeugnis setzen seit
1.7.0 „Darf nicht:“ davor (#10). Überall sonst steht der Satz allein: im Diff und im Review, in einem Auszug, in
einer Mail, beim Überfliegen der Spezifikation. Schreibt jemand „darf nicht“ in den Satz, entsteht eine doppelte
Verneinung.

Gebraucht werden die beiden Stufen nicht. Jedes Verbot lässt sich als Muss-Regel schreiben, die auch allein richtig
gelesen wird. In dem Projekt, aus dem #23 stammt, gelang das bei allen Verboten, ohne ihre Bedeutung zu ändern.

Entschieden am 22.12.2026: `MUST NOT` entfällt. Der Vorschlag streicht `SHOULD NOT` mit, denn dort ist das Problem
dasselbe.

## What Changes

- **Drei Stufen statt fünf (inkompatibel):** `MUST`, `SHOULD` und `MAY`. `python -m nachweis pruefen` meldet
  `MUST NOT` und `SHOULD NOT` in den gültigen Anforderungen als Befund und endet mit einem Fehler. Der Befund nennt
  die neue Schreibweise und warnt davor, nur das Wort auszutauschen: Aus einem Verbot würde sonst eine Pflicht.
- **Neue Schreibweise für Verbote:** Der Satz sagt, was gilt, in einer von zwei Formen.

  | bisher | neu: `MUST` |
  |---|---|
  | `MUST NOT` – Das Gerät überträgt Messdaten an Dritte. | **Bedingung:** Das Gerät überträgt Messdaten an Dritte nur mit Zustimmung des Nutzers. |
  | `MUST NOT` – Das Gerät speichert Standortdaten. | **Verneinung:** Das Gerät speichert keine Standortdaten. |

  Die Bedingung ist die bessere Form, wenn es einen erlaubten Weg gibt. Die Verneinung passt immer. Es bleibt also
  kein Verbot übrig, das sich nicht schreiben lässt.
- **Nachweis eines „nur“:** Die Konventionen verlangen ein Szenario für den Fall, der abgewiesen wird, und empfehlen
  dafür `negtest`. Lassen sich nicht alle Wege testen, belegt `anal` oder `insp` den Rest.
- **Umstellen ohne neue Nachweise:** Sagt der neue Satz dasselbe wie das alte Verbot, ist das eine reine
  Umformulierung: Die Revision bleibt, die Belege gelten weiter. Kommt eine Bedingung hinzu, die vorher nicht
  dastand, steigt die Revision.
- **Frühere Stände bleiben lesbar:** Freigabedokument, Änderungsprotokoll und Historie zeigen ein Verbot aus einer
  früheren Baseline weiter mit „Darf nicht:“ und `MUST NOT`. Freigegebene Stände ändern sich nicht.

Bewusst nicht:

- **Erst nur ein Hinweis, der Fehler später.** Dann stünden zwei Schreibweisen nebeneinander, und neue Verbote kämen
  weiter in der alten dazu.
- **Verbote von selbst umschreiben.** Den Satz umzudrehen ist eine Entscheidung über den Inhalt. Der Skill beschreibt
  den Weg, ein Mensch gibt das Ergebnis frei.
- **Deutsche Wörter wie „muss“ oder „darf nicht“ in der Aussage melden** (dritter Punkt in #23). Ohne `MUST NOT` gibt
  es keine doppelte Verneinung mehr, und die Wörter kommen auch zu Recht vor, etwa in Zitaten.
- **Verbotsstufen schon im Änderungsvorschlag melden.** `validiere` prüft Vorschläge mit OpenSpec, und OpenSpec kennt
  die Stufen nicht. Dieselbe Lücke gibt es heute für jeden unbekannten Wert.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `nachweiskette`: Revision 2 von `KET-0007` (drei Stufen, Befund mit der neuen Schreibweise), neu `KET-0013`
  (frühere Verbotsstufen bleiben lesbar), Revision 3 von `KET-0006` (nennt nur noch `SHOULD`).
- `nachweismatrix`: Revision 2 von `MAT-0010` und `MAT-0012` (nennen nur noch `SHOULD` und `MUST`).
- `abnahmeunterlagen`: Revision 4 von `ABN-0009` (Verbot in neuer Schreibweise, drei Wörter vor der Aussage).
- `einbindung`: Revision 2 von `EIN-0008` (nennt nur noch `SHOULD` und `MAY`).

## Impact

- **Code:** `kennungen.py` (erlaubte und frühere Stufen getrennt, Text des Befunds), sonst nur Kommentare und
  Ausgabetexte in `ablauf.py`, `matrix.py`, `pruefung.py` und `ausgabe.py`. Die Bewertung bleibt gleich.
- **Vorlagen:** Konventionen (Stufen, Schreibweise von Verboten, Revision), Skill (Ablauf zum Umstellen),
  `openspec-config.yaml.vorlage`.
- **Dieses Repository:** `openspec/config.yaml`, `AGENTS.md` (Liste der Schlüsselwörter), README, CHANGELOG 1.13.0. Die
  eigenen Anforderungen haben kein Verbot in der alten Schreibweise.
- **Beispielprojekt:** `SEC-0001` und `USE-0005` in der neuen Schreibweise mit gleicher Revision; die Anleitung
  erklärt an ihnen, wie ein Verbot geschrieben und belegt wird.
- **Verträglichkeit:** Ein Projekt mit `MUST NOT` oder `SHOULD NOT` besteht die Prüfung nach dem Wechsel auf 1.13.0 erst,
  wenn die Sätze umgeschrieben sind. Wer die Version festhält, merkt vorher nichts. In einer vorhandenen
  `openspec/config.yaml` stehen die alten Stufen weiter, bis das Projekt sie ändert; `init` nennt die neuen Regeln.
