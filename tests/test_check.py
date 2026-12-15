"""Unit tests for every check in tools/check.py.

Run from the repository root:
    python3 -m unittest discover -s tests -v
"""

import copy
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import check as check_mod  # noqa: E402

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def good_recipe(recipe_id="test-recipe"):
    return {
        "id": recipe_id,
        "title": "Test Skillet Chicken",
        "summary": "A simple skillet dinner for four. The chicken sears fast over high heat.",
        "yield": {"amount": "4", "unit": "servings"},
        "times": {"prep": 600, "cook": 900, "total": 1800},
        "ingredientSections": [
            {
                "name": "Skillet",
                "lines": [
                    {"text": "1 pound boneless chicken thighs", "amount": "1", "unit": "lbm", "item": "boneless chicken thighs"},
                    {"text": "2 tablespoons olive oil", "amount": "2", "unit": "tbsp", "item": "olive oil"},
                    {"text": "1 onion, sliced", "amount": "1", "item": "onion", "preparation": "sliced"},
                ],
            }
        ],
        "stepSections": [
            {
                "name": "Cook",
                "steps": [
                    {
                        "text": "Heat 1 tablespoon of the olive oil in a large skillet over medium-high heat. Add the boneless chicken thighs and cook until deep golden and 165°F in the center, 8 to 10 minutes per side.",
                        "timers": [480],
                    },
                    {
                        "text": "Add the remaining olive oil and the onion. Cook over medium heat until the onion softens, 4 to 5 minutes.",
                        "timers": [240],
                    },
                ],
            }
        ],
        "cuisine": "American",
        "categories": ["dinner"],
        "tags": ["quick"],
        "attribution": "Scullery Recipe Library",
        "sourceURL": f"https://scullery.cc/library/test-module/{recipe_id}",
        "provenance": {
            "written": "2026-12-11",
            "writer": "Scullery Recipe Library",
            "kitchenTested": False,
        },
    }


def good_module(slug="test-module"):
    return {
        "id": f"cc.scullery.library.{slug}",
        "version": "0.1.0",
        "title": "Test Module",
        "description": "A test module of recipes written with help from AI tools.",
        "languages": ["en"],
        "authors": ["Scullery Recipe Library"],
        "publisher": "Bristlecone IT Services",
        "license": "CC0-1.0",
        "attribution": "Scullery Recipe Library (scullery.cc)",
        "homepage": f"https://scullery.cc/library/{slug}",
        "minTaxonomyVersion": 1,
    }


def codes(findings, level=None):
    return {f.code for f in findings if level is None or f.level == level}


class TestSourceShape(unittest.TestCase):
    def setUp(self):
        self.schema = check_mod.load_json(
            os.path.join(REPO_ROOT, "schemas", "recipe-source.schema.json")
        )
        self.module_schema = check_mod.load_json(
            os.path.join(REPO_ROOT, "schemas", "module-source.schema.json")
        )

    def test_good_recipe_passes(self):
        self.assertEqual(check_mod.check_source_shape(good_recipe(), self.schema, "x"), [])

    def test_unknown_key_fails(self):
        recipe = good_recipe()
        recipe["preperation"] = "typo"
        codes_found = codes(check_mod.check_source_shape(recipe, self.schema, "x"))
        self.assertIn("SHAPE_RECIPE", codes_found)

    def test_missing_required_key_fails(self):
        recipe = good_recipe()
        del recipe["summary"]
        self.assertIn("SHAPE_RECIPE", codes(check_mod.check_source_shape(recipe, self.schema, "x")))

    def test_line_typo_fails(self):
        recipe = good_recipe()
        recipe["ingredientSections"][0]["lines"][0]["amounts"] = "2"
        self.assertIn("SHAPE_RECIPE", codes(check_mod.check_source_shape(recipe, self.schema, "x")))

    def test_kitchen_tested_needs_tester(self):
        recipe = good_recipe()
        recipe["provenance"]["kitchenTested"] = True
        self.assertIn("SHAPE_RECIPE", codes(check_mod.check_source_shape(recipe, self.schema, "x")))

    def test_good_module_passes(self):
        self.assertEqual(check_mod.check_module_shape(good_module(), self.module_schema, "x"), [])

    def test_module_bad_id_fails(self):
        manifest = good_module()
        manifest["id"] = "other.prefix.x"
        self.assertIn("SHAPE_MODULE", codes(check_mod.check_module_shape(manifest, self.module_schema, "x")))

    def test_module_bad_version_fails(self):
        manifest = good_module()
        manifest["version"] = "1.0"
        self.assertIn("SHAPE_MODULE", codes(check_mod.check_module_shape(manifest, self.module_schema, "x")))


class TestIdentity(unittest.TestCase):
    def test_good_module_passes(self):
        recipes = {"test-recipe": ("modules/test-module/recipes/test-recipe.json", good_recipe())}
        findings = check_mod.check_identity("test-module", good_module(), recipes, None)
        self.assertEqual(findings, [])

    def test_filename_mismatch_fails(self):
        recipe = good_recipe("other-id")
        recipes = {"test-recipe": ("modules/test-module/recipes/test-recipe.json", recipe)}
        found = codes(check_mod.check_identity("test-module", good_module(), recipes, None))
        self.assertIn("IDENTITY_FILENAME", found)

    def test_duplicate_id_fails(self):
        recipe = good_recipe()
        recipes = {
            "a": ("modules/test-module/recipes/a.json", recipe),
            "b": ("modules/test-module/recipes/b.json", copy.deepcopy(recipe)),
        }
        found = codes(check_mod.check_identity("test-module", good_module(), recipes, None))
        self.assertIn("IDENTITY_DUPLICATE", found)

    def test_removed_id_without_major_fails(self):
        base = check_mod.DictBase({
            "test-module": {
                "manifest": {**good_module(), "version": "1.0.0"},
                "recipes": {"gone": good_recipe("gone"), "test-recipe": good_recipe()},
            }
        })
        recipes = {"test-recipe": ("modules/test-module/recipes/test-recipe.json", good_recipe())}
        found = codes(check_mod.check_identity("test-module", good_module(), recipes, base))
        self.assertIn("IDENTITY_REMOVED", found)

    def test_removed_id_with_major_passes(self):
        base = check_mod.DictBase({
            "test-module": {
                "manifest": {**good_module(), "version": "1.0.0"},
                "recipes": {"gone": good_recipe("gone"), "test-recipe": good_recipe()},
            }
        })
        recipes = {"test-recipe": ("modules/test-module/recipes/test-recipe.json", good_recipe())}
        manifest = {**good_module(), "version": "2.0.0"}
        found = codes(check_mod.check_identity("test-module", manifest, recipes, base))
        self.assertNotIn("IDENTITY_REMOVED", found)

    def test_wrong_module_id_fails(self):
        manifest = good_module()
        manifest["id"] = "cc.scullery.library.wrong"
        recipes = {"test-recipe": ("modules/test-module/recipes/test-recipe.json", good_recipe())}
        found = codes(check_mod.check_identity("test-module", manifest, recipes, None))
        self.assertIn("IDENTITY_MODULE_ID", found)


