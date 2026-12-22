# Tasks

Ein PR auf `feat/verbote-als-muss` für #23, Gruppen in dieser Reihenfolge. Erst nach dem Archivieren stehen die neuen
Kennungen und Revisionen unter `openspec/specs/`. Danach meldet `pruefen` sie als Lücken, bis ihre Gruppe umgesetzt ist.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-verbote-als-muss/tasks.md`; dort abhaken.

## 0. Vorbereitung

- [ ] 0.1 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive verbote-als-muss --yes` mit `DO_NOT_TRACK=1`
- [ ] 0.2 `python -m nachweis validiere` grün

## 1. Stufen

- [ ] 1.1 `kennungen.py`: `STUFEN` mit drei Werten, neu `FRUEHERE_STUFEN`; `Anforderung.stufe` erkennt beide; Befundtext nach design.md, Entscheidung 4 – Tests für `req~KET-0007~2`, je Szenario einer; bestehende Tests auf Revision 2 ziehen
- [ ] 1.2 Tests für `req~KET-0013~1`, je Szenario einer; Gegenprobe: Ohne `FRUEHERE_STUFEN` in `Anforderung.stufe` schlagen sie an
- [ ] 1.3 Verweise und Tests zu `req~KET-0006~3`, `req~MAT-0010~2`, `req~MAT-0012~2`, `req~ABN-0009~4` und `req~EIN-0008~2` nachziehen; Kommentare und Ausgabetexte in `ablauf.py`, `matrix.py`, `pruefung.py` und `ausgabe.py`
- [ ] 1.4 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke

## 2. Beispielprojekt, Vorlagen und Dokumentation

- [ ] 2.1 Beispielprojekt: `SEC-0001` mit Bedingung („nur …“), `USE-0005` mit Verneinung, beide mit gleicher Revision; Anleitung erklärt beide Formen und ihren Beleg (`req~EIN-0019~1`)
- [ ] 2.2 Konventionen (Vorlage und `docs/`): drei Stufen, neuer Abschnitt zur Schreibweise von Verboten mit Beispielen, Nachweis und Umstellung; Ausnahme bei der Revision; Werte von `stufe` im Bericht
- [ ] 2.3 Skill: drei Stufen, Schreibweise von Verboten, Ablauf zum Umstellen; `openspec-config.yaml.vorlage`
- [ ] 2.4 `openspec/config.yaml`, `AGENTS.md`, README; CHANGELOG 1.13.0 mit „inkompatibel“ und dem Weg zum Umstellen; Version 1.13.0
- [ ] 2.5 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün
