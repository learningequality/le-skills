import importlib.machinery
import importlib.util
import shutil
import subprocess
from pathlib import Path

import pytest

_script = Path(__file__).resolve().parents[2] / "skills" / "using-worktrees" / "convert-to-bare.py"
_loader = importlib.machinery.SourceFileLoader("convert_to_bare", str(_script))
_spec = importlib.util.spec_from_loader("convert_to_bare", _loader)
mod = importlib.util.module_from_spec(_spec)
_loader.exec_module(mod)


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture(autouse=True)
def git_identity(monkeypatch):
    for var in ("GIT_AUTHOR", "GIT_COMMITTER"):
        monkeypatch.setenv(f"{var}_NAME", "test")
        monkeypatch.setenv(f"{var}_EMAIL", "test@example.com")


@pytest.fixture
def repo(tmp_path):
    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init", "-b", "main")
    (origin / "a.txt").write_text("a\n")
    git(origin, "add", ".")
    git(origin, "commit", "-m", "init")
    git(tmp_path, "clone", str(origin), "project")
    return tmp_path / "project"


def worktree_paths(cwd):
    lines = git(cwd, "worktree", "list", "--porcelain").splitlines()
    return {Path(line.split(" ", 1)[1]) for line in lines if line.startswith("worktree ")}


def test_moves_checkout_and_sibling_and_nested_worktrees_into_project(repo, tmp_path):
    git(repo, "worktree", "add", "-b", "feat/sibling", "../sibling")
    git(repo, "worktree", "add", "-b", "nested", ".claude/worktrees/nested")
    git(repo, "worktree", "add", "--detach", "../detached")
    elsewhere = tmp_path / "scratch" / "elsewhere"
    git(repo, "worktree", "add", "-b", "elsewhere", str(elsewhere))
    (repo / "a.txt").write_text("changed\n")
    (repo / "untracked.txt").write_text("keep me\n")
    (tmp_path / "sibling" / "a.txt").write_text("sibling change\n")

    assert mod.main([str(repo)]) == 0

    assert (repo / ".git").read_text() == "gitdir: ./.bare\n"
    assert git(repo / ".bare", "rev-parse", "--is-bare-repository") == "true"
    assert worktree_paths(repo / "main") == {
        repo / ".bare",
        repo / "main",
        repo / "feat-sibling",
        repo / "nested",
        repo / "detached",
        elsewhere,
    }
    assert not (tmp_path / "sibling").exists()
    assert not (tmp_path / "detached").exists()
    assert (repo / "main" / "untracked.txt").read_text() == "keep me\n"
    assert git(repo / "main", "status", "--porcelain", "--untracked-files=no") == "M a.txt"
    assert git(repo / "feat-sibling", "status", "--porcelain") == "M a.txt"
    assert git(repo / "nested", "branch", "--show-current") == "nested"
    assert git(elsewhere, "branch", "--show-current") == "elsewhere"


def test_worktree_config_extension_keeps_worktrees_non_bare(repo):
    git(repo, "config", "extensions.worktreeConfig", "true")
    git(repo, "worktree", "add", "-b", "side", "../side")

    assert mod.main([str(repo)]) == 0

    assert git(repo / "main", "rev-parse", "--is-inside-work-tree") == "true"
    assert git(repo / "side", "rev-parse", "--is-inside-work-tree") == "true"
    assert git(repo / ".bare", "rev-parse", "--is-bare-repository") == "true"


def test_hooks_path_inside_git_dir_follows_it(repo):
    git(repo, "config", "core.hooksPath", str(repo / ".git" / "hooks"))

    assert mod.main([str(repo)]) == 0

    assert git(repo / "main", "config", "core.hooksPath") == str(repo / ".bare" / "hooks")


def test_checkout_named_like_an_existing_worktree_admin_dir(repo, tmp_path):
    elsewhere = tmp_path / "scratch" / "main"
    git(repo, "worktree", "add", "-b", "other", str(elsewhere))

    assert mod.main([str(repo)]) == 0

    assert git(repo / "main", "branch", "--show-current") == "main"
    assert git(elsewhere, "branch", "--show-current") == "other"


def test_submodules_keep_working_in_moved_checkout_and_worktree(repo, tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "protocol.file.allow")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "always")
    lib = tmp_path / "lib"
    lib.mkdir()
    git(lib, "init", "-b", "main")
    git(lib, "commit", "--allow-empty", "-m", "lib")
    git(repo, "submodule", "add", str(lib), "vendor/lib")
    git(repo, "commit", "-m", "add lib")
    git(repo, "worktree", "add", "-b", "side", "../side")
    git(tmp_path / "side", "submodule", "update", "--init")

    assert mod.main([str(repo)]) == 0

    for checkout in (repo / "main", repo / "side"):
        assert git(checkout / "vendor" / "lib", "log", "-1", "--format=%s") == "lib"
        assert git(checkout, "submodule", "status")[0] not in "-+U"


