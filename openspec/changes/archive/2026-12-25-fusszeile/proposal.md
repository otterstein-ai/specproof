# Proposal

## Why

Die Fußzeile ist eine einzige Zeile, und ihr Inhalt kann beliebig lang werden (#72):

- **Prüfzeugnis:** Hängen viele Tags am geprüften Commit, läuft die Zeile in die Seitenzahl, ab vier Tags wie `geraet-0/v1.0.0`
  oder acht wie `v1.0.0`. Bei sechs langen Tags ist die Seitenzahl unlesbar, und die Dokument-ID läuft über den Blattrand hinaus.
- **Klärungsliste, Änderungsprotokoll und Nachweismatrix** trifft es ebenso, nur bei mehr Tags.
- **Freigabedokument und Abnahmeprotokoll** weichen seit 1.17.2 aus: Tags entfallen, die Schrift wird kleiner, zuletzt endet der Name
  der Baseline mit „…“.
- **Vergleich:** Ein Name über 45 Zeichen wird gekürzt, und ohne Bindestrich darin bleibt nur „…“ übrig.

Die Tags braucht dort niemand. Der Commit führt zum genauen Stand im Repository, und die erste Seite nennt jeden Tag.

## What Changes

- **Keine Tags in der Fußzeile,** in keinem Dokument:

  ```text
  Baseline baseline/1.0 · erstellt 05.12.2026, 14:43 Uhr · Commit 222222222222          Seite 2 von 9
  Commit 222222222222 · Dokument-ID f552fafe168c                                        Seite 2 von 7
  ```

- **Mehrere Zeilen, wenn eine nicht reicht.** Nichts wird mehr gekürzt oder kleiner gesetzt:

  ```text
  ENTWURF  Baseline baseline/temperaturlogger-kunde-muster-gmbh-2027-nachtrag-2         Seite 2 von 9
           erstellt 05.12.2026, 14:43 Uhr · Commit 222222222222
  ```

- **Ebenso im Vergleich:** Er nennt die Namen beider Stände ganz.

Bewusst nicht:

- **Der Entwurfsvermerk bleibt unten,** obwohl er ab Seite 2 auch oben steht. Er ist kurz, und ein übersehener Entwurf wäre teuer.
- **Eigene Kopf- und Fußzeile aus `nachweis.toml`** bleiben je eine Zeile mit höchstens 100 Zeichen.
- **Tags auf der ersten Seite, im Text und im Bericht** bleiben, wie sie sind.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `abnahmeunterlagen`: neu `ABN-0025` (Fußzeile vollständig und ohne Tags); Revision 2 von `ABN-0024` (die Regel zum Kürzen entfällt).
- `pruefzeugnis`: Revision 5 von `PRZ-0005` (die Fußzeile nennt den Commit, nicht mehr den Tag).

## Impact

- **Code:** `satz.py` (Fußzeile aus Angaben statt aus einem Text, Umbruch, unterer Rand), `vergleichsdokument.py` (Namen ungekürzt).
- **Vorlagen:** Konventionen zur Fußzeile, an zwei Stellen.
- **Beispielprojekt:** zeigt es ohne Änderung in seinen Dokumenten.
- **Referenztests:** Es ändern sich nur Fußzeilen. An einem Versuch geprüft; kein Seitenumbruch verschiebt sich.
- **Verträglichkeit:** Kein Befehl, keine Einstellung und kein Bericht ändert sich. Schon erzeugte Dokumente bleiben, wie sie sind.
- **Version:** 1.17.3, nach #67.
