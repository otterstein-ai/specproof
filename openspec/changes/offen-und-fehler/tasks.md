# Tasks

Ein PR auf `feat/offen-und-fehler` für #75. Erst nach dem Archivieren stehen `KET-0017`, `KET-0018` und `EIN-0020` unter `openspec/specs/`.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-offen-und-fehler/tasks.md`; dort abhaken.

- [ ] 1. Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive offen-und-fehler --yes` mit `DO_NOT_TRACK=1`; `python -m nachweis validiere` grün
- [ ] 2. `oft.py`: Ziele der Verweise aus dem aspec-Bericht lesen; `pruefung.py`: fehlerhafte Verweise mit Fundstelle, Herkunft der Zeilen in der temporären Datei, Gegenprobe – Tests für `req~KET-0018~1`, je Szenario einer, jeder scheitert vor der Änderung
- [ ] 3. `pruefung.py` und `__main__.py`: Ausgabe in zwei Gruppen mit Ergebniszeile – Tests für `req~KET-0017~1`, darunter das Projekt aus dem Ticket mit und ohne Fehler durch das echte OpenFastTrace
- [ ] 4. Referenzausgaben unter `tests/referenz/` erneuern; der Unterschied zeigt nur die neue Gliederung
- [ ] 5. Skill (neuer Ablauf 17, Verweise darauf in den Abläufen 2, 5 und 7, Tabelle der Meldungen in Ablauf 3), Konventionen (Vorlage und `docs/`), OpenSpec-Regeln (Vorlage, dieses Repository, Beispiel) – Tests für `req~EIN-0020~1`
- [ ] 6. Beispielprojekt: beide Gruppen in der Anleitung unter „Ausprobieren“, jeder Versuch vorher ausgeführt
- [ ] 7. Absichtliche Fehler in Kopien des Codes einbauen, etwa eine Gegenprobe, die nie anschlägt; die Tests bemerken jeden
- [ ] 8. README, CHANGELOG 1.18.0, Version 1.18.0
- [ ] 9. `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün
