# Proposal

## Why

Das Freigabedokument führt geänderte Anforderungen heute nur mit Kennung, „Rev. 1 → Rev. 2“ und Titel auf (`ABN-0003`,
`ABN-0004`). Die neue Fassung steht im Wortlaut weiter hinten, die alte gar nicht. Warum sich etwas geändert hat, steht
nur im Änderungsvorschlag im Repository, und das sieht der Auftraggeber in Kundenprojekten nicht (#19).

Er unterschreibt eine geänderte Anforderung also, ohne im Dokument zu sehen, was vorher galt und warum es jetzt anders
ist. Bei einer entfallenen Anforderung sieht er nur noch den Titel.

## What Changes

- **Beide Fassungen:** Unter „Geändert“ und „Text geändert, Revision gleich“ steht je Anforderung die Fassung der
  vorigen Baseline vollständig über der neuen. Entferntes ist durchgestrichen, Neues unterstrichen, lesbar auch in
  Graustufen.
- **Entfallene Anforderungen im Wortlaut:** Unter „Entfallen“ steht die letzte freigegebene Fassung, nicht nur der Titel.
- **Feldzeile `Änderungsgrund:`** in der Anforderung, gesetzt im Änderungsvorschlag, der sie ändert. Sie erhöht die
  Revision nicht, wie `Kundenkennung:`, und darf auf die Klärungsliste verweisen (`K-002`). Das Freigabedokument zeigt
  sie bei der geänderten Anforderung.
- **Nur der Grund dieser Änderung zählt:** Ein Grund, der schon in der vorigen Baseline stand, gehört zu einer früheren
  Änderung und erscheint nicht noch einmal.
- **Fehlt der Grund,** steht im Freigabedokument „kein Grund angegeben“, und `python -m nachweis pruefen` nennt die
  Anforderung als Hinweis. Die Prüfung scheitert daran nicht.

Bewusst nicht:

- **Fehlender Grund als Befund.** Bestehende Projekte würden nach dem Update scheitern, bis jeder Grund nachgetragen ist
  (entschieden am 22.12.2026).
- **Grund bei entfallenen Anforderungen.** Die Anforderung ist weg und mit ihr die Feldzeile. Der Grund steht im Delta
  des Änderungsvorschlags unter `REMOVED`; die Historie (#18, 1.11.0) lernt, ihn zuzuordnen. Danach kann das
  Freigabedokument ihn übernehmen.
- **Verweise auf die Klärungsliste prüfen.** Der Grund ist freier Text und darf auch andere Unterlagen nennen, etwa ein
  Besprechungsprotokoll.
- **Änderungsgrund in Prüfzeugnis, Nachweismatrix und `pruefzeugnis.json`.** Diese Dokumente belegen den Stand, nicht den
  Weg dorthin. Die Formatversion des Berichts bleibt gleich.
- **Wer wann was geändert hat.** Das interne Protokoll ist #18.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `abnahmeunterlagen`: Revision 3 von `ABN-0004` (eine geänderte Zeile `Änderungsgrund:` allein ist keine Änderung); neu
  `ABN-0014` (Feldzeile) und `ABN-0020` (ihre Prüfung), `ABN-0015` (Grund im Freigabedokument), `ABN-0016` (beide Fassungen), `ABN-0017` (Markierung),
  `ABN-0018` (Hinweis der Prüfung), `ABN-0019` (Skill und Konventionen).

## Impact

- **Code:** Feldzeile in `kennungen.py` (lesen, leere Zeile melden); `aenderungen.py` behält je Eintrag beide Fassungen
  und die neuen Gründe; neu ein wortweiser Vergleich, den die Historie (1.11.0) mitbenutzt; Darstellung in
  `dokumente.py` und `satz.py` (Markierung im Wortlaut); Hinweis in `pruefung.py`.
- **Vorlagen:** `skill.md.vorlage` (wann und wie ein Grund entsteht), `konventionen.md.vorlage`.
- **Dokumente:** Konventionen (Abschnitt 2 Feldzeile, Abschnitt 3 Revision, Abschnitt 7 Freigabedokument), README,
  CHANGELOG 1.10.0.
- **Verträglichkeit:** Nebenversion. Bestehende Projekte ändern nichts. Ab ihrer nächsten Baseline zeigt das
  Freigabedokument beide Fassungen und, solange niemand Gründe einträgt, „kein Grund angegeben“. Projekte ohne frühere
  Baseline sehen keinen Unterschied.
- **Reihenfolge:** Umgesetzt und archiviert wird nach 1.9.0 (Teilanforderungen, #15), vor der Historie (#18, 1.11.0).
