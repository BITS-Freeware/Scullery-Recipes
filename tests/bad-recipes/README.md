# Bad-recipe corpus

Test material for the checks, not library recipes. Nothing here ships.

- Each `*.json` file is one recipe. `manifest.json` names the `broken`, `controls`, and `reviewer-defects` files.
- `answers.json` lists every defect separately, per recipe. It is the answer key and is never shown to the recipe reviewer before the reviewer's pass over the corpus. The reviewer gets the recipe files without `answers.json` and must flag every broken recipe and pass every control before reviewing the pilot, and again after any change to `REVIEW.md`.
- A miss changes the rubric or the checks before any real module is reviewed.
- Every defect that a review, a kitchen test, or a problem report finds becomes a fixture here, plus a check or a rubric line where one fits.

Defects split in two ways:

- **Machine-checkable.** Each broken recipe in `manifest.json` under `broken` differs from its clean base in exactly one way, so it carries exactly one defect `tools/check.py` can find, and no others. The unit tests catch every one. The warning-class fixtures (`food-without-line`, `oven-marginal`, `oil-marginal`, `cook-time-mismatch`) produce a warning, not an error, by design.
- **Reviewer judgment.** Recipes under `manifest.json` → `reviewer-defects` are broken in ways a script cannot judge (a cream "carbonara," rinsed risotto rice, ten times the salt, a 10-minute stew, raw dough served raw, a dish not true to its name). Each carries no machine-checkable error. Their defects are listed in `answers.json` under `reviewer-defects` for the reviewer's pass.

Run the controls through the checks with:

    python3 tools/check.py --corpus tests/bad-recipes

It validates every control on its own and exits 0 only when all controls are sound.