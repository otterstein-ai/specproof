# Beispiel: Temperaturlogger

Ein kleines, vollständiges Projekt mit `nachweis`. Es hat sechs Anforderungen: je eine für jede Art von
Beleg, je eine für die beiden Wege, eine Anforderung ohne Umsetzung abzuschließen, und eine für einen
Bestandteil aus einem anderen Repository:

| Anforderung | Verbindlichkeit | Verlangter Beleg | Wo der Beleg liegt |
|---|---|---|---|
| `req~SAF-0001` – Alarm über 28 °C | `MUST` | Umsetzung und automatischer Test (`impl, utest`) | `src/temperaturlogger.py`, `tests/test_temperaturlogger.py` |
| `req~FNC-0001` – ±0,5 K | `MUST` | Messung (`meas`) | `nachweise/mp-01-messgenauigkeit.toml` |
| `req~REG-0001` – Typenschild | `MUST` | Inspektion (`insp`) | `nachweise/in-01-typenschild.toml` |
| `req~PFM-0001` – ein Jahr mit CR2032 | `SHOULD` | Messung (`meas`) – stattdessen begründet: technisch nicht umsetzbar | `nachweise/an-01-knopfzelle.toml` |
| `req~USE-0001` – Anzeige in °F | `MAY` | keiner, solange nicht umgesetzt | – |
| `req~INF-0001` – Sensormodul 2.1.0 | `MUST` | Inspektion (`insp`) seines Prüfzeugnisses | `bestandteile.toml`, `nachweise/in-02-sensormodul.toml`, Bericht und PDF daneben |

Die Anforderungen stehen in `openspec/specs/temperaturlogger/spec.md`, die Verbindlichkeit jeweils in der
Zeile `Verbindlichkeit:`. Code und Tests verweisen per Kommentar auf ihre Kennung, etwa
`# [impl->req~SAF-0001~1]`; die Protokolle nennen sie im Feld `kennung`.
Die Einstellungen stehen in `nachweis.toml`, die Regeln in den
[Konventionen](../docs/konventionen.md).

**Kundendokument.** Der Auftraggeber hat ein Lastenheft mit eigenen Nummern geliefert. Seine Liste steht in
`kunde/lastenheft.csv` (in `nachweis.toml` unter `[kundendokument]`): `LH-1.1` greift `req~SAF-0001` auf,
`LH-1.2` greift `req~FNC-0001` auf, beide über die Zeile `Kundenkennung:`. `LH-1` ist eine Kapitelüberschrift
und entfällt mit diesem Grund. Ohne eine dieser Zeilen meldete `python -m nachweis pruefen` die
Kennung als nicht aufgegriffen, und die Abnahme bliebe offen. Freigabedokument und Prüfzeugnis zeigen die
Zuordnung in einem eigenen Abschnitt. Der akustische Alarm zu `LH-1.1` ist bewusst nicht übernommen; das steht
mit Grund in `kunde/nicht-uebernommen.csv`, und das Freigabedokument führt es unter „Bewusst nicht übernommen“.

**Klärungsliste.** Was der Auftraggeber noch klären muss, steht in `docs/klaerungen.md` (in `nachweis.toml` unter
`[klaerungen]`): eine offene Frage zum Alarm mit der Frist `baseline/1.0`, eine offene Annahme zur
Messgenauigkeit und eine geklärte Frage zur Knopfzelle. Die offenen Punkte je Zuständigem gibt

```bash
python -m nachweis klaerungen
```

aus, als `ausgabe/klaerungen.pdf` zum Verschicken; mit `--zustaendig` nur die eines Zuständigen.

**Bestandteil.** Das Sensormodul entsteht in einem eigenen Repository und weist seine Anforderungen selbst mit
`nachweis` nach; an jedes Release hängt es sein Prüfzeugnis. Die Stückliste `bestandteile.toml` nennt Version,
Fundort und Prüfsumme – die Adressen sind Muster. Ein Prüfer hat den Bericht heruntergeladen, neben den
Inspektionsdatensatz gelegt und gesichtet:

