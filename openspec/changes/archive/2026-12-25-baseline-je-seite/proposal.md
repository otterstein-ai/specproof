# Proposal

## Why

Der Auftraggeber unterschreibt das Freigabedokument für eine bestimmte Baseline. Welche das ist und wann das Dokument erzeugt wurde,
steht nur auf der ersten Seite (#67). Ab Seite 2 nennt die Fußzeile Tag, Commit und Seitenzahl:

```text
v1.0.0 · Commit 222222222222                                    Seite 2 von 9
```

Eine einzelne Seite, als Ausdruck, Scan oder Anhang einer Mail, lässt sich damit nicht sicher zuordnen. Zwei Ausfertigungen
desselben Commits, etwa für zwei Baseline-Namen oder von verschiedenen Tagen, sind ab Seite 2 nicht zu unterscheiden.

## What Changes

- **Fußzeile jeder Seite des Freigabedokuments** mit Baseline und Zeitpunkt:

  ```text
  Baseline baseline/1.0 · erstellt 05.12.2026, 14:43 Uhr · v1.0.0 · Commit 222222222222       Seite 2 von 9
  ```

- **Ebenso im Abnahmeprotokoll.** Auch dieses Dokument wird unterschrieben, und dort gilt dasselbe. Ohne Baseline steht dort „keine
  Baseline“.
- **Bei wenig Platz** entfallen zuerst die Tags. Sie stehen weiter auf der ersten Seite.

Bewusst nicht:

- **Nachweismatrix, Klärungsliste, Änderungsprotokoll und Vergleich.** Sie werden nicht unterschrieben. Das lässt sich später ändern.
- **Prüfzeugnis.** Es trägt auf jeder Seite seine Dokument-ID, und die ist genauer als Baseline und Zeitpunkt.
- **Eine Dokument-ID auch für das Freigabedokument.** Sie bräuchte einen Bericht, aus dem sie sich berechnen lässt, wie beim
  Prüfzeugnis. Baseline und Zeitpunkt kann ein Mensch ohne Werkzeug lesen.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `abnahmeunterlagen`: neu `ABN-0024` (Baseline und Zeitpunkt auf jeder Seite).

## Impact

- **Code:** `dokumente.py` (Text der Fußzeile für beide Dokumente), `satz.py` (Text an den Platz anpassen).
- **Vorlagen:** ein Satz in den Konventionen zum Freigabedokument.
- **Beispielprojekt:** zeigt es ohne Änderung in seinen Dokumenten.
- **Referenztests:** Die Vorlagen von Freigabedokument und Abnahmeprotokoll ändern sich in dieser Zeile, sonst nichts.
- **Verträglichkeit:** Kein Befehl und keine Einstellung ändert sich. Schon unterschriebene Dokumente bleiben, wie sie sind.
- **Version:** 1.17.2, nach #66.