class TestVersions(unittest.TestCase):
    def _base(self, version="0.1.0", recipe=None):
        return check_mod.DictBase({
            "test-module": {
                "manifest": {**good_module(), "version": version},
                "recipes": {"test-recipe": recipe or good_recipe()},
            }
        })

    def test_unchanged_passes(self):
        findings = check_mod.check_versions("test-module", good_module(), {"test-recipe": ("p", good_recipe())}, self._base())
        self.assertEqual(findings, [])

    def test_changed_without_bump_fails(self):
        changed = good_recipe()
        changed["summary"] = "A different headnote entirely."
        findings = check_mod.check_versions("test-module", good_module(), {"test-recipe": ("p", changed)}, self._base())
        self.assertIn("VERSION_NO_BUMP", codes(findings))

    def test_changed_with_bump_passes(self):
        changed = good_recipe()
        changed["summary"] = "A different headnote entirely."
        manifest = {**good_module(), "version": "0.2.0"}
        findings = check_mod.check_versions("test-module", manifest, {"test-recipe": ("p", changed)}, self._base())
        self.assertEqual(findings, [])

    def test_downgrade_fails(self):
        changed = good_recipe()
        changed["summary"] = "A different headnote entirely."
        manifest = {**good_module(), "version": "0.1.0"}
        findings = check_mod.check_versions("test-module", manifest, {"test-recipe": ("p", changed)}, self._base("0.2.0"))
        self.assertIn("VERSION_DOWNGRADE", codes(findings))

    def test_pure_version_bump_passes(self):
        manifest = {**good_module(), "version": "0.2.0"}
        findings = check_mod.check_versions("test-module", manifest, {"test-recipe": ("p", good_recipe())}, self._base())
        self.assertEqual(findings, [])


class TestWords(unittest.TestCase):
    def test_good_recipe_passes(self):
        self.assertEqual(check_mod.check_words(good_recipe(), "x"), [])

    def test_brand_in_summary_fails(self):
        recipe = good_recipe()
        recipe["summary"] = "Made with an Instant Pot for speed."
        found = codes(check_mod.check_words(recipe, "x"))
        self.assertIn("WORDS_DENY_LIST", found)

    def test_filler_in_title_fails(self):
        recipe = good_recipe()
        recipe["title"] = "Delicious Chicken"
        found = codes(check_mod.check_words(recipe, "x"))
        self.assertIn("WORDS_FILLER", found)

    def test_certification_term_fails(self):
        recipe = good_recipe()
        recipe["summary"] = "A kosher-style brisket."
        found = codes(check_mod.check_words(recipe, "x"))
        self.assertIn("WORDS_CERTIFICATION", found)

    def test_allow_listed_name_passes(self):
        recipe = good_recipe()
        recipe["title"] = "Caesar Salad"
        recipe["summary"] = "A classic salad with Parmigiano Reggiano and anchovies."
        recipe["ingredientSections"][0]["lines"].append(
            {"text": "2 ounces Parmigiano Reggiano", "amount": "2", "unit": "ozm", "item": "Parmigiano Reggiano"}
        )
        found = codes(check_mod.check_words(recipe, "x"))
        self.assertNotIn("WORDS_DENY_LIST", found)

    def test_banned_form_parenthetical_fails(self):
        recipe = good_recipe()
        recipe["ingredientSections"][0]["lines"].append(
            {"text": "1 (14-ounce) can diced tomatoes"}
        )
        found = codes(check_mod.check_words(recipe, "x"))
        self.assertIn("WORDS_BANNED_FORM", found)

    def test_banned_form_juice_of_fails(self):
        recipe = good_recipe()
        recipe["ingredientSections"][0]["lines"].append({"text": "juice of 1 lemon"})
        found = codes(check_mod.check_words(recipe, "x"))
        self.assertIn("WORDS_BANNED_FORM", found)

    def test_banned_form_units_on_whole_item_fails(self):
        recipe = good_recipe()
        recipe["ingredientSections"][0]["lines"].append({"text": "2 piece eggs"})
        found = codes(check_mod.check_words(recipe, "x"))
        self.assertIn("WORDS_BANNED_FORM", found)


