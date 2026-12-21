# kundendokument Specification

## Purpose

Der Auftraggeber liefert seine Anforderungen in einem eigenen Dokument mit eigenen Kennungen. Dieser Bereich
ordnet jeder Anforderung die Kennungen des Kundendokuments zu, prüft, dass keine davon verloren geht, und zeigt
die Zuordnung in Freigabe und Abnahme, damit der Auftraggeber seine eigenen Nummern wiederfindet.

## Requirements

### Requirement: Kundenkennung je Anforderung
`req~KUN-0001~1`

Verbindlichkeit: MUST

Eine Anforderung nennt in der Feldzeile `Kundenkennung:` eine oder mehrere Kennungen aus dem Kundendokument, getrennt durch Kommas; mehrere solche Zeilen sind erlaubt, die Zeile zählt nicht zur Aussage, und `python -m nachweis pruefen` meldet eine leere Kennung, eine in derselben Anforderung doppelt genannte Kennung und eine Anforderung, die zugleich `Sichtbarkeit: intern` trägt.

Needs: impl, utest

#### Scenario: Eine Kennung
- **WHEN** eine Anforderung die Zeile `Kundenkennung: LH-017` trägt
- **THEN** ist `LH-017` ihre Kundenkennung, und die Aussage enthält die Zeile nicht

#### Scenario: Mehrere Kennungen
- **WHEN** eine Anforderung die Zeilen `Kundenkennung: LH-017, Kap. 4.2.1` und `Kundenkennung: LH-018` trägt
- **THEN** sind ihre Kundenkennungen `LH-017`, `Kap. 4.2.1` und `LH-018` in dieser Reihenfolge

#### Scenario: Leere oder doppelte Kennung
- **WHEN** eine Anforderung die Zeile `Kundenkennung: LH-017, , LH-017` trägt
- **THEN** meldet die Prüfung die leere und die doppelte Kennung mit der Kennung der Anforderung und scheitert

#### Scenario: Interne Anforderung
- **WHEN** eine Anforderung die Zeilen `Kundenkennung: LH-017` und `Sichtbarkeit: intern` trägt
- **THEN** meldet die Prüfung einen Befund, denn eine Anforderung mit Bezug zum Kundendokument gehört in jeden Auszug für den Kunden

#### Scenario: Geänderte Zuordnung
- **WHEN** zwischen zwei Baselines nur die Zeile `Kundenkennung:` einer Anforderung geändert wurde
- **THEN** führt das Freigabedokument die Anforderung unter „Text geändert, Revision gleich“, und die Prüfung verlangt keine höhere Revision

#### Scenario: Projekt ohne Kundenkennungen
- **WHEN** keine Anforderung eine Zeile `Kundenkennung:` trägt und `nachweis.toml` keinen Abschnitt `[kundendokument]` hat
- **THEN** meldet die Prüfung nichts zum Kundendokument, und Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis zeigen keine Angabe dazu

### Requirement: Liste des Kundendokuments
`req~KUN-0002~1`

Verbindlichkeit: MUST

Der Abschnitt `[kundendokument]` in `nachweis.toml` nennt mit `name` die Bezeichnung des Kundendokuments und mit `liste` eine CSV-Datei in UTF-8 mit Semikolon und Kopfzeile, relativ zum Projektordner; je Zeile steht unter `Kennung` eine Kennung, unter `Titel` wahlweise ihr Titel und unter `Entfällt` wahlweise der Grund ihres Wegfalls, und `python -m nachweis pruefen` meldet jeden Fehler der Liste mit Datei und Zeile.

Needs: impl, utest

#### Scenario: Liste lesen
- **WHEN** die Liste die Zeilen `LH-001;Allgemeines;` und `LH-002;Temperaturalarm;` enthält
- **THEN** gehören `LH-001` und `LH-002` mit ihren Titeln in dieser Reihenfolge zum Kundendokument, und keine von beiden entfällt

