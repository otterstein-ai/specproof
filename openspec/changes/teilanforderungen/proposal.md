# Proposal

## Why

Eine Anforderung soll genau eine prüfbare Aussage haben. Viele Vorgaben bestehen aber aus mehreren Teilen, die
zusammengehören (#15): „Das Auto ist in Grautönen lieferbar“ mit hellgrau, blaugrau und dunkelgrau. Heute gibt es
dafür zwei Wege, beide unbefriedigend:

- **Eine Anforderung mit drei Szenarien:** Fehlt ein Farbton, ist die ganze Anforderung „nicht erfüllt“, und man
  sieht nicht, welcher fehlt. Wird ein Farbton gestrichen, steigt die Revision der ganzen Anforderung.
- **Drei unabhängige Anforderungen:** Jede ist für sich prüfbar, aber nichts zeigt, dass sie zusammengehören.
  Kommt ein vierter Farbton dazu, merkt niemand, dass die Zerlegung zu prüfen ist.

Teilanforderungen ändern, wie Anforderungen geschrieben werden. Sie sollen deshalb verfügbar sein, bevor ein
Projekt seine erste Baseline freigibt: Eine Zerlegung danach kostet neue Revisionen und erscheint im nächsten
Freigabedokument als Änderung.

## What Changes

- **Feldzeile `Teil von:`** (entschieden am 17.12.2026): Eine Teilanforderung nennt ihre Oberanforderung in einer
  festen Feldzeile mit genau einer Kennung samt Revision – kein Freitext, lesbar für Prüfung, Skripte und
  KI-Assistenten. Beide sind normale Anforderungen mit eigener, fester Kennung.
- **Oberanforderung mit `Needs: req`:** Sie wird durch ihre Teile belegt, wahlweise zusätzlich durch eigene Belege,
  etwa einen Test „genau diese drei Farbtöne, kein weiterer“.
- **Prüfung in `python -m nachweis pruefen`:** Format der Zeile, unbekannte Oberanforderung, Oberanforderung in
  einer anderen Spezifikation oder mit anderer Sichtbarkeit, Kreis, `req` ohne Teile und Teile ohne `req`, eine
  Zeile `Covers:`. Steigt die Revision der Oberanforderung, scheitert die Prüfung, bis jeder Teil auf die neue
  Revision zeigt: Die Zerlegung wird bei jeder Bedeutungsänderung neu angesehen.
- **Nachweiskette über OpenFastTrace:** `nachweis` übergibt die Zeile `Teil von:` als Abdeckung einer Anforderung
  durch eine Anforderung. OpenFastTrace 4.12.1 kann das von Haus aus, ohne eigenen Artefakttyp (design.md,
  Entscheidung 2, mit Versuch). Die Kennung der Oberanforderung bleibt `req~…`.
- **Ergebnis der Oberanforderung:** das ungünstigste ihrer Teile und eigenen Belege. Ein optionaler oder begründet
  nicht umgesetzter Teil hält sie nicht offen.
- **Darstellung:** Freigabedokument und Prüfzeugnis zeigen die Teile eingerückt unter ihrer Oberanforderung mit
  Gliederungsnummer (3, 3.1, 3.2); die Nummer ist nur Anzeige, die Kennung bleibt fest. Die Nachweismatrix zeigt
  die Gliederungsnummer in der PDF und bekommt in der CSV hinten die Spalte „Teil von“.
- **Geänderte Zerlegung sichtbar:** Gewinnt oder verliert eine Oberanforderung Teile, ohne dass ihre Revision
  steigt, führt das Freigabedokument sie unter „Text geändert, Revision gleich“.
- **Bericht `pruefzeugnis.json` in Formatversion 4** mit dem Feld `teil_von` je Anforderung; `sichte` liest die
  Formatversionen 1 bis 4.
- **Skill und Konventionen:** wann zerlegen, wie schreiben, was nach einer neuen Revision der Oberanforderung zu
  tun ist; empfohlen höchstens drei Ebenen.
- **Freiwillig:** Ohne Zeile `Teil von:` bleibt alles wie heute, außer dem Feld `teil_von` (`null`) im Bericht.

Bewusst nicht:

- **Gliederungsnummer als Kennung.** Nummern wie 2.3.2.1 verschieben sich, sobald ein Teil eingefügt wird; eine
  Kennung darf sich nie ändern.
- **Vererbung der Kundenkennung.** Die Gliederung im Dokument des Auftraggebers bleibt Sache der Zeile
  `Kundenkennung:`: Die Oberanforderung trägt `2.3.2`, ihre Teile auf Wunsch `2.3.2.1` bis `2.3.2.3`.
- **Teile über Spezifikationen hinweg.** Teil und Oberanforderung stehen in derselben `spec.md`; ein
  Änderungsvorschlag ändert dann beide zusammen.
- **Eine Grenze der Tiefe im Werkzeug.** Die Konventionen empfehlen höchstens drei Ebenen.

## Capabilities

### New Capabilities

- `teilanforderungen`: neu `TEI-0001` bis `TEI-0009` – Feldzeile, Prüfung der Zerlegung, Revision im Verweis,
  Nachweisart der Oberanforderung, Übergabe an OpenFastTrace, Ergebnis, Darstellung, geänderte Zerlegung im
  Freigabedokument, Skill und Konventionen.

### Modified Capabilities

- `pruefzeugnis`: `PRZ-0001` Revision 5 (Formatversion 4, Feld `teil_von`), `PRZ-0004` Revision 5 (`sichte`
  liest die Formatversionen 1 bis 4).
- `nachweismatrix`: `MAT-0006` Revision 7 (Spalte „Teil von“ hinten in der CSV, Gliederungsnummer in der PDF).

## Impact

- **Code:** `kennungen.py` (Feldzeile lesen, die Kennung darin nicht als eigene zählen, Prüfungen), `pruefung.py`
  (temporäre Kopie der Spezifikationen für OpenFastTrace, Fundstellen zurückführen, Ausnahmen über die
  Oberanforderung hinweg), `matrix.py` (Ergebnis der Oberanforderung), `ausgabe.py` (Spalte, Reihenfolge,
  Gliederungsnummer), `pruefzeugnis.py` (Formatversion 4, `sichte`), `dokumente.py` und `pdf.py` (Einrückung,
  Gliederungsnummer, Verweise), `aenderungen.py` (geänderte Zerlegung), `satz.py` (Nachweisart `req`).
- **Vorlagen:** `skill.md.vorlage`, `konventionen.md.vorlage`.
- **Dokumente:** Konventionen (Abschnitt 2 Feldzeile, Abschnitt 3 Revision, Bericht, Matrix, neuer Abschnitt
  Teilanforderungen), README, CHANGELOG 1.9.0. Das Beispielprojekt bekommt eine Oberanforderung mit zwei Teilen.
- **Dieses Repository:** Legende um `TEI = "Teilanforderungen"` ergänzt.
- **Verträglichkeit:** Nebenversion. Bestehende Projekte ändern nichts. Programme, die den Bericht streng auf
  Formatversion 3 prüfen, brauchen eine Anpassung; die Felder der Version 3 bleiben gleich, wie beim Schritt auf 3
  in 1.6.0. Die neue CSV-Spalte steht hinten.
- **Reihenfolge:** Dieser Vorschlag setzt auf `main` mit 1.6.0 auf und berührt keine Anforderung, die 1.7.0 (#13)
  oder 1.8.0 (#16) ändern. Umgesetzt und archiviert wird er nach 1.8.0.