```bash
python -m nachweis sichte nachweise/in-02-sensormodul-pruefzeugnis.json
```

Ergebnis: „Prüfsumme: passt“ mit demselben Wert wie in der Stückliste und „Abnahmefähig: ja“. Zwei Tests in
`tests/test_bestandteile.py` prüfen, dass Code (`SENSORMODUL` in `src/temperaturlogger.py`), Stückliste und
jüngste Inspektion dieselbe Version nennen. Wie das im Einzelnen geht: Konventionen, Abschnitt 12.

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

Ergebnis: vier Anforderungen erfüllt, eine begründet nicht umgesetzt, eine optional – keine offen.
Abnahmeprotokoll und Prüfzeugnis in `ausgabe/` sind noch Entwürfe, denn es gibt keine Baseline: Der
Auftraggeber hat den Anforderungsstand nicht freigegeben.

**3. Freigabe.** Das Freigabedokument führt alle Anforderungen im Wortlaut auf – Verbindlichkeit, Aussage,
Nachweisarten und Szenarien – und hat ein Unterschriftsfeld für den Auftraggeber:

```bash
python -m nachweis freigabe --baseline baseline/1.0
```

Die Ausgabe nennt `K-001` als fällig mit dieser Freigabe. Das Freigabedokument führt unter „Klärungen“ die
offenen Punkte auf, die Annahme `K-002` als „mit dieser Freigabe bestätigt“ und die geklärte Frage `K-003` mit
ihrer Antwort. Der Auftraggeber unterschreibt `ausgabe/freigabe-baseline-1.0.pdf`. Im Beispiel steht die
erzeugte Datei für das unterschriebene Dokument:

```bash
mkdir freigaben
cp ausgabe/freigabe-baseline-1.0.pdf freigaben/baseline-1.0-unterschrieben.pdf
```

Daneben kommt der Freigabedatensatz `freigaben/baseline-1.0.toml`. Er nennt den freigegebenen Commit aus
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

Ergebnis: vier erfüllt, kein Entwurfsvermerk. `ausgabe/abnahmeprotokoll.pdf` und
`ausgabe/nachweismatrix.pdf` sind abnahmefähig, daneben `ausgabe/nachweismatrix.csv` zum Auswerten. Das Protokoll führt `req~PFM-0001` unter „Begründete
Abweichungen“ mit der Begründung aus der Analyse und nennt „1 optionale Anforderung nicht umgesetzt“. Unter den
offenen Punkten stehen `K-001` und `K-002` als „Offene Klärungen (ohne Einfluss auf das Urteil)“; die Prüfung
erinnert daran, die mit der Freigabe bestätigte Annahme `K-002` als geklärt nachzutragen.

Im selben Lauf entsteht das Prüfzeugnis: `ausgabe/pruefzeugnis.pdf` für Menschen, `ausgabe/pruefzeugnis.json`
für Werkzeuge. Es nennt je Anforderung den Wortlaut und die Belege; die Übersicht sagt, wie jede belegt ist
und auf welcher Seite sie steht. Auf der ersten Seite jedes Dokuments stehen die Logos von Auftraggeber und
Auftragnehmer aus `docs/logos/`, eingetragen in `nachweis.toml` unter `[projekt]`. Hinge es an einem Release, wäre es für das nächste System, was das Prüfzeugnis des
Sensormoduls für den Temperaturlogger ist:

```bash
python -m nachweis sichte ausgabe/pruefzeugnis.json
```

Ergebnis: „Prüfsumme: passt“ und „Abnahmefähig: ja“.

**5. Dokumente.** In `ausgabe/` liegen jetzt vier PDF: Freigabedokument, Abnahmeprotokoll, Nachweismatrix und
Prüfzeugnis. Mit `interne = false` unter `[pruefzeugnis]` wäre das Prüfzeugnis ein Auszug für den Kunden ohne
Anforderungen mit der Zeile `Sichtbarkeit: intern` – das Beispiel hat keine.

