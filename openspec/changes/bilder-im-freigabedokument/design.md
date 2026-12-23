# Design

## Context

- `kennungen.zerlege` kennt keine Bilder. Die Zeile bleibt in der Aussage stehen, `fliesstext` zieht sie in den Absatz,
  und `ohne_markdown` entfernt nur `**`, Backticks und Überschriften.
- `aenderungen.inhalt` vergleicht Titel und Text. Der Inhalt einer Bilddatei kommt darin nicht vor.
- `staende.lies_stand` liest einen früheren Stand mit `git ls-tree` und `git show` als Text.
- Das Prüfzeugnis entsteht aus dem Bericht (JSON) und lässt sich auch ohne das Repository erzeugen.
- Ausprobiert mit OpenSpec 2.3.0: `openspec archive` übernimmt nur `spec.md`. Ein Bild daneben wandert mit dem Vorschlag
  ins Archiv, unter `openspec/specs/` fehlt es, und der Verweis zeigt ins Leere.

## Goals / Non-Goals

**Goals**

- Was der Auftraggeber unterschreibt, enthält alles, was eine Anforderung verlangt, oder `pruefen` scheitert.
- Kein Bild ändert sich zwischen zwei Baselines, ohne dass das Freigabedokument es zeigt.

**Non-Goals**

- Bilder bearbeiten, vergleichen oder Unterschiede darin markieren.

## Decisions

### 1. Das Dokument ist maßgeblich, immer

- Satz ohne Bilder: „Maßgeblich ist der Wortlaut in diesem Dokument; der Commit nennt den Stand im Repository, aus dem es
  erzeugt wurde.“ Mit mindestens einem Bild: „Maßgeblich sind Wortlaut und Bilder in diesem Dokument; …“.
- Eine eigene Anforderung (`ABN-0021`), weil der Satz bestimmt, was gilt. Bisher verlangte ihn keine.
- *Verworfen:* Einstellung in `nachweis.toml`.

### 2. Ein Bild steht in eigener Zeile vor dem ersten Szenario

- Dort hat es eine eindeutige Stelle zwischen zwei Absätzen. In einem Szenario stünde es in einer Tabellenzelle und
  widerspräche `ABN-0013` (Szenario ohne Seitenumbruch), mitten im Satz hätte es im PDF keinen Platz.
- Ein Szenario verweist mit Worten auf das Bild („wie im Bild „Startbild““). Dafür braucht jedes Bild eine Beschreibung.
- Bilder in Codeblöcken und zwischen Backticks sind Text und bleiben es.
- *Verworfen:* Bilder überall zulassen. *Verworfen:* ein Bild an anderer Stelle still weglassen.

### 3. Pfad wie in Markdown, relativ zur Spezifikation

- So zeigen GitHub und jeder Editor das Bild an. Empfohlen ist der Ordner `bilder/` neben der `spec.md`.
- Der Pfad darf aus dem Ordner hinaus, aber nicht aus dem Repository.
- Beim Archivieren muss das Bild mit. Vergisst es jemand, meldet `pruefen` die fehlende Datei; der Skill nennt den Schritt.

### 4. Ob sich ein Bild geändert hat, entscheidet der Inhalt

- Verglichen wird die Objektkennung von Git: für die Baseline aus `git ls-tree`, für den aktuellen Stand mit
  `git hash-object`. Damit gilt dieselbe Umwandlung wie beim Committen (`.gitattributes`).
- Ein umbenanntes Bild mit gleichem Inhalt ändert den Text der Anforderung und ist deshalb wie bisher eine Textänderung.
- Haben sich nur Bilder geändert, darf das Dokument nicht sagen, dass sich „nur Reihenfolge oder Auszeichnung“ geändert
  haben (`ABN-0017`). Stattdessen steht „Bild geändert“ beim neuen Bild.
- Das alte Bild kommt als Bytes aus `git cat-file --batch`; `lies_objekte` liest bisher nur Text.
- Lässt sich das alte Bild nicht lesen, etwa bei Git LFS ohne geladene Datei, steht an seiner Stelle „Bild aus
  <Baseline> nicht lesbar“. Das Dokument entsteht trotzdem, und die Änderung bleibt sichtbar.

- Eine eigene Anforderung (`ABN-0023`) statt einer neuen Revision von `ABN-0016`: Deren Satz ist schon lang, und OpenSpec
  lehnt mehr als 500 Zeichen ab.

### 5. Größe

- Höchstens so breit wie der Text und höchstens eine halbe Seite hoch, das Seitenverhältnis bleibt. Vergrößert wird nie:
  Ein Bildpunkt ist höchstens 1/96 Zoll groß. Bild und Beschreibung stehen immer auf derselben Seite.
- Durchsichtige Flächen eines PNG erscheinen weiß.

### 6. Prüfzeugnis nennt nur die Beschreibung

- Das Prüfzeugnis entsteht auch ohne Repository, die Bilddatei wäre dann nicht da. Es zeigt „Bild: Startbild“. Was gilt,
  steht im Freigabedokument.
- *Verworfen:* Bilder in den Bericht aufnehmen. Er würde groß und bekäme eine neue Formatversion.

## Risks / Trade-offs

- [Bilder machen das PDF groß] → keine Grenze, die Dateien stehen so auch im Repository. Die Konventionen raten zu PNG für
  Zeichnungen und JPG für Fotos.
- [Neuer Befund nach dem Update] → steht im CHANGELOG. Ohne ihn fehlte das Bild still im unterschriebenen Dokument.
- [Reiner Bildaustausch fehlt in der Historie] → Konventionen: neues Bild, neuer Dateiname, Revision erhöhen.
- [Ein Bild sagt etwas anderes als der Text] → das kann kein Werkzeug erkennen. Die Konventionen raten: Was gilt, steht im
  Satz; das Bild erläutert es.
- [Ob der neue Satz rechtlich trägt] → nicht geprüft.
