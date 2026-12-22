# pruefzeugnis Specification

## Purpose

Das Prüfzeugnis zeigt Dritten, was ein Release belegt hat: als PDF für Menschen und als Bericht mit Prüfsumme
für Werkzeuge und KI-Assistenten. Es entsteht im selben Lauf wie Nachweismatrix und Abnahmeprotokoll.

## Requirements

### Requirement: Maschinenlesbarer Bericht
`req~PRZ-0001~5`

Verbindlichkeit: MUST

`python -m nachweis abnahme` schreibt im Lauf von Nachweismatrix und Abnahmeprotokoll den Bericht `pruefzeugnis.json` in der Formatversion 4 mit Werkzeugversion, Projektangaben, Stand mit Tags und Vorbehalten, Zusammenfassung und je Anforderung Kennung, Revision, Titel, Bereich, Kundenkennungen, Oberanforderung, Stufe, Sichtbarkeit, Ergebnis und Belegen mit Art, Name, Ergebnis und geprüfter Version sowie dem Kundendokument.

Needs: impl, utest

#### Scenario: Derselbe Stand wie die Matrix
- **WHEN** `python -m nachweis abnahme` läuft
- **THEN** nennen Bericht und Matrix denselben Commit, dieselben Tags und denselben Zeitpunkt, und der Bericht enthält jede Anforderung der Matrix mit demselben Ergebnis und demselben Bereich

#### Scenario: Tag am Commit
- **WHEN** der geprüfte Commit die Tags `v1.0.0` und `baseline/1.0` trägt
- **THEN** nennt der Bericht unter `stand.tags` nur `v1.0.0`, und ohne Tag ist die Liste leer

#### Scenario: Bereich
- **WHEN** die Legende `SEC = "Security"` enthält und eine Anforderung den Kurznamen `SEC-0001` trägt
- **THEN** nennt der Bericht bei ihr den Bereich „Security“, und ohne Legende ist der Bereich jeder Anforderung leer

#### Scenario: Kundendokument
- **WHEN** `nachweis.toml` eine Liste des Kundendokuments nennt und `LH-017` von `SAF-0001` aufgegriffen wird
- **THEN** nennt der Bericht bei `SAF-0001` die Kundenkennung `LH-017` und unter `kundendokument` den Namen und bei `LH-017` Titel, `SAF-0001` und dasselbe Ergebnis wie das Prüfzeugnis

#### Scenario: Ohne Kundendokument
- **WHEN** `nachweis.toml` keinen Abschnitt `[kundendokument]` hat
- **THEN** ist `kundendokument` im Bericht `null`, und die Kundenkennungen jeder Anforderung stehen als Liste, leer, wenn sie keine trägt

#### Scenario: Interne Anforderung
- **WHEN** eine Anforderung die Zeile `Sichtbarkeit: intern` trägt
- **THEN** steht sie im Bericht und ist dort als intern gekennzeichnet

#### Scenario: Stand mit Vorbehalt
- **WHEN** es keine Baseline gibt, die Baseline keinen gültigen Freigabedatensatz hat oder nicht committete Änderungen bestehen
- **THEN** kennzeichnet der Bericht den Stand als Entwurf und nennt die Gründe mit demselben Wortlaut wie das Abnahmeprotokoll

#### Scenario: Teilanforderung
- **WHEN** `FNC-0011` die Zeile `Teil von:` mit der Kennung von `FNC-0010` in Revision 1 trägt
- **THEN** nennt der Bericht bei `FNC-0011` unter `teil_von` diese Kennung mit Revision und bei jeder Anforderung ohne diese Zeile `null`

### Requirement: Format des Berichts beschrieben
`req~PRZ-0002~1`

Verbindlichkeit: MUST

Die Konventionen beschreiben jedes Feld des Berichts mit seiner Bedeutung und das Verfahren der Prüfsumme, und der Bericht enthält genau die dort beschriebenen Felder.

Needs: impl, utest

#### Scenario: Feldliste
- **WHEN** ein Test die Feldnamen aus `docs/konventionen.md` liest und mit den Feldern eines erzeugten Berichts vergleicht
- **THEN** stimmen beide überein, und ein Feld nur im Bericht oder nur in der Beschreibung lässt den Test scheitern

