# Design

## Context

- `staende.lies_stand` liest die Anforderungen eines Tags, Branchs oder Commits ohne Checkout, mit den Kennungen ihrer Bilder.
  `fassungen.fassung` macht daraus den lesbaren Wortlaut ohne Markdown. Beides nutzt das Freigabedokument.
- `unterschiede.py` vergleicht wortweise. `in_einem` stellt beide Fassungen schon in einem Text dar, für das
  Änderungsprotokoll.
- Lukas hat die Darstellung am 24.12.2026 an einer Probe mit echten Anforderungen bestätigt (#60).

## Goals / Non-Goals

**Goals**

- Wer das Dokument liest, liest die Anforderungen und sieht nebenbei jede Änderung. Er muss nichts nachschlagen.
- Keine Änderung am Wortlaut bleibt unmarkiert, und nichts Unverändertes ist kräftig markiert.

**Non-Goals**

- Ein allgemeines Vergleichswerkzeug für Dateien oder Code.

## Decisions

### 1. Der Befehl und seine Stände

| Aufruf | vergleicht |
|---|---|
| `vergleich` | letzter Commit → Arbeitsstand |
| `vergleich baseline/1.0` | Baseline → Arbeitsstand |
| `vergleich baseline/1.0 baseline/1.1` | Baseline → Baseline |
| `vergleich 4f26290 main` | Commit → Branch |
| `vergleich --vorschlag hoehere-grenze` | gültige Anforderungen → dieselben nach Übernahme des Vorschlags |

- Der Arbeitsstand sind die Dateien, wie sie gerade daliegen, auch neue und nicht eingecheckte.
- Trägt ein Branch denselben Namen wie ein Tag, gilt der Tag (Anlass: #42).
- Der Befehl nimmt nur eindeutige Stände an. Freie Worte deutet der KI-Assistent (Entscheidung 8): Ein Werkzeug, das „die
  neuesten Änderungen“ selbst auslegt, läge manchmal falsch, ohne dass es jemand merkt.
- Gibt es keinen Unterschied, sagt der Befehl es und schreibt kein Dokument.
- *Verworfen:* ohne Angabe gegen die letzte Baseline vergleichen. Das zeigt das Freigabedokument, und beim Korrekturlesen kämen
  alle Änderungen seit der Baseline mit, auch die längst gelesenen.

### 2. Offene Vorschläge

- Das Werkzeug wendet die Deltas eines Vorschlags im Speicher an: Hinzugefügte Anforderungen kommen dazu, geänderte ersetzen
  die mit gleicher Überschrift, entfernte fallen weg, umbenannte bekommen die neue Überschrift. So arbeitet auch
  `openspec archive`.
- Passt ein Delta nicht, weil es etwa eine Anforderung ändert, die es nicht gibt, bricht der Befehl mit einer Meldung ab. Ein
  Vergleich, in dem eine Änderung fehlt, wäre schlimmer als keiner.
- *Verworfen:* `openspec archive` in einer Kopie aufrufen. Dafür brauchte der Befehl Node.js und einige Sekunden je Aufruf.
- `--vorschlag` steht allein, ohne `VON` und `BIS`; zusammen ist es ein Eingabefehler.

### 3. Aufbau des Dokuments

- Erste Seite wie bei den übrigen Dokumenten: beide Stände mit Name, Commit und Zeitpunkt, die Zahl neuer, geänderter,
  entfallener und unveränderter Anforderungen, die Erklärung der vier Markierungen und der Satz „Dieses Dokument dient dem
  Lesen und Besprechen. Es ist keine Freigabe.“
- Danach die Anforderungen in der Reihenfolge des neuen Stands, gegliedert wie im Freigabedokument. Eine entfallene steht dort,
  wo sie im alten Stand stand.
- Vorgabe ist das ganze Dokument, weil es sich als Ganzes lesen soll. `--nur-geaenderte` nennt die Zahl der weggelassenen.
- Das Dokument kann an den Auftraggeber gehen. Deshalb nennt es weder Autoren noch Commit-Nachrichten noch die Begründung aus
  dem Vorschlag. Der Änderungsgrund steht da, weil ihn der Auftraggeber auch im Freigabedokument liest.

### 4. Zwei Stärken

| Markierung | Bedeutung | zusätzlich |
|---|---|---|
| kräftig rot | Zeichen entfernt | durchgestrichen |
| kräftig grün | Zeichen neu | unterstrichen |
| blass rot, blass grün | Text gleich: verschoben, oder Rest eines geänderten Worts | bei Verschobenem ein Hinweis |

- **Ähnliche Wörter:** Stehen sich zwei Wörter gegenüber, die zu mindestens 60 % gleich sind, ist das Wort blass und nur der
  Unterschied kräftig. Das gilt für „weicht“ → „weichen“. Darunter ist
  das ganze Wort ersetzt, etwa bei „Taste“ → „Knopf“.
- **Zahlen** sind mit ihrer Einheit immer ganz markiert: „28 °C“ → „30 °C“. Eine einzelne markierte Ziffer übersieht man.
- **Altes steht unmittelbar vor Neuem,** beide in einem Text.
- Ist ein Satz weitgehend neu geschrieben, steht erst der alte ganz da, dann der neue. Dieselbe Schwelle wie im
  Freigabedokument: weniger als die Hälfte der Wörter gleich.
- *Verworfen:* nur Farbe. In Graustufen sähen Rot und Grün gleich aus.

### 5. Verschobenes

- Sätze der Aussage, Schritte eines Szenarios und ganze Szenarien, die innerhalb derselben Anforderung an anderer Stelle
  wortgleich wieder auftauchen, gelten als verschoben: am alten Ort blass rot mit „verschoben, war hier“, am neuen blass grün mit
  „verschoben, steht jetzt hier“.
- Eine Anforderung, die nur an anderer Stelle oder in einer anderen Datei steht, ist unverändert. So zählen es Freigabedokument
  und Änderungsprotokoll.

### 6. Angaben, Bilder und Begriffe

- Kennung mit Revision, Verbindlichkeit, Nachweisarten, Kundenkennung, `Teil von:`, Sichtbarkeit und Änderungsgrund folgen
  denselben Regeln wie der Wortlaut.
- Ein ausgetauschtes Bild steht zweimal da, das alte rot, das neue grün gerahmt und beschriftet.
- Hat einer der Stände ein Glossar, stehen vor den Anforderungen die Begriffe mit denselben Markierungen. Eine geänderte
  Bedeutung kann eine Anforderung ändern, deren Text gleich bleibt.

### 7. Umgestellte Kennungen

- Hat das Projekt seine Kennungen einmal umgestellt, ordnet der Vergleich alte und neue nach `[historie] umstellungen` einander
  zu, wie die Historie. Sonst stünde nach einer Umstellung alles als entfallen und als neu da.

### 8. Freie Worte

Der Skill übersetzt, was der Mensch sagt, in zwei Stände:

| Der Mensch sagt | Stände |
|---|---|
| „die neuesten Änderungen“ | nicht eingecheckte Änderungen an Anforderungen, wenn es welche gibt; sonst der offene Vorschlag dieses Zweigs; sonst der letzte Commit, der Anforderungen geändert hat, gegen seinen Vorgänger |
| „was du gerade gemacht hast“ | der Stand vor der Sitzung gegen den Arbeitsstand oder der Vorschlag aus der Sitzung |
| „seit der letzten Freigabe“ | die jüngste Baseline gegen den Arbeitsstand |
| „letzte Woche gegen heute“ | der letzte Commit vor dem genannten Tag gegen den Arbeitsstand |

- Der Assistent nennt beide Stände mit Name, Commit und Datum, bevor er das Dokument erzeugt. Passen mehrere Deutungen, fragt er.
  So fällt eine falsche Deutung auf, bevor jemand das falsche Dokument liest.

## Risks / Trade-offs

- **Langes Dokument:** Bei 200 Anforderungen sind es wohl über 100 Seiten. Dafür gibt es `--nur-geaenderte`, und die erste Seite
  nennt die Zahlen.
- **Grenzfälle der Ähnlichkeit:** Bei 60 % wird es Wörter geben, die ein Mensch anders einordnen würde. Falsch ist die Anzeige
  dann nie, nur feiner oder gröber als gewünscht. Der Wert steht an einer Stelle im Code.
- **Verwechslung mit dem Freigabedokument:** Der Satz auf der ersten Seite und der eigene Titel „Vergleich zweier Stände“
  beugen vor. Ein Unterschriftsfeld gibt es nicht.

## Open Questions

Keine. Wer den Vorschlag freigibt, entscheidet damit auch über drei Punkte, die das Ticket offen ließ: die Vorgabe ohne Angabe
(Entscheidung 1), das ganze Dokument als Vorgabe (Entscheidung 3) und dass Freigabedokument und Änderungsprotokoll bleiben, wie
sie sind (`proposal.md`).
