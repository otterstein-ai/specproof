# Tasks

Ein PR auf `feat/matrix-gliederung`, erscheint mit 1.10.0. Zuerst `main` mit diesem Vorschlag in den Umsetzungszweig
holen. Gruppe 0 kommt zuerst: Erst nach dem Archivieren stehen `MAT-0015` und Revision 8 von `MAT-0006` unter
`openspec/specs/`.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-matrix-gliederung/tasks.md`; dort abhaken.

## 0. Vorbereitung

- [x] 0.1 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive matrix-gliederung --yes` mit `DO_NOT_TRACK=1`
- [x] 0.2 `python -m nachweis validiere` grün

## 1. Umsetzung

- [x] 1.1 `matrix.py`, `generator.py`: Gruppe, Kürzel und Platz je Zeile aus `dokumente.gruppen`
- [x] 1.2 `ausgabe.py`: Zeilen nach Platz, Überschrift je Gruppe mit Zahl der abgeschlossenen Anforderungen, Spalte Bereich nur in der CSV, eigener Bereich unter dem Titel eines Teils in fremder Gruppe
- [x] 1.3 `satz.py`: Zeile hinter der Überschrift teilen, wenn beide zusammen nicht auf eine leere Seite passen (design.md, Entscheidung 3)
- [x] 1.4 Tests für `req~MAT-0015~1`, je Szenario einer; hohe Zeilen in mehreren Höhen um die Grenze einer Seite; Tags und Tests von `req~MAT-0006` auf Revision 8

## 2. Dokumentation und Abschluss

- [x] 2.1 Konventionen (Vorlage und `docs/`) Abschnitt 6, CHANGELOG unter 1.10.0
- [x] 2.2 Matrix des Beispielprojekts ansehen (kein Beleg, im PR beschreiben)
- [x] 2.3 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün, ohne Lücke
