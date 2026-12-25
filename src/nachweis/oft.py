"""Lädt OpenFastTrace in einer festen Version, prüft die Prüfsumme und führt es aus.

Die Version und die SHA-256-Prüfsummen stehen hier im Code, nicht in einer Datei
aus derselben Quelle wie das Archiv. Ein manipuliertes oder beschädigtes Archiv
wird verworfen, bevor es entpackt wird.

Mit der Umgebungsvariable ``NACHWEIS_OFT`` lässt sich ein bereits vorhandenes
OpenFastTrace-Programm verwenden (z. B. ohne Netz).
"""

from __future__ import annotations

import hashlib
import io
import os
import platform
import shutil
import stat
import subprocess
import tarfile
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

VERSION = "4.12.1"
BASIS_URL = f"https://github.com/itsallcode/openfasttrace/releases/download/{VERSION}/"


@dataclass(frozen=True)
class Paket:
    datei: str
    sha256: str


PAKETE: dict[tuple[str, str], Paket] = {
    ("windows", "x64"): Paket(
        "openfasttrace-windows-x64.zip", "512e8e7cb59e191bb01fb63f35d18795b58bb32e7d5376543bddb540448b3462"
    ),
    ("linux", "x64"): Paket(
        "openfasttrace-linux-x64.tar.gz", "8272a0c7db0fbb90a6239b1b514a566e428848a54c12bd46a4c257229124b6f9"
    ),
    ("macos", "arm64"): Paket(
        "openfasttrace-macos-arm64.tar.gz", "41fe30a45d0c3cd9507f58aa4564a7d7d9bd8f30679a9875b5ffadc3bc91a326"
    ),
}


class OftFehler(RuntimeError):
    """OpenFastTrace konnte nicht bereitgestellt oder ausgeführt werden."""


class PruefsummenFehler(OftFehler):
    """Das geladene Archiv hat nicht die festgelegte Prüfsumme."""


def plattform(system: str | None = None, maschine: str | None = None) -> tuple[str, str]:
    system = (system or platform.system()).lower()
    maschine = (maschine or platform.machine()).lower()
    system = {"darwin": "macos"}.get(system, system)
    maschine = {"amd64": "x64", "x86_64": "x64", "aarch64": "arm64"}.get(maschine, maschine)
    return system, maschine


def paket_fuer(system: str, maschine: str) -> Paket:
    try:
        return PAKETE[(system, maschine)]
    except KeyError:
        raise OftFehler(
            f"Für {system}/{maschine} gibt es kein OpenFastTrace-Paket. "
            "Abhilfe: NACHWEIS_OFT auf ein vorhandenes OpenFastTrace-Programm setzen."
        ) from None


