# Tasks

Ein PR auf `feat/klaerungsliste` für #12, Gruppen in dieser Reihenfolge. Gruppe 0 kommt zuerst: Erst nach dem
Archivieren stehen die neuen Kennungen unter `openspec/specs/`, und Tags im Code dürfen auf sie verweisen. Danach
meldet `pruefen` sie als Lücken, bis ihre Gruppe umgesetzt ist; die Prüfung am Ende jeder Gruppe verlangt keine
Lücke mehr an den Kennungen dieser Gruppe.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-klaerungsliste/tasks.md`; dort
abhaken.

## 0. Vorbereitung

- [x] 0.1 Legende in `nachweis.toml` dieses Repositorys um `KLA = "Klärungsliste"` ergänzen
- [x] 0.2 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive klaerungsliste --yes` mit `DO_NOT_TRACK=1`; Zweck der neuen Spezifikation `klaerungsliste` schreiben
- [x] 0.3 `python -m nachweis validiere` grün

## 1. Liste lesen und prüfen

- [x] 1.1 Neu `klaerungen.py`: Abschnitt `[klaerungen]` (`datei`, `beteiligte`) lesen; erste Tabelle mit allen Pflichtspalten finden, Spalten nach Namen, `\|` im Text – Tests für `req~KLA-0001~1`
- [x] 1.2 Befunde für Datei, Pflichtspalte, Nummer, Art, Status, Punkt, Zuständig und fehlende Antwort mit Datei und Zeile – Tests für `req~KLA-0002~1`
- [x] 1.3 Bezüge gegen Kurznamen der gültigen Anforderungen und die Liste des Kundendokuments – Tests für `req~KLA-0003~1`
- [x] 1.4 Liste der Beteiligten – Tests für `req~KLA-0004~1`
- [x] 1.5 Fristen: Datum in beiden Schreibweisen, Baseline, freier Text; Befund bei ungültigem Datum; Hinweise für überfällige und verstrichene offene Punkte, „heute“ im Test vorgegeben – Tests für `req~KLA-0005~1`
- [x] 1.6 Aufruf aus `pruefung.py`: Befunde und Hinweise in der Ausgabe von `pruefen`
- [x] 1.7 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 2. Übersicht und PDF

- [x] 2.1 Befehl `klaerungen` mit `--wurzel`, `--ausgabe`, `--zustaendig` in `__main__.py`; Gruppen und Reihenfolge nach design.md, Entscheidung 7; Rückgabewerte 0, 1, 2 – Tests für `req~KLA-0006~1`
- [x] 2.2 PDF in `dokumente.py` mit erster Seite, Kopf- und Fußzeile wie die übrigen Dokumente; je Zuständigem und Art eine Tabelle; Bezug mit Titel; „überfällig“ mit Symbol – Tests für `req~KLA-0007~1`, Text aus der PDF lesen wie in den bestehenden Tests
- [x] 2.3 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 3. Freigabedokument

- [x] 3.1 `dokumente.schreibe_freigabe`: Satz auf der ersten Seite, Abschnitt „Klärungen“ nach dem Abschnitt Kundendokument, fällige vorn, auch Punkte ohne Bezug; `generator.py` reicht die Liste durch; `python -m nachweis freigabe` nennt die fälligen Punkte in der Ausgabe – Tests für `req~KLA-0008~1`
- [x] 3.2 Offene Annahmen unter „Mit dieser Freigabe bestätigte Annahmen“ mit Satz und Zahl auf der ersten Seite; Klärungsliste zum Tag einer Baseline lesen (`staende.py`); Hinweis in `pruefen` für Annahmen, die zum Tag einer freigegebenen Baseline offen waren und es noch sind – Tests für `req~KLA-0010~1`
- [x] 3.3 Geklärte und entfallene Punkte mit Antwort: Vergleich mit der Klärungsliste zum Tag der vorigen Baseline, beim ersten Dokument alle – Tests für `req~KLA-0011~1` mit einem Git-Repository aus zwei Baselines
- [x] 3.4 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 3a. Abnahmeprotokoll

- [x] 3a.1 Offene Punkte der Klärungsliste im Abnahmeprotokoll unter „Offene Klärungen (ohne Einfluss auf das Urteil)“; `generator.py` reicht die Liste bei `abnahme` und `ci` durch; Urteil, Rückgabewert und Prüfzeugnis unverändert – Tests für `req~KLA-0012~1`
- [x] 3a.2 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 4. Vorlagen und Dokumentation

- [x] 4.1 `nachweis.toml.vorlage` und `nachweis-ohne-code.toml.vorlage`: Abschnitt `[klaerungen]` mit `datei` und `beteiligte` als Kommentar; die Tests, die jede Einstellung im Skill verlangen, bleiben grün
- [x] 4.2 `skill.md.vorlage`: Ablauf 7 Schritt 1 geteilt, neuer Ablauf 10 „Klärungen führen“ mit dem Nachtragen bestätigter Annahmen nach einer Freigabe, Grenze für Antworten, Befehl `klaerungen`, Einstellungen – Tests für `req~KLA-0009~1`; die Tests zu jedem Befehl und jeder Einstellung bleiben grün
- [x] 4.3 Konventionen (Vorlage und `docs/`): neuer Abschnitt 14 Klärungsliste mit Beispiel, Spalten, Werten, Fristen, Prüfung, Teilen im Freigabedokument und im Abnahmeprotokoll
- [x] 4.4 Beispielprojekt: Klärungsliste mit einer offenen Frage, einer offenen Annahme und einem geklärten Punkt, Abschnitt in `nachweis.toml`
- [x] 4.5 README: Klärungsliste in der Übersicht, Befehl und Einstellungen

## 5. Abschluss

- [x] 5.1 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün, ohne Lücke
- [x] 5.2 Version 1.8.0, CHANGELOG, Mutationsvermerk erneuern (letzter Commit, im PR der Version)
