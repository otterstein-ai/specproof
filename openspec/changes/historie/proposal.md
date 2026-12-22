# Proposal

## Why

Wer eine Anforderung über ihre Geschichte verfolgen will – was hat sich wann geändert, wer hat es geschrieben, wer
hat es übernommen, warum, und welche Fassung wurde freigegeben –, findet heute alle Angaben im Repository, aber
verstreut (#18):

- **Was:** Die Revision zeigt, dass sich die Bedeutung geändert hat. Das Freigabedokument nennt gegenüber der
  vorigen Baseline Kennung, „Rev. 1 → Rev. 2“ und Titel (`ABN-0003`, `ABN-0004`), aber nur zwischen zwei Baselines
  und ohne Wortlaut.
- **Wer und wann:** nur über `git log` der Spezifikation – zeilenweise und je Datei, nicht je Anforderung. Eine
  Anforderung, die in eine andere Datei wandert, verliert dort ihre Spur.
- **Warum:** im archivierten Änderungsvorschlag (`openspec/changes/archive/<datum>-<name>/proposal.md`), ohne
  Verknüpfung zur einzelnen Anforderung.
- **Freigegeben:** im Freigabedatensatz je Baseline.

Eine Anforderung zu verfolgen heißt also, Git-Historie, archivierte Vorschläge und Freigabedatensätze von Hand
zusammenzusuchen. Für eine Rückfrage („seit wann gilt 30 °C, und wer wollte das?“) ist das zu mühsam, und bei
einer Prüfung durch Dritte nicht vorzeigbar.

## What Changes

- **Neuer Befehl `python -m nachweis historie [KENNUNG …]`:** ein Änderungsprotokoll je Anforderung, auf der
  Konsole, als PDF `aenderungsprotokoll.pdf` im Stil der übrigen Dokumente und als CSV `aenderungsprotokoll.csv`.
- **Aus Git abgeleitet, nicht von Hand geführt** (entschieden am 17.12.2026): Das Werkzeug geht die erste
  Elternkette durch – ein Stand je übernommenem Pull Request oder direktem Commit – und vergleicht je Stand die
  Anforderungen mit dem vorigen. Maßgeblich ist die Kennung, nicht die Datei. Nichts zu pflegen, nichts zu
  vergessen, rückwirkend für bestehende Projekte.
- **Je Eintrag:** wann (Datum, Commit), wer (Autoren und Mitautoren ohne Mailadresse, wer übernommen hat,
  PR-Nummer), was (neu, Revision alt → neu, Text oder Feldzeile geändert, entfallen, wieder aufgenommen, mit dem
  Unterschied im Wortlaut), warum (archivierter Änderungsvorschlag mit Name, Datum und erstem Absatz von
  `## Why`). Dazwischen jede Baseline mit gültigem Freigabedatensatz: wann, von wem, welche Revision.
- **Umgestellte Kennungen:** Eine Kennung ändert sich nie – mit einer Ausnahme, der einmaligen Umstellung auf
  Kurznamen wie in 1.5.0. Nennt `[historie] umstellungen` die Zuordnung alt → neu, läuft die Historie über die
  Umstellung hinweg weiter.
- **Intern** (entschieden am 17.12.2026): Das Protokoll ist für das Team, mit Commit-Nummern, Zweig- und
  Vorschlagsnamen; die erste Seite sagt „Interne Unterlage“.

Bewusst nicht:

- **Freigabedokument:** alter Wortlaut und Änderungsgrund für den Auftraggeber sind #19 (Version 1.10.0). Bestehende Dokumente und
  der Bericht `pruefzeugnis.json` bleiben, wie sie sind.
- **Jeder Commit eines Arbeitszweigs:** Zwischenstände sind Entwürfe; wer an ihnen geschrieben hat, steht trotzdem
  beim Eintrag (entschieden am 17.12.2026).
- **Zustimmungen aus GitHub** (Reviews, Freigaben im Pull Request): Sie stehen nicht in Git, und `nachweis` arbeitet
  ohne Netz und ohne Zugangsdaten.
- **Historie der Nachweise** (Messprotokolle, Inspektionen): Die Nachweismatrix zeigt schon heute den Verlauf je
  Anforderung und Methode.
- **Eigene Feldzeile `Änderungsgrund:`:** gehört zu #19 (Version 1.10.0). Die Historie zeigt sie wie jede andere Feldzeile.

## Capabilities

### New Capabilities

- `historie`: neu `HIS-0001` bis `HIS-0009` – Stände, Änderung je Kennung, wer und wann, Grund aus dem
  Änderungsvorschlag, Freigaben, Befehl, PDF, CSV, umgestellte Kennungen.

### Modified Capabilities

Keine. Der Skill nennt den neuen Befehl und die neue Einstellung; das verlangen `EIN-0010` und `EIN-0017` schon
heute für jeden Befehl und jede Einstellung.

## Impact

- **Code:** neu `historie.py` (Stände lesen, vergleichen, Autoren, Vorschläge, Freigaben, Umstellungen); Befehl in
  `__main__.py`; PDF in `dokumente.py`, Markierung der Unterschiede aus 1.10.0; CSV in `ausgabe.py`. Wieder
  verwendet: `kennungen.lies_anforderungen`, der Vergleich aus `aenderungen.py`, die Baselines aus `freigaben.py`,
  die Erkennung des flachen Klons aus `ablauf.py`.
- **Vorlagen:** `skill.md.vorlage` (Befehl, Einstellung, wann man ihn braucht), beide `nachweis.toml`-Vorlagen
  (Abschnitt `[historie]` als Kommentar), `konventionen.md.vorlage`.
- **Dokumente:** Konventionen (neuer Abschnitt Historie), README, CHANGELOG 1.11.0.
- **Dieses Repository:** Legende um `HIS = "Historie"`; `[historie] umstellungen` nennt die Zuordnung der
  Umstellung aus 1.5.0, damit die Historie von `ABN-0001` bis zum 04.12.2026 zurückreicht.
- **Verträglichkeit:** Nebenversion. Ein neuer Befehl und eine freiwillige Einstellung; nichts Bestehendes ändert
  sich.
