# specproof

**Proof of Spec** – Anforderungen festhalten, freigeben und nachweisen.

[![Nachweis](https://github.com/otterstein-ai/specproof/actions/workflows/nachweis.yml/badge.svg)](https://github.com/otterstein-ai/specproof/actions/workflows/nachweis.yml)

`specproof` ist ein Python-Werkzeug, um Anforderungen zu vereinbaren, Änderungen zu kontrollieren und ihre
Erfüllung nachzuweisen – für Kunden- und Entwicklungsprojekte mit und ohne Software. Paket und Befehl heißen
`nachweis` (`python -m nachweis`).

Am Ende eines Projekts belegt es für jede vereinbarte Anforderung, **womit, wann und mit welchem
Ergebnis** sie geprüft wurde. Alle Unterlagen entstehen aus dem Repository, deshalb passen Kennungen,
Texte, Commit und Ergebnisse immer zusammen.

| Kennung | Revision | Titel | Beleg | Geprüfte Version | Datum | Ergebnis | Bereich |
|---|---|---|---|---|---|---|---|
| `req~SAF-0001` | 2 | Alarm über 28 °C | Test: test_alarm – bestanden | a3f9c2e81b07 | 2026-12-04 | erfüllt | Safety |
| `req~FNC-0001` | 1 | Messgenauigkeit ±0,5 K | Messung: mp-01.toml – bestanden (M. Muster) | v1.1 | 2026-12-03 | erfüllt | Funktion |
| `req~FNC-0002` | 1 | CSV-Export | Test: test_export – kein Ergebnis | | | nicht geprüft | Funktion |
| `req~PFM-0001` | 1 | Ein Jahr mit einer Knopfzelle | Analyse: an-01.toml – nicht umsetzbar (M. Muster): Sensor braucht 45 µA … | Muster 1 | 2026-12-04 | begründet nicht umgesetzt | Leistung |

*Ausschnitt einer Nachweismatrix. Sie entsteht als PDF im Querformat und als CSV, auf der ersten Seite stehen
Baseline, Commit und Zeitpunkt. Das Kürzel vor der Nummer nennt den Bereich; welche Bereiche es gibt, legt jedes Projekt selbst
fest.*

## Was es kann

- **Nachweiskette prüfen:** Jede Anforderung trägt eine feste Kennung mit Revision. Umsetzung und Tests
  verweisen darauf, und die Prüfung meldet jede Lücke, jede doppelte Kennung, jeden Verweis auf eine
  veraltete Revision und jeden, der wegen eines Schreibfehlers nicht zählt – auch aus Assembler, VHDL, Makefiles und
  weiteren Dateitypen. Echte Fehler und Anforderungen, die nur noch nicht umgesetzt sind, stehen dabei getrennt.
- **Kurze Kennungen mit Bereich:** `SEC-0001`, `SAF-0003` – das Kürzel nennt den Bereich aus einer Legende,
  die jedes Projekt selbst festlegt; `init` legt eine Standardlegende an, `python -m nachweis kennung SEC`
  nennt die nächste freie Nummer. Matrix, Freigabedokument und Prüfzeugnis sind nach Bereich gegliedert.
- **Drei Stufen der Verbindlichkeit** (`MUST`, `SHOULD`, `MAY`), jede mit klarem Abschluss: Eine
  `SHOULD`-Anforderung ist offen, bis sie umgesetzt und belegt oder mit Nachweis begründet ist; eine
  `MAY`-Anforderung zählt erst, wenn sie umgesetzt ist. Ein Verbot sagt, was gilt („… nur mit Zustimmung des
  Nutzers“), und wird deshalb auch allein richtig gelesen.
- **Teilanforderungen:** Eine Vorgabe mit mehreren unabhängig prüfbaren Teilen – drei Farbtöne, vier Betriebsarten –
  wird zerlegt; jeder Teil nennt mit `Teil von:` seine Oberanforderung und hat eigene Kennung, eigene Belege und
  eigenes Ergebnis. Die Oberanforderung ist erst erfüllt, wenn ihre Teile es sind. Die Dokumente zeigen Teile
  eingerückt mit Gliederungsnummer, und nach einer neuen Revision der Oberanforderung verlangt die Prüfung, dass
  jeder Teil angesehen wird.
- **Kennungen des Kunden:** Jede Anforderung nennt mit `Kundenkennung: LH-017` die Nummern aus dem
  Lastenheft des Auftraggebers. Eine Liste dieser Nummern (CSV, etwa aus Excel) sorgt dafür, dass keine verloren
  geht: Eine Nummer, die keine Anforderung aufgreift und nicht mit Grund entfällt, ist bis zur Abnahme offen.
  Alle vier Dokumente nennen die Kundennummern neben der eigenen Kennung, Freigabedokument und Prüfzeugnis
  zeigen die Zuordnung je Nummer. Was bewusst nicht übernommen ist, steht mit Grund in einer zweiten Liste und
  im Freigabedokument.
- **Klärungsliste:** Offene Fragen, Annahmen, Widersprüche und Zulieferungen, die der Auftraggeber oder ein
  anderer klären muss, stehen mit Zuständigem, Frist und Bezug auf Anforderungen in einer Markdown-Tabelle.
  `python -m nachweis klaerungen` zeigt je Zuständigem, was offen ist, als PDF zum Verschicken. Das
  Freigabedokument führt offene Punkte, mit der Unterschrift bestätigte Annahmen und die seit der letzten
  Baseline gegebenen Antworten auf; das Abnahmeprotokoll nennt die offenen Punkte, ohne dass sie das Urteil
  ändern.
- **Glossar:** Was heißt „Alarm“ in diesem Projekt, und wie nennt es der Auftraggeber? Begriffe und Bedeutungen stehen in
  einer Markdown-Tabelle. Das Freigabedokument führt sie vor den Anforderungen auf, der Auftraggeber bestätigt sie mit
  seiner Unterschrift, und ab der zweiten Baseline zeigt es jede geänderte Bedeutung mit den betroffenen Anforderungen.
- **Nachweismatrix** aus Testergebnissen (JUnit-XML, etwa von pytest, GoogleTest oder cargo-nextest) und manuellen
  Nachweisen – Inspektion, Messung, Demonstration, Analyse – mit Prüfer, Datum und geprüfter Version.
- **Nur PDF für Menschen:** Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis entstehen als
  PDF mit einheitlicher erster Seite – was das Dokument ist, Projekt, Auftraggeber und Auftragnehmer, Soll und
  Ist, Logos –, eigener Kopf- und Fußzeile und dem Entwurfsvermerk auf jeder Seite. Daneben CSV und JSON für
  Werkzeuge.
- **Freigabedokument** für den Auftraggeber: alle Anforderungen im Wortlaut, ohne Markdown, mit der
  Verbindlichkeit in Worten vor jeder Aussage („Muss:“, „Soll:“, „Darf:“), ab der zweiten Freigabe vorn mit den
  Änderungen seit der letzten. Zu jeder geänderten Anforderung stehen dort der Grund (`Änderungsgrund:`) und die
  bisherige über der neuen Fassung, Entferntes durchgestrichen und Neues unterstrichen; Textänderungen ohne erhöhte
  Revision stehen gesondert. Bilder einer Anforderung (PNG, JPG) stehen an ihrer Stelle im Text, und maßgeblich ist, was
  im Dokument steht.
- **Historie je Anforderung:** `python -m nachweis historie SAF-0001` zeigt, wer eine Anforderung wann geändert hat, was
  genau und aus welchem Vorschlag, und in welcher Baseline sie freigegeben ist – aus der Git-Historie, ohne dass jemand
  etwas pflegt. PDF und CSV sind interne Unterlagen; umgestellte Kennungen führt die Historie unter der neuen fort.
- **Vergleich zweier Stände:** `python -m nachweis vergleich baseline/1.0` schreibt die Anforderungen als PDF zum Lesen, und
  jede Änderung ist wie mit dem Marker hinterlegt: Entferntes rot, Neues grün, bis auf den einzelnen Buchstaben, Verschobenes
  blass mit Hinweis. Zwischen beliebigen Commits, Branches und Baselines, für nicht eingecheckte Änderungen oder für einen
  offenen Vorschlag – zum Korrekturlesen und für das Gespräch mit dem Auftraggeber.
- **Abnahmeprotokoll** mit offenen Punkten, begründeten Abweichungen, Mängelliste, Abnahmeerklärung und
  Unterschriftsfeldern.
- **Prüfzeugnis** eines Stands als PDF für Menschen und als Bericht mit Prüfsumme für Werkzeuge und
  KI-Assistenten: auf dem Deckblatt das Urteil in zwei Aussagen – Anforderungen abgeschlossen, Stand
  abnahmefähig –, Soll und Ist mit Tag, die offenen Punkte; dahinter eine Übersicht, die je Anforderung sagt,
  wie sie belegt ist und auf welcher Seite sie steht, und je Anforderung Wortlaut und Belege. Ergebnisse stehen als Wort und Symbol, lesbar auch in Graustufen; ein Entwurf ist auf
  jeder Seite gekennzeichnet. Der Umfang lässt sich in `nachweis.toml` einstellen, auch ein Auszug für den
  Kunden ohne interne Anforderungen. `python -m nachweis sichte` prüft einen Bericht; der
  GitHub-Baustein hängt bei jedem Release mit abnahmefähigem Stand, an dem nichts offen ist, alle Dokumente des
  Laufs an.
- **Bestandteile aus anderen Repositorys:** Ein System übernimmt das Prüfzeugnis eines Moduls, statt es noch
  einmal zu prüfen – mit Stückliste, Inspektion und einem Test, der jeden Versionswechsel ohne neue Sichtung
  meldet.
- **Mutationsvermerk:** Ergebnisse von mutmut, StrykerJS und Mull je Anforderung in der Matrix – ein Hinweis,
  wie gut die Tests Fehler im Code bemerken. Er ändert kein Ergebnis und gilt nur, solange der Code gleich bleibt.
- **Baselines nur mit Freigabe:** Ein Baseline-Tag ohne Freigabedatensatz oder ein nachträglich
  verschobener Tag ist ein Befund.
- **Einbindung:** ein Befehl für jede CI, ein Baustein für GitHub Actions, eine Grundausstattung für neue
  Projekte.
- **Anweisungen für KI-Assistenten:** Claude Code und andere Assistenten kennen nach `init` die Regeln, jeden
  Befehl und die Abläufe – und wissen, dass Nachweise, Freigaben und Tags Sache eines Menschen sind.

## Wie es zusammenspielt

| Baustein | Frage | Aufgabe |
|---|---|---|
| [OpenSpec](https://github.com/Fission-AI/OpenSpec) | Was soll gelten? | Anforderungen im Repository; Änderungen laufen als Vorschlag, der vor dem Code freigegeben wird |
| [OpenFastTrace](https://github.com/itsallcode/openfasttrace) | Ist alles verknüpft? | Liest Anforderungen, Code und Tests und meldet fehlende Verknüpfungen |
| `nachweis` | Hat der Beleg bestanden? | Prüft Kennungen, Vollständigkeit und Baselines; erzeugt Matrix, Freigabedokument, Änderungs- und Abnahmeprotokoll und Prüfzeugnis |

```
Anforderung (OpenSpec) ──Kennung──▶ Code ──▶ Test / Messprotokoll
        │                                          │
        └──▶ OpenFastTrace: alles verknüpft? ◀─────┘
                        │
              nachweis: alles bestanden?
                        │
  Nachweismatrix, Abnahmeprotokoll, Prüfzeugnis
```

Warum diese Kombination: [ADR 0001](docs/adr/0001-basis-openspec-openfasttrace.md).

## Installation

Voraussetzungen: Python ≥ 3.11, Git und Node.js (für die OpenSpec-Validierung). `nachweis` lädt
OpenFastTrace beim ersten Aufruf selbst herunter, in fester Version und mit geprüfter Prüfsumme. Fertige
Pakete gibt es für Windows x64, Linux x64 und macOS arm64; auf anderen Plattformen zeigt `NACHWEIS_OFT` auf
ein vorhandenes OpenFastTrace-Programm. Alle PDF setzt [ReportLab](https://www.reportlab.com/)
(BSD), das `pip` mit installiert – ohne Browser und ohne Systembibliotheken ([ADR 0003](docs/adr/0003-pdf-technik.md)).

```bash
pip install "git+https://github.com/otterstein-ai/specproof@v1.18.0"
```

**Erprobte Größe:** Ein künstliches Projekt mit 500 Anforderungen, jede mit Umsetzung und Test, durchläuft
`python -m nachweis ci` samt aller Dokumente in rund 5 Sekunden, der Python-Prozess braucht höchstens rund 80 MB
Speicher; mit 2000 Anforderungen in rund 17 Sekunden mit 160 MB – das Prüfzeugnis hat dann knapp 500 Seiten.
Gemessen mit 1.5.0 unter Windows 11 auf einem Rechner mit 32 Threads, ohne den ersten Download von
OpenFastTrace und OpenSpec und ohne die Tests des Projekts.

## Beispiel

[`beispiel/`](beispiel/) ist ein kleines, vollständiges Projekt: ein Temperaturlogger, der jede Möglichkeit des
Werkzeugs mindestens einmal zeigt – jede Stufe der Verbindlichkeit, jede Nachweisart, Teilanforderungen, eine
begründete Abweichung, Kundendokument, Klärungsliste, Glossar, einen Bestandteil aus einem anderen Repository, jede
Einstellung und jeden Befehl. Ein Test schlägt fehl, wenn etwas davon fehlt. Sein README führt Schritt für Schritt von den
Anforderungen über die Freigabe bis zur Abnahme, zum Prüfzeugnis und zum Mutationslauf. Ein Integrationstest spielt
genau diese Schritte bei jedem CI-Lauf durch.

## In einem Projekt einbinden

**Grundausstattung** – im Projektordner, zuerst `nachweis`, dann OpenSpec:

```bash
python -m nachweis init                 # Projekt mit Software
python -m nachweis init --ohne-code     # Projekt ohne Software: Inspektion, Messung, Demonstration, Analyse
DO_NOT_TRACK=1 npx --yes @fission-ai/openspec@2.3.0 init --tools claude --scope project
```

`init` legt `nachweis.toml`, die Ordner für Nachweise und Freigaben, die Konventionen, die OpenSpec-Regeln, eine
`.gitignore` und die Anweisungen für KI-Assistenten an, mit `--ohne-code` dazu eine Beispielanforderung.
Vorhandene Dateien bleiben unverändert; die Ausgabe nennt, was angelegt wurde und was von Hand zu ergänzen
ist. OpenSpec danach ohne `--language` aufrufen: Die Sprache steht schon in `openspec/config.yaml`, und mit
`--language` bricht OpenSpec ab, wenn die Datei existiert. `--scope project` legt seine Skills ins Projekt;
ohne die Angabe landen sie global auf dem Rechner.

Danach sieht das Projekt oben so aus:

```text
nachweis.toml          Einstellungen
nachweis/
  konventionen.md      Regeln zu Anforderungen und Nachweisen
  nachweise/           manuelle Nachweise: Inspektion, Messung, Demonstration, Analyse
  freigaben/           Freigaben des Auftraggebers
openspec/              Anforderungen und Änderungsvorschläge
```

Nach Bedarf kommen unter `nachweis/` das Kundendokument, die Klärungsliste, das Glossar und Logos dazu. Jeder Pfad ist eine
Einstellung in `nachweis.toml`: [Konventionen, Abschnitt 17](docs/konventionen.md#17-ordner-und-pfade).

**Bestehende Projekte** aus der Zeit vor 1.12.0 laufen mit ihren Ordnern unverändert weiter. Wer den neuen Aufbau will,
ruft einmal auf einem sauberen Stand auf:

```bash
python -m nachweis umziehen             # verschiebt mit git mv, stellt nachweis.toml um, committet nicht
```

**Meldung „'nachweis' is a package and cannot be directly executed“** – das Werkzeug ist in dieser Python-Umgebung nicht
installiert, und Python findet stattdessen den Ordner `nachweis/` des Projekts. Abhilfe: die richtige Umgebung aktivieren
oder [installieren](#installation). In den Ordner gehört keine Datei `__init__.py`.

**KI-Assistenten** – `init` legt an, was Claude Code und andere Assistenten brauchen:

| Datei | Inhalt |
|---|---|
| `AGENTS.md` | ein Abschnitt zu `nachweis`: Regeln für Anforderungen und Verweise, Prüfbefehle vor einem Pull Request, Grenzen |
| `CLAUDE.md` | die Zeile `@AGENTS.md`, damit Claude Code den Abschnitt liest |
| `.claude/skills/nachweis/`, `.agents/skills/nachweis/` | Skill `nachweis`: jeder Befehl und die Abläufe von der Anforderung bis zur Abnahme, auch die Übernahme einer bestehenden Planung und das Sichten des Prüfzeugnisses eines Bestandteils; dazu jede Einstellung in `nachweis.toml`, damit der Assistent sie auf Zuruf setzen kann – etwa „unser Logo ins Prüfzeugnis“ |

Die Grenzen: Nachweis- und Freigabedatensätze legt nur ein Mensch an, Tags setzt nur ein Mensch. Der Assistent
schlägt vor, was einzutragen ist. Gibt es `AGENTS.md` oder `CLAUDE.md` schon, bleiben sie unverändert, und
`init` gibt aus, was zu übernehmen ist. Nach einem Versionswechsel oder einer Änderung der Pfade
bringt `init` Skill und Abschnitt auf den neuen Stand – in `AGENTS.md` nur den Text zwischen den Marken des Abschnitts; `pruefen` erinnert daran.
Einzelheiten: [Konventionen, Abschnitt 11](docs/konventionen.md#11-ki-assistenten).

**GitHub Actions** – nach den Tests des Projekts, die JUnit-XML nach `ausgabe/junit.xml` schreiben:

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1   # v7.0.1
  with:
    fetch-depth: 0                       # Historie und Tags, sonst bricht die Prüfung ab
# … Tests des Projekts …
- uses: otterstein-ai/specproof/aktion@<commit>   # v1.18.0 – Commit siehe unten
  if: ${{ !cancelled() }}
```

Der Baustein installiert `nachweis` in genau der eingebundenen Version und legt Abnahmeprotokoll,
Nachweismatrix und Prüfzeugnis als Artefakt `nachweis-berichte` ab – auch wenn etwas fehlschlägt.

Eingebunden wird über den Commit, nicht über den Tag: Ein Tag lässt sich verschieben, ein Commit nicht. Den
Commit einer Version nennt `git ls-remote https://github.com/otterstein-ai/specproof "refs/tags/v1.18.0^{}"`.
Neue Versionen schlägt Dependabot vor und erneuert dabei Commit und Kommentar:

```yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: github-actions
    directory: /
    schedule:
      interval: weekly
```

**Dokumente am Release** – läuft der Workflow auch bei `release: types: [published]` und hat der Job
`permissions: contents: write`, hängt der Baustein die Dokumente des Laufs an das Release: Prüfzeugnis als PDF
und JSON, Abnahmeprotokoll als PDF, Nachweismatrix als PDF und CSV. Alle nennen denselben Commit und Tag. Nur ein
abnahmefähiger Stand ohne offene Anforderung bekommt sie; sonst nennt die Ausgabe den Grund, und die
Zusammenfassung des Laufs sagt, dass nichts angehängt wurde. Das Release legt weiterhin ein Mensch an:

```yaml
on:
  release:
    types: [published]
jobs:
  nachweis:
    permissions:
      contents: write                    # nur für das Anhängen an das Release
```

**Andere CI** (GitLab, Jenkins, …) – mit voller Git-Historie, Python und Node.js:

```bash
pip install "git+https://github.com/otterstein-ai/specproof@v1.18.0"
python -m nachweis ci                    # Rückgabewert ≠ 0, wenn ein Schritt fehlschlägt; Dokumente in ausgabe/
python -m nachweis ci --release-anhang anhang.txt   # bei einem Release: die anzuhängenden Dateien, leer heißt keine
```

**Mutationstests** laufen nächtlich oder vor einer Abnahme, nicht bei jedem Push. Das Projekt startet sein
Werkzeug selbst, `nachweis` liest das Ergebnis:

```bash
mutmut run                               # Python; StrykerJS und Mull schreiben einen Bericht im offenen Format
python -m nachweis mutation              # schreibt den Vermerk nachweis/nachweise/mutation.json
```

Den Vermerk über einen PR einchecken. Die Matrix jedes folgenden Laufs zeigt ihn in der Spalte Mutation und
weist ihn als veraltet aus, sobald sich der Code oder die Tests einer Anforderung ändern. Aufrufe und Grenzen
je Werkzeug: [Konventionen, Abschnitt 9](docs/konventionen.md#9-mutationstests).

## Ablauf eines Projekts

1. **Vereinbaren:** Anforderungen entstehen als OpenSpec-Änderungsvorschlag, jede mit Kennung,
   Verbindlichkeit und den verlangten Nachweisarten, auf Wunsch mit den Kennungen aus dem Lastenheft des
   Auftraggebers (`[kundendokument]` in `nachweis.toml`). Was noch zu klären ist, steht mit Zuständigem in der
   Klärungsliste (`[klaerungen]`), was die Begriffe heißen, im Glossar (`[glossar]`).
2. **Freigeben:** `python -m nachweis freigabe --baseline baseline/1.0` erzeugt das Freigabedokument. Nach
   der Unterschrift des Auftraggebers kommen Freigabedatensatz und Tag `baseline/1.0` ins Repository.
3. **Umsetzen und ändern:** Code, Tests und Messprotokolle verweisen auf die Kennungen. Jede Änderung läuft
   über einen Vorschlag; ändert sich eine Anforderung, steigt ihre Revision, und alte Belege gelten als
   veraltet. Das Freigabedokument der nächsten Baseline zeigt, was sich geändert hat und warum.
4. **Abnehmen:** `python -m nachweis abnahme` erzeugt Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis aus
   einem Lauf. Nicht committete Änderungen oder eine fehlende Freigabe machen sie zum Entwurf.

Die verbindlichen Regeln für Anforderungen, Kennungen, Nachweise und Freigaben stehen in den
[Konventionen](docs/konventionen.md).

## Befehle

| Befehl | Zweck |
|---|---|
| `python -m nachweis pruefen` | Kennungen, Vollständigkeit, Baselines und Nachweiskette prüfen; nennt Fehler und offene Anforderungen getrennt |
| `python -m nachweis matrix` | Nachweismatrix als PDF und CSV |
| `python -m nachweis abnahme` | Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis (PDF und Bericht) aus einem Lauf |
| `python -m nachweis sichte DATEI` | Prüfzeugnis `pruefzeugnis.json` prüfen – Format und Prüfsumme – und seine Angaben ausgeben |
| `python -m nachweis kennung KÜRZEL` | nächste freie Kennung eines Bereichskürzels, etwa `req~SEC-0004~1` (Legende in `nachweis.toml`) |
| `python -m nachweis freigabe --baseline NAME` | Freigabedokument des aktuellen Anforderungsstands mit den Änderungen seit der letzten Baseline |
| `python -m nachweis historie [KENNUNG …] [--bis STAND]` | wer hat eine Anforderung wann und warum geändert, aus der Git-Historie; Konsole, PDF und CSV, intern |
| `python -m nachweis vergleich [VON] [BIS] [--vorschlag NAME] [--nur-geaenderte]` | zwei Stände der Anforderungen oder einen offenen Vorschlag als PDF zum Lesen, Änderungen farbig bis auf den Buchstaben |
| `python -m nachweis klaerungen [--zustaendig NAME]` | offene Punkte der Klärungsliste je Zuständigem, als PDF zum Verschicken (`[klaerungen]` in `nachweis.toml`) |
| `python -m nachweis mutation [--bericht DATEI] [--mutmut ORDNER]` | Ergebnis eines Mutationslaufs lesen und als Vermerk ablegen; die Matrix zeigt ihn als Hinweis |
| `python -m nachweis validiere` | OpenSpec in fester Version streng validieren; Stufen `SHOULD` und `MAY` erlaubt |
| `python -m nachweis ci [--release-anhang DATEI]` | fester Ablauf für jede CI: OpenSpec validieren, prüfen, Abnahmeprotokoll, Matrix und Prüfzeugnis |
| `python -m nachweis init` | Grundausstattung und Anweisungen für KI-Assistenten anlegen; veraltete Anweisungen aktualisieren |
| `python -m nachweis umziehen [--ordner NAME]` | ein bestehendes Projekt unter `nachweis/` umziehen: verschieben, `nachweis.toml` umstellen, verbliebene alte Pfade nennen |
| `python -m nachweis oft …` | OpenFastTrace in der festgelegten Version direkt aufrufen |

Rückgabewerte: 0 in Ordnung, 1 Befunde (bei `matrix` und `abnahme` nur mit `--streng`: eine Anforderung ist
offen; bei `sichte`: Prüfsumme passt nicht; bei `freigabe`: Befunde im Glossar; bei `historie`: Kennung
unbekannt; bei `umziehen`: nicht möglich, nichts geändert), 2 Werkzeug- oder Eingabefehler. `--help` nennt alle Optionen.

## Eigene Nachweise

`nachweis` weist seine eigenen Anforderungen nach ([`openspec/specs/`](openspec/specs/)). Die CI dieses
Repositorys nutzt denselben Baustein wie jedes andere Projekt und scheitert, sobald eine Anforderung nicht
erfüllt ist; Nachweismatrix, Abnahmeprotokoll und Prüfzeugnis hängen an jedem Lauf als Artefakt. Dieses
Repository hat keine Baseline, sein Prüfzeugnis ist daher ein Entwurf und kommt an kein Release. Die Tests
laufen unter Linux, Windows und macOS mit Python 3.11 und 3.13.

## Entwicklung

```bash
pip install -e ".[test]"
pytest
python -m nachweis pruefen
python -m nachweis validiere
```

**Referenztests.** `tests/test_referenz.py` erzeugt jedes Dokument und die Ausgabe der Befehle aus dem Beispielprojekt und
vergleicht sie mit den geprüften Vorlagen unter `tests/referenz/`: Text, Stelle, Schrift, Farbe, Linien und Flächen. So
fällt jede Änderung an einem Dokument auf, auch eine ungewollte. Nicht dabei sind `ci` und `validiere`, weil sie OpenSpec aus
dem Netz laden. Ist die Änderung gewollt, auch durch eine Änderung am Beispielprojekt, die Vorlagen neu schreiben:

```bash
python -m pytest tests/test_referenz.py --referenz-neu
git diff tests/referenz/                   # lesen: Steht dort nur, was sich ändern sollte?
```

Der Unterschied gehört in denselben Pull Request.

**Mutationslauf.** Er ändert den Code an vielen Stellen und zeigt, welche Änderung (welchen Mutanten) kein Test bemerkt:

```bash
export NACHWEIS_CACHE="$PWD/.cache"        # sonst laden die Tests in mutants/ OpenFastTrace neu
export PYTHONWARNDEFAULTENCODING=1         # erkennt fehlende Zeichensatzangaben
export PYTEST_ADDOPTS="-o faulthandler_timeout=30 -o faulthandler_exit_on_timeout=true"   # beendet Endlosschleifen
mutmut run --max-children 8                # mehrere Stunden; nach einem Abbruch setzt er fort
python tests/mutanten/offen.py             # was weder ein Test erkennt noch die Liste begründet
python -m nachweis mutation                # schreibt den Vermerk nachweise/mutation.json
```

Jeder Fund führt zu einer von vier Folgen: Fehlt ein Test, wird er geschrieben. Ist der Code überflüssig, wird er
einfacher. Bewirkt die Änderung nichts, steht sie mit Grund in `tests/mutanten/geklaert.toml`. Ein echter Fehler wird ein
eigenes Ticket. Im Code, der über Ergebnisse entscheidet (Liste `entscheidend` in dieser Datei), bleibt kein Fund ohne
Folge; eine Prozentzahl ist kein Ziel. Solange der Ordner `mutants/` liegen bleibt, prüft `mutmut run` nur, was geänderter
Code und geänderte Testdateien betreffen; nach Änderungen an Hilfsfunktionen und Testdaten den Ordner vorher löschen. Unter
Windows `mutmut run` aufrufen, nicht `python -m mutmut run`. Die Einstellungen stehen unter `[tool.mutmut]` in
`pyproject.toml`.

Ohne die Zeitgrenze je Test legt eine Endlosschleife viele Minuten lang Speicher an: gemessen gut 4 GB je Minute und
Schleife, mehrere laufen gleichzeitig. Der langsamste Test braucht rund 6 Sekunden.

Änderungen folgen demselben Ablauf wie in jedem Projekt: Vorschlag unter `openspec/changes/`, freigegeben
als Pull Request, dann Umsetzung mit Tests und Archivierung im selben Pull Request. Regeln für Beiträge,
auch von KI-Assistenten: [AGENTS.md](AGENTS.md). Rückmeldung und Mitwirken: [CONTRIBUTING.md](CONTRIBUTING.md),
Sicherheitslücken vertraulich melden: [SECURITY.md](SECURITY.md). Versionen: [CHANGELOG.md](CHANGELOG.md).

## Lizenz

© 2026 Otter & Stein AI GbR · [Apache-2.0](LICENSE). `nachweis` lädt OpenFastTrace (GPL-3.0) zur Laufzeit als eigenständiges Programm
herunter und ruft OpenSpec (MIT) über `npx` auf; beide laufen als eigene Prozesse und sind weder Teil dieses
Repositorys noch des Pakets.

Fremde Bestandteile und ihre Lizenzen:

| Bestandteil | Wofür | Lizenz |
|---|---|---|
| [ReportLab](https://www.reportlab.com/) | setzt die PDF; zur Laufzeit | BSD |
| [Pillow](https://python-pillow.org/), charset-normalizer | bringt ReportLab mit | MIT-CMU, MIT |
| Schrift Bitstream Vera | liefert ReportLab mit; in jede PDF eingebettet | Bitstream Vera License, erlaubt das Einbetten |
| [pytest](https://pytest.org/), [pypdf](https://pypdf.readthedocs.io/), [mutmut](https://github.com/boxed/mutmut) | nur für die Tests | MIT, BSD-3-Clause, BSD-3-Clause |

Die vollständige Liste mit Versionen und Lizenzen hängt als SBOM (`sbom.cdx.json`, CycloneDX) an jedem Release ab 1.5.0.

Namen, Firmen und Logos im Beispiel und in den Testdaten sind erfunden; die Logos sind mit der Schrift Vera
gezeichnet. Die Mutationsberichte unter `tests/daten/` stammen aus Läufen über eigene Beispielprojekte.

Was `python -m nachweis init` in ein Projekt schreibt – Konventionen, Abschnitt in `AGENTS.md`, Skill und die
übrigen Vorlagen –, steht unter [CC0-1.0](src/nachweis/vorlagen/LICENSE): frei verwendbar und veränderbar,
ohne Lizenztext oder Namensnennung im Projekt.

Die Vorlagen für Freigabe und Abnahme sind ein Arbeitsmittel, keine Rechtsberatung.
