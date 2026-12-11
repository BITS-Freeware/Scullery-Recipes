"""Unit tests for tools/blind_corpus.py.

Run from the repository root:
    python3 -m unittest discover -s tests -v
"""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import blind_corpus  # noqa: E402

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CORPUS = os.path.join(REPO_ROOT, "tests", "bad-recipes")


class TestBlindCorpus(unittest.TestCase):
    def test_copies_every_recipe_under_neutral_names(self):
        with tempfile.TemporaryDirectory() as out:
            status = blind_corpus.main(["--corpus", CORPUS, "--out", out, "--seed", "1"])
            self.assertEqual(status, 0)
            names = sorted(os.listdir(out))
            self.assertEqual(len(names), 40)
            for name in names:
                self.assertRegex(name, r"^recipe-\d{2}\.json$")

    def test_replaces_ids_and_keeps_mapping_outside(self):
        with tempfile.TemporaryDirectory() as out:
            blind_corpus.main(["--corpus", CORPUS, "--out", out, "--seed", "2"])
            mapping_path = out + "-mapping.json"
            self.assertTrue(os.path.exists(mapping_path))
            mapping = json.load(open(mapping_path))
            self.assertEqual(len(mapping), 40)
            for neutral, source in mapping.items():
                self.assertNotIn(source, os.listdir(out))
                recipe = json.load(open(os.path.join(out, f"{neutral}.json")))
                self.assertEqual(recipe["id"], neutral)

    def test_never_copies_answers_or_manifest(self):
        with tempfile.TemporaryDirectory() as out:
            blind_corpus.main(["--corpus", CORPUS, "--out", out, "--seed", "3"])
            names = os.listdir(out)
            self.assertNotIn("answers.json", names)
            self.assertNotIn("manifest.json", names)

    def test_mapping_is_reproducible_with_a_seed(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            blind_corpus.main(["--corpus", CORPUS, "--out", a, "--seed", "7"])
            blind_corpus.main(["--corpus", CORPUS, "--out", b, "--seed", "7"])
            self.assertEqual(
                json.load(open(a + "-mapping.json")),
                json.load(open(b + "-mapping.json")),
            )


if __name__ == "__main__":
    unittest.main()