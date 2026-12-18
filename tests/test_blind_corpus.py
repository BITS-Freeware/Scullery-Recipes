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
import check as check_mod  # noqa: E402

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CORPUS = os.path.join(REPO_ROOT, "tests", "bad-recipes")


def expected_count():
    """The number of recipes the blind copy must hold, from the manifest."""
    with open(os.path.join(CORPUS, "manifest.json"), encoding="utf-8") as handle:
        manifest = json.load(handle)
    return sum(len(manifest.get(group, [])) for group in blind_corpus.GROUPS)


def source_names():
    """Every source file name and base name in the corpus."""
    with open(os.path.join(CORPUS, "manifest.json"), encoding="utf-8") as handle:
        manifest = json.load(handle)
    with open(os.path.join(CORPUS, "answers.json"), encoding="utf-8") as handle:
        answers = json.load(handle)
    names = set()
    for group in blind_corpus.GROUPS:
        for name in manifest.get(group, []):
            file_name = answers[group][name]["file"]
            names.add(file_name)
            names.add(os.path.splitext(file_name)[0])
    return names


class TestBlindCorpus(unittest.TestCase):
    def test_copies_every_recipe_under_neutral_names(self):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as mapdir:
            mapping_path = os.path.join(mapdir, "mapping.json")
            status = blind_corpus.main(
                ["--corpus", CORPUS, "--out", out, "--mapping", mapping_path, "--seed", "1"]
            )
            self.assertEqual(status, 0)
            names = sorted(os.listdir(out))
            self.assertIn(blind_corpus.REPORT_NAME, names)
            recipe_names = [n for n in names if n != blind_corpus.REPORT_NAME]
            self.assertEqual(len(recipe_names), expected_count())
            for name in recipe_names:
                self.assertRegex(name, r"^recipe-\d{2}\.json$")

    def test_replaces_ids_and_keeps_mapping_outside(self):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as mapdir:
            mapping_path = os.path.join(mapdir, "mapping.json")
            blind_corpus.main(
                ["--corpus", CORPUS, "--out", out, "--mapping", mapping_path, "--seed", "2"]
            )
            self.assertTrue(os.path.exists(mapping_path))
            mapping = json.load(open(mapping_path, encoding="utf-8"))
            self.assertEqual(len(mapping), expected_count())
            for neutral, source in mapping.items():
                self.assertNotIn(source, os.listdir(out))
                recipe = json.load(open(os.path.join(out, f"{neutral}.json"), encoding="utf-8"))
                self.assertEqual(recipe["id"], neutral)

    def test_no_copied_file_contains_a_source_name(self):
        """The reviewer must not learn which defect each file carries, so
        no source file name or base name may appear anywhere in a copied
        file's text, not just in the id and sourceURL fields."""
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as mapdir:
            mapping_path = os.path.join(mapdir, "mapping.json")
            blind_corpus.main(
                ["--corpus", CORPUS, "--out", out, "--mapping", mapping_path, "--seed", "9"]
            )
            banned = source_names()
            self.assertTrue(banned)
            for name in sorted(os.listdir(out)):
                with open(os.path.join(out, name), encoding="utf-8") as handle:
                    text = handle.read()
                for word in banned:
                    self.assertNotIn(word, text, f"{name} leaks the source name {word}")

    def test_refuses_a_non_empty_output_directory(self):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as mapdir:
            stale = os.path.join(out, "recipe-01.json")
            with open(stale, "w", encoding="utf-8") as handle:
                handle.write("{}")
            mapping_path = os.path.join(mapdir, "mapping.json")
            status = blind_corpus.main(
                ["--corpus", CORPUS, "--out", out, "--mapping", mapping_path, "--seed", "4"]
            )
            self.assertEqual(status, 1)
            self.assertEqual(sorted(os.listdir(out)), ["recipe-01.json"])
            self.assertFalse(os.path.exists(mapping_path))

    def test_accepts_an_empty_output_directory(self):
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as mapdir:
            out = os.path.join(root, "blind")
            os.makedirs(out)  # exists but holds nothing; stale files must be refused, empties accepted
            mapping_path = os.path.join(mapdir, "mapping.json")
            status = blind_corpus.main(
                ["--corpus", CORPUS, "--out", out, "--mapping", mapping_path, "--seed", "5"]
            )
            self.assertEqual(status, 0)
            # the copies plus the check report
            self.assertEqual(len(os.listdir(out)), expected_count() + 1)

    def test_never_copies_answers_or_manifest(self):
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as mapdir:
            mapping_path = os.path.join(mapdir, "mapping.json")
            blind_corpus.main(
                ["--corpus", CORPUS, "--out", out, "--mapping", mapping_path, "--seed", "3"]
            )
            names = os.listdir(out)
            self.assertNotIn("answers.json", names)
            self.assertNotIn("manifest.json", names)

    def test_mapping_is_reproducible_with_a_seed(self):
        with (
            tempfile.TemporaryDirectory() as a,
            tempfile.TemporaryDirectory() as b,
            tempfile.TemporaryDirectory() as mapdir,
        ):
            blind_corpus.main(
                ["--corpus", CORPUS, "--out", a, "--mapping", os.path.join(mapdir, "a.json"), "--seed", "7"]
            )
            blind_corpus.main(
                ["--corpus", CORPUS, "--out", b, "--mapping", os.path.join(mapdir, "b.json"), "--seed", "7"]
            )
            self.assertEqual(
                json.load(open(os.path.join(mapdir, "a.json"), encoding="utf-8")),
                json.load(open(os.path.join(mapdir, "b.json"), encoding="utf-8")),
            )

    def test_check_report_lists_each_copies_findings(self):
        """The report must mirror what tools/check.py finds in each copy,
        under the neutral name, so the blind review starts after the
        checks."""
        with tempfile.TemporaryDirectory() as out, tempfile.TemporaryDirectory() as mapdir:
            mapping_path = os.path.join(mapdir, "mapping.json")
            blind_corpus.main(
                ["--corpus", CORPUS, "--out", out, "--mapping", mapping_path, "--seed", "11"]
            )
            report_path = os.path.join(out, blind_corpus.REPORT_NAME)
            self.assertTrue(os.path.exists(report_path))
            with open(report_path, encoding="utf-8") as handle:
                report = handle.read()
            mapping = json.load(open(mapping_path, encoding="utf-8"))
            schema, _ = check_mod.load_schemas(REPO_ROOT)
            sections = {}
            current = None
            for line in report.splitlines():
                if line.startswith("recipe-"):
                    current = line.split(":")[0]
                    sections[current] = []
                elif current is not None and line.startswith("  "):
                    sections[current].append(line.strip())
            self.assertEqual(sorted(sections), sorted(f"{n}.json" for n in mapping))
            for neutral in mapping:
                recipe = json.load(open(os.path.join(out, f"{neutral}.json"), encoding="utf-8"))
                expected = [
                    f"{f.level} {f.code}: {f.message}"
                    for f in blind_corpus.findings_for(recipe, schema, neutral)
                ]
                self.assertEqual(
                    sections[f"{neutral}.json"],
                    expected,
                    f"{neutral}: report section does not match the checks",
                )


if __name__ == "__main__":
    unittest.main()