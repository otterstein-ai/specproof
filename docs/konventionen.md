# Konventionen

Verbindlich für jedes Projekt, das dieses Werkzeug nutzt. `python -m nachweis pruefen` setzt Kennung,
Feldzeilen, `Needs:`-Zeile und Eindeutigkeit (Abschnitt 2), die Verknüpfungen (Abschnitte 4 und 5) und die
Baseline-Regel (Abschnitt 7) durch; die Struktur aus Abschnitt 1 prüft `python -m nachweis validiere`
(OpenSpec im strengen Modus). `python -m nachweis ci` führt beides aus.

## 1. Anforderungen schreiben (OpenSpec)

- Anforderungen stehen in `openspec/specs/<faehigkeit>/spec.md`, dem **gültigen Stand**. Änderungen laufen
  als Vorschlag unter `openspec/changes/<name>/` und gehen beim Archivieren in den gültigen Stand über.
- Text auf Deutsch. Die Überschriften der Struktur und die Schlüsselwörter der Verbindlichkeit bleiben
  englisch, weil OpenSpec sie prüft.
- Die Verbindlichkeit steht **nur** in der Zeile `Verbindlichkeit:` (Abschnitt 2), nicht im Satz. Die Aussage
  beschreibt das Verhalten im Indikativ. Satzmuster nach EARS: immer gültig („Das Gerät speichert …“),
  ereignisgesteuert („Wenn …, löst das Gerät … aus“), zustandsgesteuert („Solange …, zeigt …“), unerwünschtes
  Verhalten („Falls …, dann …“).
