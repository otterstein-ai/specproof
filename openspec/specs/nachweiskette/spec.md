# nachweiskette Specification

## Purpose

Die Prüfung `python -m nachweis pruefen` stellt sicher, dass jede Anforderung eine eindeutige
OpenFastTrace-Kennung trägt, dass OpenFastTrace alle Anforderungen tatsächlich einliest und dass
jede Lücke in der Kette Anforderung → Umsetzung → Test den Lauf scheitern lässt.

## Requirements

### Requirement: Jede Anforderung trägt genau eine Kennung
`req~KET-0001~1`

Verbindlichkeit: MUST

Die Prüfung meldet jede Anforderung in den Spezifikationen, die keine oder mehr als eine OpenFastTrace-Kennung trägt.

Needs: impl, utest

#### Scenario: Anforderung ohne Kennung
- **WHEN** ein Requirement-Block keine Kennung in Backticks enthält
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile und Titel der Anforderung

#### Scenario: Anforderung mit zwei Kennungen
- **WHEN** ein Requirement-Block zwei Kennungen enthält
- **THEN** meldet die Prüfung einen Befund, der beide Kennungen nennt

### Requirement: Kennungen sind eindeutig
`req~KET-0002~1`

Verbindlichkeit: MUST

Die Prüfung meldet eine Kennung, die ohne Revision bei mehr als einer Anforderung vorkommt.

Needs: impl, utest

#### Scenario: Doppelt vergebene Kennung
- **WHEN** zwei Anforderungen dieselbe Kennung tragen, auch mit unterschiedlicher Revision
- **THEN** meldet die Prüfung die Kennung mit allen Fundstellen

### Requirement: Jede Anforderung nennt ihre Nachweisarten
`req~KET-0003~1`

Verbindlichkeit: MUST

Die Prüfung meldet jede Anforderung, die keine `Needs:`-Zeile hat.

Needs: impl, utest

#### Scenario: Needs-Zeile fehlt
- **WHEN** ein Requirement-Block keine Zeile `Needs:` enthält
- **THEN** meldet die Prüfung einen Befund

### Requirement: OpenFastTrace in fester Version und mit geprüfter Prüfsumme
`req~KET-0004~1`

Verbindlichkeit: MUST

Das Werkzeug lädt OpenFastTrace in der im Code festgelegten Version und verwirft das Archiv, wenn seine SHA-256-Prüfsumme nicht der festgelegten entspricht.

Needs: impl, utest

#### Scenario: Archiv mit falscher Prüfsumme
- **WHEN** das geladene Archiv eine andere Prüfsumme hat als festgelegt
- **THEN** bricht das Werkzeug ab, ohne das Programm zu entpacken

#### Scenario: Archiv mit richtiger Prüfsumme
- **WHEN** die Prüfsumme stimmt
- **THEN** wird das Programm entpackt und ausführbar abgelegt

### Requirement: OpenFastTrace liest alle Anforderungen
`req~KET-0005~1`

Verbindlichkeit: MUST

Die Prüfung schlägt fehl, wenn OpenFastTrace eine Anforderung aus den Spezifikationen nicht einliest oder eine Kennung einliest, die in keinem Requirement-Block steht.

Needs: impl, utest

#### Scenario: Anforderung still verloren
- **WHEN** eine Kennung in einer Spezifikation steht, OpenFastTrace sie aber nicht meldet
- **THEN** nennt die Prüfung diese Kennung als nicht eingelesen

#### Scenario: Kennung außerhalb eines Requirement-Blocks
- **WHEN** OpenFastTrace aus einer Spezifikation eine Kennung einliest, die zu keiner Anforderung gehört
- **THEN** meldet die Prüfung diese Kennung

### Requirement: Eine Lücke lässt die Prüfung scheitern
`req~KET-0006~3`

Verbindlichkeit: MUST

Die Prüfung schlägt fehl, wenn OpenFastTrace eine Lücke in der Nachweiskette meldet, und bricht ab, wenn OpenFastTrace kein Ergebnis liefert. Ausgenommen ist nur die fehlende Abdeckung einer Anforderung der Stufe `SHOULD`, die begründet nicht umgesetzt ist, und einer Anforderung der Stufe `MAY` ohne Umsetzung; diese Anforderungen nennt die Prüfung in ihrer Ausgabe.

