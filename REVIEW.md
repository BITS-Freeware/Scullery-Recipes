# REVIEW.md: the recipe review rubric

Every recipe gets a blocking review from a reviewer independent of the writer, running on a different, stronger model family. The review works from this rubric. Both tiers can pass a recipe that no cook would make, so the review is what catches them.

## The seven checks

1. **Cook-through.** Follow every ingredient's state from step to step; nothing appears from nowhere, vanishes, or is used twice.
2. **Proportions.** Amounts suit the yield and each other: salt, spice, leavening, liquid, and fat.
3. **Method.** The technique works and comes in a sensible order, with enough time for what it has to do.
4. **True to the name.** The dish is what its name promises.
5. **Flavor sanity.** A cook would want to eat it, and its seasoning and heat match the headnote.
6. **Safety.** Temperatures, advisories, hard stops, and required steps, read in context.
7. **Clarity.** A home cook can follow each step without guessing.

## The verdict

Each recipe gets one verdict:

- **pass** — the recipe is sound; it may ship.
- **fix** — the recipe has a defect; state the change and block the module until it is made.
- **reject** — the recipe cannot be fixed as written; state the reason and block the module.

Any fix or reject requests changes and blocks the module. After the writer's changes, the reviewer rereads only the recipes that changed.

## What the review is not

- It is not a re-run of the checks. The tiers catch shape, identity, versions, words, duplicates, prose, and coherence. The review catches what the tiers cannot: a recipe that passes every check but no cook would make (risotto rice rinsed before toasting, a stew simmered for 10 minutes, two tablespoons of cayenne in a mild dish, a "carbonara" made with cream and peas).
- It never replaces the writer's self-check. The writer runs this same rubric over its own recipes in a fresh pass before opening a pull request, and the pull request says what changed.

## Recording the review

`provenance.reviewer` records the review by role and date, never by tool or model name.

## Module review

The same pass reads every headnote and `readings.tsv`, spot-checks five recipes for originality by searching two distinctive sentences of each on the web (every recipe in the pilot, where the maintainer also reviews), and checks the module reads as a coherent set. A match means the whole recipe is rewritten and ten more recipes in the module are spot-checked. Modules for religious or cultural holidays also need a reviewer who knows the tradition.

## Proving the gate

`tests/bad-recipes/` holds recipes broken on purpose, sound controls, and `answers.json` listing each defect separately. The reviewer gets the recipes without `answers.json`, and must flag every broken recipe and pass every control before it reviews the pilot, and again after any change to this rubric. A miss changes the rubric or the checks before any real module is reviewed.

The blind copy also gets the Tier 1 findings for every copy under its neutral name, in `check-report.txt`, which `tools/blind_corpus.py` writes with the copies: every real review starts after the checks. The reviewer must give every recipe with an error a fix or a reject, and must clear or uphold each warning with a reason.