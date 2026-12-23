import datetime as dt
import subprocess

import pytest

from nachweis import stand

JETZT = dt.datetime(2026, 12, 4, 18, 0, tzinfo=dt.timezone(dt.timedelta(hours=1)))


def falsches_git(status="", tag="baseline/1.0", commit="abc123def456", tags=""):
    def git(args):
        antworten = {
            "rev-parse": (0, commit + "\n"),
            "status": (0, status),
            "describe": (0, tag + "\n") if tag else (128, ""),
            "tag": (0, tags),
        }
        code, ausgabe = antworten[args[0]]
        return subprocess.CompletedProcess(["git", *args], code, ausgabe, "")

    return git


# [utest~test_sauberer_stand_ohne_entwurf~1->req~MAT-0005~3]
def test_sauberer_stand_ohne_entwurf():
    s = stand.ermittle(falsches_git(), jetzt=JETZT)
    assert s == stand.Stand("baseline/1.0", "abc123def456", "2026-12-04T18:00:00+01:00", False)


# [utest~test_nicht_committete_aenderungen_machen_entwurf~1->req~MAT-0005~3]
def test_nicht_committete_aenderungen_machen_entwurf():
    assert stand.ermittle(falsches_git(status=" M src/x.py\0"), jetzt=JETZT).entwurf


# [utest~test_ohne_git_ist_es_ein_entwurf~1->req~MAT-0005~3]
def test_ohne_git_ist_es_ein_entwurf():
    def kein_git(args):
        return subprocess.CompletedProcess(["git", *args], 128, "", "not a git repository")

    s = stand.ermittle(kein_git, jetzt=JETZT)
    assert s.entwurf and s.commit == "unbekannt" and s.baseline == stand.KEINE_BASELINE and s.tags == ()


# [utest~test_gruende_fuer_den_entwurf_im_wortlaut~1->req~ABN-0007~1]
def test_gruende_fuer_den_entwurf_im_wortlaut():
    def grund(*aenderungen: str, commit: str = "abc") -> str:
        return stand.entwurfsgrund(stand.Stand("b", commit, "z", True, aenderungen))

    assert grund(commit="unbekannt") == "Der Stand ist nicht bestimmbar: kein Commit oder kein lesbarer Git-Status."
    assert grund() == "Das Arbeitsverzeichnis enthält nicht committete Änderungen."
    abhilfe = "Abhilfe: committen oder, wenn es Erzeugnisse des Testlaufs sind, in die .gitignore aufnehmen."
    elf = [str(n) for n in range(10, 21)]
    zehn = f"Das Arbeitsverzeichnis enthält nicht committete Änderungen: {', '.join(elf[:10])}"
    assert grund(*elf[:10]) == f"{zehn}. {abhilfe}"
    assert grund(*elf) == f"{zehn} und 1 weitere. {abhilfe}"


# [utest~test_git_aufrufe_fuer_den_stand~1->req~MAT-0005~3]
def test_git_aufrufe_fuer_den_stand():
    """Der Ersatz kennt nur genau die Aufrufe, deren Ausgabe ``ermittle`` auswertet."""
    antworten = {
        ("rev-parse", "--short=12", "HEAD"): "abc123def456\n", ("status", "--porcelain", "-z"): "",
        ("describe", "--tags", "--abbrev=0", "--match", "baseline/*"): "baseline/1.0\n", ("tag", "--points-at", "HEAD"): "v1\n",
    }
    s = stand.ermittle(lambda args: subprocess.CompletedProcess(args, 0, antworten[tuple(args)], ""), jetzt=JETZT)
    assert s == stand.Stand("baseline/1.0", "abc123def456", "2026-12-04T18:00:00+01:00", False, (), ("v1",))


# [utest~test_repository_ohne_commit_ist_ein_entwurf~1->req~MAT-0005~3]
def test_repository_ohne_commit_ist_ein_entwurf(git_repo):
    s = stand.ermittle(stand.git_lauf(git_repo.wurzel), jetzt=JETZT)
    assert s == stand.Stand("keine Baseline", "unbekannt", "2026-12-04T18:00:00+01:00", True)


# [utest~test_git_ist_nicht_installiert~1->req~MAT-0005~3]
def test_git_ist_nicht_installiert(tmp_path, monkeypatch):
    def fehlt(*args, **kwargs):
        raise FileNotFoundError

    monkeypatch.setattr(stand.subprocess, "run", fehlt)
    assert vars(stand.git_lauf(tmp_path)(["status"])) == vars(
        subprocess.CompletedProcess(["git", "status"], 127, "", "git ist nicht installiert")
    )


# [utest~test_viele_objekte_in_einem_aufruf~1->req~MAT-0005~3]
def test_viele_objekte_in_einem_aufruf(git_repo):
    git_repo.schreibe("ordner/a.txt", "Größe\nzwei\n")
    git_repo.schreibe("leer.txt", "")
    git_repo.wurzel.joinpath("latin.txt").write_bytes(b"Gr\xf6\xdfe")
    git_repo.commit()
    a, latin, ordner, leer = git_repo.git(
        "rev-parse", "HEAD:ordner/a.txt", "HEAD:latin.txt", "HEAD:ordner", "HEAD:leer.txt"
    ).split()
    assert stand.lies_objekte(git_repo.wurzel, ["0" * 40, a, a, ordner, latin, leer]) == {
        a: "Größe\nzwei\n", latin: "Gr\ufffd\ufffde", leer: "",
    }
    assert stand.lies_objekte(git_repo.wurzel, []) == {}
    assert stand.git_lauf(git_repo.wurzel)(["show", "HEAD:latin.txt"]).stdout == "Gr\ufffd\ufffde"


