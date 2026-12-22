"""Gliederung der Anforderungen eines Dokuments: Teilanforderungen unter ihrer Oberanforderung (ab 1.9.0).

Reihenfolge, Einrückung und Gliederungsnummer entstehen nur hier. Die Nummer ist Anzeige: Sie verschiebt sich,
sobald ein Teil dazukommt; wer auf eine Anforderung verweist, nennt ihre Kennung.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Generic, Iterable, TypeVar

from .kennungen import Anforderung, ohne_revision

T = TypeVar("T")


@dataclass(frozen=True)
class Platz(Generic[T]):
    """Ein Eintrag an seiner Stelle im Dokument."""

    eintrag: T
    nummer: str = ""  # „3.1“; leer in einem Dokument ohne Teilanforderungen
    ebene: int = 0  # 0 ohne Oberanforderung, 1 für deren Teile, …
    teile: tuple[T, ...] = ()  # die unmittelbaren Teile


# [impl->req~TEI-0007~1]
# [impl->req~MAT-0006~8]
def gliedere(
    eintraege: Iterable[T],
    kennung: Callable[[T], str],
    teil_von: Callable[[T], str | None],
    gruppe: Callable[[T], str] = lambda _: "",
) -> list[tuple[str, list[Platz[T]]]]:
    """[(Gruppe, Plätze)]: Teile stehen unmittelbar unter ihrer Oberanforderung und in deren Gruppe, sonst bleibt die
    Reihenfolge. ``kennung`` liefert die Kennung ohne Revision, ``teil_von`` die der Oberanforderung mit Revision.

    Jeder Eintrag steht genau einmal darin, auch bei Fehlern, die die Prüfung meldet: Ein Teil ohne auffindbare
    Oberanforderung steht für sich, ein Kreis beginnt bei seinem ersten Eintrag."""
    alle = list(eintraege)
    stelle: dict[str, int] = {}
    for i, e in enumerate(alle):
        stelle.setdefault(kennung(e), i)
    teile: dict[int, list[int]] = {}
    wurzeln: list[int] = []
    for i, e in enumerate(alle):
        ober = teil_von(e)
        ziel = stelle.get(ohne_revision(ober)) if ober else None
        if ziel is None or ziel == i:
            wurzeln.append(i)
        else:
            teile.setdefault(ziel, []).append(i)

    gruppen: dict[str, list[Platz[T]]] = {}
    zaehler: dict[str, int] = {}
    gesetzt: set[int] = set()

    def setze(i: int, name: str, nummer: str, ebene: int) -> None:
        gesetzt.add(i)
        eigene = [t for t in teile.get(i, []) if t not in gesetzt]
        platz = Platz(alle[i], nummer if teile else "", ebene, tuple(alle[t] for t in eigene))
        gruppen.setdefault(name, []).append(platz)
        for n, t in enumerate(eigene, start=1):
            setze(t, name, f"{nummer}.{n}", ebene + 1)

    def beginne(i: int) -> None:
        name = gruppe(alle[i])
        zaehler[name] = zaehler.get(name, 0) + 1
        setze(i, name, str(zaehler[name]), 0)

    for i in wurzeln:
        beginne(i)
    for i in range(len(alle)):
        if i not in gesetzt:
            beginne(i)
    return list(gruppen.items())


def anforderungen(
    liste: Iterable[Anforderung], gruppe: Callable[[Anforderung], str] = lambda _: ""
) -> list[tuple[str, list[Platz[Anforderung]]]]:
    """``gliedere`` für Anforderungen; Blöcke ohne genau eine Kennung meldet die Prüfung, hier fehlen sie."""
    eindeutige = [a for a in liste if len(a.kennungen) == 1]
    return gliedere(eindeutige, lambda a: ohne_revision(a.kennungen[0]), lambda a: a.teil_von, gruppe)


def teile_je_oberanforderung(liste: Iterable[Anforderung]) -> dict[str, list[str]]:
    """Kennung der Oberanforderung → Kennungen ihrer unmittelbaren Teile, alle ohne Revision, in Lesereihenfolge."""
    ergebnis: dict[str, list[str]] = {}
    for a in liste:
        if len(a.kennungen) == 1 and a.teil_von:
            ergebnis.setdefault(ohne_revision(a.teil_von), []).append(ohne_revision(a.kennungen[0]))
    return ergebnis
