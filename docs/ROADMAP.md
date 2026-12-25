# Scullery Recipe Library: roadmap for free recipe modules

Last updated 2026-12-11. This is the plan for building the library; the library's own rules for contributors will live in `STYLE.md` and `CONTRIBUTING.md`.

## Summary

Scullery gets a free, open recipe library: original recipes grouped into themed modules, built in the public `BITS-Freeware/Scullery-Recipes` repository and installed in the app as signed `.scullery` collection files. The target is 114 modules and about 3,500 recipes in four waves, starting with a 30-recipe pilot. This revision reflects an independent technical review and a legal review, both on 2026-12-10, and the maintainer's approval of the decisions below.

**What exists today (2026-12-10).** Scullery ships no recipes: the app opens on an empty library, and scullery.cc serves no site yet. The collection machinery works for one-off files: the signed `.scullery` format (`docs/modules.md`, decision 0024), `recipe-cli collection keygen|create|sign|validate`, and a Collections screen that installs, updates, and removes collections (decision 0030). The only recipes in the repository are test material. This repository was created on 2026-12-10.

**What has to change in Scullery before the first module ships.** The review found five gaps in today's code that a public library would hit:

1. `minTaxonomyVersion` is hardcoded to 1 and never checked, so a module written against a newer ingredient tree installs on an older app and shows "Couldn't check."
2. The heavy checks (parser, trees, diet, scaling) run only in Swift in the private repository, so the public repository's CI can't enforce them.
3. The ingredient tree counts a line as read when any word matches, so "Sichuan peppercorn" reads as black pepper and allergen lists can miss soy.
4. Diet tags are designed as suggestions a cook confirms, never as a publisher's claims (decisions 0043 and 0055).
5. The installer protects a cook's edits and deletions only while a registry record exists, purges instead of soft-deleting, and lets any trusted key take over a module ID.

Each has a fix in the sections below, scheduled before the pilot or Wave 1.

**What the legal review added.** CC0 stays, with a named affirmer, a trademark notice, and separate terms for code, the name, and the signing keys. Before anything goes public the library also needs a complaint path, a `rawOrUndercooked` advisory class, more excluded techniques and brand names, derived (not certified) allergen wording, and fixed disclaimer text. Scullery Privacy Policy 1.1.0 must be live before scullery.cc serves library pages or a catalog-fetching build reaches testers.

**Decisions (approved by the maintainer 2026-12-10).**

| # | Decision | Approved |
| --- | --- | --- |
| 1 | Create the public repository | Done 2026-12-10 |
| 2 | License for recipe text | CC0 1.0 for `modules/`, with a trademark notice for the Scullery names; tools, schemas, and site code under MIT (confirmed by legal review) |
| 3 | Amend Scullery's roadmap, which listed public recipe pages as out of scope | Yes: the official library and its static pages become in scope; cooks sharing their own recipes is a separate, later feature |
| 4 | Who hosts scullery.cc/library | Cloudflare Pages, deployed by a release workflow |
| 5 | Signing keys | A release key in the release Mac's Keychain with an offline backup, plus a second, cold key compiled into the app from day one for revocation |
| 6 | The "Michelin Favorites" name | Rename to "Fine Dining at Home"; no Michelin name or star imagery anywhere |
| 7 | Photos in the first waves | None; original photography later as its own track |
| 8 | Publish a Linux check binary built from private Scullery code, so the public CI enforces the app's own checks | Yes; it embeds only the trees and checks the app already ships |
| 9 | Merge authority in the library repository | The maintainer approves the pilot; afterwards the review session reviews every recipe, approves each module, and squash-merges on green. The writer never merges or approves (amended 2026-12-11) |
| 10 | Who kitchen-tests recipes | The maintainer's household and beta testers, on a sample per module (see Testing) |

## Where things live

Recipe sources live in the public `BITS-Freeware/Scullery-Recipes`; the format, the checks, and the app stay in the private `Bristlecone-IT-Services/Scullery`.

| Repository | Holds | Visibility |
| --- | --- | --- |
| `BITS-Freeware/Scullery-Recipes` | Module sources, the style guide, the source-shape schemas, `tools/check.py`, the site builder, `STATUS.md` (module status), release notes | Public |
| `Bristlecone-IT-Services/Scullery` | `RecipeCore`, `RecipeModules`, `recipe-cli` (adds `library check`, `library build`, `library catalog`), the safety table, the release workflow, the app's library screens | Private |
| The release Mac and an offline backup | The release signing key (Keychain, backed up offline) and the cold revocation key (offline only) | Never in a repository |

**Layout of the public repository.**

```
README.md               what the library is, how to install a module, "Safety and allergens," "Report a problem"
CLAUDE.md               short rules for AI agent sessions
STYLE.md                the writing standard, with the banned-forms, deny, and allow lists
REVIEW.md               the recipe review rubric: seven checks and the pass, fix, or reject verdict
CONTRIBUTING.md         CC0 and MIT terms, DCO sign-off, originality pledge, review rules, how to run the checks
STATUS.md               every module's state: planned, drafting, in review, merged, released, tested
LICENSE                 CC0 1.0 for modules/, with the named affirmer; says what it doesn't cover
LICENSE-CODE            MIT (tools/, schemas/, site/)
TRADEMARKS.md           the trademark notice; the name, logo, icon, and signing keys are not licensed
overlaps.json           deliberate repeats of a dish across modules, each with a reason
schemas/                module-source and recipe-source schemas: strict, known keys plus provenance
modules/<slug>/
  module.json           id, version, title, description, languages, authors, license, attribution, minTaxonomyVersion, excludes
  recipes/<recipe-id>.json   one recipe per file, recipe-v1 shape plus provenance, pretty-printed
  CHANGELOG.md
tools/
  check.py              prose, identity, version-bump, source-shape, and coherence checks
  dco_check.py          the dco check: sign-off for outside contributors, the company's accounts exempt
  build_site.py         scullery.cc pages from modules/ and the release report
tests/
  bad-recipes/          recipes broken on purpose, sound controls, and answers.json listing each defect
  test_check.py         unit tests for every check in check.py
  test_dco_check.py     unit tests for dco_check.py
site/                   templates, the Legal and safety page, and the shared footer
.github/
  workflows/validate.yml    required check: check.py plus the pinned Scullery check binary
  workflows/dco.yml         required check: outside contributors' commits carry a Signed-off-by line
  dco-accounts.json         the company's accounts the dco check exempts, by account ID
  workflows/site.yml        builds the site as a downloadable artifact; never deploys
  pull_request_template.md  originality pledge checkbox and AI-tool question
  ISSUE_TEMPLATE/recipe-problem.yml   "Report a problem with a recipe"
```

One file per recipe keeps pull requests reviewable; the builder generates each module's `recipes.jsonl`. Recipe IDs are chosen by hand (`sauerbraten`, `kasespatzle`), checked as unique, and frozen once released, because the app derives each library ID from the module ID and the recipe ID.

## Module format and schema

A built module is a format-version-1 `.scullery` file as `docs/modules.md` defines it; the format needs no change. The source files, the installer, and the checks do: every word a module writes must be read correctly by the app's shipped trees, and the app must refuse a module its trees can't read.

**Source manifest (`module.json`).** It follows the repository's own `module-source` schema, which mirrors `ModuleWriter.Metadata`. The published manifest schema can't validate sources, because it requires `formatVersion`, `contents`, and `integrity`, which only the builder writes.

| Field | Library value |
| --- | --- |
| `id` | `cc.scullery.library.<slug>`, such as `cc.scullery.library.german-classics`. Never changes; the prefix is reserved for the library key |
| `version` | Semantic: patch for wording fixes, minor for added recipes, major for removed recipes. A released version is never changed or re-signed |
| `title`, `description` | Plain English, no trademarks. The description says the recipes are AI-drafted and names how many are kitchen-tested |
| `languages`, `authors`, `publisher` | `["en"]`; `["Scullery Recipe Library"]`; `Bristlecone IT Services` |
| `license`, `attribution`, `homepage` | `CC0-1.0`; `Scullery Recipe Library (scullery.cc)`; `https://scullery.cc/library/<slug>` |
| `minTaxonomyVersion` | Computed by `library check`: the ingredient tree version the module's lines need |
| `excludes` | Optional module-wide rules Tier 2 enforces, such as `pork`, `alcohol`, or `meat-with-dairy` for a holiday table |

**`minTaxonomyVersion` must work before the pilot.** Today `ModuleWriter` hardcodes it to 1 (`ModuleWriter.swift:121`), `Metadata` has no such field, and the installer never reads it. Scullery adds the field, and the installer refuses a module whose value is above the bundled ingredient tree's, with "Update Scullery to install this." A module is released only after an App Store build carrying that tree version is live, and the catalog's minimum app version is derived from it.

**Recipe fields (`recipe-v1`, decoded by `ModuleRecipeCodec`).**

| Field | Rule |
| --- | --- |
| `title` | The dish's common name, with the native name when it differs ("Cheese Spaetzle (Käsespätzle)") |
| `summary` | An original headnote: what the dish is and why the method works. An origin or history claim needs a source in `provenance`, or it is left out |
| `yield` | `{"amount":"4","unit":"servings"}`, or a count for baking ("24", "cookies") |
| `times` | Whole seconds; `total` is at least `prep` + `cook` and includes resting, rising, or marinating |
| `ingredientSections` | Named sections when a dish has parts; each line has `text` plus `amount`, `amountHigh`, `unit`, `item`, `preparation`, `note`, `optional`, `toTaste` |
| `stepSections` | Short imperative steps; each timer matches a duration in the step's text |
| `cuisine` | One name that resolves to a single cuisine-tree node, the most specific that fits ("Swabian", not "European") |
| `categories` | Courses from the standard course list only, which moves from the app target into RecipeCore so the checks can read it |
| `tags` | From the library vocabulary: method, occasion, season, effort, the four allowed diet tags (below), and "Kitchen-tested" (only when a person cooked the recipe as written) |
| `notes` | Original tips, make-ahead and storage notes, variations |
| `attribution`, `sourceURL` | `Scullery Recipe Library`; the recipe's page on scullery.cc |
| `provenance` | Source files only: written date, writer, sources for facts, kitchen-tested yes or no with tester and date, reviewer, and any `rawOrUndercooked` class. The builder strips it, except the safety class, which becomes the advisory |

`recipe-v1` allows unknown keys, so a typo such as `preperation` would pass it and vanish. The repository's `recipe-source` schema is strict instead: the known keys plus `provenance`, nothing else.

**How each Scullery system reads a library recipe.**

- **Facets.** The app stores words and resolves them at read time (decision 0040). A cuisine that falls through to a `custom:` key fails the check.
- **Ingredient tree, read strictly.** Today a line counts as read when any node matches and leftover words are dropped (`IngredientTaxonomy.swift:351`). `library check` runs a strict mode: a line with leftover non-filler words fails unless Scullery allow-lists the phrase. It writes `readings.tsv` (line, nodes, leftover words) for the reviewer. A probe of 152 ingredients the planned modules need found 66 missing from the tree (quark, sauerkraut, hominy, epazote, galangal, gochugaru, okra, cassava, and more), so each wave starts with a tree expansion (see Milestones).
- **Allergen table.** Modules declare no allergens. Recipe pages and the app derive the list from the nine-class table (decision 0048) in the reviewed wording: "Allergens in these ingredients: Milk, Wheat. From the ingredient list only. Packaged foods can contain other allergens, so read every label." When none are found: "None of the nine major food allergens is in the ingredient list. Packaged foods can contain other allergens, so read every label." Never a bare "Contains:", which mirrors the FDA's packaged-food label, and nothing says "free from" or "safe." Classes from the tree's `mayContain` edges show only in wording that passes legal review with the final files.
- **Diet tags.** Decisions 0043 and 0055 make diets suggestions a cook confirms. A new decision record amends them for publisher tags: a library recipe may carry Vegetarian, Vegan, Pescatarian, or Pork-free only when `Diet.suggestions` includes it with optional lines counted (`IngredientCheck` skips optional lines today, so a "Vegan" recipe with optional Parmesan would pass). Hidden animal ingredients must count: Parmigiano Reggiano (animal rennet), Worcestershire sauce (anchovy), gelatin, fish sauce, and lard are not vegetarian. Scullery adds any `contains` edges the tree lacks, with cases in the exclusion corpus, so `Diet.suggestions` and the check both know. Dairy-free, Egg-free, Nut-free, and Shellfish-free are not shipped as tags until legal review approves wording.
- **Document schema.** Library documents are schema version 4 (`DocumentSchema.current`); the installer maps recipe-v1 into the current shape, so modules carry no document schema version.

**Left out on purpose.** Nutrition needs a food database with a named permissive source (Scullery's roadmap); USDA FoodData Central (public domain) is the candidate for a later decision. Photos wait for their own track. The reserved entries `data/ingredients.jsonl`, `data/taxonomy.json`, and `data/tags.json` stay unused.

## Licensing, originality, and naming

Every recipe is written fresh for the library, dedicated to the public domain under CC0 1.0, and named without anyone else's trademark. Reviewed by counsel on 2026-12-10. `LICENSE`, `CONTRIBUTING.md`, the issue form, the Legal and safety page, and the disclaimer text change only after legal review, and counsel checks the final files before the first release.

**What the law leaves open.** The U.S. Copyright Office says "a mere listing of ingredients or contents, or a simple set of directions, is uncopyrightable," but a recipe that creatively explains how or why may be protected ([Circular 33](https://www.copyright.gov/circs/circ33.pdf)). A traditional Sauerbraten is free to write; a cookbook author's headnote, step wording, or distinctive variation is not.

**Why CC0.** The Copyright Office concluded on 2025-01-29 that AI output is protected only where a human determined enough of its expressive content ([Copyright Office, Part 2](https://copyright.gov/newsnet/2025/1060.html)). Human selection and editing may still give a thin copyright, and an EU database right may exist. CC0 waives whatever exists and falls back to a license for anything it can't waive; CC BY would claim rights the library may not hold.

- **The dedication**, in `LICENSE` and the README: "To the extent possible under law, Bristlecone IT Services, LLC has waived all copyright and related or neighboring rights to the recipes and module text in modules/. This work is published from: United States."
- **Each part has its own terms.** `modules/` is CC0. `tools/`, `schemas/`, and `site/` code are MIT. The Scullery name, logo, app icon, and the library signing keys are not licensed, so a fork can't sign as the library. Future photos are not licensed until a photo policy says otherwise.
- **Trademark notice** (`TRADEMARKS.md` and the Legal and safety page): "Scullery and Scullery Recipe Library are trademarks of Bristlecone IT Services, LLC. CC0 doesn't cover them. You may say a recipe came from the Scullery Recipe Library. Please don't call a changed copy or another collection the Scullery Recipe Library, or suggest that we endorse it." Use ™, never ®; the marks aren't registered. A USPTO knockout search for "Scullery" in Classes 9 and 42 runs before the site launches.
- **Attribution is a request**, never a condition: the app's attribution field and the README's "credit appreciated" stay, and nothing reads as a CC BY requirement.

**Rules for every recipe.**

1. **Write, don't adapt.** The agent drafts from general knowledge of the dish. It never opens a specific published recipe and rewrites it, never pastes or closely paraphrases, and never writes "adapted from."
2. **No author-identified recipes, even unnamed.** Some dishes exist mainly as one author's published recipe (a newspaper's famous no-knead bread, a chef's "perfect" roast). Leave those out, or write the generic traditional dish with its own method and words, because training data can reproduce popular recipe text nearly word for word.
3. **Facts may be researched.** Traditional ingredients, history, and food-safety temperatures are facts. Government sources (USDA FSIS, FDA) are preferred, and each source goes in `provenance`.
4. **No brands, people, shows, or events.** The deny list in `STYLE.md`, each with its generic replacement, starts with: Michelin; Crock-Pot and Instant Pot (slow cooker, electric pressure cooker); Microplane (fine rasp grater); Bundt (fluted tube pan; "fluted tube cake" in titles); KitchenAid, Vitamix, Cuisinart, Pyrex, Ziploc, Saran (stand mixer, blender, food processor, glass baking dish, zip-top bag, plastic wrap); Nutella, Velveeta, Ro-Tel, Bisquick, Cool Whip, Crisco, Jell-O, Old Bay, Tabasco, Kahlúa; Oreo, Rice Krispies, Fritos ("corn chip pie"), Tater Tots, Spam; brands in dish names (cola-glazed ham, soda-braised ribs, stout beef stew); Super Bowl and March Madness; Top Chef, Iron Chef, Barefoot Contessa, Food Network, Chef's Table; Whole30 and Weight Watchers. No "copycat" recipes of chain dishes.
5. **Traditional names are fine.** An allow list covers dish names that carry a person's or place's name: Caesar salad, beef Stroganoff, pavlova, Beef Wellington, Peach Melba, chicken cordon bleu.
6. **Protected names name only the real product.** Parmigiano Reggiano, Champagne, Roquefort, or Prosciutto di Parma appear only when the recipe calls for that product, with a generic option ("or another aged hard cheese"); a substitute never takes the protected name.
7. **No certification terms.** No recipe is labeled "kosher" or "halal"; holiday modules describe dishes as traditional for the holiday.
8. **A match means rework.** If a spot-check sentence matches published text, the whole recipe is rewritten and ten more recipes in the module are spot-checked. Every recipe in the pilot is spot-checked.

**Outside contributions.** DCO 1.1 plus an originality pledge is enough; no contributor agreement. `CONTRIBUTING.md` says that opening a pull request dedicates a recipe contribution under CC0 1.0 and licenses code under MIT, that the Signed-off-by line certifies the DCO for that, that the work is the contributor's own writing and not copied or closely paraphrased from a cookbook, website, video, or package, and that no photos are accepted yet. The pull request template repeats the pledge as a checkbox and asks whether an AI tool was used (allowed if the pledge holds). A DCO check is a required status, and whoever merges writes the squash commit message with every Signed-off-by trailer kept, since the repository's default squash body is blank. Commits from Bristlecone IT Services, LLC's own accounts (the maintainer's and the writer's) carry no sign-off, because the company publishes that work itself under the same CC0 1.0 and MIT terms. The `dco` check exempts a pull request only by the authenticated GitHub account: the account that opened it and every commit's author account must be on an allow-list of the company's own accounts (`.github/dco-accounts.json`, matched by account ID). Commits by the maintainer's coding assistant count as the maintainer's only inside a pull request a company account opened; that account never exempts a pull request it opens itself. A pull request from anyone else needs a sign-off on every commit, even if a commit claims a maintainer's name or address. `CONTRIBUTING.md` carries the reviewed "Sign-off" wording.

**Complaints and corrections** (required before the first public release).

- A GitHub issue form, "Report a problem with a recipe," with types (copied or too close to another work; trademark or name; food-safety error; allergen error; other) and fields for the recipe link, what it resembles, and the reporter's relationship to it (author, rights holder, or reader).
- For people without GitHub, the form says: "Issues are public. For a private report, write to Bristlecone IT Services, LLC, PO Box 296, Townsend, TN 37882." That is the Privacy Policy's postal-only contact; no email address is published.
- "Report a problem" is linked from the README, every site page's footer, and the app's library module page.
- Acknowledge within 5 business days. A credible copying or trademark claim is taken down at once while it's looked into: the recipe leaves `main` and the site, and a patch release ships. A food-safety or allergen error gets a patch release within 2 business days. Legal claims go to counsel. No DMCA agent is needed, since the library publishes its own content; a notice filed with GitHub is handled the same way.

**The "Michelin Favorites" name.** Michelin is a registered trademark, and its guide and stars are the brand. A free module called "Michelin Favorites" would read as endorsed by Michelin. The module is **Fine Dining at Home**: classic restaurant techniques and dishes, with no Michelin name, star imagery, or restaurant credits anywhere, including the website and the store listing. "Get Scullery" uses Apple's official "Download on the App Store" badge, unmodified. A future Jigger drinks library needs its own legal review first, because cocktail names carry registered marks.

## Writing standard

A library recipe should cook right the first time for a home cook with ordinary equipment, read cleanly in cook mode, and scale and convert correctly in the app. Nobody will have cooked most recipes when they ship, so the standard leans on fixed forms the checks can verify. `STYLE.md` holds the full standard; these are its rules.

**Voice.** US English, plain words, imperative steps ("Brown the onions"), sentences under 25 words, the serial comma. Headnotes say what the dish is and why the method works, with no filler ("delicious," "easy") and no invented history. English only for now; native dish names appear in titles, and the cuisine tree already knows German names for later localization.

**Ingredient lines.** Scullery's parser is a heuristic, so the library writes one fixed grammar it reads reliably: `AMOUNT UNIT ITEM, PREPARATION`, item in lowercase, one ingredient per line, in the order used.

| `text` | `amount` | `unit` | `item` | `preparation` |
| --- | --- | --- | --- | --- |
| 2 tablespoons unsalted butter, softened | 2 | tbsp | unsalted butter | softened |
| 500 g bread flour | 500 | g | bread flour |  |
| 1 to 2 jalapeños, seeded and minced | 1 (`amountHigh` 2) |  | jalapeños | seeded and minced |
| 14.5 ounces canned diced tomatoes | 14.5 | ozm | canned diced tomatoes |  |
| 1 lemon, juiced | 1 |  | lemon | juiced |
| flaky salt, to taste |  |  | flaky salt | (`toTaste`) |

Banned forms: parenthetical equivalents ("1 (14-ounce) can"), because they become unscaled notes; "juice of" and "zest of" phrasings; units on whole items ("2 piece eggs"). Preparation words come from the parser's own list. Tier 2 requires the parsed amount, unit, and resolved nodes to match the stored fields; any other difference is a warning for the reviewer.

**Units.** Everyday cooking uses US cups and spoons; the app converts for metric cooks. Baking and bread weigh dry ingredients in grams. Weight in ounces is `ozm`; `oz` is the fluid ounce, and the checks flag `oz` on a solid. Oven temperatures read "375°F (190°C)," Fahrenheit first, because the app's temperature reader takes the first one in a step; pan sizes are in inches and centimeters. Units come only from the app's unit catalog.

**Steps.** One stage of work per step, three sentences at most. Every step that heats or waits gives a cue a cook can see, smell, or measure, plus a time ("until deep golden, 8 to 10 minutes"); the timer uses the lower bound, so the cook checks early. When a step uses part of a line, it repeats the line's unit ("add 1 cup of the stock"), because the app scales an amount in a step only when it matches a line's unit.

**Food safety.** Scullery keeps a safety table keyed by ingredient-tree nodes (poultry 165°F, ground meat 160°F, whole cuts of beef, pork, and lamb 145°F with a 3-minute rest, fish 145°F, egg dishes 160°F). Tier 2 requires the matching number in a step for every recipe with one of those nodes. The one way around it is the `rawOrUndercooked` class, which the reviewer confirms for each recipe. A fried, poached, or boiled egg cooked until the white and yolk are firm needs no 160°F figure; that cue is the USDA's own. A whole egg served with a runny or soft yolk (sunny-side up, over easy, soft-boiled, or soft-poached) takes the `rawOrUndercooked` class, and its advisory adds "Pasteurized eggs lower the risk." The 160°F figure is for mixed egg dishes such as quiche, custard, and casseroles.

- **Which dishes.** Tartare, carpaccio, ceviche, gravlax, crudo and poke, carbonara, Caesar dressing, mayonnaise, tiramisù, mousse, runny-yolk eggs, and duck breast or burgers served below the USDA minimum. Without the class, such a dish is left out.
- **The advisory**, shown above the steps in the app and on the site (the reviewed text): "This dish uses raw or undercooked eggs, meat, or fish. Eating raw or undercooked eggs, meat, poultry, or seafood may increase your risk of foodborne illness, especially for young children, older adults, pregnant people, and anyone with a weakened immune system." The first sentence is adapted to the dish. Egg dishes add "Pasteurized eggs lower the risk."
- **Raw or cured fish** also says to "use fish sold for eating raw (previously frozen to kill parasites)," because acid (ceviche) and salt curing (gravlax) don't make raw fish safe.

Hard stops the checks reject outright: water-bath or pressure canning; nitrite curing; raw milk; foraged wild mushrooms; garlic, herbs, or chiles kept in oil at room temperature; stuffing cooked inside whole poultry below 165°F; bitter cassava without the soaking and cooking it needs. Required steps:

- **Infused oils and confits** (chili oil, garlic confit, some chimichurri and pesto) are stored in the refrigerator and used within 4 days, or frozen.
- **Dried red kidney beans** are soaked and boiled hard before any slow cooking, per FDA guidance.
- **Raw flour and raw dough** are never served uncooked; an "edible dough" recipe uses flour sold as heat-treated, never flour treated at home.
- **Honey** carries "not for babies under 1 year old" wherever it appears, in Family Favorites especially.
- **Make-ahead notes** follow the 2-hour cooling rule, with shallow containers for rice and big batches.

Sous vide below USDA temperatures, deep-fried whole turkey, and room-temperature fermentation (kimchi, sauerkraut, injera, dosa batter) go to the maintainer before any recipe is written; Sous Vide, Smoking, and fermented recipes otherwise wait until a human food-safety reviewer exists.

**Scope.** Food only: drinks beyond coffee, tea, and non-alcoholic basics belong to Jigger, the home bar app. Four servings by default. No health or weight claims ("healthy," "low-carb") until the library has nutrition data.

**Testing and disclosure.** Every recipe starts with `provenance.kitchenTested: false`. "Kitchen-tested" is used only when a person cooked the recipe as written, and `provenance` records who tested it and on what date; the app and site both show the mark. The README, each module's description, and the site say the recipes were written for the library with help from AI tools and reviewed by people, and which are kitchen-tested. Testing every recipe would take years (3,500 recipes at three a day is over three years), so each module gets a tested sample of five recipes; if more than one in ten tested recipes needs a fix beyond wording, the wave pauses and the standard is fixed first. Starter modules offered in the app's onboarding are fully tested before the first public release.

**Disclaimer text.** Counsel drafted it, and it is pasted as written; changes need legal review first.

README, "Safety and allergens":

> These recipes are free and provided as-is, without warranty of any kind (see LICENSE). They were written for this library with help from AI tools and reviewed by people. Not every recipe has been cooked as written. A recipe someone has cooked and confirmed carries a Kitchen-tested mark.
>
> Cook with care. Where a recipe gives a safe internal temperature, check it with a food thermometer, and follow the instructions for your own appliances.
>
> Allergen lists are generated from each recipe's ingredient list. They cover only the nine major food allergens named by the U.S. Food and Drug Administration. They can miss an allergen in a packaged ingredient or from cross-contact, and they never mean a dish is free from an allergen or safe for anyone. If you cook for someone with a food allergy, read every label.
>
> Nothing here is medical, dietary, or nutrition advice.

Site footer, every page: "Free recipes, provided as-is. Allergens come from the ingredient list only, so check every label. Not kitchen-tested unless marked. Not medical or nutrition advice. Legal and safety · Privacy · Report a problem"

App, Recipe Library screen and module page, before Install: "Recipes in the Scullery Recipe Library are free and provided as-is. Allergens shown come from each ingredient list and may be incomplete, so check labels. Recipes without the Kitchen-tested mark haven't been cooked as written yet."

## Quality checks and CI

Two required checks gate every pull request, from the agent or anyone else: `dco`, which fails an outside contributor's commit without a Signed-off-by line, and `validate`, which runs two tiers: a Python script for prose, identity, and source shape, and a Linux binary built from Scullery's own code for everything the app reads. Because the app's code and trees do the checking, nothing in the public repository can drift from what the app ships.

**Tier 1: `tools/check.py`** (Python standard library plus a pinned `jsonschema`).

| Area | Fails the build when |
| --- | --- |
| Source shape | A recipe or `module.json` breaks the strict `recipe-source` or `module-source` schema (unknown keys included) |
| Identity | A recipe ID repeats in the library, a file name differs from its ID, or a released ID disappears without a major version |
| Versions | A module's content changes without a version bump, or a released version's content changes at all |
| Words | A title, headnote, step, or line hits the deny list (brands, appliances, shows, events, diet programs), banned filler, or a certification term ("kosher," "halal"), unless the allow list covers it; a line uses a banned form |
| Duplicates | Two recipes share a normalized title, or their ingredient sets overlap by more than 80%, unless `overlaps.json` lists the pair with a reason |
| Prose | A step over three sentences, a sentence over 30 words, or a missing headnote, yield, or time |

**Coherence checks** (also in `check.py`, each with unit tests, so they run before the Tier 2 binary exists). They catch recipes that are well formed but don't hang together.

| Check | Result |
| --- | --- |
| Every ingredient line is used in some step, by its item or by its section's name ("the sauce") | Error |
| Every ingredient section is used | Error |
| A step uses a food with no line, no pantry exception (water, ice), and no earlier step's product | Warning the reviewer must clear |
| Each timer equals the lower bound of the time in its step | Error |
| `total` is at least `prep` + `cook` | Error |
| Step durations add up to within 25% of `cook` (resting and marinating count toward `total`, not `cook`) | Warning |
| Every °C is within 3° of its °F | Error |
| Oven from 200 to 550°F, frying oil from 325 to 400°F | Warning outside those; error for an oven below 150°F or above 550°F, or oil above 425°F |
| Every step that heats names a temperature or a heat level | Error |

**Tier 2: `scullery-library-check`**, a Linux build of `recipe-cli library check` from private Scullery. Scullery's CI builds it on each release of the checks and attaches it to a `tools-vN` release of the public repository; `validate.yml` downloads it pinned by SHA-256. It embeds the trees and tables the app ships, and nothing else (decision 8).

- Decodes every recipe with `ModuleRecipeCodec`, the installer's own codec.
- Re-parses each line's `text` with `IngredientParser`; amount, unit, and resolved nodes must match the stored fields.
- Reads every line strictly: leftover non-filler words fail unless allow-listed, and `readings.tsv` lists each line's nodes and leftovers.
- Resolves each cuisine and fails on a `custom:` result; checks courses against the course list, now in RecipeCore.
- Confirms the four allowed diet tags with `Diet.suggestions`, optional lines counted and hidden animal ingredients (rennet, anchovy, gelatin, fish sauce, lard) included, and enforces the module's `excludes`.
- Applies the safety table, the `rawOrUndercooked` class and its advisory, the hard stops, and the required steps (infused oils, kidney beans, raw dough, honey).
- Checks ratios with the unit catalog's densities: baking ratios (leavening, yeast, salt, and liquid per 100 g of flour) outside their ranges are errors; salt above 0.75 teaspoon per serving and a yield outside 1 to 24 apply only to `servings` and warn.
- Scales every recipe to half and double and fails on a zero, negative, or absurd amount.
- Fails a step whose partial use ("1 cup of the stock") exceeds its line, converting units where needed, and reruns the food-without-a-line check against the ingredient tree instead of a word list.
- Computes `minTaxonomyVersion`, builds the module with `ModuleWriter.archive(metadata:recipePayloads:)`, and verifies it with `CollectionInstaller.verify`.
- Writes `report.json` with each recipe's allergen classes and safety advisory for the website.

The writer runs the same binary before opening a pull request.

**Recipe review (Tier 3).** Both tiers can pass a recipe that no cook would make: risotto rice rinsed before toasting, a stew simmered for 10 minutes, two tablespoons of cayenne in a mild dish, or a "carbonara" made with cream and peas. So every recipe gets a blocking review from a reviewer that is independent of the writer and runs on a different, stronger model family: the review session (decision 9). It works from `REVIEW.md`, a public rubric with seven checks:

1. **Cook-through.** Follow every ingredient's state from step to step; nothing appears from nowhere, vanishes, or is used twice.
2. **Proportions.** Amounts suit the yield and each other: salt, spice, leavening, liquid, and fat.
3. **Method.** The technique works and comes in a sensible order, with enough time for what it has to do.
4. **True to the name.** The dish is what its name promises.
5. **Flavor sanity.** A cook would want to eat it, and its seasoning and heat match the headnote.
6. **Safety.** Temperatures, advisories, hard stops, and required steps, read in context.
7. **Clarity.** A home cook can follow each step without guessing.

Each recipe gets one verdict: pass, fix (with the change), or reject (with the reason). The verdict table goes in a pull request review, and any fix or reject requests changes and blocks the module. After the writer's changes, the reviewer rereads only the recipes that changed. `provenance.reviewer` records the review by role and date, never by tool or model name.

**Module review.** The same pass reads every headnote and `readings.tsv`, spot-checks five recipes for originality by searching two distinctive sentences of each on the web (every recipe in the pilot, where the maintainer also reviews), and checks the module reads as a coherent set. A match means the whole recipe is rewritten and ten more recipes in the module are spot-checked. Modules for religious or cultural holidays also need a reviewer who knows the tradition.

**Proving the gate.** `tests/bad-recipes/` holds about 25 recipes broken on purpose and about 10 sound controls, with each defect listed separately in `answers.json`. The defects include an unused line, ten times the salt, baking soda with no acid, a wrong °C, chicken with no 165°F, a cream "carbonara," rinsed risotto rice, a 10-minute stew, raw dough served raw, and garlic oil kept at room temperature. The unit tests must catch every defect a script can find. The reviewer gets the recipes without `answers.json`, and must flag every broken recipe and pass every control before it reviews the pilot, and again after any change to `REVIEW.md`. A miss changes the rubric or the checks before any real module is reviewed.

**Writer self-check.** Before opening a pull request, the writer runs the same rubric over its own recipes in a fresh pass and fixes what it finds, and the pull request says what changed. This never replaces the recipe review.

**Closing the loop.** Every defect that a review, a kitchen test, or a problem report finds becomes a fixture in `tests/bad-recipes/`, plus a check or a rubric line where one fits.

## Building, signing, and releasing

Releases run from a `library-release` workflow in private Scullery, started by hand on a self-hosted runner on the release Mac behind an approval environment, never from the public repository, which takes pull requests from strangers and holds no secrets. Each module keeps its own version; a release publishes every module that changed since the last one, plus a new signed catalog.

**Keys.** Two Ed25519 keys, both compiled into the app from the first release that reads the library:

- The **release key** signs modules and catalogs. It lives in the release Mac's login Keychain with an offline backup, and `recipe-cli` gains `--key-keychain <item>` (or reading the key from standard input), so the key is never written to disk.
- The **cold key** lives only offline and signs nothing except a catalog that revokes the release key and names its replacement.

**One release, in order.**

1. Check out `main` of both repositories and run both tiers on every module.
2. For each changed module, `recipe-cli library build` writes `recipes.jsonl` and the unsigned file. Builds are deterministic; an unchanged module is skipped.
3. Sign each new version with the release key, then `collection validate --trust <public key>` checks it as the app would. A released version is immutable and never re-signed, because signatures differ between signings.
4. `recipe-cli library catalog` writes `catalog.json`: `type: scullery-catalog-v1`, a sequence number, `issuedAt`, `expires` (90 days; the workflow re-issues an unchanged catalog at least monthly), and for each module its ID, version, title, description, counts, courses, cuisines, diet tags, size, SHA-256, URL, `minTaxonomyVersion`, the minimum app version, and any withdrawn versions with a reason. The release key signs it. The `type` field stops a manifest signature from passing as a catalog.
5. Upload module files to `/library/files/<slug>-<version>.scullery` first, then the site, then the catalog, so the catalog never points at a missing file. Attach the files to a GitHub release tagged `release-YYYY-MM-DD`.
6. Update each module's `CHANGELOG.md` and `STATUS.md`, and record who approved the deploy.

The app refuses a catalog with a lower sequence number than one it has seen, or one past `expires`; with an expired catalog it keeps its installed modules and offers nothing new. A sequence number alone stops rollback only on devices that saw the newer catalog, which is why `expires` exists.

**Cadence.** A release after each finished wave, and fixes batched between. Each release deploys the public site, so it runs in a maintenance window like any public-facing deploy. Two kinds go out sooner, with the maintainer's yes: a credible copying or trademark claim comes down at once, and a food-safety or allergen error ships as a patch release within 2 business days.

**Corrections and recalls.** A dangerous or infringing recipe is removed from `main` and the site, and from a new module version, and the catalog marks the old version withdrawn with a reason. The app shows that reason on the installed recipe and offers the update; the site's changelog says what changed.

**Jigger.** The home bar app has signed recipe modules from the same lineage. Once this pipeline works, the same workflow can serve a drinks library, after its own legal review (cocktail names carry registered marks, and alcohol content has its own rules).

## App work in Scullery

The app installs and updates single collection files today. A public library also needs the installer hardened, a publisher the app trusts out of the box, a catalog to browse, and a household-wide record of what's installed. This work happens in Scullery's private repository, with a decision record for each change.

**Installer fixes (RecipeModules, before the pilot ships).** Today edit and deletion protection applies only while a registry record exists (`CollectionInstaller.swift:183,190`), removal purges (`:247`, `:279`), purge is owner-only and wins over concurrent edits (decision 0060), and an update signed by a different trusted key is accepted. The installer will:

1. Reserve the `cc.scullery.library.` prefix for the library keys.
2. Refuse an update signed by a different key than the installed version's.
3. Soft-delete on remove and for recipes an update drops, so the deletes sync as ordinary record deletes.
4. On an install with no record, treat an existing live or deleted document as the cook's unless its digest matches the incoming recipe or a digest the catalog lists for an earlier version.
5. Write the registry record before the recipes, so an interrupted update resumes.
6. Enforce `minTaxonomyVersion`.

**Core (RecipeModules and recipe-cli, testable on Linux).**

- `recipe-cli library check | build | catalog`, the Linux check binary, and `--key-keychain` for signing.
- `LibraryCatalog`: decodes `catalog.json`, verifies its type, signature, sequence, and expiry, handles revocation by the cold key, and compares installed versions to offer updates.
- Two built-in trust entries in `TrustStore`, shown as "Scullery Recipe Library" on the trusted keys screen. The cook can turn them off but not edit them. The trust store is per device: a device with the library key off still receives module recipes by sync, but can't install or update modules.

**App (iPhone, iPad, and Mac).**

- **Recipe Library** inside Collections: modules as cards with title, recipe count, cuisines, courses, and how many recipes are kitchen-tested; filters by cuisine, course, and diet; a module page listing every recipe before installing, with the reviewed app text (see Disclaimer text) and a "Report a problem" link.
- **Recipe view.** Library recipes show the allergen block in the reviewed wording and any `rawOrUndercooked` advisory above the steps.
- **Install** downloads the file, checks its SHA-256 against the catalog, then runs the existing verify-and-install sheet (decision 0030).
- **Updates.** The catalog is fetched when Collections opens and at most once a day otherwise; Settings has a switch to turn library checks off. Collections shows a badge and offers Update and Update All; nothing installs without a tap. A withdrawn version shows its reason on the affected recipes.
- **First run.** The empty-library onboarding offers "Start with a few recipes" and two or three fully tested starter modules.
- **Links.** `scullery://library/<slug>` opens a module's page. Universal links from `scullery.cc` need associated domains, a step in the Apple developer account.
- **Privacy.** The daily catalog check is the app's first network call it makes on its own, and a download of a holiday module can hint at a cook's faith. Requests are plain HTTPS GETs with an ephemeral session, no identifiers, and no cookies; the site keeps no request logs beyond its host's defaults and has no analytics. Scullery Privacy Policy 1.0.0 says the app sends nothing to us, so Privacy 1.1.0 (files load from scullery.cc, hosted by Cloudflare, which sees the device's IP address; no logs, identifiers, cookies, or analytics) must be live before a build that fetches the catalog reaches testers. Counsel drafts it from the hosting facts, ideally in one version with the household sync update. The privacy manifest and the App Store's "Data Not Collected" answer stay as they are.

**Household sync: the installed-module registry.** The registry is a per-device file today (`Collections/registry/<id>.json`). It becomes a synced kind, agreed with the household sync design on 2026-12-10 (decision 0060: one record per document):

- Named `installedModule`, not `collection`, so it doesn't collide with the sync kit's "collection" (a kind) or with smart collections.
- Flat per-recipe keys (`recipes/<id>/digest`, `recipes/<id>/version`), so two devices updating at once merge recipe by recipe instead of mixing one device's version with the other's digests; the module version is derived from them, and a recipe whose version key hasn't arrived counts as unknown, never zero, so a half-arrived update never reads as a downgrade.
- A device updating a module it didn't install re-fetches the file from the catalog and verifies the signature itself. Download caches stay in `Collections/`.
- Install, update, and remove are owner-only: a new row in decision 0062's role table and `installedModule` among `HouseholdAccess`'s owner kinds.
- A device joining a household with its own installs converts its registry files into records; matching module IDs merge, and its local edits stay as the cook's.

## Website on scullery.cc

The library's pages are a static site generated from the public repository and served from Cloudflare Pages at `scullery.cc/library`. scullery.cc serves no site today, so this is also the domain's first content; the product's home page can launch with it or follow. ROADMAP §0 planned public recipe pages through zFolio; that stays the route for cooks sharing their own recipes, while the official library needs static pages it controls (decision 3).

| Path | Shows |
| --- | --- |
| `/library` | Every module as a card, filterable by cuisine, course, and diet, with "Get Scullery" (Apple's official "Download on the App Store" badge, unmodified), the CC0 note, and the AI disclosure |
| `/library/<slug>` | The module's description, recipe list, tested count, version and changelog, "Open in Scullery," and the `.scullery` download |
| `/library/<slug>/<recipe>` | The full recipe, the allergen block in the reviewed wording, any `rawOrUndercooked` advisory, a "Kitchen-tested" mark where earned, and schema.org `Recipe` JSON-LD |
| `/library/legal` | The Legal and safety page, in place of terms of use: the CC0 and trademark notices, the safety and allergen text, the report path, a link to the Scullery Privacy Policy, and Bristlecone IT Services' postal address |
| `/library/catalog.json`, `/library/files/` | The signed catalog and the signed module files the app downloads |

- **schema.org markup** makes each recipe readable by search engines and by Scullery's own web import, so a cook can also save one recipe from Safari's share sheet.
- **Every page's footer** carries the reviewed footer text with links to Legal and safety, Privacy, and Report a problem.
- **No tracking.** No analytics, no cookies, and no third-party scripts. Pages carry no email address and no internal operating detail. That rules out Cloudflare Web Analytics, Bot Fight Mode and challenge cookies, Zaraz, Rocket Loader, and email obfuscation, each of which adds a cookie or a script.
- **Privacy first.** Scullery Privacy Policy 1.1.0 is live before the first library page is.
- **Hosting setup.** A Cloudflare Pages project, a deploy token scoped to it, and the `scullery.cc` DNS records are set up in the Cloudflare account, with the features above left off. Only the `library-release` workflow deploys; `site.yml` in the public repository builds the site as a downloadable artifact for review and never deploys or hosts previews.
- **Size.** About 3,500 recipe pages and 114 module files, roughly 40 MB in all, which is small for a static host.

## Milestones

The work runs in four phases across three workstreams, with three gates only the maintainer or a release can open. Phases are not to scale. The setup phase is mostly Scullery code: the installer fixes, `minTaxonomyVersion`, strict reading, and the check binary all land before the pilot can pass its checks.

| Phase | Library repository (agent) | Scullery app and release | scullery.cc |
| --- | --- | --- | --- |
| Set up (now) | This repository; README, STYLE, REVIEW, LICENSE; check.py with coherence checks, the bad-recipe corpus, DCO, and CI | Check binary for CI; installer fixes and the two keys; strict reads and tree gaps | Pages project and DNS |
| Gate 1 | Passed 2026-12-10: decisions 2 to 10 approved; legal review done | | |
| Pilot (1 module) | Weeknight Basics, 30 recipes; both tiers pass; the maintainer reviews | Signing key on the release Mac; release script and catalog; `LibraryCatalog` in core | `build_site.py` and a site artifact for each pull request |
| Gate 2 | The maintainer approves the pilot module and the writing standard; the reviewer has passed the bad-recipe corpus | | |
| Wave 1 (13 modules) | Modules 2 to 13, about 395 recipes, one pull request each | Recipe Library screen; built-in key and updates; `installedModule` kind | scullery.cc/library goes live in a maintenance window |
| Gate 3 | First public release: Privacy Policy 1.1.0, report path, counsel's check, starter modules tested | | |
| Waves 2 to 4 (101 modules) | Modules 14 to 114; a release per wave; a tree expansion per wave | Starter modules in onboarding; kitchen-testing track | Kitchen-tested marks; scullery.cc home page |

**Every wave starts with a tree expansion.** The agent lists every ingredient the wave's planned recipes need, Scullery adds the missing nodes in one change, and the wave's modules are released only after an App Store build carrying that tree is live. Modules can be written and merged meanwhile.

**Measures and a stop rule.** Each release records aggregate downloads per module (counts only, no identifiers), problem reports per module, and the defect rate from kitchen tests. If more than one in ten tested recipes in a wave needs a fix beyond wording, expansion pauses until the standard and checks catch that kind of error.

App milestone numbers are assigned when this plan is added to Scullery's roadmap. Gate 3, the first public release, also needs: Scullery Privacy Policy 1.1.0 live; the complaint path live (issue form, README, site footer, app module page); counsel's check of the final `LICENSE`, README legal section, `CONTRIBUTING.md`, and issue form; a USPTO knockout search for "Scullery" in Classes 9 and 42; and the starter modules fully kitchen-tested.

## Prioritized module list

114 modules in four waves, about 3,500 recipes, plus two deferred: everyday cooking first, then the world's major cuisines, then regions and traditions, then technique, diet, season, and occasion. Priority follows how many cooks a module serves, how well the ingredient tree already covers it, and how little safety risk it carries.

**Rules for the list.**

- Each module stands alone: no step needs a recipe from another module, and a soup can call for store-bought stock.
- A dish lives in one module. A deliberate repeat (a regional variant, say) is listed in `overlaps.json` with a reason, and the duplicate check enforces it.
- No health or weight claims until the library has nutrition data, and no "free from" module names until legal review approves wording.
- Holiday and religious modules carry module-wide `excludes` that Tier 2 enforces (no pork or alcohol for Iftar; no meat with dairy for the Jewish holiday table) and need a reviewer who knows the tradition. They describe dishes as traditional for the holiday and never label a recipe "kosher" or "halal," which are certification claims.

### Wave 1: the starter set (13 modules, about 425 recipes)

| # | Module | Recipes | Covers |
| --- | --- | --- | --- |
| 1 | Weeknight Basics | 30 | The pilot: weeknight dinners from a normal pantry |
| 2 | Kitchen Foundations | 30 | Stocks, mother sauces, vinaigrettes, rice, beans, eggs every way |
| 3 | German Classics | 35 | Sauerbraten, Rouladen, Spätzle, Kartoffelsalat, Königsberger Klopse, Apfelkuchen |
| 4 | Italian Home Cooking | 35 | Sugo, ragù, risotto, minestrone, carbonara, cacciatore, tiramisù |
| 5 | Mexican Home Cooking | 35 | Salsas, mole, pozole, tamales, enchiladas, chiles rellenos |
| 6 | Everyday Baking | 35 | Quick breads, muffins, scones, cookies, bars, snack cakes |
| 7 | Soups and Stews | 30 | A soup for every season |
| 8 | Vegetarian Mains | 30 | Satisfying meatless dinners |
| 9 | Sheet Pan and One-Pot | 30 | Few dishes, little cleanup |
| 10 | Breakfast and Brunch | 30 | Pancakes, eggs, bakes, granola, savory brunch dishes |
| 11 | Classic American | 35 | Meatloaf, pot roast, mac and cheese, chili, apple pie |
| 12 | Chicken Every Way | 35 | Roast, braised, grilled, fried, and poached chicken |
| 13 | Pasta Every Way | 35 | Dried and fresh pasta and baked pastas not in module 4 |

### Wave 2: major cuisines and everyday staples (26 modules, about 795 recipes)

| # | Module | Recipes | Covers |
| --- | --- | --- | --- |
| 14 | Chinese Home Cooking | 35 | Stir-fries, braises, jiaozi, fried rice, regional classics |
| 15 | Indian Home Cooking | 35 | Dals, curries, biryani, breads, chutneys, raita |
| 16 | French Bistro | 35 | Coq au vin, steak frites, soupe à l'oignon, quiche, tarte Tatin |
| 17 | Southern Kitchen | 30 | Fried chicken, biscuits, grits, greens, cobbler |
| 18 | Thai Home Cooking | 30 | Curries, larb, som tam, pad see ew, tom kha |
| 19 | Japanese Home Cooking | 30 | Dashi, donburi, teriyaki, miso soup, nimono, onigiri |
| 20 | Korean Home Cooking | 30 | Bibimbap, jjigae, bulgogi, japchae, banchan (kimchi deferred) |
| 21 | Vietnamese Home Cooking | 25 | Pho, bánh mì, bún, caramel braises, fresh rolls |
| 22 | Greek Kitchen | 30 | Moussaka, spanakopita, souvlaki, avgolemono, salads |
| 23 | Levantine Table | 30 | Hummus, falafel, fattoush, mezze, spiced roasts |
| 24 | Spanish Tapas and Rice | 30 | Tapas, paella, tortilla española, gazpacho |
| 25 | Bread Baking | 30 | Yeasted loaves, rolls, and enriched doughs, in grams |
| 26 | Pies, Tarts, and Cakes | 35 | Doughs, fillings, layer cakes, frostings |
| 27 | Holiday Feasts | 35 | Thanksgiving and Christmas roasts, sides, and desserts, with a timeline in notes |
| 28 | Grilling and Barbecue | 30 | Direct and indirect grilling, rubs, sauces, vegetables |
| 29 | Salads Worth a Meal | 30 | Grain, bean, and composed salads, dressings |
| 30 | Vegetable Sides | 30 | Roasted, braised, and raw vegetable dishes |
| 31 | Pizza at Home | 25 | Doughs, sauces, and pizzas for home ovens |
| 32 | Burgers and Sandwiches | 30 | Burgers, melts, wraps, and sandwiches |
| 33 | Seafood | 30 | Fish and shellfish, with doneness temperatures |
| 34 | Vegan Kitchen | 30 | Fully vegan mains, sides, and baking |
| 35 | Slow Cooker and Pressure Cooker | 30 | Both methods where both work |
| 36 | Make-Ahead and Meal Prep | 30 | Freezer meals, batch components, lunches |
| 37 | Pantry and Budget Meals | 30 | Low-cost dinners from staples |
| 38 | Family Favorites | 30 | Dishes children like, without a separate kids' menu |
| 39 | Fine Dining at Home | 30 | Restaurant technique at home (the renamed "Michelin Favorites"), last in the wave because it is the most technique-heavy |

### Wave 3: regions and traditions (39 modules, about 1,170 recipes)

| # | Module | Covers |
| --- | --- | --- |
| 40 | Bavarian Kitchen | Schweinshaxe, Knödel, Obatzda, Brezeln, festival roast chicken |
| 41 | Swabian Kitchen | Maultaschen, Zwiebelrostbraten, Linsen mit Spätzle |
| 42 | Northern German Kitchen | Labskaus, Grünkohl, fish dishes, Franzbrötchen |
| 43 | German Christmas Baking | Stollen, Lebkuchen, Vanillekipferl, Springerle |
| 44 | Austrian Kitchen | Wiener Schnitzel, Tafelspitz, Gulasch, Strudel |
| 45 | Swiss and Alpine | Rösti, fondue, raclette dishes, Birchermuesli |
| 46 | Alsace and Lorraine | Flammkuchen, Baeckeoffe, kugelhopf (choucroute deferred with ferments) |
| 47 | Polish Kitchen | Pierogi, żurek, gołąbki |
| 48 | Hungarian Kitchen | Gulyás, paprikás, lángos |
| 49 | Scandinavian Table | Gravlax (`rawOrUndercooked`), meatballs, cardamom buns, rye breads |
| 50 | British and Irish | Roasts, pies, stews, puddings |
| 51 | Portuguese Kitchen | Bacalhau, caldo verde, pastéis de nata, piri-piri chicken |
| 52 | Tuscan and Roman | Ribollita, bistecca, saltimbocca, pici |
| 53 | Southern Italian and Sicilian | Caponata, arancini, eggplant parmigiana, cannoli |
| 54 | Provençal Kitchen | Ratatouille, bouillabaisse, tapenade, daube |
| 55 | Moroccan and North African | Tagines, couscous, harira, chermoula |
| 56 | Ethiopian and Eritrean | Wats, misir, gomen, spice blends (injera deferred) |
| 57 | West African | Jollof, groundnut stew, suya, fufu (with cassava rules) |
| 58 | Caribbean Kitchen | Jerk, rice and peas, roti, curry goat |
| 59 | Peruvian Kitchen | Ceviche (`rawOrUndercooked`), lomo saltado, ají de gallina |
| 60 | Brazilian and Argentine | Feijoada, pão de queijo, empanadas, chimichurri |
| 61 | Cajun and Creole | Gumbo, jambalaya, étouffée, red beans and rice |
| 62 | Tex-Mex | Chili con carne, fajitas, queso, puffy tacos |
| 63 | New England Kitchen | Chowders, baked beans, lobster rolls, brown bread |
| 64 | Sichuan Kitchen | Mapo tofu, dan dan noodles, fish-fragrant eggplant |
| 65 | Cantonese and Dim Sum | Steamed fish, char siu, har gow, siu mai, congee |
| 66 | Filipino Kitchen | Adobo, sinigang, pancit, lumpia |
| 67 | Indonesian and Malaysian | Rendang, nasi goreng, laksa, satay |
| 68 | Persian Kitchen | Tahdig, khoresh, kuku, herb rice |
| 69 | Turkish Kitchen | Köfte, pide, lentil soup, börek |
| 70 | Eastern European Comfort | Borscht, varenyky, blini, stroganoff |
| 71 | South Indian Kitchen | Sambar, rasam, coconut curries (dosa and idli batters deferred) |
| 72 | Punjabi Kitchen | Dal makhani, chole, tandoori-style roasts, parathas |
| 73 | Japanese Noodles and Rice | Ramen bowls, udon, soba, rice bowls |
| 74 | Korean Barbecue at Home | Marinades, grilling, ssam, sides |
| 75 | Jewish Holiday Table | Challah, brisket, latkes, kugel, matzo ball soup |
| 76 | Lunar New Year | Whole fish, longevity noodles, nian gao, sweets |
| 77 | Iftar and Eid | Soups, samosas, rice dishes, dates and sweets |
| 78 | Feasts of the Church Year | Advent, Lent, and Easter dishes from many traditions |

### Wave 4: technique, diet, season, and occasion (36 modules, about 1,080 recipes)

| Group | Modules |
| --- | --- |
| Technique (10) | Sourdough; Pastry and Laminated Doughs; Chocolate; Ice Cream and Frozen Desserts; Cast Iron; Dutch Oven; Air Fryer; Knife Skills Recipes; Noodles of the World; Rice Dishes of the World |
| Diet (6) | Pescatarian; Pork-Free Classics; Plant Protein (tofu, tempeh, seitan); Beans and Lentils; Baking Without Eggs and Cooking Without Dairy (names and notices pending legal review) |
| Season (5) | Spring Produce; Summer Produce; Autumn Produce; Winter Produce; Harvest Baking |
| Occasion (7) | Cooking for Two; Big Batch for a Crowd; Picnic and Potluck; Game Day; Lunchbox; Dinner Party Menus; Brunch for a Crowd |
| Building blocks (8) | Sauces and Condiments; Dips and Spreads; Spice Blends and Rubs; Quick Pickles and Fridge Jams (no canning); Homemade Staples (ricotta, tortillas, bread crumbs); Snacks and Small Bites; Street Food of the World; Breakfast Breads |

**Deferred until a human food-safety reviewer exists:** Sous Vide and Smoking, plus fermented recipes inside other modules (kimchi, sauerkraut and choucroute, injera, dosa and idli batters). Removed from the first draft to keep one home per dish: Bavarian Festival Food (folded into Bavarian Kitchen), Layer Cakes, Dumplings of the World, Thanksgiving, Christmas Dinner, Easter Table, and Fourth of July. "Nut-Free Snacks" is dropped.

## Brief for the library agent

The library agent (the writer) is an AI agent session that works only in this repository; it can't reach private Scullery. Its job is to fill the module list one reviewed module at a time, without changing the app. It starts setup-phase work once this roadmap merges, and writes module recipes only after the pinned Tier 2 binary exists and the reviewer has passed the bad-recipe corpus. These are its standing rules.

**Where it works.**

- Recipes, style, tools, tests, and site go in `BITS-Freeware/Scullery-Recipes`, by pull request from an `agent/<module>` branch (`agent/<topic>` for setup work). The squash commit's body holds only Signed-off-by lines, since the repository's default squash body is blank.
- It never merges, approves, or pushes to `main`.
- Anything that needs Scullery itself (a tree gap, a check bug, the format, the installer) goes under "Needs Scullery" in `STATUS.md`, with the module marked blocked; the maintainer takes it from there.
- The repository is public. Files, commits, pull requests, issues, and branch names carry no bot, host, model, machine, team, or tool names, no internal links, and no email addresses. `CLAUDE.md` restates this.
- It commits under its own account, which Bristlecone IT Services, LLC controls, with the account's GitHub noreply address and a neutral display name ("BITS Freeware"), and adds no Signed-off-by line. The account is `BITS-Freeware-Dev`, a member of the BITS-Freeware organization with Write on this repository, and it is on the `dco` check's allow-list. The account's profile names no bot, host, or model.
- `LICENSE`, `CONTRIBUTING.md`, `TRADEMARKS.md`, the issue form, the Legal and safety page, and the disclaimer text come from the maintainer after legal review; the writer doesn't draft or change them.

**Tools.** Only the pinned `scullery-library-check` binary from the repository's `tools-vN` release, plus `check.py`. Until the binary exists, it does setup-phase work only: `check.py` with the coherence checks and their unit tests, `tests/bad-recipes/` and `answers.json`, the source schemas, `validate.yml` running Tier 1, `STATUS.md`, and a `STYLE.md` and `REVIEW.md` drawn from this roadmap. Never a check skipped because a tool is missing: stop and report instead.

**How it builds a module.**

1. Mark the module "drafting" in `STATUS.md`, and list its planned recipes (title, course, cuisine, one-line idea) in the module's tracking issue, checked against `overlaps.json` and existing modules.
2. Confirm every planned ingredient reads in the current tree. If some don't, list the gap under "Needs Scullery," mark the module blocked, and take the next module instead of waiting.
3. Write the recipes to `STYLE.md`, with `provenance` for each. Commit to the branch every five recipes, so an interrupted session resumes from the branch and `STATUS.md`.
4. Run both tiers; fix every failure and clear or explain every warning. Then run the `REVIEW.md` self-check in a fresh pass and fix what it finds.
5. Open one pull request per module, using the template: the recipe list, the Tier 2 summary, `readings.tsv`, the self-check's changes, and what the reviewer should read first.
6. Answer every fix and reject, and push the changes to the same branch. The pilot needs the maintainer's approval; after Gate 2, the review session approves and merges (decision 9).
7. Mark the module "merged" in `STATUS.md` and start the next one in priority order.

**Definition of done for a module.** Both tiers and the DCO check pass; every recipe has a pass verdict from the recipe review; no unread or partly read lines; every recipe has a headnote, times, a yield, timers, doneness cues, and safety numbers where the table requires them; the reviewer has spot-checked originality and read `readings.tsv`; `module.json` and `CHANGELOG.md` are complete; the site artifact shows the module.

**When to stop and ask.** A name that might be a trademark or a living person; a dish known mainly as one author's recipe; a dish that needs the `rawOrUndercooked` class; sous vide below USDA temperatures, deep-fried whole turkey, or room-temperature fermentation; anything on the hard-stop or deferred lists; a cuisine the tree can't place; anything that would change the app, the format, the license, or this plan. These go to the maintainer with a recommendation.

**Pace.** One module per working session is the target, about 30 recipes. At that pace writing takes about six months; testing runs on its own sampled track (see Testing).
