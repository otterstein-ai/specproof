# Tasks

Ein PR auf `fix/ungelesene-verweise` für #66. Erst nach dem Archivieren stehen die neuen Revisionen unter `openspec/specs/`. Danach
meldet `pruefen` sie als Lücken, bis sie umgesetzt sind.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-ungelesene-verweise/tasks.md`; dort abhaken.

## 0. Vorbereitung

- [ ] 0.1 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive ungelesene-verweise --yes` mit `DO_NOT_TRACK=1`
- [ ] 0.2 `python -m nachweis validiere` grün

## 1. Prüfung

- [ ] 1.1 `pruefung.py`: Listen und Umlaute in den eigenen Dateitypen – Tests für `req~KET-0016~1`, einer davon mit echtem OpenFastTrace (`itest`)
- [ ] 1.2 `pruefung.py`: gemeinte Verweise suchen und mit dem Bericht von OpenFastTrace abgleichen – Tests für `req~KET-0015~2`, je Szenario einer, dazu jede Schreibweise aus #66 mit echtem OpenFastTrace; sie scheitern vor der Änderung
- [ ] 1.3 Gegenprobe: kein Befund bei Mustern und Erwähnungen, in diesem Repository und im Beispielprojekt; Laufzeit messen und im PR nennen

## 2. Vorlagen, Beispiel und Dokumentation

- [ ] 2.1 Konventionen (Vorlage und `docs/`), Abschnitt 4; Skill, Tabelle der Meldungen
- [ ] 2.2 Beispielprojekt: ein Versuch unter „Ausprobieren“, von einem Test durchgespielt (`req~KET-0015~2`)
- [ ] 2.3 CHANGELOG 1.17.1, Version 1.17.1
- [ ] 2.4 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün
