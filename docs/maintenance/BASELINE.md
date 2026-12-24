# Maintenance Baseline (60-Day GitHub Actions Snapshot)

Captured on **2026-12-24** from lbliii/milo-cli GitHub Actions history. 711 stored workflow runs were collected, created from 2026-10-25 02:12 UTC (2026-10-24 10:12 PM ET) to 2026-12-21 12:11 UTC (7:11 AM ET); no runs were created between 2026-12-21 and the capture. CI, Benchmarks, and Downstream Chirp Canary runs go back to 2026-10-25; the other workflows start between 2026-12-08 and 2026-12-11. Use this for weekly flaky-test, CI-speed, and tech-debt maintenance.

## 1. CI workflow duration baseline (p50 / p90)

Durations are measured from run startedAt to updatedAt for completed runs with conclusion success or failure.

| Workflow | Event | Sampled (success+failure / all) | Created window (UTC) | Success / Failure / Cancelled | Reruns (attempt > 1) | p50 | p90 |
|---|---|---:|---|---|---:|---:|---:|
| Benchmarks | pull_request | 19/21 | 2026-12-10 .. 2026-12-21 | 19 / 0 / 2 | 0 | 3.9m (234s) | 4.3m (258s) |
| Benchmarks | schedule | 8/8 | 2026-10-25 .. 2026-12-20 | 8 / 0 / 0 | 0 | 3.6m (218s) | 4.2m (251s) |
| CI | pull_request | 79/86 | 2026-12-10 .. 2026-12-21 | 75 / 4 / 7 | 5 | 2.3m (139s) | 3.0m (178s) |
| CI | push | 59/61 | 2026-12-10 .. 2026-12-21 | 57 / 2 / 2 | 0 | 2.2m (133s) | 2.6m (155s) |
| CI | schedule | 8/8 | 2026-10-25 .. 2026-12-20 | 8 / 0 / 0 | 0 | 1.7m (101s) | 2.0m (118s) |
| CI | workflow_dispatch | 10/10 | 2026-12-10 .. 2026-12-10 | 9 / 1 / 0 | 0 | 2.0m (122s) | 4.0m (238s) |
| Changelog Fragment Check | pull_request | 88/93 | 2026-12-08 .. 2026-12-21 | 84 / 4 / 0 | 1 | 0.2m (10s) | 0.4m (22s) |
| Deploy to GitHub Pages | pull_request | 55/56 | 2026-12-13 .. 2026-12-21 | 48 / 7 / 1 | 4 | 1.3m (80s) | 1.9m (113s) |
| Deploy to GitHub Pages | push | 62/62 | 2026-12-08 .. 2026-12-21 | 62 / 0 / 0 | 1 | 1.4m (82s) | 2.2m (134s) |
| Downstream Chirp Canary | pull_request | 5/5 | 2026-12-10 .. 2026-12-13 | 5 / 0 / 0 | 0 | 0.3m (19s) | 0.4m (21s) |
| Downstream Chirp Canary | push | 5/5 | 2026-12-10 .. 2026-12-13 | 5 / 0 / 0 | 0 | 0.3m (18s) | 0.3m (21s) |
| Downstream Chirp Canary | schedule | 7/7 | 2026-10-26 .. 2026-12-21 | 7 / 0 / 0 | 0 | 0.3m (17s) | 0.3m (21s) |
| Downstream Furatena Canary | pull_request | 21/22 | 2026-12-10 .. 2026-12-21 | 21 / 0 / 1 | 0 | 1.5m (90s) | 1.7m (104s) |
| Downstream Furatena Canary | schedule | 2/2 | 2026-12-14 .. 2026-12-21 | 2 / 0 / 0 | 0 | 1.8m (106s) | 1.8m (108s) |
| Downstream Pounce Canary | pull_request | 2/2 | 2026-12-11 .. 2026-12-11 | 2 / 0 / 0 | 0 | 0.2m (14s) | 0.2m (15s) |
| Downstream Pounce Canary | push | 1/1 | 2026-12-11 .. 2026-12-11 | 1 / 0 / 0 | 0 | 0.2m (14s) | 0.2m (14s) |
| Downstream Pounce Canary | schedule | 2/2 | 2026-12-14 .. 2026-12-21 | 2 / 0 / 0 | 0 | 0.3m (16s) | 0.3m (18s) |
| MCP Conformance | pull_request | 63/63 | 2026-12-11 .. 2026-12-21 | 63 / 0 / 0 | 0 | 0.4m (25s) | 0.8m (45s) |
| MCP Conformance | push | 44/44 | 2026-12-11 .. 2026-12-21 | 44 / 0 / 0 | 0 | 0.4m (22s) | 0.6m (38s) |
| MCP Conformance | schedule | 2/2 | 2026-12-13 .. 2026-12-20 | 2 / 0 / 0 | 0 | 0.4m (24s) | 0.5m (29s) |
| Steward network | pull_request | 88/88 | 2026-12-10 .. 2026-12-21 | 88 / 0 / 0 | 0 | 0.2m (12s) | 0.5m (28s) |
| Steward network | push | 60/60 | 2026-12-10 .. 2026-12-21 | 60 / 0 / 0 | 0 | 0.2m (10s) | 0.3m (17s) |
| Upload Python Package | release | 3/3 | 2026-12-10 .. 2026-12-12 | 3 / 0 / 0 | 0 | 0.7m (40s) | 0.8m (46s) |

