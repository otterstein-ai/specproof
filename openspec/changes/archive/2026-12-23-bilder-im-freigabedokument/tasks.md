# Tasks

Ein PR auf `feat/bilder` für #52, Gruppen in dieser Reihenfolge; #53 als eigener Commit im selben PR. Erst nach dem
Archivieren stehen die neuen Kennungen und Revisionen unter `openspec/specs/`. Danach meldet `pruefen` sie als Lücken, bis
ihre Gruppe umgesetzt ist.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-bilder-im-freigabedokument/tasks.md`; dort
abhaken.

## 0. Vorbereitung

- [ ] 0.1 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive bilder-im-freigabedokument --yes` mit `DO_NOT_TRACK=1`
- [ ] 0.2 `python -m nachweis validiere` grün

## 1. Bilder lesen und prüfen

- [ ] 1.1 `kennungen.py`: Bilder einer Anforderung mit Beschreibung, Pfad und Stelle; Codeblöcke und Backticks ausgenommen
- [ ] 1.2 Befunde für `req~KET-0014~1`, je Szenario ein Test; Gegenprobe ohne die Prüfung
- [ ] 1.3 `python -m nachweis pruefen` und `python -m nachweis validiere` laufen, offen sind nur die Kennungen der Gruppen 2 und 3

## 2. Freigabedokument und Prüfzeugnis

- [ ] 2.1 Satz auf der ersten Seite nach design.md, Entscheidung 1 – Tests für `req~ABN-0021~1`
- [ ] 2.2 `satz.py`, `dokumente.py`, `pdf.py`: Bild mit Beschreibung setzen, Größe nach Entscheidung 5, Prüfzeugnis nach Entscheidung 6 – Tests für `req~ABN-0022~1`
- [ ] 2.3 `python -m nachweis pruefen` und `python -m nachweis validiere` laufen, offen sind nur die Kennungen der Gruppe 3

## 3. Vergleich mit der vorigen Baseline

- [ ] 3.1 `staende.py`, `stand.py`: Objektkennungen und Inhalt der Bilder eines früheren Stands
- [ ] 3.2 `aenderungen.py`: geändertes Bild ist eine Änderung – Tests für `req~ABN-0004~4` mit echtem Git-Repository
- [ ] 3.3 `fassungen.py`, `dokumente.py`: altes und neues Bild, Vermerk „Bild geändert“, nicht lesbares altes Bild – Tests für `req~ABN-0023~1`
- [ ] 3.4 `python -m nachweis pruefen` und `python -m nachweis validiere` laufen grün

## 4. Beispielprojekt, Vorlagen und Dokumentation

- [ ] 4.1 Beispielprojekt: eine Anforderung mit Bild; Anleitung erklärt es (`req~EIN-0019~1`)
- [ ] 4.2 Konventionen (Vorlage und `docs/`) und Skill: Bild einfügen, ersetzen, beim Archivieren mitnehmen; Einleitung gilt nicht als Anforderung
- [ ] 4.3 Vorlagen der Referenztests erneuern und den Unterschied lesen
- [ ] 4.4 README, CHANGELOG 1.14.0 mit den Hinweisen auf den neuen Satz und den neuen Befund; Version 1.14.0
- [ ] 4.5 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün
