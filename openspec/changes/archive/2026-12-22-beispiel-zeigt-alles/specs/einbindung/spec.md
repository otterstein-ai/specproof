## MODIFIED Requirements

### Requirement: Beispielprojekt belegt die Anleitung
`req~EIN-0007~7`

Verbindlichkeit: MUST

Das Repository enthält ein abnahmefähiges Beispielprojekt im Format mit Zeile `Verbindlichkeit:`, und ein Integrationstest spielt damit den Ablauf aus dem README in einem frischen Git-Repository durch, einschließlich Mutationslauf und Prüfzeugnis.

Needs: itest

#### Scenario: Inhalt des Beispiels
- **WHEN** die Spezifikation des Beispiels gelesen wird
- **THEN** enthält sie eine Oberanforderung mit genau zwei Teilen, eine Anforderung der Stufe `SHOULD` mit Begründungsdatensatz, eine der Stufe `MAY` ohne Umsetzung, eine mit `Sichtbarkeit: intern` und eine zu einem Bestandteil

#### Scenario: Kennungen mit Kürzel
- **WHEN** die Spezifikation und `nachweis.toml` des Beispiels gelesen werden
- **THEN** enthält `nachweis.toml` die Standardlegende, und jede Anforderung trägt eine Kennung im Format `<KÜRZEL>-<NNNN>` mit einem Kürzel daraus

#### Scenario: Bestandteil
- **WHEN** das Beispiel gelesen wird
- **THEN** enthält es eine Stückliste mit dem Bestandteil und einen Inspektionsdatensatz zur Anforderung des Bestandteils, der Bericht und PDF des Prüfzeugnisses als Anhang nennt, der Bericht des Bestandteils hat die Formatversion 1, und `python -m nachweis sichte` endet für ihn mit 0

#### Scenario: Ablauf bis zur Abnahme
- **WHEN** der Integrationstest das Beispiel mit Tests, `python -m nachweis ci`, Freigabedokument als PDF, Freigabedatensatz und Tag `baseline/1.0` durchspielt
- **THEN** endet `python -m nachweis ci` mit 0, das Abnahmeprotokoll zur Baseline `baseline/1.0` trägt keinen Entwurfsvermerk und nennt eine begründete Abweichung, eine optionale Anforderung und jede andere als erfüllt, und `python -m nachweis sichte` meldet für den Bericht dieses Laufs „Abnahmefähig: ja“

#### Scenario: Mutationslauf
- **WHEN** der Integrationstest im Beispiel mutmut und danach `python -m nachweis mutation` aufruft und den Vermerk committet
- **THEN** endet der Befehl mit 0, und die Matrix des nächsten Laufs von `python -m nachweis ci` nennt bei jeder Anforderung mit Umsetzung im Code einen gültigen Vermerk mit der Zuordnung „gesamte Testsuite“

#### Scenario: Export
- **WHEN** der Integrationstest nach der Abnahme die Dokumente im Ausgabeordner liest
- **THEN** liegen dort Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis als PDF und keine Datei auf `.html`, und das Prüfzeugnis enthält die Aussage jeder Anforderung des Beispiels

#### Scenario: Beispiel bleibt außerhalb der eigenen Nachweiskette
- **WHEN** die Nachweiskette dieses Repositorys geprüft wird
- **THEN** erscheinen die Kennungen des Beispiels darin nicht

## ADDED Requirements

### Requirement: Beispielprojekt zeigt jede Möglichkeit
`req~EIN-0019~1`

Verbindlichkeit: MUST

Das Beispielprojekt zeigt jede Stufe der Verbindlichkeit, jede Nachweisart, jede Feldzeile, jede Methode und jedes Urteil eines manuellen Nachweises, jedes Ergebnis einer Anforderung, jede Art und jeden Status einer Klärung, jede Einstellung und jeden Befehl, die das Werkzeug kennt.

Needs: utest

#### Scenario: Neue Möglichkeit fehlt im Beispiel
- **WHEN** das Werkzeug eine Möglichkeit aus dieser Aufzählung kennt, die im Beispiel nicht vorkommt
- **THEN** schlägt ein Test fehl und nennt sie

#### Scenario: Anforderungen
- **WHEN** die Spezifikation des Beispiels gelesen wird
- **THEN** kommt darin jede Stufe und jede Nachweisart mindestens einmal vor, ebenso jede Feldzeile, die schon vor der ersten Baseline etwas bewirkt

#### Scenario: Manuelle Nachweise und Klärungen
- **WHEN** die Nachweisdatensätze und die Klärungsliste des Beispiels gelesen werden
- **THEN** kommt darin jede Methode, jedes Urteil, jede Art und jeder Status mindestens einmal vor, und das Urteil „nicht bestanden“ gehört zu einem Datensatz, den ein jüngerer mit „bestanden“ ablöst

#### Scenario: Einstellungen
- **WHEN** `nachweis.toml` des Beispiels gelesen wird
- **THEN** enthält sie jede Einstellung der mitgelieferten Vorlagen, und über jeder mit leerem Wert steht ein Kommentar, wofür sie ist

#### Scenario: Befehle
- **WHEN** die Anleitung des Beispiels gelesen wird
- **THEN** nennt sie jeden Befehl der Kommandozeile mit seinem Zweck

#### Scenario: Nicht im abnahmefähigen Stand darstellbar
- **WHEN** eine Möglichkeit den Stand des Beispiels offen ließe oder erst ab der zweiten Baseline wirkt, etwa das Ergebnis „nicht erfüllt“
- **THEN** steht sie in der Anleitung des Beispiels unter „Ausprobieren“
