# Scullery Recipe Library: status

Last updated 2026-12-11. This file records the library's current state: what is done, what is in progress, and what is blocked.

## Setup phase

The setup phase builds the checks, tests, schemas, and CI before any module recipes are written. No modules start until the Tier 2 binary exists and the reviewer passes the bad-recipe corpus (Gate 2).

| Step | State | Notes |
| --- | --- | --- |
| STATUS.md | done | This file (pull request #4) |
| tools/check.py with Tier 1 and coherence checks | done | Python script with unit tests (pull request #6) |
| tests/bad-recipes/ with answers.json | done | 21 broken recipes, 11 controls, 8 reviewer-judgment fixtures, answers.json (pull request #7) |
| Strict recipe-source and module-source schemas | done | In schemas/, validated with jsonschema 4.26.0 (pull request #5) |
| .github/workflows/validate.yml running Tier 1 | done | Required check; runs Tier 1 and the unit tests (pull request #8) |
| STYLE.md | done | Drawn from the roadmap (pull request #9) |
| REVIEW.md | done | Drawn from the roadmap (pull request #9) |
| Tier 2 binary (tools-vN release) | waiting | Built by Scullery's CI |
| Gate 2 (reviewer passes bad-recipe corpus) | waiting | Requires Tier 2 binary |

## Modules

No modules are in progress. The pilot (Weeknight Basics) starts only after Gate 2.

| Module | State | Recipes | Notes |
| --- | --- | --- | --- |
| Weeknight Basics (pilot) | blocked | 30 | Waiting for Gate 2 |
| All other modules | planned | — | See the roadmap's prioritized module list |

## Needs the maintainer

None yet.

## Needs Scullery

- The validate workflow failed on `main` itself (runs 48877472019, 48871114467): on a push to `main`, `git fetch origin "main:main"` is refused because the runner has `main` checked out. Pull request #19 fixes the step; until it merges, main's CI stays red.

## Last activity

- 2026-12-11: Setup pull requests #4 to #9 merged; the setup table now marks them done. Issue #10's fixes are in flight: pull requests #12 to #17 cover items 1 to 6, and this pull request covers items 7 to 9. No modules start until Gate 2.
