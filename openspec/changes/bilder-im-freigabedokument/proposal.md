# Proposal

## Why

Auf der ersten Seite des Freigabedokuments steht: „Maßgeblich ist der Text im Repository zu diesem Commit.“ (#52) Viele
Auftraggeber haben dort keinen Zugang. Sie unterschreiben ein Dokument, das auf einen Text verweist, den sie nicht
sehen. Maßgeblich soll deshalb sein, was im Dokument steht.

Dann muss das Dokument aber auch alles zeigen, was eine Anforderung verlangt. Bei Bildern tut es das nicht. Ausprobiert
mit 1.13.1: Aus `![Startbild](bilder/start.png)` wird im PDF genau diese Zeichenfolge, das Bild fehlt. Eine Anforderung
wie „Die Anzeige ist aufgebaut wie im Bild“ wäre unterschrieben, ohne dass jemand das Bild gesehen hat.

Dazu kommt eine zweite Lücke: Ersetzt jemand die Bilddatei unter demselben Namen, bleibt der Text der Anforderung gleich.
Das Freigabedokument zählt sie dann als „unverändert“, nachgestellt mit einem roten und einem blauen Bild.

## What Changes

- **Maßgeblich ist das Dokument:** Die erste Seite nennt den Wortlaut in diesem Dokument als maßgeblich, mit Bildern auch
  diese. Der Commit sagt nur noch, aus welchem Stand es erzeugt wurde. Das gilt immer, ohne Einstellung.
- **Bilder im Freigabedokument:** Ein Bild in eigener Zeile vor dem ersten Szenario erscheint an seiner Stelle, mit der
  Beschreibung darunter. PNG und JPG, wie bei den Logos. Große Bilder werden verkleinert, kleine nicht vergrößert.
- **Ein ausgetauschtes Bild ist eine Änderung:** Der Vergleich mit der vorigen Baseline erkennt es am Inhalt der Datei,
  nicht am Namen. Das Freigabedokument zeigt altes und neues Bild und schreibt „Bild geändert“ dazu.
- **`pruefen` meldet, was das Dokument nicht zeigen könnte:** fehlende Datei, Webadresse, anderes Format, von Git
  ignorierte Datei, Bild in einem Szenario oder mitten im Satz, Bild ohne Beschreibung.
- **Prüfzeugnis:** Es nennt an der Stelle des Bilds dessen Beschreibung.

Bewusst nicht:

- **Eine Einstellung für den Satz auf der ersten Seite.** Zwei Sorten Freigaben wären schlechter als eine: Man müsste bei
  jedem Dokument nachsehen, welcher Text gilt.
- **SVG.** ReportLab zeichnet es nicht ohne ein weiteres Paket. Wer SVG hat, exportiert es als PNG.
- **Tabellen setzen.** Ihr Inhalt steht im Dokument, nur schlecht lesbar als Zeile mit Strichen. Das bekommt ein eigenes
  Ticket.
- **Die Einleitung einer Spezifikation (`## Purpose`) aufnehmen.** Sie ist keine Anforderung. Was gelten soll, gehört in
  eine Anforderung; die Konventionen sagen das künftig ausdrücklich.
- **Den reinen Austausch eines Bilds in der Historie zeigen.** Die Historie ist eine interne Unterlage. Die Konventionen
  empfehlen für ein neues Bild einen neuen Dateinamen, dann steht die Änderung auch dort.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `abnahmeunterlagen`: neu `ABN-0021` (maßgeblicher Wortlaut), `ABN-0022` (Bilder im Dokument) und `ABN-0023` (altes
  und neues Bild), Revision 4 von `ABN-0004` (geändertes Bild zählt als Änderung).
- `nachweiskette`: neu `KET-0014` (Bilder, die das Dokument nicht zeigen könnte, sind ein Befund).

## Impact

- **Code:** `kennungen.py` (Bilder einer Anforderung lesen und prüfen), `staende.py` und `stand.py` (Bilder eines früheren
  Stands aus Git), `aenderungen.py`, `fassungen.py`, `satz.py`, `dokumente.py`, `pdf.py`.
- **Vorlagen:** Konventionen und Skill (Bild einfügen, ersetzen, beim Archivieren mitnehmen).
- **Beispielprojekt:** eine Anforderung mit Bild, damit das Beispiel weiter alles zeigt.
- **Verträglichkeit:** Ein Projekt mit Bildern in Anforderungen kann nach dem Update einen Befund bekommen, der bisher
  fehlte. Bereits unterschriebene Freigabedokumente ändern sich nicht; in ihnen gilt weiter ihr alter Satz.
- **Version:** 1.14.0, zusammen mit #53.
