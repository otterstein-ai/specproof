# Design

## Context

`nachweis.toml` stellt heute schon zwei Ordner ein: `[matrix] nachweise` (Vorgabe `nachweise`) und
`[projekt] freigaben` (Vorgabe `freigaben`), dazu `[mutation] vermerk`, `[kundendokument] liste` und
`nicht_uebernommen`, `[klaerungen] datei` (seit 1.8.0), `[historie] umstellungen` (seit 1.11.0) und die beiden
Logos unter `[projekt]`. Fest sind:

- `docs/konventionen.md`: `init` legt die Datei dort an; Abschnitt in `AGENTS.md`, Skill, `openspec/config.yaml`
  und die Kommentare der Vorlage nennen den Pfad wörtlich.
- `nachweise/` und `freigaben/` im Abschnitt in `AGENTS.md` und im Skill.
- `init` legt `nachweise/README.md` und `freigaben/README.md` an, unabhängig davon, was `nachweis.toml` sagt.

Abschnitt und Skill erneuert `init` nur, wenn ihre Versionsangabe älter ist (`EIN-0011`).

Frühere Stände liest das Werkzeug an einer Stelle: `staende.lies_stand` holt die Anforderungen einer früheren
Baseline aus Git, mit dem Ordner der Spezifikationen aus der `nachweis.toml` jenes Stands. Ebenso lesen
Prüfung und Freigabedokument die Klärungsliste einer früheren Baseline (`klaerungen.liste_im_stand`) und die
Historie die Spezifikationen jedes Stands. Nachweise, Freigaben, Umstellungslisten und Logos liest es immer aus dem
Arbeitsverzeichnis, mit den Pfaden der heutigen `nachweis.toml`.

## Goals / Non-Goals

**Goals**

- Ein neues Projekt hat oben `openspec/`, `nachweis/` und `nachweis.toml`, dazu, was das Projekt selbst mitbringt.
- Jede Anweisung an Menschen und KI-Assistenten nennt die Pfade, die tatsächlich gelten.
- Ein bestehendes Projekt zieht mit einem Befehl um, ohne dass eine Baseline ihre Freigabe verliert.
- Wer nicht umzieht, merkt nichts.

**Non-Goals**

- `openspec/` verschieben; Erwähnungen in Dateien des Projekts umschreiben (proposal.md).

## Decisions

### 1. Name `nachweis/`

- `nachweis` heißt das Paket, der Befehl (`python -m nachweis`) und die Einstellungsdatei (`nachweis.toml`).
  Ein Ordner mit demselben Namen sagt: Hier liegt, was dieses Werkzeug liest und anlegt.
- *Verworfen:* `anforderungen/`. Die Anforderungen selbst liegen in `openspec/specs/`. Ein Ordner
  `anforderungen/`, in dem keine Anforderung steht, führt gerade den Leser in die Irre, für den der Umbau gedacht
  ist.
- *In Kauf genommen:* `nachweis/nachweise/` liest sich doppelt. „Nachweise“ ist der eingeführte Name der
  Datensätze, und ein neuer Name wäre teurer als die Wiederholung.
- **Gleicher Name wie das Paket** (erprobt am 22.12.2026 mit 1.11.0): `python -m nachweis` sucht zuerst im
  aktuellen Ordner, nimmt aber das installierte Paket, solange im Ordner `nachweis/` keine `__init__.py` liegt.
  Das gilt für die Installation aus Git und für eine editierbare. Ist `nachweis` nicht installiert, lautet die
  Meldung statt „No module named nachweis“ künftig „No module named nachweis.__main__; 'nachweis' is a package
  and cannot be directly executed“. Die README nennt diese Meldung und die Abhilfe: installieren oder die
  richtige Umgebung aktivieren.
- Wer einen anderen Namen will, ruft `umziehen --ordner <name>` auf oder trägt die Pfade selbst ein.

### 2. Aufbau

```text
nachweis.toml
nachweis/
  konventionen.md
  nachweise/          (README.md, Datensätze, mutation.json)
  freigaben/          (README.md, Datensätze, unterschriebene Dokumente)
  kundendokument/     (Dateien des Kundendokuments, nur in Kundenprojekten)
  klaerungen.md       (Klärungsliste, wenn das Projekt eine führt)
  umstellung.csv      (nur nach einer Umstellung der Kennungen)
  logos/              (Logos der Dokumente, wenn das Projekt welche hat)
openspec/
ausgabe/              (erzeugt, nicht eingecheckt)
```

Die letzten vier legt `init` nicht an; die Vorlage nennt ihre Orte nur in den auskommentierten Abschnitten und im
Kommentar zu den Logos.

### 3. Pfade: Einstellung, Vorgabe, Vorlage

| Schlüssel | Vorgabe im Code (ohne Schlüssel) | Vorlage für neue Projekte |
|---|---|---|
| `[matrix] nachweise` | `nachweise` | `nachweis/nachweise` |
| `[projekt] freigaben` | `freigaben` | `nachweis/freigaben` |
| `[projekt] konventionen` (neu) | `docs/konventionen.md` | `nachweis/konventionen.md` |
| `[mutation] vermerk` | `nachweise/mutation.json` | `nachweis/nachweise/mutation.json` |

Die Vorgaben im Code bleiben, damit ein Projekt ohne diese Schlüssel seine Ordner behält. Die Vorlage nennt
jeden Schlüssel ausdrücklich; ein Projekt aus `init` hat sie also alle.

### 4. `init` liest eine vorhandene `nachweis.toml`

Gibt es `nachweis.toml`, nimmt `init` die Pfade daraus, sonst die der Vorlage. Daraus folgen die Orte von
Konventionen und den beiden README sowie die Pfade in Abschnitt, Skill und Hinweisen. Ohne diese Regel legte ein
`init` in einem bestehenden Projekt nach dem Versionswechsel leere Ordner unter `nachweis/` an.

### 5. Platzhalter in Abschnitt und Skill

Die Vorlagen bekommen `{{NACHWEISE}}`, `{{FREIGABEN}}` und `{{KONVENTIONEN}}`, wie heute schon `{{VERSION}}`.
`init` setzt die Pfade ein, Ordner mit Schrägstrich am Ende (`nachweis/nachweise/`).

Erneuert wird, wenn der Text zwischen den Marken in `AGENTS.md` oder die Skill-Datei von dem abweicht, was
die installierte Version mit den heutigen Pfaden schreiben würde, nicht nur bei älterer Version. Der Abschnitt
gehört laut seiner Anfangsmarke ohnehin dem Werkzeug („Änderungen hier gehen verloren“), der Skill ebenso. Eine
neuere Versionsangabe als die installierte bleibt wie bisher unangetastet: Dann ist das Werkzeug im Projekt
veraltet, nicht der Text.

`python -m nachweis pruefen` gibt den bestehenden Hinweis „`init` aktualisiert …“ auch dann aus, wenn der
Abschnitt andere Pfade nennt; der Rückgabewert bleibt gleich.

### 6. `umziehen`

```text
python -m nachweis umziehen [--ordner nachweis] [--wurzel PFAD]
```

1. **Voraussetzungen:** Git-Repository, `nachweis.toml` vorhanden, keine nicht committeten Änderungen. Sonst
   bricht der Befehl ab, bevor er etwas ändert, und nennt den Grund. Der saubere Stand macht den Umzug zu genau
   einer prüfbaren Änderung.
2. **Was umzieht:**

   | Quelle (aus `nachweis.toml` oder Vorgabe) | Ziel |
   |---|---|
   | Ordner der Nachweise | `<ordner>/nachweise` |
   | Ordner der Freigaben | `<ordner>/freigaben` |
   | Konventionen | `<ordner>/konventionen.md` |
   | jede Datei aus `[kundendokument]` | `<ordner>/kundendokument/<dateiname>` |
   | Klärungsliste | `<ordner>/<dateiname>` |
   | jede Umstellungsliste der Historie | `<ordner>/<dateiname>` |
   | beide Logos | `<ordner>/logos/<dateiname>` |

   - **Bleibt, wo es ist:** was schon am Ziel liegt; was unter `openspec/` liegt, etwa die Umstellungsliste eines
     archivierten Vorschlags wie in diesem Repository; was außerhalb des Projektordners liegt, etwa ein Logo, das
     mehrere Projekte teilen. Die Einstellung bleibt dann unverändert. Ebenso bleibt, was Werkzeuge erzeugen:
     Testergebnisse, Mutationsberichte und der Ordner `ausgabe`.
   - **Fehlt die Quelle,** gibt es nichts zu verschieben, und die Einstellung bleibt. Einen fehlenden Pfad
     melden schon heute `pruefen` und, bei einer Umstellungsliste, `historie`.
   - **Eine Datei in zwei Einstellungen,** etwa ein Bild für beide Logos, zieht einmal um; beide nennen den neuen
     Pfad.
   - **Abbruch, bevor sich etwas ändert:** wenn es das Ziel schon gibt, wenn zwei verschiedene Dateien dasselbe
     Ziel hätten oder wenn eine Datei nicht eingecheckt ist. `git mv` lehnt eine einzelne nicht eingecheckte Datei
     ab; ohne die Prüfung vorab bliebe ein halber Umzug zurück. In einem Ordner, der als Ganzes umzieht, nimmt
     `git mv` auch solche Dateien mit (beides erprobt).
   - **Neben der Kundenliste:** Liegen in ihrem Ordner weitere eingecheckte Dateien, nennt die Ausgabe sie. Sie
     bleiben, weil `nachweis` nicht weiß, was sie sind.
3. **Verschieben mit `git mv`**, damit Git die Dateien als verschoben erkennt und `git log --follow` ihre
   Geschichte zeigt.
4. **`nachweis.toml`:** Die Werte der verschobenen Schlüssel werden zeilenweise im richtigen Abschnitt ersetzt,
   auch in einer Liste auf einer Zeile (`umstellungen`); Kommentare bleiben. Fehlt ein Schlüssel, weil die Vorgabe
   galt, wird er im Abschnitt ergänzt. Liegt der Mutationsvermerk im Ordner der Nachweise, zieht `vermerk` mit.
   Erwähnungen des alten Pfads der Konventionen in Kommentaren der Datei werden ersetzt.
5. **`openspec/config.yaml`:** Der alte Pfad der Konventionen wird durch den neuen ersetzt, sonst nichts.
6. **Abschnitt und Skill** werden mit den neuen Pfaden erneuert (Entscheidung 5).
7. **Ausgabe:** was verschoben und welche Datei geändert wurde, dann jede eingecheckte Textdatei mit Zeile, die
   einen alten Pfad noch nennt (`git grep`), ohne `openspec/changes/archive/`. Zum Schluss: Änderung prüfen,
   `python -m nachweis pruefen` aufrufen, als Pull Request einreichen.
8. **Kein Commit, kein Tag.** Den Umzug gibt ein Mensch frei wie jede andere Änderung.

Ein zweiter Aufruf nach dem Umzug findet nichts zu verschieben, ändert nichts und sagt das.

### 7. Freigaben früherer Baselines

Die Prüfung sucht Freigabedatensätze nur im Ordner, den die heutige `nachweis.toml` nennt (`ABN-0002`). Mit dem
Umzug ziehen alle Datensätze mit, auch die früherer Baselines, und der Datensatz nennt sein unterschriebenes
Dokument relativ zu sich selbst. Danach findet die Prüfung jede Baseline wie zuvor. Eine Suche am alten Ort gibt
es nicht und braucht es nicht.

