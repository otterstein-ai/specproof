# Proposal

## Why

Nach `python -m nachweis init` liegen die Teile, die zu den Anforderungen gehören, auf vielen Ordnern der
obersten Ebene (#11): `openspec/`, `nachweise/`, `freigaben/`, `docs/konventionen.md`, dazu in einem
Kundenprojekt die Liste des Kundendokuments, die Klärungsliste und die Logos. Mit `.claude/`, `.agents/` und
den üblichen Dateien entsteht eine unübersichtliche oberste Ebene. Wer das Repository zum ersten Mal öffnet,
etwa ein Auftraggeber, sieht nicht, was zusammengehört.

Ein Projekt kann die Ordner der Nachweise und Freigaben heute in `nachweis.toml` umstellen. Dann nennen aber
Konventionen, Skill und der von `nachweis` gepflegte Abschnitt in `AGENTS.md` weiter die alten Pfade. Die Regel
„Nie anlegen oder ändern: die Datensätze unter `nachweise/` und `freigaben/`“ zeigt ins Leere, und das nächste
`init` nach einem Versionswechsel schreibt die alten Pfade zurück. Deshalb gehört die Ordnung ins Werkzeug und
nicht in jedes Projekt.

## What Changes

- **Ein Ordner `nachweis/`:** `init` legt in einem neuen Projekt alles, was `nachweis` liest oder anlegt, unter
  `nachweis/` an: `nachweis/konventionen.md`, `nachweis/nachweise/`, `nachweis/freigaben/`. Die Vorlage von
  `nachweis.toml` nennt diese Pfade, den Mutationsvermerk in `nachweis/nachweise/` und als Beispiele
  `nachweis/kundendokument/` für das Kundendokument, `nachweis/klaerungen.md` für die Klärungsliste,
  `nachweis/umstellung.csv` für die Historie und `nachweis/logos/` für die Logos. `openspec/` bleibt im
  Wurzelordner, denn OpenSpec erwartet ihn dort; `nachweis.toml` bleibt dort, denn an ihr erkennt `nachweis`
  den Projektordner.
- **Ort der Konventionen als Einstellung:** neu `konventionen` im Abschnitt `[projekt]`. Ohne den Schlüssel
  gilt wie bisher `docs/konventionen.md`; ebenso bleiben `nachweise` und `freigaben` ohne Schlüssel bei den
  bisherigen Vorgaben. Bestehende Projekte merken also nichts.
- **`init` richtet sich nach `nachweis.toml`:** Gibt es die Datei schon, legt `init` Ordner und Konventionen an
  den Pfaden an, die sie nennt, und nicht unter `nachweis/`. Ein zweites `init` in einem bestehenden Projekt
  legt also keine leeren neuen Ordner an.
- **Anweisungen nennen die Pfade aus `nachweis.toml`:** Der Abschnitt in `AGENTS.md`, der Skill und der Hinweis
  zu `openspec/config.yaml` nennen die Ordner der Nachweise und Freigaben und die Konventionen so, wie
  `nachweis.toml` sie einstellt. `init` erneuert Abschnitt und Skill nicht nur nach einem Versionswechsel,
  sondern auch, wenn sie andere Pfade nennen.
- **Umzug bestehender Projekte:** neu `python -m nachweis umziehen`. Der Befehl verschiebt Nachweise,
  Freigaben samt den Datensätzen früherer Baselines, Konventionen und aus `nachweis.toml` die Dateien des
  Kundendokuments, die Klärungsliste, die Umstellungslisten der Historie und die Logos mit `git mv` nach
  `nachweis/`, stellt die Pfade in `nachweis.toml` und `openspec/config.yaml` um, erneuert
  Abschnitt und Skill und nennt die Dateien, die die alten Pfade noch erwähnen. Er verlangt ein sauberes
  Arbeitsverzeichnis und committet nicht: Der Umzug landet als eine Änderung in einem Pull Request.

Bewusst nicht:

- **`openspec/` verschieben.** OpenSpec sucht den Ordner im Wurzelordner, und `ablauf.py` setzt ihn voraus.
- **Die Vorgaben im Code ändern.** Ein Projekt ohne die Schlüssel in `nachweis.toml` behielte sonst nicht seine
  Ordner. Neue Pfade gibt es nur über die Vorlage und über `umziehen`.
- **Dieses Repository umziehen.** Sein `docs/` ist die Dokumentation des Werkzeugs, und `docs/konventionen.md`
  ist die Quelle der Vorlage. Übrig blieben die Nachweise allein; dafür lohnt der Umbau nicht.
- **Dateien verschieben, die `nachweis.toml` nicht nennt.** Liegt neben der Liste des Kundendokuments etwas
  Weiteres, etwa das Lastenheft selbst, nennt `umziehen` es; ob es mitkommt, entscheidet das Projekt.
- **Erwähnungen in fremden Dateien umschreiben.** Was ein Projekt selbst geschrieben hat, etwa die eigene
  `CLAUDE.md` oder ein README, nennt `umziehen` nur, statt es zu ändern.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `einbindung`: Revision 5 von `EIN-0005` (Grundausstattung unter `nachweis/`, Pfade aus vorhandener
  `nachweis.toml`), Revision 2 von `EIN-0009` (Abschnitt nennt die Pfade aus `nachweis.toml`), Revision 2 von
  `EIN-0011` (Erneuern auch bei anderen Pfaden), neu `EIN-0018` (Umzug).

## Impact

- **Code:** Pfade lesen in `pruefung.py` (Schlüssel `konventionen`), `grundausstattung.py` (Pfade aus
  vorhandener `nachweis.toml`, Platzhalter in Abschnitt und Skill, Vergleich statt nur Versionsvergleich), neu
  `umzug.py` mit Befehl `umziehen` in `__main__.py`.
- **Vorlagen:** `nachweis.toml.vorlage` und `nachweis-ohne-code.toml.vorlage` mit den neuen Pfaden,
  `agents-abschnitt.md.vorlage` und `skill.md.vorlage` mit Platzhaltern für die Pfade, `openspec-config.yaml.vorlage`,
  Skill um den Befehl `umziehen` und die Einstellung `konventionen`.
- **Dokumente:** Konventionen (Pfade als Einstellung mit Vorgabe, Abschnitt Umzug), README (Ordneraufbau,
  Befehl, Hinweis zur Fehlermeldung ohne Installation), CHANGELOG 1.12.0.
- **Beispielprojekt:** zieht nach `nachweis/` um, damit es zeigt, was `init` heute anlegt.
- **Verträglichkeit:** Bestehende Projekte ändern nichts, bis sie `umziehen` aufrufen. Freigabedatensätze
  früherer Baselines ziehen mit; die Prüfung liest sie wie bisher aus dem Ordner, den `nachweis.toml` nennt.
