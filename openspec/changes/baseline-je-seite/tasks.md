# Tasks

Ein PR auf `fix/baseline-je-seite` für #67, nach #66. Erst nach dem Archivieren steht `ABN-0024` unter `openspec/specs/`.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-baseline-je-seite/tasks.md`; dort abhaken.

- [ ] 1. Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive baseline-je-seite --yes` mit `DO_NOT_TRACK=1`; `python -m nachweis validiere` grün
- [ ] 2. `dokumente.py` und `satz.py`: Fußzeile nach design.md – Tests für `req~ABN-0024~1`, je Szenario einer, gelesen aus der fertigen PDF
- [ ] 3. Referenzvorlagen erneuern; der Unterschied zeigt nur die Fußzeile von Freigabedokument und Abnahmeprotokoll. Seiten als Bild ansehen, auch als Entwurf, mit eigener Fußzeile und mit langem Baseline-Namen
- [ ] 4. Konventionen (Vorlage und `docs/`), CHANGELOG 1.17.2, Version 1.17.2
- [ ] 5. `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün
