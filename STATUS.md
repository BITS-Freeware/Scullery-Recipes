# Scullery Recipe Library: status

Last updated 2026-12-11. This file records the library's current state: what is done, what is in progress, and what is blocked.

## Setup phase

The setup phase builds the checks, tests, schemas, and CI before any module recipes are written. No modules start until the Tier 2 binary exists and the reviewer passes the bad-recipe corpus (Gate 2).

| Step | State | Notes |
| --- | --- | --- |
| STATUS.md | drafting | This file |
| tools/check.py with Tier 1 and coherence checks | not started | Python script with unit tests |
| tests/bad-recipes/ with answers.json | not started | About 25 broken recipes plus 10 sound controls |
| Strict recipe-source and module-source schemas | not started | In schemas/ |
| .github/workflows/validate.yml running Tier 1 | not started | Required check |
| STYLE.md | not started | Drafted from the roadmap |
| REVIEW.md | not started | Drafted from the roadmap |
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

None yet.

## Last activity

- 2026-12-11: STATUS.md created (agent/setup-status branch).
