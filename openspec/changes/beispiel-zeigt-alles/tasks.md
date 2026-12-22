# Tasks

Ein PR auf `feat/beispiel-zeigt-alles`, nach dem Merge von 1.9.0 und vor 1.10.0. Zuerst `main` in den Umsetzungszweig
mergen, wenn der Vorschlag vorher gemergt wurde. Gruppe 0 kommt zuerst: Erst nach dem Archivieren steht `EIN-0019` unter
`openspec/specs/`.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-beispiel-zeigt-alles/tasks.md`; dort
abhaken.

## 0. Vorbereitung

- [ ] 0.1 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive beispiel-zeigt-alles --yes` mit `DO_NOT_TRACK=1`
- [ ] 0.2 `python -m nachweis validiere` grün

## 1. Beispielprojekt

- [ ] 1.1 Spezifikation: sieben Anforderungen nach design.md, Entscheidung 1; Zweck des Beispiels angepasst
- [ ] 1.2 Code und Tests: Statusleuchte, Messzyklus, Versand nur an gekoppelte Geräte, mit Verweisen für `impl`, `utest`, `itest` und `negtest`
- [ ] 1.3 Nachweise: Messung vor dem Abgleich, Demonstration, Analyse, Inspektion; Klärungsliste mit Widerspruch und Zulieferung
- [ ] 1.4 `nachweis.toml`: jede Einstellung, die ohne Wirkung mit leerem Wert und Kommentar
- [ ] 1.5 Anleitung: Tabelle mit Spalte „zeigt“, Tabelle „Befehle“, Versuche für `interne = false` und einen offenen Teil der Statusleuchte, Zahlen im Ablauf

## 2. Tests

- [ ] 2.1 `tests/test_beispiel.py`: keine feste Anzahl, erwartete Zusammenfassung aus der Spezifikation; Verweise auf `req~EIN-0007~7`, je Szenario ein Test
- [ ] 2.2 Test für `req~EIN-0019~1` nach design.md, Entscheidung 3, je Szenario einer, mit Gegenprobe je Quelle; Hilfsfunktionen für Befehle und Einstellungen mit `test_grundausstattung.py` teilen
- [ ] 2.3 Laufzeit von `test_beispiel.py` vorher und nachher vergleichen und im PR nennen

## 3. Abschluss

- [ ] 3.1 README (Absatz zum Beispielprojekt), CHANGELOG unter 1.10.0; Aufgabe 4.3 in `openspec/changes/archive/2026-12-22-teilanforderungen/tasks.md` abhaken
- [ ] 3.2 Dokumente des Beispiels ansehen: Teile eingerückt, Verlauf, Kopf- und Fußzeile (kein Beleg, im PR beschreiben)
- [ ] 3.3 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün, ohne Lücke