Needs: impl, utest

#### Scenario: Fehlender Nachweis
- **WHEN** OpenFastTrace für eine Anforderung der Stufe `MUST` eine fehlende Abdeckung meldet
- **THEN** endet die Prüfung mit Befunden und zeigt den Bericht von OpenFastTrace

#### Scenario: Kein Ergebnis
- **WHEN** die Ausgabe von OpenFastTrace keine Zusammenfassung enthält
- **THEN** bricht die Prüfung mit einem Werkzeugfehler ab

#### Scenario: Begründete Abweichung
- **WHEN** eine Anforderung der Stufe `SHOULD` `Needs: impl, utest` verlangt, keinen Verweis hat und ein Datensatz mit dem Urteil „nicht umsetzbar“ zu ihrer aktuellen Revision vorliegt
- **THEN** endet die Prüfung ohne Befund und nennt die Anforderung als begründet nicht umgesetzt

#### Scenario: Offene Sollte-Anforderung
- **WHEN** eine Anforderung der Stufe `SHOULD` weder Verweis noch Begründung hat
- **THEN** endet die Prüfung mit einem Befund

#### Scenario: Optionale Anforderung
- **WHEN** eine Anforderung der Stufe `MAY` keinen Verweis hat
- **THEN** endet die Prüfung ohne Befund und nennt die Anforderung als optional

#### Scenario: Anderer Mangel bei optionaler Anforderung
- **WHEN** ein Verweis auf eine ältere Revision einer Anforderung der Stufe `MAY` zeigt
- **THEN** endet die Prüfung mit einem Befund

### Requirement: Verbindlichkeit steht in einer eigenen Zeile
`req~KET-0007~2`

Verbindlichkeit: MUST

Die Prüfung meldet jede Anforderung, die mehr als eine Zeile `Verbindlichkeit:` hat, dort einen anderen Wert als `MUST`, `SHOULD` oder `MAY` nennt oder in ihrer Aussage außerhalb von Backticks eines der Wörter `MUST`, `SHALL`, `SHOULD`, `MAY`, `REQUIRED`, `RECOMMENDED` oder `OPTIONAL` in Großbuchstaben enthält. Eine Anforderung ohne diese Zeile gilt als alte Schreibweise mit der Stufe `MUST`.

Needs: impl, utest

#### Scenario: Unbekannter Wert
- **WHEN** eine Anforderung die Zeile `Verbindlichkeit: COULD` enthält
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile, Titel und den erlaubten Werten `MUST`, `SHOULD` und `MAY`

#### Scenario: Verbot in früherer Schreibweise
- **WHEN** eine Anforderung die Zeile `Verbindlichkeit: MUST NOT` oder `Verbindlichkeit: SHOULD NOT` enthält
- **THEN** endet die Prüfung mit einem Befund, der Datei, Zeile und Titel nennt, `MUST` oder `SHOULD` mit umgekehrter Aussage verlangt und davor warnt, nur das Wort auszutauschen

#### Scenario: Verbot in neuer Schreibweise
- **WHEN** eine Anforderung `Verbindlichkeit: MUST` und die Aussage „Das Gerät überträgt Messdaten an Dritte nur mit Zustimmung des Nutzers.“ hat
- **THEN** meldet die Prüfung zu ihr keinen Befund

#### Scenario: Zwei Zeilen
- **WHEN** eine Anforderung die Zeilen `Verbindlichkeit: MUST` und `Verbindlichkeit: SHOULD` enthält
- **THEN** meldet die Prüfung einen Befund, der beide Werte nennt

#### Scenario: Schlüsselwort zusätzlich in der Aussage
- **WHEN** eine Anforderung mit `Verbindlichkeit: SHOULD` den Satz „Das Gerät MUST den Wert speichern“ enthält
- **THEN** meldet die Prüfung einen Befund, der das Wort nennt