@pytest.mark.skipif(shutil.which("wt") is None, reason="needs worktrunk")
def test_adds_default_branch_worktree_when_checkout_was_on_another_branch(repo):
    git(repo, "switch", "-c", "feature")

    assert mod.main([str(repo)]) == 0

    assert git(repo / "main", "branch", "--show-current") == "main"
    assert git(repo / "feature", "branch", "--show-current") == "feature"


@pytest.mark.skipif(shutil.which("wt") is None, reason="needs worktrunk")
def test_default_branch_follows_upstream_not_the_fork(repo, tmp_path):
    upstream = tmp_path / "upstream"
    git(tmp_path, "clone", "--bare", str(tmp_path / "origin"), str(upstream))
    git(upstream, "branch", "develop", "main")
    git(upstream, "symbolic-ref", "HEAD", "refs/heads/develop")
    git(repo, "remote", "add", "upstream", str(upstream))
    git(repo, "fetch", "upstream")
    git(repo, "remote", "set-head", "upstream", "--auto")
    git(repo, "switch", "-c", "feature")

    assert mod.main([str(repo)]) == 0

    assert git(repo / "develop", "rev-parse", "--abbrev-ref", "@{upstream}") == "upstream/develop"


def test_converted_project_takes_new_worktrees_and_fetches(repo):
    assert mod.main([str(repo)]) == 0

    git(repo / "main", "worktree", "add", "-b", "next", str(repo / "next"))
    git(repo / "next", "commit", "--allow-empty", "-m", "next")
    git(repo / "main", "fetch", "origin")
    assert git(repo / "main", "rev-parse", "origin/main") == git(repo / "main", "rev-parse", "HEAD")


def test_kept_worktree_stays_put_and_still_works(repo, tmp_path):
    git(repo, "worktree", "add", "-b", "busy", "../busy")

    assert mod.main([str(repo), "--keep", str(tmp_path / "busy")]) == 0

    assert git(tmp_path / "busy", "branch", "--show-current") == "busy"
    assert tmp_path / "busy" in worktree_paths(repo / "main")


@pytest.mark.skipif(shutil.which("wt") is None, reason="needs worktrunk")
def test_rerun_on_converted_project_adds_missing_default_branch_worktree(repo):
    git(repo, "switch", "-c", "feature")
    assert mod.main([str(repo)]) == 0
    git(repo / "feature", "worktree", "remove", str(repo / "main"))

    assert mod.main([str(repo)]) == 0

    assert git(repo / "main", "branch", "--show-current") == "main"


def test_refuses_linked_worktree(repo, tmp_path, capsys):
    git(repo, "worktree", "add", "-b", "side", "../side")
    assert mod.main([str(tmp_path / "side")]) == 1
    assert "linked worktree" in capsys.readouterr().err


def test_refuses_checkout_mid_rebase(repo, capsys):
    (repo / ".git" / "rebase-merge").mkdir()
    assert mod.main([str(repo)]) == 1
    assert "rebase-merge" in capsys.readouterr().err


def test_refuses_clashing_directory_names(repo, capsys):
    git(repo, "worktree", "add", "-b", "feat/x", "../one")
    git(repo, "worktree", "add", "-b", "feat-x", "../two")
    assert mod.main([str(repo)]) == 1
    assert "feat-x" in capsys.readouterr().err


def test_refuses_while_a_process_runs_in_a_worktree_it_would_move(repo, tmp_path, capsys):
    git(repo, "worktree", "add", "-b", "side", "../side")
    with subprocess.Popen(["sleep", "30"], cwd=tmp_path / "side") as proc:
        try:
            assert mod.main([str(repo)]) == 1
        finally:
            proc.kill()
    assert "processes are running" in capsys.readouterr().err
    assert (repo / ".git").is_dir()


def test_dry_run_changes_nothing(repo, tmp_path, capsys):
    git(repo, "worktree", "add", "-b", "side", "../side")
    assert mod.main([str(repo), "--dry-run"]) == 0
    assert (repo / ".git").is_dir()
    assert (tmp_path / "side").is_dir()
    assert f"move  {tmp_path / 'side'} -> {repo / 'side'}" in capsys.readouterr().out