**6. Mutation.** Ein Mutationslauf zeigt, ob die Tests eine Änderung am Code bemerken. Er läuft nicht bei
jedem Push, sondern etwa nächtlich; `nachweis` startet das Werkzeug nicht, sondern liest sein Ergebnis und
hält es in einem Vermerk fest, der eingecheckt wird:

```bash
mutmut run
python -m nachweis mutation
git add nachweise/mutation.json
git commit -m "Mutationsvermerk"
```

mutmut (Version 3.10) mutiert nur `src/` – eingestellt in `pyproject.toml` – und arbeitet in `mutants/`; der
Ordner steht in der `.gitignore`. Danach wie in Schritt 2 Tests und `python -m nachweis ci`.

Ergebnis: Die Spalte Mutation der Nachweismatrix nennt bei `req~SAF-0001` „1 von 1 erkannt (gesamte Testsuite,
Lauf vom …)“. mutmut sagt nicht, welcher Test einen Mutanten erkannt hat – daher „gesamte Testsuite“. Ein
überlebender Mutant stünde dort als Hinweis; das Ergebnis der Anforderung ändert er nicht.

## Ausprobieren

Jeder Versuch beginnt mit dem Stand aus Schritt 4 und endet mit `python -m pytest
--junitxml=ausgabe/junit.xml` und `python -m nachweis ci`.

| Versuch | Was passiert |
|---|---|
| In `src/temperaturlogger.py` die Grenze auf `30.0` setzen | Ein Test schlägt fehl, `req~SAF-0001` ist „nicht erfüllt“ |
| Das Messprotokoll löschen | `req~FNC-0001` ist „nicht geprüft“, die Prüfung meldet eine Lücke |
| Die Analyse `an-01-knopfzelle.toml` löschen | `req~PFM-0001` ist offen („nicht geprüft“), die Prüfung meldet eine Lücke |
| Bei `req~PFM-0001` die Verbindlichkeit auf `MUST` setzen (nur zum Ausprobieren, ohne neue Revision) | „nicht erfüllt“: Eine Muss-Anforderung lässt sich nicht wegbegründen |
| Eine Funktion mit `# [impl->req~USE-0001~1]` ergänzen, ohne Test | `req~USE-0001` ist „nicht geprüft“: Umgesetzt braucht auch eine `MAY`-Anforderung einen bestandenen Test |
| In der Spezifikation die Grenze auf 30 °C ändern und die Kennung auf `req~SAF-0001~2` erhöhen | Die Verweise auf `~1` sind veraltet, bis Code und Tests nachgezogen sind; `python -m nachweis freigabe --baseline baseline/1.1` nennt die Änderung Rev. 1 → Rev. 2 |
| Eine neue Datei anlegen, ohne sie einzuchecken | Alle Dokumente sind Entwurf und nennen die Datei |
| Nach Schritt 6 in `alarm` den Docstring ändern | Die Spalte Mutation meldet „veraltet: Code oder Tests geändert seit dem Lauf“ bis zum nächsten Mutationslauf; das Ergebnis bleibt „erfüllt“ |
| In `nachweise/in-02-sensormodul-pruefzeugnis.json` ein Ergebnis von Hand ändern, etwa „nicht erfüllt“ statt „erfüllt“ | `python -m nachweis sichte` meldet „Prüfsumme: passt NICHT“ und endet mit 1: Der Bericht ist nicht mehr der, den das Sensormodul erzeugt hat |
| In `bestandteile.toml` die Version auf `2.2.0` setzen | Beide Tests in `tests/test_bestandteile.py` schlagen fehl: Code und Inspektion nennen 2.1.0. Erst eine neue Inspektion des neuen Prüfzeugnisses schließt den Wechsel ab |