#### Scenario: Entfällt mit Grund
- **WHEN** die Liste die Zeile `LH-003;Einleitung;Kapitelüberschrift ohne eigene Anforderung` enthält
- **THEN** entfällt `LH-003` mit dem Grund „Kapitelüberschrift ohne eigene Anforderung“

#### Scenario: Aus Excel gespeichert
- **WHEN** die Datei mit einem Byte-Order-Mark beginnt
- **THEN** liest die Prüfung sie wie dieselbe Datei ohne Byte-Order-Mark

#### Scenario: Nur die Spalte Kennung
- **WHEN** die Kopfzeile nur `Kennung` enthält
- **THEN** gilt die Liste mit leerem Titel, und keine Kennung entfällt

#### Scenario: Fehlerhafte Liste
- **WHEN** die Datei fehlt, nicht in UTF-8 vorliegt, keine Spalte `Kennung` hat oder eine Kennung leer ist oder doppelt vorkommt
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile und Grund und scheitert

### Requirement: Abgleich mit dem Kundendokument
`req~KUN-0003~1`

Verbindlichkeit: MUST

Gibt es eine Liste des Kundendokuments, meldet `python -m nachweis pruefen` jede Kundenkennung einer Anforderung, die nicht in der Liste steht oder dort entfällt, als Befund und nennt die Kennungen der Liste, die weder entfallen noch von einer Anforderung aufgegriffen sind, als Hinweis, ohne an ihnen zu scheitern.

Needs: impl, utest

#### Scenario: Kennung fehlt in der Liste
- **WHEN** die Anforderung `SAF-0001` die Zeile `Kundenkennung: LH-071` trägt und die Liste `LH-071` nicht enthält
- **THEN** nennt der Befund `SAF-0001` und `LH-071`, und die Prüfung scheitert

#### Scenario: Entfallene Kennung aufgegriffen
- **WHEN** `LH-003` in der Liste entfällt und eine Anforderung `LH-003` als Kundenkennung nennt
- **THEN** nennt der Befund die Anforderung, `LH-003` und den Grund aus der Liste, und die Prüfung scheitert

#### Scenario: Nicht aufgegriffen
- **WHEN** `LH-002` in der Liste steht, nicht entfällt und von keiner Anforderung genannt wird
- **THEN** nennt die Ausgabe `LH-002` mit Titel als nicht aufgegriffen, und die Prüfung endet erfolgreich

#### Scenario: Ohne Liste
- **WHEN** Anforderungen Zeilen `Kundenkennung:` tragen und `nachweis.toml` keinen Abschnitt `[kundendokument]` hat
- **THEN** prüft die Prüfung nur die Zeilen selbst und gleicht nichts mit einem Kundendokument ab

### Requirement: Nicht aufgegriffene Kennung ist offen
`req~KUN-0004~1`

Verbindlichkeit: MUST

Eine Kennung der Liste, die weder entfällt noch von einer Anforderung aufgegriffen ist, zählt für das Urteil, ob die Anforderungen abgeschlossen sind, wie eine offene Anforderung: Prüfzeugnis und `python -m nachweis sichte` nennen sie unter den offenen Punkten, und `python -m nachweis ci` hängt keine Dokumente an ein Release; ob der Stand abnahmefähig ist, ändert sie nicht.

Needs: impl, utest

#### Scenario: Urteil im Prüfzeugnis
- **WHEN** jede Anforderung erfüllt ist und `LH-002` nicht aufgegriffen ist
- **THEN** sagt das Prüfzeugnis, dass die Anforderungen nicht abgeschlossen sind, und nennt `LH-002` mit Titel als offenen Punkt

#### Scenario: Entfallene Kennung
- **WHEN** jede Anforderung erfüllt ist und die einzige nicht genannte Kennung der Liste mit Grund entfällt
- **THEN** sagt das Prüfzeugnis, dass die Anforderungen abgeschlossen sind