#### Scenario: Schlüsselwort in Backticks
- **WHEN** die Aussage einer Anforderung das Wort `MAY` in Backticks enthält
- **THEN** meldet die Prüfung deswegen keinen Befund

#### Scenario: Alte Schreibweise
- **WHEN** eine Anforderung keine Zeile `Verbindlichkeit:` hat und ihr Satz `SHALL` enthält
- **THEN** meldet die Prüfung keinen Befund, und die Anforderung hat die Stufe `MUST`

### Requirement: Sichtbarkeit steht in einer eigenen Zeile
`req~KET-0008~1`

Verbindlichkeit: MUST

Die Prüfung meldet jede Anforderung, die mehr als eine Zeile `Sichtbarkeit:` hat oder dort einen anderen Wert als `intern` nennt. Eine Anforderung ohne diese Zeile ist für den Kunden bestimmt.

Needs: impl, utest

#### Scenario: Unbekannter Wert
- **WHEN** eine Anforderung die Zeile `Sichtbarkeit: geheim` enthält
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile und dem erlaubten Wert `intern`

#### Scenario: Ohne Zeile
- **WHEN** eine Anforderung keine Zeile `Sichtbarkeit:` hat
- **THEN** meldet die Prüfung keinen Befund, und die Anforderung ist für den Kunden bestimmt

### Requirement: Verweise aus Dateien, die OpenFastTrace nicht liest
`req~KET-0009~1`

Verbindlichkeit: MUST

Die Prüfung liest Verweise unter den Quellen auch aus Dateien mit den Endungen `.s`, `.S`, `.asm`, `.vhd`, `.vhdl`, `.ino`, `.ld`, `.cmake`, `.mk` und `.ps1`, aus Dateien namens `Makefile` und `CMakeLists.txt` sowie aus den Endungen und Dateinamen, die `nachweis.toml` unter `weitere_dateitypen` nennt, und übergibt sie OpenFastTrace mit Pfad und Zeile der Fundstelle im Namen des Belegs.

Needs: impl, utest, itest

#### Scenario: Assembler
- **WHEN** die Datei `firmware/start.s` in Zeile 12 den Verweis `; [impl->req~start~1]` enthält
- **THEN** meldet die Prüfung für die Anforderung `req~start` keine fehlende Umsetzung, und der Bericht von OpenFastTrace nennt `start.s` und die Zeile 12

#### Scenario: Vom Projekt ergänzte Endung
- **WHEN** `nachweis.toml` unter `weitere_dateitypen` die Endung `.vhi` nennt und eine solche Datei einen Verweis enthält
- **THEN** zählt dieser Verweis als Beleg

#### Scenario: Dokumentation bleibt außen vor
- **WHEN** eine Datei `docs/anleitung.md` einen Verweis als Beispiel enthält und `.md` nicht unter `weitere_dateitypen` steht
- **THEN** zählt dieser Verweis nicht als Beleg

### Requirement: Legende der Bereichskürzel
`req~KET-0010~1`

Verbindlichkeit: MUST

Steht in `nachweis.toml` der Abschnitt `[kuerzel]`, ordnet jede seiner Zeilen einem Kürzel aus genau drei Großbuchstaben einen Bereich zu, und die Prüfung meldet jeden Eintrag mit einem anders geformten Kürzel oder ohne Bereich sowie einen Abschnitt ohne Eintrag.

Needs: impl, utest

#### Scenario: Gültige Legende
- **WHEN** der Abschnitt `[kuerzel]` die Zeilen `SEC = "Security"` und `SAF = "Safety"` enthält
- **THEN** meldet die Prüfung zur Legende keinen Befund

#### Scenario: Kürzel anders geformt
- **WHEN** die Legende das Kürzel `SECU` oder `sec` enthält
- **THEN** meldet die Prüfung einen Befund, der das Kürzel und die Form aus drei Großbuchstaben nennt

#### Scenario: Bereich fehlt
- **WHEN** ein Kürzel als Wert einen leeren Text oder keinen Text hat
- **THEN** meldet die Prüfung einen Befund mit dem Kürzel

