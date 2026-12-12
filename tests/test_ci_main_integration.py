# SPDX-License-Identifier: Apache-2.0
# Fixture pattern adapted from WorkstationKit v1.5.0, Copyright 2026 Jesús Erro.
import json
import re
import runpy
import subprocess
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, tzinfo
from pathlib import Path
from typing import Any, override

import pytest

ROOT = Path(__file__).resolve().parents[1]
BEFORE, AFTER, HEAD, TESTED, TREE = [letter * 40 for letter in "abcde"]
RUNS = f"actions/workflows/check.yml/runs?event=pull_request&head_sha={HEAD}&per_page=2"
JOBS = "actions/runs/123/attempts/1/jobs?per_page=2"
CHECK = "check-runs/456"
PULLS = f"commits/{AFTER}/pulls?per_page=2"
COMMIT = f"commits/{AFTER}"
TESTED_COMMIT = f"git/commits/{TESTED}"


@pytest.fixture
def integration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Callable[[], str], dict[str, Any]]:
    policy = runpy.run_path(str(ROOT / "scripts/ci_main_integration.py"))
    repo = {"id": 42, "full_name": policy["REPO"], "default_branch": "main"}
    sender = {"login": "synthetic", "id": 24}
    event = {
        "before": BEFORE,
        "after": AFTER,
        "ref": "refs/heads/main",
        "created": False,
        "deleted": False,
        "forced": False,
        "repository": repo,
        "sender": sender,
    }
    now = datetime(2026, 12, 12, 14, tzinfo=UTC)
    completed = (now - timedelta(minutes=2)).isoformat()
    merged = (now - timedelta(minutes=1)).isoformat()
    success = {"status": "completed", "conclusion": "success"}
    steps = [
        {**success, "name": f"PR 7 checkout {TESTED}", "number": 2},
        {**success, "name": policy["FULL_STEP"], "number": 5},
    ]
    job = {
        **success,
        "id": 456,
        "name": "check",
        "run_id": 123,
        "head_sha": HEAD,
        "completed_at": completed,
        "steps": steps,
    }
    run = {
        **success,
        "id": 123,
        "event": "pull_request",
        "path": policy["WORKFLOW"],
        "head_sha": HEAD,
        "head_branch": "feature",
        "repository": repo,
        "head_repository": repo,
        "run_attempt": 1,
        "updated_at": completed,
        "check_suite_id": 789,
    }
    parents = [{"sha": BEFORE}, {"sha": HEAD}]
    evidence: dict[str, Any] = {
        COMMIT: {
            "sha": AFTER,
            "parents": parents,
            "committer": {"login": "web-flow"},
            "commit": {
                "tree": {"sha": TREE},
                "verification": {"verified": True, "reason": "valid"},
            },
        },
        PULLS: [{"number": 7}],
        "pulls/7": {
            "number": 7,
            "merged": True,
            "state": "closed",
            "merge_commit_sha": AFTER,
            "merged_by": sender.copy(),
            "merged_at": merged,
            "base": {"sha": BEFORE, "ref": "main", "repo": repo},
            "head": {"sha": HEAD, "ref": "feature", "repo": repo},
        },
        RUNS: {"total_count": 1, "workflow_runs": [run]},
        JOBS: {"total_count": 1, "jobs": [job]},
        CHECK: {
            **success,
            "id": 456,
            "name": "check",
            "app": {"slug": "github-actions", "id": 15368},
            "check_suite": {"id": 789},
            "completed_at": completed,
            "head_sha": HEAD,
        },
        TESTED_COMMIT: {
            "sha": TESTED,
            "parents": parents.copy(),
            "tree": {"sha": TREE},
        },
    }
    checkout = {"rev-list": f"{AFTER} {BEFORE} {HEAD}", "diff": "", "rev-parse": TREE}

    def api(endpoint: str) -> Any:
        result = evidence[endpoint]
        if isinstance(result, Exception):
            raise result
        return result

    def read_git(command: str, *_: str) -> str:
        return checkout[command]

    class FixedClock(datetime):
        @classmethod
        @override
        def now(cls, tz: tzinfo | None = None) -> datetime:
            assert tz == UTC
            return now

    globals_ = policy["verify"].__globals__
    monkeypatch.setitem(globals_, "datetime", FixedClock)
    monkeypatch.setitem(globals_, "api", api)
    monkeypatch.setitem(globals_, "git", read_git)
    event_path, output, summary = [
        tmp_path / name for name in ("event", "output", "summary")
    ]
    monkeypatch.setenv("GITHUB_EVENT_PATH", str(event_path))
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setenv("GITHUB_SHA", AFTER)

    def verify() -> str:
        event_path.write_text(json.dumps(event))
        policy["main"]()
        report = summary.read_text()
        if output.exists():
            assert output.read_text() == "reuse_db=true\n"
            assert "PR #7, Actions run 123" in report
            assert f"tested tree {TREE}, integrated tree {TREE}" in report
            return "reuse"
        assert report.startswith("Full main validation required:")
        return "full"

    return verify, {"event": event, "git": checkout, "api": evidence}


def test_exact_integration_reuses_database_check(
    integration: tuple[Callable[[], str], dict[str, Any]],
) -> None:
    verify, _ = integration
    assert verify() == "reuse"


