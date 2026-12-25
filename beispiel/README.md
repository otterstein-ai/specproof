# Beispiel: Temperaturlogger

Ein kleines, vollständiges Projekt mit `nachweis`. Es zeigt jede Möglichkeit des Werkzeugs mindestens einmal: jede
Stufe der Verbindlichkeit, jede Nachweisart, jede Einstellung und jeden Befehl. Was den Stand offen ließe, steht unten
unter „Ausprobieren“. Ein Test im Repository des Werkzeugs prüft, dass nichts fehlt.

| Anforderung | Verbindlichkeit | Verlangter Beleg | Wo der Beleg liegt | Zeigt |
|---|---|---|---|---|
| `req~SAF-0001` – Alarm über 28 °C | `MUST` | Umsetzung und automatischer Test (`impl, utest`) | `src/temperaturlogger.py`, `tests/test_temperaturlogger.py` | der Normalfall mit Code |
| `req~FNC-0001` – ±0,5 K | `MUST` | Messung (`meas`) | `nachweis/nachweise/mp-01-messgenauigkeit.toml` | Messwert mit Grenzen; Nachbesserung nach einer nicht bestandenen Messung |
| `req~REG-0001` – Typenschild | `MUST` | Inspektion (`insp`) | `nachweis/nachweise/in-01-typenschild.toml` | Nachweis ohne Code |
| `req~PFM-0001` – ein Jahr mit CR2032 | `SHOULD` | Messung (`meas`) – stattdessen begründet: technisch nicht umsetzbar | `nachweis/nachweise/an-01-knopfzelle.toml` | begründete Abweichung |
| `req~USE-0001` – Anzeige in °F | `MAY` | keiner, solange nicht umgesetzt | – | optionale Anforderung |
| `req~INF-0001` – Sensormodul 2.1.0 | `MUST` | Inspektion (`insp`) seines Prüfzeugnisses | `bestandteile.toml`, `nachweis/nachweise/in-02-sensormodul.toml`, Bericht und PDF daneben | Bestandteil aus einem anderen Repository |
| `req~USE-0002` – Statusleuchte | `MUST` | ihre Teilanforderungen (`req`) | bei den Teilen | Oberanforderung; Bild in der Aussage |
| `req~USE-0003` – grün im Normalbetrieb | `MUST` | Umsetzung und automatischer Test (`impl, utest`) | wie `req~SAF-0001` | Teil von `req~USE-0002` |
| `req~USE-0004` – rot bei Alarm | `MUST` | Umsetzung und Integrationstest (`impl, itest`) | wie `req~SAF-0001` | Teil von `req~USE-0002`; Test vom Sensor bis zur Leuchte |
| `req~SEC-0001` – keine Messwerte an fremde Geräte | `MUST` | Umsetzung und Negativtest (`impl, negtest`) | wie `req~SAF-0001` | Verbot als Bedingung; der Test schlägt an, wenn der Schutz fehlt |
| `req~USE-0005` – kein Blenden im Dunkeln | `SHOULD` | Demonstration (`demo`) | `nachweis/nachweise/de-01-blenden.toml` | Verbot als Verneinung; Vorführung im Gebrauch |
| `req~REL-0001` – Messwerte von 30 Tagen | `MUST` | Analyse (`anal`) | `nachweis/nachweise/an-02-speicher.toml` | Rechnung als Beleg |
| `req~MNT-0001` – Grenzwert an einer Stelle | `MUST` | Inspektion (`insp`) | `nachweis/nachweise/in-03-grenzwert.toml` | interne Anforderung (`Sichtbarkeit: intern`) |

Die Anforderungen stehen in `openspec/specs/temperaturlogger/spec.md`, die Verbindlichkeit jeweils in der
Zeile `Verbindlichkeit:`. Code und Tests verweisen per Kommentar auf ihre Kennung, etwa
`# [impl->req~SAF-0001~1]`; die Protokolle nennen sie im Feld `kennung`.
Die Einstellungen stehen in `nachweis.toml`, die Regeln in den
[Konventionen](../docs/konventionen.md).

**Ordner.** Alles, was `nachweis` liest und ein Mensch anlegt, liegt unter `nachweis/`; so sieht man oben im Projekt,
was zusammengehört:

```text
nachweis.toml          Einstellungen
nachweis/
  nachweise/           Protokolle und Prüfzeugnisse, dazu der Mutationsvermerk (Schritt 6)
  freigaben/           Freigabedatensätze und unterschriebene Dokumente (ab Schritt 3)
  kundendokument/      Listen zum Lastenheft des Auftraggebers
  klaerungen.md        Klärungsliste
  glossar.md           Begriffe und ihre Bedeutung
  logos/               Logos der Dokumente
openspec/              Anforderungen, das Bild daneben unter specs/temperaturlogger/bilder/
ausprobieren/          eine Datei und ihr Testbericht für einen Versuch, zählt nicht zum Projekt
ausgabe/               erzeugte Dokumente, nicht eingecheckt
```

In einem Projekt, das `python -m nachweis init` angelegt hat, liegt dort auch `konventionen.md`. Das Beispiel nutzt die
des Werkzeugs und nennt ihren Ort in `nachweis.toml` unter `konventionen`.

**Verbote.** Der Satz sagt, was gilt, nicht was verboten ist. `req~SEC-0001` tut das mit einer Bedingung: „Das Gerät
sendet Messwerte **nur** an ein gekoppeltes Gerät.“ `req~USE-0005` nimmt die Verneinung: „Die Statusleuchte blendet im
abgedunkelten Raum **nicht**.“ Zu beiden gehört ein Szenario für den Fall, der nicht eintreten darf. Bis 1.12.0 standen hier
`MUST NOT` und `SHOULD NOT` mit dem verbotenen Verhalten als Satz. Beim Umschreiben blieb die Bedeutung gleich, deshalb auch
die Revision, und Negativtest und Vorführung gelten weiter.

**Teilanforderungen.** Die Statusleuchte hat zwei Farben, und jede kann für sich stimmen oder nicht. Deshalb ist
`req~USE-0002` in zwei Teile zerlegt; jeder nennt sie in der Zeile `Teil von:`. Sie selbst verlangt nur `req` und ist
erfüllt, wenn ihre Teile es sind. Die Dokumente zeigen die Teile eingerückt darunter.

**Bild.** Wo die Statusleuchte sitzt, zeigt ein Bild. Es steht in der Aussage von `req~USE-0002` in einer eigenen Zeile,
`![Gerät von vorn: grün ohne Alarm, rot bei Alarm](bilder/statusleuchte.png)`, und die Datei liegt neben der Spezifikation.
Das Freigabedokument zeigt es an dieser Stelle mit der Beschreibung darunter, das Prüfzeugnis nennt nur die Beschreibung.
Was gilt, steht trotzdem im Satz: Das Bild erläutert ihn.

**Nachbesserung.** Die erste Messung zu `req~FNC-0001` lag mit 0,8 K außerhalb der Grenzen. Ihr Protokoll
`nachweis/nachweise/mp-01-messgenauigkeit-vor-abgleich.toml` bleibt liegen. Nach dem Abgleich kam ein neues mit jüngerem Datum
dazu. Dieses zählt, und die Nachweismatrix nennt das alte in der Spalte Verlauf.