class TestDuplicates(unittest.TestCase):
    def test_good_library_passes(self):
        b = copy.deepcopy(good_recipe("b"))
        b["title"] = "Beef and Onion Skillet"
        b["ingredientSections"] = [{
            "name": "Skillet",
            "lines": [
                {"text": "1 pound beef chuck, cubed", "amount": "1", "unit": "lbm", "item": "beef chuck"},
                {"text": "2 tablespoons olive oil", "amount": "2", "unit": "tbsp", "item": "olive oil"},
                {"text": "1 onion, sliced", "amount": "1", "item": "onion", "preparation": "sliced"},
            ],
        }]
        b["stepSections"] = [{"name": "Cook", "steps": [
            {"text": "Heat 1 tablespoon of the oil in a large skillet over medium-high heat. Add the beef and brown on all sides, 6 to 8 minutes.", "timers": [360]},
            {"text": "Add the remaining oil and the onion. Cook over medium heat until the onion softens, 4 to 5 minutes.", "timers": [240]},
        ]}]
        library = {"m/a": good_recipe("a"), "m/b": b}
        self.assertEqual(check_mod.check_duplicates(library, []), [])

    def test_same_title_fails(self):
        library = {"m/a": good_recipe("a"), "m/b": copy.deepcopy(good_recipe("b"))}
        found = codes(check_mod.check_duplicates(library, []))
        self.assertIn("DUPLICATE_TITLE", found)

    def test_same_ingredients_fails(self):
        b = copy.deepcopy(good_recipe("b"))
        b["title"] = "Chicken Skillet Dinner"
        library = {"m/a": good_recipe("a"), "m/b": b}
        found = codes(check_mod.check_duplicates(library, []))
        self.assertIn("DUPLICATE_INGREDIENTS", found)

    def test_overlaps_json_exempts(self):
        b = copy.deepcopy(good_recipe("b"))
        b["title"] = "Chicken Skillet Dinner"
        library = {"m/a": good_recipe("a"), "m/b": b}
        overlaps = [{"pair": ["m/a", "m/b"], "reason": "A deliberate regional variant."}]
        found = codes(check_mod.check_duplicates(library, overlaps))
        self.assertNotIn("DUPLICATE_INGREDIENTS", found)


class TestProse(unittest.TestCase):
    def test_good_recipe_passes(self):
        self.assertEqual(check_mod.check_prose(good_recipe(), "x"), [])

    def test_missing_headnote_fails(self):
        recipe = good_recipe()
        recipe["summary"] = ""
        found = codes(check_mod.check_prose(recipe, "x"))
        self.assertIn("PROSE_HEADNOTE", found)

    def test_missing_yield_fails(self):
        recipe = good_recipe()
        recipe["yield"] = {}
        found = codes(check_mod.check_prose(recipe, "x"))
        self.assertIn("PROSE_YIELD", found)

    def test_missing_times_fails(self):
        recipe = good_recipe()
        recipe["times"] = {"prep": 60}
        found = codes(check_mod.check_prose(recipe, "x"))
        self.assertIn("PROSE_TIMES", found)

    def test_long_sentence_fails(self):
        recipe = good_recipe()
        recipe["summary"] = ("word " * 31).strip() + "."
        found = codes(check_mod.check_prose(recipe, "x"))
        self.assertIn("PROSE_SENTENCE_WORDS", found)

    def test_too_many_sentences_fails(self):
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][0]["text"] = "One. Two. Three. Four."
        found = codes(check_mod.check_prose(recipe, "x"))
        self.assertIn("PROSE_STEP_SENTENCES", found)


