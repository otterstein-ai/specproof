# Tasks

Ein PR auf `feat/rust-tests` für #49, Gruppen in dieser Reihenfolge. Erst nach dem Archivieren stehen die neuen Kennungen und
Revisionen unter `openspec/specs/`. Danach meldet `pruefen` sie als Lücken, bis ihre Gruppe umgesetzt ist.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-rust-tests/tasks.md`; dort abhaken.

## 0. Vorbereitung

- [ ] 0.1 Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive rust-tests --yes` mit `DO_NOT_TRACK=1`
- [ ] 0.2 Testdaten: JUnit-Datei aus einem echten Lauf von cargo-nextest mit rstest, gekürzt, mit den Fällen aus design.md und den Fassungen beider Werkzeuge im Kommentar
- [ ] 0.3 `python -m nachweis validiere` grün

## 1. Zuordnung

- [ ] 1.1 `junit.py`: Weg aus Gruppe, Modulen und Name, Suche nach design.md, Entscheidung 2 – Tests für `req~MAT-0016~1`, je Szenario einer, die vor der Änderung scheitern
- [ ] 1.2 `junit.py`: Varianten von rstest und fehlende Nummern – Tests für `req~MAT-0017~1`; bestehende Verweise auf `req~MAT-0008~2` ziehen, dazu ein Test für Programm und Bibliothek
- [ ] 1.3 `junit.py`: Datum vom Testfall – Tests für `req~MAT-0018~1`
- [ ] 1.4 Durchgefallener Rust-Test in einem Modul macht die Anforderung in der Matrix „nicht erfüllt“ – Test für `req~MAT-0016~1`
- [ ] 1.5 Bestehende Tests zu pytest, GoogleTest und Mutationswerkzeugen bis auf die Revision im Verweis unverändert grün

## 2. Befund

- [ ] 2.1 `pruefung.py`: Verweis mit `::` melden, Text nach design.md, Entscheidung 5 – Tests für `req~KET-0015~1`, je Szenario einer; Gegenprobe an diesem Repository und am Beispiel ohne Fehlalarm

## 3. Vorlagen, Beispiel und Dokumentation

- [ ] 3.1 Konventionen (Vorlage und `docs/`), Abschnitt „Testnamen und Zuordnung“: Rust mit Beispiel, Einstellung für cargo-nextest, Grenzen (`#[values]` allein, ausgelassene letzte Variante, gleicher Weg)
- [ ] 3.2 Skill: Schreibweise des Verweises bei Rust
- [ ] 3.3 Beispielprojekt: `ausprobieren/rust/` und der Versuch in der Anleitung; Integrationstest spielt ihn durch (`req~MAT-0016~1`)
- [ ] 3.4 README, CHANGELOG 1.17.0, Version 1.17.0
- [ ] 3.5 `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün
