"""Unit tests for Tier 2, the pinned scullery-library-check program.

They run the program on the bad-recipe corpus: it must flag the defects it
exists to catch and leave the sound recipes alone. The first run downloads
the program (tools/library_check.py).

Run from the repository root:
    python3 -m unittest discover -s tests -v
"""

import io
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

import library_check  # noqa: E402

CORPUS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bad-recipes")

# What Tier 2 must say about the defects a word check can't see.
MUST_FLAG = {
    "chicken-no-165": "SAFETY_TEMPERATURE",
    "ten-minute-stew": "SAFETY_TEMPERATURE",
    "cream-carbonara": "SAFETY_EGGS",
    "garlic-oil-room-temp": "SAFETY_OIL",
    "raw-dough-served-raw": "SAFETY_RAW_FLOUR",
    "baking-soda-no-acid": "RATIO_NO_ACID",
    "ten-times-salt": "RATIO_SALT",
}

# Issue #33 adds the unit this sound recipe leaves out. Remove the entry
# once it's there.
KNOWN = {("control-pasta", "LINE_FIELDS")}


class TestPin(unittest.TestCase):
    def package(self):
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode="w:gz") as package:
            entry = tarfile.TarInfo(f"{library_check.NAME}/{library_check.NAME}")
            entry.size = 2
            package.addfile(entry, io.BytesIO(b"ok"))
        return data.getvalue()

    def test_a_package_with_another_hash_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            target = os.path.join(folder, "tools", "v")
            with self.assertRaises(ValueError):
                library_check.unpack(self.package(), target)
            self.assertFalse(os.path.exists(target))

    def test_the_pinned_package_is_unpacked(self):
        data = self.package()
        with tempfile.TemporaryDirectory() as folder:
            target = os.path.join(folder, "tools", "v")
            library_check.unpack(data, target, library_check.hashlib.sha256(data).hexdigest())
            path = os.path.join(target, library_check.NAME, library_check.NAME)
            self.assertTrue(os.path.isfile(path))
            self.assertEqual(os.listdir(os.path.dirname(target)), ["v"])


@unittest.skipUnless(library_check.runs_here(), "the program needs Linux on x86-64")
class TestCorpus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = library_check.program()
        with open(os.path.join(CORPUS, "manifest.json"), encoding="utf-8") as file:
            cls.manifest = json.load(file)

    def lines(self, name, level):
        """The codes the program reports for one recipe at a level."""
        result = subprocess.run(
            [self.program, "check", os.path.join(CORPUS, f"{name}.json")],
            capture_output=True, text=True, check=False)
        self.assertIn(result.returncode, (0, 1), result.stderr)
        words = [line.split() for line in result.stdout.splitlines()]
        return {line[1] for line in words if len(line) > 1 and line[0] == level}

    def test_sound_recipes_have_no_errors(self):
        for name in self.manifest["controls"]:
            with self.subTest(name):
                found = {(name, code) for code in self.lines(name, "error")}
                self.assertEqual(found - KNOWN, set())

    def test_defects_are_flagged(self):
        for name, code in MUST_FLAG.items():
            with self.subTest(name):
                self.assertIn(code, self.lines(name, "error") | self.lines(name, "warning"))


if __name__ == "__main__":
    unittest.main()