#### Scenario: Konventionen in beiden Fassungen
- **WHEN** die Konventionen im Repository und die Vorlage für `python -m nachweis init` verglichen werden
- **THEN** sind sie byte-gleich

### Requirement: Prüfsumme macht Änderungen erkennbar
`req~PRZ-0003~1`

Verbindlichkeit: MUST

Der Bericht trägt eine SHA-256-Prüfsumme über seinen übrigen Inhalt in kanonischer Form, und der Befehl `python -m nachweis sichte` meldet, ob sie zum Inhalt passt.

Needs: impl, utest

#### Scenario: Unveränderter Bericht
- **WHEN** `python -m nachweis sichte` einen unveränderten Bericht liest
- **THEN** meldet er „Prüfsumme: passt“ und endet mit 0

#### Scenario: Wert von Hand geändert
- **WHEN** in einem Bericht ein Wert geändert ist, etwa das Ergebnis einer Anforderung
- **THEN** meldet `python -m nachweis sichte`, dass die Prüfsumme nicht passt, nennt den Wert im Bericht und den berechneten und endet mit 1

#### Scenario: Nur anders formatiert
- **WHEN** ein Bericht mit anderem Einzug oder anderer Reihenfolge der Felder gespeichert ist
- **THEN** passt die Prüfsumme weiter

### Requirement: Bericht sichten
`req~PRZ-0004~5`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis sichte <datei>` gibt Projekt, Werkzeugversion, Formatversion, Prüfsumme, Stand mit Tags, Abnahmefähigkeit mit Vorbehalten, Zusammenfassung, offene Anforderungen und nicht aufgegriffene Kennungen des Kundendokuments, begründete Abweichungen und Hinweise eines Berichts der Formatversion 1, 2, 3 oder 4 in fester Reihenfolge aus und endet mit 2, wenn die Datei kein Bericht in einer dieser Formatversionen ist.

Needs: impl, utest

#### Scenario: Tag
- **WHEN** ein Bericht unter `stand.tags` den Tag `v1.0.0` nennt
- **THEN** nennt die Zeile Stand ihn in Klammern neben dem Commit, und bei leerer Liste steht dort „kein Tag“

#### Scenario: Offene Anforderung
- **WHEN** ein Bericht eine nicht erfüllte Anforderung enthält
- **THEN** nennt die Ausgabe sie unter „Offen“ mit Kennung, Revision, Titel und Ergebnis

#### Scenario: Nicht aufgegriffene Kennung
- **WHEN** ein Bericht der Formatversion 3 die Kennung `LH-002` des Kundendokuments als nicht aufgegriffen führt
- **THEN** nennt die Ausgabe sie unter „Offen“ mit Kennung, Titel und „nicht aufgegriffen“

#### Scenario: Begründete Abweichung
- **WHEN** ein Bericht eine Anforderung mit dem Ergebnis „begründet nicht umgesetzt“ enthält
- **THEN** nennt die Ausgabe sie unter „Begründete Abweichungen“ mit Begründung, Methode, Prüfer und Datum

#### Scenario: Bericht der Formatversion 1
- **WHEN** der Befehl einen unveränderten Bericht der Formatversion 1 liest, der kein Feld `bereich` und kein Feld `tags` hat
- **THEN** prüft er ihn nach den Feldern der Formatversion 1, meldet „Prüfsumme: passt“, sagt in der Zeile Stand, dass der Bericht keinen Tag enthält, und endet mit 0

#### Scenario: Feld der Formatversion 2 fehlt
- **WHEN** ein Bericht die Formatversion 2 nennt und einer Anforderung das Feld `bereich` oder dem Stand das Feld `tags` fehlt
- **THEN** endet der Befehl mit 2 und nennt das fehlende Feld

#### Scenario: Bericht der Formatversion 2
- **WHEN** der Befehl einen unveränderten Bericht der Formatversion 2 liest, der kein Feld `kundenkennungen` und kein Feld `kundendokument` hat
- **THEN** prüft er ihn nach den Feldern der Formatversion 2, meldet „Prüfsumme: passt“ und endet mit 0

#### Scenario: Feld der Formatversion 3 fehlt
- **WHEN** ein Bericht die Formatversion 3 nennt und einer Anforderung das Feld `kundenkennungen` oder dem Bericht das Feld `kundendokument` fehlt
- **THEN** endet der Befehl mit 2 und nennt das fehlende Feld

#### Scenario: Unbekannte Formatversion
- **WHEN** die Formatversion des Berichts größer ist als die höchste, die das Werkzeug kennt
- **THEN** endet der Befehl mit 2, und die Meldung nennt beide Versionen

#### Scenario: Kein Bericht
- **WHEN** die Datei fehlt, kein JSON enthält oder ein Pflichtfeld fehlt
- **THEN** endet der Befehl mit 2 und nennt Datei und Grund

#### Scenario: Bericht der Formatversion 3
- **WHEN** der Befehl einen unveränderten Bericht der Formatversion 3 liest, der kein Feld `teil_von` hat
- **THEN** prüft er ihn nach den Feldern der Formatversion 3, meldet „Prüfsumme: passt“ und endet mit 0

#### Scenario: Feld der Formatversion 4 fehlt
- **WHEN** ein Bericht die Formatversion 4 nennt und einer Anforderung das Feld `teil_von` fehlt
- **THEN** endet der Befehl mit 2 und nennt das fehlende Feld

#### Scenario: Offene Teilanforderung
- **WHEN** ein Bericht der Formatversion 4 die Teilanforderung `FNC-0012` von `FNC-0010` als nicht erfüllt enthält
- **THEN** nennt die Ausgabe sie unter „Offen“ mit dem Zusatz „Teil von FNC-0010“

### Requirement: Prüfzeugnis als PDF
`req~PRZ-0005~4`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis abnahme` schreibt im selben Lauf die PDF `pruefzeugnis.pdf`: ein Deckblatt mit Projekt, Parteien, Urteil, Soll und Ist, Zählung je Ergebnis, offenen Punkten und der Prüfsumme des Berichts, dann eine Übersicht mit einer Zeile je Anforderung samt Nachweis und Seite, die begründeten Abweichungen und die Einzelheiten je Anforderung; Kopf- und Fußzeile jeder Seite nennen Stand, Dokument-ID und Seite.

