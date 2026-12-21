# Design

## Context

Freigabedokument und Prüfzeugnis zeigen je Anforderung eine Kopfzeile mit Kennung und Titel, darunter eine
Merkmalszeile („Kunde: LH-017 · Bereich Safety · Stufe MUST“) und dann den Wortlaut: Aussage, verlangte
Nachweisarten, Szenarien (`satz.wortlaut`, `ABN-0009`). Die Verbindlichkeit steht nur in der Merkmalszeile, in
kleiner grauer Schrift. Nach den Konventionen steht das Schlüsselwort nie in der Aussage; die Aussage einer
`MUST NOT`-Anforderung beschreibt daher das verbotene Verhalten im Indikativ.

Der Abschnitt Kundendokument im Freigabedokument (`KUN-0007`) nennt heute je Kennung die aufgreifenden
Anforderungen, die entfallenen Kennungen mit Grund und die nicht aufgegriffenen. Eine Kennung, die nur
teilweise aufgegriffen ist, erscheint als aufgegriffen; was von ihr fehlt, steht nirgends im Dokument.

## Goals / Non-Goals

**Goals**

- Wer nur die Aussage liest, erkennt, ob sie verlangt, empfohlen, erlaubt oder verboten ist.
- Das Dokument verwendet für die Verbindlichkeit dasselbe Wort wie die Anforderung.
- Der Auftraggeber bestätigt mit der Freigabe auch, was bewusst nicht übernommen ist.
- Ein Szenario ist auf einen Blick lesbar.

**Non-Goals**

- Begriffe in Konventionen, Spezifikationen und Bericht ändern (proposal.md, „Bewusst nicht“).

## Decisions

### 1. Ein Wort vor der Aussage, fett

| Verbindlichkeit | vor der Aussage |
|---|---|
| `MUST` | **Muss:** |
| `MUST NOT` | **Darf nicht:** |
| `SHOULD` | **Soll:** |
| `SHOULD NOT` | **Soll nicht:** |
| `MAY` | **Darf:** |

- Die Wörter sind die Spalte „heißt“ der Konventionen (Abschnitt 2). Dort und im Dokument steht dasselbe.
- *Fett, für alle fünf gleich, ohne Farbe:* Farbe geht im Schwarzweißdruck verloren, und ein Verbot ist kein
  Fehler; Rot läse sich wie „nicht erfüllt“.
- *Ort:* am Anfang des ersten Absatzes der Aussage. Beginnt die Aussage mit einer Aufzählung, steht das Wort als
  eigene Zeile davor.
- *Alte Schreibweise* (ohne Zeile `Verbindlichkeit:`, `SHALL` im Satz): ebenfalls „Muss:“. Das Wort wiederholt
  dann das `SHALL` im Satz, führt aber nicht in die Irre, und der Bericht `pruefzeugnis.json`, aus dem das
  Prüfzeugnis entsteht, sagt nicht, in welcher Schreibweise eine Anforderung stand.
- *Ohne Aussage* (Bericht der Formatversion 1): kein Wort; dort steht wie heute der Hinweis, dass der Wortlaut
  fehlt.
- *Verworfen:* die Aussage bei verneinten Stufen nur sichtbar absetzen (Rahmen, Einzug). Das zeigt, dass etwas
  anders ist, aber nicht, was.
- *Verworfen:* „Kann:“ für `MAY`. „Darf“ ist die Bedeutung in den Konventionen und die übliche deutsche
  Entsprechung von „may“ in Normen. Ein zweites Wort für denselben Wert wäre eine neue Quelle für
  Missverständnisse.

### 2. „Verbindlichkeit“ in Merkmalszeile und Übersicht

- Merkmalszeile in Freigabedokument und Prüfzeugnis: „Verbindlichkeit MUST“ statt „Stufe MUST“. Das
  englische Schlüsselwort bleibt dort, weil es in der Anforderung im Repository steht; das deutsche Wort steht
  vor der Aussage.
- Übersicht im Prüfzeugnis: Spaltenkopf „Verbindlichkeit“, getrennt wie in der Nachweismatrix
  („Verbind-/lichkeit“), damit die Spaltenbreite bleibt.
