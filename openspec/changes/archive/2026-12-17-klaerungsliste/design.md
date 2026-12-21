# Design

## Context

Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis entstehen als PDF mit gemeinsamer Gestaltung
(`ABN-0012`, `dokumente.py`, `satz.py`). Der Auftraggeber sieht das Repository in der Regel nicht, sondern nur
diese Dokumente. Für offene Punkte gibt es heute nichts: Der Skill schickt sie in ein Issue, und das erreicht den
Auftraggeber nie.

Das Kundendokument (`KUN-0001` bis `KUN-0007`) zeigt das Muster, nach dem eine freiwillige, projektbezogene
Liste in `nachweis` hineinkommt: Abschnitt in `nachweis.toml`, Datei mit Spalten nach Namen, Befunde mit Datei
und Zeile in `pruefen`, Hinweise für das, was noch offen sein darf, und ein Abschnitt im Freigabedokument.

## Goals / Non-Goals

**Goals**

- Jeder offene Punkt hat einen Zuständigen und, wo möglich, eine Frist und einen Bezug auf Anforderungen.
- Ein Befehl zeigt, wer was noch klären muss, und erzeugt dazu eine PDF, die man verschicken kann.
- Der Unterzeichner einer Baseline sieht, was noch offen ist, welche Annahmen er mit der Unterschrift bestätigt
  und welche Antworten seit der vorigen Baseline gegeben wurden.
- Wer abnimmt, sieht, was noch offen ist, ohne dass das Urteil davon abhängt.
- Tippfehler, vergessene Antworten und überfällige Punkte fallen in `pruefen` auf.

**Non-Goals**

- Aufgaben des eigenen Teams, Erinnerungen, Klärungen im Prüfzeugnis und im Urteil (proposal.md).

## Decisions

### 1. Eine Markdown-Tabelle

```toml
[klaerungen]
datei = "docs/klaerungen.md"
# beteiligte = ["Muster GmbH", "Auftragnehmer"]   # wahlweise
```

```markdown
| Nr | Art | Punkt | Bezug | Zuständig | Frist | Status | Antwort |
|---|---|---|---|---|---|---|---|
| K-001 | Frage | Ab welcher Temperatur soll der Alarm auslösen? | SAF-0001, LH-017 | Muster GmbH | baseline/1.0 | offen | |
| K-002 | Annahme | Eine Anzeige am Gerät genügt; ein akustisches Signal ist nicht verlangt. | LH-017 | Muster GmbH | 2027-01-15 | geklärt | Bestätigt per Mail vom 10.01.2027 |
| K-003 | Zulieferung | Zeichnung des Typenschilds | REG-0001 | Muster GmbH | 31.01.2027 | offen | |
```

- *Markdown:* Die Punkte sind Sätze. In Markdown liest man sie im Repository und in jedem Editor, und ein Pull
  Request zeigt eine geänderte Antwort als eine geänderte Zeile. Text vor und nach der Tabelle ist erlaubt, etwa
  eine Einleitung. Gelesen wird die erste Tabelle, deren Kopfzeile alle Pflichtspalten enthält.
- *Verworfen:* CSV wie die Liste des Kundendokuments. Sätze mit Semikolon müssten in Anführungszeichen stehen,
  und die Liste wird von Hand gepflegt, nicht aus einem Werkzeug exportiert.
- *Verworfen:* ein TOML-Datensatz je Punkt wie bei den Nachweisen. Bei fünfzig Fragen sind das fünfzig Dateien,
  und niemand sieht die Liste auf einen Blick.
- *Ein senkrechter Strich* im Text steht als `\|`, wie in Markdown üblich. Ein Punkt hat eine Zeile.

### 2. Spalten und Werte

| Spalte | Pflicht | Inhalt |
|---|---|---|
| `Nr` | ja | eindeutig, etwa `K-001`; wird nie wiederverwendet |
| `Art` | ja | `Frage`, `Annahme`, `Widerspruch` oder `Zulieferung` |
| `Punkt` | ja | was zu klären oder zu liefern ist |
| `Bezug` | nein | Kennungen, durch Kommas getrennt (Entscheidung 3); leer heißt allgemein |
| `Zuständig` | ja | wer klärt (Entscheidung 4) |
| `Frist` | nein | Datum, Baseline oder freier Text (Entscheidung 5) |
| `Status` | ja | `offen`, `geklärt` oder `entfällt` |
| `Antwort` | bei `geklärt` und `entfällt` | die Antwort oder der Grund, mit Quelle |

- *Die vier Arten* unterscheiden, was der Zuständige tun soll: antworten, bestätigen, einen Widerspruch auflösen,
  etwas liefern. Die PDF schreibt das als Überschrift der Gruppe aus (Entscheidung 7).
- *Drei Status:* mehr braucht die Auswertung nicht. Ob eine Antwort eine Entscheidung war oder eine Auskunft,
  steht in der Antwort.
- *Nie löschen:* Ein erledigter Punkt bekommt `geklärt` oder `entfällt` mit Antwort. So bleibt jede Nummer
  eindeutig, auch in einer PDF, die schon verschickt ist. Doppelte Nummern meldet `pruefen`; eine gelöschte und
  später neu vergebene Nummer erkennt das Werkzeug nicht, die Konventionen verbieten sie.
- *Weitere Spalten,* etwa eine Quelle, werden übergangen und bleiben dem Projekt überlassen.

### 3. Bezug

Eine Kennung im Bezug ist der Kurzname einer gültigen Anforderung (`SAF-0001`, ohne `req~` und Revision, denn
die Revision ändert sich, die Frage nicht) oder eine Kennung aus der Liste des Kundendokuments (`LH-017`). Alles
andere ist ein Befund mit Datei, Zeile und Bezug. Ohne Abschnitt `[kundendokument]` gelten nur Kurznamen.

- Kommas trennen wie in der Zeile `Kundenkennung:`; eine Kennung mit Komma ist auch hier nicht darstellbar.
- *Verworfen:* freier Text im Bezug („Kap. 9“, „alle“). Dann fiele ein Tippfehler nicht auf. Ein Kapitel ohne
  eigene Kennung gehört in den Text des Punkts; „alle“ ist ein leerer Bezug.

### 4. Zuständig

Freier Text, etwa „Muster GmbH“ oder „Auftragnehmer“. Nennt `[klaerungen]` mit `beteiligte` eine Liste, muss
jeder Zuständige darin stehen, sonst ist es ein Befund. Die Übersicht gruppiert nach dem Text, wie er dasteht,
nach Zusammenfassen von Leerzeichen.

- *Warum eine wahlweise Liste:* „M. Muster“ und „M.Muster“ wären sonst zwei Gruppen, und einer der beiden PDFs
  fehlte ein Punkt. Kleine Projekte brauchen die Liste nicht; wer PDFs verschickt, sollte sie einstellen.
- *Verworfen:* GitHub-Benutzernamen. Der Auftraggeber hat meist keinen.
- *Verworfen:* Pflichtliste. Ein Projekt mit drei Fragen soll ohne Einstellung auskommen.

### 5. Frist

| Wert | Beispiel | Auswertung |
|---|---|---|
| Datum | `2027-01-15` oder `15.01.2027` | überfällig, wenn offen und das Datum vor heute liegt |
| Baseline | `baseline/1.0` | fällig mit der Freigabe dieser Baseline; verstrichen, wenn offen und es einen Freigabedatensatz zu ihr gibt |
| freier Text | „vor Projektstart“ | angezeigt, nicht ausgewertet |
| leer | | keine Frist |

- Ein Wert, der wie ein Datum aussieht, aber keines ist (`2027-02-30`), ist ein Befund: Er sollte ausgewertet
  werden und würde es still nicht.
- Überfällige und verstrichene Punkte nennt `pruefen` als **Hinweis**, ohne zu scheitern. Eine Frage, die der
  Auftraggeber nicht rechtzeitig beantwortet, ist kein Fehler im Repository, und die CI soll davon nicht rot
  werden.
- „Heute“ ist das Datum des Rechners, auf dem der Befehl läuft.

### 6. Prüfung

| Fall | Wirkung in `pruefen` |
|---|---|
| Datei fehlt, keine Tabelle mit allen Pflichtspalten | Befund, scheitert |
| Nummer leer oder doppelt; Art, Status oder Zuständig leer oder unbekannt | Befund mit Zeile, scheitert |
| `geklärt` oder `entfällt` ohne Antwort | Befund mit Zeile, scheitert |
| Bezug unbekannt | Befund mit Zeile und Bezug, scheitert |
| Datum ungültig | Befund mit Zeile, scheitert |
| offener Punkt überfällig oder Frist-Baseline schon freigegeben | Hinweis, besteht |
| kein Abschnitt `[klaerungen]` | nichts |

### 7. Übersicht und PDF

```text
python -m nachweis klaerungen [--wurzel PFAD] [--ausgabe ORDNER] [--zustaendig NAME]
```

- **Konsole:** je Zuständigem eine Gruppe mit der Zahl der offenen Punkte, darin zuerst überfällige und
  verstrichene, dann nach Frist (Datum, dann Baseline, dann freier Text, dann ohne Frist), dann nach Nummer.
- **PDF** `klaerungen.pdf` im Ausgabeordner, mit `--zustaendig` `klaerungen-<name>.pdf` (Name klein, ohne
  Umlaute und Sonderzeichen, Leerzeichen als Bindestrich). Erste Seite wie bei den übrigen Dokumenten: Art des
  Dokuments („Offene Klärungen“), Projekt, Auftraggeber, Auftragnehmer, Stand und Zeitpunkt; Kopf- und Fußzeile,
  Logos und „ENTWURF“ bei nicht committeten Änderungen wie dort.
- **Je Zuständigem** ein Abschnitt, darin je Art eine Tabelle Nr · Punkt · Bezug · Frist. Überschriften sagen,
  was zu tun ist: „Fragen – bitte beantworten“, „Annahmen – bitte bestätigen oder berichtigen“, „Widersprüche –
  bitte auflösen“, „Zulieferungen – bitte liefern“.
- **Bezug mit Titel:** „SAF-0001 Alarm bei Übertemperatur“, „LH-017 Alarm bei Übertemperatur“ – der Empfänger hat
  das Repository nicht und soll nicht nachschlagen müssen.
- **Überfällig** steht als Wort mit dem Symbol für „nicht erfüllt“ in der Spalte Frist, nicht nur als Farbe.
- **Befunde in der Liste:** Der Befehl schreibt keine PDF, nennt die Befunde und endet mit 1. Eine fehlerhafte
  Liste soll nicht verschickt werden. Ohne Abschnitt `[klaerungen]` endet er mit 2 und sagt, wie man ihn
  einrichtet. Ohne offene Punkte entsteht die PDF mit „Keine offenen Punkte“, Rückgabewert 0.
- *Name des Befehls:* `klaerungen`. *Verworfen:* `offen` – das liest sich wie „offene Anforderungen“.

### 8. Freigabedokument

Abschnitt **„Klärungen“** nach dem Abschnitt Kundendokument und vor dem Wortlaut der Anforderungen, damit der
Unterzeichner ihn vor den Anforderungen liest. Vier Teile, jeder nur, wenn er etwas enthält:

| Teil | Inhalt | Anforderung |
|---|---|---|
| Fällig mit dieser Freigabe | offene Punkte außer Annahmen mit der Frist dieser Baseline | `KLA-0008` |
| Mit dieser Freigabe bestätigte Annahmen | alle offenen Annahmen, mit dem Satz „Mit seiner Unterschrift bestätigt der Auftraggeber diese Annahmen.“ | `KLA-0010` |
| Weitere offene Punkte | die übrigen offenen Punkte außer Annahmen | `KLA-0008` |
| Seit baseline/1.0 geklärt (beim ersten Dokument: Geklärt) | geklärte und entfallene Punkte mit Antwort (Entscheidung 12) | `KLA-0011` |

- **Alle offenen Punkte,** nicht nur die mit Bezug auf diese Baseline (entschieden am 17.12.2026): Ein Punkt ohne
  Bezug – eine Zulieferung, eine Frage zum Betrieb, „Wer nimmt ab?“ – betrifft ebenso, was der Auftraggeber
  unterschreibt. Ein Filter würde gerade diese Punkte verstecken.
- Je Punkt Nr, Art, Punkt, Zuständiger, Bezug und Frist; bei geklärten statt Frist die Antwort und bei
  entfallenen das Wort „entfällt“.
- Auf der ersten Seite unter der Zählung der Anforderungen ein Satz: „3 offene Klärungen, davon 1 vor dieser
  Freigabe fällig.“ Ohne offene Punkte: „Keine offenen Klärungen.“ Gibt es offene Annahmen, folgt „2 Annahmen
  gelten mit dieser Freigabe als bestätigt.“
- **Kein Hindernis:** Offene Punkte machen das Dokument nicht zum Entwurf. Der Auftraggeber kann in Kenntnis
  offener Punkte freigeben; das Dokument macht sie sichtbar. `python -m nachweis freigabe` nennt die fälligen
  Punkte zusätzlich in der Ausgabe.
- Ohne Abschnitt `[klaerungen]` fehlt der Abschnitt ganz.

### 9. Skill und KI-Assistenten

- Ablauf 7, Schritt 1: „offene Frage oder Aufgabe → Issue“ wird zu „Klärung mit Dritten → Klärungsliste,
  eigene Aufgabe des Teams → Issue“. Ohne Klärungsliste bleibt es beim Issue, und der Assistent schlägt vor,
  die Liste einzurichten.
- Neuer Ablauf 10 „Klärungen führen“: Punkt anlegen mit nächster freier Nummer, Bezug und Zuständigem;
  `pruefen` aufrufen; Übersicht für einen Zuständigen erzeugen.
- **Grenze:** Ein KI-Assistent legt Punkte an und ändert ihren Text, schreibt eine Antwort aber nur ein, wenn
  ein Mensch sie gegeben hat, mit der Quelle („laut Mail vom …“, „im Gespräch am …“). Eine erfundene Antwort sähe
  aus wie eine Zusage des Auftraggebers. Anders als Nachweis- und Freigabedatensätze darf er die Datei also
  ändern, nur nicht an Stelle eines Menschen antworten.
- **Nach einer Freigabe** darf er die mit ihr bestätigten Annahmen auf `geklärt` setzen, mit der Antwort
  „bestätigt mit der Freigabe von baseline/1.0“: Die Quelle ist der Freigabedatensatz, den ein Mensch angelegt
  hat (Entscheidung 13).

### 10. Ort in 1.x und in 1.11.0

Die Vorlage nennt im auskommentierten Abschnitt `docs/klaerungen.md`, neben den Konventionen. `init` legt die
Datei nicht an: Viele Projekte haben keinen Auftraggeber, dem sie Fragen stellen, und eine leere Liste in jedem
Projekt wäre Lärm. Ab 1.11.0 zieht `python -m nachweis umziehen` die Datei nach `nachweis/`, und die Vorlage nennt
dann `nachweis/klaerungen.md` (Vorschlag `ordner-nachweis`, Entscheidung 6).

### 11. Bericht und Version

`pruefzeugnis.json` bleibt in Formatversion 3: Die Klärungsliste ändert kein Urteil, und eine neue Formatversion
zwänge jedes Programm, das den Bericht liest, zu einer Anpassung ohne Nutzen. Neu sind ein Abschnitt in
`nachweis.toml`, ein Befehl, ein Abschnitt im Freigabedokument und ein Teil im Abnahmeprotokoll, nur wenn ein
Projekt die Liste einrichtet. Das ist eine Nebenversion: 1.8.0.

### 12. Geklärt seit der vorigen Baseline