**Kundendokument.** Der Auftraggeber hat ein Lastenheft mit eigenen Nummern geliefert. Seine Liste steht in
`nachweis/kundendokument/lastenheft.csv` (in `nachweis.toml` unter `[kundendokument]`): `LH-1.1` greift `req~SAF-0001` auf,
`LH-1.2` greift `req~FNC-0001` auf, beide über die Zeile `Kundenkennung:`. `LH-1` ist eine Kapitelüberschrift
und entfällt mit diesem Grund. Ohne eine dieser Zeilen meldete `python -m nachweis pruefen` die
Kennung als nicht aufgegriffen, und die Abnahme bliebe offen. Freigabedokument und Prüfzeugnis zeigen die
Zuordnung in einem eigenen Abschnitt. Der akustische Alarm zu `LH-1.1` ist bewusst nicht übernommen; das steht
mit Grund in `nachweis/kundendokument/nicht-uebernommen.csv`, und das Freigabedokument führt es unter „Bewusst nicht übernommen“.

**Klärungsliste.** Was der Auftraggeber noch klären muss, steht in `nachweis/klaerungen.md` (in `nachweis.toml` unter
`[klaerungen]`): eine offene Frage zum Alarm mit der Frist `baseline/1.0`, eine offene Annahme zur
Messgenauigkeit, eine geklärte Frage zur Knopfzelle, ein geklärter Widerspruch zwischen Lastenheft und Angebot und
eine Zulieferung, die entfallen ist. Die offenen Punkte je Zuständigem gibt

```bash
python -m nachweis klaerungen
```

aus, als `ausgabe/klaerungen.pdf` zum Verschicken; mit `--zustaendig` nur die eines Zuständigen.

**Glossar.** Gehört zum Alarm ein Ton? Das Lastenheft wollte einen, dieses Gerät hat keinen. Damit beide Seiten dasselbe
meinen, stehen drei Begriffe mit ihrer Bedeutung in `nachweis/glossar.md` (in `nachweis.toml` unter `[glossar]`). „Alarm“ nennt
in der Spalte `Kundenwort` das Wort des Lastenhefts, „Temperaturalarm“, und in `Bezug` die Anforderungen, auf die es
ankommt. „Messwert“ hat keinen Bezug und gilt allgemein. Das Freigabedokument führt die Begriffe vor den Anforderungen auf,
und der Auftraggeber bestätigt sie mit seiner Unterschrift.

**Bestandteil.** Das Sensormodul entsteht in einem eigenen Repository und weist seine Anforderungen selbst mit
`nachweis` nach; an jedes Release hängt es sein Prüfzeugnis. Die Stückliste `bestandteile.toml` nennt Version,
Fundort und Prüfsumme – die Adressen sind Muster. Ein Prüfer hat den Bericht heruntergeladen, neben den
Inspektionsdatensatz gelegt und gesichtet:

```bash
python -m nachweis sichte nachweis/nachweise/in-02-sensormodul-pruefzeugnis.json
```

Ergebnis: „Prüfsumme: passt“ mit demselben Wert wie in der Stückliste und „Abnahmefähig: ja“. Zwei Tests in
`tests/test_bestandteile.py` prüfen, dass Code (`SENSORMODUL` in `src/temperaturlogger.py`), Stückliste und
jüngste Inspektion dieselbe Version nennen. Wie das im Einzelnen geht: Konventionen, Abschnitt 12.

## Befehle

| Befehl | Zweck | Im Beispiel |
|---|---|---|
| `python -m nachweis ci` | fester Ablauf für jede CI: OpenSpec validieren, Nachweiskette prüfen, Dokumente erzeugen | Schritte 2 und 4 |
| `python -m nachweis validiere` | nur OpenSpec validieren | erster Teil von `ci` |
| `python -m nachweis pruefen` | nur Kennungen, Feldzeilen, Baselines und Nachweiskette prüfen; nennt Fehler und offene Anforderungen getrennt | zweiter Teil von `ci` |
| `python -m nachweis abnahme` | nur Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis erzeugen | dritter Teil von `ci` |
| `python -m nachweis matrix` | nur die Nachweismatrix erzeugen, als PDF und CSV | in `abnahme` enthalten |
| `python -m nachweis freigabe --baseline baseline/1.0` | Freigabedokument zum Unterschreiben erzeugen | Schritt 3 |
| `python -m nachweis klaerungen` | offene Punkte je Zuständigem als PDF zum Verschicken | oben unter „Klärungsliste“ |
| `python -m nachweis sichte ausgabe/pruefzeugnis.json` | ein Prüfzeugnis prüfen: Format, Prüfsumme und Angaben | Schritt 4, oben unter „Bestandteil“ |
| `python -m nachweis mutation` | das Ergebnis eines Mutationslaufs als Vermerk ablegen | Schritt 6 |
| `python -m nachweis historie SAF-0001` | zeigen, wer eine Anforderung wann und warum geändert hat; ohne Kennung alle | Schritt 7 |
| `python -m nachweis vergleich baseline/1.0` | zwei Stände der Anforderungen lesen, Änderungen farbig bis auf den Buchstaben | siehe „Ausprobieren“: Nach Schritt 4 gibt es noch keinen Unterschied |
| `python -m nachweis kennung SEC` | die nächste freie Kennung eines Bereichs nennen, hier `req~SEC-0002~1` | vor jeder neuen Anforderung |
| `python -m nachweis init` | die Grundausstattung in einem neuen Projekt anlegen | kein Schritt: Das Beispiel ist schon eingerichtet |
| `python -m nachweis umziehen` | ein bestehendes Projekt unter den Ordner `nachweis/` umziehen, wie es 1.12.0 bei diesem Beispiel getan hat | kein Schritt; siehe „Ausprobieren“ |
| `python -m nachweis oft help` | OpenFastTrace in der festgelegten Version direkt aufrufen | kein Schritt: `pruefen` übernimmt das |

## Durchspielen

Voraussetzungen: Python ≥ 3.11 mit `nachweis` und `pytest`, für Schritt 6 auch `mutmut==3.10.0`, Git und
Node.js. Die Befehle laufen in einer
Kopie dieses Ordners, nicht im Repository des Werkzeugs:

```bash
cp -r beispiel ../temperaturlogger
cd ../temperaturlogger
```

**1. Stand anlegen.** Das Projekt wird ein eigenes Git-Repository:

```bash
git init
git add -A
git commit -m "Anforderungen, Umsetzung und Nachweise"
```

**2. Tests und Nachweis.** Die Tests schreiben ihr Ergebnis als JUnit-XML, `nachweis ci` prüft die Kette und
erzeugt die Dokumente:

```bash
python -m pytest --junitxml=ausgabe/junit.xml
python -m nachweis ci
```

Ergebnis: `req~PFM-0001` ist begründet nicht umgesetzt, `req~USE-0001` optional, alle anderen sind erfüllt – keine offen.
Abnahmeprotokoll und Prüfzeugnis in `ausgabe/` sind noch Entwürfe, denn es gibt keine Baseline: Der
Auftraggeber hat den Anforderungsstand nicht freigegeben.

**3. Freigabe.** Das Freigabedokument führt alle Anforderungen im Wortlaut auf – Verbindlichkeit, Aussage,
Nachweisarten und Szenarien – und hat ein Unterschriftsfeld für den Auftraggeber:

```bash
python -m nachweis freigabe --baseline baseline/1.0
```

Die Ausgabe nennt `K-001` als fällig mit dieser Freigabe. Das Freigabedokument führt unter „Klärungen“ die
offenen Punkte auf, die Annahme `K-002` als „mit dieser Freigabe bestätigt“ und die abgeschlossenen Punkte `K-003` bis
`K-005` mit ihrer Antwort. Danach stehen unter „Begriffe“ die drei aus dem Glossar; die Ausgabe sagt „3 Begriffe gelten mit
dieser Freigabe als bestätigt“. Der Auftraggeber unterschreibt `ausgabe/freigabe-baseline-1.0.pdf`. Im Beispiel steht die
erzeugte Datei für das unterschriebene Dokument:

```bash
mkdir nachweis/freigaben
cp ausgabe/freigabe-baseline-1.0.pdf nachweis/freigaben/baseline-1.0-unterschrieben.pdf
```

Daneben kommt der Freigabedatensatz `nachweis/freigaben/baseline-1.0.toml`. Er nennt den freigegebenen Commit aus
Schritt 1 (`git rev-parse --short=12 HEAD`):

```toml
baseline        = "baseline/1.0"
commit          = "<Commit aus Schritt 1>"
datum           = 2026-12-05
freigegeben_von = "M. Muster, Muster GmbH"
dokument        = "baseline-1.0-unterschrieben.pdf"
```

Freigabe einchecken, dann setzt ein Mensch den Tag auf den freigegebenen Commit, also den vor dem
Freigabe-Commit:

```bash
git add -A
git commit -m "Freigabe baseline/1.0"
git tag -a baseline/1.0 -m "Freigabe baseline/1.0" HEAD~1
```

**4. Abnahme.** Derselbe Befehl wie in Schritt 2:

```bash
python -m nachweis ci
```

Ergebnis wie in Schritt 2, jetzt ohne Entwurfsvermerk. `ausgabe/abnahmeprotokoll.pdf` und
`ausgabe/nachweismatrix.pdf` sind abnahmefähig, daneben `ausgabe/nachweismatrix.csv` zum Auswerten. Das Protokoll führt `req~PFM-0001` unter „Begründete
Abweichungen“ mit der Begründung aus der Analyse und nennt „1 optionale Anforderung nicht umgesetzt“. Unter den
offenen Punkten stehen `K-001` und `K-002` als „Offene Klärungen (ohne Einfluss auf das Urteil)“; die Prüfung
erinnert daran, die mit der Freigabe bestätigte Annahme `K-002` als geklärt nachzutragen.

Im selben Lauf entsteht das Prüfzeugnis: `ausgabe/pruefzeugnis.pdf` für Menschen, `ausgabe/pruefzeugnis.json`
für Werkzeuge. Es nennt je Anforderung den Wortlaut und die Belege; die Übersicht sagt, wie jede belegt ist
und auf welcher Seite sie steht. Auf der ersten Seite jedes Dokuments stehen die Logos von Auftraggeber und
Auftragnehmer aus `nachweis/logos/`, eingetragen in `nachweis.toml` unter `[projekt]`. Hinge es an einem Release, wäre es für das nächste System, was das Prüfzeugnis des
Sensormoduls für den Temperaturlogger ist:

```bash
python -m nachweis sichte ausgabe/pruefzeugnis.json
```

Ergebnis: „Prüfsumme: passt“ und „Abnahmefähig: ja“.

**5. Dokumente.** In `ausgabe/` liegen jetzt vier PDF: Freigabedokument, Abnahmeprotokoll, Nachweismatrix und
Prüfzeugnis. Auf jeder Seite stehen die Kopf- und die Fußzeile aus `nachweis.toml`. Freigabedokument und Abnahmeprotokoll
werden unterschrieben und nennen unten auf jeder Seite auch Baseline und Zeitpunkt, damit sich ein einzelnes Blatt zuordnen
lässt. Das Prüfzeugnis enthält auch die
interne Anforderung `req~MNT-0001`; mit `interne = false` unter `[pruefzeugnis]` wäre es ein Auszug für den Kunden ohne
sie.

**6. Mutation.** Ein Mutationslauf zeigt, ob die Tests eine Änderung am Code bemerken. Er läuft nicht bei
jedem Push, sondern etwa nächtlich; `nachweis` startet das Werkzeug nicht, sondern liest sein Ergebnis und
hält es in einem Vermerk fest, der eingecheckt wird:

```bash
mutmut run
python -m nachweis mutation
git add nachweis/nachweise/mutation.json
git commit -m "Mutationsvermerk"
```

mutmut (Version 3.10) mutiert nur `src/` – eingestellt in `pyproject.toml` – und arbeitet in `mutants/`; der
Ordner steht in der `.gitignore`. Danach wie in Schritt 2 Tests und `python -m nachweis ci`.

Ergebnis: Die Spalte Mutation der Nachweismatrix nennt bei `req~SAF-0001` „1 von 1 erkannt (gesamte Testsuite,
Lauf vom …)“ und bei den anderen Anforderungen mit Code entsprechend. mutmut sagt nicht, welcher Test einen Mutanten erkannt hat – daher „gesamte Testsuite“. Ein
überlebender Mutant stünde dort als Hinweis; das Ergebnis der Anforderung ändert er nicht.

**7. Historie.** Wer hat eine Anforderung wann geändert, was und warum? Das liest das Werkzeug aus Git:

```bash
python -m nachweis historie SAF-0001
```

Ergebnis: `SAF-0001` hat einen Eintrag, „neu, Revision 1“ aus Schritt 1 mit Datum, Commit und Autor, und darunter
„freigegeben in baseline/1.0 am 05.12.2026 von M. Muster, Muster GmbH, Revision 1“. „Ohne Änderungsvorschlag“ steht dabei,
weil das Beispiel seine Anforderungen fertig mitbringt; im echten Projekt steht dort der Vorschlag mit seiner Begründung.
Dasselbe liegt als `ausgabe/aenderungsprotokoll.pdf` und `ausgabe/aenderungsprotokoll.csv` bereit – für das Team, nicht
für den Auftraggeber. Ohne Kennung kommen alle Anforderungen.

## Ausprobieren

Jeder Versuch beginnt mit dem Stand aus Schritt 4 und endet mit `python -m pytest
--junitxml=ausgabe/junit.xml` und `python -m nachweis ci`.

