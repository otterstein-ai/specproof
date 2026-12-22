# Tasks

Ein PR auf `feat/ordner-nachweis` für #11, Gruppen in dieser Reihenfolge. Gruppe 0 kommt zuerst: Erst nach dem
Archivieren stehen die neuen Kennungen und Revisionen unter `openspec/specs/`, und Tags im Code dürfen auf sie
verweisen. Danach meldet `pruefen` sie als Lücken, bis ihre Gruppe umgesetzt ist; die Prüfung am Ende jeder
Gruppe verlangt keine Lücke mehr an den Kennungen dieser Gruppe.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-ordner-nachweis/tasks.md`; dort
abhaken.

## 0. Vorbereitung

- [ ] 0.1 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive ordner-nachweis --yes` mit `DO_NOT_TRACK=1`
- [ ] 0.2 `python -m nachweis validiere` grün

## 1. Pfade und Grundausstattung

- [ ] 1.1 `pruefung.py`: Schlüssel `konventionen` unter `[projekt]`, Vorgabe `docs/konventionen.md`; Vorgaben von `nachweise`, `freigaben` und `vermerk` bleiben
- [ ] 1.2 Vorlagen `nachweis.toml` und `nachweis-ohne-code.toml`: Pfade unter `nachweis/` nach design.md, Entscheidung 3; Kommentar zum Kundendokument mit `nachweis/kundendokument/`
- [ ] 1.3 `grundausstattung.lege_an`: Pfade aus vorhandener `nachweis.toml`, sonst aus der Vorlage; Konventionen und README dorthin; Hinweise und nächste Schritte mit diesen Pfaden – Tests für `req~EIN-0005~5`, je Szenario einer; bestehende Tests auf Revision 5 ziehen
- [ ] 1.4 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 2. Anweisungen mit den Pfaden

- [ ] 2.1 `agents-abschnitt.md.vorlage`, `skill.md.vorlage`, `openspec-config.yaml.vorlage`: Platzhalter `{{NACHWEISE}}`, `{{FREIGABEN}}`, `{{KONVENTIONEN}}`; `agents_abschnitt()` und `skill()` setzen die Pfade ein – Tests für `req~EIN-0009~2`; bestehende Tests auf Revision 2 ziehen
- [ ] 2.2 `_agents`, `_skills` und `veraltete_anweisungen`: erneuern und hinweisen auch bei abweichendem Text gleicher Version, neuere Version bleibt unangetastet – Tests für `req~EIN-0011~2`; bestehende Tests auf Revision 2 ziehen
- [ ] 2.3 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 3. Umzug

- [ ] 3.1 Neu `umzug.py`: Voraussetzungen prüfen, Plan aufstellen (Quelle, Ziel, Schlüssel) und vollständig prüfen, bevor etwas geändert wird; `git mv`; `nachweis.toml` zeilenweise im Abschnitt umstellen oder Schlüssel ergänzen; `openspec/config.yaml`; Abschnitt und Skill erneuern; verbliebene Erwähnungen über `git grep` ohne `openspec/changes/archive/`
- [ ] 3.2 Befehl `umziehen` mit `--ordner` und `--wurzel` in `__main__.py`; Rückgabewert 0 bei Erfolg und bei nichts zu tun, sonst 1 – Tests für `req~EIN-0018~1`, je Szenario einer, im Git-Repository der Testhilfen, mit Baseline-Tag und Freigabedatensatz
- [ ] 3.3 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 4. Beispielprojekt, Vorlagen und Dokumentation

- [ ] 4.1 Beispielprojekt nach `nachweis/` umziehen (mit `umziehen`, Ergebnis einchecken); Integrationstest und Anleitung im README auf die neuen Pfade
- [ ] 4.2 Skill: Befehl `umziehen` und Einstellung `konventionen`; die Tests, die jeden Befehl und jede Einstellung im Skill verlangen, bleiben grün
- [ ] 4.3 Konventionen (Vorlage und `docs/`): Pfade als Einstellung mit Vorgabe für neue Projekte, Umzug bestehender Projekte
- [ ] 4.4 README: Ordneraufbau eines Projekts, Befehl `umziehen`

## 5. Abschluss

- [ ] 5.1 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün, ohne Lücke
- [ ] 5.2 Version 1.12.0, CHANGELOG mit Hinweis auf `umziehen`