@pytest.mark.parametrize(
    ("path", "value"),
    [
        (("event", "forced"), True),
        (("git", "rev-list"), f"{AFTER} {BEFORE}"),
        (("git", "rev-list"), f"{TESTED} {BEFORE} {HEAD}"),
        (("git", "rev-list"), f"{AFTER} {HEAD} {BEFORE}"),
        (("git", "diff"), ".github/workflows/check.yml"),
        (("git", "diff"), "scripts/ci_main_integration.py"),
        (("api", COMMIT, "commit", "verification", "verified"), False),
        (("api", COMMIT, "committer", "login"), "other"),
        (("api", COMMIT), subprocess.TimeoutExpired("gh", 15)),
        (("api", PULLS), []),
        (("api", PULLS), [{"number": 7}, {"number": 8}]),
        (("api", "pulls/7", "head", "repo"), {"id": 43}),
        (("api", "pulls/7", "merged_by", "id"), 99),
        (("api", "pulls/7", "merge_commit_sha"), BEFORE),
        (("api", RUNS, "total_count"), 0),
        (("api", RUNS, "total_count"), 2),
        (("api", RUNS, "workflow_runs", 0, "path"), ".github/workflows/other.yml"),
        (("api", RUNS, "workflow_runs", 0, "run_attempt"), 2),
        (("api", RUNS, "workflow_runs", 0, "updated_at"), "2026-01-01T10:00:00Z"),
        (("api", RUNS, "workflow_runs", 0, "updated_at"), "3000-01-01T10:00:00Z"),
        (("api", JOBS, "total_count"), 2),
        (("api", JOBS, "jobs", 0, "conclusion"), "failure"),
        (("api", JOBS, "jobs", 0, "steps", 0, "name"), "Unverified marker"),
        (("api", JOBS, "jobs", 0, "steps", 1, "conclusion"), "skipped"),
        (("api", JOBS, "jobs", 0, "steps", 1, "conclusion"), "failure"),
        (("api", JOBS, "jobs", 0, "steps", 1, "status"), "in_progress"),
        (("api", CHECK, "app", "slug"), "other"),
        (("api", CHECK, "conclusion"), "skipped"),
        (("api", CHECK, "check_suite", "id"), 999),
        (("api", TESTED_COMMIT, "parents", 0), {"sha": AFTER}),
        (("api", TESTED_COMMIT, "tree", "sha"), BEFORE),
    ],
)
def test_unproven_integration_runs_full_suite(
    integration: tuple[Callable[[], str], dict[str, Any]],
    path: tuple[str | int, ...],
    value: object,
) -> None:
    verify, fixture = integration
    target: Any = fixture
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    assert verify() == "full"


@pytest.mark.parametrize(
    ("event", "reuse", "expected"),
    [
        ("pull_request", "", "check"),
        ("workflow_dispatch", "", "check"),
        ("push", "", "check"),
        ("push", "false", "check"),
        ("push", "true", "check-main"),
    ],
)
def test_required_check_routing(event: str, reuse: str, expected: str) -> None:
    workflow = (ROOT / ".github/workflows/check.yml").read_text()
    assert "\njobs:\n  check:\n    runs-on:" in workflow
    assert "\n  workflow_dispatch:\n" in workflow
    assert "\nconcurrency:" not in workflow
    assert "ref: ${{ github.sha }}" in workflow
    assert workflow.count("GH_TOKEN:") == 1
    assert "  checks: read\n" in workflow
    assert "if: github.event_name == 'push' &&" in workflow
    routes = re.findall(
        r"if: steps\.integration\.outputs\.reuse_db (==|!=) 'true'\n"
        r"        run: make (check(?:-main)?)\n",
        workflow,
    )
    assert len(routes) == 2
    assert workflow.count("run: make check\n") == 1
    output = reuse if event == "push" else ""
    actual = [target for op, target in routes if (output == "true") == (op == "==")]
    assert actual == [expected]
    makefile = (ROOT / "Makefile").read_text()
    assert "check: check-main\n\t$(MAKE) db-check" in makefile
    assert "$(MAKE) unit" in makefile.split("check-main:", 1)[1].split("\nunit:", 1)[0]


@pytest.mark.parametrize(
    ("returncode", "stdout", "stderr", "expected"),
    [
        (0, '{"id": 456}', "", None),
        (1, "", "gh: forbidden (HTTP 403) private token fixture", "HTTP 403"),
        (1, "", "gh: not found (HTTP 404)", "HTTP 404"),
        (0, "not-json", "", "invalid JSON"),
        (1, "", "private token fixture", "request failed"),
    ],
)
def test_authenticated_checks_api(
    monkeypatch: pytest.MonkeyPatch,
    returncode: int,
    stdout: str,
    stderr: str,
    expected: str | None,
) -> None:
    policy = runpy.run_path(str(ROOT / "scripts/ci_main_integration.py"))

    def run(args: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        assert args == [
            "gh",
            "api",
            "--hostname",
            "github.com",
            "--method",
            "GET",
            "-H",
            "X-GitHub-Api-Version: 2022-11-28",
            "repos/jesuserro/sacra73/check-runs/456",
        ]
        assert kwargs["capture_output"] is True and kwargs["timeout"] == 15
        return subprocess.CompletedProcess(args, returncode, stdout, stderr)

    monkeypatch.setattr(subprocess, "run", run)
    if expected is None:
        assert policy["api"]("check-runs/456") == {"id": 456}
    else:
        with pytest.raises(policy["Unproven"], match=expected) as error:
            policy["api"]("check-runs/456")
        assert "check-runs/456" in str(error.value)
        assert "private token fixture" not in str(error.value)
