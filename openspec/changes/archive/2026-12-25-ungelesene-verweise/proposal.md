# Proposal

## Why

Ein falsch geschriebener Verweis im Code fällt ohne Meldung weg, sobald die Anforderung noch einen anderen Beleg hat (#66). Ist
der Test dahinter durchgefallen, kann die Anforderung trotzdem „erfüllt“ sein. Für `::` im Namen ist das seit 1.17.0 behoben, für
alles andere nicht:

- **Schreibfehler:** Von 28 ausprobierten Schreibweisen fallen 18 still weg, etwa ein Leerzeichen im Testnamen, eine fehlende
  Revision, `=>` statt `->` oder eine vergessene Klammer.
- **Ungelesene Dateitypen:** Auch ein richtig geschriebener Verweis zählt nicht, wenn er in einer Datei steht, die weder
  OpenFastTrace noch `nachweis` liest, etwa `.rb`, `.dart` oder `.vue`. Die Einstellung dafür gibt es (`weitere_dateitypen`), aber
  niemand sagt, dass sie nötig ist.
- **Mehrere Anforderungen in einem Verweis:** Die Konventionen erlauben `[utest~start~1->req~a~1, req~b~1]`. In Dateien, die
  `nachweis` selbst liest (Assembler, VHDL, CMake, PowerShell und andere), fällt ein solcher Verweis still weg, ebenso einer mit
  Umlaut im Namen.

## What Changes

- **Jeder gemeinte, aber nicht gelesene Verweis ist ein Befund.** `python -m nachweis pruefen` nennt Datei, Zeile und die richtige
  Schreibweise, bei einem ungelesenen Dateityp die Einstellung, die fehlt.
- **Gemeint** ist ein Verweis, wenn nach einer Klammer eine Nachweisart steht und dahinter eine Anforderung, die es im Projekt
  gibt. Muster wie `[utest~<testname>~1->…]` in Kommentaren melden deshalb nichts.
- **Listen und Umlaute** liest `nachweis` in seinen Dateitypen wie OpenFastTrace in den übrigen.

Bewusst nicht:

- **Falsche Verweise von selbst richtig lesen.** Dann gäbe es viele Schreibweisen für dasselbe, und OpenFastTrace sähe andere
  Verweise als `nachweis`.
- **Weitere Dateitypen von selbst lesen.** Welche Dateien zählen, legt das Projekt fest. Der Befund nennt den Weg.
- **Zwei Fehler auf einmal erkennen,** etwa eine falsch geschriebene Anforderung in einem Verweis ohne Klammer. Ohne bekannte
  Anforderung ist er von einem Muster nicht zu unterscheiden.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `nachweiskette`: Revision 2 von `KET-0015` (jeder ungelesene Verweis statt nur `::`), neu `KET-0016` (Listen und Umlaute).

## Impact

- **Code:** `pruefung.py`: Suche nach gemeinten Verweisen, Abgleich mit dem Bericht von OpenFastTrace, Lesen der eigenen
  Dateitypen. Keine neue Abhängigkeit.
- **Vorlagen:** Konventionen (Abschnitt 4) und Tabelle der Meldungen im Skill.
- **Beispielprojekt:** ein Versuch unter „Ausprobieren“.
- **Verträglichkeit:** Ein Projekt kann nach dem Update einen Befund bekommen, wo die Prüfung bisher schwieg. Ebenso kann ein
  bisher übersehener Verweis in einer Assembler- oder CMake-Datei jetzt zählen, auch mit einem durchgefallenen Test.
- **Version:** 1.17.1.