Needs: impl, utest

#### Scenario: Urteil in zwei Aussagen
- **WHEN** von sechs Anforderungen eine nicht erfüllt ist und der Stand keinen Vorbehalt hat
- **THEN** nennt das Deckblatt „1 von 6 Anforderungen offen“ und getrennt davon „Abnahmefähiger Stand“

#### Scenario: Entwurf
- **WHEN** der Stand einen Vorbehalt hat
- **THEN** steht auf dem Deckblatt „Entwurf – nicht abnahmefähig“ mit den Gründen und in der Fußzeile jeder Seite der Vermerk „ENTWURF“, und bei einem Stand ohne Vorbehalt steht keiner der beiden Vermerke in der PDF

#### Scenario: Soll und Ist
- **WHEN** der Bericht die Baseline `baseline/1.0`, den Tag `v1.0.0` und einen Commit nennt
- **THEN** nennt das Deckblatt alle drei und die Fußzeile jeder Seite Tag und Commit, und ohne Tag steht beim Ist „ohne Tag“

#### Scenario: Lesbarer Zeitpunkt
- **WHEN** der Bericht den Zeitpunkt `2026-12-15T14:43:10+01:00` nennt
- **THEN** steht auf dem Deckblatt „15.12.2026, 14:43 Uhr“ und die Zeitzone „UTC+1“

#### Scenario: Offenes zuerst
- **WHEN** eine Anforderung offen ist
- **THEN** steht sie auf dem Deckblatt unter den offenen Punkten, und bei mehr als acht offenen nennt das Deckblatt acht und die Zahl der übrigen

#### Scenario: Übersicht nach Bereich
- **WHEN** die Anforderungen Bereiche haben und die Gruppierung nicht abgeschaltet ist
- **THEN** steht die Übersicht vor den Einzelheiten, gruppiert unter Überschriften mit Kürzel und Bereich wie „FNC Funktion“ und der Zahl der abgeschlossenen Anforderungen der Gruppe

