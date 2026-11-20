import subprocess
from pathlib import Path

import pytest

from futurmetiers.adapters.preregistration import NotPreregisteredError, check_preregistered


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=repo,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q")
    (tmp_path / "model.txt").write_text("v1")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "init")
    return tmp_path


def test_refuses_untagged_commit(repo: Path) -> None:
    with pytest.raises(NotPreregisteredError, match="prereg-"):
        check_preregistered(repo)


def test_accepts_prereg_tag_on_clean_tree(repo: Path) -> None:
    _git(repo, "tag", "prereg-2026-11-20")
    assert check_preregistered(repo) == "prereg-2026-11-20"


def test_ignores_other_tags(repo: Path) -> None:
    _git(repo, "tag", "v1")
    with pytest.raises(NotPreregisteredError):
        check_preregistered(repo)


def test_refuses_dirty_tree(repo: Path) -> None:
    _git(repo, "tag", "prereg-1")
    (repo / "model.txt").write_text("tweaked after the fact")
    with pytest.raises(NotPreregisteredError, match="modifications"):
        check_preregistered(repo)


def test_refuses_non_repo(tmp_path: Path) -> None:
    with pytest.raises(NotPreregisteredError):
        check_preregistered(tmp_path)
