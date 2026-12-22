# Design

## Context

`generator.freigabe` vergleicht den aktuellen Stand mit der jüngsten früheren Baseline, zu der ein gültiger
Freigabedatensatz vorliegt. `staende.lies_stand` liest die Anforderungen jenes Stands aus Git, `aenderungen.vergleiche`
ordnet sie je Kennung ein: neu, geändert, entfallen, Text geändert bei gleicher Revision. `dokumente._aenderungen` macht
daraus je Gruppe eine Tabelle Kennung · Revision · Titel. Beide Fassungen liegen beim Vergleich also schon vor; das
Dokument zeigt sie nur nicht.

Feldzeilen liest `kennungen.zerlege` vor dem ersten Szenario. Zwei Eigenheiten sind für einen freien Text wichtig: Eine
Feldzeile endet heute am Zeilenende, und jede Kennung in Backticks im Block zählt als Kennung der Anforderung.

Für #19 ist am 22.12.2026 entschieden: beide Fassungen vollständig übereinander mit markierten Unterschieden, eine
Feldzeile `Änderungsgrund:`, ein fehlender Grund als Hinweis und sichtbar im Dokument, Version 1.10.0.

## Goals / Non-Goals

**Goals**

- Wer unterschreibt, sieht zu jeder Änderung auf einer Stelle: was galt, was gilt, warum.
- Ein alter Grund gibt sich nie als Grund einer neuen Änderung aus.
- Bestehende Projekte laufen nach dem Update ohne Eingriff weiter.

**Non-Goals**

