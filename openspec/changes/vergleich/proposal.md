# Proposal

## Why

Wer Anforderungen überarbeitet hat, will sie danach Korrektur lesen und dabei sofort sehen, was sich genau geändert hat, bis
auf den einzelnen Buchstaben (#60). Das gilt besonders nach der Arbeit mit einem KI-Assistenten, der in einer Sitzung viele
Stellen anfasst. Dieselbe Ansicht soll im Gespräch mit dem Auftraggeber zeigen, was sich zwischen zwei Ständen getan hat.
Heute geht das nicht:

- **Das Freigabedokument** zeigt nur geänderte Anforderungen, wortweise, alt und neu untereinander, und nur gegen die vorige
  Baseline.
- **Das Änderungsprotokoll** ist intern und kennt nur, was eingecheckt ist.
- **`git diff`** zeigt Markdown statt des lesbaren Texts, zeilenweise und mit allem, was sonst noch in der Datei steht.

## What Changes

- **Neuer Befehl `python -m nachweis vergleich [VON] [BIS]`:** vergleicht zwei beliebige Stände, jeweils Baseline, Tag, Branch
  oder Commit, und schreibt `ausgabe/vergleich.pdf`. Ohne `BIS` ist der zweite Stand der Arbeitsstand, auch wenn noch nichts
  eingecheckt ist. Ohne jede Angabe zeigt er, was seit dem letzten Commit anders ist.
- **Offene Änderungsvorschläge:** `--vorschlag NAME` zeigt, wie die Anforderungen nach der Übernahme eines Vorschlags aussähen,
  verglichen mit den heute gültigen. Das ist der häufigste Fall nach einer KI-Sitzung: Der geänderte Wortlaut steht dann im
  Vorschlag und noch nicht unter den gültigen Anforderungen.
- **Gelesen wie ein Dokument, markiert wie ein Diff:** Alle Anforderungen stehen im Wortlaut da. Unverändertes hat keine Farbe.
  Was war, ist rot hinterlegt, was neu ist, grün.
- **Zwei Stärken:** kräftig heißt, diese Zeichen sind entfernt oder neu. Blass heißt, der Text ist gleich geblieben und nur
  verschoben, oder er ist der unveränderte Rest eines geänderten Worts. Bei „Messwert“ → „Messwerte“ ist nur das „e“ kräftig.
- **Auch schwarz-weiß lesbar:** Entferntes ist zusätzlich durchgestrichen, Neues unterstrichen, Verschobenes trägt einen
  Hinweis.
- **Begriffe und Bilder:** Geänderte Bedeutungen aus dem Glossar und ausgetauschte Bilder stehen mit im Vergleich.
- **`--nur-geaenderte`:** lässt unveränderte Anforderungen weg, etwa für ein Kundengespräch über wenige Punkte.
- **Mit freien Worten:** Der Skill beschreibt, wie ein KI-Assistent aus „zeig mir die neuesten Änderungen“ zwei Stände macht. Er
  nennt sie, bevor er das Dokument erzeugt.

Bewusst nicht:

- **Freigabedokument und Änderungsprotokoll umstellen.** Im Freigabedokument liest der Auftraggeber beide Fassungen für sich,
  bevor er unterschreibt; dort bleibt es bei alt und neu untereinander. Das lässt sich später ändern, wenn sich die neue
  Ansicht bewährt.
- **Zwei Fassungen desselben Vorschlags vergleichen.** Ob es dafür Bedarf gibt, zeigt der Gebrauch.
- **Klärungsliste im Vergleich.** Was offen und was geklärt ist, zeigen `klaerungen` und das Freigabedokument.
- **Text, der in eine andere Anforderung wandert, als verschoben zeigen.** Er steht dort als entfernt und hier als neu. Er
  gehört jetzt zu einer anderen Kennung mit eigenem Nachweis, und das soll auffallen.
- **Bewerten, ob eine Änderung die Bedeutung ändert.** Das entscheidet ein Mensch.

## Capabilities

### New Capabilities

- `vergleich`: neu `VGL-0001` bis `VGL-0009` – Stände, offene Vorschläge, Dokument, Markierung, Verschobenes, Angaben und Bilder,
  Begriffe, Ausgabe des Befehls, Skill.

### Modified Capabilities

Keine.

## Impact

- **Code:** neu `vergleich.py` (Stände, Vorschlag, Zuordnung der Anforderungen); `unterschiede.py` um den Vergleich bis auf den
  Buchstaben ergänzt; `satz.py` um hinterlegte Farben; ein Dokument in `dokumente.py`; Aufruf aus `generator.py` und
  `__main__.py`. Keine neue Abhängigkeit.
- **Vorlagen:** Konventionen (neuer Abschnitt 19), Skill (Befehl und neuer Ablauf).
- **Beispielprojekt:** der Befehl in der Anleitung und ein Versuch unter „Ausprobieren“.
- **Dieses Repository:** Legende um `VGL = "Vergleich"` ergänzt.
- **Verträglichkeit:** Bestehende Befehle und Dokumente bleiben, wie sie sind.
- **Reihenfolge:** nach dem Glossar (1.15.0), dessen Modul der Vergleich mitbenutzt.
- **Version:** 1.16.0.
