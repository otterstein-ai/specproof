# Regeln für Beiträge

Gilt für Menschen und KI-Assistenten (Claude Code, Codex, Copilot, …). Einen Überblick gibt die README.

## Sprache

- Dokumentation, Anforderungen, Commit-Nachrichten und PR-Texte auf Deutsch.
- In Anforderungen bleiben die OpenSpec-Strukturüberschriften englisch. Die Schlüsselwörter der
  Verbindlichkeit (`MUST`, `SHOULD`, `MAY`) stehen englisch und nur in der Zeile `Verbindlichkeit:`, nie in der
  Aussage. Ein Verbot sagt, was gilt („nur …“, „kein …“) – siehe [docs/konventionen.md](docs/konventionen.md).
- Bezeichner im Code dürfen deutsch sein (Fachbegriffe wie im Text).

## Arbeitsweise

- Neue oder geänderte Anforderungen nur über einen OpenSpec-Änderungsvorschlag (`openspec/changes/`).
  Der Vorschlag wird als PR freigegeben, bevor Code entsteht.
- Jede Anforderung trägt eine OpenFastTrace-Kennung und eine `Needs:`-Zeile – siehe
  [docs/konventionen.md](docs/konventionen.md). Inhaltliche Änderung → Revision erhöhen.
- Code-Stellen tragen `[impl->req~…~N]`, Tests direkt über der Funktion `[utest~<testname>~1->req~…~N]`.
- Vor jedem PR grün: `pytest`, `python -m nachweis pruefen`, `python -m nachweis validiere`.
  (`validiere` ruft OpenSpec streng auf und übergeht nur die SHALL/MUST-Warnung bei `SHOULD` und `MAY`.)
- OpenSpec immer mit fester Version und `DO_NOT_TRACK=1` aufrufen.
- Mutationslauf (README, Entwicklung) nur, wenn die Funde danach ausgewertet werden (#24): Im Code, der über
  Ergebnisse entscheidet, bekommt jeder einen Test, eine Vereinfachung oder einen Grund in
  `tests/mutanten/geklaert.toml`, ein echter Fehler ein eigenes Ticket. Erst danach den Vermerk
  `nachweise/mutation.json` erneuern. Das gilt auch, wo eine `tasks.md` das Erneuern verlangt; „veraltet“ in der
  Matrix ist kein Hindernis.

## Grenzen

- Nie direkt auf `main` pushen; immer Branch und PR.
- Nie mergen, taggen oder ein Release anlegen – das macht ein Mensch.
- Prüfsummen und Version von OpenFastTrace (`src/nachweis/oft.py`) nur zusammen ändern und die neuen
  Werte aus dem offiziellen Release übernehmen.
