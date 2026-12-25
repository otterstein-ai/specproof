# Tasks

Ein PR auf `fix/fusszeile` für #72, nach #67. Erst nach dem Archivieren stehen `ABN-0025` und die neuen Revisionen unter `openspec/specs/`.

Nach dem Archivieren liegt diese Datei unter `openspec/changes/archive/<datum>-fusszeile/tasks.md`; dort abhaken.

- [ ] 1. Vorschlag archivieren: `npx --yes @fission-ai/openspec@2.3.0 archive fusszeile --yes` mit `DO_NOT_TRACK=1`; `python -m nachweis validiere` grün
- [ ] 2. Verweise auf `req~PRZ-0005~4` und `req~ABN-0024~1` in Code und Tests auf die neue Revision heben, nach Durchsicht jeder Stelle
- [ ] 3. `satz.py` und `vergleichsdokument.py`: Fußzeile nach design.md; `fuss_links`, die kleinere Schrift und das Kürzen im Vergleich entfallen – Tests für `req~ABN-0025~1`, je Szenario einer, gelesen aus der fertigen PDF mit Lage der Texte
- [ ] 4. Referenzvorlagen erneuern; der Unterschied zeigt nur Fußzeilen. Seiten als Bild ansehen: viele Tags, langer und sehr langer Name, Entwurf, eigene Fußzeile
- [ ] 5. Konventionen (Vorlage und `docs/`), CHANGELOG 1.17.3, Version 1.17.3
- [ ] 6. `pytest`, `python -m nachweis pruefen` und `python -m nachweis validiere` grün