#### Scenario: Abnahmefähigkeit unberührt
- **WHEN** `LH-002` nicht aufgegriffen ist, die Baseline einen gültigen Freigabedatensatz hat und das Arbeitsverzeichnis keine Änderungen enthält
- **THEN** ist der Stand abnahmefähig, und die Anforderungen sind nicht abgeschlossen

### Requirement: Kundenkennung in den Dokumenten
`req~KUN-0005~1`

Verbindlichkeit: MUST

Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis nennen bei jeder Anforderung ihre Kundenkennungen neben der eigenen Kennung.

Needs: impl, utest

#### Scenario: Kennungen neben der eigenen
- **WHEN** die Anforderung `SAF-0001` die Zeile `Kundenkennung: LH-017, LH-018` trägt
- **THEN** nennen Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis bei `SAF-0001` „LH-017, LH-018“

#### Scenario: Anforderung ohne Kundenkennung
- **WHEN** eine andere Anforderung desselben Projekts keine Zeile `Kundenkennung:` trägt
- **THEN** bleibt die Angabe bei ihr leer

### Requirement: Zuordnung im Prüfzeugnis
`req~KUN-0006~1`

Verbindlichkeit: MUST

Gibt es eine Liste des Kundendokuments, enthält das Prüfzeugnis einen Abschnitt mit dem Namen des Kundendokuments und je Kennung der Liste, in deren Reihenfolge, den Titel, die Anforderungen, die sie aufgreifen, und ein Ergebnis: „entfällt“ mit Grund, „nicht aufgegriffen“ oder sonst das ungünstigste Ergebnis ihrer Anforderungen in der Reihenfolge nicht erfüllt, nicht geprüft, begründet nicht umgesetzt, optional, erfüllt.

Needs: impl, utest

#### Scenario: Ungünstigstes Ergebnis
- **WHEN** `LH-017` von `SAF-0001` mit dem Ergebnis erfüllt und von `SAF-0002` mit dem Ergebnis nicht geprüft aufgegriffen wird
- **THEN** nennt die Zeile von `LH-017` beide Anforderungen und das Ergebnis „nicht geprüft“

#### Scenario: Entfallen und nicht aufgegriffen
- **WHEN** `LH-003` mit Grund entfällt und `LH-002` nicht aufgegriffen ist
- **THEN** nennt die Zeile von `LH-003` „entfällt“ mit dem Grund und die von `LH-002` „nicht aufgegriffen“

#### Scenario: Auszug für den Kunden
- **WHEN** das Prüfzeugnis mit `interne = false` erzeugt wird
- **THEN** enthält der Abschnitt dieselben Zeilen wie ohne die Einstellung

#### Scenario: Ohne Liste
- **WHEN** `nachweis.toml` keinen Abschnitt `[kundendokument]` hat
- **THEN** hat das Prüfzeugnis keinen Abschnitt zum Kundendokument

### Requirement: Abdeckung im Freigabedokument
`req~KUN-0007~1`

Verbindlichkeit: MUST

Gibt es eine Liste des Kundendokuments, enthält das Freigabedokument einen Abschnitt mit dem Namen des Kundendokuments und je Kennung der Liste den Titel und die Anforderungen, die sie aufgreifen, und nennt die entfallenen Kennungen mit Grund und die nicht aufgegriffenen jeweils gesondert.

Needs: impl, utest

#### Scenario: Abdeckung
- **WHEN** `LH-017` von `SAF-0001` und `SAF-0002` aufgegriffen wird
- **THEN** nennt der Abschnitt bei `LH-017` den Titel und beide Anforderungen

#### Scenario: Entfallene Kennung
- **WHEN** `LH-003` mit Grund entfällt
- **THEN** nennt das Freigabedokument `LH-003` mit Titel und Grund unter den entfallenen Kennungen

#### Scenario: Nicht aufgegriffen bei der Freigabe
- **WHEN** `LH-002` nicht aufgegriffen ist
- **THEN** nennt das Freigabedokument `LH-002` mit Titel unter den nicht aufgegriffenen Kennungen und wird trotzdem erzeugt