def _lade_url(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as antwort:
        return antwort.read()


# [impl->req~KET-0004~1]
def pruefe_archiv(daten: bytes, paket: Paket) -> None:
    ist = hashlib.sha256(daten).hexdigest()
    if ist != paket.sha256:
        raise PruefsummenFehler(f"{paket.datei}: Prüfsumme {ist} statt {paket.sha256} – Archiv verworfen")


def _entpacke_programm(daten: bytes, paket: Paket, ziel: Path) -> None:
    if paket.datei.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(daten)) as archiv:
            inhalt = archiv.read("oft")
    else:
        with tarfile.open(fileobj=io.BytesIO(daten), mode="r:gz") as archiv:
            mitglied = archiv.extractfile("oft")
            if mitglied is None:
                raise OftFehler(f"{paket.datei} enthält kein Programm „oft“")
            inhalt = mitglied.read()
    ziel.parent.mkdir(parents=True, exist_ok=True)
    zwischen = ziel.with_suffix(ziel.suffix + ".tmp")
    zwischen.write_bytes(inhalt)
    zwischen.chmod(zwischen.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    zwischen.replace(ziel)


def hole(
    zwischenspeicher: Path,
    lade: Callable[[str], bytes] = _lade_url,
    system: str | None = None,
    maschine: str | None = None,
) -> Path:
    """Gibt den Pfad zum OpenFastTrace-Programm zurück und lädt es bei Bedarf."""
    vorgabe = os.environ.get("NACHWEIS_OFT")
    if vorgabe:
        pfad = Path(vorgabe)
        if not pfad.is_file():
            raise OftFehler(f"NACHWEIS_OFT zeigt auf {pfad}, dort liegt kein Programm")
        return pfad

    system, maschine = plattform(system, maschine)
    paket = paket_fuer(system, maschine)
    name = "oft.exe" if system == "windows" else "oft"
    ziel = zwischenspeicher / f"openfasttrace-{VERSION}-{system}-{maschine}" / name
    if ziel.is_file():
        return ziel
    daten = lade(BASIS_URL + paket.datei)
    pruefe_archiv(daten, paket)
    _entpacke_programm(daten, paket, ziel)
    return ziel


def fuehre_aus(programm: Path, argumente: list[str], arbeitsordner: Path) -> subprocess.CompletedProcess[str]:
    if shutil.which(str(programm)) is None and not programm.is_file():
        raise OftFehler(f"OpenFastTrace nicht gefunden: {programm}")
    return subprocess.run(
        [str(programm), *argumente],
        cwd=arbeitsordner,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


@dataclass(frozen=True)
class Element:
    kennung: str  # typ~name~revision
    quelldatei: str
    abgedeckt: bool
    fehlende_arten: tuple[str, ...]
    needs: tuple[str, ...] = ()
    abdeckungen: tuple["Abdeckung", ...] = ()
    quellzeile: int = 0  # Zeile des Verweises in der Quelldatei (ab 1), 0 wenn unbekannt
    ziele: tuple[str, ...] = ()  # Kennungen, auf die das Element verweist, ob es sie gibt oder nicht


@dataclass(frozen=True)
class Abdeckung:
    """Ein Element, das eine Anforderung abdeckt (z. B. ein Test)."""

    art: str  # doctype, z. B. utest
    name: str  # bei Tests in langer Form: der Testname
    revision: str
    passende_revision: bool  # False: verweist auf eine andere Revision der Anforderung (veraltet)
    abgedeckt: bool = True  # False: das abdeckende Element ist selbst nicht vollständig belegt (Teilanforderung)

    @property
    def kennung(self) -> str:
        """``art~name~revision``, wie bei ``Element``."""
        return f"{self.art}~{self.name}~{self.revision}"


def _zahl(text: str) -> int:
    try:
        return int(text.strip())
    except ValueError:
        return 0


def lies_aspec(xml_text: str) -> list[Element]:
    """Liest den aspec-Bericht von OpenFastTrace (``trace -o aspec``)."""
    try:
        wurzel = ET.fromstring(xml_text)
    except ET.ParseError as fehler:
        raise OftFehler(f"aspec-Bericht nicht lesbar: {fehler}") from None
    elemente: list[Element] = []
    for gruppe in wurzel.iter("specobjects"):
        typ = gruppe.get("doctype", "")
        for objekt in gruppe.findall("specobject"):
            name = objekt.findtext("id", default="")
            revision = objekt.findtext("version", default="0")
            status = objekt.findtext("coverage/deepCoverageStatus", default="COVERED")
            fehlend = tuple(t.text or "" for t in objekt.findall("coverage/uncoveredTypes/uncoveredType"))
            needs = tuple(t.text or "" for t in objekt.findall("coverage/needscoverage/needsobj"))
            abdeckungen = tuple(
                Abdeckung(
                    art=c.findtext("doctype", default=""),
                    name=c.findtext("id", default=""),
                    revision=c.findtext("version", default="0"),
                    passende_revision=c.findtext("coveringStatus", default="") != "COVERING_WRONG_VERSION",
                    abgedeckt=c.findtext("deepCoverageStatus", default="COVERED") == "COVERED",
                )
                for c in objekt.findall("coverage/coveringSpecObjects/coveringSpecObject")
            )
            elemente.append(
                Element(
                    kennung=f"{typ}~{name}~{revision}",
                    quelldatei=(objekt.findtext("sourcefile", default="")).replace("\\", "/"),
                    abgedeckt=status == "COVERED",
                    fehlende_arten=fehlend,
                    needs=needs,
                    abdeckungen=abdeckungen,
                    quellzeile=_zahl(objekt.findtext("sourceline", default="0")),
                    ziele=tuple(
                        f"{z.findtext('doctype', default='')}~{z.findtext('id', default='')}~{z.findtext('version', default='0')}"
                        for z in objekt.findall("covering/coveredType")
                    ),
                )
            )
    return elemente
