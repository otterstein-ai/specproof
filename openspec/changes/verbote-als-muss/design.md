# Design

## Context

Die Stufen stehen in `kennungen.STUFEN`. Daran hängen vier Dinge:

- `pruefe_felder` meldet jeden Wert, der nicht darin steht.
- `Anforderung.stufe` liefert für jeden Wert, der nicht darin steht, `MUST`. Das ist der Rückfall für die alte
  Schreibweise ohne Feldzeile.
- `satz.IN_WORTEN` übersetzt die Stufe in das Wort vor der Aussage.
- `SOLL_STUFEN` entscheidet, ob eine Begründung die Anforderung abschließt.

Dieselbe Klasse liest auch frühere Stände: die vorige Baseline für das Freigabedokument und jeden Stand für die
Historie.

## Goals / Non-Goals

**Goals**

- Jede Aussage stimmt auch ohne ihre Zeile `Verbindlichkeit:`.
- Kein Verbot aus einem früheren Stand erscheint je als Pflicht.
- Wer umstellt, erfährt aus dem Befund, was zu tun ist, und behält seine Belege.

**Non-Goals**

- Sätze automatisch umschreiben oder am Text erkennen, ob ein Satz ein Verbot ist.

## Decisions

### 1. Beide Verbotsstufen entfallen

- Entschieden wurde über `MUST NOT`. Bei `SHOULD NOT` beschreibt die Aussage ebenso das unerwünschte Verhalten
  („Die Statusleuchte blendet im abgedunkelten Raum“). Bliebe es, gäbe es zwei Regeln für dieselbe Frage.
- *Verworfen:* nur `MUST NOT` streichen und `SHOULD NOT` behalten.

### 2. Befund statt Hinweis, Version 1.13.0

- Ein Hinweis ließe beide Schreibweisen auf Dauer zu.
- Streng nach Semantic Versioning verlangte das 2.0.0. Mit 1.5.0 sind schon einmal Befehle in einer Nebenversion
  entfallen, im CHANGELOG als „inkompatibel“ gekennzeichnet. So auch hier. 2.0.0 würde außerdem die Zusage
  beenden, dass die Schreibweise mit `SHALL` „in allen Versionen 1.x“ gilt; das ist nicht beabsichtigt.
- *Verworfen:* Hinweis in 1.13.0 und Befund in 2.0.0.

### 3. Frühere Stufen kennt das Werkzeug weiter, erlaubt sind sie nicht

- `STUFEN` enthält nur noch `MUST`, `SHOULD` und `MAY`. Neu ist `FRUEHERE_STUFEN` mit `MUST NOT` und `SHOULD NOT`.
  `Anforderung.stufe` erkennt beide Listen, `pruefe_felder` erlaubt nur die erste.
- **Warum nicht einfach streichen:** `Anforderung.stufe` fiele auf `MUST` zurück. Aus „Darf nicht: Das Gerät
  überträgt Messdaten an Dritte“ würde im Freigabedokument „Muss: Das Gerät überträgt Messdaten an Dritte“, in der
  Gegenüberstellung mit der vorigen Baseline ebenso wie in der Historie. `KET-0013` verlangt deshalb das Gegenteil,
  mit einem Test je Stelle.
- `IN_WORTEN` und `SOLL_STUFEN` behalten die früheren Werte. Ein noch nicht umgestelltes Projekt sieht in Matrix und
  Dokumenten dasselbe wie vorher, dazu den Befund.
- `KET-0006`, `MAT-0010`, `MAT-0012` und `EIN-0008` nennen die früheren Stufen nicht mehr; was für sie gilt, steht nur
  noch in `KET-0013`. Die Revision steigt, weil ihr Geltungsbereich kleiner wird.

### 4. Text des Befunds

- „Verbindlichkeit „MUST NOT“ gibt es seit 1.13.0 nicht mehr: als `MUST` schreiben und die Aussage umkehren („nur …“,
  „erst wenn …“ oder „kein …“). Nicht nur das Wort austauschen, sonst wird aus dem Verbot eine Pflicht.“ Bei
  `SHOULD NOT` entsprechend mit `SHOULD`.
- Bei jedem anderen unbekannten Wert bleibt der heutige Text mit den drei erlaubten Werten.

### 5. Revision beim Umstellen

- Die Regel „Eine andere Verbindlichkeit ist eine Bedeutungsänderung“ bekommt eine Ausnahme: Wechselt ein Verbot von
  `MUST NOT` zu `MUST` oder von `SHOULD NOT` zu `SHOULD` und verlangt der neue Satz dasselbe, bleibt die Revision. Das
  ist dieselbe Ausnahme wie beim Wechsel von der alten Schreibweise ins Feldformat.
- Der Auftraggeber sieht die Umstellung trotzdem: Das Freigabedokument führt die Anforderung unter „Text geändert,
  Revision gleich“ mit alter und neuer Fassung. Als `Änderungsgrund:` schlagen die Konventionen „Verbot neu
  formuliert, Bedeutung unverändert“ vor.
- Im Zweifel steigt die Revision, wie bisher. Beispiel: Aus „überträgt Messdaten an Dritte“ (verboten) wird „nur mit
  Zustimmung des Nutzers“. War die Zustimmung vorher nicht vorgesehen, ist das eine neue Regel.

### 6. Nachweis eines „nur“

- `MUST NOT` galt als erfüllt, „wenn nachgewiesen ist, dass es nicht eintritt“. Damit das nicht verloren geht, sagen
  die Konventionen: Ein Satz mit „nur …“, „erst wenn …“ oder „kein …“ braucht mindestens ein Szenario für den Fall,
  der abgewiesen wird oder nicht eintritt. Der Beleg dafür ist `negtest`, wo sich der Fall herstellen lässt, sonst
  `anal` oder `insp`.
- Das bleibt eine Regel für Menschen und Assistenten. Eine Prüfung müsste am deutschen Satz erkennen, ob er ein
  Verbot ist, und läge oft falsch.

## Risks / Trade-offs

- **Nur das Wort wird ausgetauscht.** Das kehrt die Bedeutung um, und die Prüfung kann es nicht erkennen. Dagegen
  stehen der Befundtext, der Ablauf im Skill, die Gegenüberstellung im Freigabedokument und die Freigabe des
  Vorschlags durch einen Menschen.
- **Projekte mit eigener Liste in `openspec/config.yaml`** sagen ihrem KI-Assistenten weiter, `MUST NOT` sei erlaubt.
  `init` nennt die abweichenden Regelzeilen schon heute; das CHANGELOG weist darauf hin.