- **Vergleich:** Maßgeblich ist dieselbe vorige Baseline wie für „Änderungen gegenüber der vorigen Baseline“.
  Das Werkzeug liest zum Tag dieser Baseline deren `nachweis.toml` und darin genannte Klärungsliste, so wie
  `staende.py` heute schon die Spezifikation eines alten Stands liest. Aufgeführt wird jeder Punkt, der jetzt
  `geklärt` oder `entfällt` ist und dort offen war oder fehlte.
- **Erstes Freigabedokument** oder keine Klärungsliste zum Tag der vorigen Baseline: alle geklärten und
  entfallenen Punkte, unter „Geklärt“. Gerade beim ersten Dokument sind das die Antworten aus der Aufnahme des
  Lastenhefts, die sonst in keinem Dokument stünden.
- **Warum überhaupt** (entschieden am 17.12.2026): Der Auftraggeber sieht das Repository nicht. Ohne diesen Teil
  steht seine Antwort in keinem Dokument, das er bekommt. Ändert die Antwort eine Anforderung, steht die Änderung
  zusätzlich unter „Änderungen“; hier steht, warum.
- Ein Punkt, der zum Tag der vorigen Baseline schon geklärt war, erscheint nicht erneut, auch wenn sich seine
  Antwort geändert hat. Eine geänderte Antwort ist ein neuer Punkt.

### 13. Annahmen gelten mit der Freigabe als bestätigt

- (entschieden am 17.12.2026) Die Unterschrift unter dem Freigabedokument ist der Moment, in dem der Auftraggeber
  verbindlich zustimmt. Ohne diese Regel bliebe eine Annahme offen, bis jemand ausdrücklich nachfragt.
- Das Werkzeug ändert den Status nicht selbst; die Datei pflegt ein Mensch oder ein Assistent (Entscheidung 9).
  Damit das nicht vergessen wird, nennt `pruefen` jede Annahme, die zum Tag einer Baseline mit Freigabedatensatz
  offen war und es noch ist, als Hinweis: „K-003: mit der Freigabe von baseline/1.0 bestätigt – Status auf
  geklärt setzen“. Ein Hinweis, kein Befund: Die CI soll davon nicht rot werden.
- Eine Annahme, die der Auftraggeber vor der Unterschrift berichtigt, wird mit seiner Berichtigung als Antwort
  `geklärt` gesetzt oder als neue Frage geführt; sie steht dann nicht mehr unter den bestätigten Annahmen.

### 14. Abnahmeprotokoll

- (entschieden am 17.12.2026) Das Abnahmeprotokoll nennt die offenen Punkte der Klärungsliste in einer eigenen
  Tabelle unter den offenen Punkten, überschrieben „Offene Klärungen (ohne Einfluss auf das Urteil)“, je Punkt
  Nr, Art, Punkt, Zuständiger und Frist.
- **Warum:** Die Abnahme ist die zweite Stelle, an der der Auftraggeber unterschreibt. Kommt vor ihr keine neue
  Baseline, stünde eine offene Zulieferung in keinem Dokument, das er sieht.
- **Ohne Einfluss:** Urteil, Rückgabewert von `abnahme --streng` und `ci`, Entwurfsvermerk und die Dateien am
  Release bleiben, wie sie ohne Klärungsliste wären. Eine offene Frage heißt nicht, dass eine Anforderung
  unerfüllt ist.
- Prüfzeugnis und Bericht bleiben ohne Klärungen (Entscheidung 11).

## Risks / Trade-offs

- **Eine Zeile je Punkt:** Lange Fragen werden in der Tabelle unhandlich. Gegenmittel: Den ausführlichen Text
  schreibt man unter die Tabelle und verweist im Punkt darauf; die PDF zeigt nur den Punkt.
- **Freie Namen:** Ohne Liste der Beteiligten zerteilen Schreibvarianten die Übersicht (Entscheidung 4).
- **Uhr des Rechners:** „überfällig“ hängt vom Datum der Maschine ab. Es ist nur ein Hinweis und ändert kein
  Ergebnis.
- **Nummer nach Löschen wiederverwendet:** wird nicht erkannt (Entscheidung 2).

## Open Questions

Keine.
