"""Hilfen für Tests: Spezifikationstexte bauen und ein echtes Git-Repository im Testordner führen."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
from pathlib import Path

# Eigene Identität und keine fremden Hooks/Signaturen: Die Tests laufen so auch in der CI ohne Git-Einstellungen.
GIT_EINSTELLUNGEN = [
    "-c", "user.name=Test",
    "-c", "user.email=test@example.invalid",
    "-c", "commit.gpgsign=false",
    "-c", "tag.gpgsign=false",
    "-c", "core.autocrlf=false",
    "-c", "core.hooksPath=keine-hooks",
    "-c", "init.defaultBranch=main",
]


def anforderung_md(kennung: str, titel: str, text: str = "Das System SHALL etwas tun.", needs: str = "impl, utest") -> str:
    return f"### Requirement: {titel}\n{text}\n\n`{kennung}`\n\nNeeds: {needs}\n\n#### Scenario: S\n- **WHEN** a\n- **THEN** b\n"


def anforderung_neu(
    kennung: str,
    titel: str,
    stufe: str = "MUST",
    aussage: str = "Das System speichert den Wert.",
    needs: str = "impl, utest",
    sichtbarkeit: str = "",
    kundenkennung: str | tuple[str, ...] = (),
    teil_von: str = "",
) -> str:
    """Anforderung im Feldformat ab 1.1.0: Kennung, Feldzeilen, Aussage, Needs, Szenario. ``kundenkennung`` ist der
    Wert einer Zeile ``Kundenkennung:`` oder mehrerer (ab 1.6.0), ``teil_von`` die Oberanforderung mit Revision (ab
    1.9.0)."""
    zeilen = (kundenkennung,) if isinstance(kundenkennung, str) else kundenkennung
    felder = f"Verbindlichkeit: {stufe}\n\n" + (f"Sichtbarkeit: {sichtbarkeit}\n\n" if sichtbarkeit else "")
    felder += "".join(f"Kundenkennung: {k}\n\n" for k in zeilen)
    felder += f"Teil von: `{teil_von}`\n\n" if teil_von else ""
    return (
        f"### Requirement: {titel}\n`{kennung}`\n\n{felder}{aussage}\n\nNeeds: {needs}\n\n"
        "#### Scenario: S\n- **WHEN** a\n- **THEN** b\n"
    )


def spec_md(*bloecke: str, name: str = "x") -> str:
    return f"# {name} Specification\n\n## Purpose\nZweck.\n\n## Requirements\n\n" + "\n".join(bloecke)


BEISPIEL = Path(__file__).resolve().parents[1] / "beispiel"
TEXTDATEIEN = {".md", ".toml", ".csv", ".json", ".py", ".yaml", ""}


def kopiere_beispiel(ziel: Path) -> None:
    """Das Beispielprojekt ohne erzeugte Dateien, Texte mit LF. Bewusst ohne Git: In der Arbeitskopie von mutmut
    (``mutants/``) ist nichts eingecheckt."""
    fremd = shutil.ignore_patterns("__pycache__", ".pytest_cache", "ausgabe", "mutants", ".cache")
    shutil.copytree(BEISPIEL, ziel, ignore=fremd, dirs_exist_ok=True)
    for datei in ziel.rglob("*"):
        if datei.is_file() and datei.suffix in TEXTDATEIEN and ".git" not in datei.relative_to(ziel).parts:
            datei.write_bytes(datei.read_bytes().replace(b"\r\n", b"\n"))


class GitRepo:
    def __init__(self, wurzel: Path):
        self.wurzel = wurzel
        self.wurzel.mkdir(parents=True, exist_ok=True)
        self.git("init", "-q")

    def git(self, *args: str) -> str:
        lauf = subprocess.run(
            ["git", *GIT_EINSTELLUNGEN, *args], cwd=self.wurzel, capture_output=True, text=True, encoding="utf-8"
        )
        assert lauf.returncode == 0, f"git {' '.join(args)}: {lauf.stderr}"
        return lauf.stdout

    def schreibe(self, pfad: str, text: str) -> Path:
        datei = self.wurzel / pfad
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_text(text, encoding="utf-8", newline="\n")
        return datei

    def schreibe_bytes(self, pfad: str, inhalt: bytes) -> Path:
        datei = self.wurzel / pfad
        datei.parent.mkdir(parents=True, exist_ok=True)
        datei.write_bytes(inhalt)
        return datei

    def commit(self, nachricht: str = "Stand") -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", nachricht)
        return self.git("rev-parse", "HEAD").strip()

    def tag(self, name: str, annotiert: bool = True) -> None:
        if annotiert:
            self.git("tag", "-a", name, "-m", name)
        else:
            self.git("tag", name)


def echtes_oft(wurzel: Path):
    """OpenFastTrace in der festgelegten Version (Zwischenspeicher wie die Kommandozeile)."""
    import os

    from nachweis import oft

    zwischenspeicher = Path(os.environ.get("NACHWEIS_CACHE", Path(__file__).resolve().parents[1] / ".cache"))
    programm = oft.hole(zwischenspeicher)
    return lambda args: oft.fuehre_aus(programm, args, wurzel)


def messprotokoll(kennung: str, urteil: str = "bestanden") -> str:
    return (
        f'kennung = "{kennung}"\nmethode = "messung"\nversion = "v1.0"\ndatum = 2026-12-04\n'
        f'pruefer = "M. Muster"\nurteil = "{urteil}"\n'
    )


def pdf_seiten(datei: Path) -> list[str]:
    """Text je Seite einer PDF, Leerraum zusammengefasst – auch Umbrüche innerhalb einer Zelle."""
    from pypdf import PdfReader

    return [" ".join(seite.extract_text().split()) for seite in PdfReader(str(datei)).pages]


def pdf_text(datei: Path) -> str:
    return " ".join(pdf_seiten(datei))


def bild(farbe="red", groesse: tuple[int, int] = (400, 200), art: str = "PNG", modus: str = "RGB", **angaben) -> bytes:
    """Eine einfarbige Bilddatei. ``angaben`` gehen an ``Image.save``, etwa ``exif`` oder ``transparency``."""
    from io import BytesIO

    from PIL import Image

    datei = BytesIO()
    Image.new(modus, groesse, farbe).save(datei, art, **angaben)
    return datei.getvalue()


def gezeichnet(datei: Path) -> list[tuple[int, str, tuple[float, float, float, float], object]]:
    """Was auf den Seiten einer PDF steht, von oben nach unten: (Seite, Text oder „Bild“, (links, unten, Breite, Höhe),
    Farbe in der Mitte des Bilds). Beim Text zählt nur die Lage der Grundlinie."""
    from pypdf import PdfReader

    funde: list = []
    for nummer, seite in enumerate(PdfReader(str(datei)).pages, start=1):
        farben = {x.name.rsplit(".", 1)[0]: x.image for x in seite.images}

        def lies_bild(operator, operanden, matrix, _, nummer=nummer, farben=farben):
            if operator == b"Do":
                pixel = farben[operanden[0].lstrip("/")].convert("RGB")
                farbe = pixel.getpixel((pixel.width // 2, pixel.height // 2))
                funde.append((nummer, "Bild", (matrix[4], matrix[5], matrix[0], matrix[3]), farbe))

        def lies_text(text, matrix, textmatrix, *_, nummer=nummer):
            if text.strip():
                links, unten = matrix[4] + textmatrix[4], matrix[5] + textmatrix[5]
                funde.append((nummer, " ".join(text.split()), (links, unten, 0, 0), None))

        seite.extract_text(visitor_operand_before=lies_bild, visitor_text=lies_text)
    return sorted(funde, key=lambda f: (f[0], -f[2][1]))


def vier_dokumente(ordner: Path, s, vorbehalte: list[str], form=None, projekt=None) -> dict[str, Path]:
    """Freigabedokument, Abnahmeprotokoll, Nachweismatrix und Prüfzeugnis aus derselben kleinen Matrix."""
    from nachweis import __version__, ausgabe, dokumente, gestaltung, kennungen, matrix, pdf, pruefzeugnis

    form = form or gestaltung.Gestaltung()
    projekt = projekt or dokumente.Projekt("Temperaturlogger", "Muster GmbH", "Beispiel Entwicklung")
    anforderungen = kennungen.lies_anforderungen(
        spec_md(
            anforderung_neu("req~SAF-0001~1", "Alarm bei Übertemperatur"),
            anforderung_neu("req~FNC-0001~1", "Messgenauigkeit", needs="meas"),
            name="logger",
        ),
        Path("openspec/specs/logger/spec.md"),
    )
    test = matrix.Beleg("utest", "test_alarm", matrix.B_BESTANDEN, s.commit, "2026-12-14")
    m = matrix.Matrix(
        s,
        [
            matrix.Zeile("req~FNC-0001", "1", "Messgenauigkeit", ("Messung",), (), matrix.NICHT_GEPRUEFT, bereich="Funktion"),
            matrix.Zeile("req~SAF-0001", "1", "Alarm bei Übertemperatur", ("Test",), (test,), matrix.ERFUELLT, bereich="Safety"),
        ],
    )
    daten = pruefzeugnis.bericht(m, projekt, vorbehalte, __version__, anforderungen)
    return {
        "Freigabe": dokumente.schreibe_freigabe(
            anforderungen, s, s.baseline, projekt, ordner / "freigabe.pdf", gestaltung=form,
            bereiche={"SAF": "Safety", "FNC": "Funktion"},
        ),
        "Abnahmeprotokoll": dokumente.schreibe_abnahme(m, projekt, vorbehalte, ordner / "abnahmeprotokoll.pdf", form),
        "Nachweismatrix": ausgabe.schreibe_pdf(m, ordner / "nachweismatrix.pdf", "Nachweismatrix", projekt, vorbehalte, form),
        "Prüfzeugnis": pdf.schreibe(daten, ordner / "pruefzeugnis.pdf", form),
    }


def befehle_der_kommandozeile() -> list[str]:
    from nachweis import __main__

    unter = next(a for a in __main__.parser()._actions if isinstance(a, argparse._SubParsersAction))
    return list(unter.choices)


def schluessel_der_vorlage(name: str) -> set[tuple[str, str]]:
    """(Abschnitt, Schlüssel) aus einer Vorlage, auch auskommentierte; die Einträge von [kuerzel] als einer."""
    from nachweis import grundausstattung

    ergebnis: set[tuple[str, str]] = set()
    abschnitt = ""
    for zeile in grundausstattung.vorlage(name).splitlines():
        zeile = zeile.lstrip("# ").rstrip()
        kopf = re.fullmatch(r"\[(\w+)\]", zeile)
        if kopf:
            abschnitt = kopf.group(1)
            if abschnitt == "kuerzel":
                ergebnis.add((abschnitt, ""))
        elif abschnitt and abschnitt != "kuerzel" and (treffer := re.match(r"([a-z_]+)\s*=", zeile)):
            ergebnis.add((abschnitt, treffer.group(1)))
    return ergebnis