#### Scenario: Bereich je Anforderung
- **WHEN** der Bericht bei einer Anforderung den Bereich „Security“ nennt
- **THEN** steht „Security“ in den Einzelheiten dieser Anforderung, und bei leerem Bereich steht dort keine Angabe zum Bereich

#### Scenario: Nachweis und Seite in der Übersicht
- **WHEN** eine Anforderung mit zwei Tests belegt ist und ihre Einzelheiten auf Seite 3 stehen
- **THEN** nennt ihre Zeile in der Übersicht als Nachweis „2 Tests“ und als Seite „3“, und ein Klick auf die Seitenzahl führt zu den Einzelheiten

#### Scenario: Übersicht ohne Einzelheiten
- **WHEN** `einzelheiten = false` gesetzt ist
- **THEN** hat die Übersicht keine Spalte Seite, und über ihr steht „Wortlaut im Freigabedokument der Baseline“

#### Scenario: Belege aus Tests
- **WHEN** eine Anforderung mit automatischen Tests belegt ist
- **THEN** nennen die Einzelheiten je Test nur Name und Ergebnis, und Commit und Datum des Testlaufs stehen einmal über der Übersicht

#### Scenario: Eine Schreibweise der Kennung
- **WHEN** die PDF eine Anforderung nennt
- **THEN** in der Form „SAF-0001 Rev. 1“, und die Form mit `req~` und Tilde kommt in der PDF nicht vor

#### Scenario: Prüfsumme auf dem Deckblatt
- **WHEN** Bericht und PDF im selben Lauf entstehen
- **THEN** enthält das Deckblatt die Prüfsumme des Berichts in einer Zeile, und die Fußzeile jeder Seite nennt ihre ersten zwölf Zeichen nach `sha256:` als Dokument-ID

#### Scenario: Deutsche Zeichen
- **WHEN** eine Anforderung Umlaute, „Anführungszeichen“ oder das Zeichen → enthält
- **THEN** gibt der Text der PDF Umlaute und Anführungszeichen unverändert wieder und → als „->“

#### Scenario: Bericht der Formatversion 1
- **WHEN** die PDF aus einem Bericht der Formatversion 1 entsteht
- **THEN** entsteht sie ohne Fehler und ohne Angaben zum Bereich, und beim Ist steht „Tag nicht im Bericht“

### Requirement: Prüfzeugnis für Menschen lesbar
`req~PRZ-0006~3`

Verbindlichkeit: MUST

Ein Mensch ohne Kenntnis des Werkzeugs erkennt an jedem der vier Dokumente, was es ist und für welchen Stand es gilt, und entnimmt dem Prüfzeugnis, ob die Anforderungen abgeschlossen sind, ob der Stand abnahmefähig ist und warum nicht, was offen ist und was jede Anforderung verlangt und womit sie belegt ist.

Needs: insp

#### Scenario: Sichtung durch einen Menschen
- **WHEN** ein Mensch die vier Dokumente des Beispielprojekts, das Prüfzeugnis dieses Repositorys aus der CI und ein Dokument mit beiden Logos und eigener Kopf- und Fußzeile sichtet
- **THEN** findet er diese Angaben ohne Erklärung, kein Text ist abgeschnitten oder überdeckt, und Umlaute stehen richtig

### Requirement: Ergebnis ohne Farbe erkennbar
`req~PRZ-0007~1`

Verbindlichkeit: MUST

Die PDF zeigt das Ergebnis jeder Anforderung und jedes Belegs als Wort und mit einem Symbol, dessen Form das Ergebnis unterscheidet, sodass es auch in Graustufen gedruckt und ohne Farbsehen lesbar ist.

Needs: impl, utest

#### Scenario: Fünf Ergebnisse, fünf Formen
- **WHEN** Anforderungen mit den Ergebnissen erfüllt, nicht erfüllt, nicht geprüft, begründet nicht umgesetzt und optional dargestellt werden
- **THEN** hat jedes der fünf Ergebnisse eine andere Form, und sein Wort steht daneben