def test_baseline_vorgegeben_oder_fehlend():
    assert stand.ermittle(falsches_git(), baseline="Lastenheft 2.1", jetzt=JETZT).baseline == "Lastenheft 2.1"
    assert stand.ermittle(falsches_git(tag=None), jetzt=JETZT).baseline == stand.KEINE_BASELINE


# [utest~test_entwurf_nennt_liegengebliebene_dateien~1->req~ABN-0007~1]
def test_entwurf_nennt_liegengebliebene_dateien():
    s = stand.ermittle(falsches_git(status="?? __pycache__/\0"), jetzt=JETZT)
    assert s.entwurf and s.aenderungen == ("__pycache__/",)
    assert "__pycache__/" in stand.entwurfsgrund(s) and ".gitignore" in stand.entwurfsgrund(s)


# [utest~test_entwurf_nennt_zehn_pfade_und_zaehlt_den_rest~1->req~ABN-0007~1]
def test_entwurf_nennt_zehn_pfade_und_zaehlt_den_rest():
    status = "".join(f"?? datei-{n:02d}.txt\0" for n in range(24, 0, -1))
    grund = stand.entwurfsgrund(stand.ermittle(falsches_git(status=status), jetzt=JETZT))
    assert "datei-01.txt" in grund and "datei-10.txt" in grund and "datei-11.txt" not in grund
    assert "und 14 weitere" in grund


# [utest~test_sauberer_stand_ohne_pfadliste~1->req~ABN-0007~1]
def test_sauberer_stand_ohne_pfadliste():
    s = stand.ermittle(falsches_git(), jetzt=JETZT)
    assert not s.entwurf and s.aenderungen == ()


# [utest~test_umbenennung_und_sonderzeichen_im_pfad~1->req~ABN-0007~1]
def test_umbenennung_und_sonderzeichen_im_pfad():
    """Pfade stehen so da, wie sie heißen; bei einer Umbenennung oder Kopie zählt nur der neue Name."""
    status = (
        'R  neu.py\0alt.py\0 R auch neu.py\0auch alt.py\0C  kopie.py\0vorlage.py\0 C kopie2.py\0vorlage.py\0'
        '?? änderung.txt\0?? mit Leer.txt\0?? "\0?? a -> b.txt\0?? RC.txt\0'
    )
    assert stand.ermittle(falsches_git(status=status), jetzt=JETZT).aenderungen == (
        '"', "RC.txt", "a -> b.txt", "auch neu.py", "kopie.py", "kopie2.py", "mit Leer.txt", "neu.py", "änderung.txt",
    )


# [utest~test_dateinamen_im_echten_repository~1->req~ABN-0007~1]
@pytest.mark.parametrize("quotepath", ["true", "false"])
def test_dateinamen_im_echten_repository(git_repo, quotepath):
    git_repo.git("config", "core.quotepath", quotepath)
    git_repo.schreibe("alt größe.txt", "Zeile\n" * 20)
    git_repo.schreibe("ordner/a.txt", "a")
    git_repo.commit()
    git_repo.git("mv", "alt größe.txt", "neu größe.txt")
    git_repo.schreibe("ordner/a.txt", "b")
    git_repo.schreibe("größe neu.txt", "x")
    git_repo.schreibe("übrig/x.txt", "x")
    s = stand.ermittle(stand.git_lauf(git_repo.wurzel), jetzt=JETZT)
    assert s.aenderungen == ("größe neu.txt", "neu größe.txt", "ordner/a.txt", "übrig/")


# [utest~test_tags_am_commit_ohne_baselines~1->req~MAT-0005~3, req~PRZ-0001~5]
def test_tags_am_commit_ohne_baselines():
    s = stand.ermittle(falsches_git(tags="v1.0.0\nbaseline/1.0\nrelease-1\n"), jetzt=JETZT)
    assert s.tags == ("release-1", "v1.0.0")
    assert stand.commit_mit_tags(s) == "abc123def456 (release-1, v1.0.0)"
    ohne = stand.ermittle(falsches_git(), jetzt=JETZT)
    assert ohne.tags == () and stand.commit_mit_tags(ohne) == "abc123def456"


def test_baseline_in_worten():
    assert stand.baseline_in_worten("baseline/1.0") == "Baseline baseline/1.0"
    assert stand.baseline_in_worten(stand.KEINE_BASELINE) == "keine Baseline"


# [utest~test_tags_im_echten_repository~1->req~PRZ-0001~5]
def test_tags_im_echten_repository(git_repo):
    git_repo.schreibe("a.txt", "a")
    git_repo.commit()
    git_repo.tag("baseline/1.0")
    git_repo.tag("v1.0.0", annotiert=False)
    git_repo.tag("v1.0.0-rc1")
    s = stand.ermittle(stand.git_lauf(git_repo.wurzel), jetzt=JETZT)
    assert s.tags == ("v1.0.0", "v1.0.0-rc1") and s.baseline == "baseline/1.0"
    git_repo.schreibe("b.txt", "b")
    git_repo.commit()
    assert stand.ermittle(stand.git_lauf(git_repo.wurzel), jetzt=JETZT).tags == ()
