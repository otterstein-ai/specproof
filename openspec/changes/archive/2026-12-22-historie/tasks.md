# Tasks

Ein PR auf `feat/historie` für #18, Gruppen in dieser Reihenfolge. Gruppe 0 kommt zuerst: Erst nach dem
Archivieren stehen die neuen Kennungen unter `openspec/specs/`, und Tags im Code dürfen auf sie verweisen. Danach
meldet `pruefen` sie als Lücken, bis ihre Gruppe umgesetzt ist; die Prüfung am Ende jeder Gruppe verlangt keine
Lücke mehr an den Kennungen dieser Gruppe.

Die Tests bauen mit `hilfen.GitRepo` Repositorys aus mehreren Ständen: direkte Commits, ein Zweig mit Merge-Commit
und Nachricht „Merge pull request #7 from …“, ein Commit mit „(#12)“, verschiedene Autoren und `Co-Authored-By`,
ein archivierter Vorschlag, eine Baseline mit Freigabedatensatz.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-historie/tasks.md`; dort abhaken.

## 0. Vorbereitung

- [x] 0.1 `nachweis.toml` dieses Repositorys: Legende um `HIS = "Historie"`; Abschnitt `[historie]` mit `umstellungen = ["openspec/changes/archive/2026-12-15-kennung-kuerzel/umstellung.csv"]`
- [x] 0.2 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive historie --yes` mit `DO_NOT_TRACK=1`; Zweck der neuen Spezifikation `historie` schreiben
- [x] 0.3 `python -m nachweis validiere` grün

## 1. Stände und Vergleich

- [x] 1.1 Neu `historie.py`: erste Elternkette von `--bis`, Ordner der Spezifikationen aus allen `nachweis.toml` der Kette, ein `git log --first-parent --diff-merges=first-parent --name-status` (umgesetzt mit `--raw`: Es liefert die Objektkennungen für `cat-file` gleich mit) und ein `git cat-file --batch`, Zwischenspeicher je Datei – Tests für `req~HIS-0001~1`, darunter ein Test, der die Git-Aufrufe zählt
- [x] 1.2 Vergleich je Kennung ohne Revision: Arten und Rangfolge nach design.md, Entscheidung 3; geänderte Feldzeilen; Unterschied im Wortlaut wortweise; Leerraum, Datei und Reihenfolge zählen nicht; doppelte Kennung im Stand – Tests für `req~HIS-0002~1`
- [x] 1.3 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 2. Wer, warum, Freigaben, Umstellungen

- [x] 2.1 Datum, Commit, Autoren und Mitautoren ohne Mailadresse, „übernommen von“ bei Merge-Commits, PR-Nummer und Zweig aus der Betreffzeile – Tests für `req~HIS-0003~1`
- [x] 2.2 Archivierte Vorschläge im Stand, Zuordnung über die Deltas, `REMOVED` über den Titel, erster Absatz von `## Why` – Tests für `req~HIS-0004~1`
- [x] 2.3 Baselines mit gültigem Freigabedatensatz als Zeilen der Zeitleiste – Tests für `req~HIS-0005~1`
- [x] 2.4 `[historie] umstellungen` lesen, Historie unter der neuen Kennung fortführen, Abbruch bei fehlerhafter Datei – Tests für `req~HIS-0009~1`
- [x] 2.5 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 3. Befehl, PDF und CSV

- [x] 3.1 Befehl `historie` mit `KENNUNG …`, `--bis`, `--wurzel`, `--ausgabe` in `__main__.py`; Konsole nach design.md, Entscheidung 9; Rückgabewerte 0, 1, 2; flacher Klon über `ablauf.pruefe_klon`; Arbeitsverzeichnis unberührt – Tests für `req~HIS-0006~1`
- [x] 3.2 PDF in `dokumente.py`: erste Seite mit „Interne Unterlage“, Kopfzeile „intern“, Übersicht, Abschnitt je Anforderung älteste zuerst; durchgestrichen und unterstrichen über `satz.py`; Entwurf – Tests für `req~HIS-0007~1`, Text aus der PDF lesen wie in den bestehenden Tests
- [x] 3.3 CSV in `ausgabe.py` mit den Spalten aus design.md, Entscheidung 11 – Tests für `req~HIS-0008~1`
- [x] 3.4 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 4. Vorlagen und Dokumentation

- [x] 4.1 `skill.md.vorlage`: Befehl `historie` mit Zweck („wer hat wann was geändert“), Einstellung `[historie] umstellungen`, Hinweis „intern, nicht an den Auftraggeber“; die Tests zu jedem Befehl und jeder Einstellung bleiben grün
- [x] 4.2 `nachweis.toml.vorlage` und `nachweis-ohne-code.toml.vorlage`: Abschnitt `[historie]` als Kommentar
- [x] 4.3 Konventionen (Vorlage und `docs/`): neuer Abschnitt Historie – Quelle, Arten, Wer und Warum, Freigaben, Umstellungen, intern; in Abschnitt 2 bei „Eine Kennung ändert sich nie“ der Verweis auf `umstellungen`
- [x] 4.4 README: Historie in der Übersicht und in der Liste der Befehle
- [x] 4.5 Probe an diesem Repository: `python -m nachweis historie ABN-0001` reicht über die Umstellung von 1.5.0 bis zum 04.12.2026 zurück (Sichtprüfung, kein Beleg)

## 5. Abschluss

- [x] 5.1 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün, ohne Lücke
- [x] 5.2 Version 1.11.0, CHANGELOG
