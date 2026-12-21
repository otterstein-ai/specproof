# Tasks

Ein PR auf `feat/freigabedokument-lesbar` für #10, Gruppen in dieser Reihenfolge. Gruppe 0 kommt zuerst: Erst
nach dem Archivieren stehen die neuen Kennungen und Revisionen unter `openspec/specs/`, und Tags im Code dürfen
auf sie verweisen. Danach meldet `pruefen` sie als Lücken, bis ihre Gruppe umgesetzt ist; die Prüfung am Ende
jeder Gruppe verlangt keine Lücke mehr an den Kennungen dieser Gruppe.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-freigabedokument-lesbar/tasks.md`;
dort abhaken.

## 0. Vorbereitung

- [x] 0.1 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive freigabedokument-lesbar --yes` mit `DO_NOT_TRACK=1`
- [x] 0.2 `python -m nachweis validiere` grün

## 1. Verbindlichkeit in Worten

- [x] 1.1 `satz.wortlaut`: Verbindlichkeit als Parameter, fettes Wort nach design.md, Entscheidung 1, am Anfang des ersten Absatzes oder als eigene Zeile vor einer Aufzählung; ohne Aussage kein Wort
- [x] 1.2 Freigabedokument (`dokumente._anforderung`) und Prüfzeugnis (`pdf._einzelheiten`) geben die Verbindlichkeit mit; Merkmalszeile „Verbindlichkeit MUST“; Spaltenkopf „Verbindlichkeit“ in der Übersicht des Prüfzeugnisses, getrennt wie in der Matrix – Tests für `req~ABN-0009~3`, je Szenario einer, Text aus der PDF lesen wie in den bestehenden Tests; bestehende Tests auf Revision 3 ziehen
- [x] 1.3 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 2. Szenarien zusammenhalten

- [x] 2.1 `satz.wortlaut`: jedes Szenario mit dem Abstand davor in `KeepTogether` – Tests für `req~ABN-0013~1`: ein Freigabedokument, in dem ein Szenario ohne Schutz über den Umbruch liefe (Länge der Aussage davor im Test so wählen), nennt Name, `WHEN` und `THEN` auf derselben Seite; ein Szenario über mehr als eine Seite erscheint vollständig
- [x] 2.2 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 3. Bewusst nicht übernommen

- [x] 3.1 `kundendokument.py`: Schlüssel `nicht_uebernommen` lesen, CSV mit demselben Leser wie die Liste (Spalten nach Namen, BOM, Semikolon); Befunde für fehlende Datei, fehlende Spalte, leere Vorgabe, leeren Grund, Kennung nicht in der Liste, Schlüssel ohne `liste` – Tests für `req~KUN-0008~1`
- [x] 3.2 Aufruf aus `pruefung.py`, Befunde mit Datei und Zeile
- [x] 3.3 `dokumente._abdeckung`: Teil „Bewusst nicht übernommen“ nach „Nicht aufgegriffen“ mit Satz und Tabelle Kennung · Vorgabe · Grund; „Keine.“ bei leerer Datei; ohne Schlüssel kein Teil – Tests für `req~KUN-0009~1`, auch für die erste Baseline
- [x] 3.4 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 4. Vorlagen und Dokumentation

- [x] 4.1 `nachweis.toml.vorlage` und `nachweis-ohne-code.toml.vorlage`: `nicht_uebernommen` als Kommentar im Abschnitt `[kundendokument]`; `skill.md.vorlage`: die Einstellung; die Tests, die jede Einstellung im Skill verlangen, bleiben grün
- [x] 4.2 Konventionen (Vorlage und `docs/`): Abschnitt 2, wie Freigabedokument und Prüfzeugnis die Verbindlichkeit zeigen; Abschnitt 13, Datei „Bewusst nicht übernommen“ mit Beispiel und Befunden
- [x] 4.3 Beispielprojekt: Datei mit einer Zeile zu einer Kennung der Liste
- [x] 4.4 README: „Bewusst nicht übernommen“ unter den Einstellungen des Kundendokuments

## 5. Abschluss

- [x] 5.1 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün, ohne Lücke
- [x] 5.2 Version 1.7.0, CHANGELOG, Mutationsvermerk erneuern (letzter Commit, im PR der Version)
