# Proposal

## Why

Auftraggeber und Auftragnehmer sollen unter denselben Wörtern dasselbe verstehen und das mit der Freigabe bestätigen
(#48). „Bestätigt“, „freigegeben“ oder „Alarm“ klingen eindeutig, werden aber verschieden gelesen. Heute stehen solche
Erklärungen verstreut in einzelnen Anforderungen oder in einer eigenen Datei, die als PDF neben dem Freigabedokument
mitgeht. Dabei fehlen zwei Dinge:

- **Die Unterschrift erfasst die Begriffe nicht.** Seit 1.14.0 ist maßgeblich, was im Freigabedokument steht. Ein Begriff,
  der nur daneben erklärt ist, gehört nicht dazu.
- **Eine geänderte Bedeutung fällt nicht auf.** Wer „Alarm“ neu erklärt, ändert jede Anforderung, die das Wort benutzt.
  Deren Text bleibt gleich, und das Freigabedokument zählt sie als „unverändert“.

## What Changes

- **Glossar:** Der Abschnitt `[glossar]` in `nachweis.toml` nennt mit `datei` eine Markdown-Datei mit einer Tabelle. Spalten
  nach Namen: `Begriff` und `Bedeutung` als Pflicht, `Kundenwort` (wie der Auftraggeber dazu sagt) und `Bezug`
  (Anforderungen, für die der Begriff wichtig ist) wahlweise. Gebaut wie die Klärungsliste.
- **Prüfung:** `python -m nachweis pruefen` meldet doppelte und leere Begriffe, leere Bedeutungen und Bezüge auf Kennungen,
  die es nicht gibt.
- **Freigabedokument:** ein Abschnitt „Begriffe“ vor dem Wortlaut der Anforderungen, alphabetisch. Mit der Unterschrift
  bestätigt der Auftraggeber auch die Begriffe; das steht im Abschnitt, auf der ersten Seite und bei der Unterschrift.
- **Änderungen seit der vorigen Baseline:** Das Freigabedokument nennt neue, geänderte und entfallene Begriffe. Bei einem
  geänderten stehen die bisherige und die neue Bedeutung mit markierten Unterschieden da, dazu die Anforderungen aus
  `Bezug` und ob sich ihre Revision geändert hat.
- **Fehlerhaftes Glossar:** `python -m nachweis freigabe` erzeugt dann kein Dokument. Lieber keines als eines, in dem ein
  Begriff fehlt.
- **Skill und Konventionen:** Ein KI-Assistent trägt nur Bedeutungen ein, die ein Mensch oder eine Unterlage genannt hat.
  Ändert sich eine Bedeutung, sieht er die Anforderungen durch, die den Begriff benutzen.
- **Freiwillig:** Ohne Abschnitt `[glossar]` ändert sich nichts.

Bewusst nicht:

- **Selbst suchen, wo ein Begriff vorkommt.** Deutsche Wörter werden gebeugt und zusammengesetzt: Die Suche nach „Alarm“
  fände „Alarmanlage“ mit und verpasste „alarmiert“. Eine Liste, die vollständig aussieht und es nicht ist, wäre
  schlechter als die von Hand gepflegte Spalte `Bezug`.
- **Ein Hinweis in `pruefen`, wenn sich eine Bedeutung ändert, die Revision der Anforderungen aber nicht.** Das Werkzeug
  kann nicht unterscheiden, ob ein Begriff nur klarer beschrieben ist oder etwas anderes bedeutet. Der Hinweis bliebe bis
  zur nächsten Baseline stehen, auch wenn alles geprüft ist. Das Freigabedokument zeigt beides nebeneinander.
- **Begriffe im Prüfzeugnis und im Abnahmeprotokoll.** Was gelten soll, klärt die Freigabe; die Abnahme belegt, ob es
  erfüllt ist. `pruefzeugnis.json` behält sein Format.
- **Begriffe in der Historie.** Sie zeigt Anforderungen. Wer eine Bedeutung wann geändert hat, zeigt Git.
- **Umbenannte Begriffe erkennen.** Ein umbenannter Begriff steht als entfallen und als neu da.

## Capabilities

### New Capabilities

- `glossar`: neu `GLO-0001` bis `GLO-0007` – Format, Prüfung, Abschnitt im Freigabedokument, Änderungen seit der vorigen
  Baseline, Verhalten bei Fehlern, Umzug, Skill.

### Modified Capabilities

Keine. Der maßgebliche Wortlaut (`ABN-0021`) schließt die Begriffe ein, weil sie im Dokument stehen.

## Impact

- **Code:** neu `glossar.py`; das Lesen der Tabelle teilt es sich mit `klaerungen.py`. Aufruf aus `pruefung.py`,
  `generator.py` und `__main__.py`; Abschnitte in `dokumente.py`; `umzug.py` um einen Pfad ergänzt.
- **Vorlagen:** `nachweis.toml.vorlage` und `nachweis-ohne-code.toml.vorlage` (Abschnitt als Kommentar), Konventionen
  (neuer Abschnitt 18), Skill (neuer Ablauf).
- **Beispielprojekt:** ein Glossar mit drei Begriffen, einer davon mit Kundenwort; ein Versuch unter „Ausprobieren“.
- **Dieses Repository:** Legende um `GLO = "Glossar"` ergänzt. Ein eigenes Glossar bekommt es nicht, weil es keinen
  Auftraggeber hat.
- **Verträglichkeit:** Bestehende Projekte ändern nichts.
- **Version:** 1.15.0.