#### Scenario: Unbekanntes Ergebnis
- **WHEN** ein Beleg ein Ergebnis nennt, für das die PDF keine Form kennt
- **THEN** steht sein Wort mit der Form für „nicht erfüllt“

### Requirement: Gestaltung einstellbar
`req~PRZ-0008~2`

Verbindlichkeit: MUST

Ein Projekt legt in `nachweis.toml` für alle Dokumente die Logos von Auftraggeber und Auftragnehmer und je eine eigene Kopf- und Fußzeile fest und für das Prüfzeugnis die Gruppierung der Übersicht nach Bereich und den Teil mit den Einzelheiten; die festen Angaben von Kopf- und Fußzeile bleiben, und keine dieser Einstellungen ändert den Bericht.

Needs: impl, utest

#### Scenario: Ohne Einstellungen
- **WHEN** `nachweis.toml` keine dieser Einstellungen enthält
- **THEN** entstehen die Dokumente ohne Logos und ohne eigene Zeilen, und das Prüfzeugnis hat eine gruppierte Übersicht und Einzelheiten

#### Scenario: Zwei Logos
- **WHEN** `logo_auftraggeber` und `logo_auftragnehmer` im Abschnitt `[projekt]` auf zwei verschiedene Bilder zeigen
- **THEN** zeigt die erste Seite jedes Dokuments beide, das des Auftraggebers links und das des Auftragnehmers rechts, je mit der Rolle darunter, und keine andere Seite zeigt ein Logo

#### Scenario: Dasselbe Logo
- **WHEN** beide Einstellungen auf Bilder mit gleichem Inhalt zeigen, auch unter verschiedenen Pfaden
- **THEN** zeigt die erste Seite das Bild einmal und ohne Rolle

#### Scenario: Gleicher Name
- **WHEN** Auftraggeber und Auftragnehmer denselben Namen haben
- **THEN** nennt die erste Seite jedes Dokuments „Auftraggeber und Auftragnehmer:“ mit diesem Namen

#### Scenario: Eigene Kopf- und Fußzeile
- **WHEN** `kopfzeile` und `fusszeile` im Abschnitt `[projekt]` gesetzt sind
- **THEN** stehen beide auf jeder Seite jedes Dokuments, und Stand, Seitenzahl, beim Prüfzeugnis die Dokument-ID und bei einem Entwurf der Vermerk stehen weiter in Kopf- und Fußzeile

#### Scenario: Ohne Einzelheiten
- **WHEN** `einzelheiten = false` gesetzt ist
- **THEN** fehlt im Prüfzeugnis der Teil „Anforderungen im Einzelnen“, und Deckblatt, Übersicht und begründete Abweichungen bleiben

#### Scenario: Ohne Gruppierung
- **WHEN** `nach_bereich = false` gesetzt ist und die Anforderungen Bereiche haben
- **THEN** steht die Übersicht des Prüfzeugnisses als eine Tabelle ohne Gruppenüberschriften

#### Scenario: Bericht unverändert
- **WHEN** derselbe Stand einmal mit und einmal ohne diese Einstellungen erzeugt wird
- **THEN** haben beide Berichte dieselbe Prüfsumme

### Requirement: Einstellungen der PDF geprüft
`req~PRZ-0009~2`

Verbindlichkeit: MUST

Der Befehl `python -m nachweis pruefen` meldet mit Datei und Zeile eine Logodatei, die fehlt oder kein PNG oder JPG ist, eine eigene Kopf- oder Fußzeile, die kein Text ist, mehr als 100 Zeichen oder einen Zeilenumbruch hat, und einen Schalter des Prüfzeugnisses, der kein Wahrheitswert ist; `abnahme` und `freigabe` setzen die Dokumente dann ohne die fehlerhafte Angabe und nennen den Grund.

Needs: impl, utest

#### Scenario: Logo fehlt
- **WHEN** `logo_auftraggeber` auf eine Datei zeigt, die es nicht gibt
- **THEN** meldet die Prüfung einen Befund mit dem Pfad