### Requirement: Datei der nicht übernommenen Vorgaben
`req~KUN-0008~1`

Verbindlichkeit: MUST

Der Abschnitt `[kundendokument]` nennt mit `nicht_uebernommen` wahlweise eine CSV-Datei im Format der Liste mit den Spalten `Kennung`, `Vorgabe` und `Grund`, und `python -m nachweis pruefen` meldet mit Datei und Zeile jeden Fehler der Datei, eine leere Vorgabe, einen leeren Grund und eine Kennung, die nicht in der Liste des Kundendokuments steht.

Needs: impl, utest

#### Scenario: Vorgabe mit Kennung
- **WHEN** die Datei die Zeile `LH-017;Akustischer Alarm zusätzlich zur Anzeige;spätere Phase` enthält und `LH-017` in der Liste steht
- **THEN** meldet die Prüfung zu dieser Zeile keinen Befund

#### Scenario: Vorgabe ohne Kennung
- **WHEN** die Datei die Zeile `;Schnittstelle zum Altsystem;nicht Teil des Auftrags` enthält
- **THEN** meldet die Prüfung zu dieser Zeile keinen Befund

#### Scenario: Unbekannte Kennung
- **WHEN** eine Zeile der Datei die Kennung `LH-099` nennt und die Liste des Kundendokuments `LH-099` nicht enthält
- **THEN** meldet die Prüfung einen Befund mit Datei, Zeile und `LH-099` und scheitert

#### Scenario: Grund fehlt
- **WHEN** eine Zeile der Datei eine Vorgabe, aber keinen Grund nennt
- **THEN** meldet die Prüfung einen Befund mit Datei und Zeile und scheitert

#### Scenario: Fehlerhafte Datei
- **WHEN** die Datei fehlt, nicht in UTF-8 vorliegt oder keine Spalte `Vorgabe` oder `Grund` hat
- **THEN** meldet die Prüfung einen Befund mit Datei und Grund und scheitert

#### Scenario: Ohne Liste
- **WHEN** der Abschnitt `[kundendokument]` `nicht_uebernommen` nennt, aber keine `liste`
- **THEN** meldet die Prüfung einen Befund und scheitert

### Requirement: Bewusst nicht übernommen im Freigabedokument
`req~KUN-0009~1`

Verbindlichkeit: MUST

Nennt der Abschnitt `[kundendokument]` eine Datei der nicht übernommenen Vorgaben, führt das Freigabedokument bei jeder Baseline im Abschnitt des Kundendokuments jede ihrer Zeilen mit Kennung, Vorgabe und Grund in der Reihenfolge der Datei unter „Bewusst nicht übernommen“ auf.

Needs: impl, utest

#### Scenario: Aufgeführt
- **WHEN** die Datei die Zeile `LH-017;Akustischer Alarm zusätzlich zur Anzeige;spätere Phase` enthält
- **THEN** nennt das Freigabedokument unter „Bewusst nicht übernommen“ `LH-017`, die Vorgabe und den Grund

#### Scenario: Erste Baseline
- **WHEN** es keine frühere Baseline mit gültigem Freigabedatensatz gibt
- **THEN** enthält das Freigabedokument den Teil „Bewusst nicht übernommen“

#### Scenario: Vorgabe ohne Kennung
- **WHEN** die Datei die Zeile `;Schnittstelle zum Altsystem;nicht Teil des Auftrags` enthält
- **THEN** führt das Freigabedokument die Vorgabe mit leerer Kennung auf

#### Scenario: Leere Datei
- **WHEN** die Datei nur die Kopfzeile enthält
- **THEN** steht im Freigabedokument unter „Bewusst nicht übernommen“ „Keine.“

#### Scenario: Ohne Schlüssel
- **WHEN** der Abschnitt `[kundendokument]` keinen Schlüssel `nicht_uebernommen` hat
- **THEN** fehlt im Freigabedokument der Teil „Bewusst nicht übernommen“
