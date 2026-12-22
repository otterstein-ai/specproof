import datetime as dt
import subprocess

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
    assert stand.ermittle(falsches_git(status=" M src/x.py\n"), jetzt=JETZT).entwurf


# [utest~test_ohne_git_ist_es_ein_entwurf~1->req~MAT-0005~3]
def test_ohne_git_ist_es_ein_entwurf():
    def kein_git(args):
        return subprocess.CompletedProcess(["git", *args], 128, "", "not a git repository")

    s = stand.ermittle(kein_git, jetzt=JETZT)
    assert s.entwurf and s.commit == "unbekannt" and s.baseline == stand.KEINE_BASELINE and s.tags == ()


def test_baseline_vorgegeben_oder_fehlend():
    assert stand.ermittle(falsches_git(), baseline="Lastenheft 2.1", jetzt=JETZT).baseline == "Lastenheft 2.1"
    assert stand.ermittle(falsches_git(tag=None), jetzt=JETZT).baseline == stand.KEINE_BASELINE


# [utest~test_entwurf_nennt_liegengebliebene_dateien~1->req~ABN-0007~1]
def test_entwurf_nennt_liegengebliebene_dateien():
    s = stand.ermittle(falsches_git(status="?? __pycache__/\n"), jetzt=JETZT)
    assert s.entwurf and s.aenderungen == ("__pycache__/",)
    assert "__pycache__/" in stand.entwurfsgrund(s) and ".gitignore" in stand.entwurfsgrund(s)


# [utest~test_entwurf_nennt_zehn_pfade_und_zaehlt_den_rest~1->req~ABN-0007~1]
def test_entwurf_nennt_zehn_pfade_und_zaehlt_den_rest():
    status = "".join(f"?? datei-{n:02d}.txt\n" for n in range(24, 0, -1))
    grund = stand.entwurfsgrund(stand.ermittle(falsches_git(status=status), jetzt=JETZT))
    assert "datei-01.txt" in grund and "datei-10.txt" in grund and "datei-11.txt" not in grund
    assert "und 14 weitere" in grund


# [utest~test_sauberer_stand_ohne_pfadliste~1->req~ABN-0007~1]
def test_sauberer_stand_ohne_pfadliste():
    s = stand.ermittle(falsches_git(), jetzt=JETZT)
    assert not s.entwurf and s.aenderungen == ()


def test_umbenennung_und_sonderzeichen_im_pfad():
    status = 'R  alt.py -> neu.py\n?? "\303\244nderung.txt"\n'
    assert stand.ermittle(falsches_git(status=status), jetzt=JETZT).aenderungen == ("neu.py", "änderung.txt")


# [utest~test_tags_am_commit_ohne_baselines~1->req~MAT-0005~3, req~PRZ-0001~5]
def test_tags_am_commit_ohne_baselines():
    s = stand.ermittle(falsches_git(tags="v1.0.0\nbaseline/1.0\nrelease-1\n"), jetzt=JETZT)
    assert s.tags == ("release-1", "v1.0.0")
    assert stand.commit_mit_tags(s) == "abc123def456 (release-1, v1.0.0)"
    ohne = stand.ermittle(falsches_git(), jetzt=JETZT)
    assert ohne.tags == () and stand.commit_mit_tags(ohne) == "abc123def456"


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
