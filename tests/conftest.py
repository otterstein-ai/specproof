import pytest

from hilfen import GitRepo


def pytest_addoption(parser):
    parser.addoption(
        "--referenz-neu", action="store_true", help="schreibt tests/referenz/ neu, statt damit zu vergleichen (test_referenz.py)"
    )


@pytest.fixture
def git_repo(tmp_path):
    """Ein echtes, leeres Git-Repository im Testordner."""
    return GitRepo(tmp_path / "projekt")
