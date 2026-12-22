# Proposal

## Why

Das Beispielprojekt ist die Stelle, an der jemand nachsieht, wie etwas geht. Es soll deshalb immer zeigen, was mit
`nachweis` möglich ist (entschieden am 22.12.2026). Heute zeigt es nur einen Teil. Es fehlen:

- **Stufen:** `MUST NOT` und `SHOULD NOT`
- **Nachweisarten:** `itest`, `negtest`, `demo`, `anal` und `req`
- **Feldzeilen:** `Teil von:` und `Sichtbarkeit:`
- **Manuelle Nachweise:** ein Verlauf, also eine nicht bestandene Messung mit späterer Nachbesserung
- **Klärungsliste:** die Arten Widerspruch und Zulieferung, der Status `entfällt`
- **Einstellungen:** Kopf- und Fußzeile, der Abschnitt `[pruefzeugnis]`, `weitere_dateitypen`, `berichte`
- **Befehle:** mehrere stehen nicht in der Anleitung, etwa `validiere` und `kennung`

Zwei Ursachen: `EIN-0007` legt das Beispiel auf genau sechs Anforderungen fest. Die in 1.9.0 geplante Oberanforderung
mit zwei Teilen ließ sich deshalb nicht ergänzen. Und nichts fällt auf, wenn eine neue Möglichkeit im Beispiel fehlt.

## What Changes

- **Keine feste Zahl mehr:** `EIN-0007` beschreibt, was das Beispiel enthält, statt Anforderungen zu zählen.
- **Das Beispiel wird vollständig:** sieben weitere Anforderungen, darunter eine Statusleuchte als Oberanforderung mit
  zwei Teilen, zwei Verbote und eine interne Anforderung, dazu die fehlenden Nachweise, Klärungen und Einstellungen.
- **Es bleibt vollständig:** Neu `EIN-0019`. Ein Test leitet aus dem Werkzeug ab, was möglich ist, und schlägt fehl,
  sobald etwas davon im Beispiel fehlt. Wer eine neue Feldzeile, Einstellung oder einen neuen Befehl baut, ergänzt also
  im selben PR das Beispiel.
- **Was nicht in einen abnahmefähigen Stand passt,** steht in der Anleitung des Beispiels unter „Ausprobieren“, etwa die
  Ergebnisse „nicht erfüllt“ und „nicht geprüft“.

Bewusst nicht:

- **Alte Schreibweise** (`SHALL` im Satz) und die Zeile `Covers:`. Die eine gilt nur noch für bestehende Projekte, die
  andere ist ein Befund.
- **Optionen der Befehle** wie `--ausgabe` oder `--wurzel`. Sie stehen in der Hilfe jedes Befehls; jede im Beispiel zu
  zeigen, machte die Anleitung unlesbar.
- **Jede Kombination,** etwa eine Zerlegung über drei Ebenen. Das Beispiel zeigt jede Möglichkeit einmal; die Regeln
  dazu stehen in den Konventionen.
- **Ein zweites Beispiel** für Projekte ohne Software oder in einer anderen Sprache.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `einbindung`: Revision 7 von `EIN-0007` (Inhalt statt Anzahl); neu `EIN-0019` (das Beispiel zeigt jede Möglichkeit).

## Impact

- **Beispielprojekt:** Spezifikation, Code, Tests, Nachweise, Klärungsliste, `nachweis.toml` und Anleitung.
- **Tests:** `tests/test_beispiel.py` ohne feste Anzahl; neuer Test für `EIN-0019`.
- **Code des Werkzeugs:** höchstens eine Liste der Feldzeilen in `kennungen.py`, aus der der Test sie abliest. Kein
  Verhalten ändert sich.
- **Dokumente:** README (Absatz zum Beispielprojekt), CHANGELOG.
- **Verträglichkeit:** Für Projekte, die `nachweis` benutzen, ändert sich nichts. Das Beispiel gehört nicht zum Paket.
- **Reihenfolge:** Umgesetzt nach 1.9.0 und vor 1.10.0, als eigener PR ohne eigenes Release; der Eintrag im CHANGELOG
  steht unter 1.10.0. Änderungsgrund (1.10.0), Historie (1.11.0) und Ordner (1.12.0) ergänzen das Beispiel danach
  jeweils selbst, weil sonst der neue Test fehlschlägt.