- Internes Protokoll je Anforderung (#18), Grund bei entfallenen Anforderungen, Pflicht zum Grund (proposal.md).

## Decisions

### 1. Feldzeile `Änderungsgrund:`

```markdown
### Requirement: Alarm bei Übertemperatur
`req~SAF-0001~2`

Verbindlichkeit: MUST

Änderungsgrund: Der Sensorhersteller gibt eine Messabweichung von 2 °C an; der Alarm
kommt deshalb früher (K-002).

Wenn die gemessene Temperatur 26 °C überschreitet, löst das Gerät einen Alarm aus.

Needs: impl, utest
```

- *Freier Text über mehrere Zeilen:* Das Feld reicht bis zur nächsten Leerzeile oder Feldzeile. Anders als bei
  `Kundenkennung:` ist ein Grund oft länger als eine Zeile. Endete das Feld am Zeilenende, rutschte der Rest still in
  die Aussage, und der Auftraggeber läse ihn als Teil der Anforderung.
- *Mehrere Zeilen `Änderungsgrund:`* sind erlaubt, für mehrere Änderungen zwischen zwei Baselines (Entscheidung 2).
- *Nicht Teil der Aussage:* Schlüsselwörter sind darin erlaubt („vorher SHOULD, jetzt MUST“).
- *Nicht die eigene Kennung:* Eine Kennung in Backticks im Grund zählt nicht als Kennung der Anforderung, wie bei
  `Teil von:` (1.9.0).
- *Leere Zeile:* ein Befund mit Datei und Zeile. Sie kommt nur vor, wenn jemand das neue Feld benutzt; kein bestehendes
  Projekt scheitert dadurch.
- *Revision:* Der Grund ändert die Bedeutung nicht und erhöht die Revision nicht.

### 2. Welcher Grund gehört zu welcher Änderung

Die Feldzeile bleibt nach der Freigabe in der Anforderung stehen. Ändert sich die Anforderung für die nächste Baseline
erneut und vergisst jemand den neuen Grund, stünde im Freigabedokument der alte, und niemand könnte das erkennen.

**Entscheidung:** Das Dokument zeigt nur Gründe, die bei dieser Anforderung in der vorigen Baseline noch nicht standen.
Verglichen wird der Text ohne Rücksicht auf Leerraum.

| Vorige Baseline | Jetzt | Im Dokument |
|---|---|---|
| kein Grund | Grund A | A |
| Grund A | Grund B | B |
| Grund A | Grund A und Grund B | B |
| Grund A | Grund A | „kein Grund angegeben“ |
| kein Grund | Grund A und Grund B (zwei Änderungen seither) | A und B |

- Alte Gründe darf man stehen lassen oder entfernen. Die Konventionen empfehlen, sie beim nächsten Ändern zu ersetzen;
  der Verlauf steht in Git und ab 1.11.0 in der Historie.
- *Verworfen:* die Revision im Feld nennen (`Änderungsgrund: Rev. 2: …`). Das wäre eine zweite Stelle, die beim Ändern
  mitziehen muss, und hilft bei „Text geändert, Revision gleich“ nicht.
- *Verworfen:* den Grund aus dem archivierten Änderungsvorschlag nehmen. Der Abschnitt `## Why` ist für das Team
  geschrieben, gilt für den ganzen Vorschlag und nennt interne Zusammenhänge.

### 3. Der Grund allein ist keine Änderung

`aenderungen._inhalt` vergleicht heute den ganzen Block. Eine nachgetragene oder entfernte Zeile `Änderungsgrund:` würde
die Anforderung unter „Text geändert, Revision gleich“ führen, obwohl sich für den Auftraggeber nichts geändert hat. Der
Vergleich lässt sie deshalb aus (`ABN-0004`, Revision 3). `Kundenkennung:` und `Teil von:` zählen weiter: Die Zuordnung
bestätigt der Auftraggeber mit.

### 4. Nur eine Zuordnung geändert

Haben sich an einer Anforderung nur die Zeilen `Kundenkennung:` oder `Teil von:` geändert, zeigt das Dokument diese Zeile
mit altem und neuem Wert, ohne die beiden gleichen Fassungen und ohne „kein Grund angegeben“. Der Fall ist häufig: Steigt
die Revision einer Oberanforderung, ziehen alle ihre Teile die Zeile `Teil von:` nach (`TEI-0003`). Zehn Teile ergäben
sonst zwanzig gleiche Fassungen und zehn Hinweise. Steht trotzdem ein neuer Grund da, erscheint er.

### 5. Aufbau im Dokument

Im Teil „Änderungen gegenüber …“ bleibt je Gruppe die Tabelle Kennung · Revision · Titel als Überblick. Darunter folgt
je Anforderung:

1. Kopfzeile: Kennung, „Rev. 1 → Rev. 2“, neuer Titel
2. „Änderungsgrund:“ fett, dahinter der Text, oder „kein Grund angegeben“
3. „Bisher (baseline/1.0, Rev. 1)“: Titel, Verbindlichkeit, Aussage, Nachweisarten und Szenarien der alten Fassung
4. „Neu (Rev. 2)“: dasselbe von der neuen Fassung

- *Übereinander, nicht nebeneinander:* Zwei Spalten auf A4 hoch lassen je etwa 85 mm; Szenarien als Tabelle werden darin
  unlesbar.
- *Vollständig statt Ausschnitt:* Einzelne geänderte Wörter ohne Zusammenhang versteht der Leser nicht (#19).
- *Die neue Fassung steht zweimal im Dokument,* hier und im vollständigen Wortlaut weiter hinten. Gewollt: Der Teil
  hinten ist der freigegebene Stand, der Teil vorn erklärt den Weg dorthin.
- *„Entfallen“:* dieselbe Kopfzeile, darunter „Bisher (baseline/1.0, Rev. 1)“ ohne Markierung. Ohne den Wortlaut bestätigt
  der Auftraggeber den Wegfall von etwas, das er im Dokument nicht nachlesen kann. Ein Grund erscheint dort nicht
  (proposal.md).
- *„Neu“:* unverändert, nur die Tabelle. Der Wortlaut steht hinten, eine alte Fassung gibt es nicht.
- Szenarien bleiben ungeteilt (`ABN-0013`), Markdown-Zeichen erscheinen nicht (`ABN-0009`): Beide Fassungen laufen durch
  `satz.wortlaut`.

### 6. Unterschiede markieren

- **Zeichen:** in der alten Fassung Entferntes durchgestrichen, in der neuen Neues unterstrichen. Ein Satz vor der ersten
  Anforderung erklärt beides. Farbe darf dazukommen, trägt die Aussage aber nicht (Schwarzweißdruck).
- **Verglichen** wird wortweise (`difflib`) der lesbare Text ohne Markdown, Feld für Feld: Titel mit Titel, Wort der
  Verbindlichkeit mit Wort der Verbindlichkeit, Aussage mit Aussage, Nachweisarten mit Nachweisarten.
- **Szenarien** gehören über ihren Namen zusammen. Ein Szenario ohne Gegenstück ist ganz durchgestrichen oder ganz
  unterstrichen.
- **Weitgehend neu geschrieben:** Stimmen in einem Feld weniger als die Hälfte der Wörter überein, ist das ganze Feld
  markiert. Ein Flickenteppich aus einzelnen gleichen Wörtern („der“, „und“) liest sich schlechter als zwei klare Texte.
- **Nichts zu markieren:** Hat sich nur die Reihenfolge der Szenarien oder die Auszeichnung im Markdown geändert, steht
  dort „Wortlaut gleich; geändert haben sich nur Reihenfolge oder Auszeichnung.“ Sonst suchte der Leser vergeblich.
- **Ein Baustein:** Die Historie (#18, 1.11.0) zeigt Unterschiede mit denselben Zeichen und benutzt denselben Vergleich.

### 7. Hinweis der Prüfung

- `pruefen` vergleicht den Stand mit der jüngsten Baseline mit gültigem Freigabedatensatz, wie das Freigabedokument, und
  nennt die Anforderungen, bei denen dort „kein Grund angegeben“ stünde. So fällt der fehlende Grund beim Ändern auf und
  nicht erst, wenn das Dokument zur Unterschrift geht.
- **Ein** Hinweis für alle, höchstens zehn Kennungen in sortierter Reihenfolge und die Zahl der übrigen, wie bei
  `ABN-0007`. Nach dem Update kann ein Projekt Dutzende haben.
- Der Rückgabewert ändert sich nicht. Ohne frühere Baseline gibt es keinen Hinweis und keinen zusätzlichen Git-Aufruf.
- Ist der Stand der Baseline nicht lesbar (`StandFehler`), nennt der Hinweis das, statt zu schweigen.

### 8. Wer den Grund schreibt

Der Grund steht in einem Dokument, das der Auftraggeber unterschreibt. Konventionen und Skill sagen deshalb: in seiner
Sprache, ein bis zwei Sätze, ohne Interna. Ein KI-Assistent schreibt den Grund nur, wenn ein Mensch oder eine Unterlage
ihn nennt; sonst fragt er. Ein erfundener Grund wäre schlimmer als keiner.

### 9. Version

Neu sind eine freiwillige Feldzeile, ein Hinweis und mehr Inhalt im Freigabedokument. Keine Prüfung scheitert, die vorher
bestand. Das ist eine Nebenversion: 1.10.0.

## Risks / Trade-offs

- **Längeres Dokument:** Jede geänderte Anforderung braucht etwa doppelt so viel Platz wie im Wortlaut. Bei vielen
  Änderungen wächst der vordere Teil stark. Die Tabelle je Gruppe bleibt als Überblick davor.
- **Text ohne Leerzeile nach dem Grund:** Folgt die Aussage direkt auf den Grund, gehört sie nach Entscheidung 1 zum
  Grund. Dann ist die Aussage leer. `pruefen` meldet eine Anforderung mit Änderungsgrund und ohne Aussage als Befund.
- **Vergleich über einen Formatwechsel:** Wechselt eine Anforderung aus der alten Schreibweise (`SHALL` im Satz) ins
  Feldformat, zeigt das Dokument das als Textänderung. Das stimmt und kommt je Anforderung einmal vor.

## Open Questions

Zu entscheiden, jeweils mit Empfehlung (PR-Text, Abschnitt „Zu entscheiden“): entfallene Anforderungen im Wortlaut
(Entscheidung 5), nur neue Gründe zeigen (2), Zuordnung allein ohne Fassungen und ohne fehlenden Grund (4).