- Abnahmeprotokoll und Nachweismatrix nennen die Verbindlichkeit schon so oder gar nicht.

### 3. Datei „Bewusst nicht übernommen“

```toml
[kundendokument]
name  = "Lastenheft Muster GmbH, Fassung 3"
liste = "kunde/lastenheft.csv"
nicht_uebernommen = "kunde/nicht-uebernommen.csv"   # wahlweise
```

```text
Kennung;Vorgabe;Grund
LH-017;Akustischer Alarm zusätzlich zur Anzeige;vom Auftraggeber einer späteren Phase zugeordnet
LH-020;Export als PDF;vereinbart am 12.11.: CSV genügt
;Schnittstelle zum Altsystem;mündlich gewünscht, nicht Teil des Auftrags
```

- *Eigene Datei statt Spalte in der Liste:* Zu einer Kennung gibt es oft mehrere Teile, die nicht übernommen
  sind, und manche Vorgabe hat keine eigene Kennung. Eine Spalte hätte je Kennung genau eine Zelle.
- *Format wie die Liste:* CSV in UTF-8 mit oder ohne Byte-Order-Mark, Semikolon, Spalten nach Namen aus der
  Kopfzeile. Derselbe Leser, dieselben Befunde.
- *Spalten:* `Vorgabe` und `Grund` sind Pflicht und nicht leer: Ohne Grund ist der Eintrag eine Lücke, keine
  Entscheidung. `Kennung` darf leer sein; steht dort eine, muss sie in der Liste stehen, sonst ist es ein Befund
  (Tippfehler, alte Fassung), wie bei `KUN-0003`.
- *Ohne `liste`:* `nicht_uebernommen` allein ist ein Befund. Der Abschnitt hängt am Kundendokument.
- *Darstellung:* im Abschnitt Kundendokument nach „Nicht aufgegriffen“ die Unterüberschrift „Bewusst nicht
  übernommen“, ein Satz („Diese Vorgaben sind bewusst keine Anforderung dieses Stands; mit der Freigabe
  bestätigt der Auftraggeber das.“) und eine Tabelle Kennung · Vorgabe · Grund in der Reihenfolge der Datei.
  Mit Schlüssel und leerer Datei steht dort „Keine.“; ohne Schlüssel fehlt die Unterüberschrift.
- *Bei jeder Baseline:* Der Abschnitt zeigt immer den ganzen Stand der Datei. Änderungen an der Datei zwischen
  zwei Baselines listet das Dokument nicht gesondert; die Datei ist kurz, und der Auftraggeber liest sie ganz.
- *Wirkung auf das Urteil:* keine. Eine Kennung mit Einträgen hier ist trotzdem aufgegriffen oder nicht; ganz
  weggefallene Kennungen bleiben „Entfällt“ in der Liste.

### 4. Szenario nicht über den Seitenumbruch

`satz.wortlaut` setzt jedes Szenario samt Abstand davor in ein `KeepTogether`. Passt es nicht mehr auf die
Seite, beginnt es auf der nächsten. Ist ein Szenario länger als eine Seite, teilt ReportLab es wie bisher, statt
es abzuschneiden.

### 5. Revisionen

`ABN-0009` steigt auf Revision 3: Was das Dokument zeigt, ändert sich in der Sache (Wort vor der Aussage,
andere Bezeichnung). Der Umbruchschutz ist eine eigene Anforderung `ABN-0013`, weil er für sich prüfbar ist und
die Abdeckung von `ABN-0009` sonst an einem Satzdetail hinge.

## Risks / Trade-offs

- **Doppelte Angabe:** Die Verbindlichkeit steht zweimal, auf Deutsch vor der Aussage und als Schlüsselwort in
  der Merkmalszeile. Gewollt: das eine für den Leser, das andere für den Abgleich mit dem Repository.
- **Text aus der PDF:** Wer Freigabedokument oder Prüfzeugnis maschinell ausliest, findet vor jeder Aussage ein
  zusätzliches Wort. Maschinenlesbar ist der Bericht `pruefzeugnis.json`, und der bleibt gleich.
- **Leere Seitenenden:** Der Umbruchschutz lässt am Seitenende mehr Platz frei.

## Open Questions

Keine.
