# Tasks

Ein PR auf `feat/glossar` für #48, Gruppen in dieser Reihenfolge. Erst nach dem Archivieren stehen die neuen Kennungen unter
`openspec/specs/`. Danach meldet `pruefen` sie als Lücken, bis ihre Gruppe umgesetzt ist.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-glossar/tasks.md`; dort abhaken.

## 0. Vorbereitung

- [x] 0.1 Legende in `nachweis.toml` dieses Repositorys um `GLO = "Glossar"` ergänzen
- [x] 0.2 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive glossar --yes` mit `DO_NOT_TRACK=1`; Zweck der neuen Spezifikation `glossar` schreiben
- [x] 0.3 `python -m nachweis validiere` grün

## 1. Gemeinsamer Code

- [x] 1.1 Tabelle lesen, Bezüge prüfen und Datei zum Tag einer Baseline aus `klaerungen.py` in ein gemeinsames Modul; Tests der Klärungsliste unverändert grün, Referenzvorlagen ohne Unterschied
- [x] 1.2 Eigener Commit; `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` laufen, offen sind nur die Kennungen des Glossars

## 2. Glossar lesen und prüfen

- [x] 2.1 Neu `glossar.py`: Abschnitt `[glossar]`, Tabelle, Spalten – Tests für `req~GLO-0001~1`
- [x] 2.2 Befunde mit Datei und Zeile, Aufruf aus `pruefung.py` – Tests für `req~GLO-0002~1`, je Szenario einer; Gegenprobe ohne die Prüfung
- [x] 2.3 `python -m nachweis pruefen` und `python -m nachweis validiere` laufen, offen sind nur die Kennungen der Gruppen 3 und 4

## 3. Freigabedokument

- [x] 3.1 Abschnitt „Begriffe“, Satz auf der ersten Seite und bei der Unterschrift nach design.md, Entscheidung 4 – Tests für `req~GLO-0003~1`
- [x] 3.2 Neue, geänderte und entfallene Begriffe nach Entscheidung 5, Ausgabe von `freigabe` – Tests für `req~GLO-0004~1`, der `itest` mit echtem Git-Repository aus zwei Baselines; Gegenprobe ohne den Vergleich
- [x] 3.3 Kein Dokument bei Befunden – Tests für `req~GLO-0005~1`
- [x] 3.4 `python -m nachweis pruefen` und `python -m nachweis validiere` laufen, offen sind nur die Kennungen der Gruppe 4

## 4. Umzug, Vorlagen, Beispiel und Dokumentation

- [x] 4.1 `umzug.py`: Pfad des Glossars – Tests für `req~GLO-0006~1`
- [x] 4.2 Skill: Ablauf „Begriffe führen“, Einstellung, Befundtabelle – Tests für `req~GLO-0007~1`
- [x] 4.3 `nachweis.toml.vorlage` und `nachweis-ohne-code.toml.vorlage`: Abschnitt als Kommentar; Konventionen (Vorlage und `docs/`): neuer Abschnitt 18
- [x] 4.4 Beispielprojekt: Glossar mit drei Begriffen, Erklärung in der Anleitung, Versuch mit geänderter Bedeutung unter „Ausprobieren“ (`req~EIN-0019~1`)
- [x] 4.5 Vorlagen der Referenztests erneuern und den Unterschied lesen
- [x] 4.6 README, CHANGELOG 1.15.0, Version 1.15.0
- [x] 4.7 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün
