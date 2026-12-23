# Ticket-Profil

Gelesen von den persönlichen Skills `/stapel` und `/ticket-pflege`. Was hier steht, gilt nur
für dieses Projekt. Regeln, die schon in [AGENTS.md](../AGENTS.md) stehen, werden verlinkt, nicht wiederholt.

## Repository
otterstein-ai/specproof (öffentlich ab 1.5.0)

## Metadaten je Ticket und PR
- Milestone: ja. Je Version einer (`1.5.0 Kurze Kennungen und lesbares Prüfzeugnis`), dazu `später` für Ideen mit Anlass.
  Quelle: `gh api repos/otterstein-ai/specproof/milestones`
- Labels: mindestens eines der Standard-Labels, meist `enhancement` oder `bug`. Quelle: `gh label list`
- Bearbeiter: keine Pflicht.

## Branch und PR
- Branch-Schema (aus den bisherigen Branches): `vorschlag/<version>-<thema>` für Änderungsvorschläge,
  `feat/<thema>` für die Umsetzung, `fix/<thema>`, `chore/<thema>`, `adr/<nnnn>-<thema>`, `pflege/<thema>`.
- Merge-Stil: Merge-Commit („Merge pull request #N …“). Quelle: `git log main`
- Ablauf, Sprache und Grenzen: [AGENTS.md](../AGENTS.md). Erst der Vorschlag als PR, nach dem Merge die Umsetzung.

## Prüfkette vor jedem PR
Siehe [AGENTS.md](../AGENTS.md), Arbeitsweise: `pytest`, `python -m nachweis pruefen`, `python -m nachweis validiere`.
OpenSpec immer mit fester Version und `DO_NOT_TRACK=1`.

## CI
- `.github/workflows/nachweis.yml` läuft bei jedem PR und jedem Push auf `main`; es gibt kein `paths-ignore`.
- Bricht ein macOS-Job ohne einen einzigen Schritt ab („The job was not acquired by Runner of type hosted“),
  fehlte GitHub ein Mac. Kein Befund über den Code: im PR vermerken; der Push des Merge auf `main` versucht
  es erneut.

## Sammeldateien (nur am Ende anhängen)
- `CHANGELOG.md` – nur im PR einer neuen Version; Datum ist der Tag des Release.
- `nachweise/mutation.json` – nur als letzter Commit im PR einer neuen Version oder einer Auswertung der Mutanten
  ([AGENTS.md](../AGENTS.md), Arbeitsweise).

## Entscheidungen
- `docs/adr/NNNN-<thema>.md`. Nummern werden im Voraus vergeben, sobald mehr als ein offenes Ticket ein ADR anlegt.
  Vergeben: 0003 an #27 (`docs/adr/0003-pdf-technik.md`), 0004 an #52 (`docs/adr/0004-dokumente-als-pdf.md`).
- Anforderungen entstehen nur über einen Vorschlag unter `openspec/changes/<name>/`; der Name wird im
  Vorschlags-Ticket festgelegt, damit die Umsetzungs-Tickets darauf verweisen können.

## Zusätzliche Marker
- `**Umsetzungseinheit:** #A–#B in einem PR …` – sondert nicht aus, aber die genannten Tickets gehen
  **zusammen** in eine Sitzung und einen PR. Grund: Ein Vorschlag wird im selben PR archiviert wie umgesetzt
  (`openspec/config.yaml`, `operations.archive`). Zwischen Tickets einer Einheit gibt es keine Blockier-Kette,
  nur eine Reihenfolge im Text.

## Bekannte Zustandskonflikte
- Mutationslauf (`mutmut run`): nie zwei gleichzeitig. Er schreibt `mutants/` im Wurzelordner, dauert mehrere
  Stunden und braucht viel Arbeitsspeicher. Nur mit der Zeitgrenze je Test aus der README (Entwicklung) starten: Ohne sie
  füllten Endlosschleifen am 23.12.2026 zweimal die 32 GB.

## Was nur ein Mensch tut
Nachweis- und Freigabedatensätze (`nachweise/*.toml` außer `mutation.json`, `freigaben/**`), Merge, Tag und
Release – [AGENTS.md](../AGENTS.md), Grenzen. Ein Ticket, dessen Endbedingung so etwas verlangt, trägt den
Marker `Vorbedingung, Anwesenheit`.

## Umfang neuer Meilensteine
Offen – noch nicht festgelegt, welche Quellen außerhalb von GitHub vorher zu sichten sind.
