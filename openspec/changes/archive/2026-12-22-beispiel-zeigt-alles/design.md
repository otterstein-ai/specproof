# Design

## Context

Das Beispiel ist ein eigenes kleines Projekt unter `beispiel/`. `tests/test_beispiel.py` spielt seine Anleitung in einem
frischen Git-Repository durch, bis zur Abnahme und zum Mutationslauf. Die Zahl sechs steht an drei Stellen: in
`EIN-0007`, in den Tests und in der Anleitung.

Für den Skill gibt es schon Tests derselben Art: Sie lesen die Befehle aus der Kommandozeile und die Einstellungen aus
den Vorlagen und schlagen fehl, wenn einer im Skill fehlt (`EIN-0010`, `EIN-0017`).

## Goals / Non-Goals

**Goals**

- Wer wissen will, wie eine Möglichkeit aussieht, findet sie im Beispiel, und zwar funktionierend.
- Eine neue Möglichkeit kann nicht ausgeliefert werden, ohne dass das Beispiel sie zeigt.
- Das Beispiel bleibt abnahmefähig und überschaubar.

**Non-Goals**

- Alte Schreibweise, Optionen der Befehle, Kombinationen, ein zweites Beispiel (proposal.md).

## Decisions

### 1. Was dazukommt

| Kennung | Titel | Stufe | Needs | zeigt |
|---|---|---|---|---|
| `USE-0002` | Statusleuchte | `MUST` | `req` | Oberanforderung |
| `USE-0003` | Grün im Normalbetrieb | `MUST` | `impl, utest` | Teil von `USE-0002` |
| `USE-0004` | Rot bei Alarm | `MUST` | `impl, itest` | Teil von `USE-0002`, Integrationstest vom Sensor bis zur Leuchte |
| `SEC-0001` | Keine Messwerte an fremde Geräte | `MUST NOT` | `impl, negtest` | Verbot mit Negativtest |
| `USE-0005` | Kein Blenden im Dunkeln | `SHOULD NOT` | `demo` | Demonstration |
| `REL-0001` | Messwerte von 30 Tagen | `MUST` | `anal` | Analyse als Beleg, nicht als Begründung |
| `MNT-0001` | Grenzwert an einer Stelle | `MUST` | `insp` | `Sichtbarkeit: intern` |

Damit hat jeder der neun Bereiche der Standardlegende mindestens eine Anforderung. Dazu kommen:

- *Verlauf:* eine Messung zu `FNC-0001` vor dem Abgleich, nicht bestanden, einen Tag vor der bestandenen.
- *Klärungsliste:* ein geklärter Widerspruch und eine entfallene Zulieferung. Beide ohne Datum als Frist, sonst wäre der
  Punkt irgendwann überfällig und der Test hinge vom Kalender ab.
- *Einstellungen:* `kopfzeile`, `fusszeile` und der Abschnitt `[pruefzeugnis]` mit den Vorgaben.

Erprobt am 22.12.2026 mit dem Stand von 1.9.0, außerhalb des Repositorys: 13 Anforderungen, 11 erfüllt, eine begründet
nicht umgesetzt, eine optional; `ci` endet mit 0, mutmut läuft durch, und mit `interne = false` fehlt `MNT-0001` im
Prüfzeugnis.

### 2. Inhalt statt Anzahl in `EIN-0007`

Das Szenario „Inhalt des Beispiels“ nennt die besonderen Fälle, die der Ablauf braucht (Oberanforderung mit zwei
Teilen, begründete Abweichung, ohne Umsetzung, intern, Bestandteil), aber keine Gesamtzahl. Der Test bestimmt die erwartete
Zusammenfassung aus der Spezifikation des Beispiels, statt sie als Text zu wiederholen: jede Anforderung erfüllt, außer
den ausdrücklich genannten.

*Verworfen:* die Zahl auf 13 erhöhen. Der nächste Vorschlag liefe in dieselbe Sperre.