| Versuch | Was passiert |
|---|---|
| In `src/temperaturlogger.py` die Grenze auf `30.0` setzen | Ein Test schlägt fehl, `req~SAF-0001` ist „nicht erfüllt“ |
| `ausprobieren/rust/alarm.rs` nach `tests/` kopieren und in `nachweis.toml` `junit = ["ausgabe/junit.xml", "ausprobieren/rust/nextest.xml"]` setzen | Ein zweiter Test belegt `req~SAF-0001`, diesmal in Rust und in einem Modul. Er ist durchgefallen, weil die Grenze in dieser Datei auf 30 °C steht: `req~SAF-0001` ist „nicht erfüllt“. Rust muss nicht installiert sein, der Bericht von cargo-nextest liegt daneben |
| Dazu im Verweis in `tests/alarm.rs` `tests.alarm_ueber_28_grad` durch `tests::alarm_ueber_28_grad` ersetzen, wie der Test in Rust heißt | Die Prüfung meldet den Verweis mit Zeile und richtiger Schreibweise. Ohne diese Meldung fiele der durchgefallene Test still weg |
| Statt der Doppelpunkte dort `->` durch `=>` ersetzen, ein Schreibfehler | Auch ihn meldet die Prüfung mit Zeile und der richtigen Schreibweise, `[utest~<testname>~1->req~SAF-0001~1]` |
| Eine Datei `tests/alarm.rb` mit der Zeile `# [utest~alarm_geprüft~1->req~SAF-0001~1, req~USE-0003~1]` anlegen | Ruby liest weder OpenFastTrace noch `nachweis`. Die Prüfung meldet den Verweis und nennt die Einstellung, die fehlt. Mit `weitere_dateitypen = [".rb"]` in `nachweis.toml` ist sie wieder grün, und der Verweis zählt für beide Anforderungen: Beide sind „nicht geprüft“, denn zu diesem Test gibt es kein Ergebnis |
| Beide Messprotokolle `mp-01-*.toml` löschen | `req~FNC-0001` ist „nicht geprüft“. Die Prüfung nennt sie unter „Offen“ und endet mit `Ergebnis: kein Fehler, 1 Anforderung offen`: Es fehlt etwas, aber nichts ist kaputt |
| Dazu in `src/temperaturlogger.py` im Verweis `req~SEC-0001~1` durch `req~SEC-0010~1` ersetzen, ein Tippfehler | Der Verweis steht mit Datei und Zeile unter „Fehler“, `diese Anforderung gibt es nicht`. Offen ist jetzt auch `SEC-0001`, denn ihr fehlt die Umsetzung: `Ergebnis: 1 Fehler, 2 Anforderungen offen` |
| Die Analyse `an-01-knopfzelle.toml` löschen | `req~PFM-0001` ist „nicht geprüft“, die Prüfung nennt sie unter „Offen“ |
| Bei `req~PFM-0001` die Verbindlichkeit auf `MUST` setzen (nur zum Ausprobieren, ohne neue Revision) | „nicht erfüllt“: Eine Muss-Anforderung lässt sich nicht wegbegründen |
| Eine Funktion mit `# [impl->req~USE-0001~1]` ergänzen, ohne Test | `req~USE-0001` ist „nicht geprüft“: Umgesetzt braucht auch eine `MAY`-Anforderung einen bestandenen Test |
| In der Spezifikation die Grenze auf 30 °C ändern und die Kennung auf `req~SAF-0001~2` erhöhen | Die Verweise auf `~1` stehen unter „Fehler“ und `SAF-0001` unter „Offen“, bis Code und Tests nachgezogen sind; `python -m nachweis freigabe --baseline baseline/1.1` nennt die Änderung Rev. 1 → Rev. 2 mit „kein Grund angegeben“ und zeigt die bisherige Fassung über der neuen |
| Dazu unter `Verbindlichkeit: MUST` eine Leerzeile, die Zeile `Änderungsgrund: Das Gerät hängt jetzt in der Sonne, 28 °C sind dort normal.` und wieder eine Leerzeile einfügen | Das Freigabedokument nennt den Grund bei `req~SAF-0001`, und der Hinweis der Prüfung ist weg |
| Diese Änderung noch nicht einchecken und `python -m nachweis vergleich` aufrufen | `ausgabe/vergleich.pdf` enthält alle Anforderungen im Wortlaut. Bei `req~SAF-0001` ist „28 °C“ rot und durchgestrichen, „30 °C“ grün und unterstrichen, ebenso Revision und Änderungsgrund; alles andere steht ohne Farbe da |
| Diese Änderung einchecken und `python -m nachweis historie SAF-0001` aufrufen | Die Historie hat einen zweiten Eintrag „Revision 1 → 2“; „28 °C“ steht darin als entfernt, „30 °C“ als neu |
| In der Spezifikation bei `req~FNC-0001` „weicht sein Messwert“ durch „weichen seine Messwerte“ ersetzen und die beiden Szenarien von `req~SAF-0001` vertauschen, dann `python -m nachweis vergleich baseline/1.0 --nur-geaenderte` | Im Wort sind nur die neuen Buchstaben kräftig markiert, der Rest ist blass. Das verschobene Szenario steht blass an beiden Stellen, mit „verschoben, war hier“ und „verschoben, steht jetzt hier“ |
| In der Spezifikation `req~USE-0001~1` in `req~USE-0009~1` umbenennen (nur zum Ausprobieren: Eine Kennung ändert sich sonst nie) und einchecken; dann eine Datei `umstellung.csv` mit den Zeilen `alt;neu` und `req~USE-0001;req~USE-0009` anlegen und in `nachweis.toml` `umstellungen = ["umstellung.csv"]` setzen | `python -m nachweis historie USE-0009` führt die Historie fort: „Kennung umgestellt: req~USE-0001 → req~USE-0009“. Ohne die Datei stünde `USE-0001` als entfallen und `USE-0009` als neu da |
| In `nachweis/glossar.md` beim Alarm „ohne Ton“ durch „mit einem Ton“ ersetzen und einchecken, die Anforderungen nicht anfassen | `python -m nachweis freigabe --baseline baseline/1.1` nennt „Alarm geändert“, und das Freigabedokument zeigt beide Bedeutungen. Bei `req~SAF-0001` und `req~USE-0004` steht „Revision gleich“: Hier ist zu entscheiden, ob sie jetzt etwas anderes verlangen |
| In `nachweis/glossar.md` beim Alarm die Bedeutung löschen | Die Prüfung meldet „Alarm: leere Bedeutung“, und `python -m nachweis freigabe --baseline baseline/1.1` erzeugt kein Dokument |
| Das Bild `openspec/specs/temperaturlogger/bilder/statusleuchte.png` mit `nachweis/logos/muster-gmbh.png` überschreiben, den Text nicht anfassen | `python -m nachweis freigabe --baseline baseline/1.1` führt `req~USE-0002` unter „Text geändert, Revision gleich“ und zeigt das bisherige Bild über dem neuen, mit dem Vermerk „Bild geändert“ |
| Das Bild löschen | Die Prüfung meldet: „bilder/statusleuchte.png“ nicht gefunden |
| In `statusleuchte` die Farbe `rot` durch `gelb` ersetzen | `req~USE-0004` ist „nicht erfüllt“ und mit ihr die Oberanforderung `req~USE-0002`; der andere Teil bleibt „erfüllt“ |
| Bei der Statusleuchte die Kennung auf `req~USE-0002~2` erhöhen, die Teile nicht anpassen | Die Prüfung meldet beide Teile, bis jemand sie angesehen und ihre Zeile `Teil von:` angepasst hat |
| Bei `req~SEC-0001` die Verbindlichkeit auf `MUST NOT` setzen | Die Prüfung meldet die frühere Schreibweise und nennt die neue: Seit 1.13.0 sagt ein Verbot, was gilt |
| In `sende` die Abfrage der Kopplung entfernen, also immer `list(messwerte)` zurückgeben | Der Negativtest schlägt an, `req~SEC-0001` ist „nicht erfüllt“ |
| In `nachweis.toml` `interne = false` setzen | Das Prüfzeugnis ist ein „Auszug ohne interne Anforderungen“, `req~MNT-0001` fehlt darin; Freigabedokument, Abnahmeprotokoll und Matrix bleiben vollständig |
| `python -m nachweis umziehen --ordner anforderungen` aufrufen | Alles aus `nachweis/` liegt unter `anforderungen/`, und `nachweis.toml` nennt die neuen Pfade. Die Ausgabe zählt auf, wo die alten noch stehen, etwa hier im README, in `pyproject.toml` und in `tests/test_bestandteile.py`. Committet ist nichts: `git reset --hard` nimmt alles zurück |
| Eine neue Datei anlegen, ohne sie einzuchecken | Alle Dokumente sind Entwurf und nennen die Datei |
| Nach Schritt 6 in `alarm` den Docstring ändern | Die Spalte Mutation meldet „veraltet: Code oder Tests geändert seit dem Lauf“ bis zum nächsten Mutationslauf; das Ergebnis bleibt „erfüllt“ |
| In `nachweis/nachweise/in-02-sensormodul-pruefzeugnis.json` ein Ergebnis von Hand ändern, etwa „nicht erfüllt“ statt „erfüllt“ | `python -m nachweis sichte` meldet „Prüfsumme: passt NICHT“ und endet mit 1: Der Bericht ist nicht mehr der, den das Sensormodul erzeugt hat |
| In `bestandteile.toml` die Version auf `2.2.0` setzen | Beide Tests in `tests/test_bestandteile.py` schlagen fehl: Code und Inspektion nennen 2.1.0. Erst eine neue Inspektion des neuen Prüfzeugnisses schließt den Wechsel ab |
