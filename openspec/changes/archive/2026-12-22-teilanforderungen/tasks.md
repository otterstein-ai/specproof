# Tasks

Ein PR auf `feat/teilanforderungen` für #15, nach 1.8.0, Gruppen in dieser Reihenfolge. Gruppe 0 kommt zuerst:
Erst nach dem Archivieren stehen die neuen Kennungen unter `openspec/specs/`, und Tags im Code dürfen auf sie
verweisen. Danach meldet `pruefen` die neuen Anforderungen und Revisionen als Lücken, bis ihre Gruppe umgesetzt
ist; die Prüfung am Ende jeder Gruppe verlangt keine Lücke mehr an den Kennungen dieser Gruppe.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-teilanforderungen/tasks.md`; dort
abhaken.

## 0. Vorbereitung

- [x] 0.1 Legende in `nachweis.toml` dieses Repositorys um `TEI = "Teilanforderungen"` ergänzen
- [x] 0.2 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive teilanforderungen --yes` mit `DO_NOT_TRACK=1`; Zweck der neuen Spezifikation `teilanforderungen` schreiben
- [x] 0.3 `python -m nachweis validiere` grün

## 1. Feldzeile und Prüfung

- [x] 1.1 `kennungen.py`: Feldzeile `Teil von:` in `zerlege` (nicht in der Aussage), die Kennung darin in `lies_anforderungen` nicht als eigene Kennung zählen; Eigenschaft für die Oberanforderung – Tests für `req~TEI-0001~1`, das Szenario „Verweis nachgezogen“ über `aenderungen.vergleiche`
- [x] 1.2 Prüfungen über alle Anforderungen: zweite Zeile, Wert ohne Backticks oder nicht genau eine Kennung, unbekannte Oberanforderung, andere `spec.md`, andere Sichtbarkeit, Kreis, Zeile `Covers:`; vier Ebenen ohne Befund – Tests für `req~TEI-0002~1`
- [x] 1.3 Revision im Verweis mit genannter und gültiger Revision – Tests für `req~TEI-0003~1`
- [x] 1.4 Nachweisart `req`: Teile ohne `req`, `req` ohne Teile – Tests für `req~TEI-0004~1`
- [x] 1.5 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 2. Nachweiskette und Ergebnis

- [x] 2.1 `pruefung.trace_quellen`: gibt es eine Zeile `Teil von:`, eine temporäre Kopie der Spezifikationen mit `Covers:` am Anfang dieser Zeilen statt des Ordners; Pfade der Kopie in `vergleiche_eingelesen` und im Bericht von OpenFastTrace auf das Projekt zurückführen – Tests für `req~TEI-0005~1`, darunter ein `itest` mit dem echten OpenFastTrace für Abdeckung, tiefe Abdeckung und alte Revision
- [x] 2.2 `pruefung.ausnahmen`: der transitive Mangel einer Oberanforderung zählt als Ausnahme, wenn er nur von ausgenommenen Teilen kommt
- [x] 2.3 `matrix.py`: Ergebnis der Oberanforderung nach design.md, Entscheidung 4, von unten nach oben; Kundendokument ohne Vererbung – Tests für `req~TEI-0006~1`
- [x] 2.4 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 3. Darstellung, Matrix und Bericht

- [x] 3.1 Gliederungsnummer je Gruppe und Reihenfolge (Teile unmittelbar unter der Oberanforderung, auch aus anderem Bereich) an einer Stelle berechnen; Nachweisart `req` heißt „Teilanforderungen“ (`satz.py`)
- [x] 3.2 Freigabedokument (`dokumente.py`) und Prüfzeugnis (`pdf.py`): Einrückung, Gliederungsnummer, Merkmalszeile „Teile …“ und „Teil von …“, Übersicht mit zusammengefasstem Ergebnis; ohne Teile unverändert – Tests für `req~TEI-0007~1`
- [x] 3.3 `aenderungen.py` und Freigabedokument: geänderte Zerlegung ohne neue Revision unter „Text geändert, Revision gleich“ mit hinzugekommenen und weggefallenen Teilen – Tests für `req~TEI-0008~1`
- [x] 3.4 Matrix (`ausgabe.py`): Spalte „Teil von“ hinten in der CSV, Reihenfolge, Gliederungsnummer und Einrückung in der PDF – Tests für `req~MAT-0006~7`; bestehende Tests auf Revision 7 ziehen
- [x] 3.5 Bericht Formatversion 4 mit `teil_von` (`pruefzeugnis.py`) – Tests für `req~PRZ-0001~5`; `sichte` liest 1 bis 4, prüft das Feld der Version 4, nennt „Teil von …“ unter „Offen“ – Tests für `req~PRZ-0004~5`; bestehende Tests auf Revision 5 ziehen
- [x] 3.6 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 4. Vorlagen und Dokumentation

- [x] 4.1 `skill.md.vorlage`: wann zerlegen, Beispiel mit Oberanforderung (`Needs: req`) und drei Teilen, Ablauf nach einer neuen Revision der Oberanforderung als Vorschlag für einen Menschen – Tests für `req~TEI-0009~1`
- [x] 4.2 Konventionen (`docs/` und Vorlage): Abschnitt 2 Feldzeile `Teil von:`, Abschnitt 3 Revision und Zerlegung, neuer Abschnitt Teilanforderungen mit Empfehlung höchstens drei Ebenen, Feld `teil_von` in der Tabelle des Berichts, Spalte der Matrix
- [ ] 4.3 Beispielprojekt: eine Oberanforderung mit zwei Teilen, belegt; `tests/test_beispiel.py` angepasst
- [x] 4.4 README: Teilanforderungen in der Übersicht

## 5. Abschluss

- [x] 5.1 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün, ohne Lücke
- [x] 5.2 Version 1.9.0, CHANGELOG
