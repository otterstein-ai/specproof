# Tasks

Ein PR auf `feat/vergleich` für #60, Gruppen in dieser Reihenfolge. Beginn erst, wenn das Glossar (1.15.0) auf `main` ist.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-vergleich/tasks.md`; dort abhaken.

## 0. Vorbereitung

- [ ] 0.1 Legende in `nachweis.toml` dieses Repositorys um `VGL = "Vergleich"` ergänzen
- [ ] 0.2 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive vergleich --yes` mit `DO_NOT_TRACK=1`; Zweck der neuen Spezifikation `vergleich` schreiben
- [ ] 0.3 `python -m nachweis validiere` grün

## 1. Vergleichen, ohne Dokument

- [ ] 1.1 `unterschiede.py`: zwei Stärken, Buchstaben, Zahlen, Sätze, Verschobenes – Tests für `req~VGL-0004~1` und `req~VGL-0005~1`; Freigabedokument und Änderungsprotokoll dabei unverändert, Referenzvorlagen ohne Unterschied
- [ ] 1.2 Gegenprobe über viele zufällige Textpaare: Ohne das Grüne ergibt sich der alte Text, ohne das Rote der neue
- [ ] 1.3 `vergleich.py`: Stände auflösen, Arbeitsstand, Zuordnung der Anforderungen, umgestellte Kennungen – Tests für `req~VGL-0001~1`, der `itest` mit echtem Git-Repository
- [ ] 1.4 Offenen Vorschlag anwenden – Tests für `req~VGL-0002~1`; Gegenprobe an den archivierten Vorschlägen dieses Repositorys: Das Ergebnis gleicht dem von `openspec archive`

## 2. Dokument und Befehl

- [ ] 2.1 `satz.py`: hinterlegte Farben, auch über Zeilen- und Seitenumbrüche
- [ ] 2.2 `vergleich.pdf` nach design.md, Entscheidung 3 bis 6 – Tests für `req~VGL-0003~1`, `req~VGL-0006~1` und `req~VGL-0007~1`; Seiten als Bild ansehen, auch in Graustufen
- [ ] 2.3 Befehl und Ausgabe – Tests für `req~VGL-0008~1`
- [ ] 2.4 Laufzeit mit 2000 Anforderungen messen und im PR nennen

## 3. Vorlagen, Beispiel und Dokumentation

- [ ] 3.1 Skill: Befehl und Ablauf „Stände vergleichen“ – Tests für `req~VGL-0009~1`
- [ ] 3.2 Konventionen (Vorlage und `docs/`): neuer Abschnitt 19
- [ ] 3.3 Beispielprojekt: Befehl in der Anleitung, ein Versuch unter „Ausprobieren“ (`req~EIN-0019~1`)
- [ ] 3.4 Referenztest für das neue Dokument und die Ausgabe des Befehls
- [ ] 3.5 README, CHANGELOG 1.16.0, Version 1.16.0
- [ ] 3.6 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün
