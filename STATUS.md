# Scullery Recipe Library: status

Last updated 2026-12-11. This file records the library's current state: what is done, what is in progress, and what is blocked.

## Setup phase

The setup phase builds the checks, tests, schemas, and CI before any module recipes are written. No modules start until the Tier 2 binary exists and the reviewer passes the bad-recipe corpus (Gate 2).

| Step | State | Notes |
| --- | --- | --- |
| STATUS.md | pull request #4 | This file |
| tools/check.py with Tier 1 and coherence checks | pull request #6 | Python script with 54 unit tests |
| tests/bad-recipes/ with answers.json | pull request #7 | 21 broken recipes, 11 controls, 8 reviewer-judgment fixtures, answers.json |
| Strict recipe-source and module-source schemas | pull request #5 | In schemas/, validated with jsonschema 4.26.0 |
| .github/workflows/validate.yml running Tier 1 | pull request #8 | Required check; runs Tier 1 and the unit tests |
| STYLE.md | pull request #9 | Drafted from the roadmap |
| REVIEW.md | pull request #9 | Drafted from the roadmap |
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

- 2026-12-11: Setup phase complete; six pull requests open (#4 STATUS.md, #5 schemas, #6 check.py, #7 bad-recipe corpus, #8 validate.yml, #9 STYLE.md and REVIEW.md). Waiting for review; no modules start until Gate 2.