### 3. Der Test leitet die Liste aus dem Werkzeug ab

| Möglichkeit | Quelle | wo im Beispiel |
|---|---|---|
| Stufe | `kennungen.STUFEN` | Spezifikation |
| Nachweisart | `matrix.METHODEN` und `matrix.OHNE_BELEG` | Spezifikation |
| Feldzeile | eine Liste in `kennungen.py`, ohne `Covers:` | Spezifikation oder „Ausprobieren“ |
| Methode, Urteil | `manuell.METHODEN`, `manuell.URTEILE` | `nachweise/` |
| Ergebnis | `matrix.ERGEBNISSE` | abgeschlossene im erzeugten Stand, offene unter „Ausprobieren“ |
| Klärung: Art, Status | `klaerungen.ARTEN`, `klaerungen.STATUS` | Klärungsliste |
| Einstellung | Schlüssel der Vorlagen, wie im Test für den Skill | `nachweis.toml` |
| Befehl | Kommandozeile, wie im Test für den Skill | Anleitung |

Die Meldung nennt, was fehlt und wo es hingehört. Je Quelle gibt es eine Gegenprobe mit einem erfundenen Eintrag; ohne
sie bliebe unbemerkt, wenn der Test nichts mehr prüft.

*Verworfen:* eine Regel nur in `AGENTS.md`. Sie hätte die heutigen Lücken nicht verhindert.

### 4. Was im abnahmefähigen Stand nicht geht

- *Ergebnisse „nicht erfüllt“ und „nicht geprüft“:* als Versuch unter „Ausprobieren“, wie heute.
- *Einstellungen, die hier nichts bewirken:* `berichte` (für StrykerJS und Mull, das Beispiel nutzt mutmut) und
  `weitere_dateitypen` stehen mit leerem Wert da, darüber als Kommentar, wofür sie sind.
- *`interne = false`:* ein Versuch unter „Ausprobieren“. Im Beispiel gilt die Vorgabe `true`, damit das Prüfzeugnis
  vollständig ist.
- *Feldzeilen, die erst ab der zweiten Baseline wirken,* wie `Änderungsgrund:` aus 1.10.0: ebenfalls ein Versuch.

### 5. Verbote trotz offener Schreibweise (#23)

#23 fragt, ob Verbote besser als `MUST` mit Bedingung geschrieben werden. Das ist nicht entschieden, und `MUST NOT` bleibt
in jedem Fall möglich. Das Beispiel zeigt deshalb beide Verbotsstufen nach den heutigen Konventionen. Ändert #23 die
Empfehlung, ändert es auch die Erklärung im Beispiel.

### 6. Anleitung

Die Tabelle am Anfang bekommt die sieben Zeilen und eine Spalte „zeigt“. Eine neue Tabelle „Befehle“ nennt jeden Befehl
mit seinem Zweck und verweist auf den Schritt, der ihn benutzt. Befehle ohne eigenen Schritt (`init`, `oft`) stehen dort
mit dem Grund. Der Ablauf in sechs Schritten bleibt gleich.

### 7. Version

Das Beispiel gehört nicht zum Paket, und am Werkzeug ändert sich kein Verhalten. Ein eigenes Release brächte Projekten
nichts; die Änderung erscheint mit 1.10.0.

## Risks / Trade-offs

- **Das Beispiel wächst** von 6 auf 13 Anforderungen. Für den Einstieg ist es damit weniger knapp. Die Spalte „zeigt“
  führt den Leser zur gesuchten Stelle.
- **Mehr Arbeit je neuer Möglichkeit:** Jeder künftige PR mit einer Einstellung oder Feldzeile ändert auch das Beispiel.
  Das ist gewollt.
- **Der Test sieht nur, dass etwas vorkommt,** nicht, ob es gut erklärt ist. Das bleibt Sache der Durchsicht.

## Open Questions

Keine.
