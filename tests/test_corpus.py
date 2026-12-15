"""Unit tests for the bad-recipe corpus.

The corpus proves the checks: every broken recipe must produce the finding
answers.json lists (an error, or a warning for the warning-class fixtures),
every control must be sound on its own, and every reviewer-defect recipe
must carry no machine-checkable error (the reviewer catches those).

Run from the repository root:
    python3 -m unittest discover -s tests -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import check as check_mod  # noqa: E402

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CORPUS = os.path.join(REPO_ROOT, "tests", "bad-recipes")

# Fixtures whose single defect is a warning by design.
WARNING_CLASS = {"food-without-line", "oven-marginal", "oil-marginal", "cook-time-mismatch"}


def findings_for(path):
    recipe = check_mod.load_json(path)
    schema, _ = check_mod.load_schemas(REPO_ROOT)
    found = []
    shape = check_mod.check_source_shape(recipe, schema, path)
    found += shape
    if any(f.level == check_mod.ERROR for f in shape):
        # A shape error is the recipe's defect; the content checks read a
        # recipe the schema already rejected. Same rule as run_all.
        return found
    found += check_mod.check_words(recipe, path)
    found += check_mod.check_prose(recipe, path)
    found += check_mod.check_coherence(recipe, path)
    return found


class TestCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.answers = check_mod.load_json(os.path.join(CORPUS, "answers.json"))
        cls.manifest = check_mod.load_json(os.path.join(CORPUS, "manifest.json"))

    def test_corpus_sizes(self):
        self.assertGreaterEqual(len(self.manifest["broken"]), 20)
        self.assertGreaterEqual(len(self.manifest["controls"]), 10)
        self.assertGreaterEqual(len(self.manifest["reviewer-defects"]), 5)

    def test_answers_cover_every_file(self):
        for group in ("broken", "controls", "reviewer-defects"):
            for name in self.manifest[group]:
                self.assertIn(name, self.answers[group], f"{name} missing from answers.json")
                entry = self.answers[group][name]
                self.assertTrue(os.path.exists(os.path.join(CORPUS, entry["file"])))

    def test_every_broken_recipe_is_caught(self):
        for name in self.manifest["broken"]:
            entry = self.answers["broken"][name]
            found = findings_for(os.path.join(CORPUS, entry["file"]))
            errors = [f for f in found if f.level == check_mod.ERROR]
            warnings = [f for f in found if f.level == check_mod.WARNING]
            if name in WARNING_CLASS:
                self.assertTrue(warnings, f"{name}: warning-class fixture produced no warning")
            else:
                self.assertTrue(errors, f"{name}: fixture produced no error")

    def test_every_broken_recipe_has_exactly_one_finding_code(self):
        # The corpus README: a broken recipe differs from its clean base in
        # exactly one way, so it produces exactly one finding code.
        for name in self.manifest["broken"]:
            entry = self.answers["broken"][name]
            found = findings_for(os.path.join(CORPUS, entry["file"]))
            found_codes = {f.code for f in found}
            self.assertEqual(
                len(found_codes), 1,
                f"{name}: expected exactly one finding code, got {sorted(found_codes)}:"
                f" {[f'{f.level} {f.code}: {f.message}' for f in found]}",
            )

    def test_every_control_is_sound(self):
        for name in self.manifest["controls"]:
            entry = self.answers["controls"][name]
            found = findings_for(os.path.join(CORPUS, entry["file"]))
            self.assertEqual(found, [], f"control {name} produced findings: {found}")

    def test_reviewer_defects_carry_no_machine_error(self):
        for name in self.manifest["reviewer-defects"]:
            entry = self.answers["reviewer-defects"][name]
            found = findings_for(os.path.join(CORPUS, entry["file"]))
            errors = [f for f in found if f.level == check_mod.ERROR]
            self.assertEqual(errors, [], f"{name}: script caught an error; the recipe carries a machine defect")

    def test_corpus_mode_passes(self):
        status = check_mod.main(["--corpus", CORPUS])
        self.assertEqual(status, 0)


if __name__ == "__main__":
    unittest.main()