Was passiert, wenn trotzdem etwas am alten Ort landet, etwa aus einem Branch, der vor dem Umzug abgezweigt ist:
Ein Freigabedatensatz dort wird nicht gelesen; zu seinem Baseline-Tag meldet die Prüfung „kein
Freigabedatensatz“ und scheitert. Der Fehler ist also laut, nicht still.

`staende.lies_stand` liest die Anforderungen früherer Baselines mit der `nachweis.toml` jenes Stands; der Umzug
berührt `openspec/` nicht.

### 8. Version 1.12.0, keine neue Hauptversion

Die Änderung ist groß, aber verträglich: Ein bestehendes Projekt läuft ohne eigenes Zutun unverändert weiter,
weil die Vorgaben im Code bleiben (Entscheidung 3) und der Umzug nur auf ausdrücklichen Befehl geschieht. Neu
sind ein Befehl, ein Schlüssel und die Vorlage für neue Projekte. Nach Semantic Versioning ist das eine
Nebenversion.

Eine neue Hauptversion wäre fällig, wenn die Vorgaben im Code auf `nachweis/` wechselten oder der bisherige
Aufbau nicht mehr unterstützt würde: Ein Projekt ohne die Schlüssel fände dann seine Freigaben nicht mehr, und
seine Prüfung würde rot.

Reihenfolge der Versionen: 1.7.0 Freigabedokument (#10), 1.8.0 Klärungsliste (#12), 1.9.0 Teilanforderungen
(#15), 1.10.0 alte Fassung und Änderungsgrund im Freigabedokument (#19), 1.11.0 Historie je Anforderung (#18), 1.12.0
dieser Umbau (entschieden am 22.12.2026). Er kommt zuletzt, weil er viele Pfade verschiebt, und bleibt der einzige
Inhalt von 1.12.0. Klärungsliste, Umstellungslisten und Logos ziehen mit (Entscheidung 6, ergänzt am 22.12.2026).

## Risks / Trade-offs

- **Offene Branches:** Ein Branch, der vor dem Umzug abgezweigt ist und Datensätze am alten Ort anlegt, kollidiert
  beim Zusammenführen nicht, legt die Datei aber am falschen Ort ab. Gegenmittel: Die Prüfung scheitert dann laut
  (Entscheidung 7), und die Ausgabe von `umziehen` rät, offene Branches vorher zusammenzuführen.
- **Zeilenweises Bearbeiten von `nachweis.toml`:** Ein TOML-Schreiber würde Kommentare verlieren. Der Ersatz
  arbeitet nur auf Zeilen der Form `schlüssel = "wert"` oder `schlüssel = ["wert", …]` im richtigen Abschnitt;
  eine ungewöhnlich geschriebene Zeile, etwa ein Wert über mehrere Zeilen, lässt den Befehl abbrechen, bevor er
  etwas ändert.
- **Erneuern bei Abweichung:** Wer den Skill im Projekt von Hand angepasst hat, verliert das beim nächsten
  `init`, auch ohne Versionswechsel. Der Skill sagt das schon heute in seinem ersten Absatz.

- **Spätere Einstellungen:** Nennt eine künftige Version eine weitere Datei in `nachweis.toml`, könnte `umziehen`
  sie vergessen. Gegenmittel: Ein Test zieht das Beispielprojekt um, das jede Einstellung zeigt (`EIN-0019`), und
  scheitert, wenn danach ein Wert auf eine eingecheckte Datei außerhalb von `nachweis/` und `openspec/` zeigt.
- **Relative Links in der Klärungsliste:** Von `docs/` nach `nachweis/` bleibt die Tiefe gleich, `../`-Links stimmen
  also weiter. Links auf Nachbardateien in `docs/` brechen. `umziehen` ändert den Inhalt nicht; das fällt bei der
  Durchsicht des Pull Requests auf.

## Open Questions

Keine.
