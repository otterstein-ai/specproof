# Versionen

Alle wesentlichen Änderungen an `nachweis`. Versionen folgen [Semantic Versioning](https://semver.org/lang/de/).
Die Version steht nur in `src/nachweis/__init__.py`; ein Release ist der Tag `vX.Y.Z` auf dem Merge-Commit.

## 1.18.1 – 2026-12-25

- **Absturz behoben (#78):** `python -m nachweis pruefen` brach mit `AttributeError: 'NoneType' object has no attribute 'end'` ab, wenn
  in einer Quelldatei nach einer Klammer rund 1000 Leerzeichen und dann eine Nachweisart wie `impl` standen, am ehesten in erzeugtem
  Code. Betroffen sind 1.17.1 bis 1.18.0. Solche Stellen übergeht die Prüfung jetzt.
- Befehle, Einstellungen, Skill und Konventionen bleiben, wie sie sind.

## 1.18.0 – 2026-12-25

- **Fehler und offene Anforderungen getrennt (#75):** `python -m nachweis pruefen` zeigt jetzt auf einen Blick, ob nur Umsetzung fehlt
  oder ob etwas kaputt ist. Anforderungen ohne Umsetzung oder Beleg stehen unter „Offen“, alles andere unter „Fehler“, und die letzte
  Zeile fasst zusammen, etwa `Ergebnis: 1 Fehler, 64 Anforderungen offen`. Beides endet weiter mit dem Rückgabewert 1.
- **Jeder fehlerhafte Verweis mit Datei und Zeile:** Ein Verweis auf eine Anforderung oder Revision, die nicht gilt, eine nicht verlangte
  Nachweisart und ein doppelter Testname sind je ein eigener Fehler. Bisher standen sie nur im Bericht von OpenFastTrace, zwischen
  allen Lücken.
- **Neuer Ablauf „Baseline vor der Umsetzung“** in Skill und Konventionen: Der Auftraggeber kann freigeben, was erst noch gebaut wird.
  Bis alles umgesetzt ist, bleibt die Prüfung rot.
- **Ausgabe geändert:** Die Zeilen „N Befund(e):“ und „OpenFastTrace meldet Lücken in der Nachweiskette“ gibt es nicht mehr. Wer die
  Ausgabe mit einem eigenen Skript auswertet, muss es anpassen.
- **Nach dem Update einmal `python -m nachweis init` aufrufen,** damit das Projekt Skill und Konventionen bekommt, und die neue Zeile
  der OpenSpec-Regeln übernehmen, die `init` nennt.

## 1.17.3 – 2026-12-25

- **Fußzeile läuft nicht mehr über (#72, behoben):** Hingen viele Tags am geprüften Commit, lief im Prüfzeugnis die Fußzeile in die
  Seitenzahl und über den Blattrand, bei noch mehr Tags auch in Klärungsliste, Änderungsprotokoll und Nachweismatrix. Die Fußzeile
  nennt jetzt in keinem Dokument mehr Tags. Der Commit führt zum genauen Stand, und die erste Seite nennt weiter alle Tags.
- **Mehrere Zeilen statt Kürzen:** Passt ein langer Name nicht in die Fußzeile, bekommt sie eine weitere Zeile. Die kleinere Schrift und
  das „…“ aus 1.17.2 entfallen. Auch der Vergleich nennt beide Stände ganz; bisher blieb von manchem langen Namen nur „…“ übrig.
- Befehle, Einstellungen und der Bericht bleiben, wie sie sind. **Nach dem Update einmal `python -m nachweis init` aufrufen,**
  damit das Projekt die neuen Konventionen bekommt.

## 1.17.2 – 2026-12-25

- **Baseline und Zeitpunkt auf jeder Seite (#67):** Die Fußzeile von Freigabedokument und Abnahmeprotokoll nennt jetzt neben
  Commit und Seitenzahl auch die Baseline und wann das Dokument erzeugt wurde. Bisher stand beides nur auf der ersten Seite, und
  ein einzelnes Blatt, etwa ein Scan, ließ sich nicht sicher zuordnen.
- **Bei wenig Platz** entfallen dort zuerst die Tags, dann wird die Schrift kleiner, zuletzt endet der Name der Baseline mit „…“.
  Die erste Seite nennt weiter alles vollständig. Bisher liefen viele Tags in die Seitenzahl.
- Alle übrigen Dokumente bleiben, wie sie sind, ebenso schon unterschriebene. **Nach dem Update einmal
  `python -m nachweis init` aufrufen,** damit das Projekt die neuen Konventionen bekommt.

## 1.17.1 – 2026-12-25

- **Kein Verweis fällt still weg (#66, behoben):** Ein Schreibfehler im Verweis, etwa ein Leerzeichen im Testnamen, eine fehlende
  Revision, `=>` statt `->` oder eine vergessene Klammer, blieb bisher ohne Meldung, sobald die Anforderung noch einen anderen
  Beleg hatte. War der Test dahinter durchgefallen, konnte sie trotzdem „erfüllt“ sein. `python -m nachweis pruefen` nennt jetzt
  Datei, Zeile und die richtige Schreibweise. **Ein Projekt mit einem solchen Verweis besteht die Prüfung erst wieder, wenn er
  berichtigt ist.**
- **Ungelesene Dateitypen:** Steht ein Verweis in einer Datei, die weder OpenFastTrace noch `nachweis` liest, etwa `.rb`, `.dart`
  oder `.vue`, meldet die Prüfung ihn und nennt die Einstellung `weitere_dateitypen`, mit der er zählt.
- **Mehrere Anforderungen in einem Verweis und Umlaute im Namen** gehen jetzt auch in den Dateien, die `nachweis` selbst liest
  (Assembler, VHDL, CMake, PowerShell und andere). Bisher fiel ein solcher Verweis still weg. Zählt er jetzt, zählt auch ein
  durchgefallener Test dahinter.
- Muster mit Platzhaltern wie `<testname>` und die Dokumentation (`.md`, `.txt`, `.rst`) bleiben ohne Befund. **Nach dem Update
  einmal `python -m nachweis init` aufrufen,** damit das Projekt den neuen Skill und die neuen Konventionen bekommt.

## 1.17.0 – 2026-12-24

- **Rust-Tests in Modulen (#49):** Ein Verweis trifft jetzt auch Tests, die cargo-nextest als `tests::alarm_ueber_28_grad`
  schreibt. Er nennt die Funktion allein oder so viel vom Weg davor, wie nötig ist, mit Punkten: `start.gleicher_name`. Passen
  mehrere Tests, ist er wie bisher „mehrdeutig“, und die Matrix nennt die Gruppen so, wie man sie in den Verweis schreibt. Das
  kann auch einen Verweis treffen, der bisher galt, wenn ein Test gleichen Namens in einem Modul steht: dann den Weg mitnennen.
- **Verweis mit `::` ist ein Befund (behoben):** Bisher fiel er ohne Meldung weg. Hatte die Anforderung einen zweiten,
  bestandenen Test, stand sie als „erfüllt“ in der Matrix, auch wenn der erste durchgefallen war. `python -m nachweis pruefen`
  nennt jetzt Datei, Zeile und die richtige Schreibweise. **Ein Projekt mit einem solchen Verweis besteht die Prüfung erst wieder,
  wenn er mit Punkten geschrieben ist.**
- **Parametrisierte Tests mit rstest** zählen gemeinsam unter ihrer Funktion, das schlechteste Ergebnis gilt. Fehlt eine Nummer,
  weil cargo-nextest ausgelassene Tests nicht nennt, gilt der Test als übersprungen.
- **Datum vom einzelnen Test,** wenn der Bericht es dort nennt, sonst wie bisher das der Suite darüber.
- Für pytest, GoogleTest und die Mutationswerkzeuge bleibt die Zuordnung, wie sie ist. **Nach dem Update einmal
  `python -m nachweis init` aufrufen,** damit das Projekt den neuen Skill und die neuen Konventionen bekommt.

## 1.16.0 – 2026-12-24

- **Vergleich zweier Stände (#60):** `python -m nachweis vergleich [VON] [BIS]` schreibt `ausgabe/vergleich.pdf`: alle
  Anforderungen im Wortlaut, Entferntes rot und durchgestrichen, Neues grün und unterstrichen, bis auf den einzelnen Buchstaben.
  Verglichen werden beliebige Tags, Branches und Commits; ohne `BIS` der Arbeitsstand samt nicht eingecheckter Änderungen, ohne
  Angabe seit dem letzten Commit.
- **Zwei Stärken:** Kräftig ist, was fehlt oder neu ist. Blass ist der unveränderte Teil eines geänderten Worts und Text, der
  innerhalb einer Anforderung nur an anderer Stelle steht, mit „verschoben, war hier“ und „verschoben, steht jetzt hier“.
  Zahlen sind mit ihrer Einheit immer ganz markiert.
- **Offener Vorschlag:** `vergleich --vorschlag NAME` zeigt, was nach seiner Übernahme anders wäre, ohne eine Datei zu ändern.
- **Auch Begriffe, Angaben und Bilder:** Geänderte Begriffe des Glossars, Revisionen, Feldzeilen und Nachweisarten sind genauso
  markiert, ausgetauschte Bilder stehen rot und grün gerahmt untereinander. `--nur-geaenderte` lässt Unverändertes weg.
- **Für das Gespräch mit dem Auftraggeber:** Das Dokument nennt weder Autoren noch Commit-Nachrichten noch Begründungen aus
  Vorschlägen. Es ist keine Freigabe, und das steht auf jeder Seite.
- Der Skill beschreibt den Ablauf „Stände vergleichen“: Ein KI-Assistent übersetzt freie Worte wie „die neuesten Änderungen“ in
  zwei Stände, nennt sie mit Commit und Datum und fragt, wenn mehrere passen. Seine Beschreibung ist kürzer gefasst und hält
  jetzt die Grenze von 1024 Zeichen ein. **Nach dem Update einmal `python -m nachweis init` aufrufen,** damit das Projekt den
  neuen Skill bekommt.
- Freigabedokument, Änderungsprotokoll und alle übrigen Dokumente bleiben, wie sie sind.

## 1.15.0 – 2026-12-24

- **Glossar (#48):** Begriffe und ihre Bedeutung stehen in einer Markdown-Tabelle, mit `[glossar] datei` in `nachweis.toml`,
  wahlweise mit dem Wort des Auftraggebers und Bezug auf Anforderungen. Das Freigabedokument führt sie unmittelbar vor den
  Anforderungen auf, und bei der Unterschrift steht: „… und bestätigt die Bedeutung der aufgeführten Begriffe.“ **Die Sätze
  sind Formulierungsvorschläge, keine Rechtsberatung.**
- **Geänderte Bedeutung:** Ab der zweiten Baseline zeigt das Freigabedokument neue, geänderte und entfallene Begriffe, bei
  geänderten beide Fassungen mit markierten Unterschieden und je betroffener Anforderung, ob ihre Revision gestiegen ist.
  Bisher konnte sich eine Bedeutung ändern, ohne dass es jemand sah.
- **Befunde:** `pruefen` meldet doppelte und leere Begriffe, leere Bedeutungen und unbekannte Bezüge mit Datei und Zeile. Mit
  einem Befund im Glossar entsteht kein Freigabedokument, und `freigabe` endet mit 1.
- `umziehen` verschiebt auch das Glossar. Der Skill beschreibt den Ablauf „Begriffe führen“: Ein KI-Assistent trägt nur
  Bedeutungen ein, die ein Mensch oder eine Unterlage genannt hat.
- Ohne Abschnitt `[glossar]` ändert sich nichts. Das Beispielprojekt zeigt drei Begriffe.

## 1.14.0 – 2026-12-23

- **Bilder in Anforderungen (#52):** Steht in einer Anforderung `![Startbild](bilder/start.png)` in einer eigenen Zeile,
  zeigt das Freigabedokument das Bild an dieser Stelle mit der Beschreibung darunter. Bisher stand dort nur die
  Schreibweise, und der Auftraggeber unterschrieb etwas, das er nicht sah. Erlaubt sind PNG und JPG aus dem Repository. Das
  Prüfzeugnis nennt die Beschreibung.
- **Maßgeblich ist das Freigabedokument.** Auf der ersten Seite steht jetzt „Maßgeblich ist der Wortlaut in diesem Dokument;
  der Commit nennt den Stand im Repository, aus dem es erzeugt wurde.“, mit Bildern „Maßgeblich sind Wortlaut und Bilder in
  diesem Dokument“. Bisher verwies der Satz auf den Text im Repository, den der Auftraggeber meist nicht lesen kann. **Der
  Satz ist ein Formulierungsvorschlag, keine Rechtsberatung;** bereits unterschriebene Dokumente ändert er nicht.
- **Ausgetauschtes Bild ist eine Änderung:** Ein anderes Bild unter gleichem Namen fiel bisher nirgends auf. Jetzt steht die
  Anforderung im nächsten Freigabedokument unter „Text geändert, Revision gleich“, mit dem bisherigen Bild über dem neuen und
  dem Vermerk „Bild geändert“.
- **Neuer Befund:** `pruefen` meldet jedes Bild, das im Freigabedokument fehlen würde, etwa mitten im Satz, in einem Szenario,
  ohne Beschreibung, als Webadresse, als SVG oder ohne Datei. **Nennt ein Projekt schon Bilder, kann die Prüfung nach dem
  Update deshalb scheitern.** Die Konventionen beschreiben die Schreibweise (Abschnitt 2, „Bilder“).
- **Beim Archivieren:** `openspec archive` übernimmt nur den Text. Bilder kommen von Hand mit; der Skill nennt den Schritt.
- **Klärungen (#53):** „Widerspruch“ und Fristen wie „baseline/1.10“ brechen in den Tabellen nicht mehr mitten im Wort um.
- **Ordner mit Umlaut (#56):** Hieß ein Ordner unter `openspec/specs/` etwa `gerät`, führte das Freigabedokument seine
  unveränderten und geänderten Anforderungen als „neu“ auf, und entfallene fehlten. Jetzt stimmt der Vergleich.
- Das Beispielprojekt zeigt ein Bild bei der Statusleuchte.

## 1.13.1 – 2026-12-23

Sieben Fehler behoben, gefunden bei der Auswertung des eigenen Mutationslaufs (#24). Keine Änderung an Anforderungen,
Befehlen oder Einstellungen.

- **Baseline übersehen (#42):** Hieß ein Branch genauso wie der Tag einer Baseline, übersah `pruefen` die Baseline. Ein Tag
  ohne Freigabedatensatz blieb dann ohne Befund, und Historie und Freigabedokument verglichen nicht mit ihm. **Nach dem
  Update kann `pruefen` deshalb einen Befund melden, der bisher fehlte.**
- **Testergebnisse in geschachtelten Suiten (#43):** War `<testsuite>` das oberste Element einer JUnit-Datei, gingen die
  Testfälle innerer Suiten verloren und standen in der Matrix als nicht gelaufen. pytest war nicht betroffen.
- **Kreis in der Zerlegung (#47):** Anforderungen, die einander als Teil nennen, sind in der Matrix nie mehr „erfüllt“. Als
  Fehler gemeldet hat `pruefen` den Kreis schon immer.
- **Mutationsvermerk (#44, #45):** In JavaScript, TypeScript, C und C++ brachte ein einzelnes Anführungszeichen (`/'/`,
  `1'000`) die Zuordnung der Mutanten durcheinander, und eine Anweisung am Dateiende ohne Semikolon blieb ohne Zuordnung.
  Wo das zutraf, gilt der Vermerk als veraltet, bis er erneuert ist. Ein Bericht mit fehlerhaftem Aufbau führt jetzt zu
  einer Meldung statt zu einem Python-Fehler.
- **Entwurfshinweis (#46):** Dateinamen mit Leerzeichen und Umlaut oder mit `->` stehen richtig da.
- **Texte (#41):** „Die Anforderung ist abgeschlossen“ statt „Alle 1 Anforderungen abgeschlossen“, „keine Baseline“ statt
  „Baseline keine Baseline“, und zwei doppelte Wörter weniger.

## 1.13.0 – 2026-12-22

- **Inkompatibel: `MUST NOT` und `SHOULD NOT` entfallen (#23).** Es bleiben `MUST`, `SHOULD` und `MAY`. Bei den beiden
  Verbotsstufen beschrieb die Aussage das verbotene Verhalten („Das Gerät überträgt Messdaten an Dritte“) und sagte allein
  gelesen das Gegenteil. `pruefen` meldet sie jetzt als Befund und nennt die neue Schreibweise.
- **Verbote sagen, was gilt:** als Bedingung („… nur mit Zustimmung des Nutzers“) oder als Verneinung („… speichert keine
  Standortdaten“). Die Konventionen beschreiben beide Formen und ihren Beleg.
- **Umstellen:** Erst den Satz umkehren, dann das Wort ändern; nur das Wort auszutauschen, macht aus dem Verbot eine
  Pflicht. Verlangt der neue Satz dasselbe, bleiben Revision und Belege. Am einfachsten vor dem Wechsel auf 1.13.0, denn die
  neue Schreibweise ist auch mit 1.12.0 gültig. Der Skill beschreibt den Weg (Ablauf 14). In einer vorhandenen
  `openspec/config.yaml` stehen die alten Stufen weiter; `init` nennt die Regeln, die dort fehlen.
- **Frühere Baselines bleiben lesbar:** Freigabedokument und Historie zeigen ein Verbot daraus weiter als „Darf nicht:“ mit
  `MUST NOT`.

## 1.12.0 – 2026-12-22

- **Ein Ordner `nachweis/` (#11):** In einem neuen Projekt liegt alles, was `nachweis` liest und ein Mensch anlegt, unter
  `nachweis/`: Konventionen, Nachweise, Freigaben, dazu nach Bedarf Kundendokument, Klärungsliste, Umstellungsliste und
  Logos. `openspec/` und `nachweis.toml` bleiben im Wurzelordner.
- **Bestehende Projekte ändern nichts.** Ohne die neuen Pfade in `nachweis.toml` gelten die bisherigen Ordner.
- **Umziehen mit einem Befehl:** `python -m nachweis umziehen` verschiebt die Dateien mit `git mv`, stellt `nachweis.toml`
  und `openspec/config.yaml` um, erneuert die Anweisungen für KI-Assistenten und nennt jede Stelle, die einen alten Pfad
  noch enthält. Baselines bleiben belegt. Der Befehl verlangt einen sauberen Stand und committet nicht. Offene Branches
  am besten vorher zusammenführen.
- **Ort der Konventionen als Einstellung:** neu `konventionen` unter `[projekt]`, ohne den Schlüssel wie bisher
  `docs/konventionen.md`.
- **Anweisungen für KI-Assistenten nennen die eingestellten Pfade.** Abschnitt in `AGENTS.md` und Skill nannten bisher
  immer `nachweise/` und `freigaben/`, auch wenn das Projekt andere Ordner eingestellt hatte. `init` erneuert beide jetzt
  auch, wenn sie vom Text der installierten Version abweichen, und `pruefen` weist darauf hin. Änderungen von Hand
  zwischen den Marken gehen damit verloren, wie es die Anfangsmarke sagt.
- Konventionen mit dem neuen Abschnitt 17, README mit dem Aufbau eines Projekts, Beispielprojekt umgezogen.

## 1.11.0 – 2026-12-22

- **Historie je Anforderung (#18):** `python -m nachweis historie SAF-0001` zeigt aus der Git-Historie, wer eine
  Anforderung wann geändert hat, was genau, aus welchem Änderungsvorschlag und in welcher Baseline sie freigegeben ist;
  ohne Kennung alle, auch entfallene. `--bis baseline/1.0` endet mit diesem Stand. Es ist nichts zu pflegen.
- **Ein Eintrag je übernommenem Pull Request** oder direktem Commit: neu, Revision alt → neu, Text geändert, Feldzeile
  geändert, entfallen, wieder aufgenommen. Umbrüche, Reihenfolge und ein Umzug in eine andere Datei zählen nicht.
- **Namen ohne Mailadresse:** Autoren, Mitautoren und wer übernommen hat, dazu die Nummer des Pull Requests.
- **Ausgabe** auf der Konsole, als `aenderungsprotokoll.pdf` mit Entferntem durchgestrichen und Neuem unterstrichen, und
  als `aenderungsprotokoll.csv`. Beide sind als intern gekennzeichnet und nicht für den Auftraggeber gedacht; für ihn ist
  das Freigabedokument da.
- **Umgestellte Kennungen:** `[historie] umstellungen` nennt CSV-Dateien mit den Spalten `alt` und `neu`; die Historie
  führt die alte Kennung unter der neuen fort.
- Konventionen mit dem neuen Abschnitt 16, Skill mit dem Ablauf „Sagen, wer was wann geändert hat“, Beispielprojekt mit
  Schritt 7. Bestehende Projekte ändern nichts.

## 1.10.0 – 2026-12-22

- **Alte Fassung und Änderungsgrund im Freigabedokument (#19):** Zu jeder geänderten Anforderung steht die Fassung der
  vorigen Baseline vollständig über der neuen, Entferntes durchgestrichen und Neues unterstrichen, lesbar auch in
  Graustufen. Eine entfallene Anforderung steht mit ihrer letzten Fassung da. Haben sich nur `Kundenkennung:` oder
  `Teil von:` geändert, stehen dort alter und neuer Wert statt zweier gleicher Fassungen.
- **Feldzeile `Änderungsgrund:`** sagt dem Auftraggeber, warum eine Anforderung geändert wurde: freier Text bis zur
  nächsten Leerzeile, auch über mehrere Zeilen. Er erhöht die Revision nicht und zählt nicht als Textänderung. Ein
  Grund, der schon in der vorigen Baseline stand, erscheint nicht noch einmal.
- **Fehlt der Grund,** steht im Freigabedokument „kein Grund angegeben“, und `pruefen` nennt die Anforderungen in einem
  Hinweis; die Prüfung besteht trotzdem. Ein Befund ist nur ein leeres Feld und eine Aussage, die ohne Leerzeile auf den
  Grund folgt.
- Skill mit dem Ablauf „Anforderung ändern“, Konventionen in den Abschnitten 2, 3 und 7. Bestehende Projekte ändern
  nichts; ohne frühere Baseline bleibt das Freigabedokument, wie es war.
- **Nachweismatrix nach Bereichen gegliedert:** Die PDF ordnet die Anforderungen in denselben Gruppen und derselben
  Reihenfolge wie das Freigabedokument, mit Legende nach Bereich, sonst nach Fähigkeit. Über jeder Gruppe stehen Kürzel,
  Name und wie viele Anforderungen abgeschlossen sind. Vorher begannen die Gliederungsnummern in jedem Bereich neu, ohne
  dass man sah, warum. Die Spalte Bereich entfällt in der PDF, der Platz geht an die Spalte Beleg. Die CSV bleibt, wie
  sie ist.
- **Beispielprojekt zeigt jede Möglichkeit:** Das Beispiel hat jetzt eine Oberanforderung mit zwei Teilen, Verbote
  (`MUST NOT`, `SHOULD NOT`), Integrations- und Negativtest, Demonstration, Analyse als Beleg, eine interne Anforderung,
  eine Nachbesserung nach einer nicht bestandenen Messung, alle Arten und Status der Klärungsliste, jede Einstellung und
  eine Tabelle aller Befehle. Ein Test liest aus dem Werkzeug, was es gibt, und schlägt fehl, wenn etwas davon im
  Beispiel fehlt. Am Werkzeug selbst ändert sich dadurch nichts.

## 1.9.0 – 2026-12-22

- **Teilanforderungen (#15):** Eine Anforderung nennt mit der Zeile `` Teil von: `req~FNC-0010~1` `` ihre
  Oberanforderung. Jeder Teil hat eigene Kennung, eigene Belege und eigenes Ergebnis; die Oberanforderung verlangt in
  ihrer Needs-Zeile die neue Nachweisart `req`, wahlweise mit weiteren Arten für eigene Belege.
- **Prüfung:** `pruefen` meldet mit Datei und Zeile eine falsch geschriebene oder zweite Zeile `Teil von:`, eine
  Oberanforderung, die es nicht gibt, in einer anderen Spezifikation steht oder eine andere Sichtbarkeit hat, einen
  Kreis, eine Zeile `Covers:`, Teile ohne `req` und `req` ohne Teile. Steigt die Revision einer Oberanforderung,
  besteht die Prüfung erst wieder, wenn der Verweis jedes Teils angepasst ist.
- **Nachweiskette:** OpenFastTrace führt eine Oberanforderung erst als belegt, wenn ihre Teile belegt sind. Dafür
  bekommt es eine temporäre Kopie der Spezifikationen; das Arbeitsverzeichnis bleibt unberührt, Fundstellen zeigen
  auf das Projekt.
- **Ergebnis der Oberanforderung:** das ungünstigste ihrer Teile und eigenen Belege. Ein optionaler oder begründet
  nicht umgesetzter Teil hält sie nicht offen.
- **In den Dokumenten:** Freigabedokument, Prüfzeugnis und Matrix zeigen Teile eingerückt unter ihrer Oberanforderung,
  mit Gliederungsnummern wie 3 und 3.1. Das Freigabedokument nennt hinzugekommene und weggefallene Teile, wenn die
  Revision der Oberanforderung gleich blieb. Die CSV der Matrix hat hinten die neue Spalte „Teil von“.
- **Bericht `pruefzeugnis.json` in Formatversion 4:** dazu `anforderungen[].teil_von`, `null` ohne Oberanforderung.
  `sichte` liest die Formatversionen 1 bis 4 und nennt bei einem offenen Teil die Oberanforderung. Programme, die
  streng auf Formatversion 3 prüfen, brauchen eine Anpassung; die Felder der Version 3 bleiben gleich.
- Skill mit dem Ablauf „Anforderung in Teile zerlegen“, Konventionen mit Abschnitt 15. Ohne Zeile `Teil von:` ändert
  sich für ein Projekt nichts außer der leeren Spalte in der CSV und dem Feld im Bericht.

## 1.8.0 – 2026-12-21

- **Klärungsliste (#12):** Offene Punkte, die nicht das Team erledigt, sondern der Auftraggeber oder ein anderer
  klären oder liefern muss – Fragen, Annahmen, Widersprüche, Zulieferungen –, stehen in einer Markdown-Tabelle,
  die `[klaerungen] datei` in `nachweis.toml` nennt: Pflichtspalten `Nr`, `Art`, `Punkt`, `Zuständig`, `Status`,
  wahlweise `Bezug`, `Frist` und `Antwort`. Ein Punkt wird nie gelöscht, nur mit `geklärt` oder `entfällt` und
  einer Antwort abgeschlossen.
- **Prüfung:** `pruefen` meldet mit Datei und Zeile Fehler der Datei, doppelte Nummern, unbekannte Arten und
  Status, geklärte Punkte ohne Antwort, Bezüge, die weder Anforderung noch Kennung des Kundendokuments sind,
  ungültige Daten und – mit der wahlweisen Liste `beteiligte` – unbekannte Zuständige. Überfällige Punkte und
  Annahmen, die mit einer Freigabe bestätigt sind, nennt sie als Hinweis, ohne zu scheitern.
- **Neuer Befehl `klaerungen`:** die offenen Punkte je Zuständigem, überfällige zuerst, auf der Konsole und als
  PDF `klaerungen.pdf` zum Verschicken; mit `--zustaendig NAME` nur die Punkte eines Zuständigen in eine eigene
  PDF. Mit Befunden in der Liste entsteht keine PDF.
- **Freigabedokument:** neuer Abschnitt „Klärungen“ vor dem Wortlaut – mit dieser Freigabe fällige Punkte, alle
  weiteren offenen Punkte, offene Annahmen als „mit dieser Freigabe bestätigt“ und die seit der vorigen Baseline
  geklärten Punkte mit ihrer Antwort (beim ersten Freigabedokument alle geklärten); die erste Seite nennt die
  Zahlen. Offene Punkte machen das Dokument nicht zum Entwurf; `freigabe` nennt die fälligen in der Ausgabe.
- **Abnahmeprotokoll:** nennt die offenen Punkte unter „Offene Klärungen (ohne Einfluss auf das Urteil)“. Urteil,
  Rückgabewert, Prüfzeugnis und der Bericht `pruefzeugnis.json` (Formatversion 3) bleiben unberührt.
- Skill mit dem Ablauf „Klärungen führen“ und der Grenze, dass ein KI-Assistent Antworten nur mit Quelle
  einträgt, wenn ein Mensch sie gegeben hat; Konventionen mit Abschnitt 14, Vorlagen von `nachweis.toml` mit dem
  Abschnitt als Kommentar, Beispielprojekt mit einer kleinen Klärungsliste. Ohne Abschnitt `[klaerungen]` ändert
  sich nichts.

## 1.7.0 – 2026-12-21

- **Verbindlichkeit in Worten vor der Aussage (#10):** Freigabedokument und Prüfzeugnis setzen fett „Muss:“,
  „Darf nicht:“, „Soll:“, „Soll nicht:“ oder „Darf:“ vor jede Aussage. Die Aussage einer `MUST NOT`-Anforderung
  beschreibt das verbotene Verhalten; mit dem Wort davor liest sie niemand mehr als Zusage.
- **„Verbindlichkeit“ statt „Stufe“** in der Merkmalszeile beider Dokumente und im Spaltenkopf der Übersicht des
  Prüfzeugnisses, wie in der Anforderung und in der Nachweismatrix. Der Bericht `pruefzeugnis.json` bleibt in
  Formatversion 3 mit dem Feld `stufe`.
- **Bewusst nicht übernommen:** `[kundendokument]` nennt mit `nicht_uebernommen` wahlweise eine zweite CSV-Datei
  mit der Kopfzeile `Kennung;Vorgabe;Grund`. Das Freigabedokument führt jede Zeile bei jeder Baseline im
  Abschnitt Kundendokument auf, auch bei der ersten; `pruefen` meldet Fehler der Datei, eine leere Vorgabe, einen
  leeren Grund und eine Kennung, die nicht in der Liste steht.
- **Szenarien ohne Seitenumbruch:** Ein Szenario, das auf eine Seite passt, beginnt auf der nächsten Seite, statt
  am Seitenende getrennt zu werden.
- Konventionen (Abschnitte 2 und 13), Skill, Vorlagen und Beispielprojekt ergänzt. Bestehende Projekte ändern
  nichts; wer Text maschinell aus den PDF liest, findet „Verbindlichkeit“ statt „Stufe“.

## 1.6.0 – 2026-12-16

- **Kennungen aus dem Kundendokument (#6):** Eine Anforderung nennt mit der Zeile `Kundenkennung: LH-017, LH-018`
  die Nummern aus dem Lastenheft oder einem anderen Dokument des Auftraggebers. Sie ändert die Revision nicht;
  das nächste Freigabedokument führt die Anforderung unter „Text geändert, Revision gleich“. `pruefen` meldet
  eine leere oder doppelte Kennung und eine Kundenkennung an einer internen Anforderung.
- **Liste des Kundendokuments:** `[kundendokument]` in `nachweis.toml` nennt Namen und Liste – eine CSV-Datei
  mit Semikolon und Kopfzeile `Kennung;Titel;Entfällt`, wie Excel sie als „CSV UTF-8“ speichert. `pruefen`
  meldet jeden Fehler der Liste mit Datei und Zeile, jede Kundenkennung, die nicht in der Liste steht oder dort
  entfällt, und nennt als Hinweis jede Kennung, die keine Anforderung aufgreift.
- **Nicht aufgegriffen heißt offen:** Eine Kennung der Liste, die keine Anforderung aufgreift und nicht mit Grund
  entfällt, zählt wie eine offene Anforderung: Das Urteil lautet „nicht abgeschlossen“, Abnahmeprotokoll und
  Prüfzeugnis nennen sie unter den offenen Punkten, `--streng` und damit `ci` enden mit 1, und kein Dokument
  hängt an einem Release. Ob der Stand abnahmefähig ist, ändert sie nicht. `pruefen` besteht weiter.
- **In den Dokumenten:** Alle vier nennen die Kundenkennungen neben der eigenen Kennung, die Matrix in einer
  neuen Spalte Kundenkennung (in der CSV hinter Bereich, in der PDF nur bei Bedarf). Freigabedokument und
  Prüfzeugnis haben einen Abschnitt „Kundendokument“ mit der Zuordnung je Kennung; im Prüfzeugnis mit dem
  ungünstigsten Ergebnis der aufgreifenden Anforderungen, auch im Auszug.
- **Bericht `pruefzeugnis.json` in Formatversion 3:** dazu `anforderungen[].kundenkennungen` und
  `kundendokument` (`null` ohne Liste). `sichte` liest die Formatversionen 1 bis 3 und nennt nicht aufgegriffene
  Kennungen unter „Offen“. Programme, die streng auf Formatversion 2 prüfen, brauchen eine Anpassung; die Felder
  der Version 2 bleiben gleich.
- Skill mit dem Ablauf „Kundendokument übernehmen“, Konventionen mit Abschnitt 13, Beispielprojekt mit einem
  kleinen Lastenheft.

## 1.5.1 – 2026-12-16

- **Neue Adresse:** Das Projekt liegt jetzt unter `otterstein-ai/specproof`. Der Baustein heißt
  `otterstein-ai/specproof/aktion`, installiert wird mit
  `pip install "git+https://github.com/otterstein-ai/specproof@v1.5.1"`. Die alte Adresse leitet weiter.
- **Baustein gehärtet:** Der Ausgabeordner gelangt über eine Umgebungsvariable in die Shell statt als
  `${{ inputs.ausgabe }}` direkt ins Skript – die Empfehlung von GitHub gegen Script-Injection. Alle fremden
  Actions sind auf einen Commit festgelegt, die Version steht im Kommentar; Dependabot erneuert beide.
- **Einbindung über den Commit:** README und Baustein empfehlen, auch specproof selbst über den Commit statt
  über den Tag einzubinden, und nennen den Befehl, der den Commit einer Version zeigt. Ein Tag lässt sich
  verschieben, ein Commit nicht.
- **Rechteinhaber:** Otter & Stein AI GbR (README, `pyproject.toml`); im eigenen Nachweis des Werkzeugs auch
  Auftraggeber und Auftragnehmer. Nachgetragen mit 1.6.0.
- Keine Änderung an Anforderungen, Dokumenten oder Befehlen.

## 1.5.0 – 2026-12-15

- **Neuer Name: specproof – Proof of Spec.** Das Projekt liegt jetzt unter `kochcoding/specproof`. Paket und
  Befehl heißen weiter `nachweis`; der Baustein heißt `kochcoding/specproof/aktion@v1.5.0`, installiert wird mit
  `pip install "git+https://github.com/kochcoding/specproof@v1.5.0"`.
- **Nur noch PDF für Menschen:** Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis entstehen
  als PDF mit derselben Gestaltung. Die erste Seite nennt Art, Projekt, Auftraggeber und Auftragnehmer mit
  Logos, Soll (Baseline), Ist (Tag und Commit) und einen lesbaren Zeitpunkt. Kopf- und Fußzeile stehen auf
  jeder Seite, bei einem Vorbehalt mit „ENTWURF“. Kennungen stehen überall als „SAF-0001 Rev. 1“, Ergebnisse als
  Wort mit einem Symbol, dessen Form sie auch in Graustufen unterscheidet. Für Werkzeuge bleiben
  `nachweismatrix.csv` und `pruefzeugnis.json` (ADR 0004).
- **Freigabedokument** `freigabe-<baseline>.pdf`: alle Anforderungen im Wortlaut, nach Bereich gruppiert, ab der
  zweiten Baseline vorn die Änderungen gegenüber der letzten freigegebenen – neu, geändert (Rev. 1 → Rev. 2),
  entfallen und gesondert „Text geändert, Revision gleich“. Unterschrieben wird die PDF.
- **Nachweismatrix** als PDF im Querformat: lange Zellen brechen um, der Tabellenkopf steht auf jeder Seite.
- **Prüfzeugnis neu gestaltet:** Deckblatt mit dem Urteil in zwei Aussagen (Anforderungen abgeschlossen? Stand
  abnahmefähig?), Zählung je Ergebnis, offenen Punkten und Prüfsumme. Die Übersicht sagt je Anforderung, wie
  sie belegt ist („2 Tests, Messung“) und auf welcher Seite sie steht – ein Klick führt hin. Die Einzelheiten
  zeigen den Wortlaut jeder Anforderung vor den Belegen. Mit `interne = false` ist das Prüfzeugnis ein Auszug
  für den Kunden ohne interne Anforderungen; die übrigen Dokumente bleiben vollständig.
- **Gestaltung in `nachweis.toml`:** `logo_auftraggeber`, `logo_auftragnehmer`, `kopfzeile` und `fusszeile` in
  `[projekt]` für alle Dokumente; `nach_bereich`, `einzelheiten` und `interne` in `[pruefzeugnis]`. `pruefen`
  meldet eine fehlerhafte Angabe mit Datei und Zeile, die Dokumente entstehen dann ohne sie. Der Skill erklärt
  jede Einstellung, damit ein KI-Assistent sie auf Zuruf setzen kann.
- **Kurze Kennungen mit Bereich:** Mit einer Legende `[kuerzel]` in `nachweis.toml` heißen Anforderungen
  `<KÜRZEL>-<NNNN>`, etwa `req~SEC-0001~1`; `pruefen` meldet jede andere. `python -m nachweis kennung SEC` nennt
  die nächste freie Nummer. `init` legt eine Standardlegende an. Matrix und Prüfzeugnis nennen den Bereich.
  Ohne Legende bleibt alles wie bisher.
- **Bericht `pruefzeugnis.json` in Formatversion 2:** dazu Bereich, Tags des Commits, Wortlaut je Anforderung
  und der Vermerk `auszug`. `sichte` liest die Formatversionen 1 und 2.
- **Alle Dokumente am Release:** Der Baustein hängt Prüfzeugnis (PDF und JSON), Abnahmeprotokoll und
  Nachweismatrix (PDF und CSV) aus demselben Lauf an, weiter nur bei abnahmefähigem Stand ohne offene
  Anforderung.
- **Entfällt, inkompatibel:** die Befehle `aenderungen` (ersetzt durch den Teil Änderungen im Freigabedokument)
  und `export` (ersetzt durch Prüfzeugnis und Auszug), die Option `pruefen --html` mit `trace.html` und jedes
  HTML im Ausgabeordner. Ein Freigabedatensatz nennt künftig die unterschriebene PDF.
- **Laufzeit:** 500 Anforderungen in rund 5 Sekunden, 2000 in rund 17 – das Prüfzeugnis hat dann knapp 500
  Seiten (README, Abschnitt Installation).
- **Veröffentlichung vorbereitet:** `SECURITY.md`, `CONTRIBUTING.md` und eine Prüfung der Lizenzen aller
  Abhängigkeiten (#49). Issues sind willkommen, Pull Requests machen nur die Pflegenden. Dependabot hält
  Python-Pakete und GitHub Actions aktuell; an jedem Release hängt eine SBOM (`sbom.cdx.json`, CycloneDX) (PR #55).
  Die CI läuft bis zur Veröffentlichung nur unter Linux und Windows.

## 1.4.0 – 2026-12-15

- **Prüfzeugnis:** `python -m nachweis abnahme` und `ci` schreiben im selben Lauf wie Matrix und
  Abnahmeprotokoll das Prüfzeugnis eines Stands – `pruefzeugnis.pdf` für Menschen und `pruefzeugnis.json` für
  Werkzeuge und KI-Assistenten. Die PDF nennt auf dem Deckblatt Stand, Abnahmefähigkeit und die Prüfsumme des
  Berichts, danach offene Punkte, begründete Abweichungen und je Anforderung die Belege; bei Vorbehalten steht
  „Entwurf“ auf jeder Seite. Der Bericht hat eine Formatversion und eine SHA-256-Prüfsumme über seinen Inhalt;
  Felder und Rechenweg stehen in den Konventionen, Abschnitt 8.
- **`python -m nachweis sichte DATEI`:** prüft einen Bericht – Format und Prüfsumme – und gibt seine Angaben in
  fester Reihenfolge aus. Rückgabewert 1, wenn die Prüfsumme nicht passt; 2 bei einer Datei, die kein
  Prüfzeugnis ist, oder einer neueren Formatversion.
- **Prüfzeugnis am Release:** `ci --release-anhang DATEI` nennt die anzuhängenden Dateien nur bei
  abnahmefähigem Stand ohne offene Anforderung und sonst jeden Grund. Der GitHub-Baustein hängt sie beim
  Ereignis `release` an das Release (`permissions: contents: write`); bei Pull Request und Push ändert sich
  nichts. Der dritte Schritt von `ci` heißt jetzt „Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis“.
- **KI-Assistenten:** Der Skill hat einen achten Ablauf – das Prüfzeugnis eines Bestandteils mit `sichte`
  prüfen, die Prüfsumme mit der Stückliste vergleichen, in fester Form zusammenfassen und den
  Inspektionsdatensatz nur als Text vorschlagen. `init` bringt vorhandene Skills auf den neuen Stand.
- **Bestandteile aus anderen Repositorys:** Konventionen, neuer Abschnitt 12 – Stückliste, Anforderung mit
  Inspektion, neue Version heißt neue Sichtung. Das Beispielprojekt hat dazu eine sechste Anforderung, den
  Bestandteil `sensormodul` 2.1.0 mit Prüfzeugnis.
- **Neue Abhängigkeit:** [ReportLab](https://www.reportlab.com/) `>=5.1,<6` (BSD) setzt die PDF, mit
  eingebetteter Schrift Vera, ohne Browser und Systembibliotheken (ADR 0003). Für die Tests kommt `pypdf` dazu.
- **Behoben:** `python -m nachweis init` nennt bei vorhandenen Dateien nur noch, was darin fehlt; die Hinweise
  zu `openspec/config.yaml` und `.gitignore` erschienen auch, wenn alles drinstand (#33, PR #38).

## 1.3.0 – 2026-12-14

- **Anweisungen für KI-Assistenten:** `python -m nachweis init` legt eine `AGENTS.md` mit einem Abschnitt zu
  `nachweis` an, eine `CLAUDE.md` mit `@AGENTS.md` und den Skill `nachweis` unter `.claude/skills/` und
  `.agents/skills/`. Der Abschnitt nennt Regeln und Prüfbefehle und verbietet, Nachweis- und
  Freigabedatensätze anzulegen oder Tags zu setzen. Der Skill erklärt jeden Befehl und sieben Abläufe, auch die
  Übernahme einer bestehenden Planung; ein Test hält ihn mit der Kommandozeile gleich. Vorhandene `AGENTS.md`
  und `CLAUDE.md` bleiben unverändert, die Ausgabe nennt, was zu übernehmen ist.
- **Anweisungen bleiben aktuell:** Abschnitt und Skill tragen die Version. Stammen sie von einer älteren, ersetzt
  `init` den Skill und in `AGENTS.md` nur den Text zwischen den Marken; `pruefen` gibt einen Hinweis aus, ohne
  dass sich das Ergebnis ändert. Konventionen mit neuem Abschnitt 11.
- **Reihenfolge:** erst `python -m nachweis init`, dann
  `npx --yes @fission-ai/openspec@2.3.0 init --tools claude --scope project`, ohne `--language`. So steht es in
  README, Konventionen und der Ausgabe von `init`. Ohne `--scope project` legt OpenSpec seine Skills global auf
  dem Rechner an.
- **Lizenz der Vorlagen:** Was `init` anlegt, steht unter CC0-1.0; das Paket enthält den Lizenztext und nennt
  `Apache-2.0 AND CC0-1.0`. Das Werkzeug bleibt Apache-2.0.
- **CI auf drei Systemen:** Tests unter Linux, Windows und macOS mit Python 3.11 und 3.13.
- **Erprobte Größe:** 500 Anforderungen in rund 3 Sekunden, 2000 in rund 6 (README, Abschnitt Installation).

## 1.2.1 – 2026-12-07

- **Spalte Mutation gekürzt:** je Anforderung höchstens fünf nicht erkannte Mutanten – zuerst die von keinem Test
  erreichten, dann die überlebenden, dann die nur von anderen Tests erkannten –, dahinter die Zahl der übrigen mit
  dem Pfad der Vermerkdatei. Bei echtem Code waren es bis zu 208 Einträge in einer Zelle, mehr als Excel in einer
  Zelle fasst. Die Ausgabe von `python -m nachweis mutation` kürzt ebenso.
- Der Vermerk bleibt vollständig und im Format 1; bestehende Vermerke gelten weiter.

## 1.2.0 – 2026-12-06

- **`python -m nachweis mutation`:** liest das Ergebnis eines Mutationslaufs und schreibt einen Vermerk
  (`nachweise/mutation.json`), der eingecheckt wird. `nachweis` startet kein Werkzeug; der Lauf gehört in
  einen nächtlichen Job oder vor die Abnahme. Unterstützt: Berichte im offenen Format
  `mutation-testing-report-schema` 1.x (StrykerJS ab 10 mit vitest ab 5, Mull ab 0.39) und der Arbeitsordner
  von mutmut 3.10. Ein unbrauchbarer Bericht bricht ab, ohne Vermerk.
- **Zählung je Anforderung:** Mutanten im Umfang der Umsetzungsverweise (Python über `ast`; C, C++,
  JavaScript, TypeScript über Klammern), erkannt nur durch Tests der Anforderung – wenn der Bericht alle
  erkennenden Tests nennt (StrykerJS mit `disableBail`), sonst „gesamte Testsuite“. `Timeout` gilt als
  erkannt. Stellen ohne Mutanten und nicht untersuchte Stellen werden genannt. Pfade aus Containern ordnet
  `nachweis` über das längste Endstück zu; ein Bericht zu einem anderen Stand der Datei wird verworfen.
- **Matrix:** neue Spalte Mutation hinter Verlauf, als Hinweis: Das Ergebnis einer Anforderung bleibt
  unberührt. Der Vermerk gilt, solange Revision, Verweise und der Code ihrer Stellen gleich sind; sonst steht
  er als „veraltet“ da. Der Vermerk enthält keinen mutierten Code.
- **Arbeitskopien:** Testergebnisse aus `.stryker-tmp/` und `mutants/` zählen nicht, die Matrix nennt ihre
  Zahl. Die Grundausstattung nimmt beide Ordner in die `.gitignore` auf.
- **Beispielprojekt** mit dem Schritt Mutation (mutmut 3.10.0); Konventionen mit dem Abschnitt
  Mutationstests.

## 1.1.0 – 2026-12-06

- **Verbindlichkeit in fünf Stufen:** Die Zeile `Verbindlichkeit:` nennt `MUST`, `MUST NOT`, `SHOULD`,
  `SHOULD NOT` oder `MAY`; `MUST` ersetzt `SHALL`. Ein Schlüsselwort in der Aussage ist ein Befund. Die alte
  Schreibweise mit `SHALL` im Satz gilt in allen Versionen 1.x weiter, als `MUST`.
- **Jede Stufe hat einen Abschluss:** `SHOULD` und `SHOULD NOT` sind offen, bis sie umgesetzt und belegt
  oder mit einem Nachweisdatensatz „nicht umsetzbar“ (Pflichtfeld `begruendung`) begründet sind – neues
  Ergebnis „begründet nicht umgesetzt“. `MAY` ohne Umsetzung ist „optional“, umgesetzt braucht sie
  bestandene Nachweise. Eine Muss-Anforderung lässt sich nicht wegbegründen.
- **Protokollverlauf:** Je Anforderung und Methode zählt der jüngste Nachweisdatensatz, am selben Tag das
  schlechteste Urteil; ältere stehen als Verlauf in der Matrix.
- **Matrix:** neue Spalten Verbindlichkeit und Verlauf hinter den bisherigen; die Zusammenfassung zählt alle
  fünf Ergebnisse. `--streng` endet bei offenen Anforderungen (nicht erfüllt, nicht geprüft).
- **Prüfung:** begründete `SHOULD`- und nicht umgesetzte `MAY`-Anforderungen sind keine Lücke; jeder andere
  Mangel bleibt ein Befund. Verweise aus Dateitypen, die OpenFastTrace nicht liest (Assembler, VHDL,
  Makefile, CMake, PowerShell u. a.), zählen mit; weitere über `weitere_dateitypen` in `nachweis.toml`.
- **`python -m nachweis validiere`:** OpenSpec 2.3.0 streng, mit `--json` ausgewertet; übergangen wird nur
  die Warnung „should contain SHALL or MUST“ bei `SHOULD`, `SHOULD NOT` und `MAY`. `ci` nutzt dasselbe.
- **Dokumente:** Freigabedokument und Export zeigen Anforderungen ohne Markdown, mit Verbindlichkeit,
  Nachweisarten in Worten und Szenarien als Tabelle. Das Abnahmeprotokoll führt begründete Abweichungen
  in einem eigenen Abschnitt und optionale Anforderungen als Anzahl.
- **`python -m nachweis export [--ohne-intern]`:** alle Anforderungen mit Nachweisen als ein Dokument
  (Deckblatt, Übersicht je Fähigkeit, Tabelle, Anhang), Matrix im selben Lauf. `Sichtbarkeit: intern`
  kennzeichnet Anforderungen, die im Auszug für den Kunden fehlen.
- **Beispielprojekt** im neuen Format, mit einer begründeten `SHOULD`- und einer optionalen
  `MAY`-Anforderung und dem Schritt Export.

## 1.0.0 – 2026-12-05

Erste Version.

- **Nachweiskette prüfen:** Kennungen mit Revision in den OpenSpec-Anforderungen, Prüfung auf Eindeutigkeit
  und Vollständigkeit, Lückenprüfung mit OpenFastTrace 4.12.1 in fester Version mit geprüfter Prüfsumme.
- **Nachweismatrix** aus JUnit-Ergebnissen und manuellen Nachweisen (Inspektion, Messung, Demonstration,
  Analyse) als HTML und CSV, mit Baseline, Commit und Entwurfsvermerk.
- **Abnahmeunterlagen:** Freigabedokument, Änderungsprotokoll zwischen zwei Ständen und Abnahmeprotokoll;
  Baselines gelten nur mit Freigabedatensatz.
- **Einbindung:** `python -m nachweis ci` für jede CI, GitHub-Baustein `aktion/`, Grundausstattung mit
  `python -m nachweis init [--ohne-code]`; manuelle Nachweise zählen auch in der Prüfung.
- **Testzuordnung:** Ein Verweis nennt den Test oder `Gruppe.Testname`. Gleichnamige Tests ohne Verweis
  stören nicht, ein mehrdeutiger Verweis steht als „mehrdeutig“ in der Matrix. Varianten von pytest und
  GoogleTest werden zusammengefasst.
- **Entwurfsvermerk mit Ursache:** Konsole und Dokumente nennen bis zu zehn Pfade, die den Stand zum Entwurf
  machen.
- **Beispielprojekt** `beispiel/`: ein Temperaturlogger, dessen Anleitung ein Integrationstest bei jedem Lauf
  durchspielt.
- Alle Dokumente nennen die Version von `nachweis`, mit der sie erzeugt wurden.