#### Scenario: Kein Bild
- **WHEN** ein Logo auf eine Datei zeigt, die weder mit der Kennung von PNG noch mit der von JPG beginnt
- **THEN** meldet die Prüfung einen Befund „ist kein PNG oder JPG“

#### Scenario: Zu lange Zeile
- **WHEN** `fusszeile` 101 Zeichen hat oder einen Zeilenumbruch enthält
- **THEN** meldet die Prüfung einen Befund, und mit 100 Zeichen ohne Umbruch keinen

#### Scenario: Schalter kein Wahrheitswert
- **WHEN** `einzelheiten = "nein"` oder `interne = "nein"` gesetzt ist
- **THEN** meldet die Prüfung einen Befund, der `true` oder `false` verlangt

#### Scenario: Abnahme trotz fehlerhafter Einstellung
- **WHEN** ein Logo fehlt und `python -m nachweis abnahme` läuft
- **THEN** entstehen die Dokumente ohne dieses Logo, und die Ausgabe nennt den Grund

### Requirement: Wortlaut im Prüfzeugnis
`req~PRZ-0010~1`

Verbindlichkeit: MUST

Der Bericht `pruefzeugnis.json` nennt je Anforderung ihre Aussage, die verlangten Nachweisarten und die Szenarien mit ihren Schritten, und die PDF zeigt sie in den Einzelheiten jeder Anforderung vor den Belegen; fehlen diese Angaben im Bericht, steht dort „Wortlaut nicht im Bericht“.

Needs: impl, utest

#### Scenario: Wortlaut in den Einzelheiten
- **WHEN** eine Anforderung mit Aussage, `Needs: impl, utest` und einem Szenario im Bericht steht
- **THEN** zeigen ihre Einzelheiten in der PDF die Aussage, „Umsetzung, automatischer Test“ und das Szenario mit `WHEN` und `THEN`, danach die Belege

#### Scenario: Wortlaut im Bericht
- **WHEN** `python -m nachweis abnahme` läuft
- **THEN** nennt der Bericht bei jeder Anforderung Aussage, Nachweisarten und Szenarien, und die Prüfsumme deckt sie ab

#### Scenario: Bericht der Formatversion 1
- **WHEN** die PDF aus einem Bericht der Formatversion 1 entsteht
- **THEN** steht in den Einzelheiten jeder Anforderung „Wortlaut nicht im Bericht“

#### Scenario: Ohne Einzelheiten
- **WHEN** `einzelheiten = false` gesetzt ist
- **THEN** enthält die PDF keinen Wortlaut, und der Bericht enthält ihn weiterhin

### Requirement: Auszug ohne interne Anforderungen
`req~PRZ-0011~1`

Verbindlichkeit: MUST

Mit `interne = false` im Abschnitt `[pruefzeugnis]` lassen Bericht und PDF des Prüfzeugnisses jede Anforderung mit `Sichtbarkeit: intern` weg, zählen nur die übrigen und vermerken „Auszug ohne interne Anforderungen“ ohne deren Anzahl; Freigabedokument, Abnahmeprotokoll und Nachweismatrix bleiben vollständig.

Needs: impl, utest

#### Scenario: Auszug für den Kunden
- **WHEN** von fünf Anforderungen eine die Zeile `Sichtbarkeit: intern` trägt und `interne = false` gesetzt ist
- **THEN** nennen Bericht und PDF vier Anforderungen, die Zusammenfassung zählt vier, und das Deckblatt trägt den Vermerk ohne Anzahl

#### Scenario: Ohne Einstellung
- **WHEN** `interne` fehlt oder `true` ist
- **THEN** enthalten Bericht und PDF alle fünf Anforderungen, die interne gekennzeichnet, und keinen Vermerk

#### Scenario: Übrige Dokumente vollständig
- **WHEN** `interne = false` gesetzt ist
- **THEN** enthalten Freigabedokument, Abnahmeprotokoll und Nachweismatrix alle fünf Anforderungen

#### Scenario: Auszug im Bericht erkennbar
- **WHEN** ein Bericht als Auszug entstanden ist
- **THEN** kennzeichnet er sich selbst als Auszug, und `python -m nachweis sichte` nennt „Auszug ohne interne Anforderungen“