#### Scenario: Legende ohne Eintrag
- **WHEN** `nachweis.toml` den Abschnitt `[kuerzel]` ohne eine Zeile darunter enthält
- **THEN** meldet die Prüfung einen Befund

### Requirement: Kennungen folgen der Legende
`req~KET-0011~1`

Verbindlichkeit: MUST

Hat `nachweis.toml` eine Legende der Bereichskürzel, meldet die Prüfung jede Anforderung, deren Kurzname nicht aus einem Kürzel der Legende, einem Bindestrich und einer vierstelligen Nummer von `0001` bis `9999` besteht; ohne Legende prüft sie das Format der Kurznamen nicht.

Needs: impl, utest

#### Scenario: Passende Kennung
- **WHEN** die Legende das Kürzel `SEC` enthält und eine Anforderung den Kurznamen `SEC-0001` trägt
- **THEN** meldet die Prüfung zu dieser Kennung keinen Befund

#### Scenario: Kürzel nicht in der Legende
- **WHEN** eine Anforderung den Kurznamen `XYZ-0001` trägt und `XYZ` nicht in der Legende steht
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile, Kennung und den Kürzeln der Legende

#### Scenario: Sprechender Kurzname neben der Legende
- **WHEN** die Legende besteht und eine Anforderung den Kurznamen `alarm` trägt
- **THEN** meldet die Prüfung einen Befund, der das erwartete Format `<KÜRZEL>-<NNNN>` nennt

#### Scenario: Nummer anders geformt
- **WHEN** eine Anforderung den Kurznamen `SEC-1` oder `SEC-0000` trägt
- **THEN** meldet die Prüfung einen Befund

#### Scenario: Ohne Legende
- **WHEN** `nachweis.toml` keinen Abschnitt `[kuerzel]` hat
- **THEN** meldet die Prüfung weder zum Kurznamen `alarm` noch zu `SEC-0001` einen Befund über das Format

