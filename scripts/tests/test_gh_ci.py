import json
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "gh-ci"


@pytest.fixture
def ci(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "c"],
        cwd=repo,
        check=True,
    )
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    runs = tmp_path / "runs.json"
    gh = bin_dir / "gh"
    gh.write_text(f'#!/usr/bin/env bash\n[ "$1" = repo ] && {{ echo o/r; exit 0; }}\ncat "{runs}"\n')
    gh.chmod(0o755)

    def run(*args, workflow_runs):
        runs.write_text(json.dumps(workflow_runs))
        env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}"}
        return subprocess.run([str(SCRIPT), *args], cwd=repo, env=env, capture_output=True, text=True, timeout=30)

    return run


def _run(name, status="completed", conclusion="success"):
    return {"id": 1, "name": name, "status": status, "conclusion": conclusion, "html_url": "https://x/1"}


AWAITING = [_run("Python tests", conclusion="action_required"), _run("Lint", conclusion="action_required")]


def test_runs_awaiting_approval_are_not_failures(ci):
    result = ci("status", workflow_runs=AWAITING)
    assert result.returncode == 4
    assert "awaiting approval" in result.stdout


def test_some_runs_awaiting_approval_means_ci_has_not_run(ci):
    result = ci("status", workflow_runs=[_run("Docs"), *AWAITING])
    assert result.returncode == 4


def test_failure_beside_awaiting_approval_is_a_failure(ci):
    result = ci("status", workflow_runs=[_run("Docs", conclusion="failure"), *AWAITING])
    assert result.returncode == 1


def test_waiting_run_is_still_running(ci):
    result = ci("status", workflow_runs=[_run("Deploy", status="waiting", conclusion=None)])
    assert result.returncode == 3


def test_wait_stops_on_awaiting_approval(ci):
    result = ci("wait", "HEAD", "2", workflow_runs=AWAITING)
    assert result.returncode == 4