### CI job durations (successful first-attempt jobs, p50 / p90)

| Job | Sampled | p50 | p90 | max |
|---|---:|---:|---:|---:|
| preflight | 146 | 13s | 15s | 19s |
| Lint & Format | 163 | 24s | 28s | 51s |
| Type Check | 163 | 10s | 14s | 20s |
| Test (Python 3.14t, GIL off, ubuntu-latest) | 155 | 77s | 85s | 94s |
| Test (Python 3.14, GIL on, ubuntu-latest) | 155 | 65s | 69s | 74s |
| Test (Python 3.14t, GIL off, macos-latest) | 145 | 110s | 126s | 154s |

The macOS free-threaded test job is the long pole of CI.

## 2. Flaky-test and flaky-job inventory

### Rerun-passed runs (attempt > 1, final conclusion success)

- CI pull_request 50169220700 (2026-12-17), 49676602530 (2026-12-15), 49316814183 (2026-12-14), 48631763049 (2026-12-10): Test (Python 3.14t, GIL off, macos-latest) failed on attempt 1 in tests/test_effects.py::TestTakeLatestEffect (test_take_latest_cancels_previous) and passed on rerun.
- CI pull_request 48794849523 (2026-12-11): rerun with no failed job recorded on attempt 1.
- Deploy to GitHub Pages 49676602565, 49661419578, 49596881034 (pull_request, 2026-12-15): build failed on attempt 1 and passed on rerun. 49646329496 (push, 2026-12-15) was rerun to success.

### Failures that were not flakes

- CI main push 48878312144 (2026-12-11): macos-latest test_take_latest_single_action_completes, assert [] == ['only'].
- CI pull_request 49835846855 (2026-12-16): macos-latest test_take_latest_cancels_previous, assert ['first'] == ['third'].
- CI pull_request 50662667045 (2026-12-20): tests/docs/test_migration.py on all three test jobs (branch content).
- CI pull_request 48789848416 (2026-12-11): Kida App token step, "Not Found" for the app installation.
- CI preflight 48627975072 (main push), 48628185244 (pull_request), 48628183035 (workflow_dispatch), all 2026-12-10: internal-import ratchet, new private import milo._jsonrpc._client_progress_token.
- Changelog Fragment Check 48608756556, 48619386273, 48988340912, 50709498958: PR changes src/ without a changelog.d fragment.
- Deploy to GitHub Pages pull_request 49631447400, 49853796150, 50180745667, 50634728305, 50638649918, 50685152499: "No solution found when resolving dependencies" (isolated Furatena publisher). 50634960791: theme screenshot check, "Locator expected to be visible".

### Top candidates

1. **tests/test_effects.py::TestTakeLatestEffect** on Test (Python 3.14t, GIL off, macos-latest): four rerun-passed failures plus two unrecovered failures between 2026-12-10 and 2026-12-17. Timing-sensitive effect cancellation.
2. **Deploy to GitHub Pages build**: dependency resolution of the isolated Furatena publisher on docs-upgrade branches, and build reruns on 2026-12-15.
3. **Changelog Fragment Check**: policy failures, not flakes, but they account for 4 of its failures.

## 3. CI parity (pull request vs push to main)

- .github/workflows/ci.yml (CI) runs on push to main and pull_request targeting main with the same jobs: preflight, Lint & Format, Type Check, and Test (3.14t GIL off on ubuntu and macos, 3.14 GIL on ubuntu). It also runs weekly on schedule and on workflow_dispatch.
- MCP Conformance, Deploy to GitHub Pages, and Steward network run on both pull requests and pushes to main (Steward network runs on pull requests to any branch). Changelog Fragment Check runs only on pull requests.
- Downstream Furatena Canary (advisory, continue-on-error) runs on pull requests that touch src/milo/**, pyproject.toml, Makefile, or its own files, and weekly. Downstream Chirp Canary and Downstream Pounce Canary run only when their own workflow, Makefile, canary script, canary tests, or canary docs change, plus weekly and workflow_dispatch; a pull request that changes only src/milo does not run them.
- Benchmarks runs on pull requests that touch src/**, benchmarks/**, or pyproject.toml, and weekly.
- The only ruleset on main is "Copilot review for default branch" (id 14919937, active): it blocks deletion and non-fast-forward pushes and enables Copilot code review. It does not require pull requests or status checks, and classic branch protection is not enabled.
- **Recommendation:** consider running the Chirp and Pounce downstream canaries on pull requests that change src/milo/**, as the Furatena canary already does. Consider requiring pull requests and CI status checks on main. TODO(lawrence): decide whether downstream canaries should run on src/milo pull requests and whether CI checks should be required on main.