### Requirement: Nächste freie Kennung
`req~KET-0012~1`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis kennung <KÜRZEL>` gibt die Kennung mit Revision 1 und der Nummer aus, die um eins über der höchsten Nummer dieses Kürzels in den Spezifikationen und in den Änderungsvorschlägen einschließlich der archivierten liegt, und endet mit 2, wenn es keine Legende gibt oder das Kürzel nicht darin steht.

Needs: impl, utest

#### Scenario: Nummer aus dem Archiv zählt
- **WHEN** `SEC-0001` in den Spezifikationen vorkommt und `SEC-0003` nur in einem archivierten Änderungsvorschlag
- **THEN** gibt der Befehl die Kennung mit dem Kurznamen `SEC-0004` und der Revision 1 aus und endet mit 0

#### Scenario: Erste Kennung eines Kürzels
- **WHEN** die Legende das Kürzel `SAF` enthält und noch kein Kurzname mit diesem Kürzel vorkommt
- **THEN** gibt der Befehl die Kennung mit dem Kurznamen `SAF-0001` und der Revision 1 aus

#### Scenario: Kürzel nicht in der Legende
- **WHEN** das angegebene Kürzel nicht in der Legende steht
- **THEN** endet der Befehl mit 2, und die Meldung nennt die Kürzel der Legende

#### Scenario: Ohne Legende
- **WHEN** `nachweis.toml` keinen Abschnitt `[kuerzel]` hat
- **THEN** endet der Befehl mit 2, und die Meldung nennt den Abschnitt `[kuerzel]`

### Requirement: Frühere Verbotsstufen bleiben lesbar
`req~KET-0013~1`

Verbindlichkeit: MUST

Eine Anforderung mit der früheren Stufe `MUST NOT` oder `SHOULD NOT` erscheint in jedem Dokument und jeder Ausgabe mit dieser Stufe, und vor ihrer Aussage steht „Darf nicht:“ oder „Soll nicht:“; Prüfung, Generator und OpenSpec-Validierung werten sie wie eine Anforderung der Stufe `MUST` oder `SHOULD`.

Needs: impl, utest

#### Scenario: Verbot in der vorigen Baseline
- **WHEN** eine Anforderung in der vorigen Baseline die Stufe `MUST NOT` hatte und jetzt bei gleicher Revision die Stufe `MUST` mit umgekehrter Aussage hat
- **THEN** führt das Freigabedokument sie unter „Text geändert, Revision gleich“, die alte Fassung mit „Darf nicht“ und die neue mit „Muss“ vor der Aussage

#### Scenario: Historie über die Umstellung hinweg
- **WHEN** die Historie einer Anforderung den Wechsel von `MUST NOT` zu `MUST` enthält
- **THEN** nennt der Eintrag „Verbindlichkeit: MUST NOT → MUST“

#### Scenario: Noch nicht umgestellt
- **WHEN** eine Anforderung im geprüften Stand `Verbindlichkeit: MUST NOT` und die Aussage „Das Gerät überträgt Messdaten an Dritte.“ hat
- **THEN** steht im Freigabedokument und im Prüfzeugnis „Darf nicht:“ vor dieser Aussage und „Verbindlichkeit MUST NOT“ in der Merkmalszeile

#### Scenario: Begründung bei früherer Stufe
- **WHEN** eine Anforderung der Stufe `SHOULD NOT` ohne Umsetzungsverweis einen Datensatz mit dem Urteil „nicht umsetzbar“ hat
- **THEN** steht sie als „begründet nicht umgesetzt“ in der Matrix

### Requirement: Bilder, die das Freigabedokument nicht zeigen kann
`req~KET-0014~1`

Verbindlichkeit: MUST

Die Prüfung meldet in jeder gültigen Anforderung ein Bild `![Beschreibung](Pfad)` als Befund, wenn es nicht vor dem ersten Szenario in einer eigenen Zeile steht, keine Beschreibung hat, eine Webadresse nennt oder seine Datei fehlt, außerhalb des Repositorys liegt, von Git ignoriert wird oder kein lesbares PNG oder JPG ist.

Needs: impl, utest

#### Scenario: Datei fehlt
- **WHEN** eine Anforderung `![Startbild](bilder/start.png)` nennt und neben ihrer Spezifikation keine Datei `bilder/start.png` liegt
- **THEN** meldet die Prüfung einen Befund mit Anforderung und Pfad und endet mit Rückgabewert 1

#### Scenario: Webadresse
- **WHEN** eine Anforderung `![Startbild](https://example.org/start.png)` nennt
- **THEN** meldet die Prüfung einen Befund und ruft die Adresse nicht ab

#### Scenario: Anderes Format
- **WHEN** die Datei eine SVG-Zeichnung ist oder nur den Namen `start.png` trägt, ohne ein Bild zu sein
- **THEN** meldet die Prüfung einen Befund, der PNG und JPG als erlaubt nennt

#### Scenario: Von Git ignorierte Datei
- **WHEN** die Bilddatei da ist, `.gitignore` sie aber ausschließt
- **THEN** meldet die Prüfung einen Befund, weil die Baseline das Bild nicht enthielte

#### Scenario: Bild im Szenario oder im Satz
- **WHEN** ein Bild in einem Szenario oder zwischen zwei Wörtern der Aussage steht
- **THEN** meldet die Prüfung einen Befund, der eine eigene Zeile vor dem ersten Szenario verlangt

#### Scenario: Schreibweise als Beispiel
- **WHEN** `![Startbild](bilder/start.png)` in einem Codeblock oder zwischen Backticks steht
- **THEN** meldet die Prüfung dazu keinen Befund

#### Scenario: Vorhandenes Bild
- **WHEN** eine Anforderung ein lesbares PNG mit Beschreibung in einer eigenen Zeile vor dem ersten Szenario nennt
- **THEN** meldet die Prüfung dazu keinen Befund

### Requirement: Kein Verweis fällt still weg
`req~KET-0015~2`

Verbindlichkeit: MUST

Die Prüfung meldet jeden gemeinten Verweis unter den Quellen, der nicht gelesen wird, als Befund mit Datei, Zeile und richtiger Schreibweise. Gemeint ist eine Stelle, an der nach `[` oder `(` eine Nachweisart und nach einem Pfeil der Kurzname einer Anforderung des Projekts steht, und jeder Verweis mit `::` im Namen. Dateien mit den Endungen `.md`, `.txt` und `.rst` bleiben außer Betracht, wenn auch sonst niemand Verweise daraus liest.

Needs: impl, utest

#### Scenario: Rust-Test mit Modul im Verweis
- **WHEN** `src/lib.rs` in Zeile 12 einen `utest`-Verweis mit dem Namen `tests::alarm` auf `SAF-0001` enthält und ein zweiter Test dieselbe Anforderung belegt
- **THEN** endet die Prüfung mit einem Befund, der `src/lib.rs`, die Zeile 12 und `tests.alarm` nennt

#### Scenario: Schreibweise mit Punkten
- **WHEN** derselbe Verweis den Namen `tests.alarm` nennt
- **THEN** gibt es dazu keinen Befund

#### Scenario: Doppelter Doppelpunkt außerhalb des Verweises
- **WHEN** eine Zeile neben einem gültigen Verweis den Code `use super::*;` enthält
- **THEN** gibt es dazu keinen Befund

#### Scenario: Beispiel in der Dokumentation
- **WHEN** eine Datei `src/LIESMICH.md` einen Verweis mit dem Namen `tests::alarm` enthält
- **THEN** gibt es dazu keinen Befund

#### Scenario: Schreibfehler
- **WHEN** ein `utest`-Verweis auf eine Anforderung des Projekts ein Leerzeichen im Namen, keine Revision, `=>` statt `->` oder keine schließende Klammer hat und ein zweiter Test dieselbe Anforderung belegt
- **THEN** endet die Prüfung mit einem Befund, der Datei, Zeile und die richtige Schreibweise mit Nachweisart, Anforderung und gültiger Revision nennt

#### Scenario: Verweis über zwei Zeilen
- **WHEN** ein Verweis am Zeilenende nach dem Pfeil aufhört und die Anforderung in der nächsten Kommentarzeile steht
- **THEN** meldet die Prüfung ihn mit der ersten Zeile

#### Scenario: Ungelesener Dateityp
- **WHEN** ein richtig geschriebener Verweis in `app/alarm.rb` steht und `nachweis.toml` die Endung `.rb` nicht nennt
- **THEN** meldet die Prüfung ihn und nennt die Einstellung `weitere_dateitypen`

#### Scenario: Muster im Kommentar
- **WHEN** ein Kommentar die Schreibweise mit Platzhaltern wie `<testname>` erklärt oder einen Test nur erwähnt, ohne Pfeil auf eine Anforderung des Projekts
- **THEN** gibt es dazu keinen Befund

#### Scenario: Gelesene Textdatei
- **WHEN** ein Verweis mit einem Leerzeichen im Namen in `CMakeLists.txt` steht
- **THEN** meldet die Prüfung ihn

### Requirement: Listen und Umlaute in selbst gelesenen Dateien
`req~KET-0016~1`

Verbindlichkeit: MUST

In Dateien, die OpenFastTrace nicht liest und die Prüfung deshalb selbst liest, darf ein Verweis wie in jeder anderen Datei mehrere Anforderungen nennen, durch Kommas getrennt, und Umlaute im Namen haben.

Needs: impl, utest, itest

#### Scenario: Mehrere Anforderungen in einem Verweis
- **WHEN** eine Assemblerdatei einen `utest`-Verweis mit dem Namen `prüfe_start` auf `start` und `ton` enthält, durch ein Komma getrennt
- **THEN** zählt der Test für beide Anforderungen, und OpenFastTrace meldet kein Duplikat

### Requirement: Fehler und offene Anforderungen getrennt
`req~KET-0017~1`

Verbindlichkeit: MUST

`python -m nachweis pruefen` nennt Fehler und offene Anforderungen in zwei Gruppen mit ihrer Anzahl und fasst beides in der letzten Zeile zusammen. Offen ist eine Anforderung, der eine verlangte Nachweisart oder ein vollständiger Teil fehlt; jeder andere Befund ist ein Fehler. Eine offene Anforderung führt ebenso zum Rückgabewert 1 wie ein Fehler.

Needs: impl, utest, itest

#### Scenario: Nur Umsetzung fehlt
- **WHEN** 64 von 66 Anforderungen keinen Verweis haben und sonst nichts zu beanstanden ist
- **THEN** nennt die Ausgabe 64 offene Anforderungen mit ihren Kennungen und keine Gruppe „Fehler“, die letzte Zeile lautet „Ergebnis: kein Fehler, 64 Anforderungen offen“, und der Rückgabewert ist 1

#### Scenario: Fehler neben offenen Anforderungen
- **WHEN** im selben Projekt ein Verweis auf eine Anforderung zeigt, die es nicht gibt
- **THEN** steht er allein unter „Fehler“, und die letzte Zeile lautet „Ergebnis: 1 Fehler, 64 Anforderungen offen“

#### Scenario: Nur ein Fehler
- **WHEN** jede Anforderung belegt ist und die Klärungsliste einen Befund hat
- **THEN** steht der Befund unter „Fehler“, es gibt keine Gruppe „Offen“, und der Rückgabewert ist 1

#### Scenario: Was fehlt
- **WHEN** `SAF-0001` weder Umsetzung noch Test hat und `SAF-0002` nur der Test fehlt
- **THEN** steht `SAF-0001` unter „ohne impl, utest“ und `SAF-0002` unter „ohne utest“

#### Scenario: Oberanforderung mit offenem Teil
- **WHEN** einer Teilanforderung der Test fehlt
- **THEN** stehen Teil und Oberanforderung unter „Offen“, die Oberanforderung mit Datei, Zeile und offenem Teil

#### Scenario: Ausgenommene Anforderung
- **WHEN** eine Anforderung der Stufe `MAY` keine Umsetzung hat und sonst nichts fehlt
- **THEN** zählt sie nicht als offen, und die Prüfung meldet „Nachweiskette in Ordnung“

### Requirement: Fehlerhafter Verweis mit Fundstelle
`req~KET-0018~1`

Verbindlichkeit: MUST

Die Prüfung meldet als eigenen Fehler mit Datei und Zeile jeden Verweis auf eine Anforderung oder Revision, die nicht gilt, jeden Verweis mit einer Nachweisart, die die Anforderung nicht verlangt, und jeden Namen, der in mehreren Verweisen steht. Meldet OpenFastTrace mehr oder weniger Mängel, als die Prüfung zuordnen kann, ist auch das ein Fehler.

Needs: impl, utest, itest

#### Scenario: Unbekannte Anforderung
- **WHEN** `src/alarm.py` in Zeile 14 auf `FNC-0190` verweist und es diese Anforderung nicht gibt
- **THEN** nennt ein Fehler `src/alarm.py`, die Zeile 14 und `FNC-0190`, auch wenn daneben Anforderungen offen sind

#### Scenario: Andere Revision
- **WHEN** ein Verweis Revision 1 von `SAF-0002` nennt und Revision 2 gilt
- **THEN** nennt ein Fehler Datei, Zeile und die gültige Revision 2

#### Scenario: Nicht verlangte Nachweisart
- **WHEN** ein `itest`-Verweis auf eine Anforderung zeigt, die nur `impl` und `utest` verlangt
- **THEN** nennt ein Fehler Datei, Zeile und die Nachweisart `itest`

#### Scenario: Doppelter Testname
- **WHEN** `tests/test_a.py` und `tests/test_b.py` je einen Verweis mit dem Namen `test_alarm` enthalten
- **THEN** nennt je ein Fehler die eine Stelle und verweist auf die andere

#### Scenario: Verweis aus einer selbst gelesenen Datei
- **WHEN** ein Verweis ins Leere in einer Assemblerdatei steht oder ein Nachweisdatensatz eine nicht verlangte Nachweisart belegt
- **THEN** nennt der Fehler die Assemblerdatei mit Zeile oder den Datensatz, keine temporäre Datei

#### Scenario: Mangel ohne Zuordnung
- **WHEN** OpenFastTrace einen Mangel mehr zählt, als die Prüfung zugeordnet hat
- **THEN** nennt ein Fehler beide Zahlen und verweist auf den Bericht
