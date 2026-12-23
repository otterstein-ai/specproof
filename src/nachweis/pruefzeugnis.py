"""Das Prüfzeugnis als maschinenlesbarer Bericht: ``pruefzeugnis.json``.

Er entsteht in ``generator.abnahme`` aus derselben Matrix und derselben Liste der Vorbehalte wie das
Abnahmeprotokoll. Format und Prüfsumme beschreiben die Konventionen, Abschnitt 8.

Die Prüfsumme ist SHA-256 über den Bericht ohne das Feld ``pruefsumme``, in kanonischer Form (Schlüssel sortiert,
ohne Leerraum, UTF-8). Ein anders eingerückter oder anders sortierter Bericht behält sie, jeder geänderte Wert
ändert sie. Sie erkennt Änderungen von Hand, beweist aber keine Herkunft: Wer den Bericht ändert, kann sie neu
rechnen.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from . import kennungen, kundendokument, matrix
from .dokumente import Projekt, ohne_markdown
from .stand import baseline_in_worten

# 1: bis 1.4.0; 2: ab 1.5.0, dazu Tags, Bereich, Wortlaut und Vermerk Auszug; 3: ab 1.6.0, Kundendokument;
# 4: ab 1.9.0, Oberanforderung
FORMAT = 4
BEKANNTE_FORMATE = (1, 2, 3, 4)
DATEI = "pruefzeugnis.json"
VERFAHREN = "sha256:"

# Schlüssel der Zusammenfassung → Ergebnis der Matrix, in der Reihenfolge der Matrix
ZUSAMMENFASSUNG = {
    "erfuellt": matrix.ERFUELLT,
    "nicht_erfuellt": matrix.NICHT_ERFUELLT,
    "nicht_geprueft": matrix.NICHT_GEPRUEFT,
    "begruendet": matrix.BEGRUENDET,
    "optional": matrix.OPTIONAL,
}

# Jedes Feld ist Pflicht. Namen wie in den Konventionen: verschachtelt mit Punkt, Listen mit [].
FELDER_1 = (
    "format",
    "erzeugt_mit",
    "projekt.name",
    "projekt.auftraggeber",
    "projekt.auftragnehmer",
    "stand.baseline",
    "stand.commit",
    "stand.zeitpunkt",
    "stand.entwurf",
    "stand.vorbehalte",
    "zusammenfassung.anzahl",
    *(f"zusammenfassung.{k}" for k in ZUSAMMENFASSUNG),
    "anforderungen",
    "anforderungen[].kennung",
    "anforderungen[].revision",
    "anforderungen[].titel",
    "anforderungen[].stufe",
    "anforderungen[].intern",
    "anforderungen[].ergebnis",
    "anforderungen[].belege",
    *(f"anforderungen[].belege[].{k}" for k in ("art", "name", "ergebnis", "version", "datum", "pruefer", "begruendung")),
    "hinweise",
    "pruefsumme",
)
# Format 2 hat dieselben Felder und dazu die Tags des geprüften Commits, den Vermerk, ob der Bericht ein Auszug
# ohne interne Anforderungen ist, und je Anforderung den Bereich aus der Legende der Bereichskürzel und den Wortlaut:
# Aussage, verlangte Nachweisarten und Szenarien.
def _danach(felder: tuple[str, ...], nach: str, *neu: str) -> tuple[str, ...]:
    i = felder.index(nach) + 1
    return (*felder[:i], *neu, *felder[i:])


WORTLAUT = (
    "anforderungen[].aussage",
    "anforderungen[].nachweisarten",
    "anforderungen[].szenarien",
    "anforderungen[].szenarien[].name",
    "anforderungen[].szenarien[].schritte",
    "anforderungen[].szenarien[].schritte[].wort",
    "anforderungen[].szenarien[].schritte[].text",
)
FELDER = _danach(
    _danach(
        _danach(_danach(FELDER_1, "stand.commit", "stand.tags"), "stand.vorbehalte", "auszug"),
        "anforderungen[].titel", "anforderungen[].bereich",
    ),
    "anforderungen[].intern", *WORTLAUT,
)
FELDER_2 = FELDER
# Format 3 hat dieselben Felder und dazu je Anforderung die Kundenkennungen und das Kundendokument: null ohne
# Abschnitt [kundendokument], sonst ein Objekt; seine Felder prüft _mangel nur, wenn es ein Objekt ist.
FELDER_3 = (
    *_danach(FELDER_2, "anforderungen[].bereich", "anforderungen[].kundenkennungen")[:-2],
    "kundendokument",
    *FELDER_2[-2:],
)
KUNDENDOKUMENT = (
    "kundendokument.name",
    "kundendokument.kennungen",
    *(f"kundendokument.kennungen[].{k}" for k in ("kennung", "titel", "entfaellt", "anforderungen", "ergebnis")),
)
# Format 4 hat dieselben Felder und dazu je Teilanforderung ihre Oberanforderung mit Revision, sonst null.
TEIL_VON = "anforderungen[].teil_von"
FELDER_4 = _danach(FELDER_3, "anforderungen[].kundenkennungen", TEIL_VON)
FELDER = FELDER_4
FELDER_JE_FORMAT = {1: FELDER_1, 2: FELDER_2, 3: FELDER_3, 4: FELDER_4}
LISTEN = {
    "stand.tags", "stand.vorbehalte", "anforderungen", "anforderungen[].belege", "anforderungen[].nachweisarten",
    "anforderungen[].szenarien", "anforderungen[].szenarien[].schritte", "anforderungen[].kundenkennungen", "hinweise",
    "kundendokument.kennungen", "kundendokument.kennungen[].anforderungen",
}
AUSZUG = "Auszug ohne interne Anforderungen"


class PruefzeugnisFehler(ValueError):
    """Die Datei ist kein Bericht in einer bekannten Formatversion."""


def _beleg(b: matrix.Beleg) -> dict:
    return {
        "art": b.art,
        "name": b.bezeichnung,
        "ergebnis": b.ergebnis,
        "version": b.version,
        "datum": b.datum,
        "pruefer": b.pruefer,
        "begruendung": b.begruendung,
    }


def _wortlaut(a: kennungen.Anforderung | None) -> dict:
    """Aussage, Nachweisarten und Szenarien ohne Markdown, wie im Freigabedokument."""
    if a is None:
        return {"aussage": "", "nachweisarten": [], "szenarien": []}
    t = a.teile
    return {
        "aussage": ohne_markdown(t.aussage),
        "nachweisarten": list(t.needs),
        "szenarien": [
            {"name": ohne_markdown(s.titel), "schritte": [{"wort": w, "text": ohne_markdown(x)} for w, x in s.schritte]}
            for s in t.szenarien
        ],
    }


# [impl->req~KUN-0006~1]
def _kundendokument(ab: kundendokument.Abdeckung | None) -> dict | None:
    """Die Zuordnung je Kennung der Liste. Interne Anforderungen tragen keine Kundenkennung (KUN-0001), daher ist
    sie im Auszug dieselbe."""
    if ab is None:
        return None
    return {
        "name": ab.name,
        "kennungen": [
            {
                "kennung": z.eintrag.kennung,
                "titel": z.eintrag.titel,
                "entfaellt": z.eintrag.entfaellt,
                "anforderungen": list(z.anforderungen),
                "ergebnis": z.ergebnis,
            }
            for z in ab.zeilen
        ],
    }


# [impl->req~PRZ-0001~5]
# [impl->req~PRZ-0002~1]
# [impl->req~PRZ-0010~1]
# [impl->req~PRZ-0011~1]
# [impl->req~KUN-0005~1]
def bericht(
    m: matrix.Matrix,
    projekt: Projekt,
    vorbehalte: list[str],
    version: str,
    anforderungen: list[kennungen.Anforderung] | None = None,
    interne: bool = True,
) -> dict:
    """Der Bericht mit Prüfsumme. ``vorbehalte`` sind die Gründe aus ``generator.vorbehalte`` – derselbe Wortlaut
    wie im Abnahmeprotokoll; der Stand ist ein Entwurf, sobald es einen gibt. ``anforderungen`` liefert den
    Wortlaut. Mit ``interne=False`` ist der Bericht ein Auszug: Anforderungen mit ``Sichtbarkeit: intern`` fehlen,
    auch in der Zählung, und nichts verrät, wie viele es sind. Ob der Stand abnahmefähig ist, ändert das nicht."""
    texte = {kennungen.ohne_revision(a.kennungen[0]): a for a in anforderungen or [] if len(a.kennungen) == 1}
    zeilen = [z for z in m.zeilen if interne or not z.intern]
    anzahl = {e: sum(1 for z in zeilen if z.ergebnis == e) for e in matrix.ERGEBNISSE}
    # Eine interne Oberanforderung mit nicht internem Teil ist ein Befund der Prüfung; der Auszug nennt sie nicht.
    verborgen = {z.kennung for z in m.zeilen} - {z.kennung for z in zeilen}
    inhalt = {
        "format": FORMAT,
        "erzeugt_mit": f"nachweis {version}",
        "projekt": {"name": projekt.name, "auftraggeber": projekt.auftraggeber, "auftragnehmer": projekt.auftragnehmer},
        "stand": {
            "baseline": m.stand.baseline,
            "commit": m.stand.commit,
            "tags": list(m.stand.tags),
            "zeitpunkt": m.stand.zeitpunkt,
            "entwurf": bool(vorbehalte),
            "vorbehalte": list(vorbehalte),
        },
        "auszug": not interne,
        "zusammenfassung": {"anzahl": len(zeilen), **{k: anzahl[e] for k, e in ZUSAMMENFASSUNG.items()}},
        "anforderungen": [
            {
                "kennung": z.kennung,
                "revision": int(z.revision),
                "titel": z.titel,
                "bereich": z.bereich,
                "kundenkennungen": list(z.kundenkennungen),
                "teil_von": z.teil_von if z.teil_von and kennungen.ohne_revision(z.teil_von) not in verborgen else None,
                "stufe": z.stufe,
                "intern": z.intern,
                **_wortlaut(texte.get(z.kennung)),
                "ergebnis": z.ergebnis,
                "belege": [_beleg(b) for b in z.belege],
            }
            for z in sorted(zeilen, key=lambda z: z.kennung)
        ],
        "hinweise": list(m.hinweise),
        "kundendokument": _kundendokument(m.kundendokument),
    }
    return {**inhalt, "pruefsumme": pruefsumme(inhalt)}


# [impl->req~PRZ-0003~1]
def pruefsumme(daten: dict) -> str:
    """SHA-256 über den Inhalt ohne ``pruefsumme`` in kanonischer Form – nicht über die Datei."""
    inhalt = {k: v for k, v in daten.items() if k != "pruefsumme"}
    kanonisch = json.dumps(inhalt, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return VERFAHREN + hashlib.sha256(kanonisch.encode("utf-8")).hexdigest()


def schreibe(daten: dict, datei: Path) -> Path:
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_text(json.dumps(daten, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n")
    return datei


def _mangel(daten: dict, felder: tuple[str, ...]) -> str | None:
    """Erstes Pflichtfeld, das fehlt oder keine Liste ist, wo eine verlangt ist, als Satz; sonst None."""
    for pfad in felder:
        knoten: list = [daten]
        for teil in pfad.split("."):
            liste = teil.endswith("[]")
            name = teil.removesuffix("[]")
            naechste: list = []
            for k in knoten:
                if not isinstance(k, dict) or name not in k:
                    return f"Pflichtfeld „{pfad}“ fehlt"
                naechste += k[name] if liste else [k[name]]
            knoten = naechste
        if pfad in LISTEN and not all(isinstance(k, list) for k in knoten):
            return f"Feld „{pfad}“ ist keine Liste"
    if TEIL_VON in felder and not all(isinstance(a["teil_von"], str | None) for a in daten["anforderungen"]):
        return f"Feld „{TEIL_VON}“ ist weder null noch ein Text"
    if "kundendokument" in felder and daten["kundendokument"] is not None:
        if not isinstance(daten["kundendokument"], dict):
            return "Feld „kundendokument“ ist weder null noch ein Objekt"
        return _mangel(daten, KUNDENDOKUMENT)
    return None


# [impl->req~PRZ-0004~5]
def lies(datei: Path) -> dict:
    """Liest einen Bericht der Formatversion 1 bis 4 und prüft die Pflichtfelder seiner Version;
    ``PruefzeugnisFehler`` mit Datei und Grund, wenn es keiner in bekannter Formatversion ist."""
    try:
        text = datei.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise PruefzeugnisFehler(f"{datei}: Datei nicht gefunden") from None
    except (OSError, UnicodeDecodeError) as fehler:
        raise PruefzeugnisFehler(f"{datei}: nicht lesbar ({fehler})") from None
    try:
        daten = json.loads(text)
    except json.JSONDecodeError as fehler:
        raise PruefzeugnisFehler(f"{datei}: kein JSON ({fehler})") from None
    if not isinstance(daten, dict):
        raise PruefzeugnisFehler(f"{datei}: kein Prüfzeugnis – erwartet ist ein JSON-Objekt")
    version = daten.get("format")
    if isinstance(version, int) and not isinstance(version, bool) and version > FORMAT:
        raise PruefzeugnisFehler(
            f"{datei}: Formatversion {version} ist neuer als die bekannte Formatversion {FORMAT} – "
            "eine neuere Version von nachweis verwenden"
        )
    if isinstance(version, bool) or version not in BEKANNTE_FORMATE:
        formate = " oder ".join(str(f) for f in BEKANNTE_FORMATE)
        raise PruefzeugnisFehler(f"{datei}: kein Prüfzeugnis im Format {formate} – „format“ ist {version!r}")
    mangel = _mangel(daten, FELDER_JE_FORMAT[version])
    if mangel:
        raise PruefzeugnisFehler(f"{datei}: kein vollständiges Prüfzeugnis – {mangel}")
    return daten


KEIN_TAG = "kein Tag"
TAG_NICHT_IM_BERICHT = "Tag nicht im Bericht, Formatversion 1"


def tag_text(daten: dict) -> str:
    """Die Tags des geprüften Commits als Text: „v1.0.0“, „kein Tag“ oder bei Formatversion 1 der Hinweis,
    dass der Bericht keine Tags enthält."""
    if "tags" not in daten["stand"]:
        return TAG_NICHT_IM_BERICHT
    return ", ".join(daten["stand"]["tags"]) or KEIN_TAG


@dataclass(frozen=True)
class Sichtung:
    zeilen: list[str]
    passt: bool


def _methode(art: str) -> str:
    return matrix.METHODEN.get(art, art)


# [impl->req~PRZ-0004~5]
# [impl->req~PRZ-0003~1]
# [impl->req~PRZ-0011~1]
# [impl->req~KUN-0004~1]
def sichte(daten: dict) -> Sichtung:
    """Die Angaben eines gelesenen Berichts in fester Reihenfolge. Passt die Prüfsumme nicht, folgen sie trotzdem,
    damit beschrieben werden kann, was vorliegt."""
    angegeben, berechnet = str(daten["pruefsumme"]), pruefsumme(daten)
    passt = angegeben == berechnet
    projekt, s, summe = daten["projekt"], daten["stand"], daten["zusammenfassung"]

    kopf = [f"Prüfzeugnis {projekt['name']}" if projekt["name"] else "Prüfzeugnis"]
    zeilen = [" · ".join([*kopf, f"erzeugt mit {daten['erzeugt_mit']}", f"Format {daten['format']}"])]
    if daten.get("auszug"):
        zeilen.append(AUSZUG)
    if passt:
        zeilen.append(f"Prüfsumme: passt ({angegeben})")
    else:
        zeilen.append(f"Prüfsumme: passt NICHT – im Bericht {angegeben}, berechnet {berechnet}")
    zeilen.append(f"Stand: {baseline_in_worten(s['baseline'])} · Commit {s['commit']} ({tag_text(daten)}) · {s['zeitpunkt']}")
    if s["entwurf"] or s["vorbehalte"]:
        zeilen.append("Abnahmefähig: nein")
        zeilen += [f"  - {v}" for v in s["vorbehalte"]]
    else:
        zeilen.append("Abnahmefähig: ja")
    zeilen.append(
        "Ergebnis: " + ", ".join(f"{summe[k]} {e}" for k, e in ZUSAMMENFASSUNG.items()) + f" (von {summe['anzahl']})"
    )

    offen = [a for a in daten["anforderungen"] if a["ergebnis"] not in matrix.ABGESCHLOSSEN]
    kunde = daten.get("kundendokument") or {"kennungen": []}  # Format 1 und 2: kein Kundendokument
    nicht_aufgegriffen = [k for k in kunde["kennungen"] if k["ergebnis"] == kundendokument.NICHT_AUFGEGRIFFEN]
    zeilen.append("Offen: keine" if not offen and not nicht_aufgegriffen else "Offen:")
    zeilen += [
        f"  {a['kennung']}~{a['revision']}  {a['titel']}: {a['ergebnis']}" + (" (intern)" if a["intern"] else "")
        + (f" (Teil von {kennungen.kurzname(a['teil_von'])})" if a.get("teil_von") else "")
        for a in offen
    ]
    zeilen += [
        f"  {k['kennung']}  {k['titel'] or '(ohne Titel)'}: {k['ergebnis']} (Kundendokument {kunde['name']})"
        for k in nicht_aufgegriffen
    ]

    abweichungen = [
        (a, b)
        for a in daten["anforderungen"]
        if a["ergebnis"] == matrix.BEGRUENDET
        for b in a["belege"]
        if b["ergebnis"] == matrix.B_UNUMSETZBAR
    ]
    zeilen.append("Begründete Abweichungen: keine" if not abweichungen else "Begründete Abweichungen:")
    zeilen += [
        f"  {a['kennung']}~{a['revision']}  {b['begruendung']} ({_methode(b['art'])}, {b['pruefer']}, {b['datum']})"
        for a, b in abweichungen
    ]

    zeilen.append("Hinweise: keine" if not daten["hinweise"] else "Hinweise:")
    zeilen += [f"  - {h}" for h in daten["hinweise"]]
    return Sichtung(zeilen, passt)
