# Tasks

Ein PR auf `feat/aenderungsgrund` für #19, nach 1.9.0, Gruppen in dieser Reihenfolge. Gruppe 0 kommt zuerst: Erst nach
dem Archivieren stehen die neuen Kennungen und Revisionen unter `openspec/specs/`, und Tags im Code dürfen auf sie
verweisen. Danach meldet `pruefen` sie als Lücken, bis ihre Gruppe umgesetzt ist; die Prüfung am Ende jeder Gruppe
verlangt keine Lücke mehr an den Kennungen dieser Gruppe.

Wird der Vorschlag vor der Umsetzung gemergt, zuerst `main` in den Umsetzungszweig mergen, bevor dessen PR gemergt wird.
Sonst liegt der Vorschlag danach doppelt auf `main` (#25).

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-aenderungsgrund/tasks.md`; dort abhaken.

## 0. Vorbereitung

- [x] 0.1 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive aenderungsgrund --yes` mit `DO_NOT_TRACK=1`
- [x] 0.2 `python -m nachweis validiere` grün

## 1. Feldzeile und Vergleich

- [x] 1.1 `kennungen.py`: Feld `Änderungsgrund:` bis zur nächsten Leerzeile oder Feldzeile lesen, mehrere Felder, nicht Teil der Aussage, Kennungen darin nicht als eigene zählen; Befunde für ein leeres Feld und für eine fehlende Aussage neben dem Grund – Tests für `req~ABN-0014~1` und `req~ABN-0020~1`, je Szenario einer
- [x] 1.2 `aenderungen.py`: Änderungsgrund aus dem Vergleich des Inhalts nehmen – Tests für `req~ABN-0004~3`; bestehende Tests und Tags auf Revision 3 ziehen
- [x] 1.3 `aenderungen.py`: je Eintrag beide Fassungen, die seit der vorigen Baseline neuen Gründe und die Angabe, ob sich nur `Kundenkennung:` oder `Teil von:` geändert hat
- [x] 1.4 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 2. Freigabedokument

- [x] 2.1 Wortweiser Vergleich je Feld nach design.md, Entscheidung 6, als eigener Baustein ohne Bezug zur PDF, damit die Historie (1.11.0) ihn mitbenutzt; Szenarien über den Namen; ganzes Feld bei weniger als der Hälfte gleicher Wörter
- [x] 2.2 `satz.wortlaut` nimmt markierten Text an: durchgestrichen und unterstrichen in Titel, Wort der Verbindlichkeit, Aussage, Nachweisarten und Szenarien – Tests für `req~ABN-0017~1`, je Szenario einer
- [x] 2.3 `dokumente._aenderungen`: Tabelle je Gruppe bleibt, darunter je Anforderung Kopfzeile, Grund, „Bisher“ und „Neu“; „Entfallen“ mit der letzten Fassung; geänderte Zuordnung als Zeile mit altem und neuem Wert – Tests für `req~ABN-0015~1` und `req~ABN-0016~1`, Text aus der PDF lesen wie in den bestehenden Tests; ein Integrationstest mit `hilfen.GitRepo` über zwei Baselines, darunter der Grund einer früheren Änderung
- [x] 2.4 Sichtprüfung einer erzeugten PDF in Farbe und in Graustufen (kein Beleg, im PR beschreiben)
- [x] 2.5 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 3. Hinweis der Prüfung

- [x] 3.1 `pruefung.py`: Vergleich mit der jüngsten Baseline mit gültigem Freigabedatensatz, ein Hinweis mit höchstens zehn Kennungen und der Zahl der übrigen; ohne Baseline kein Hinweis; nicht lesbarer Stand als Hinweis – Tests für `req~ABN-0018~1`, auch für den unveränderten Rückgabewert
- [x] 3.2 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 4. Vorlagen und Dokumentation

- [x] 4.1 `skill.md.vorlage`: Feldzeile im Beispiel, Ablauf zum Ändern, Regel „keinen Grund erfinden“ – Tests für `req~ABN-0019~1`
- [x] 4.2 Konventionen (Vorlage und `docs/`): Abschnitt 2 Feldzeile mit Beispiel und Leerzeile, Abschnitt 3 „erhöht die Revision nicht“ und „alte Gründe zählen nicht“, Abschnitt 7 Aufbau des Freigabedokuments
- [x] 4.3 README: beide Fassungen und Änderungsgrund beim Freigabedokument; Beispielprojekt: in der Tabelle zum Ausprobieren eine Zeile, die nach `baseline/1.0` die Grenze mit Änderungsgrund ändert und das Freigabedokument für `baseline/1.1` erzeugt
- [x] 4.4 `pytest` und `python -m nachweis validiere` grün; `python -m nachweis pruefen` meldet keine Lücke an den Kennungen dieser Gruppe

## 5. Abschluss

- [x] 5.1 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün, ohne Lücke
- [x] 5.2 Version 1.10.0, CHANGELOG
