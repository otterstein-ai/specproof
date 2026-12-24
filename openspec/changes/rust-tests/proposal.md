# Proposal

## Why

In Rust stehen Unit-Tests fast immer in einem Modul neben dem Code (`mod tests`). cargo-nextest schreibt sie als
`tests::alarm_ueber_28_grad` ins JUnit-XML. Einen solchen Test kann heute kein Verweis treffen (#49):

- `alarm_ueber_28_grad` findet kein Ergebnis, weil der Name mit dem Modul beginnt.
- `tests::alarm_ueber_28_grad` liest OpenFastTrace nicht, weil in einer Kennung kein `::` stehen darf.
- Heißen Tests in zwei Dateien gleich, ist der Verweis „mehrdeutig“. Die übliche Abhilfe, die Gruppe mitzunennen, scheitert
  ebenfalls am `::`.

Beim Nachstellen mit cargo-nextest 0.9.154 und rstest 0.26 kam ein ernsterer Fall dazu: **Ein Verweis mit `::` fällt ohne
Meldung weg, sobald die Anforderung noch einen zweiten Beleg hat.** Ist der erste Test durchgefallen und der zweite bestanden,
steht die Anforderung in 1.16.0 als „erfüllt“ in der Matrix. In Rust liegt diese Schreibweise nahe, denn so heißt der Test
überall sonst.

## What Changes

- **Tests in Modulen zählen:** Ein Verweis nennt die Funktion allein (`alarm_ueber_28_grad`) oder so viel vom Weg davor, wie
  nötig ist, mit Punkten statt `::` (`start.gleicher_name`). Passen mehrere Tests, bleibt es bei „mehrdeutig“; die Matrix nennt
  die Gruppen so, wie man sie in den Verweis schreibt.
- **Verweis mit `::` ist ein Befund:** `python -m nachweis pruefen` nennt Datei und Zeile und die Schreibweise mit Punkten.
- **Parametrisierte Tests mit `rstest`:** `grenze::case_1` und `grenze::case_2_kalt` zählen gemeinsam als `grenze`, das
  schlechteste Ergebnis gilt. Fehlt dazwischen eine Nummer, gilt der Test als übersprungen: cargo-nextest lässt ausgelassene
  Tests im Bericht einfach weg.
- **Datum vom einzelnen Test:** Steht es am Testfall, zählt es vor dem des ganzen Laufs. Ohne eigene Angabe gilt wie bisher das
  der Suite darüber.

Für pytest, GoogleTest und die Mutationswerkzeuge ändert sich an der Zuordnung nichts.

Bewusst nicht:

- **Varianten nur aus `#[values]` zusammenfassen.** Sie heißen etwa `grad_1_27`, und genauso kann eine gewöhnliche Funktion
  heißen (`alarm_ueber_28_grad`). Falsch zugeordnet wäre schlimmer als nicht zugeordnet: Der Verweis hat „kein Ergebnis“. Abhilfe
  ist mindestens ein `#[case]`; dann gehören die Werte dazu.
- **Eine ausgelassene letzte Variante erkennen.** Der Bericht enthält keinen Hinweis darauf. Die Konventionen nennen die Grenze.
- **Wiederholte Tests anders werten.** Besteht ein Test erst im zweiten Anlauf, meldet cargo-nextest ihn als bestanden. Das
  gilt dann auch hier.
- **Andere Schreibfehler in Verweisen melden**, etwa Leerzeichen im Namen. OpenFastTrace übergeht auch sie still. Das betrifft
  jede Sprache und braucht eine eigene Lösung ohne Fehlalarme bei Beispielen in Kommentaren.
- **`cargo test` ohne cargo-nextest.** Die stabile Fassung schreibt kein JUnit-XML.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `nachweismatrix`: neu `MAT-0016` (Tests in Modulen), `MAT-0017` (Varianten von rstest) und `MAT-0018` (Datum eines
  Testergebnisses, bisher nirgends festgelegt); Revision 2 von `MAT-0008` (eine Gruppe mit `::` ist keine Variante von
  GoogleTest). `MAT-0007` gilt unverändert weiter: Was Gruppe und Name sind, sagt für Rust `MAT-0016`.
- `nachweiskette`: neu `KET-0015` (Verweis mit `::` ist ein Befund).

## Impact

- **Code:** `junit.py` (Weg aus Gruppe, Modulen und Name; Varianten; Datum), `pruefung.py` (Befund). `mutation.py` bleibt, wie
  es ist. Keine neue Abhängigkeit.
- **Vorlagen:** Konventionen, Abschnitt „Testnamen und Zuordnung“, mit Rust-Beispiel und der Einstellung für cargo-nextest; ein
  Satz im Skill.
- **Beispielprojekt:** ein Versuch unter „Ausprobieren“ mit einer kleinen Rust-Testdatei und ihrem fertigen Bericht. Rust muss
  dafür nicht installiert sein.
- **Verträglichkeit:** Wer in Rust schon einen Verweis mit `::` geschrieben hat, bekommt einen Befund, wo die Prüfung bisher
  schwieg. Verweise auf Tests ohne Modul gelten weiter. Hat ein solcher Test Namensvettern in Modulen, wird sein Verweis
  „mehrdeutig“, bis er den Weg nennt.
- **Version:** 1.17.0.
