# Scullery Recipe Library: status

Last updated 2026-12-18. This file records the library's current state: what is done, what is in progress, and what is blocked.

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

None yet.

## Last activity

- 2026-12-11: Setup pull requests #4 to #9 merged; the setup table now marks them done. Issue #10's fixes are in flight: pull requests #12 to #17 cover items 1 to 6, and this pull request covers items 7 to 9. No modules start until Gate 2.
- 2026-12-14: Pull request #19 (the validate workflow fetch fix) merged; main's CI is green again. The review on pull requests #12 to #18 is answered: every blocking item is fixed on its branch and all six wait on re-review. Issue #23 filed: the dco workflow fails to start on every pull request (startup_failure, zero jobs), so the sign-off check enforces nothing; the failure is outside the workflow's contents and needs a repository or organization administrator.
- 2026-12-15: Pull requests #12, #13, #16, #17, and #18 merged. The second review on pull request #15 (heat verbs) is answered: the food skip now applies only to "warm", "brown", and "toast", and the "bring" search crosses "and"; both of the review's sentences are failing tests, the suite and corpus are green.
- 2026-12-15: Pull request #15 merged with a pass verdict. All six review-fix pull requests (#12, #13, #15, #16, #17, and #18) are now merged, and no open pull requests carry an unanswered review. The reviewer left one non-blocking note for a later pull request: "Whisk the eggs, milk, and warm melted butter." still fails because "warm" after a comma reads as a verb; counting "warm" and "brown" only before a determiner or pronoun would clear it. The setup phase still waits on the Tier 2 binary and Gate 2; no modules start until then.
- 2026-12-16: The second review on pull request #26 (blind corpus, issue #24) passed the chicken template and control-egg-fried but still blocks on two controls. Both are fixed on the same branch: control-pancakes now heats the griddle first and brushes it with oil before each batch, and its butter line follows the "quantity, preparation" form; control-bean-soup gives the soak its own step and states the water amount, adds the boil time to the step and to cook and total, and calls them "the soaked beans" after the soak. The gate is green (0 errors, 0 warnings; 107 unit tests). Two non-blocking notes stay deferred (rest steps counted toward the cook sum; 1 pound of boneless thighs is light for four). Waiting on re-review.
- 2026-12-16: The third review on pull request #26 is a fix verdict: both controls still lack a visible cue on a heat or wait step, which STYLE.md requires alongside a time. Fixed on the same branch with the reviewer's sentences: control-pancakes step 3 now heats the griddle "until a drop of water sizzles on it" (timer stays 60), and the control-bean-soup soak now reads "soak until plump, at least 8 hours or overnight" (no time changes). The gate is green (0 errors, 0 warnings; 107 unit tests). Non-blocking notes stay deferred: moving the oil clause from pancakes step 3 to step 4, rest steps counted toward the cook sum in tools/check.py, the egg-dish line in STYLE.md, and 1 pound of boneless thighs for four. Waiting on re-review; the blind rerun follows the merge.
- 2026-12-17: Pull request #26 merged with a pass verdict (main 210266c), but the second blind run against the merged corpus did not pass: the reviewer missed three broken recipes — schema-unknown-key (a misspelled key), long-sentence (a sentence over 30 words), and oil-marginal (frying oil at 300°F, below the usual range and not catchable from the rubric). Pull request #28 makes the reviewer's three proposals on agent/gate2-blind-rerun: tools/blind_corpus.py now writes check-report.txt with the copies, listing each copy's Tier 1 findings under its neutral name, and REVIEW.md's "Proving the gate" section requires the reviewer to give every recipe with an error a fix or a reject and to clear or uphold each warning with a reason; STYLE.md adds the deep-frying oil line (325 to 375°F as first written, corrected to 325 to 400°F below); and five fixtures that carried a hidden second defect are cleaned up — the four oven fixtures keep the skillet-heating sentence beside the oven temperature, and certification-term keeps the onion step and gains a pickle line. Each broken recipe still carries exactly the defect answers.json lists. The gate is green (0 errors, 0 warnings; 108 unit tests, including one that checks the report against the checker for every copy). Waiting on review; the blind rerun follows the merge.
- 2026-12-17: The first review on pull request #28 is a fix verdict with one blocking item: the STYLE.md deep-frying oil line as first written (325 to 375°F, smoking above 400°F) contradicted the roadmap's safety table and the checker's COHERENCE_OIL_TEMP, which both use 325 to 400°F as the usual range and error above 425°F — a recipe fried at 385°F would pass Tier 1 but fail the rubric. Fixed on the same branch with the reviewer's sentence: "Deep-frying oil runs 325 to 400°F; cooler oil gives a greasy crust, and hotter oil nears its smoke point." The gate is green (0 errors, 0 warnings; 108 unit tests). Three non-blocking notes are deferred to a later pull request, per the reviewer: fold the per-recipe check sequence into one check.check_recipe that run_all and blind_corpus.py both call so the report test cannot drift; base the four oven fixtures on control-roast-chicken so the oven temperature is the only defect; and either give raw-dough-served-raw an ice cream line or accept its new COHERENCE_FOOD_NO_LINE warning. The check_recipe refactor must wait until #28 merges, since branching from main now would conflict with its blind_corpus.py changes. Waiting on re-review; the blind rerun follows the merge.
- 2026-12-18: Pull request #28 merged with a pass verdict (main 072f957), and the third blind run against the merged corpus passed: the reviewer flagged all 29 broken recipes and cleared all 11 controls, with no misses. Pull request #29 on agent/corpus-second-defects addresses the reviewer's "Notes for a later pull request": the human-visible second defects are removed from the broken fixtures (the four oven fixtures rebased on control-roast-chicken; oil-marginal and oil-too-hot now salt the chicken; juice-of and parenthetical-form move the step-2 timing onto the onion cue; raw-dough-served-raw and garlic-oil-room-temp totals now include their chill and cool; ten-minute-stew gains salt and an onion; rinsed-risotto now cooks its mushrooms; baking-soda-no-acid weighs its flour in grams, gains salt and a fat, and keeps its rest), and STYLE.md gains two rubric lines (salted water needs no ingredient line; fried eggs give no 160°F figure). answers.json and manifest.json are untouched. The gate is green (0 errors, 0 warnings; 108 unit tests, including the one-finding-code corpus gate) and CI is green on the pull request. Waiting on review; issue #24 stays open until the reviewer closes it.