class TestCoherence(unittest.TestCase):
    def test_good_recipe_passes(self):
        self.assertEqual(check_mod.check_coherence(good_recipe(), "x"), [])

    def test_unused_line_fails(self):
        # The section is used (its olive oil line appears in the steps) and
        # the section's name never appears, so the mustard line is reported
        # on its own.
        recipe = good_recipe()
        recipe["ingredientSections"].append({
            "name": "Dressing",
            "lines": [
                {"text": "2 tablespoons olive oil", "amount": "2", "unit": "tbsp", "item": "olive oil"},
                {"text": "1 teaspoon Dijon mustard", "amount": "1", "unit": "tsp", "item": "Dijon mustard"},
            ],
        })
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_LINE_UNUSED", found)

    def test_modifier_ingredient_matches_head_noun(self):
        # 'unsalted butter' is used when a step says 'butter'; the steps
        # need not repeat the modifier.
        recipe = good_recipe()
        recipe["ingredientSections"][0]["lines"].append(
            {"text": "2 tablespoons unsalted butter", "amount": "2", "unit": "tbsp", "item": "unsalted butter"}
        )
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Add the butter and the onion to the skillet. Cook over medium heat until the onion softens, 4 to 5 minutes."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = [240]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertNotIn("COHERENCE_LINE_UNUSED", found)

    def test_plural_item_matches_singular_step(self):
        # 'tomatoes' is used when a step says 'tomato'.
        recipe = good_recipe()
        recipe["ingredientSections"][0]["lines"].append(
            {"text": "2 tomatoes, diced", "amount": "2", "item": "tomatoes", "preparation": "diced"}
        )
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Add the tomato and the onion to the skillet. Cook over medium heat until the onion softens, 4 to 5 minutes."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = [240]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertNotIn("COHERENCE_LINE_UNUSED", found)

    def test_y_item_matches_ies_step(self):
        # 'cherry' is used when a step says 'cherries', and 'anchovy'
        # when a step says 'anchovies'.
        recipe = good_recipe()
        recipe["ingredientSections"][0]["lines"].append(
            {"text": "1 cup cherry, pitted", "amount": "1", "unit": "cup", "item": "cherry"}
        )
        recipe["ingredientSections"][0]["lines"].append(
            {"text": "2 ounces anchovy, finely chopped", "amount": "2", "unit": "oz", "item": "anchovy"}
        )
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Add the cherries and the anchovies to the skillet. Cook over medium heat until the onion softens, 4 to 5 minutes."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = [240]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertNotIn("COHERENCE_LINE_UNUSED", found)

    def test_section_name_rule_still_applies(self):
        # A line is used when its section's name appears in a step, even
        # when the step never says the item.
        recipe = good_recipe()
        recipe["ingredientSections"].append({
            "name": "Garnish",
            "lines": [{"text": "1 lemon, cut into wedges", "amount": "1", "item": "lemon"}],
        })
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Scatter the garnish over the chicken. Cook over medium heat until the onion softens, 4 to 5 minutes."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = [240]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertNotIn("COHERENCE_LINE_UNUSED", found)
        self.assertNotIn("COHERENCE_SECTION_UNUSED", found)

    def test_unused_section_reports_only_the_section(self):
        # An unused section is reported once, as the section; its lines are
        # not reported separately (the corpus README: exactly one defect).
        recipe = good_recipe()
        recipe["ingredientSections"].append({
            "name": "Garnish",
            "lines": [{"text": "1 lemon, cut into wedges", "amount": "1", "item": "lemon"}],
        })
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_SECTION_UNUSED", found)
        self.assertNotIn("COHERENCE_LINE_UNUSED", found)

    def test_unused_section_fails(self):
        recipe = good_recipe()
        recipe["ingredientSections"].append({"name": "Garnish", "lines": [{"text": "1 lemon, wedges"}]})
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_SECTION_UNUSED", found)

    def test_line_used_by_section_name_passes(self):
        # A step that names the section uses the section's lines, even when
        # it never names an item in them. The step below mentions the
        # dressing but not the vinegar or the mustard, so it only passes
        # while the line check falls back to the section name.
        recipe = good_recipe()
        recipe["ingredientSections"].append({
            "name": "Dressing",
            "lines": [
                {"text": "2 tablespoons red wine vinegar", "amount": "2", "unit": "tbsp", "item": "red wine vinegar"},
                {"text": "1 teaspoon Dijon mustard", "amount": "1", "unit": "tsp", "item": "Dijon mustard"},
            ],
        })
        recipe["stepSections"][0]["steps"].append(
            {"text": "Spoon the dressing over the chicken and serve.", "timers": []}
        )
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertNotIn("COHERENCE_LINE_UNUSED", found)

    def test_food_without_line_warns(self):
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"].append(
            {"text": "Add the shrimp and cook through, 3 to 4 minutes.", "timers": [180]}
        )
        found = codes(check_mod.check_coherence(recipe, "x"), level=check_mod.WARNING)
        self.assertIn("COHERENCE_FOOD_NO_LINE", found)

    def test_timer_mismatch_fails(self):
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][0]["timers"] = [999]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_TIMER", found)

    def test_total_less_than_sum_fails(self):
        recipe = good_recipe()
        recipe["times"]["total"] = 100
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_TOTAL_TIME", found)

    def test_durations_far_below_cook_warns(self):
        recipe = good_recipe()
        recipe["times"]["cook"] = 7200
        found = codes(check_mod.check_coherence(recipe, "x"), level=check_mod.WARNING)
        self.assertIn("COHERENCE_COOK_TIME", found)

    def test_repeated_durations_across_steps_all_count(self):
        # Two steps of "5 minutes" add up as two steps, not one: the sum
        # must reach within 25% of a 600-second cook time.
        recipe = good_recipe()
        recipe["times"]["cook"] = 600
        recipe["times"]["total"] = 1300
        recipe["stepSections"][0]["steps"] = [
            {"text": "Cook the onion over medium heat until soft, 5 minutes.", "timers": [300]},
            {"text": "Add the garlic and cook until fragrant, 5 minutes.", "timers": [300]},
        ]
        found = codes(check_mod.check_coherence(recipe, "x"), level=check_mod.WARNING)
        self.assertNotIn("COHERENCE_COOK_TIME", found)

    def test_celsius_mismatch_fails(self):
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][0]["timers"] = [600]
        recipe["stepSections"][0]["steps"][0]["text"] = (
            "Bake at 375°F (220°C) until golden, 10 to 12 minutes."
        )
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_TEMP_MISMATCH", found)

    def test_oven_too_low_errors(self):
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][0]["text"] = (
            "Heat the oven to 100°F. Cook the chicken until 165°F, 10 minutes."
        )
        recipe["stepSections"][0]["steps"][0]["timers"] = [600]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_OVEN_TEMP", found)

    def test_oven_low_warns(self):
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][0]["text"] = (
            "Heat the oven to 175°F. Cook the chicken until 165°F, 10 minutes."
        )
        recipe["stepSections"][0]["steps"][0]["timers"] = [600]
        found = codes(check_mod.check_coherence(recipe, "x"), level=check_mod.WARNING)
        self.assertIn("COHERENCE_OVEN_TEMP", found)

    def test_oil_above_425_errors(self):
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][0]["text"] = (
            "Heat the oil to 450°F. Fry the chicken until 165°F, 10 minutes."
        )
        recipe["stepSections"][0]["steps"][0]["timers"] = [600]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_OIL_TEMP", found)

    def test_bake_without_oven_word_errors(self):
        # "Bake at 600°F" is an oven sentence even without the word oven.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][0]["text"] = "Bake at 600°F until golden, 10 minutes."
        recipe["stepSections"][0]["steps"][0]["timers"] = [600]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_OVEN_TEMP", found)

    def test_roast_and_broil_sentences_count(self):
        for verb in ("Roast", "Broil"):
            with self.subTest(verb=verb):
                recipe = good_recipe()
                recipe["stepSections"][0]["steps"][0]["text"] = (
                    f"{verb} at 600°F until golden, 10 minutes."
                )
                recipe["stepSections"][0]["steps"][0]["timers"] = [600]
                found = codes(check_mod.check_coherence(recipe, "x"))
                self.assertIn("COHERENCE_OVEN_TEMP", found)

    def test_bake_below_150_errors(self):
        # A method-only oven sentence gets the full range on the set
        # temperature: 125°F is below 150°F and an error.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][0]["text"] = (
            "Bake at 125°F until golden, 10 minutes."
        )
        recipe["stepSections"][0]["steps"][0]["timers"] = [600]
        found = codes(check_mod.check_coherence(recipe, "x"), level=check_mod.ERROR)
        self.assertIn("COHERENCE_OVEN_TEMP", found)

    def test_roast_below_200_warns(self):
        # 180°F is inside the full range but outside the usual 200 to
        # 550°F: a warning, not an error.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][0]["text"] = (
            "Roast at 180°F until golden, 10 minutes."
        )
        recipe["stepSections"][0]["steps"][0]["timers"] = [600]
        all_found = check_mod.check_coherence(recipe, "x")
        warnings = codes(all_found, level=check_mod.WARNING)
        errors = codes(all_found, level=check_mod.ERROR)
        self.assertIn("COHERENCE_OVEN_TEMP", warnings)
        self.assertNotIn("COHERENCE_OVEN_TEMP", errors)

    def test_roast_doneness_temperature_passes(self):
        # "Roast at 425°F until the thickest part reaches 165°F" sets the
        # oven at 425°F and reads 165°F as the doneness temperature: the
        # recipe stays sound.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][0]["text"] = (
            "Roast at 425°F until the thickest part reaches 165°F, 1 hour."
        )
        recipe["stepSections"][0]["steps"][0]["timers"] = [3600]
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Add the remaining olive oil and the onion to the skillet. "
            "Cook over medium heat until the onion softens, 4 to 5 minutes."
        )
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertEqual(found, set())

    def test_heating_step_without_temp_fails(self):
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][1]["text"] = "Cook the onion over no heat at all until softened."
        recipe["stepSections"][0]["steps"][1]["timers"] = []
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_HEAT_NO_TEMP", found)

    def test_heat_level_counts_as_temperature(self):
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][1]["text"] = "Add the onion over medium heat and cook until softened, 4 to 5 minutes."
        recipe["stepSections"][0]["steps"][1]["timers"] = [240]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertNotIn("COHERENCE_HEAT_NO_TEMP", found)

    def test_heat_verb_after_comma_counts(self):
        # "In a skillet, heat the oil" counts: the verb follows a comma.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "In a large skillet, heat the oil until it shimmers, 2 minutes."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = [120]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_HEAT_NO_TEMP", found)

    def test_cook_after_and_counts(self):
        # "Add the onions and cook until soft" counts: the verb follows
        # "and" mid-sentence.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Add the onions and cook until soft, 4 to 5 minutes."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = [240]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_HEAT_NO_TEMP", found)

    def test_brown_sugar_is_not_heating(self):
        # "brown sugar" in a mixing step is an ingredient, not heating.
        recipe = good_recipe()
        recipe["ingredientSections"][0]["lines"].append(
            {"text": "1/2 cup brown sugar", "amount": "0.5", "unit": "cup", "item": "brown sugar"}
        )
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Mix the butter and the brown sugar in a bowl, 2 minutes."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = [120]
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertNotIn("COHERENCE_HEAT_NO_TEMP", found)

    def test_new_heat_verbs_count(self):
        for verb_step in (
            "Bring the stock to a boil, 5 minutes.",
            "Melt the butter in the pan, 2 minutes.",
            "Reduce the liquid by half, 10 minutes.",
            "Braise the meat until tender, 90 minutes.",
            "Stew the tomatoes until thick, 30 minutes.",
        ):
            with self.subTest(step=verb_step):
                recipe = good_recipe()
                recipe["stepSections"][0]["steps"][1]["text"] = verb_step
                recipe["stepSections"][0]["steps"][1]["timers"] = []
                found = codes(check_mod.check_coherence(recipe, "x"))
                self.assertIn("COHERENCE_HEAT_NO_TEMP", found)

    def test_warm_water_is_not_heating(self):
        # "warm" here is an adjective on "water", a pantry exception, not
        # a heating step.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Whisk the yeast and warm water in a bowl until foamy, 5 minutes."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = []
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertNotIn("COHERENCE_HEAT_NO_TEMP", found)

    def test_brown_rice_is_not_heating(self):
        # "brown rice" is a food phrase, not rice being browned.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Stir in the beans and brown rice, 1 minute."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = []
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertNotIn("COHERENCE_HEAT_NO_TEMP", found)

    def test_toast_at_the_end_of_a_clause_is_a_food(self):
        # "toast" after "and" with nothing after it is the dish on the
        # plate, not the pan.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Serve the eggs with the bacon and toast."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = []
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertNotIn("COHERENCE_HEAT_NO_TEMP", found)

    def test_bring_without_a_boil_is_not_heating(self):
        # "bring" only heats when the clause brings something to a boil or
        # a simmer; bringing dough together is not heating.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Bring the dough together into a ball, 2 minutes."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = []
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertNotIn("COHERENCE_HEAT_NO_TEMP", found)

    def test_boil_water_counts_as_heating(self):
        # "boil water" heats: the food skip applies only to verbs that
        # double as adjectives ("warm", "brown", "toast"), so "water"
        # after "boil" does not excuse the missing temperature.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][1]["text"] = "Boil water in a kettle."
        recipe["stepSections"][0]["steps"][1]["timers"] = []
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_HEAT_NO_TEMP", found)

    def test_bring_across_and_to_a_boil_counts(self):
        # The "to a boil" search for "bring" crosses "and": "Bring the
        # broth and water to a boil." heats, like "Bring the broth to a
        # boil." does.
        recipe = good_recipe()
        recipe["stepSections"][0]["steps"][1]["text"] = (
            "Bring the broth and water to a boil."
        )
        recipe["stepSections"][0]["steps"][1]["timers"] = []
        found = codes(check_mod.check_coherence(recipe, "x"))
        self.assertIn("COHERENCE_HEAT_NO_TEMP", found)


