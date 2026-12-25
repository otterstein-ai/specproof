# Design

## Context

- `pruefe_projekt` ruft OpenFastTrace zweimal auf: als maschinenlesbaren Bericht (aspec) für die Elemente und als Klartext für Urteil und
  Anzeige. Ist das Urteil schlecht, entsteht ein Sammelbefund ohne Einzelheiten.
- Der aspec-Bericht nennt zu jedem Verweis Datei, Zeile und unter `covering` das Ziel. `lies_aspec` liest das Ziel bisher nicht.
- Verweise aus manuellen Nachweisen und aus Dateien, die OpenFastTrace nicht liest, stehen in einer temporären Datei. Deren Pfad hilft
  niemandem.

An einem Wegwerf-Muster erprobt: ein Probeprojekt mit jeder Fehlerart, der Nachbau des Tickets mit und ohne Fehler, dieses Repository und
das Beispielprojekt. In allen fünf stimmt die Zahl der zugeordneten Mängel mit der von OpenFastTrace überein, etwa 19 direkte und
1 abgeleiteter im Probeprojekt.

## Goals / Non-Goals

**Goals**

- Die letzte Zeile sagt, ob etwas kaputt ist. Kein Mangel verschwindet zwischen anderen.

**Non-Goals**

- Den Bericht von OpenFastTrace ersetzen oder kürzen.

## Decisions

### 1. Was offen ist und was ein Fehler

- **Offen** ist eine Anforderung, der eine verlangte Nachweisart oder ein vollständiger Teil fehlt. Begründet nicht umgesetzte und
  optionale zählen nicht, wie bisher.
- **Fehler** ist jeder andere Befund: Verweise, Feldzeilen, Kundendokument, Klärungsliste, Glossar, Einstellungen, Freigaben.
- Beides kann dieselbe Anforderung treffen: Zeigt ihr einziger Verweis auf eine alte Revision, ist der Verweis ein Fehler und die
  Anforderung offen, denn ein gültiger Beleg fehlt. So stimmt die Zahl unter „Offen“ immer.
- *Verworfen:* nur nach dem Bericht von OpenFastTrace gliedern. Er unterscheidet nicht nach Ursache.

### 2. Darstellung

- Offene Anforderungen stehen nach dem gruppiert, was fehlt, mit Kurznamen und umbrochen. 60 Zeilen mit demselben Text liest niemand.
- Oberanforderungen behalten ihre Zeile mit Fundstelle und offenen Teilen (`TEI-0005`), stehen aber unter „Offen“.
- Die Fehler stehen zuerst. Das Ergebnis steht in der letzten Zeile, weil im Terminal und im Protokoll der CI das Ende sichtbar ist.
- Eine leere Gruppe entfällt. Ohne beides bleibt es bei „Nachweiskette in Ordnung.“

### 3. Fundstelle

- Zu jeder Zeile der temporären Datei merkt sich die Prüfung, woher sie stammt: der Nachweisdatensatz oder Datei und Zeile des Verweises.
- Was eine andere Prüfung schon mit Fundstelle meldet, etwa eine unbekannte Oberanforderung in `Teil von:` oder eine doppelte Kennung,
  erscheint nicht ein zweites Mal.

### 4. Gegenprobe

- Die Prüfung vergleicht die Zahl der zugeordneten Mängel mit der Zahl aus dem Urteil von OpenFastTrace. Weicht sie ab, ist das ein
  Fehler, der auf den Bericht verweist. So geht auch ein Mangel nicht unter, den die Zuordnung nicht kennt.

### 5. Baseline vor der Umsetzung

1. Die freigegebenen Vorschläge in einem eigenen Pull Request ohne Code archivieren.
2. `pruefen` aufrufen. Offen sind die neuen und geänderten Anforderungen; unter „Fehler“ kommt nichts hinzu, außer Verweisen auf die
   bisherige Revision geänderter Anforderungen (siehe Open Questions).
3. Freigabedokument, Unterschrift, Datensatz und Tag wie bei jeder Freigabe.
4. Umsetzen in weiteren Pull Requests. Die Zahl unter „Offen“ sinkt bis null.

- Bis dahin ist die Prüfung rot, auch auf dem Hauptzweig. Ist sie dort als Pflicht eingestellt, sperrt sie jeden Merge. Der Ablauf sagt
  das vorher; wie das Projekt damit umgeht, entscheidet ein Mensch.
- Die Historie findet den Vorschlag auch dann (geprüft): Sie sucht ihn in dem Stand, der die Anforderung ändert, und das Archivieren tut
  beides zugleich. Der Satz in den Konventionen, der die Umsetzung im selben Pull Request verlangt, wird entsprechend berichtigt.
- Der bisherige Weg bleibt die Regel: Ohne frühe Baseline sind gültige Anforderungen auf dem Hauptzweig nie unbelegt.

## Risks / Trade-offs

- **Eigene Skripte lesen die alte Ausgabe** → Der Rückgabewert bleibt, die Änderungsliste nennt die entfallenen Zeilen.
- **Eine neue Version von OpenFastTrace zählt anders** → Die Gegenprobe meldet es als Fehler, statt zu schweigen.

## Migration Plan

- Nach dem Update einmal `python -m nachweis init` aufrufen und die genannte Zeile der OpenSpec-Regeln übernehmen.

## Open Questions

**Verweise auf eine ältere Revision: Fehler oder offen?** Das Ticket nennt eine veraltete Revision ausdrücklich als Fehler, und so steht es
in diesem Vorschlag. Es sagt aber auch, dass ein Projekt, in dem nur Umsetzung fehlt, keinen Fehler zeigt. Ab der zweiten Baseline geht
beides nicht zusammen: Wird eine bestehende Anforderung geändert und vor der Umsetzung freigegeben, nennt ihr ganzer bisheriger Code noch
die alte Revision, und jeder Verweis stünde unter „Fehler“ (nachgestellt).

- **Empfehlung:** Ältere Revision unter „Offen“, als eigene Zeile mit Datei und Zeile. Es ist noch zu tun, nicht kaputt, und die Prüfung
  bleibt rot. Eine neuere Revision als die gültige bleibt ein Fehler.
- **Wie im Ticket:** Jeder Verweis auf eine andere Revision ist ein Fehler.
