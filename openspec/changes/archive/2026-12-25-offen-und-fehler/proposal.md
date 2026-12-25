# Proposal

## Why

Wer eine Baseline freigibt, bevor sie umgesetzt ist, sieht der Prüfung nicht an, ob nur Umsetzung fehlt oder ob etwas kaputt ist (#75).

Gemessen mit 1.17.3 an einem Projekt mit 66 Anforderungen, davon 2 umgesetzt: `pruefen` meldet dieselben drei Befunde, ob ein Verweis
auf eine Anforderung zeigt, die es nicht gibt, oder nicht. Der echte Fehler steht nur als eine Zeile im Bericht von OpenFastTrace
zwischen über 60 Lücken. Die Prüfung übernimmt von dort nur das Gesamturteil.

Dazu kommt: Skill, Konventionen und OpenSpec-Regeln verlangen, einen Vorschlag im selben Pull Request zu archivieren, der ihn umsetzt.
Wer so arbeitet, bekommt in der ersten Baseline nur, was schon umgesetzt ist.

## What Changes

- **`pruefen` trennt Fehler von offenen Anforderungen,** und die letzte Zeile fasst beides zusammen. Für ein Projekt wie im Ticket, mit
  einem Verweis ins Leere, etwa so:

  ```text
  Fehler (1):
    - src/alarm.py:14: Verweis auf req~FNC-0190~1 – diese Anforderung gibt es nicht

  Offen (64 von 66 Anforderungen):
    - ohne impl, utest (62): FNC-0001, FNC-0002, FNC-0003, …
    - openspec/specs/alarm/spec.md:9: Oberanforderung FNC-0100 ist nicht vollständig belegt; offen: Teil FNC-0002 (ohne impl, utest), …
    - openspec/specs/alarm/spec.md:22: Oberanforderung FNC-0200 ist nicht vollständig belegt; offen: Teil FNC-0001 (ohne impl, utest), …

  Ergebnis: 1 Fehler, 64 Anforderungen offen
  ```

  Fehlt nur Umsetzung, entfällt die erste Gruppe, und die letzte Zeile lautet `Ergebnis: kein Fehler, 64 Anforderungen offen`.
  Die Ausgabe nennt alle Kennungen; hier sind sie gekürzt.

- **Jeder fehlerhafte Verweis ist ein eigener Fehler mit Datei und Zeile:**

  | Fall | Meldung |
  |---|---|
  | Anforderung gibt es nicht | `Verweis auf req~FNC-0190~1 – diese Anforderung gibt es nicht` |
  | andere Revision | `Verweis auf req~SAF-0002~1 – gültig ist Revision 2` |
  | Nachweisart nicht verlangt | `Verweis auf req~SAF-0003~1 – die Anforderung verlangt „itest“ nicht` |
  | Name doppelt | `Der Name „test_alarm“ steht in mehreren Verweisen, auch in tests/test_b.py:1` |

- **Rot bleibt rot:** Offene Anforderungen führen weiter zum Rückgabewert 1.
- **Neuer Ablauf „Baseline vor der Umsetzung“** im Skill. Konventionen und OpenSpec-Regeln nennen ihn als zweiten Weg, damit sich die
  Anleitungen nicht widersprechen.

Bewusst nicht:

- **Der Bericht von OpenFastTrace** steht weiter ungekürzt darüber. Er zeigt die Einzelheiten, das Ergebnis steht am Ende.
- **Hinweise,** etwa zu verstrichenen Fristen, bleiben Hinweise.
- **Matrix, Abnahmeprotokoll und Prüfzeugnis** ändern sich nicht. Sie nennen offene Anforderungen schon getrennt.
- **Kein Schalter, der offene Anforderungen durchgehen lässt.** Das Ticket schließt ihn aus.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `nachweiskette`: neu `KET-0017` (Fehler und offene Anforderungen getrennt) und `KET-0018` (fehlerhafter Verweis mit Fundstelle);
  `KET-0006` umformuliert, Revision gleich: „schlägt fehl“ statt „endet mit einem Fehler“, weil „Fehler“ jetzt eine der beiden Gruppen
  heißt.
- `einbindung`: neu `EIN-0020` (Ablauf „Baseline vor der Umsetzung“).

## Impact

- **Code:** `oft.py` (Ziele der Verweise aus dem Bericht lesen), `pruefung.py` (Mängel zuordnen), `__main__.py` (Ausgabe).
- **Vorlagen:** Skill (neuer Ablauf, Tabelle der Meldungen), Konventionen, OpenSpec-Regeln.
- **Bestehende Projekte:** `python -m nachweis init` nennt die neue Zeile der OpenSpec-Regeln zum Übernehmen, wie bei jeder Änderung daran.
- **Beispielprojekt:** Sein Stand ist vollständig umgesetzt. Beide Gruppen kommen deshalb in seine Anleitung unter „Ausprobieren“.
- **Verträglichkeit:** Rückgabewerte bleiben. Die Zeilen „N Befund(e):“ und „OpenFastTrace meldet Lücken in der Nachweiskette“ entfallen;
  wer die Ausgabe mit einem eigenen Skript auswertet, muss es anpassen.
- **Version:** 1.18.0.