class TestRunAll(unittest.TestCase):
    """End-to-end over a temporary repository tree."""

    def _write_repo(self, root, manifest=None, recipes=None):
        os.makedirs(os.path.join(root, "modules", "test-module", "recipes"))
        os.makedirs(os.path.join(root, "schemas"))
        for name in ("recipe-source", "module-source"):
            with open(os.path.join(root, "schemas", f"{name}.schema.json"), "w") as f:
                json.dump(check_mod.load_json(os.path.join(REPO_ROOT, "schemas", f"{name}.schema.json")), f)
        with open(os.path.join(root, "modules", "test-module", "module.json"), "w") as f:
            json.dump(manifest or good_module(), f)
        for recipe_id, recipe in (recipes or {"test-recipe": good_recipe()}).items():
            with open(os.path.join(root, "modules", "test-module", "recipes", f"{recipe_id}.json"), "w") as f:
                json.dump(recipe, f)

    def test_clean_tree_has_no_errors(self):
        with tempfile.TemporaryDirectory() as root:
            self._write_repo(root)
            findings = check_mod.run_all(root, base=None)
            errors = [f for f in findings if f.level == check_mod.ERROR]
            self.assertEqual(errors, [], msg=str(errors))

    def test_bad_recipe_surfaces_errors(self):
        with tempfile.TemporaryDirectory() as root:
            bad = good_recipe()
            bad["title"] = "Delicious Instant Pot Chicken"
            self._write_repo(root, recipes={"bad": bad})
            findings = check_mod.run_all(root, base=None)
            found = codes(findings)
            self.assertIn("WORDS_DENY_LIST", found)
            self.assertIn("WORDS_FILLER", found)

    def test_main_returns_zero_on_clean(self):
        with tempfile.TemporaryDirectory() as root:
            self._write_repo(root)
            status = check_mod.main(["--root", root, "--base", "nonexistent-ref"])
            self.assertEqual(status, 0)

    def test_main_returns_one_on_error(self):
        with tempfile.TemporaryDirectory() as root:
            bad = good_recipe()
            del bad["summary"]
            self._write_repo(root, recipes={"bad": bad})
            status = check_mod.main(["--root", root, "--base", "nonexistent-ref"])
            self.assertEqual(status, 1)


if __name__ == "__main__":
    unittest.main()