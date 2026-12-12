# CI and the main sentinel

GitHub Actions runs one required job named `check` under strict branch
protection. PR runs assert the exact synthetic merge checkout from
`github.sha` and record it in the name of the successful checkout assertion
step. The full `make check` must succeed on that same attempt. An explicit
Check workflow dispatch runs the full suite on its selected SHA. Main pushes
get independent runs.

Main checks out and asserts the exact pushed SHA, then looks for eligible PR
evidence. Every main run checks authored TOML and the workflow, synchronizes
the locked environment, runs formatting, lint, type and unit checks
(including legacy, rights, audit and catalogue tests), scans full Git history
with Gitleaks and scans the actual `uv.lock` with OSV. With verified reuse,
`make check-main` performs those checks and reuses only the PostgreSQL
integration result. Otherwise `make check` executes once, including the
database suite. Any current-tree check failure fails the job.

Reuse requires a single non-forced, GitHub-verified web-flow merge onto the
previous canonical main tip, with one associated merged same-repository PR
matching the sender, merge SHA, base and second parent. The verifier is loaded
from the previous main tip. Both the workflow and verifier must match the
integrated revision. The verifier uses the fixed canonical GitHub REST route
and a read-only token for repository, Actions and PR metadata. It fetches the
public check run without credentials.

One first-attempt PR run from the expected workflow must have completed
successfully before the merge, within 72 hours of verification. The expected
GitHub Actions check run, the exact checkout assertion and the full suite
step must have succeeded. GitHub commit records must confirm the tested
synthetic merge has the integrated parents and tree. The step summary reports
the reuse evidence or the full-validation reason. Ambiguous, stale, missing
or unavailable evidence takes the full route. Direct pushes, forks, squashes,
rebases, forced updates and validation workflow or verifier changes also take
the full route.

## Rollout

The first PR runs the full suite. Its main run also runs the full suite
because the previous main tip has no verifier. The Director will verify and
measure the first hosted reuse on a second small, substantive same-repository
PR, merged using an ordinary GitHub merge commit. Check the exact head/base
and strict required `check` before merging, then confirm the summary and
completed check at the exact integrated main SHA. Record the Actions run ID,
tested and integrated tree, job duration and step durations. If evidence
does not qualify, record the fallback reason and investigate before claiming
a saving. A manual dispatch always runs the full suite.

The Director handoff baseline is PR3 at 50 s, main at 42 s, and full local CI
at 73.07 s. Hosted reuse timing remains pending.
