# Proposal

## Why

Das Freigabedokument unterschreibt der Auftraggeber. Beim Gegenlesen vor einer ersten Baseline fielen drei
Stellen auf, an denen es ihn in die Irre führen kann (#10):

1. **Verbote lesen sich wie Zusagen.** Die Aussage einer Anforderung der Stufe `MUST NOT` beschreibt nach den
   Konventionen das verbotene Verhalten, etwa „Das System versendet Erklärungen automatisch.“ Dass es
   verboten ist, steht nur in der Merkmalszeile darüber („Stufe MUST NOT“). Wer sie überliest, unterschreibt
   das Gegenteil dessen, was gemeint ist. Bei `SHOULD NOT` gilt dasselbe.
2. **„Stufe“ ist doppelt belegt.** In vielen Projekten steht „Stufe“ schon für Ausbau- oder Vertragsstufen.
   Die Anforderung selbst nennt die Zeile `Verbindlichkeit:`, das Dokument aber „Stufe“.
3. **Bewusst nicht Übernommenes erreicht den Unterzeichner nicht.** Teile einer Vorgabe des Kundendokuments,
   die bewusst keine Anforderung werden, etwa weil der Auftraggeber sie einer späteren Phase zuordnet, stehen
   heute nur im `proposal.md` eines Änderungsvorschlags. Der Auftraggeber bestätigt mit der Freigabe aber
   gerade den Umfang, also auch, was nicht dazugehört.

Dazu kommt eine Kleinigkeit beim Satz: Ein Szenario kann über einen Seitenumbruch laufen, `WHEN` unten auf der
einen, `THEN` oben auf der nächsten Seite.

## What Changes

- **Verbindlichkeit in Worten vor der Aussage:** Freigabedokument und Prüfzeugnis setzen vor jede Aussage
  fett „Muss:“, „Darf nicht:“, „Soll:“, „Soll nicht:“ oder „Darf:“, die deutsche Bedeutung aus den
  Konventionen. Wer die Aussage liest, liest die Verbindlichkeit mit.
- **„Verbindlichkeit“ statt „Stufe“:** In Merkmalszeile und Übersicht heißt es „Verbindlichkeit MUST“ und
  „Verbindlichkeit“, wie in der Anforderung und schon heute in der Nachweismatrix. Keine Einstellung dafür:
  Ein missverständliches Wort wird ersetzt, nicht wählbar gemacht.
- **Bewusst nicht übernommen:** Der Abschnitt `[kundendokument]` nennt wahlweise mit `nicht_uebernommen` eine
  zweite CSV-Datei mit den Spalten `Kennung`, `Vorgabe` und `Grund`. Das Freigabedokument führt jede Zeile im
  Abschnitt Kundendokument unter „Bewusst nicht übernommen“ auf, bei jeder Baseline, nicht nur bei der ersten.
  `python -m nachweis pruefen` meldet Fehler der Datei und eine Kennung, die nicht in der Liste des
  Kundendokuments steht.
- **Szenarien bleiben zusammen:** Ein Szenario, das auf eine Seite passt, beginnt auf der nächsten Seite,
  statt am Seitenende getrennt zu werden. Das gilt im Freigabedokument und im Prüfzeugnis.

Bewusst nicht:

- **Die Bezeichnung einstellbar machen.** Eine Einstellung für ein Wort verschiebt die Frage in jedes Projekt.
- **„Stufe“ in Konventionen und Spezifikationen ersetzen.** Dort ist es ein eingeführter Fachbegriff für die
  fünf Werte der Zeile `Verbindlichkeit:`, und es liest kein Auftraggeber. Geändert wird, was der Auftraggeber
  liest.
- **Das Feld `stufe` im Bericht `pruefzeugnis.json`.** Ein neuer Name hieße Formatversion 4 für jedes Programm,
  das den Bericht liest, ohne Gewinn für einen Leser.
- **Bewusst nicht Übernommenes im Prüfzeugnis.** Das Prüfzeugnis belegt, was gefordert ist. Was nicht dazugehört,
  hat der Auftraggeber mit der Freigabe bestätigt; das Freigabedokument liegt der Abnahme ohnehin bei.
- **Bewusst nicht Übernommenes ohne Kundendokument.** Ohne Kundendokument gibt es keine Vorgabe, auf die sich
  der Eintrag bezieht. Der Abschnitt hängt an `[kundendokument]`.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `abnahmeunterlagen`: Revision 3 von `ABN-0009` (Verbindlichkeit in Worten vor der Aussage, Bezeichnung
  „Verbindlichkeit“); neu `ABN-0013` (Szenario nicht über einen Seitenumbruch).
- `kundendokument`: neu `KUN-0008` (Datei der nicht übernommenen Vorgaben und ihre Prüfung) und `KUN-0009`
  (Teil „Bewusst nicht übernommen“ im Freigabedokument).

## Impact

- **Code:** Wort vor der Aussage und Umbruchschutz der Szenarien in `satz.wortlaut`, aufgerufen aus
  `dokumente.py` (Freigabedokument) und `pdf.py` (Prüfzeugnis); Bezeichnung in beiden Merkmalszeilen und im
  Spaltenkopf der Übersicht des Prüfzeugnisses; Datei lesen und prüfen in `kundendokument.py` mit Aufruf aus
  `pruefung.py`; Abschnitt im Freigabedokument in `dokumente.py`.
- **Vorlagen:** `nachweis.toml.vorlage` und `nachweis-ohne-code.toml.vorlage` (Schlüssel `nicht_uebernommen`
  als Kommentar), `skill.md.vorlage` (Einstellung), `konventionen.md.vorlage`.
- **Dokumente:** Konventionen (Abschnitt 2 Darstellung der Verbindlichkeit, Abschnitt 13 Datei „Bewusst nicht
  übernommen“), README, CHANGELOG 1.7.0. Das Beispielprojekt bekommt eine Datei mit einer Zeile.
- **Verträglichkeit:** Bestehende Projekte ändern nichts. Wer Text aus den PDF ausliest, findet
  „Verbindlichkeit“ statt „Stufe“. Bericht `pruefzeugnis.json` unverändert in Formatversion 3.