- Jede Anforderung hat mindestens ein Szenario (`#### Scenario:` mit **WHEN**/**THEN**). Das Szenario ist
  das Abnahmekriterium.
- Der Auftraggeber gibt nur Anforderungen frei. Die Einleitung einer Spezifikation (`## Purpose`) steht nicht im
  Freigabedokument; was gelten soll, gehört in eine Anforderung.

## 2. Kennung, Feldzeilen und Nachweisarten

Unter der Überschrift, jeweils auf eigener Zeile:

    ### Requirement: Alarm bei Übertemperatur
    `req~SAF-0001~1`

    Verbindlichkeit: MUST

    Wenn die gemessene Temperatur 28 °C überschreitet, löst das Gerät einen Alarm aus.

    Needs: impl, utest

- **Kennung** = `typ~kurzname~revision`, Typ `req`. Sie steht in Backticks, sonst stellt Markdown die Tilden
  als Durchstreichung dar. **Genau eine** Kennung je Anforderung.
- **Kurzname mit Legende** (Voreinstellung, `python -m nachweis init` legt die Legende an): `<KÜRZEL>-<NNNN>` –
  ein Kürzel aus dem Abschnitt `[kuerzel]` in `nachweis.toml`, ein Bindestrich und eine vierstellige Nummer,
  fortlaufend je Kürzel: `req~SEC-0001~1`, im Text „SEC-0001 Rev. 1“. Die nächste freie Kennung nennt
  `python -m nachweis kennung SEC`; sie zählt auch Nummern aus archivierten Vorschlägen. Mehr unter
  „Bereichskürzel“ am Ende dieses Abschnitts.
- **Kurzname ohne Legende:** klein, ohne Umlaute, mit Bindestrichen, etwa `req~alarm~1`. Ein Projekt mit
  Legende hat nur Kurznamen mit Kürzel; `python -m nachweis pruefen` meldet jeden anderen.
- **Eine Kennung ändert sich nie** – nicht beim Umbenennen der Überschrift, nicht beim Wechsel des Bereichs;
  sonst reißen die Verweise in Code, Tests und Nachweisen. Sie ist im ganzen Repository eindeutig und wird nie
  wiederverwendet, auch nicht nach dem Streichen. Hat ein Projekt seine Kennungen doch einmal als Ganzes
  umgestellt, etwa auf eine Legende, hält `[historie] umstellungen` alte und neue fest (Abschnitt 16).
- **Verbindlichkeit**: genau eine Zeile mit einer der drei Stufen unten. Ein Schlüsselwort (`MUST`, `SHALL`,
  `SHOULD`, `MAY`, `REQUIRED`, `RECOMMENDED`, `OPTIONAL`) in der Aussage meldet die Prüfung; als Wort im
  Text gehört es in Backticks.
- **Sichtbarkeit** (optional): `Sichtbarkeit: intern` kennzeichnet eine Anforderung, die nicht in einen
  Auszug für den Kunden gehört (`interne = false` im Abschnitt `[pruefzeugnis]`, Abschnitt 8). Ohne Zeile ist
  sie für alle sichtbar. Ein anderer Wert ist ein Befund.
- **Kundenkennung** (optional, ab 1.6.0): `Kundenkennung: LH-017, Kap. 4.2.1` nennt die Kennungen aus dem
  Dokument des Auftraggebers, die die Anforderung aufgreift – durch Kommas getrennt, auch auf mehreren Zeilen.
  Eine Kennung mit Komma ist deshalb nicht darstellbar. Eine leere oder in derselben Anforderung doppelt
  genannte Kennung ist ein Befund, ebenso eine Kundenkennung an einer Anforderung mit `Sichtbarkeit: intern`:
  Was der Kunde verlangt hat, gehört in jeden Auszug für ihn. Den Abgleich mit dem Kundendokument beschreibt
  Abschnitt 13.
- **Teil von** (optional, ab 1.9.0): `` Teil von: `req~FNC-0010~1` `` macht die Anforderung zur Teilanforderung
  dieser Oberanforderung – höchstens eine Zeile, genau eine Kennung mit Revision in Backticks. Mehr in
  Abschnitt 15.
- **Änderungsgrund** (optional, ab 1.10.0) sagt dem Auftraggeber, warum eine schon freigegebene Anforderung geändert
  wurde. Der Text ist frei und reicht bis zur nächsten Leerzeile oder Feldzeile, darf also über mehrere Zeilen gehen:

      Verbindlichkeit: MUST

      Änderungsgrund: Der Sensorhersteller gibt eine Messabweichung von 2 °C an; der Alarm
      kommt deshalb früher (K-002).

      Wenn die gemessene Temperatur 26 °C überschreitet, löst das Gerät einen Alarm aus.

  Danach steht eine **Leerzeile**. Fehlt sie, zählt die Aussage zum Grund, und die Prüfung meldet, dass die Aussage
  fehlt; auch ein Feld ohne Text ist ein Befund. Mehrere solche Felder sind erlaubt. Schlüsselwörter und Kennungen
  darin zählen nicht. Ein bis zwei Sätze genügen: OpenSpec rechnet den Grund zur Länge der Anforderung, und über 500
  Zeichen besteht `python -m nachweis validiere` nicht. Wann ein Grund nötig ist, steht in Abschnitt 3.
- **Needs** nennt, welche Belege verlangt sind:

| Art | Bedeutung | Beleg |
|---|---|---|
| `impl` | Umsetzung | Tag im Code |
| `utest` | automatischer Test | Tag über der Testfunktion, Ergebnis aus JUnit-XML |
| `itest` | Integrations- oder Systemtest | wie `utest` |
| `negtest` | Negativtest: schlägt an, wenn der Schutz fehlt | wie `utest` |
| `insp` | Inspektion (Sichtprüfung, Review, Checkliste) | Nachweisdatensatz |
| `meas` | Messung | Nachweisdatensatz, optional mit Messwert und Grenzen |
| `demo` | Demonstration im Gebrauch | Nachweisdatensatz |
| `anal` | Analyse (Berechnung, Simulation, Modell) | Nachweisdatensatz |
| `req` | Teilanforderungen (Abschnitt 15) | jede Anforderung, die mit `Teil von:` auf sie zeigt, mit ihren eigenen Belegen |

Projekte ohne Software verlangen typischerweise nur `insp`, `meas`, `demo` und `anal`.

### Die drei Stufen und ihr Abschluss

Jede Stufe hat einen klaren Abschluss. Bis dahin ist die Anforderung **offen**.

| Stufe | heißt | abgeschlossen, wenn … |
|---|---|---|
| `MUST` | muss | umgesetzt und alle verlangten Nachweise bestanden („erfüllt“) |
| `SHOULD` | soll | wie `MUST` – **oder** mit Nachweis begründet ist, dass es nicht umsetzbar ist („begründet nicht umgesetzt“) |
| `MAY` | darf | nichts davon nötig: ohne Umsetzung „optional“. Ist sie umgesetzt, braucht sie bestandene Nachweise wie `MUST` |

- Eine Begründung ist ein Nachweisdatensatz mit dem Urteil „nicht umsetzbar“ (Abschnitt 5). Sie zählt nur,
  solange die Anforderung **nicht umgesetzt** ist: Zeigt ein Umsetzungs- oder Testverweis auf sie oder liegt
  ein bestandener oder durchgefallener Datensatz vor, gilt sie wie `MUST`, und die Begründung wird nur
  angezeigt. Ein roter Test lässt sich nicht wegbegründen.
- Bei `MUST` zählt eine Begründung wie ein nicht bestandener Beleg: Die Anforderung ist
  „nicht erfüllt“, bis sie geändert wird.
- Beispiele: „Die App läuft auf einem iPhone 11“ (`SHOULD`) – die Analyse zeigt, dass es technisch nicht geht,
  also Datensatz mit Begründung. „Die Ladezeit übersteigt 5 Sekunden nicht“ (`SHOULD`) – umsetzen und mit Test
  belegen.

**In Freigabedokument und Prüfzeugnis** steht die Verbindlichkeit fett und in Worten unmittelbar vor der
Aussage – „Muss:“, „Soll:“ oder „Darf:“, die Spalte „heißt“ oben – und in der Merkmalszeile als „Verbindlichkeit
MUST“ (ab 1.7.0). Ein Szenario, das auf eine Seite passt, steht dort ungeteilt.

### Verbote

Ein Satz sagt, **was gilt**, nie das verbotene Verhalten. So stimmt er auch dort, wo seine Zeile `Verbindlichkeit:`
fehlt: im Diff, in einem Auszug, in einer Mail. Zwei Formen reichen für jedes Verbot:

| Form | Wann | Beispiel mit `MUST` |
|---|---|---|
| **Bedingung** („nur …“, „erst wenn …“) | es gibt einen erlaubten Weg | Das Gerät überträgt Messdaten an Dritte nur mit Zustimmung des Nutzers. |
| **Verneinung** („kein …“, „nie …“, „nicht …“) | es gibt keinen | Das Gerät speichert keine Standortdaten. |

- **Beleg:** Mindestens ein Szenario beschreibt den Fall, der abgewiesen wird oder nicht eintritt: „WHEN die Zustimmung
  fehlt, THEN verlässt kein Messwert das Gerät“. Bei einer Bedingung zeigt ein zweites den erlaubten Weg. Lässt sich
  der verbotene Fall herstellen, belegt ihn `negtest`; lassen sich nicht alle Wege testen, belegt `anal` oder `insp`
  den Rest.
- **`MUST NOT` und `SHOULD NOT`** gab es bis 1.12.0. Ihre Aussage beschrieb das verbotene Verhalten („Das Gerät
  überträgt Messdaten an Dritte“) und sagte allein gelesen das Gegenteil. Seit 1.13.0 meldet die Prüfung sie als Befund.
- **Umschreiben:** zuerst den Satz umkehren, dann `MUST` oder `SHOULD` eintragen. **Nie nur das Wort austauschen**: Aus
  dem Verbot würde eine Pflicht, und das kann die Prüfung nicht erkennen. Überschrift und Szenarien passen meist
  unverändert. Ob die Revision steigt, sagt Abschnitt 3.
- **Frühere Stände** bleiben, wie sie freigegeben wurden. Freigabedokument und Historie zeigen ein Verbot daraus weiter
  als „Darf nicht:“ oder „Soll nicht:“ mit `MUST NOT` oder `SHOULD NOT`.

### Bilder

Eine Anforderung kann ein Bild zeigen, etwa eine Ansicht des Bildschirms oder eine Zeichnung (ab 1.14.0). Es steht vor dem
ersten Szenario in einer eigenen Zeile, wie in Markdown üblich:

    Nach der Anmeldung erscheint die Startseite.

    ![Startseite nach der Anmeldung](bilder/startseite.png)

- **Datei:** PNG oder JPG im Repository, am besten im Ordner `bilder/` neben der `spec.md`; der Pfad gilt ab deren Ordner.
  PNG eignet sich für Zeichnungen und Bildschirmansichten, JPG für Fotos.
- **Beschreibung:** Sie steht im Freigabedokument unter dem Bild und im Prüfzeugnis an seiner Stelle. Szenarien verweisen
  mit ihr auf das Bild: „wie im Bild „Startseite nach der Anmeldung““.
- **Was gilt, steht im Satz.** Das Bild erläutert ihn. Ob Bild und Satz dasselbe sagen, prüft kein Werkzeug. Was nur im
  Bild zu sehen ist, lässt sich auch nicht einzeln belegen.
- **Freigabedokument:** Das Bild steht an seiner Stelle zwischen den Absätzen, höchstens so breit wie der Text und höchstens
  eine halbe Seite hoch. Beide Fassungen einer geänderten Anforderung zeigen ihr eigenes Bild.
- **Ersetzen:** neues Bild, neuer Dateiname, und die Revision steigt, wenn sich die Bedeutung ändert (Abschnitt 3). Wer die
  Datei unter gleichem Namen austauscht, ändert die Anforderung auch: Das nächste Freigabedokument führt sie unter „Text
  geändert, Revision gleich“ und vermerkt „Bild geändert“. Die Historie (Abschnitt 16) zeigt einen solchen Austausch nicht.
- **Vorschlag:** Das Bild liegt im Vorschlag neben dessen `spec.md`. `openspec archive` übernimmt nur den Text: Beim
  Archivieren kommt die Datei von Hand mit nach `openspec/specs/<faehigkeit>/bilder/`. Fehlt sie dort, meldet das die
  Prüfung.
- **Prüfung:** `python -m nachweis pruefen` meldet jedes Bild, das im Freigabedokument fehlen würde: an anderer Stelle als
  oben beschrieben, ohne Beschreibung, mit einer Webadresse, außerhalb des Repositorys, von Git ignoriert, nicht vorhanden
  oder kein lesbares PNG oder JPG. Die Schreibweise in Backticks oder in einem Codeblock ist Text.

### Alte Schreibweise

Eine Anforderung ohne Zeile `Verbindlichkeit:` mit `SHALL` im Satz (Format bis 1.0) gilt in allen
Versionen 1.x weiter, mit der Stufe `MUST`. Die Schlüsselwortprüfung der Aussage gilt nur für Anforderungen
mit Feldzeile. Freigabedokument und Prüfzeugnis setzen auch vor diesen Satz „Muss:“.

### Bereichskürzel

Die Legende in `nachweis.toml` ordnet jedem Kürzel aus drei Großbuchstaben einen Bereich zu. Welche Bereiche
ein Projekt hat, legt es selbst fest: nach Qualitätsmerkmalen wie in der Standardlegende unten oder nach
Themen. Ohne den Abschnitt `[kuerzel]` gelten Kurznamen ohne Kürzel. Matrix, Bericht und PDF nennen je
Anforderung den Bereich.

    [kuerzel]
    SEC = "Security"
    SAF = "Safety"

Passt eine Anforderung in zwei Bereiche, gilt der, dessen Verletzung schwerer wiegt: Safety vor Security vor
allem anderen. Wechselt sie später den Bereich, behält sie ihre Kennung.

**Standardlegende** (legt `python -m nachweis init` an; Grundlage sind die Qualitätsmerkmale der
ISO/IEC 25010:2023, ergänzt um Schnittstellen und Recht):

| Kürzel | Bereich | gehört dazu |
|---|---|---|
| `FNC` | Funktion | was das System tut, Berechnungen, Genauigkeit |
| `PFM` | Leistung | Zeitverhalten, Verbrauch, Kapazität |
| `INF` | Schnittstellen | Protokolle, Datenformate, eingebundene Bestandteile |
| `SAF` | Safety | Schutz von Mensch und Umwelt vor Schaden durch das System |
| `SEC` | Security | Schutz von System und Daten vor Angriffen |
| `REL` | Zuverlässigkeit | Verfügbarkeit, Fehlertoleranz, Wiederanlauf |
| `USE` | Bedienbarkeit | Bedienung, Anzeige, Barrierefreiheit |
| `MNT` | Wartbarkeit | Änderbarkeit, Testbarkeit, Diagnose, Aktualisierung |
| `REG` | Normen und Recht | Gesetze, Normen, Kennzeichnung, Zulassung |

Übertragbarkeit (in der Norm „Flexibilität“) fehlt bewusst; ein Projekt, das sie braucht, ergänzt ein Kürzel.

## 3. Revision

- Ändert sich die **Bedeutung** einer Anforderung, steigt die Revision: `~1` → `~2`. Damit gelten alle
  Belege zu `~1` als veraltet, bis sie nachgezogen sind. Das ist gewollt: Jede Änderung erzwingt eine
  Nachprüfung. Eine andere Verbindlichkeit ist eine Bedeutungsänderung.
- Reine Umformulierung ohne Bedeutungsänderung behält die Revision. Im Zweifel erhöhen. Der Wechsel von
  der alten Schreibweise ins Feldformat mit `MUST` ist eine reine Umformulierung.
- Dasselbe gilt für ein Verbot, das von `MUST NOT` zu `MUST` oder von `SHOULD NOT` zu `SHOULD` wechselt, wenn der neue
  Satz **dasselbe verlangt**: Die Revision bleibt, die Belege gelten weiter. Nennt er eine Bedingung, die vorher nicht
  dastand, steigt sie. Das nächste Freigabedokument führt die Anforderung unter „Text geändert, Revision gleich“ und zeigt
  beide Fassungen. Als Änderungsgrund genügt „Verbot neu formuliert, Bedeutung unverändert“.
- Ein anderes Bild ist eine Änderung wie ein anderer Satz: Zeigt es etwas Neues, steigt die Revision; ist es nur schärfer
  oder übersichtlicher, bleibt sie.
- Umbenennen der Überschrift ändert die Kennung **nicht**.
- Eine geänderte Zeile `Kundenkennung:` ändert die Bedeutung nicht und behält die Revision. Weil die Zeile zum
  Text gehört, führt das nächste Freigabedokument die Anforderung unter „Text geändert, Revision gleich“; der
  Auftraggeber sieht die neue Zuordnung also bei der Freigabe.
- Dasselbe gilt für eine geänderte Zeile `Teil von:`. Steigt die Revision einer Oberanforderung, wird jede ihrer
  Teilanforderungen angesehen und ihr Verweis angepasst; vorher besteht die Prüfung nicht. Kommt ein Teil hinzu
  oder fällt einer weg, ändert sich meist die Bedeutung der Oberanforderung: Revision erhöhen (Abschnitt 15).
- **Änderungsgrund** (ab 1.10.0): Wird eine Anforderung geändert, die schon in einer freigegebenen Baseline steht,
  bekommt sie im selben Vorschlag eine Zeile `Änderungsgrund:` – in der Sprache des Auftraggebers, ohne Interna, gern
  mit Verweis auf die Klärungsliste („K-002“). Der Grund ändert die Bedeutung nicht und erhöht die Revision nicht; wer
  nur ihn ergänzt oder entfernt, hat die Anforderung nicht geändert.
- Ein Grund, der schon in der vorigen Baseline bei der Anforderung stand, gehört zu einer früheren Änderung und
  **zählt nicht** noch einmal. Beim nächsten Ändern wird er deshalb ersetzt. Bei zwei Änderungen seit der vorigen
  Baseline stehen zwei Zeilen da.
- Fehlt der Grund, steht im Freigabedokument „kein Grund angegeben“, und `python -m nachweis pruefen` nennt die
  Anforderung in einem Hinweis; die Prüfung besteht trotzdem. Hat sich nur die Zeile `Kundenkennung:` oder `Teil von:`
  geändert, ist kein Grund nötig.
- Ein KI-Assistent **erfindet keinen Grund**. Nennt ihn weder ein Mensch noch eine Unterlage, fragt er nach.

## 4. Verweise im Code und in Tests (OpenFastTrace-Tags)

- Umsetzung, als Kommentar über der Stelle:

      # [impl->req~SAF-0001~1]

- Test, als Kommentar **direkt über der Testfunktion**, in der langen Form mit dem Testnamen:

      # [utest~test_alarm_ueber_28_grad~1->req~SAF-0001~1]
      def test_alarm_ueber_28_grad(): ...

  Der Name im Tag muss dem Testnamen entsprechen, den der Testrahmen ins JUnit-XML schreibt. Daran ordnet
  der Nachweisgenerator das Ergebnis zu. Belegt ein Test mehrere Anforderungen, nennt **ein** Tag alle:
  `# [utest~test_alarm_ueber_28_grad~1->req~SAF-0001~1, req~USE-0002~1]`. Zwei Tags mit demselben Testnamen
  meldet OpenFastTrace als Duplikat.
- Das Kommentarzeichen richtet sich nach der Sprache (`//` in C, C++, TypeScript, `;` in Assembler).
- **Kein Verweis fällt still weg** (ab 1.17.1): OpenFastTrace übergeht ohne Hinweis, was nicht genau so geschrieben ist.
  Steht nach `[` oder `(` eine Nachweisart und nach einem Pfeil eine Anforderung des Projekts und liest das niemand, meldet
  `python -m nachweis pruefen` die Stelle mit Datei, Zeile und richtiger Schreibweise. Das trifft etwa ein Leerzeichen im
  Testnamen, eine fehlende Revision, `=>` statt `->`, eine vergessene Klammer oder einen Verweis über zwei Zeilen.
- **Fehler und offene Anforderungen getrennt** (ab 1.18.0): `python -m nachweis pruefen` nennt unter „Offen“ die Anforderungen,
  denen Umsetzung oder Beleg fehlt, und unter „Fehler“ alles andere. Ein Verweis auf eine Anforderung oder Revision, die nicht
  gilt, eine nicht verlangte Nachweisart und ein doppelter Name stehen dort je mit Datei und Zeile. Beides lässt die Prüfung
  scheitern; die letzte Zeile nennt beide Zahlen.
- Wer die Schreibweise in einem Kommentar erklärt, nimmt Platzhalter statt einer echten Kennung:
  `[utest~<testname>~1->req~<kurzname>~1]`.

### Dateitypen

OpenFastTrace liest Verweise aus den gängigen Quelltext- und Konfigurationsdateien (C, C++, Python, Java,
Rust, Go, TypeScript, YAML, TOML, JSON u. a.). Aus diesen Dateien liest `python -m nachweis` sie zusätzlich
und gibt sie OpenFastTrace mit: Assembler (`.s`, `.S`, `.asm`), VHDL (`.vhd`, `.vhdl`), Arduino (`.ino`),
Linkerskripte (`.ld`), CMake (`.cmake`, `CMakeLists.txt`), Make (`.mk`, `Makefile`) und PowerShell (`.ps1`).
Ein Verweis in Kurzform bekommt dabei Pfad und Zeile als Namen, etwa `impl~src-firmware-start.s-12~1`. Mehrere
Anforderungen in einem Verweis und Umlaute im Namen gehen dort wie in allen anderen Dateien (ab 1.17.1).
Steht ein Verweis in einem Typ, den niemand liest, etwa `.rb`, meldet ihn die Prüfung (ab 1.17.1). Weitere Typen ergänzt
das Projekt in `nachweis.toml`:

    [trace]
    weitere_dateitypen = [".vhi", "LIESMICH"]   # mit Punkt: Endung, sonst: Dateiname

Nur Typen ergänzen, die OpenFastTrace nicht selbst liest – sonst zählt jeder Verweis doppelt, und
OpenFastTrace meldet ein Duplikat. Dokumentation (`.md`, `.txt`, `.rst`) bleibt bewusst außen vor: Dort
stehen Verweise als Beispiele. Aus demselben Grund stehen Verweise in Testdaten nie wörtlich im Quelltext:
OpenFastTrace liest sie auch aus Zeichenketten.

### Testnamen und Zuordnung

- Der Name im Tag nennt den Test (`name` im JUnit-XML) oder seine Gruppe und den Test (`classname.name`).
  Bei GoogleTest ist die Gruppe die Testgruppe:

      // [utest~Zaehler.Init~1->req~FNC-0002~1]
      TEST(Zaehler, Init) { … }

- Gleichnamige Tests ohne Verweis stören nicht. Nennt ein Verweis ohne Gruppe einen Namen, der in mehreren
  Gruppen vorkommt, steht der Beleg als **„mehrdeutig“** mit den Gruppen in der Matrix, und die Anforderung
  ist „nicht geprüft“. Abhilfe: die Gruppe mitnennen. Bei pytest ist die Gruppe der Modulpfad, etwa
  `tests.test_alarm.test_init`.
- Varianten eines Tests zählen als ein Test; das schlechteste Ergebnis zählt. Das gilt für pytest-Parameter
  (`test_x[a]` → `test_x`), parametrisierte GoogleTest-Tests (`Inst/FooTest.DoesBlah/0` →
  `FooTest.DoesBlah`) und typisierte (`FooTest/0` → `FooTest`). Grenze: Typisierte GoogleTest-Tests mit selbst
  vergebenem Typnamen (`FooTest/Int`) erscheinen unter der Gruppe `Int`.
- **Rust** (ab 1.17.0): Unit-Tests stehen meist in einem Modul, und cargo-nextest schreibt sie als
  `tests::alarm_ueber_28_grad` ins JUnit-XML. Im Verweis stehen Punkte statt `::`:

      // [utest~alarm_ueber_28_grad~1->req~SAF-0001~1]
      #[test]
      fn alarm_ueber_28_grad() { … }

  Der Name der Funktion genügt. Gibt es ihn mehrmals, nennt der Verweis so viel vom Weg davor, wie nötig ist:

  | Test im Paket `geraet` | Verweis, vom kürzesten zum ganzen Weg |
  |---|---|
  | `fn alarm` in `mod tests` in `src/lib.rs` | `alarm`, `tests.alarm`, `geraet.tests.alarm` |
  | `fn alarm` in `mod tests` in `src/main.rs` | `alarm`, `tests.alarm`, `bin.geraet.tests.alarm`, `geraet.bin.geraet.tests.alarm` |
  | `fn start` in `tests/betrieb.rs` | `start`, `betrieb.start`, `geraet.betrieb.start` |

  Ein ganzer Weg geht vor: `geraet.tests.alarm` meint den Test aus `src/lib.rs`. Haben zwei Tests denselben ganzen Weg, etwa
  `mod betrieb` in `src/lib.rs` und die Datei `tests/betrieb.rs`, hilft nur Umbenennen. Einen Verweis mit `::` meldet
  `python -m nachweis pruefen` als Befund, denn OpenFastTrace übergeht ihn.

  Den Bericht schreibt `cargo nextest run --no-fail-fast` mit dieser Einstellung in `.config/nextest.toml`; in `nachweis.toml`
  steht dann `junit = ["target/nextest/default/junit.xml"]`:

      [profile.default.junit]
      path = "junit.xml"

- **Varianten von rstest** (ab 1.17.0) zählen wie die von pytest gemeinsam unter ihrer Funktion: `grenze::case_1` und
  `grenze::case_2_kalt` → `grenze`. Tests mit `#[ignore]` lässt cargo-nextest im Bericht weg. Fehlt deshalb eine Nummer, gilt der
  Test als übersprungen. Grenzen: Eine fehlende **letzte** Variante ist nicht zu erkennen. Varianten nur aus `#[values]` haben
  „kein Ergebnis“, weil ihre Namen (`grad_1_27`) von gewöhnlichen Funktionen nicht zu unterscheiden sind; mit mindestens einem
  `#[case]` zählen sie mit.
- Ein Testname, auf den ein Verweis zielt, besteht aus Buchstaben, Ziffern, Unterstrich, Bindestrich und
  Punkt und beginnt mit einem Buchstaben. Schreibt ein Testrahmen Freitext-Namen mit Leerzeichen ins JUnit-XML, braucht der belegende Test
  einen Namen in dieser Form. Was der Testrahmen schreibt, steht im JUnit-XML.

## 5. Manuelle Nachweise

Inspektion, Messung, Demonstration und Analyse werden als je eine TOML-Datei im Ordner der Nachweise abgelegt
(`nachweis/nachweise/`, Abschnitt 17) und im Git versioniert. Beispiel: [`tests/daten/mp-01-messgenauigkeit.toml`](../tests/daten/mp-01-messgenauigkeit.toml).

    kennung = "req~FNC-0001~1"   # Pflicht: Kennung MIT Revision
    methode = "messung"                 # Pflicht: inspektion | messung | demonstration | analyse
    version = "v1.1 (a3f9c2e)"          # Pflicht: geprüfter Stand (Version, Commit, Seriennummer …)
    datum   = 2026-12-03                # Pflicht
    pruefer = "M. Muster"               # Pflicht
    urteil  = "bestanden"               # Pflicht: bestanden | nicht bestanden | nicht umsetzbar
    begruendung = "…"                   # Pflicht bei „nicht umsetzbar“: warum es technisch nicht geht
    beschreibung = "…"                  # optional: Aufbau, Messmittel, Abweichungen
    anhaenge = ["mp-01-messwerte.csv"]  # optional: Dateien neben dem Datensatz

    [messwert]                          # optional
    wert = 0.3
    einheit = "K"
    min = -0.5
    max = 0.5

- Fehlt eine Pflichtangabe, bricht `python -m nachweis matrix` mit Datei und fehlender Angabe ab.
- `beschreibung`, `anhaenge` und `[messwert]` dienen der Nachvollziehbarkeit. Das Werkzeug wertet nur das
  `urteil` aus und vergleicht den Messwert nicht mit den Grenzen.
- **Begründung:** Das Urteil „nicht umsetzbar“ belegt, dass eine Anforderung technisch nicht umsetzbar ist –
  meist mit der Methode `analyse`, auch `messung`, `demonstration` oder `inspektion`. Die Begründung ist der
  Nachweis; Anhänge (Analyse, Messwerte, Herstellerangabe) gehören daneben. Was sie bewirkt, hängt von der
  Stufe ab (Abschnitt 2).
- **Verlauf:** Liegen zu einer Anforderung und einer Methode mehrere Datensätze zur aktuellen Revision vor,
  zählt der mit dem jüngsten Datum; am selben Tag das schlechteste Urteil (nicht bestanden vor nicht
  umsetzbar vor bestanden). Die übrigen stehen in der Matrix als Verlauf. Eine Nachbesserung ist also ein
  neuer Datensatz mit neuem Datum; der alte bleibt liegen.
- Ein Datensatz zu einer älteren Revision gilt als **veraltet** und zählt nicht.
- Die Methode bestimmt die Nachweisart: inspektion → `insp`, messung → `meas`, demonstration → `demo`,
  analyse → `anal`.
- Auch die Prüfung zählt einen Datensatz zur **aktuellen** Revision als Beleg seiner Nachweisart: Eine
  Anforderung mit `Needs: meas` ist mit einem passenden Messprotokoll verknüpft, ohne Code und Tests.
  (OpenFastTrace sieht die Datensätze nicht; `python -m nachweis` gibt ihm dafür erzeugte Verweise mit.)
  Ein Datensatz „nicht umsetzbar“ ist kein Beleg einer Nachweisart und geht nicht an OpenFastTrace.
- Fehlende Abdeckung ist in der Prüfung **kein** Befund bei einer begründeten `SHOULD`-Anforderung und bei einer
  nicht umgesetzten `MAY`-Anforderung; die Prüfung nennt sie. Jeder andere Mangel bleibt ein Befund, auch an
  diesen Anforderungen (etwa ein Verweis auf eine alte Revision).

## 6. Nachweismatrix

    python -m nachweis matrix [--junit ausgabe/junit.xml] [--baseline baseline/1.0] [--streng]

Erzeugt `ausgabe/nachweismatrix.pdf` (A4 quer, zum Lesen und Ablegen) und `ausgabe/nachweismatrix.csv`
(Semikolon, UTF-8 mit BOM – öffnet in Excel direkt richtig; zum Filtern und Auswerten). Beide haben dieselben
Zeilen, aber nicht immer dieselbe Reihenfolge: Die CSV folgt der Spezifikation. Die PDF ordnet ab 1.10.0 wie das
Freigabedokument, mit Legende nach Bereich, sonst nach Fähigkeit; über jeder Gruppe stehen Kürzel, Name und die Zahl der
abgeschlossenen Anforderungen. Eine Spalte Bereich hat deshalb nur die CSV. Die PDF nennt die Kennung in einer Spalte
(„SAF-0001 Rev. 1“), bricht lange Zellen um, statt sie abzuschneiden, und wiederholt den Tabellenkopf auf jeder Seite;
die Spalte Kundenkennung steht nur da, wenn eine Anforderung eine trägt. Voreinstellungen stehen in `nachweis.toml`
unter `[matrix]`. In der CSV stehen die Spalten Verbindlichkeit, Verlauf, Mutation (Abschnitt 9), Bereich,
Kundenkennung (Kennungen durch „, “ getrennt) und Teil von (Kennung der Oberanforderung mit Revision) hinter den
bisherigen, damit Auswertungen nach Spaltenposition weiter stimmen. Teilanforderungen stehen in beiden unmittelbar
nach ihrer Oberanforderung, in der PDF eingerückt und mit Gliederungsnummer statt der Spalte Teil von; ein Teil aus
einem anderen Bereich als seine Oberanforderung nennt ihn unter dem Titel (Abschnitt 15).

Ergebnis je Anforderung:

| Ergebnis | Wann |
|---|---|
| **begründet nicht umgesetzt** | `SHOULD`, nicht umgesetzt, mit Datensatz „nicht umsetzbar“ |
| **optional** | `MAY`, nicht umgesetzt |
| **nicht erfüllt** | ein gültiger Beleg ist durchgefallen (Test fehlgeschlagen oder Fehler, Urteil „nicht bestanden“); oder `MUST` mit Datensatz „nicht umsetzbar“ |
| **nicht geprüft** | ein verknüpfter Test hat kein Ergebnis, wurde übersprungen oder sein Verweis ist mehrdeutig (auch wenn ein anderer bestanden hat); oder für eine verlangte Nachweisart fehlt ein bestandener, gültiger Beleg; oder es ist gar keine Nachweisart außer `impl` verlangt |
| **erfüllt** | sonst |

Eine Oberanforderung fasst dazu die Ergebnisse ihrer Teile zusammen (Abschnitt 15).

**Offen** sind „nicht erfüllt“ und „nicht geprüft“, dazu jede Kennung des Kundendokuments, die keine
Anforderung aufgreift (Abschnitt 13). `--streng` endet mit 1, wenn etwas offen ist; `python -m nachweis ci`
setzt `--streng`.

Die Matrix nennt Baseline, geprüften Commit und Erstellungszeitpunkt. Hat das Arbeitsverzeichnis
nicht committete Änderungen, trägt sie den Vermerk **„Entwurf – nicht abnahmefähig“** und nennt bis zu zehn
betroffene Pfade. Auch nicht versionierte Dateien zählen, denn ein nicht eingechecktes Messprotokoll ändert
das Ergebnis. Was der Testlauf liegen lässt (etwa `__pycache__/` oder `build/`), gehört deshalb in die
`.gitignore` des Projekts.

Veraltete Belege (zu einer älteren Revision) zählen nicht, blockieren aber auch nicht: Alte Messprotokolle
dürfen im Repository bleiben. Veraltete Test-Tags meldet ohnehin `python -m nachweis pruefen`.

## 7. Stände und Freigaben

Eine **Baseline** ist ein vereinbarter, eingefrorener Stand der Anforderungen: Git-Tag `baseline/<x.y>`
auf dem Commit, den der Auftraggeber freigegeben hat. **Ein Tag ohne Freigabe ist keine Baseline** – das prüft
`python -m nachweis pruefen`.

### Ablauf einer Freigabe

1. Auf einem committeten Stand das Freigabedokument erzeugen:

       python -m nachweis freigabe --baseline baseline/1.0

   Es steht in `ausgabe/freigabe-baseline-1.0.pdf` und führt alle Anforderungen im Wortlaut auf – je Bereich
   (mit Legende) oder je Fähigkeit, mit Verbindlichkeit, Aussage, Nachweisarten in Worten und Szenarien, ohne
   Markdown-Zeichen, mit den Bildern an ihrer Stelle –, mit Commit und Unterschriftsfeld. **Maßgeblich ist das
   Dokument** (ab 1.14.0): Wortlaut und Bilder gelten so, wie sie dort stehen; der Commit nennt den Stand im Repository,
   aus dem es erzeugt wurde. Mit einem Glossar stehen vor den Anforderungen die Begriffe (Abschnitt 18).
   Ab der zweiten Baseline nennt es vorn die Änderungen
   gegenüber der letzten freigegebenen: neu, geändert (Revision alt → neu), entfallen und gesondert **„Text
   geändert, Revision gleich“** – erlaubt bei reiner Umformulierung, aber vor der Freigabe bewusst ansehen.
   Zeilenumbrüche und Leerzeichen allein zählen nicht als Änderung. Zu jeder geänderten Anforderung stehen dort der
   Änderungsgrund und beide Fassungen vollständig, die bisherige über der neuen (ab 1.10.0): Entferntes ist
   durchgestrichen, Neues unterstrichen, lesbar auch in Graustufen; ein weitgehend neu geschriebener Text ist ganz
   markiert. Hat sich nur `Kundenkennung:` oder `Teil von:` geändert, steht statt der Fassungen der alte und der neue
   Wert. Eine entfallene Anforderung steht mit ihrer letzten Fassung da. Bei nicht committeten Änderungen trägt es
   auf jeder Seite den Vermerk „Entwurf – nicht freigabefähig“.
2. Der Auftraggeber unterschreibt. Das unterschriebene Dokument (PDF oder Freigabe-Mail) und ein
   **Freigabedatensatz** kommen per PR in den Ordner der Freigaben (`nachweis/freigaben/`, Abschnitt 17).
3. Ein Mensch setzt den Tag `baseline/1.0` auf den Commit, den Dokument und Datensatz nennen.
   Das Werkzeug setzt nie Tags.

Freigabedatensatz `baseline-1.0.toml` in diesem Ordner (Beispiel:
[`tests/daten/freigaben/baseline-1.0.toml`](../tests/daten/freigaben/baseline-1.0.toml)):

    baseline        = "baseline/1.0"                     # Pflicht
    commit          = "a3f9c2e81b07"                     # Pflicht: freigegebener Commit, mind. 7 Zeichen
    datum           = 2026-12-10                         # Pflicht
    freigegeben_von = "M. Muster, Muster GmbH"           # Pflicht
    dokument        = "baseline-1.0-unterschrieben.pdf"  # Pflicht: liegt neben dem Datensatz

Die Prüfung meldet jeden Tag `baseline/*`, zu dem kein Datensatz vorliegt, dessen Datensatz einen anderen
Commit nennt (verschobener Tag) oder dessen Dokument fehlt. Ein Datensatz ohne Tag ist kein Befund – das
ist der Zustand zwischen Unterschrift und Tag.

### Baseline vor der Umsetzung

In der Regel wird ein Vorschlag im selben Pull Request archiviert, der ihn umsetzt; so ist auf dem Hauptzweig keine gültige
Anforderung unbelegt. Soll der Auftraggeber freigeben, was erst noch gebaut wird, gilt eine andere Reihenfolge (ab 1.18.0):

1. Die freigegebenen Vorschläge in einem eigenen Pull Request ohne Code archivieren.
2. `python -m nachweis pruefen` aufrufen: Offen sind die neuen und geänderten Anforderungen. Unter „Fehler“ kommen höchstens
   Verweise auf die bisherige Revision geänderter Anforderungen hinzu, bis deren Code angepasst ist.
3. Freigabe wie oben.
4. In weiteren Pull Requests umsetzen, bis nichts mehr offen ist.

Bis dahin endet die Prüfung mit 1, auch auf dem Hauptzweig. Ist sie dort als Pflicht eingestellt, sperrt sie so lange jeden
Merge; wie das Projekt damit umgeht, entscheidet ein Mensch.

### Lesezugriff

Der Ordner der Freigaben enthält vom Auftraggeber unterschriebene Dokumente. Wer das Repository
lesen darf, sieht sie. Kundenprojekte sind deshalb private Repositories.

## 8. Abnahme und Dokumente

Für Menschen entstehen nur PDF, für Werkzeuge daneben CSV und JSON:

| Dokument | Datei | Befehl | Zweck |
|---|---|---|---|
| Freigabedokument | `freigabe-<baseline>.pdf` | `freigabe` | Anforderungen im Wortlaut und Änderungen, zur Unterschrift des Auftraggebers |
| Abnahmeprotokoll | `abnahmeprotokoll.pdf` | `abnahme` | Urteil, offene Punkte, Abweichungen, Mängel, Unterschriften beider Seiten |
| Nachweismatrix | `nachweismatrix.pdf`, `.csv` | `abnahme`, `matrix` | jede Anforderung mit jedem Beleg |
| Prüfzeugnis | `pruefzeugnis.pdf`, `.json` | `abnahme` | was ein Release belegt, mit Wortlaut je Anforderung |

Jedes Dokument sagt auf der ersten Seite, was es ist: Art, Projekt, Auftraggeber und Auftragnehmer, Soll
(Baseline), Ist (Tags und Commit) und Zeitpunkt; dazu die Logos. Kopf- und Fußzeile stehen auf jeder Seite, bei
einem Vorbehalt mit „ENTWURF“. Alle setzen Kennungen als „SAF-0001 Rev. 1“ und Ergebnisse als Wort mit Symbol.
Was jemand unterschreibt, Freigabedokument und Abnahmeprotokoll, nennt unten auf jeder Seite auch Baseline und Zeitpunkt
(ab 1.17.2). So lässt sich eine einzelne Seite, etwa ein Scan, zuordnen. Die Tags des Commits stehen auf der ersten Seite und
nicht in der Fußzeile: Der Commit führt zum genauen Stand. Was unten nicht in eine Zeile passt, etwa ein langer Name der
Baseline, steht in der nächsten; gekürzt wird nichts (ab 1.17.3).

    python -m nachweis abnahme [--baseline baseline/1.0] [--streng]

Schreibt `ausgabe/abnahmeprotokoll.pdf` und im selben Lauf die Nachweismatrix und das Prüfzeugnis (unten) –
alle nennen denselben Commit und Zeitpunkt. Das Protokoll enthält die Zusammenfassung der Matrix, jede offene
Anforderung und jede nicht aufgegriffene Kennung des Kundendokuments als offenen Punkt, die **begründeten Abweichungen** mit Begründung, Methode, Prüfer und Datum, die
Anzahl der nicht umgesetzten optionalen Anforderungen, eine Tabelle für weitere Mängel (wesentlich /
unwesentlich, Frist), die Abnahmeerklärung zum Ankreuzen und die Unterschriften beider Seiten.

Es trägt den Vermerk **„Entwurf – nicht abnahmefähig“** mit Grund, wenn nicht committete Änderungen bestehen
oder die Baseline keinen gültigen Freigabedatensatz hat. Für die Abnahme gilt das Protokoll aus der CI
(Artefakt des Laufs auf dem abzunehmenden Commit).

Die Abnahmeerklärung ist ein Formulierungsvorschlag, keine Rechtsberatung; sie ist gegen den jeweiligen
Vertrag zu prüfen.

Projektangaben und Gestaltung aller Dokumente stehen in `nachweis.toml`:

    [projekt]
    name               = "Temperaturlogger"
    auftraggeber       = "Muster GmbH"
    auftragnehmer      = "…"
    freigaben          = "freigaben"                    # Ordner der Freigabedatensätze (Vorgabe)
    logo_auftraggeber  = "nachweis/logos/muster-gmbh.png"   # erste Seite jedes Dokuments; PNG oder JPG, leer = keins
    logo_auftragnehmer = "nachweis/logos/…png"
    kopfzeile          = "Vertraulich"                  # eigene Zeile oben auf jeder Seite; höchstens 100 Zeichen
    fusszeile          = "Bestellung 4500012345"        # eigene Zeile unten auf jeder Seite

Fehlt der Name eines Auftraggebers oder Auftragnehmers, nennt die erste Seite ihn nicht; fehlen beide, steht
dort „Auftraggeber und Auftragnehmer nicht angegeben“. Die Logos stehen je in einem Feld von 50 × 16 mm ohne
Verzerrung – Auftraggeber links, Auftragnehmer rechts, darunter die Rolle; zeigen beide auf ein Bild mit
gleichem Inhalt, erscheint es einmal und ohne Rolle. Die festen Angaben der Kopf- und Fußzeile bleiben immer.
`python -m nachweis pruefen` meldet mit Datei und Zeile ein Logo, das fehlt oder kein PNG oder JPG ist, eine
eigene Zeile, die kein Text ist, länger als 100 Zeichen oder mit Zeilenumbruch, und einen Schalter, der nicht
`true` oder `false` ist. `abnahme`, `matrix` und `freigabe` setzen die Dokumente dann ohne die fehlerhafte
Angabe und nennen den Grund.

### Prüfzeugnis

`python -m nachweis abnahme` schreibt im selben Lauf das **Prüfzeugnis** eines Stands in zwei Formen: einen
maschinenlesbaren Bericht `ausgabe/pruefzeugnis.json` für Werkzeuge und KI-Assistenten und
`ausgabe/pruefzeugnis.pdf` für Menschen. Beide nennen denselben Stand wie Abnahmeprotokoll und Matrix. Das
Prüfzeugnis ist ein eigenes Dokument: Es bezeugt, was ein Release belegt hat – Stand, Ergebnis und je
Anforderung Wortlaut und Belege –, ohne Unterschriftsfelder. Es enthält alle Anforderungen, interne sind als
intern gekennzeichnet; mit `interne = false` ist es ein **Auszug für den Kunden** (unten). Alle Dokumente nennen
neben dem Commit seine Tags; Baselines zählen nicht als Tag.

    python -m nachweis sichte ausgabe/pruefzeugnis.json

prüft einen Bericht und gibt seine Angaben in fester Reihenfolge aus: Projekt, Werkzeug- und Formatversion,
Prüfsumme, Stand mit Tags, Abnahmefähigkeit mit Vorbehalten, Zusammenfassung, offene Anforderungen und nicht
aufgegriffene Kennungen des Kundendokuments, begründete Abweichungen und Hinweise. Rückgabewert 0: Prüfsumme passt; 1: passt nicht – die Angaben folgen trotzdem; 2: die
Datei fehlt, ist kein JSON, ein Pflichtfeld fehlt oder die Formatversion ist neuer als die, die das Werkzeug
kennt.

**PDF `pruefzeugnis.pdf`:** A4, Schrift Vera eingebettet.

- **Deckblatt:** Logos, Projekt, Auftraggeber und Auftragnehmer, dann das Urteil in zwei getrennten Aussagen –
  sind die Anforderungen abgeschlossen („Alle 6 Anforderungen abgeschlossen“, „1 von 6 Anforderungen offen“;
  mit nicht aufgegriffener Kennung des Kundendokuments „Anforderungen nicht abgeschlossen“),
  und ist der Stand abnahmefähig („Abnahmefähiger Stand“ oder „Entwurf – nicht abnahmefähig“ mit den Gründen,
  Wortlaut wie im Abnahmeprotokoll). Darunter Soll (Baseline), Ist (Tags und Commit, sonst „ohne Tag“) und der
  Zeitpunkt („15.12.2026, 14:43 Uhr“, Zeitzone), je Ergebnis eine Zahl, die offenen Punkte – offene
  Anforderungen und nicht aufgegriffene Kennungen des Kundendokuments, höchstens acht, alle stehen in Übersicht
  und Abschnitt Kundendokument – und die Prüfsumme des Berichts aus demselben Lauf.
- **Übersicht:** eine Zeile je Anforderung mit Kennung, Titel, Stufe, **Nachweis** – wie sie belegt ist, in
  Worten, etwa „2 Tests, Messung“ –, **Seite** der Einzelheiten und Ergebnis. Ein Klick auf die Seitenzahl führt
  zu den Einzelheiten. Mit Legende nach Bereich gruppiert, je Gruppe Kürzel, Bereich und die Zahl der
  abgeschlossenen Anforderungen. Ein Satz darüber nennt Commit und Datum des Testlaufs, einmal statt in jeder
  Zeile. Ohne Einzelheiten fehlt die Spalte Seite, und über der Übersicht steht „Wortlaut im Freigabedokument
  der Baseline“.
- **Kundendokument** (nur mit Abschnitt `[kundendokument]`, Abschnitt 13): je Kennung der Liste Titel,
  aufgreifende Anforderungen und Ergebnis, auch im Auszug.
- **Begründete Abweichungen**, dann die **Anforderungen im Einzelnen**: je Anforderung Bereich, Stufe, der
  **Wortlaut** – Aussage, Nachweisarten in Worten und Szenarien wie im Freigabedokument – und die Belege – Tests
  mit Name und Ergebnis, Nachweisdatensätze mit Ergebnis, geprüfter Version, Datum und Prüfer –, zuletzt die
  Hinweise. Aus einem Bericht der Formatversion 1 steht statt des Wortlauts „Wortlaut nicht im Bericht“.
- **Kopf- und Fußzeile:** ab Seite 2 oben Projekt und Abnahmefähigkeit; unten auf jeder Seite Commit,
  **Dokument-ID** und Seite, bei Vorbehalten davor „ENTWURF“ – so geht keine einzelne Seite als abnahmefähig
  durch. Die Dokument-ID sind die ersten zwölf Hexadezimalzeichen der Prüfsumme; sie verbindet jede Seite mit
  dem Bericht.
- **Schreibweisen:** Kennungen stehen als „SAF-0001 Rev. 1“, auch in Hinweisen. Jedes Ergebnis steht als Wort
  und mit einem Symbol, dessen Form es unterscheidet – voller Kreis mit Haken (erfüllt, bestanden), mit Kreuz
  (nicht erfüllt, nicht bestanden, unbekannt), mit Strich (begründet nicht umgesetzt), Ring (nicht geprüft, kein
  Ergebnis, übersprungen, veraltet, mehrdeutig), gestrichelter Ring (optional): lesbar auch in Graustufen.
  Zeichen, die Vera nicht darstellt, ersetzt eine feste Tabelle, etwa → durch „->“.

**Einstellungen des Prüfzeugnisses** in `nachweis.toml`, neben Logos und eigenen Zeilen in `[projekt]` (oben):

    [pruefzeugnis]
    nach_bereich = true    # Übersicht nach Bereich gruppieren; wirkt nur mit [kuerzel]
    einzelheiten = true    # false: ohne „Anforderungen im Einzelnen“
    interne      = true    # false: Auszug für den Kunden ohne interne Anforderungen

Fehlt eine Einstellung, gilt die Vorgabe: gruppiert, mit Einzelheiten, mit internen Anforderungen. Gruppierung
und Einzelheiten stehen nicht im Bericht: Mit und ohne sie hat er dieselbe Prüfsumme. **Auszug:** Mit
`interne = false` lassen Bericht und PDF jede Anforderung mit `Sichtbarkeit: intern` weg und zählen nur die
übrigen; das Deckblatt und `sichte` vermerken „Auszug ohne interne Anforderungen“, ohne deren Anzahl, der
Bericht trägt `auszug: true`. Freigabedokument, Abnahmeprotokoll und Nachweismatrix bleiben vollständig.

**Bericht `pruefzeugnis.json`:** UTF-8, Schlüssel sortiert, zwei Leerzeichen Einzug. Jedes Feld ist Pflicht.

| Feld | Inhalt |
|---|---|
| `format` | Formatversion, Zahl, heute 4. Jede Änderung an Feldern oder ihrer Bedeutung erhöht sie. Formatversion 3 (1.6.0 bis 1.8.0) hat dieselben Felder ohne `anforderungen[].teil_von`; Formatversion 2 (1.5.x) hat dazu kein `anforderungen[].kundenkennungen` und `kundendokument`; Formatversion 1 (bis 1.4.0) hat dazu kein `anforderungen[].bereich`, `stand.tags`, `auszug` und keinen Wortlaut (`aussage`, `nachweisarten`, `szenarien`). `sichte` liest alle vier. |
| `erzeugt_mit` | „nachweis“ und die Werkzeugversion |
| `projekt.name`, `projekt.auftraggeber`, `projekt.auftragnehmer` | aus `nachweis.toml`; leer, wenn nicht angegeben |
| `stand.baseline` | Name der Baseline oder „keine Baseline“ |
| `stand.commit` | Commit, 12 Zeichen |
| `stand.tags` | Liste der Tags am Commit ohne Baselines, sortiert, etwa `["v1.0.0"]`; leer ohne Tag |
| `stand.zeitpunkt` | Zeitpunkt des Laufs, ISO 8601 mit Zeitzone |
| `stand.entwurf` | `true`, wenn es einen Vorbehalt gibt – derselbe Fall wie der Vermerk „Entwurf – nicht abnahmefähig“ |
| `stand.vorbehalte` | die Gründe als Sätze, wie im Abnahmeprotokoll; leer bei abnahmefähigem Stand |
| `auszug` | `true` bei einem Auszug ohne interne Anforderungen (`interne = false`); sonst `false` |
| `zusammenfassung.anzahl` | Zahl der Anforderungen, bei einem Auszug ohne die internen |
| `zusammenfassung.erfuellt`, `.nicht_erfuellt`, `.nicht_geprueft`, `.begruendet`, `.optional` | Zahl je Ergebnis |
| `anforderungen` | Liste, sortiert nach Kennung |
| `anforderungen[].kennung` | Kennung ohne Revision, etwa `req~SAF-0001` |
| `anforderungen[].revision` | Revision, Zahl |
| `anforderungen[].titel` | Überschrift der Anforderung |
| `anforderungen[].bereich` | Bereich aus der Legende der Bereichskürzel (Abschnitt 2), etwa „Security“; leer ohne Legende |
| `anforderungen[].kundenkennungen` | Kennungen aus den Zeilen `Kundenkennung:`, etwa `["LH-017"]`; leer ohne Zeile |
| `anforderungen[].teil_von` | Oberanforderung mit Revision wie in der Zeile `Teil von:`, etwa `req~FNC-0010~1`; `null` ohne Zeile |
| `anforderungen[].stufe` | `MUST`, `SHOULD` oder `MAY`; in Berichten von Versionen vor 1.13.0 auch `MUST NOT` oder `SHOULD NOT` |
| `anforderungen[].intern` | `true` bei `Sichtbarkeit: intern` |
| `anforderungen[].aussage` | Aussage der Anforderung ohne Markdown-Zeichen; leer, wenn die Spezifikation sie nicht nennt |
| `anforderungen[].nachweisarten` | verlangte Nachweisarten aus `Needs:`, etwa `["impl", "utest"]` |
| `anforderungen[].szenarien` | Liste der Szenarien |
| `….szenarien[].name`, `.schritte` | Name des Szenarios und Liste seiner Schritte |
| `….schritte[].wort`, `.text` | Schlüsselwort (`GIVEN`, `WHEN`, `THEN`, `AND`) und Text des Schritts ohne Markdown-Zeichen |
| `anforderungen[].ergebnis` | `erfüllt`, `nicht erfüllt`, `nicht geprüft`, `begründet nicht umgesetzt` oder `optional` |
| `anforderungen[].belege` | Liste der Belege, wie in der Matrix; ohne Verlauf |
| `….belege[].art` | `utest`, `itest`, `negtest`, `insp`, `meas`, `demo` oder `anal` |
| `….belege[].name` | Testname oder Datei des Nachweisdatensatzes |
| `….belege[].ergebnis` | `bestanden`, `nicht bestanden`, `kein Ergebnis`, `übersprungen`, `veraltet`, `mehrdeutig` oder `nicht umsetzbar` |
| `….belege[].version`, `.datum` | geprüfte Version und Datum: aus dem Nachweisdatensatz; bei einem Test mit Ergebnis der Commit und das Datum des Testlaufs, wie in der Matrix |
| `….belege[].pruefer`, `.begruendung` | aus dem Nachweisdatensatz; leer bei Tests |
| `hinweise` | Hinweise der Matrix als Sätze |
| `kundendokument` | `null` ohne Abschnitt `[kundendokument]` oder mit fehlerhafter Liste, sonst ein Objekt (Abschnitt 13) |
| `kundendokument.name` | Name des Kundendokuments aus `nachweis.toml` |
| `kundendokument.kennungen` | Liste, je Kennung der Liste in deren Reihenfolge |
| `….kennungen[].kennung`, `.titel`, `.entfaellt` | Kennung, Titel und Grund des Wegfalls aus der Liste; Titel und Grund leer, wenn die Liste sie nicht nennt |
| `….kennungen[].anforderungen` | Kennungen der Anforderungen, die sie aufgreifen, mit Revision, etwa `["req~SAF-0001~1"]` |
| `….kennungen[].ergebnis` | wie `anforderungen[].ergebnis`, dazu `entfällt` und `nicht aufgegriffen` |
| `pruefsumme` | `sha256:` und 64 Hexadezimalzeichen |

**Prüfsumme:** SHA-256 über den Bericht ohne das Feld `pruefsumme`, in kanonischer Form – Schlüssel sortiert,
ohne Leerraum, UTF-8. Gerechnet wird über den Inhalt, nicht über die Datei: Ein anders eingerückter oder anders
sortierter Bericht behält seine Prüfsumme, jeder geänderte Wert ändert sie. Nachrechnen ohne `nachweis`, im Ordner
des Berichts:

    import hashlib, json
    bericht = json.load(open("pruefzeugnis.json", encoding="utf-8")); angegeben = bericht.pop("pruefsumme")
    kanonisch = json.dumps(bericht, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    print("passt" if angegeben == "sha256:" + hashlib.sha256(kanonisch).hexdigest() else "passt nicht")

Die Prüfsumme ist **keine Signatur**: Wer den Bericht ändert, kann sie neu rechnen. Gegen eine absichtliche
Fälschung schützen das Release, das nur die Pflegenden ändern können, und der Wert, den ein Systemrepository in
seine Stückliste übernimmt (Abschnitt 12).

**Am Release:** `python -m nachweis ci --release-anhang DATEI` schreibt die Pfade aller Dokumente des Laufs –
`pruefzeugnis.pdf`, `pruefzeugnis.json`, `abnahmeprotokoll.pdf`, `nachweismatrix.pdf` und `nachweismatrix.csv`,
in dieser Reihenfolge – in `DATEI`, wenn sie an ein Release gehören: jeder Schritt von `ci` bestanden, der Stand ohne
Vorbehalt – Baseline mit gültigem Freigabedatensatz, nichts uncommittet – und nichts offen, weder eine
Anforderung noch eine Kennung des Kundendokuments. Sonst
bleibt `DATEI` leer, und die Ausgabe nennt unter „Release-Anhang“ jeden Grund. Ein Release ohne Anhang ist kein
Fehler: Der Rückgabewert bleibt der der Schritte. Der GitHub-Baustein nutzt das beim Ereignis `release`
(Auslöser `release: types: [published]`) und hängt die Dateien mit `gh release upload --clobber` an das Release,
dessen Tag den Lauf ausgelöst hat; der Job braucht `permissions: contents: write`. Bei jedem anderen Ereignis
hängt er nichts an. Ein Dokument mit dem Vermerk Entwurf hängt nie an einem Release.

## 9. Mutationstests

Ein Mutationswerkzeug baut kleine Fehler in den Code ein (Mutanten) und prüft, ob die Tests sie bemerken. Das
Ergebnis steht in der Matrix als **Hinweis**, wie gut die Tests einer Anforderung sind; das Ergebnis der
Anforderung ändert es nie. Mutationsläufe dauern lange und laufen deshalb nächtlich oder vor einer Abnahme,
nicht bei jedem Push.

`nachweis` startet kein Mutationswerkzeug. Das Projekt ruft es selbst auf, danach liest

    python -m nachweis mutation [--bericht DATEI …] [--mutmut ORDNER …] [--vermerk DATEI]

die Ergebnisse und schreibt einen **Vermerk**, der eingecheckt wird. `python -m nachweis ci` liest nur den
Vermerk. Ein Bericht, den der Befehl nicht lesen kann, bricht ihn ab (Rückgabewert 2, kein Vermerk); nicht
erkannte Mutanten ändern den Rückgabewert nicht. Voreinstellungen stehen in `nachweis.toml`:

    [mutation]
    berichte = ["reports/mutation/mutation.json"]   # offenes Berichtsformat: StrykerJS, Mull
    mutmut   = ["mutants"]                          # Arbeitsordner von mutmut 3.10
    vermerk  = "nachweis/nachweise/mutation.json"   # wird eingecheckt

Ablauf als nächtlicher Job: Werkzeug laufen lassen, `python -m nachweis mutation`, Vermerk über einen PR
einchecken.

### Werkzeuge

| Sprache | Werkzeug | Ergebnis | Zuordnung zu Tests |
|---|---|---|---|
| Python | mutmut 3.10 | Arbeitsordner `mutants/` | gesamte Testsuite |
| JavaScript, TypeScript | StrykerJS ab 10 mit vitest ab 5 | `reports/mutation/mutation.json` | Tests der Anforderung, mit `disableBail` |
| C, C++ | Mull ab 0.39 | Bericht des Reporters `Elements` | gesamte Testsuite |

- **mutmut:** `mutmut run`; was mutiert wird, steht in `pyproject.toml`, etwa
  `[tool.mutmut]` mit `source_paths = ["src/"]`. Unter Windows `mutmut run` aufrufen, nicht
  `python -m mutmut run`: Das scheitert dort beim Start der Arbeitsprozesse. mutmut hat kein dokumentiertes
  Ergebnisformat; `nachweis` liest den Aufbau von `mutants/` in Version 3.10 und bricht bei einem anderen mit
  Meldung ab. Deshalb die Version fest angeben (`mutmut==3.10.0`). mutmut nennt keine erkennenden Tests.
- **StrykerJS:** in `stryker.config.json` den Testrunner `vitest`, den Reporter `json` und
  **`"disableBail": true`**. Ohne diese Einstellung nennt der Bericht je Mutant nur den ersten erkennenden
  Test, und die Zuordnung fällt auf die gesamte Testsuite zurück. Ab vitest 5 stimmen die Testnamen im Bericht
  mit denen im JUnit-XML überein (`Gruppe > Test`); ältere Versionen trennen anders.
- **Mull:** nur mit clang unter Linux oder macOS, unter Windows im Container. Das Compiler-Plugin
  (`-fpass-plugin=…/mull-ir-frontend-<LLVM-Version>`) nur am Ziel mit dem Produktivcode setzen, nicht an Tests
  und Bibliotheken. Aufruf etwa `mull-runner --allow-surviving --reporters Elements --report-dir mull
  --report-name bericht ./build/tests`. **Nie mit `--dry-run`:** Dann meldet Mull jeden Mutanten als erkannt.
- Pfade aus einer anderen Umgebung, etwa `/work/src/regler.c` aus dem Container, ordnet `nachweis` der Datei im
  Repository mit dem längsten passenden Endstück zu (`src/regler.c`). Passt keine oder passen mehrere gleich
  gut, lehnt es den Bericht ab. Enthält ein Bericht den Quelltext einer Datei und weicht dieser vom aktuellen
  Stand ab, verwirft es die Mutanten dieser Datei und nennt sie.

### Arbeitskopien

Die Werkzeuge mutieren Kopien: mutmut in `mutants/`, StrykerJS in `.stryker-tmp/`. Beide Ordner gehören in die
`.gitignore`, sonst ist jeder Stand ein Entwurf. Bleibt eine Kopie liegen, findet ein späterer Testlauf ihre
Tests mit. `nachweis` übergeht deshalb Testergebnisse, deren Gruppe mit `.stryker-tmp/`, `mutants/` oder
`mutants.` beginnt, und nennt ihre Zahl unter der Matrix. Besser ist, die Ordner im Testlauf gar nicht erst zu
durchsuchen (pytest `testpaths`, vitest `exclude`).

### Zählung

- **Umfang** eines Umsetzungsverweises ist die erste Definition oder Anweisung ab seiner Zeile mit ihrem
  ganzen Block: in Python einschließlich Dekoratoren bis zum Ende der Einrückung, in C, C++, JavaScript und
  TypeScript bis zur passenden geschweiften Klammer oder, ohne Block, bis zum Semikolon. In anderen
  Dateitypen ist er nicht bestimmt; die Matrix nennt die Stelle („Umfang nicht bestimmt“). Ein Verweis über
  einer Klasse umfasst die ganze Klasse. Code ohne Verweis zählt für keine Anforderung.
- **Erkannt** ist ein Mutant mit Status `Killed`, den ein Test der Anforderung erkennt, oder mit `Timeout`, den
  ein solcher Test erreicht. Jeder andere ist **nicht erkannt**, mit Grund: „überlebt“, „von keinem Test
  erreicht“ oder „nur von anderen Tests erkannt“. `CompileError`, `RuntimeError` und `Ignored` zählen nicht.
- **Tests der Anforderung** sind die mit ihr verknüpften Tests – aber nur, wenn der Bericht zu jedem Mutanten
  alle erkennenden Tests nennt (StrykerJS mit `disableBail`). Sonst zählt jeder Test, und die Matrix nennt die
  Zuordnung „gesamte Testsuite“. Die Tests werden über Testdatei und Testname zugeordnet, wie Testergebnisse
  (Abschnitt 4).
- Bildet das Werkzeug im Umfang einer Stelle keinen Mutanten, etwa bei einer Funktion, die nur Text
  zusammensetzt, nennt der Befehl die Stelle, und die Matrix vermerkt „keine Mutanten“. Stellen in Dateien,
  die in keinem Bericht stehen, sind „nicht untersucht“.

### Vermerk und Matrix

Der Vermerk enthält Zeitpunkt, Commit und Werkzeuge des Laufs und je Anforderung die Zählung, die nicht
erkannten Mutanten und eine Prüfsumme je Umsetzungs- und Testverweis über seinen Umfang. Zu einem nicht
erkannten Mutanten stehen nur Datei, Zeile, Grund und eine Beschreibung der Änderung bis 120 Zeichen darin –
kein mutierter Code, keine Testausgaben.

Die Matrix zeigt den Vermerk in der Spalte **Mutation**, etwa „4 von 5 erkannt (gesamte Testsuite, Lauf vom
2026-12-07)“, und darunter höchstens fünf nicht erkannte Mutanten: zuerst die von keinem Test erreichten, dann
die überlebenden, dann die nur von anderen Tests erkannten, jeweils nach Datei und Zeile. Die übrigen stehen als
Zahl dahinter, vollständig im Vermerk; der Befehl `mutation` kürzt seine Ausgabe ebenso. Die Matrix weist den
Vermerk als **„veraltet“** aus, wenn sich die Revision der Anforderung geändert hat, ein Verweis hinzugekommen
oder entfallen ist oder sich der Code eines Umfangs geändert hat. Verschobener, sonst gleicher Code lässt den Vermerk gelten. Ein nicht erkannter Mutant
ist ein Hinweis an das Team – Test ergänzen oder bewusst hinnehmen –, kein Mangel bei der Abnahme.

## 10. Werkzeuge

- Der ganze Prüfablauf ist ein Befehl: `python -m nachweis ci` (OpenSpec validieren, Nachweiskette
  prüfen, Abnahmeprotokoll und Nachweismatrix). Er braucht die volle Git-Historie und Node.js (`npx`).
- OpenSpec allein: `python -m nachweis validiere`. Es ruft OpenSpec mit fester Version im strengen Modus auf
  (`npx @fission-ai/openspec@2.3.0 validate --all --strict --json`) und setzt `DO_NOT_TRACK=1`, weil
  OpenSpec sonst anonyme Nutzungsdaten (Befehlsname, Version) sendet. OpenSpec 2.3.0 verlangt `SHALL` oder
  `MUST` in jeder Anforderung; diese eine Warnung übergeht `validiere` bei den Stufen `SHOULD` und `MAY`.
  Jeder andere Befund lässt die Validierung scheitern. Direkt aufgerufen meldet OpenSpec solche Anforderungen
  weiterhin.
- `python -m nachweis` lädt OpenFastTrace beim ersten Aufruf selbst herunter, in der im Code festgelegten
  Version und mit geprüfter Prüfsumme. Fertige Pakete gibt es für Windows x64, Linux x64 und macOS arm64;
  auf anderen Plattformen zeigt die Umgebungsvariable `NACHWEIS_OFT` auf ein vorhandenes
  OpenFastTrace-Programm. `NACHWEIS_CACHE` legt den Ablageort fest (Vorgabe: `.cache/` im Projekt).
  Direkter Aufruf: `python -m nachweis oft trace …`.

## 11. KI-Assistenten

`python -m nachweis init` gibt KI-Assistenten wie Claude Code die Regeln dieses Dokuments mit:

| Datei | Inhalt | gehört |
|---|---|---|
| `AGENTS.md` | Abschnitt zu `nachweis`: Regeln, Prüfbefehle vor einem Pull Request, Grenzen | dem Projekt; nur der Text zwischen den Marken `<!-- nachweis:anfang … -->` und `<!-- nachweis:ende -->` dem Werkzeug |
| `CLAUDE.md` | die Zeile `@AGENTS.md`, damit Claude Code `AGENTS.md` liest | dem Projekt |
| `.claude/skills/nachweis/SKILL.md` und `.agents/skills/nachweis/SKILL.md` | Skill `nachweis`: alle Befehle und die Abläufe von der Anforderung bis zur Abnahme, auch die Übernahme einer bestehenden Planung und das Sichten des Prüfzeugnisses eines Bestandteils | dem Werkzeug |

- **Grenzen:** Ein KI-Assistent legt keine Nachweis- und Freigabedatensätze an, ändert keine
  (Abschnitte 5 und 7) und setzt keine Tags. Diese Datensätze bezeugen, dass ein Mensch geprüft oder
  unterschrieben hat. Der Assistent schlägt ihren Inhalt als Text vor; den Datensatz legt der Mensch an.
- **Klärungsliste:** Der Assistent legt Punkte an und ändert ihren Text, trägt eine Antwort aber nur ein, wenn
  ein Mensch sie gegeben hat, und immer mit Quelle (Abschnitt 14). Eine erfundene Antwort sähe aus wie eine
  Zusage des Auftraggebers.
- **Glossar:** Der Assistent trägt nur Bedeutungen ein, die ein Mensch oder eine Unterlage genannt hat (Abschnitt 18). Einen
  Begriff ohne bekannte Bedeutung nimmt er als Frage in die Klärungsliste auf.
- **Prüfzeugnis eines Bestandteils:** Der Assistent prüft es mit `python -m nachweis sichte`, vergleicht die
  Prüfsumme mit der Stückliste, fasst es in fester Form zusammen und schlägt den Inspektionsdatensatz als Text
  vor (Abschnitt 12) – Schritt für Schritt im Skill, Ablauf 8.
- **Aktuell halten:** Abschnitt und Skill tragen die Werkzeugversion und nennen die Pfade aus `nachweis.toml`. Stammen
  sie von einer älteren Version oder weichen sie davon ab, etwa weil sich ein Pfad geändert hat, ersetzt
  `python -m nachweis init` den Skill und in `AGENTS.md` nur den Text zwischen den Marken;
  `python -m nachweis pruefen` weist darauf hin, ohne dass es ein Befund ist. Gibt es `AGENTS.md` oder
  `CLAUDE.md` schon ohne diese Inhalte, bleiben sie unverändert, und `init` gibt aus, was zu übernehmen ist.
  Fehlt die Endmarke, gilt der Abschnitt als vom Projekt geändert und bleibt stehen.
- **OpenSpec** bringt eigene Skills mit. Sie kommen nach `python -m nachweis init` ins Projekt, ohne
  `--language` (die Sprache steht schon in `openspec/config.yaml`):

      npx --yes @fission-ai/openspec@2.3.0 init --tools claude --scope project

  Ohne `--scope project` legt OpenSpec die Skills für alle Projekte des Rechners an statt im Repository.
- **Lizenz:** Was `init` anlegt – diese Konventionen, Abschnitt, Skill und die übrigen Vorlagen –, steht unter
  CC0-1.0 und darf ohne Bedingungen verwendet und verändert werden. Das Werkzeug selbst steht unter Apache-2.0.

## 12. Bestandteile aus anderen Repositorys

Ein System besteht oft aus Bestandteilen, die anderswo entstehen: Firmware, ein Modul, eine Bibliothek. Das
System prüft sie nicht noch einmal, es übernimmt ihr Prüfzeugnis – und belegt mit einer Inspektion, dass es
das richtige ist.

- **Jeder Bestandteil** benutzt selbst `nachweis` und hängt sein Prüfzeugnis an jedes Release (GitHub-Baustein
  ab 1.4.0, Abschnitt 8; ab 1.5.0 mit allen Dokumenten des Laufs). Nur ein abnahmefähiger Stand ohne offene
  Anforderung bekommt es. Ab 1.5.0 nennt der Bericht die Tags des geprüften Commits, beim Release also dessen
  Tag.
- **Stückliste:** Das Systemrepository führt die Datei `bestandteile.toml`. Das Werkzeug liest sie nicht; das
  Format ist eine Empfehlung:

      [[bestandteil]]
      name         = "sensormodul"
      repository   = "https://github.example/muster/sensormodul"
      version      = "2.1.0"
      pruefzeugnis = "https://github.example/muster/sensormodul/releases/download/v2.1.0/pruefzeugnis.json"
      pruefsumme   = "sha256:…"   # aus dem Bericht, bei der Sichtung übernommen

- **Integrationstest:** Er prüft zu Beginn, dass die laufenden Bestandteile die Versionen der Stückliste haben,
  und bricht sonst ab – er würde die falschen Teile prüfen.
- **Anforderung:** je Bestandteil eine, mit `Needs: insp`, etwa „Das Sensormodul ist in der Version der
  Stückliste eingebunden, und sein Prüfzeugnis ist abnahmefähig, ohne offene Anforderung.“
- **Inspektion:** Ein Mensch holt den Bericht vom Fundort der Stückliste, prüft ihn mit
  `python -m nachweis sichte` und vergleicht die Prüfsumme mit der Stückliste – selbst oder anhand der
  Zusammenfassung eines KI-Assistenten (Abschnitt 11). Die Version der Stückliste ist belegt, wenn ein Tag in
  der Zeile Stand gleich der Version ist, mit oder ohne vorangestelltes „v“ (`2.1.0` passt zu `v2.1.0`). Nennt
  der Bericht keinen Tag – Formatversion 1 oder ein Lauf ohne Tag –, ist die Version nicht belegt; das gehört in
  die Zusammenfassung. Dann legt er den Inspektionsdatensatz an (Abschnitt 5):
  `version` nennt Bestandteil und Version, `anhaenge` den Bericht und die PDF, abgelegt neben dem Datensatz.

      kennung  = "req~INF-0001~1"
      methode  = "inspektion"
      version  = "sensormodul 2.1.0"
      datum    = 2026-12-14
      pruefer  = "M. Muster"
      urteil   = "bestanden"
      anhaenge = ["in-02-sensormodul-pruefzeugnis.json", "in-02-sensormodul-pruefzeugnis.pdf"]

- **Was „bestanden“ heißt,** entscheidet der Prüfer: Passt die Prüfsumme nicht, ist der Stand ein Entwurf oder
  ist eine Anforderung offen, ist das Urteil „nicht bestanden“ – es sei denn, das System nimmt es bewusst in
  Kauf; dann steht der Grund in `beschreibung`.
- **Neue Version eines Bestandteils:** Stückliste ändern und einen neuen Inspektionsdatensatz anlegen; der alte
  bleibt als Verlauf liegen (Abschnitt 5). Ein Test des Systems vergleicht die Version der Stückliste mit der
  Angabe `version` des jüngsten Inspektionsdatensatzes; so fällt ein Wechsel ohne neue Sichtung auf.
- **Grenze:** Die Prüfsumme deckt nur nachträgliche Änderungen am Bericht auf, sie ist keine Signatur
  (Abschnitt 8). Dass der Bericht vom Bestandteil stammt, belegt der Fundort: das Release, das nur dessen
  Pflegende ändern können.

Das Beispielprojekt im Repository des Werkzeugs (Ordner `beispiel/`) zeigt alles an einem Bestandteil: Stückliste,
Inspektionsdatensatz und daneben Bericht und PDF des Sensormoduls.

## 13. Kundendokument

Der Auftraggeber liefert seine Anforderungen meist in einem eigenen Dokument, etwa einem Lastenheft, mit
eigenen Nummern. Die Zeile `Kundenkennung:` (Abschnitt 2) ordnet jede Anforderung diesen Nummern zu; die Liste
des Kundendokuments sorgt dafür, dass keine davon verloren geht.

    [kundendokument]
    name  = "Lastenheft Muster GmbH, Fassung 3"   # erscheint in Freigabedokument und Prüfzeugnis
    liste = "nachweis/kundendokument/lastenheft.csv"   # relativ zum Projektordner

Die **Liste** ist eine CSV-Datei mit Semikolon und Kopfzeile, in UTF-8 mit oder ohne Byte-Order-Mark – so
speichert Excel sie als „CSV UTF-8 (durch Trennzeichen getrennt)“:

    Kennung;Titel;Entfällt
    LH-001;Allgemeines;Kapitelüberschrift ohne eigene Anforderung
    LH-017;Alarm bei Übertemperatur;
    LH-018;Alarm quittieren;

Die Spalten zählen nach ihrem Namen, nicht nach ihrer Position. Nur `Kennung` ist Pflicht; `Titel` und
`Entfällt` sind freiwillig, weitere Spalten werden übergangen. Ein Text unter `Entfällt` ist der Grund, aus dem
die Kennung bewusst keine Anforderung bekommt, etwa eine Kapitelüberschrift.

**Abgleich** in `python -m nachweis pruefen`:

| Fall | Wirkung in `pruefen` | Wirkung bei der Abnahme |
|---|---|---|
| Liste fehlt, ist nicht UTF-8, hat keine Spalte `Kennung`, eine leere oder doppelte Kennung | Befund mit Datei und Zeile, scheitert | Dokumente ohne Zuordnung, mit Hinweis |
| Kundenkennung einer Anforderung steht nicht in der Liste | Befund, scheitert | – |
| Kundenkennung einer Anforderung entfällt laut Liste | Befund mit Grund, scheitert | – |
| Kennung der Liste von keiner Anforderung aufgegriffen | Hinweis, besteht | offen: nicht abgeschlossen |
| Kennung entfällt mit Grund | – | zählt nicht |
| Datei `nicht_uebernommen` fehlt, ist nicht UTF-8, hat keine Spalte `Vorgabe` oder `Grund`, leere Vorgabe oder leerer Grund, Kennung nicht in der Liste, Schlüssel ohne `liste` | Befund mit Datei und Zeile, scheitert | Dokumente ohne Zuordnung, mit Hinweis |

Eine nicht aufgegriffene Kennung lässt `pruefen` bestehen: Solange ein Projekt seine Anforderungen schreibt,
sind viele Kennungen offen. Bei der Abnahme zählt sie wie eine offene Anforderung – das Urteil „abgeschlossen“
fällt, `--streng` und damit `python -m nachweis ci` enden mit 1, und kein Dokument hängt an einem Release
(Abschnitt 8). Ob der Stand **abnahmefähig** ist, ändert sie nicht. Ohne Abschnitt `[kundendokument]` gibt es
keinen Abgleich; die Zeilen `Kundenkennung:` werden dann nur auf ihr Format geprüft und angezeigt.

**Ergebnis je Kennung:** „entfällt“ mit Grund, „nicht aufgegriffen“ oder sonst das ungünstigste Ergebnis der
Anforderungen, die sie aufgreifen, in der Reihenfolge nicht erfüllt, nicht geprüft, begründet nicht umgesetzt,
optional, erfüllt. Eine Kundenanforderung ist erst erfüllt, wenn alles erfüllt ist, was sie aufgreift.

**In den Dokumenten:**

- Bei jeder Anforderung stehen ihre Kundenkennungen neben der eigenen Kennung („Kunde LH-017, LH-018“) – im
  Freigabedokument, im Abnahmeprotokoll, in der Matrix (Spalte Kundenkennung) und im Prüfzeugnis.
- Das **Freigabedokument** hat nach den Änderungen einen Abschnitt „Kundendokument: <Name>“: je Kennung Titel
  und aufgreifende Anforderungen, darunter gesondert die entfallenen mit Grund und die nicht aufgegriffenen. Mit
  der Unterschrift bestätigt der Auftraggeber die Zuordnung; nicht aufgegriffene Kennungen hindern die Freigabe
  nicht.
- Das **Prüfzeugnis** hat nach der Übersicht einen Abschnitt „Kundendokument: <Name>“ mit Titel, Anforderungen
  und Ergebnis je Kennung, auch im Auszug; das Abnahmeprotokoll und das Deckblatt des Prüfzeugnisses nennen die
  nicht aufgegriffenen Kennungen unter den offenen Punkten.

**Bewusst nicht übernommen** (ab 1.7.0): Teile einer Vorgabe, die bewusst keine Anforderung werden – etwa weil
der Auftraggeber sie einer späteren Phase zuordnet –, stehen in einer zweiten CSV-Datei im selben Format:

    [kundendokument]
    nicht_uebernommen = "nachweis/kundendokument/nicht-uebernommen.csv"   # wahlweise

    Kennung;Vorgabe;Grund
    LH-017;Akustischer Alarm zusätzlich zur Anzeige;vom Auftraggeber einer späteren Phase zugeordnet
    ;Schnittstelle zum Altsystem;mündlich gewünscht, nicht Teil des Auftrags

`Vorgabe` und `Grund` sind Pflicht – ohne Grund ist ein Eintrag eine Lücke, keine Entscheidung. `Kennung` darf
leer sein; steht dort eine, muss sie in der Liste stehen. Eine eigene Datei statt einer Spalte der Liste, weil
zu einer Kennung oft mehrere Teile nicht übernommen sind. Das **Freigabedokument** führt jede Zeile bei jeder
Baseline im Abschnitt „Kundendokument“ unter „Bewusst nicht übernommen“ auf, in der Reihenfolge der Datei; mit
der Unterschrift bestätigt der Auftraggeber auch, was nicht dazugehört. Ganz weggefallene Kennungen bleiben
„entfällt“ in der Liste. Auf das Urteil wirkt die Datei nicht.

**Liste anlegen:** aus dem Kundendokument eine Zeile je Kennung; Kapitelüberschriften und reine Erläuterungen
mit Grund unter `Entfällt`. Ein KI-Assistent darf die Liste vorschlagen (Abschnitt 11), ein Mensch bestätigt
sie – sie ist die Grundlage dafür, dass nichts verloren geht. Ein Import aus ReqIF, Word oder Excel ist nicht
Teil des Werkzeugs; ebenso wenig mehrere Kundendokumente je Projekt.

## 14. Klärungsliste

Beim Aufnehmen und Umsetzen von Anforderungen entstehen Punkte, die nicht das Team erledigt, sondern ein anderer
klären oder liefern muss: Fragen an den Auftraggeber, Annahmen, die er bestätigen soll, Widersprüche in seinen
Unterlagen, Unterlagen, die er liefern muss. Sie stehen in der **Klärungsliste**, mit Zuständigem, Frist und Bezug
auf Anforderungen. Eigene Aufgaben des Teams bleiben Issues. Der Auftraggeber sieht das Repository meist nicht;
was er klären soll, erreicht ihn über die Übersicht und das Freigabedokument.

    [klaerungen]
    datei = "nachweis/klaerungen.md"
    beteiligte = ["Muster GmbH", "Auftragnehmer"]   # wahlweise

Die Datei ist Markdown; gelesen wird ihre erste Tabelle, deren Kopfzeile alle Pflichtspalten enthält. Text davor
und danach ist erlaubt.

    | Nr | Art | Punkt | Bezug | Zuständig | Frist | Status | Antwort |
    |---|---|---|---|---|---|---|---|
    | K-001 | Frage | Ab welcher Temperatur soll der Alarm auslösen? | SAF-0001, LH-017 | Muster GmbH | baseline/1.0 | offen | |
    | K-002 | Annahme | Eine Anzeige genügt; ein Ton ist nicht verlangt. | LH-017 | Muster GmbH | 2027-01-15 | geklärt | bestätigt per Mail vom 10.01.2027 |
    | K-003 | Zulieferung | Zeichnung des Typenschilds | | Muster GmbH | 31.01.2027 | offen | |

| Spalte | Pflicht | Inhalt |
|---|---|---|
| `Nr` | ja | eindeutig, etwa `K-001`; wird nie wiederverwendet |
| `Art` | ja | `Frage` (beantworten), `Annahme` (bestätigen), `Widerspruch` (auflösen) oder `Zulieferung` (liefern) |
| `Punkt` | ja | was zu klären oder zu liefern ist, in einer Zeile; ein senkrechter Strich steht als `\|` |
| `Bezug` | nein | Kurznamen von Anforderungen (`SAF-0001`) oder Kennungen des Kundendokuments (`LH-017`), durch Kommas getrennt; leer heißt allgemein |
| `Zuständig` | ja | wer klärt; mit `beteiligte` nur einer dieser Namen |
| `Frist` | nein | Datum (`2027-01-15` oder `15.01.2027`), Baseline (`baseline/1.0`) oder freier Text |
| `Status` | ja | `offen`, `geklärt` oder `entfällt` |
| `Antwort` | bei `geklärt` und `entfällt` | die Antwort oder der Grund, mit Quelle |

Weitere Spalten werden übergangen. Ein Punkt wird **nie gelöscht**, nur mit `geklärt` oder `entfällt` und einer
Antwort abgeschlossen; so bleibt jede Nummer eindeutig, auch in einer PDF, die schon verschickt ist.

**Prüfung** in `python -m nachweis pruefen`:

| Fall | Wirkung |
|---|---|
| Datei fehlt, ist nicht UTF-8 oder hat keine Tabelle mit allen Pflichtspalten | Befund, scheitert |
| Nummer leer oder doppelt; Art, Status, Punkt oder Zuständig leer oder unbekannt | Befund mit Zeile, scheitert |
| `geklärt` oder `entfällt` ohne Antwort | Befund mit Zeile, scheitert |
| Bezug weder Anforderung noch Kennung des Kundendokuments | Befund mit Zeile und Bezug, scheitert |
| Zuständiger nicht in `beteiligte` (nur mit dieser Liste) | Befund mit Zeile, scheitert |
| Frist sieht aus wie ein Datum, ist aber keins (`2027-02-30`) | Befund mit Zeile, scheitert |
| offener Punkt mit Datum vor heute oder mit einer schon freigegebenen Baseline als Frist | Hinweis, besteht |
| offene Annahme, die zum Tag einer freigegebenen Baseline offen war | Hinweis, besteht |

Eine unbeantwortete Frage ist kein Fehler im Repository; die CI wird davon nicht rot.

**Übersicht:** `python -m nachweis klaerungen` gibt die offenen Punkte je Zuständigem aus, überfällige zuerst,
dann nach Frist und Nummer, und schreibt sie als `klaerungen.pdf` in den Ausgabeordner – erste Seite, Kopf- und
Fußzeile wie die übrigen Dokumente, je Zuständigem und Art eine Tabelle, jeder Bezug mit Titel, eine verstrichene
Frist mit Wort und Symbol. Mit `--zustaendig "Muster GmbH"` entsteht `klaerungen-muster-gmbh.pdf` nur mit seinen
Punkten, zum Verschicken. Hat die Liste einen Befund, entsteht keine PDF, und der Befehl endet mit 1.

**Im Freigabedokument** steht vor dem Wortlaut der Anforderungen der Abschnitt „Klärungen“, auf der ersten Seite
ihre Zahl:

| Teil | Inhalt |
|---|---|
| Fällig mit dieser Freigabe | offene Punkte außer Annahmen mit der Baseline des Dokuments als Frist |
| Mit dieser Freigabe bestätigte Annahmen | jede offene Annahme: Mit seiner Unterschrift bestätigt der Auftraggeber sie |
| Weitere offene Punkte | alle übrigen offenen Punkte, auch ohne Bezug auf eine Anforderung |
| Seit baseline/1.0 geklärt | jeder Punkt, der jetzt geklärt ist oder entfällt und in der Klärungsliste zum Tag der vorigen Baseline offen war oder fehlte, mit Antwort; beim ersten Freigabedokument „Geklärt“ mit allen |

Offene Punkte machen das Dokument nicht zum Entwurf: Der Auftraggeber gibt in Kenntnis dieser Punkte frei. Nach
der Freigabe trägt ein Mensch oder der Assistent die bestätigten Annahmen als `geklärt` nach, mit der Antwort
„bestätigt mit der Freigabe von baseline/1.0“; bis dahin nennt `pruefen` sie als Hinweis.

**Im Abnahmeprotokoll** stehen die offenen Punkte unter den offenen Punkten, überschrieben „Offene Klärungen
(ohne Einfluss auf das Urteil)“. Urteil, Rückgabewert, Entwurfsvermerk, Prüfzeugnis und Bericht bleiben, wie sie
ohne Klärungsliste wären: Eine offene Frage heißt nicht, dass eine Anforderung unerfüllt ist.

Ohne Abschnitt `[klaerungen]` gibt es nichts davon. `init` legt keine Liste an; die Vorlage von `nachweis.toml`
nennt den Abschnitt als Kommentar. Eine Liste mit Befunden zeigen Freigabedokument und Abnahmeprotokoll nicht;
die Ausgabe des Befehls nennt das.

## 15. Teilanforderungen

Verlangt eine Vorgabe mehrere Dinge, die unabhängig voneinander erfüllt oder verfehlt werden können – drei
Farbtöne, vier Betriebsarten –, wird sie zerlegt: Jede Teilanforderung hat ihre eigene Kennung, ihren eigenen Beleg
und ihr eigenes Ergebnis; die **Oberanforderung** hält sie zusammen. Nicht zerlegt wird, was nur gemeinsam geprüft
werden kann: Mehrere Bedingungen desselben Verhaltens sind Szenarien einer Anforderung.

    ### Requirement: Drei Grautöne
    `req~FNC-0010~1`

    Verbindlichkeit: MUST

    Das Gehäuse ist in drei Grautönen erhältlich.

    Needs: req

    ### Requirement: Hellgrau
    `req~FNC-0011~1`

    Verbindlichkeit: MUST

    Teil von: `req~FNC-0010~1`

    Das Gehäuse ist in Hellgrau (RAL 7035) erhältlich.

    Needs: insp

- **Schreibweise:** Der Teil nennt die Oberanforderung, nicht umgekehrt: vor dem ersten Szenario eine Zeile
  `Teil von:` mit genau einer Kennung samt Revision in Backticks. Jede Teilanforderung ist sonst eine gewöhnliche
  Anforderung mit Szenario, Verbindlichkeit und Needs.
- **Needs der Oberanforderung:** `req` heißt „belegt durch die Teilanforderungen“. Weitere Arten verlangen eigene
  Belege, etwa `Needs: req, utest` für einen Test „genau diese drei, kein weiterer“.
- **Dieselbe Spezifikation, dieselbe Sichtbarkeit** wie die Oberanforderung. Ein anderes Bereichskürzel ist erlaubt.
- **Verbindlichkeit der Teile ist frei:** Eine Oberanforderung mit `MUST` darf einen Teil mit `MAY` haben („auf
  Wunsch auch Mattgrau“).
- **Tiefe:** Ein Teil darf selbst Teile haben. Empfohlen sind **höchstens drei Ebenen**; darüber steckt meist ein
  eigenes Thema in der Zerlegung. Das Werkzeug begrenzt die Tiefe nicht.
- **Kundenkennung:** Sie wird nicht vererbt. Die Oberanforderung trägt die Kennung des Kapitels, die Teile auf
  Wunsch die der Unterpunkte; die Kennung des Kapitels ist erst erfüllt, wenn alle Teile es sind.

**Prüfung** in `python -m nachweis pruefen`, jeder Fall ein Befund mit Datei und Zeile:

| Fall | Abhilfe |
|---|---|
| zweite Zeile `Teil von:`; mehrere Kennungen; Kennung ohne Backticks oder ohne Revision | eine Zeile, eine Kennung: `` Teil von: `req~FNC-0010~1` `` |
| Oberanforderung gibt es nicht, steht in einer anderen `spec.md` oder hat eine andere Sichtbarkeit | Kennung berichtigen oder die Zerlegung ändern |
| Verweis nennt eine alte Revision der Oberanforderung | den Teil ansehen, dann den Verweis anpassen |
| Kreis: A ist Teil von B, B Teil von A | eine der beiden Zeilen entfernen |
| Anforderung mit Teilen ohne `req` in der Needs-Zeile; `req` ohne Teile | Needs-Zeile anpassen |
| Zeile `Covers:` in einer Anforderung | stattdessen `Teil von:` schreiben |

OpenFastTrace bekommt jede Zeile `Teil von:` als Abdeckung der Oberanforderung durch den Teil, aus einer temporären
Kopie der Spezifikationen; das Arbeitsverzeichnis bleibt unberührt. Fehlt einem Teil ein Beleg, meldet die
Nachweiskette deshalb auch die Oberanforderung als lückenhaft.

**Ergebnis der Oberanforderung:** das ungünstigste ihrer Teile und eigenen Belege, in der Reihenfolge nicht erfüllt,
nicht geprüft, erfüllt. Ein Teil mit dem Ergebnis „optional“ oder „begründet nicht umgesetzt“ hält sie nicht offen;
haben alle Teile ein solches Ergebnis, erhält sie das ungünstigere, „begründet nicht umgesetzt“ vor „optional“. Ein
Teil, dessen Verweis eine alte Revision nennt, zählt höchstens als „nicht geprüft“.

**In den Dokumenten** stehen Teile eingerückt unmittelbar unter ihrer Oberanforderung, mit einer Gliederungsnummer je
Gruppe (Bereich oder Fähigkeit): 3, darunter 3.1 und 3.2. Ein Teil aus einem anderen Bereich steht in der Gruppe
seiner Oberanforderung. Die Merkmalszeile nennt „Teile FNC-0011, FNC-0012“ oder „Teil von FNC-0010“. Die
Gliederungsnummer verschiebt sich, sobald ein Teil dazukommt; in Verträgen, Mails und Tickets steht deshalb immer die
Kennung. Weder CSV noch Bericht enthalten die Nummer. Ohne Teilanforderungen bleiben alle Dokumente, wie sie sind.

**Ändern:** Steigt die Revision der Oberanforderung, meldet die Prüfung jeden Teil mit altem Verweis, bis er
angesehen und angepasst ist – auch wenn sich an ihm nichts ändert. Der geänderte Verweis allein behält die Revision
des Teils. Kommt ein Teil hinzu oder fällt einer weg, steigt in der Regel die Revision der Oberanforderung. Bleibt sie
gleich, führt das nächste Freigabedokument die Oberanforderung unter „Text geändert, Revision gleich“ und nennt die
hinzugekommenen und weggefallenen Teile; wer freigibt, sieht es.

## 16. Historie

Wer hat eine Anforderung wann geändert, was genau und warum? Die Antwort steht in der Git-Historie, und

    python -m nachweis historie SAF-0001

liest sie aus (ab 1.11.0) – auf der Konsole, als `ausgabe/aenderungsprotokoll.pdf` und als
`ausgabe/aenderungsprotokoll.csv`. Mehrere Kennungen stehen hintereinander, ohne Kennung kommen alle, die es je gab,
auch entfallene. `--bis baseline/1.0` endet mit diesem Stand. Es ist nichts zu pflegen: Kein Datensatz, keine Liste,
nur ordentliche Commits und Vorschläge.

**Das Protokoll ist intern.** Es nennt Namen, Commits und die Begründung aus dem Vorschlag, die für das Team
geschrieben ist. Was der Auftraggeber über Änderungen erfährt, steht im Freigabedokument (Abschnitt 7).

**Stände.** Gezählt wird, was im Hauptzweig ankam: jeder übernommene Pull Request und jeder direkte Commit, der eine
Spezifikation ändert (die erste Elternkette). Ändert ein Zweig eine Anforderung dreimal, ist das ein Eintrag mit dem
Datum der Übernahme. Es zählt die Kennung ohne Revision; eine andere Datei, eine andere Reihenfolge, Zeilenumbrüche und
Leerzeichen sind keine Änderung.

| Art | Bedeutung |
|---|---|
| neu, wieder aufgenommen, entfallen | Die Anforderung kommt hinzu, kommt nach dem Streichen zurück oder fällt weg |
| Revision 1 → 2 | Die Revision ist gestiegen |
| Text geändert, Revision gleich | Titel, Aussage oder Szenarien sind anders, die Revision nicht |
| Feldzeile geändert | Nur Feldzeilen wie `Kundenkennung:` oder `Needs:` sind anders; alter und neuer Wert stehen dabei |
| Kennung umgestellt | Die Anforderung heißt ab hier anders (siehe unten) |

**Wer.** Autoren und Mitautoren (`Co-Authored-By:`) der Commits, die Spezifikationen ändern, und bei einem Merge, wer
übernommen hat; dazu die Nummer des Pull Requests, wenn die Betreffzeile sie nennt („Merge pull request #7 from …“ oder
„… (#12)“). Mailadressen erscheinen nie.

**Warum.** Der Änderungsvorschlag, den derselbe Stand archiviert und dessen Deltas die Anforderung nennen, mit Name,
Datum und dem ersten Absatz seines Abschnitts `## Why`. Dieser Absatz sollte deshalb für sich verständlich sein. Ohne
passenden Vorschlag steht „ohne Änderungsvorschlag“. Das Archivieren ändert die Anforderung und legt den Vorschlag ab, beides
gehört in denselben Pull Request: in der Regel den der Umsetzung, bei einer Baseline vor der Umsetzung einen eigenen (Abschnitt 7).

**Freigaben.** Jede Baseline mit gültigem Freigabedatensatz (Abschnitt 7) steht an ihrer Stelle: „freigegeben in
baseline/1.0 am 10.12.2026 von M. Muster, Revision 1“.

**Umgestellte Kennungen.** Eine Kennung ändert sich nie (Abschnitt 2). Die eine Ausnahme ist ein Projekt, das seine
Kennungen als Ganzes umstellt, etwa auf Bereichskürzel. Eine CSV in UTF-8 mit Semikolon und den Spalten `alt` und `neu`
hält das fest:

    [historie]
    umstellungen = ["nachweis/umstellung.csv"]

    alt;neu
    req~alarm;req~SAF-0001

Damit beginnt die Historie von SAF-0001 mit den Einträgen von `req~alarm`; ohne die Angabe erscheint die alte Kennung
als entfallen und die neue als neu. Beide Kennungen stehen ohne Revision da. Eine fehlende Datei, eine leere Zelle oder
eine Kennung, die zweimal umgestellt wird, bricht den Befehl mit einer Meldung ab.

**Grenzen.** Die Historie ist so gut wie die Git-Historie. Sie braucht den ganzen Klon mit Tags
(`git fetch --unshallow --tags`), und wer die Historie umschreibt, schreibt auch das Protokoll um. Nicht committete
Änderungen fehlen; das Protokoll ist dann als Entwurf gekennzeichnet. Sie liest `nachweis.toml` und die Spezifikationen
ab der Wurzel des Repositorys, wie der Vergleich mit einer Baseline; liegt das Projekt in einem Unterordner, sagt das ein
Hinweis.

## 17. Ordner und Pfade

Was `nachweis` liest und ein Mensch anlegt, liegt in einem neuen Projekt unter `nachweis/` (ab 1.12.0). So sieht, wer das
Repository öffnet, was zusammengehört:

    nachweis.toml          Einstellungen
    nachweis/
      konventionen.md      dieses Dokument
      nachweise/           manuelle Nachweise (Abschnitt 5) und der Mutationsvermerk (Abschnitt 9)
      freigaben/           Freigabedatensätze und unterschriebene Dokumente (Abschnitt 7)
      kundendokument/      Listen zum Kundendokument (Abschnitt 13), nur wenn es eines gibt
      klaerungen.md        Klärungsliste (Abschnitt 14), nur wenn das Projekt eine führt
      glossar.md           Glossar (Abschnitt 18), nur wenn das Projekt eines führt
      umstellung.csv       nur nach einer Umstellung der Kennungen (Abschnitt 16)
      logos/               Logos der Dokumente (Abschnitt 8), nur wenn das Projekt welche hat
    openspec/              Anforderungen und Änderungsvorschläge
    ausgabe/               erzeugte Dokumente, nicht eingecheckt

`openspec/` und `nachweis.toml` bleiben im Wurzelordner: OpenSpec erwartet seinen Ordner dort, und an `nachweis.toml`
erkennt das Werkzeug den Projektordner.

**Jeder Pfad ist eine Einstellung** in `nachweis.toml`, relativ zum Projektordner. Abschnitt in `AGENTS.md`, Skill und
Hinweise nennen die eingestellten Pfade. Nach einer Änderung von Hand bringt `python -m nachweis init` Abschnitt und
Skill nach; `python -m nachweis pruefen` erinnert daran. Fehlt ein Schlüssel, gilt der Ort von vor 1.12.0. Ein
bestehendes Projekt läuft also weiter, ohne etwas zu ändern:

| Schlüssel | neues Projekt | ohne den Schlüssel |
|---|---|---|
| `[matrix] nachweise` | `nachweis/nachweise` | `nachweise` |
| `[projekt] freigaben` | `nachweis/freigaben` | `freigaben` |
| `[projekt] konventionen` | `nachweis/konventionen.md` | `docs/konventionen.md` |
| `[mutation] vermerk` | `nachweis/nachweise/mutation.json` | `nachweise/mutation.json` |

**Ein bestehendes Projekt umziehen:**

    python -m nachweis umziehen                          # nach nachweis/
    python -m nachweis umziehen --ordner anforderungen   # oder in einen anderen Ordner

Der Befehl verschiebt mit `git mv` Nachweise, Freigaben, Konventionen, die Listen des Kundendokuments, Klärungsliste,
Glossar, Umstellungslisten und Logos, stellt `nachweis.toml` und `openspec/config.yaml` um und erneuert Abschnitt und Skill. Er
verlangt ein Arbeitsverzeichnis ohne nicht committete Änderungen und committet nicht: Den Umzug gibt ein Mensch als
eigenen Pull Request frei. Baselines bleiben gültig, weil ihre Freigabedatensätze mitziehen.

- **Es bleibt, wo es ist,** was unter `openspec/` oder außerhalb des Projektordners liegt, was schon unter dem Zielordner
  liegt, was Werkzeuge erzeugen und was es nicht gibt. Die Einstellung bleibt dann, wie sie ist.
- **Er bricht ab, ohne etwas zu ändern,** wenn es ein Ziel schon gibt, zwei Dateien dasselbe Ziel hätten, eine Datei
  nicht eingecheckt ist oder `nachweis.toml` einen Pfad anders schreibt als in einer Zeile `schlüssel = "…"`.
- **Danach ansehen:** Die Ausgabe nennt jede Zeile, die einen alten Pfad noch enthält, etwa in einem README oder einem
  CI-Ablauf, und jede Datei, die neben der Liste des Kundendokuments liegen geblieben ist. Beides ändert der Befehl nicht.
  Dieses Dokument und die README in den beiden Ordnern stammen aus der Vorlage: Hat das Projekt sie nicht geändert,
  genügt es, sie zu löschen und `python -m nachweis init` aufzurufen.
- **Vorher offene Branches zusammenführen.** Legt einer danach noch einen Freigabedatensatz am alten Ort ab, findet die
  Prüfung ihn nicht und meldet die Baseline als nicht freigegeben.

## 18. Glossar

Dasselbe Wort heißt nicht für jeden dasselbe: Gehört zum „Alarm“ ein Ton, oder ist nur die rote Leuchte gemeint? Das
**Glossar** (ab 1.15.0) erklärt die Begriffe des Projekts, und der Auftraggeber bestätigt sie mit der Freigabe.

    [glossar]
    datei = "nachweis/glossar.md"

Die Datei ist Markdown; gelesen wird ihre erste Tabelle, deren Kopfzeile alle Pflichtspalten enthält. Text davor
und danach ist erlaubt.

    | Begriff | Bedeutung | Kundenwort | Bezug |
    |---|---|---|---|
    | Alarm | Die Statusleuchte ist rot; einen Ton gibt es nicht. | Warnung | SAF-0001, LH-017 |
    | Normalbetrieb | Das Gerät misst, und es besteht kein Alarm. | | |

| Spalte | Pflicht | Inhalt |
|---|---|---|
| `Begriff` | ja | das Wort, wie es in den Anforderungen steht; eindeutig, Groß- und Kleinschreibung zählt nicht |
| `Bedeutung` | ja | was es in diesem Projekt heißt, in einer Zeile; ein senkrechter Strich steht als `\|` |
| `Kundenwort` | nein | wie der Auftraggeber es nennt, wenn er ein anderes Wort benutzt; darf auch ein anderer Begriff des Glossars sein |
| `Bezug` | nein | Kurznamen von Anforderungen (`SAF-0001`) oder Kennungen des Kundendokuments (`LH-017`), durch Kommas getrennt; leer heißt: gilt allgemein |

Weitere Spalten werden übergangen. Hinein gehört, was in den Anforderungen vorkommt und sich verschieden verstehen lässt
oder beim Auftraggeber anders heißt. **Was das System leisten soll, gehört in eine Anforderung:** Steht in einer
Bedeutung „spätestens nach 2 Sekunden“, verlangt niemand dafür einen Beleg.

**Prüfung** in `python -m nachweis pruefen`:

| Fall | Wirkung |
|---|---|
| Datei fehlt, ist nicht UTF-8 oder hat keine Tabelle mit `Begriff` und `Bedeutung` | Befund, scheitert |
| Begriff leer oder doppelt; Bedeutung leer | Befund mit Zeile, scheitert |
| Bezug weder Anforderung noch Kennung des Kundendokuments | Befund mit Zeile und Bezug, scheitert |

Ob eine Bedeutung stimmt und ob die Anforderungen den Begriff einheitlich benutzen, prüft nur ein Mensch.

**Im Freigabedokument** steht unmittelbar vor dem Wortlaut der Anforderungen der Abschnitt „Begriffe“: alle Begriffe in
alphabetischer Reihenfolge mit Bedeutung, Kundenwort und Bezug. Die erste Seite nennt ihre Zahl, und bei der
Unterschrift steht, dass der Auftraggeber mit der Baseline auch die Bedeutung der Begriffe bestätigt. **Diese Sätze sind
Formulierungsvorschläge, keine Rechtsberatung.** Hat das Glossar einen Befund, entsteht kein Freigabedokument, und
`python -m nachweis freigabe` endet mit 1: Der Auftraggeber soll keine Anforderungen unterschreiben, deren Begriffe er
nicht gesehen hat.

**Änderungen seit der vorigen Baseline** stehen unter „Änderungen gegenüber baseline/1.0“ in einem eigenen Teil „Begriffe“:

| Teil | Inhalt |
|---|---|
| Neu | Begriffe, die es zum Tag der vorigen Baseline nicht gab; gab es noch kein Glossar, nur ein Satz |
| Geändert | andere Bedeutung oder anderes Kundenwort: beide Fassungen mit markierten Unterschieden, dazu jede Anforderung aus `Bezug` mit „Rev. 1 → Rev. 2“, „Revision gleich“ oder „neu“ |
| Entfallen | die letzte Bedeutung |

Leerraum, Groß- und Kleinschreibung des Begriffs und ein anderer `Bezug` sind keine Änderung. **Eine geänderte Bedeutung
kann eine Anforderung ändern, deren Text gleich bleibt.** Deshalb wird jede Anforderung durchgesehen, die den Begriff
benutzt, auch wenn `Bezug` sie nicht nennt; verlangt sie jetzt etwas anderes, steigt ihre Revision (Abschnitt 3).
„Revision gleich“ ist kein Befund, sondern die Stelle, an der beide Seiten noch einmal hinsehen.

Ohne Abschnitt `[glossar]` gibt es nichts davon, auch nicht, wenn die vorige Baseline ein Glossar hatte. Wer es aufgeben
will, lässt den Abschnitt bis zur nächsten Freigabe stehen und leert die Tabelle: So führt das Freigabedokument alle
Begriffe als entfallen auf. `init` legt kein Glossar an; die Vorlage von `nachweis.toml` nennt den Abschnitt als
Kommentar. Abnahmeprotokoll, Matrix und Prüfzeugnis enthalten keine Begriffe.

## 19. Stände vergleichen

Wer Anforderungen überarbeitet hat, will sie noch einmal lesen, und wer mit dem Auftraggeber über Änderungen spricht, will
sie zeigen. Beides geht am besten im fertigen Text, in dem nur das Geänderte auffällt:

    python -m nachweis vergleich                               # letzter Commit → Arbeitsstand
    python -m nachweis vergleich baseline/1.0                  # Baseline → Arbeitsstand
    python -m nachweis vergleich baseline/1.0 baseline/1.1     # Baseline → Baseline
    python -m nachweis vergleich 4f26290 main                  # Commit → Branch
    python -m nachweis vergleich --vorschlag hoehere-grenze    # gültig → nach Übernahme des Vorschlags

Der Befehl (ab 1.16.0) schreibt `ausgabe/vergleich.pdf` und ändert sonst nichts. Jeder Stand ist ein Tag, ein Branch oder ein
Commit; heißen ein Tag und ein Branch gleich, gilt der Tag. Der **Arbeitsstand** sind die Dateien, wie sie gerade daliegen,
auch neue und nicht eingecheckte. Sind Anforderungen und Begriffe beider Stände gleich, sagt der Befehl das und schreibt kein
Dokument. Einem KI-Assistenten genügen freie Worte wie „die neuesten Änderungen“; er nennt die Stände, bevor er vergleicht.

**Das Dokument** nennt auf der ersten Seite beide Stände mit Commit und Zeitpunkt und die Zahl der neuen, geänderten,
entfallenen und unveränderten Anforderungen. Danach folgen die Begriffe des Glossars und alle Anforderungen im Wortlaut, in der
Reihenfolge des neuen Stands; eine entfallene steht an ihrer bisherigen Stelle. Mit `--nur-geaenderte` fehlen die
unveränderten, und das Dokument nennt ihre Zahl.

| Markierung | Bedeutung |
|---|---|
| kräftig rot, durchgestrichen | entfernt |
| kräftig grün, unterstrichen | neu |
| blass rot, dann blass grün | ein nur teilweise geändertes Wort: Kräftig sind allein die Buchstaben, die sich unterscheiden |
| blass mit „verschoben, war hier“ und „verschoben, steht jetzt hier“ | wortgleich an anderer Stelle derselben Anforderung |
| ohne Farbe | unverändert |

- Eine **Zahl** ist mit ihrer Einheit immer ganz markiert: aus „28 °C“ wird „30 °C“. Eine einzelne Ziffer übersieht man.
- Stimmt weniger als die Hälfte der Wörter eines **Satzes** überein, steht erst der alte ganz da, dann der neue. Auch der Teil
  bis zu einem Strichpunkt zählt als Satz.
- **Verschoben** heißen kann ein Satz der Aussage, ein Schritt oder ein ganzes Szenario. Wandert ein Satz in eine andere
  Anforderung, ist er dort neu und hier entfernt: Er verlangt jetzt etwas an anderer Stelle.
- Kennung, Revision, Titel, Feldzeilen, Nachweisarten und Begriffe folgen denselben Regeln. Ein ausgetauschtes **Bild** steht
  zweimal da, das bisherige rot, das neue grün gerahmt.
- Zeilenumbrüche, Leerzeichen, die Reihenfolge der Anforderungen und ihre Datei sind keine Änderung.
- Umgestellte Kennungen (`[historie] umstellungen`, Abschnitt 16) gelten als dieselbe Anforderung.

**Ein offener Vorschlag** wird nur im Speicher übernommen, wie es `openspec archive` täte. Passt er nicht zu den gültigen
Anforderungen, etwa weil er eine ändert, die es nicht gibt, bricht der Befehl ab: Ein Vergleich, in dem eine Änderung fehlt,
wäre schlimmer als keiner. Fehlt in einer geänderten Anforderung ein bisheriges Szenario, nennt es ein Hinweis; der Vergleich
zeigt es als entfernt.

**Drei Dokumente zeigen Änderungen:**

| Dokument | wofür | für wen |
|---|---|---|
| Vergleich | lesen und besprechen, zwischen beliebigen Ständen | Team und Auftraggeber; ohne Autoren, Commit-Nachrichten und Begründungen aus Vorschlägen |
| Freigabedokument (Abschnitt 7) | unterschreiben, seit der letzten Baseline | Auftraggeber |
| Änderungsprotokoll (Abschnitt 16) | nachsehen, wer was wann warum geändert hat | nur das Team |

**Freigegeben wird mit dem Vergleich nichts,** und das steht auf jeder Seite. `nachweis.toml` muss im obersten Ordner des
Repositorys liegen; in einem Unterordner geht nur `--vorschlag`.
