# Design

## Context

Anforderungen stehen mit fester Kennung und Revision in `openspec/specs/**/spec.md` (Ordner einstellbar unter
`[trace] spezifikationen`). Änderungen laufen als OpenSpec-Vorschlag, der beim Umsetzen nach
`openspec/changes/archive/<datum>-<name>/` wandert; seine Deltas (`specs/**/spec.md`) führen die betroffenen
Anforderungen unter `ADDED`, `MODIFIED`, `REMOVED` und `RENAMED`. Baselines sind Tags mit Freigabedatensatz
(`ABN-0002`). `staende.lies_stand` liest heute schon die Anforderungen eines beliebigen Git-Stands mit der
`nachweis.toml` dieses Stands, ohne das Arbeitsverzeichnis anzufassen; `aenderungen.vergleiche` vergleicht zwei
Stände je Kennung.

Für #18 ist am 17.12.2026 entschieden: aus Git abgeleitet, nur Stände des Hauptzweigs, intern. Am
22.12.2026 kam die Reihenfolge dazu: zuerst das Freigabedokument mit alter Fassung und Änderungsgrund (#19, Version
1.10.0), danach die Historie als Version 1.11.0.

## Goals / Non-Goals

**Goals**

- Je Anforderung ihre ganze Geschichte: wann, wer, was, warum, welche Fassung freigegeben.
- Ohne Pflege: alles aus Git, auch rückwirkend.
- Schnell genug, um es jederzeit aufzurufen, auch bei Hunderten von Ständen.

**Non-Goals**

- Freigabedokument, Änderungsgrund als Feldzeile (#19); Zustimmungen aus GitHub; Historie der Nachweise
  (proposal.md).

## Decisions

### 1. Erste Elternkette von `--bis`

Der Befehl geht `git log --first-parent <bis>` durch, Vorgabe `HEAD`. Jeder Commit dieser Kette ist ein **Stand**:
ein Merge-Commit steht für einen übernommenen Pull Request, ein Commit ohne Merge für einen direkten Commit oder
einen zusammengefassten Pull Request. Verglichen wird jeder Stand mit seinem **ersten Elternteil**
(`--diff-merges=first-parent`), also genau mit dem, was der Pull Request am Hauptzweig geändert hat.

- *Ausprobiert:* `git log --first-parent -- openspec/specs` liefert bei einem Zweig mit drei Commits, von denen
  zwei die Spezifikation ändern, genau den Merge-Commit; die Commits des Zweigs erscheinen nicht.
- *Warum `HEAD` statt eines festen Hauptzweigs:* In der CI und auf dem Hauptzweig ist es dasselbe. Auf einem
  Arbeitszweig zeigt das Protokoll zusätzlich, was dieser Zweig ändern würde – nützlich beim Gegenlesen. Die erste
  Seite nennt Zweig und Commit, so ist klar, welche Kette gemeint ist. Mit `--bis baseline/1.0` entsteht das
  Protokoll bis zu einer Baseline.
- *Rebase-Merge:* Jeder Commit landet einzeln auf der Kette und ist ein eigener Stand. Das ist richtig: So wurde
  er übernommen.
- *Flacher Klon:* Ohne vollständige Historie sähe der erste vorhandene Stand aus, als käme jede Anforderung dort
  neu hinzu. Der Befehl bricht deshalb ab (Rückgabewert 2) und nennt die Abhilfe – dieselbe Meldung wie
  `python -m nachweis ci` (`ablauf.FLACHER_KLON`). Ohne Git-Repository oder ohne Commit ebenfalls 2.

### 2. Nur Stände, die Spezifikationen berühren

- **Ordner:** die Vereinigung aller Ordner, die `[trace] spezifikationen` in irgendeiner `nachweis.toml` der Kette
  nennt, dazu die Vorgabe `openspec/specs`. Gelesen über die wenigen Stände, die `nachweis.toml` ändern. So bleibt
  ein Umzug der Spezifikationen sichtbar, ohne dass Anforderungen als entfallen und neu erscheinen.
- **Lesen:** ein Aufruf `git log --first-parent --diff-merges=first-parent --name-status --format=…` liefert alle
  Stände mit geänderten Dateien; die Dateien selbst kommen über einen einzigen Prozess `git cat-file --batch`.
  Je Stand werden nur die geänderten `spec.md` neu gelesen; die übrigen kommen aus einem Zwischenspeicher je
  Datei. Gelöschte und hinzugekommene Dateien werden einfach entfernt und eingelesen – eine Erkennung von
  Umbenennungen braucht es nicht, weil die Kennung zählt.
- **Je Stand** gilt die `nachweis.toml` dieses Stands, wie in `staende.lies_stand`.
- *Größe:* Dieses Repository hat 17 solcher Stände. Ziel: einige tausend in wenigen Sekunden; ein Test misst
  nichts, aber zählt die Git-Aufrufe (höchstens einer je Stand für `nachweis.toml`, sonst konstant).

### 3. Vergleich je Kennung

Je Stand und Kennung **ohne Revision** höchstens ein Eintrag. Die **Art** ist die stärkste zutreffende:

| Art | Wann |
|---|---|
| neu | Kennung kommt erstmals vor |
| wieder aufgenommen | Kennung kam früher vor, war entfallen und ist wieder da |
| Revision alt → neu | Revision geändert |
| Text geändert, Revision gleich | Titel, Aussage oder Szenarien geändert |
| Feldzeile geändert | nur `Verbindlichkeit:`, `Sichtbarkeit:`, `Kundenkennung:` oder `Needs:` (und künftige Feldzeilen) geändert |
| entfallen | Kennung kommt nicht mehr vor |
| Kennung umgestellt | Entscheidung 8 |

- Geänderte Feldzeilen stehen bei jedem Eintrag dabei („Kundenkennung: LH-017 → LH-017, LH-018“), auch wenn die
  Art „Revision“ ist.
- **Nicht gezählt:** Datei, Reihenfolge in der Datei und Leerraum – dieselbe Regel wie `ABN-0004`. Eine Anforderung,
  die nur die Datei wechselt, hat keinen Eintrag.
- **Alte Schreibweise** ohne Feldzeilen liest `kennungen.lies_anforderungen` wie heute. Bekommt sie bei gleicher
  Revision die Zeile `Verbindlichkeit: MUST`, ist das „Feldzeile geändert: Verbindlichkeit – → MUST“; verschwand
  dabei „MUST“ aus der Aussage, steht der Unterschied im Wortlaut.
- **Blöcke ohne genau eine Kennung** werden übergangen wie in `aenderungen.py`; `pruefen` meldet sie ohnehin. Steht
  eine Kennung in einem Stand doppelt, zählt der erste Block in Dateireihenfolge, und der Eintrag trägt den Hinweis
  „in diesem Stand mehrfach“.

### 4. Unterschied im Wortlaut

Wortweise (`difflib` über Wörter) zwischen dem ganzen Block vorher und nachher: Titel, Feldzeilen, Aussage,
Szenarien.

- **Konsole:** wie `git diff --word-diff`: `[-28 °C-]{+30 °C+}`.
- **PDF:** entfernt durchgestrichen, hinzugefügt unterstrichen – lesbar ohne Farbe, wie im
  Freigabedokument seit 1.10.0 (#19); Vergleich und Markierung kommen von dort.
- **CSV:** beide Fassungen vollständig in eigenen Spalten; Werkzeuge bilden den Unterschied selbst.

### 5. Wer und wann

| Angabe | Quelle |
|---|---|
| Datum | Commit-Datum des Stands (`%cI`): wann die Änderung im Hauptzweig ankam |
| Commit | 12 Zeichen, wie in den übrigen Dokumenten |
| Autoren | Namen (`%an`) und Zeilen `Co-Authored-By:` aller Commits in `<erster Elternteil>..<Stand>`, die einen Ordner mit Spezifikationen berühren; je Name einmal |
| übernommen von | bei einem Merge-Commit dessen Autor – bei GitHub, wer auf „Merge“ geklickt hat; sonst leer |
| PR-Nummer | Betreffzeile „Merge pull request #7 from org/zweig“ oder „… (#12)“ am Ende; dazu der Zweigname aus der Merge-Nachricht |

- **Keine Mailadresse,** nirgends: Auch ein internes Dokument wird weitergereicht, und der Name genügt.
- **Mitautoren** stehen mit, auch ein KI-Assistent („Claude“). Wer an einer Anforderung mitgeschrieben hat, gehört
  in ein Änderungsprotokoll.
- **Nach einem Umzug des Repositorys** beziehen sich ältere PR-Nummern auf das alte Repository. Der Zweigname
  daneben macht sie eindeutig; das Werkzeug löst nichts auf.
- Bei einem **lokalen Merge** ist der Autor des Merge-Commits, wer lokal zusammengeführt hat – auch das stimmt.

### 6. Warum: der archivierte Änderungsvorschlag

- Ein Stand **archiviert** einen Vorschlag, wenn er Dateien unter `<openspec>/changes/archive/<datum>-<name>/`
  anlegt; `<openspec>` ist der Ordner über dem Ordner der Spezifikationen. Archivieren und Übernehmen der Deltas
  geschehen in OpenSpec in einem Schritt, also im selben Stand wie die Änderung.
- **Zuordnung über die Deltas:** Jede Kennung, die ein Delta des Vorschlags unter `ADDED`, `MODIFIED` oder `RENAMED`
  führt, bekommt diesen Vorschlag. Ein Block unter `REMOVED` ohne Kennung wird über seinen Titel der Anforderung
  zugeordnet, die im vorigen Stand so hieß. Archiviert ein Stand zwei Vorschläge, bekommt jede Anforderung nur den,
  der sie nennt.
- **Angezeigt:** Name (Ordner ohne Datum), Datum (aus dem Ordnernamen) und der erste Absatz unter `## Why` aus
  `proposal.md` dieses Stands, in der PDF auf 400 Zeichen gekürzt, in der CSV vollständig.
- **Ohne passenden Vorschlag** steht „ohne Änderungsvorschlag“. Das ist kein Fehler – auch eine Umformulierung ohne
  Vorschlag ist erlaubt –, aber es ist sichtbar.

### 7. Freigaben

- Gezählt werden die Baselines mit gültigem Freigabedatensatz, wie für `ABN-0003`: Tag, Datensatz und Dokument
  passen zusammen. Die Datensätze kommen aus dem heute eingestellten Ordner, wie bei `freigabe`.
- Je Baseline liest `staende.lies_stand` den Stand der Baseline. Jede Anforderung, die dort vorkommt, bekommt eine
  Zeile „freigegeben in baseline/1.0 am 10.12.2026 von M. Muster, Revision 1“.
- **Stelle in der Zeitleiste:** Liegt der Commit der Baseline auf der Kette, unmittelbar nach dessen Stand; sonst
  nach Commit-Datum.

### 8. Umgestellte Kennungen

Eine Kennung ändert sich nie (Konventionen, Abschnitt 2). Die einmalige Umstellung auf Kurznamen in 1.5.0 war die
Ausnahme; ohne Hilfe zeigte die Historie jede umgestellte Anforderung als entfallen und neu, und die Geschichte
davor wäre abgeschnitten.

```toml
[historie]
umstellungen = ["openspec/changes/archive/2026-12-15-kennung-kuerzel/umstellung.csv"]
```

- Format wie die `umstellung.csv` von 1.5.0: CSV mit Kopfzeile, Spalten `alt` und `neu` nach Namen (weitere
  übergangen), Kennungen mit `req~` und ohne Revision.
- Im Stand, in dem `alt` entfällt und `neu` erscheint, entsteht ein Eintrag „Kennung umgestellt: req~alt →
  req~NEU“; ändert sich im selben Stand auch der Inhalt, steht der Unterschied dabei. Davor gesammelte Einträge
  laufen unter der neuen Kennung weiter.
- Fehlt eine Datei oder hat sie die Spalten nicht, bricht der Befehl ab (2) und nennt die Datei: Eine still
  übergangene Zuordnung ergäbe eine falsche Historie.
- *Verworfen:* automatisch erkennen, dass eine entfallene und eine neue Anforderung „dieselbe“ sind. Bei der
  Umstellung in 1.5.0 änderten sich im selben Stand auch Texte, und eine unscharfe Erkennung könnte zwei
  verschiedene Anforderungen verbinden. Eine ausdrückliche Liste ist überprüfbar.

### 9. Befehl, Ausgabe, Rückgabewerte

```text
python -m nachweis historie [KENNUNG …] [--bis STAND] [--wurzel PFAD] [--ausgabe ORDNER]
```

- Kennungen als `SAF-0001`, `req~SAF-0001` oder `req~SAF-0001~2`; die Revision wird übergangen. Ohne Kennung alle,
  die in einem Stand vorkamen, auch entfallene.
- **Konsole:** je Anforderung Kopfzeile mit Kennung, Titel und aktueller Revision (oder „entfallen“), darunter die
  Einträge, älteste zuerst, je Eintrag eine Zeile `Datum  Commit  #PR  Art  Autoren (übernommen: …)  Vorschlag`,
  darunter Feldzeilen und Unterschied.
- **Dateien:** `aenderungsprotokoll.pdf` und `aenderungsprotokoll.csv` im Ausgabeordner (`--ausgabe`, sonst
  `[matrix] ausgabe`), immer mit diesen Namen; die erste Seite nennt die Auswahl.
- **Rückgabewerte:** 0 geschrieben; 1 eine genannte Kennung kam in keinem Stand vor (keine Dateien); 2 nicht
  ausführbar – kein Git, kein Commit, flacher Klon, fehlerhafte Umstellungsdatei, `--bis` unbekannt.
- **Entwurf:** wie bei den übrigen Dokumenten (`stand.ermittle`), wenn das Arbeitsverzeichnis nicht committete
  Änderungen hat und `--bis` `HEAD` ist. Nicht committete Änderungen stehen nie im Protokoll.
- Das Arbeitsverzeichnis bleibt unberührt: nur lesende Git-Aufrufe, kein Checkout.

### 10. PDF

- **Erste Seite** wie die übrigen Dokumente (`ABN-0012`): Art „Änderungsprotokoll“, Projekt, Auftraggeber,
  Auftragnehmer, Stand mit Commit und Zweig, Zeitpunkt, Logos; dazu deutlich „Interne Unterlage – nicht für den
  Auftraggeber bestimmt“ und die Auswahl („alle Anforderungen“ oder die Kennungen). Kopfzeile jeder Seite mit
  „intern“.
- **Übersicht:** je Anforderung Kennung, Titel, aktuelle Revision oder „entfallen“, Zahl der Einträge, Datum der
  letzten Änderung. Reihenfolge nach Kennung, wie in den übrigen Dokumenten nach Bereichen gruppiert.
- **Je Anforderung** ein Abschnitt mit ihren Einträgen und Freigaben, **älteste zuerst**: Ein Protokoll liest man
  wie eine Geschichte, von der Entstehung bis heute. Je Eintrag eine Kopfzeile (Datum, Art, Revision, Commit, PR),
  darunter Wer, Warum, geänderte Feldzeilen und der Unterschied. Freigaben als hervorgehobene Zeile.

### 11. CSV

`aenderungsprotokoll.csv`, UTF-8 mit Byte-Order-Mark und Semikolon wie die Matrix; je Eintrag und je Freigabe eine
Zeile, nach Kennung und Zeit geordnet.

| Spalte | Inhalt |
|---|---|
| Kennung | ohne `req~` und Revision |
| Datum | ISO 8601 |
| Art | `neu`, `wieder aufgenommen`, `Revision`, `Text`, `Feldzeile`, `entfallen`, `umgestellt`, `freigegeben` |
| Revision vorher, Revision nachher | leer, wo nicht zutreffend |
| Titel | nach dem Eintrag |
| Wer | Autoren, durch Komma getrennt; bei `freigegeben` der Unterzeichner |
| Übernommen von | Autor des Merge-Commits |
| Commit, PR | 12 Zeichen; Nummer ohne `#` |
| Baseline | nur bei `freigegeben` |
| Änderungsvorschlag | `<datum>-<name>`, mehrere durch Komma |
| Wortlaut vorher, Wortlaut nachher | ganzer Block ohne Markdown |

### 12. Intern, Version

- Das Protokoll ist für das Team. Es enthält Commit-Nummern, Zweig- und Vorschlagsnamen und den Abschnitt Why, der
  für das Team geschrieben ist. Für den Auftraggeber gibt es #19.
- Bestehende Dokumente und `pruefzeugnis.json` bleiben unverändert; neu sind ein Befehl und die freiwillige
  Einstellung `[historie] umstellungen`. Nebenversion: 1.11.0.

## Risks / Trade-offs

- **Umgeschriebene Historie** (Force-Push auf den Hauptzweig): Das Protokoll folgt Git. Branch-Schutz verhindert
  das; `nachweis` prüft es nicht.
- **Projekt in einem Unterordner** eines Repositorys: Pfade gelten wie heute bei den Baselines relativ zur Wurzel
  des Repositorys.
- **Squash-Merge mit geänderter Betreffzeile:** ohne „(#12)“ fehlt die PR-Nummer; der Eintrag stimmt trotzdem.
- **Größe:** Sehr lange Historien kosten einen Aufruf `git show` je Änderung von `nachweis.toml`; das sind erfahrungsgemäß
  wenige.

## Open Questions

Keine. Entschieden am 17.12.2026, jeweils wie empfohlen: umgestellte Kennungen über eine ausdrückliche Liste, Kette ab
`HEAD` mit Zweig auf der ersten Seite, älteste Einträge zuerst, erster Absatz von `## Why`, Mitautoren einschließlich
KI-Assistenten.
