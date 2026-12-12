# SPDX-License-Identifier: Apache-2.0
# Adapted from WorkstationKit v1.5.0, Copyright 2026 Jesús Erro.
"""Verify GitHub evidence for reusing PostgreSQL integration on main."""

import json
import os
import re
import subprocess
from datetime import UTC, datetime
from http.client import HTTPException
from pathlib import Path
from typing import Any, cast

REPO = "jesuserro/sacra73"
WORKFLOW = ".github/workflows/check.yml"
VERIFIER = "scripts/ci_main_integration.py"
FULL_STEP = "Run full make check"


class Unproven(Exception):
    """The main push requires fresh validation."""


def require(condition: object, reason: str) -> None:
    if not condition:
        raise Unproven(reason)


def api(endpoint: str) -> Any:
    # All endpoints are fixed repository-relative routes constructed by verify().
    # Use the same scoped GitHub Actions token for Checks and other metadata;
    # unauthenticated requests share public runner IP rate limits.
    route = endpoint.split("?", 1)[0]
    try:
        result = subprocess.run(
            [
                "gh",
                "api",
                "--hostname",
                "github.com",
                "--method",
                "GET",
                "-H",
                "X-GitHub-Api-Version: 2022-11-28",
                f"repos/{REPO}/{endpoint}",
            ],
            text=True,
            capture_output=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise Unproven(f"GitHub API {route}: {type(exc).__name__}") from exc
    if result.returncode:
        # Never log the body, stderr or environment. Expose only the HTTP code.
        status = re.search(r"\bHTTP ([45][0-9]{2})\b", result.stderr)
        detail = f"HTTP {status.group(1)}" if status else "request failed"
        raise Unproven(f"GitHub API {route}: {detail}")
    try:
        return json.loads(result.stdout)
    except ValueError as exc:
        raise Unproven(f"GitHub API {route}: invalid JSON") from exc


def git(*args: str) -> str:
    return subprocess.check_output(
        ["git", *args],
        text=True,
        timeout=15,
        stderr=subprocess.DEVNULL,
    ).strip()


def valid_sha(value: object) -> bool:
    return (
        isinstance(value, str)
        and value != "0" * 40
        and bool(re.fullmatch(r"[a-f0-9]{40}", value))
    )


def succeeded(item: dict[str, Any]) -> bool:
    return (item["status"], item["conclusion"]) == ("completed", "success")


def timestamp(value: str) -> float:
    parsed = datetime.fromisoformat(value)
    require(parsed.utcoffset() is not None, "GitHub evidence timestamp has no timezone")
    return parsed.timestamp()


def successful_step(job: dict[str, Any], name: str) -> dict[str, Any]:
    matches = [step for step in job["steps"] if step["name"] == name]
    require(
        len(matches) == 1 and succeeded(matches[0]), "required PR step did not succeed"
    )
    return matches[0]


def verify(event: dict[str, Any], sha: str) -> str:
    repo = event["repository"]
    before = event["before"]
    require(
        repo["full_name"] == REPO
        and repo["default_branch"] == "main"
        and event["ref"] == "refs/heads/main"
        and all(event[key] is False for key in ("created", "deleted", "forced"))
        and event["after"] == sha
        and valid_sha(sha)
        and valid_sha(before),
        "push is outside the supported integration route",
    )
    checkout, *parents = git("rev-list", "--parents", "-n", "1", "HEAD").split()
    require(
        checkout == sha and len(parents) == 2 and parents[0] == before,
        "push is not a single two-parent merge onto the previous main tip",
    )
    head = parents[1]
    require(
        not git("diff", "--name-only", before, sha, "--", WORKFLOW, VERIFIER),
        "validation workflow or integration verifier changed",
    )

    tree = git("rev-parse", "HEAD^{tree}")
    integrated = api(f"commits/{sha}")
    signature = integrated["commit"]["verification"]
    require(
        integrated["sha"] == sha
        and integrated["committer"]["login"] == "web-flow"
        and signature["verified"] is True
        and signature["reason"] == "valid"
        and integrated["commit"]["tree"]["sha"] == tree
        and [parent["sha"] for parent in integrated["parents"]] == parents,
        "integration commit lacks matching GitHub web-flow verification",
    )

    associated = api(f"commits/{sha}/pulls?per_page=2")
    require(isinstance(associated, list), "invalid associated PR response")
    pulls = cast("list[Any]", associated)
    require(
        len(pulls) == 1,
        "integration commit has no unique associated PR",
    )
    number = pulls[0]["number"]
    require(type(number) is int and number > 0, "invalid PR identity")
    pr = api(f"pulls/{number}")
    require(
        pr["number"] == number
        and pr["merged"] is True
        and pr["state"] == "closed"
        and pr["merge_commit_sha"] == sha
        and pr["merged_by"]["login"] == event["sender"]["login"]
        and pr["merged_by"]["id"] == event["sender"]["id"]
        and pr["base"]["sha"] == before
        and pr["base"]["ref"] == "main"
        and pr["head"]["sha"] == head
        and pr["head"]["ref"]
        and all(
            side["repo"]["id"] == repo["id"] and side["repo"]["full_name"] == REPO
            for side in (pr["base"], pr["head"])
        ),
        "PR does not identify this exact GitHub merge, base and head",
    )
    merged_at = timestamp(pr["merged_at"])

    runs = api(
        f"actions/workflows/check.yml/runs?event=pull_request&head_sha={head}&per_page=2"
    )
    require(
        runs["total_count"] == 1 and len(runs["workflow_runs"]) == 1,
        "no unique PR validation run for this head",
    )
    run = runs["workflow_runs"][0]
    run_id = run["id"]
    updated = timestamp(run["updated_at"])
    now = datetime.now(UTC).timestamp()
    earliest = now - 72 * 60 * 60
    require(
        type(run_id) is int
        and run_id > 0
        and run["event"] == "pull_request"
        and run["path"] == WORKFLOW
        and run["head_sha"] == head
        and run["head_branch"] == pr["head"]["ref"]
        and run["repository"]["id"] == repo["id"] == run["head_repository"]["id"]
        and run["run_attempt"] == 1
        and succeeded(run)
        and earliest <= updated <= merged_at <= now,
        "PR workflow attempt is stale or failed to succeed before the merge",
    )
    response = api(f"actions/runs/{run_id}/attempts/1/jobs?per_page=2")
    require(
        response["total_count"] == len(response["jobs"]) == 1,
        "no unique required PR job",
    )
    job = response["jobs"][0]
    job_id = job["id"]
    completed = timestamp(job["completed_at"])
    require(
        type(job_id) is int
        and job_id > 0
        and job["name"] == "check"
        and job["run_id"] == run_id
        and job["head_sha"] == head
        and succeeded(job)
        and earliest <= completed <= updated,
        "required PR job is stale or did not succeed before integration",
    )
    prefix = f"PR {number} checkout "
    markers = [step["name"] for step in job["steps"] if step["name"].startswith(prefix)]
    require(
        len(markers) == 1 and valid_sha(markers[0][len(prefix) :]),
        "PR job did not verify an exact checkout",
    )
    tested_sha = markers[0][len(prefix) :]
    marker = successful_step(job, markers[0])
    full = successful_step(job, FULL_STEP)
    require(
        marker["number"] < full["number"],
        "checkout assertion did not precede the full suite",
    )

    # The Actions job ID identifies its check run. Resolve it on the fixed REST route.
    check = api(f"check-runs/{job_id}")
    require(
        check["id"] == job_id
        and check["name"] == "check"
        and check["app"]["slug"] == "github-actions"
        and check["app"]["id"] == 15368
        and succeeded(check)
        and check["check_suite"]["id"] == run["check_suite_id"]
        and check["head_sha"] in (head, tested_sha)
        and earliest <= timestamp(check["completed_at"]) <= merged_at,
        "required GitHub Actions check run did not succeed before integration",
    )

    tested = api(f"git/commits/{tested_sha}")
    tested_tree = tested["tree"]["sha"]
    require(
        tested["sha"] == tested_sha
        and [parent["sha"] for parent in tested["parents"]] == parents
        and tested_tree == tree,
        "tested merge parents or tree differ from the integration",
    )

    return (
        f"Reuse PostgreSQL integration from PR #{number}, Actions run {run_id}, "
        f"head {head}, "
        f"tested merge {tested_sha}, tested tree {tested_tree}, integrated tree {tree}."
    )


def report(message: str) -> None:
    print(message)
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as summary:
        summary.write(message + "\n")


def main() -> None:
    try:
        event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
        message = verify(event, os.environ["GITHUB_SHA"])
    except Unproven as exc:
        report(f"Full main validation required: {exc}")
        return
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
        HTTPException,
        subprocess.SubprocessError,
    ) as exc:
        report(
            "Full main validation required: GitHub or checkout evidence unavailable "
            f"({type(exc).__name__})"
        )
        return

    report(message)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as output:
        output.write("reuse_db=true\n")


if __name__ == "__main__":
    main()
