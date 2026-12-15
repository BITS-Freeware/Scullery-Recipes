#!/usr/bin/env python3
"""Tier 1 checks for the Scullery Recipe Library.

Runs the prose, identity, version-bump, source-shape, and duplicate checks
from the roadmap's "Quality checks and CI" section, plus the coherence
checks that run before the Tier 2 binary exists. Tier 2 (the pinned
scullery-library-check binary) does everything the app itself reads; this
script never replaces it.

Usage:
    python3 tools/check.py [--root ROOT] [--base REF]

Requires the Python standard library plus jsonschema pinned to
JSONSCHEMA_PIN below. Exit status: 1 when any error was found, 0 otherwise.
Warnings are reported but do not fail the build; the reviewer clears them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import namedtuple

try:
    import jsonschema
except ImportError:
    sys.exit("jsonschema is required; install the pinned version (see validate.yml)")

JSONSCHEMA_PIN = "4.26.0"

ERROR = "error"
WARNING = "warning"

Finding = namedtuple("Finding", "level code where message")

# ---------------------------------------------------------------------------
# Word lists. STYLE.md (a later setup pull request) is the source of truth
# for the writing standard; these lists mirror the roadmap's deny, allow,
# and banned-form rules until then.
# ---------------------------------------------------------------------------

# Brands, appliances, shows, events, and diet programs, each with its
# generic replacement noted in the roadmap. Matched case-insensitively.
DENY_LIST = [
    "michelin",
    "crock-pot",
    "instant pot",
    "microplane",
    "bundt",
    "kitchenaid",
    "vitamix",
    "cuisinart",
    "pyrex",
    "ziploc",
    "saran",
    "nutella",
    "velveeta",
    "ro-tel",
    "bisquick",
    "cool whip",
    "crisco",
    "jell-o",
    "old bay",
    "tabasco",
    "kahlúa",
    "kahlua",
    "oreo",
    "rice krispies",
    "fritos",
    "tater tots",
    "spam",
    "super bowl",
    "march madness",
    "top chef",
    "iron chef",
    "barefoot contessa",
    "food network",
    "chef's table",
    "chefs table",
    "whole30",
    "weight watchers",
]

# Traditional dish names and protected names that name only the real
# product. Text covered by an allow-listed phrase is skipped before the
# deny list runs.
ALLOW_LIST = [
    "caesar salad",
    "beef stroganoff",
    "stroganoff",
    "pavlova",
    "beef wellington",
    "peach melba",
    "chicken cordon bleu",
    "parmigiano reggiano",
    "champagne",
    "roquefort",
    "prosciutto di parma",
]

# Banned filler in titles, headnotes, and steps.
FILLER_WORDS = ["delicious", "easy"]

# Certification terms; never used in a recipe.
CERTIFICATION_TERMS = ["kosher", "halal"]

# Ingredients every kitchen has; a step may mention them with no line.
# Tier 2 applies this set when it reruns the food check against the
# ingredient tree.
PANTRY_EXCEPTIONS = {"water", "ice"}

# Common foods the coherence food-without-a-line check looks for in step
# text. Tier 2 reruns this against the ingredient tree instead of a list.
COMMON_FOODS = [
    "chicken", "beef", "pork", "bacon", "ham", "steak", "ground meat",
    "fish", "salmon", "shrimp", "tuna", "cod", "anchovy", "anchovies",
    "egg", "eggs", "milk", "cream", "butter", "cheese", "yogurt", "sour cream",
    "onion", "onions", "garlic", "rice", "pasta", "flour", "sugar",
    "tomato", "tomatoes", "potato", "potatoes", "basil", "cilantro",
    "parsley", "oregano", "lemon", "lime", "vinegar", "soy sauce",
    "stock", "broth", "wine", "beer", "honey", "mustard", "mayonnaise",
    "bread", "tortilla", "tortillas", "noodles", "beans", "lentils",
    "tofu", "mushroom", "mushrooms", "spinach", "cabbage", "carrot",
    "carrots", "pepper", "peppers", "olive oil", "vegetable oil",
    "coconut milk", "peanuts", "walnuts", "almonds", "chocolate",
]

# Verb+next-word pairs that name a food rather than an action: a heat verb
# followed by one of these is an adjective on the food ("warm water",
# "brown rice"), not heating. The recipe's own ingredient lines and the
# pantry exceptions cover most pairs; this short list covers the rest that
# Tier 1 has to know by heart.
FOOD_PHRASES = {"warm water", "brown rice", "brown sugar"}

# Words that mark a heat level, an acceptable stand-in for a temperature.
HEAT_LEVELS = ["low", "medium", "high", "hot"]

# Verbs that mean a step heats something.
HEAT_VERBS = [
    "bake", "boil", "braise", "broil", "brown", "bring", "caramelize",
    "cook", "deep-fry", "fry", "grill", "heat", "melt", "poach",
    "preheat", "reduce", "roast", "sauté", "saute", "sear", "simmer",
    "stew", "steam", "toast", "warm",
]

TIME_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:to\s*(\d+(?:\.\d+)?))?\s*(seconds?|minutes?|hours?)",
    re.IGNORECASE,
)
FAHRENHEIT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*°\s*F")
CELSIUS_RE = re.compile(r"(\d+(?:\.\d+)?)\s*°\s*C")
PARENTHETICAL_RE = re.compile(
    r"\(\s*\d+(?:\.\d+)?\s*(?:-|–|to)?\s*\d*\.?\d*\s*"
    r"(?:ounce|oz|pound|lb|gram|g|kilogram|kg|cup|tablespoon|teaspoon)?\s*\)",
    re.IGNORECASE,
)
JUICE_ZEST_RE = re.compile(r"\b(juice|zest)\s+of\b", re.IGNORECASE)
UNIT_ON_WHOLE_ITEM_RE = re.compile(r"\b\d+\s+(?:piece|pieces)\b", re.IGNORECASE)

UNIT_SECONDS = {"second": 1, "minute": 60, "hour": 3600}


def _sentence_split(text: str) -> list[str]:
    """Split text into sentences on ., !, and question marks."""
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p for p in parts if p]


def _word_count(text: str) -> int:
    return len(text.split())


def _time_seconds(match: re.Match) -> int:
    low = float(match.group(1))
    unit = match.group(3).lower().rstrip("s")
    return int(low * UNIT_SECONDS[unit])


def _normalize_title(title: str) -> str:
    return re.sub(r"[^a-z0-9 ]", "", title.lower()).strip()


def _strip_allow_listed(text: str) -> str:
    for phrase in ALLOW_LIST:
        text = re.sub(re.escape(phrase), " ", text, flags=re.IGNORECASE)
    return text


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


def load_json(path: str):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def find_modules(root: str) -> list[str]:
    modules_dir = os.path.join(root, "modules")
    if not os.path.isdir(modules_dir):
        return []
    return sorted(
        name
        for name in os.listdir(modules_dir)
        if os.path.isdir(os.path.join(modules_dir, name))
    )


def load_module(root: str, slug: str):
    """Return (manifest, {recipe_id: (path, data)}) or raise on bad JSON."""
    manifest_path = os.path.join(root, "modules", slug, "module.json")
    manifest = load_json(manifest_path)
    recipes = {}
    recipes_dir = os.path.join(root, "modules", slug, "recipes")
    if os.path.isdir(recipes_dir):
        for name in sorted(os.listdir(recipes_dir)):
            if not name.endswith(".json"):
                continue
            path = os.path.join(recipes_dir, name)
            recipes[os.path.splitext(name)[0]] = (path, load_json(path))
    return manifest, recipes


def load_overlaps(root: str) -> list[dict]:
    path = os.path.join(root, "overlaps.json")
    if not os.path.exists(path):
        return []
    data = load_json(path)
    if not isinstance(data, list):
        raise ValueError("overlaps.json must be a list")
    return data


def load_schemas(root: str):
    schemas_dir = os.path.join(root, "schemas")
    recipe_schema = load_json(os.path.join(schemas_dir, "recipe-source.schema.json"))
    module_schema = load_json(os.path.join(schemas_dir, "module-source.schema.json"))
    return recipe_schema, module_schema


# ---------------------------------------------------------------------------
# The base (origin/main) provider, used by the identity and version checks
# ---------------------------------------------------------------------------


class GitBase:
    """Reads module state from a git reference, usually origin/main."""

    def __init__(self, root: str, ref: str = "origin/main"):
        self.root = root
        self.ref = ref
        self._available = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", ref],
            cwd=root, capture_output=True,
        ).returncode == 0

    @property
    def available(self) -> bool:
        return self._available

    def _show(self, path: str):
        result = subprocess.run(
            ["git", "show", f"{self.ref}:{path}"],
            cwd=self.root, capture_output=True,
        )
        if result.returncode != 0:
            return None
        return json.loads(result.stdout.decode("utf-8"))

    def manifest(self, slug: str):
        return self._show(f"modules/{slug}/module.json")

    def recipe_ids(self, slug: str) -> set[str]:
        result = subprocess.run(
            ["git", "ls-tree", "--name-only", f"{self.ref}:modules/{slug}/recipes"],
            cwd=self.root, capture_output=True,
        )
        if result.returncode != 0:
            return set()
        names = result.stdout.decode("utf-8").split()
        return {os.path.splitext(n)[0] for n in names if n.endswith(".json")}

def _module_fingerprint(manifest: dict, recipes: dict) -> str:
    """SHA-256 over the module's content, with the version value removed,
    so a pure version bump does not count as a content change. Recipes maps
    recipe_id -> (path, data)."""
    hasher = hashlib.sha256()
    payload = {
        "manifest": {k: v for k, v in manifest.items() if k != "version"},
        "recipes": {rid: data for rid, (_, data) in recipes.items()},
    }
    hasher.update(json.dumps(payload, sort_keys=True).encode("utf-8"))
    return hasher.hexdigest()


class DictBase:
    """An in-memory base for tests: {slug: {"manifest":…, "recipes": {id: data}}}."""

    def __init__(self, modules: dict | None = None):
        self._modules = modules or {}

    @property
    def available(self) -> bool:
        return True

    def manifest(self, slug: str):
        entry = self._modules.get(slug)
        return entry["manifest"] if entry else None

    def recipe_ids(self, slug: str) -> set[str]:
        entry = self._modules.get(slug)
        return set(entry["recipes"].keys()) if entry else set()


# ---------------------------------------------------------------------------
# Source shape
# ---------------------------------------------------------------------------


def check_source_shape(recipe: dict, schema, where: str) -> list[Finding]:
    findings = []
    validator = jsonschema.Draft202012Validator(schema)
    for error in sorted(validator.iter_errors(recipe), key=lambda e: list(e.path)):
        location = "/".join(str(part) for part in error.path) or "(root)"
        findings.append(
            Finding(ERROR, "SHAPE_RECIPE", f"{where}#{location}", error.message)
        )
    return findings


def check_module_shape(manifest: dict, schema, where: str) -> list[Finding]:
    findings = []
    validator = jsonschema.Draft202012Validator(schema)
    for error in sorted(validator.iter_errors(manifest), key=lambda e: list(e.path)):
        location = "/".join(str(part) for part in error.path) or "(root)"
        findings.append(
            Finding(ERROR, "SHAPE_MODULE", f"{where}#{location}", error.message)
        )
    return findings


# ---------------------------------------------------------------------------
# Identity
# ---------------------------------------------------------------------------


def check_identity(slug: str, manifest: dict, recipes: dict, base) -> list[Finding]:
    findings = []
    seen: dict[str, str] = {}
    for recipe_id, (path, data) in recipes.items():
        file_id = os.path.splitext(os.path.basename(path))[0]
        if data.get("id") != file_id:
            findings.append(
                Finding(
                    ERROR,
                    "IDENTITY_FILENAME",
                    path,
                    f"file name '{file_id}' differs from recipe id '{data.get('id')}'",
                )
            )
        if data.get("id") in seen:
            findings.append(
                Finding(
                    ERROR,
                    "IDENTITY_DUPLICATE",
                    path,
                    f"recipe id '{data['id']}' repeats in the library"
                    f" (also in {seen[data['id']]})",
                )
            )
        seen[data.get("id")] = path

    expected_id = f"cc.scullery.library.{slug}"
    if manifest.get("id") != expected_id:
        findings.append(
            Finding(
                ERROR,
                "IDENTITY_MODULE_ID",
                f"modules/{slug}/module.json",
                f"module id '{manifest.get('id')}' should be '{expected_id}'",
            )
        )

    if base is not None and base.available:
        base_ids = base.recipe_ids(slug)
        removed = base_ids - set(recipes.keys())
        if removed:
            base_manifest = base.manifest(slug)
            base_version = (base_manifest or {}).get("version", "0.0.0")
            current_version = manifest.get("version", "0.0.0")
            base_major = int(base_version.split(".")[0])
            current_major = int(current_version.split(".")[0])
            if current_major <= base_major:
                findings.append(
                    Finding(
                        ERROR,
                        "IDENTITY_REMOVED",
                        f"modules/{slug}",
                        "released recipe ids "
                        f"({', '.join(sorted(removed))}) were removed without a"
                        f" major version bump ({base_version} -> {current_version})",
                    )
                )
    return findings


# ---------------------------------------------------------------------------
# Versions
# ---------------------------------------------------------------------------


def check_versions(slug: str, manifest: dict, recipes: dict, base) -> list[Finding]:
    findings = []
    if base is None or not base.available:
        return findings
    base_manifest = base.manifest(slug)
    if base_manifest is None:
        return findings  # New module; nothing released to compare against.

    base_version = base_manifest.get("version")
    current_version = manifest.get("version")
    base_fp = _module_fingerprint(base_manifest, _base_recipes(base, slug))
    current_fp = _module_fingerprint(manifest, recipes)
    if base_fp == current_fp:
        return findings

    if base_version == current_version:
        findings.append(
            Finding(
                ERROR,
                "VERSION_NO_BUMP",
                f"modules/{slug}/module.json",
                f"module content changed without a version bump (still {current_version})",
            )
        )
    else:
        base_parts = [int(p) for p in str(base_version).split(".")]
        current_parts = [int(p) for p in str(current_version).split(".")]
        if current_parts < base_parts:
            findings.append(
                Finding(
                    ERROR,
                    "VERSION_DOWNGRADE",
                    f"modules/{slug}/module.json",
                    f"version went backwards ({base_version} -> {current_version});"
                    " a released version is never changed or re-signed",
                )
            )
    return findings


def _base_recipes(base, slug: str) -> dict:
    """Read a base module's recipes from the base; empty when unavailable."""
    if isinstance(base, DictBase):
        entry = base._modules.get(slug) or {}
        return {rid: (None, data) for rid, data in entry.get("recipes", {}).items()}
    recipes = {}
    if not isinstance(base, GitBase):
        return recipes
    for recipe_id in base.recipe_ids(slug):
        data = base._show(f"modules/{slug}/recipes/{recipe_id}.json")
        if data is not None:
            recipes[recipe_id] = (f"modules/{slug}/recipes/{recipe_id}.json", data)
    return recipes


# ---------------------------------------------------------------------------
# Words: deny list, filler, certification terms, banned forms
# ---------------------------------------------------------------------------


def _check_text_for_words(text: str, where: str, findings: list, *, lines: bool = False):
    if not text:
        return
    stripped = _strip_allow_listed(text)
    lowered = stripped.lower()
    for term in DENY_LIST:
        if re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", lowered):
            findings.append(
                Finding(ERROR, "WORDS_DENY_LIST", where, f"deny-listed term '{term}'")
            )
    for term in FILLER_WORDS:
        if re.search(rf"(?<![a-z0-9]){term}(?![a-z0-9])", lowered):
            findings.append(
                Finding(ERROR, "WORDS_FILLER", where, f"banned filler word '{term}'")
            )
    for term in CERTIFICATION_TERMS:
        if re.search(rf"(?<![a-z0-9]){term}(?![a-z0-9])", lowered):
            findings.append(
                Finding(
                    ERROR, "WORDS_CERTIFICATION", where,
                    f"certification term '{term}' is never used in a recipe",
                )
            )
    if lines:
        if PARENTHETICAL_RE.search(text):
            findings.append(
                Finding(
                    ERROR, "WORDS_BANNED_FORM", where,
                    "parenthetical equivalent such as '1 (14-ounce) can'; write the"
                    " amount as its own field",
                )
            )
        if JUICE_ZEST_RE.search(text):
            findings.append(
                Finding(
                    ERROR, "WORDS_BANNED_FORM", where,
                    "'juice of' and 'zest of' phrasings are banned; write"
                    " '1 lemon, juiced'",
                )
            )
        if UNIT_ON_WHOLE_ITEM_RE.search(text):
            findings.append(
                Finding(
                    ERROR, "WORDS_BANNED_FORM", where,
                    "units on whole items such as '2 piece eggs' are banned",
                )
            )


def check_words(recipe: dict, where: str) -> list[Finding]:
    findings = []
    _check_text_for_words(recipe.get("title", ""), f"{where}#title", findings)
    _check_text_for_words(recipe.get("summary", ""), f"{where}#summary", findings)
    if recipe.get("notes"):
        _check_text_for_words(recipe["notes"], f"{where}#notes", findings)
    for section in recipe.get("ingredientSections", []):
        for line in section.get("lines", []):
            _check_text_for_words(
                line.get("text", ""), f"{where}#line '{line.get('text', '')}'",
                findings, lines=True,
            )
    for section in recipe.get("stepSections", []):
        for step in section.get("steps", []):
            _check_text_for_words(
                step.get("text", ""),
                f"{where}#step '{step.get('text', '')[:40]}...'",
                findings,
            )
    return findings


# ---------------------------------------------------------------------------
# Duplicates
# ---------------------------------------------------------------------------


def _ingredient_items(recipe: dict) -> set[str]:
    items = set()
    for section in recipe.get("ingredientSections", []):
        for line in section.get("lines", []):
            item = line.get("item")
            if item:
                items.add(item.lower())
    return items


def check_duplicates(library: dict[str, dict], overlaps: list[dict]) -> list[Finding]:
    """library maps '<slug>/<recipe_id>' to recipe data."""
    findings = []
    exempt = {
        tuple(sorted(entry.get("pair", [])))
        for entry in overlaps
    }
    entries = sorted(library.items())
    titles: dict[str, str] = {}
    for key, recipe in entries:
        norm = _normalize_title(recipe.get("title", ""))
        if norm in titles:
            findings.append(
                Finding(
                    ERROR, "DUPLICATE_TITLE", key,
                    f"normalized title matches {titles[norm]}",
                )
            )
        titles[norm] = key

    for i, (key_a, recipe_a) in enumerate(entries):
        items_a = _ingredient_items(recipe_a)
        if not items_a:
            continue
        for key_b, recipe_b in entries[i + 1:]:
            items_b = _ingredient_items(recipe_b)
            if not items_b:
                continue
            overlap = len(items_a & items_b) / min(len(items_a), len(items_b))
            if overlap > 0.8:
                pair = tuple(sorted([key_a, key_b]))
                if pair in exempt:
                    continue
                findings.append(
                    Finding(
                        ERROR, "DUPLICATE_INGREDIENTS", key_b,
                        f"ingredient sets overlap {overlap:.0%} with {key_a};"
                        " list the pair in overlaps.json with a reason or"
                        " differentiate the dishes",
                    )
                )
    return findings


# ---------------------------------------------------------------------------
# Prose
# ---------------------------------------------------------------------------


def check_prose(recipe: dict, where: str) -> list[Finding]:
    findings = []
    summary = recipe.get("summary", "")
    if not summary or not summary.strip():
        findings.append(
            Finding(ERROR, "PROSE_HEADNOTE", where, "recipe has no headnote")
        )
    else:
        for sentence in _sentence_split(summary):
            if _word_count(sentence) > 30:
                findings.append(
                    Finding(
                        ERROR, "PROSE_SENTENCE_WORDS", f"{where}#summary",
                        f"sentence of {_word_count(sentence)} words exceeds 30",
                    )
                )

    yield_data = recipe.get("yield") or {}
    if not yield_data.get("amount") or not yield_data.get("unit"):
        findings.append(
            Finding(ERROR, "PROSE_YIELD", where, "recipe has no yield")
        )

    times = recipe.get("times") or {}
    if not all(key in times for key in ("prep", "cook", "total")):
        findings.append(
            Finding(ERROR, "PROSE_TIMES", where, "recipe has no times")
        )

    for section in recipe.get("stepSections", []):
        for step in section.get("steps", []):
            text = step.get("text", "")
            sentences = _sentence_split(text)
            if len(sentences) > 3:
                findings.append(
                    Finding(
                        ERROR, "PROSE_STEP_SENTENCES",
                        f"{where}#step '{text[:40]}...'",
                        f"step has {len(sentences)} sentences; three at most",
                    )
                )
            for sentence in sentences:
                if _word_count(sentence) > 30:
                    findings.append(
                        Finding(
                            ERROR, "PROSE_SENTENCE_WORDS",
                            f"{where}#step '{text[:40]}...'",
                            f"sentence of {_word_count(sentence)} words exceeds 30",
                        )
                    )
    return findings


# ---------------------------------------------------------------------------
# Coherence checks (run before the Tier 2 binary exists)
# ---------------------------------------------------------------------------


def _all_lines(recipe: dict):
    for section in recipe.get("ingredientSections", []):
        for line in section.get("lines", []):
            yield section, line


def _all_steps(recipe: dict):
    for section in recipe.get("stepSections", []):
        for step in section.get("steps", []):
            yield section, step


def _word_in(text: str, word: str) -> bool:
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", text))


def _item_tokens(text: str) -> list[str]:
    """The head noun of an ingredient name: its last word. 'boneless
    chicken thighs' matches a step's 'thighs' or 'thigh'; 'unsalted
    butter' matches a step's 'butter'; 'tomatoes' matches a step's
    'tomato'. Matching only the head noun, singular or plural, keeps a
    sound recipe from failing on a modifier the steps never repeat.
    Tier 2 reruns this against the ingredient tree instead."""
    words = [t for t in re.findall(r"[a-z]+", text.lower()) if len(t) >= 3]
    if not words:
        return []
    return [words[-1]]


def _head_noun_forms(head: str) -> list[str]:
    """Singular and plural forms of a head noun: 'tomato' matches
    'tomatoes', 'thighs' matches 'thigh', and 'cherry' matches
    'cherries'."""
    forms = {head, head + "s", head + "es"}
    if head.endswith("s") and len(head) > 3:
        base = head[:-1]
        forms |= {base, base + "s", base + "es"}
    if head.endswith("es") and len(head) > 4:
        base = head[:-2]
        forms |= {base, base + "s", base + "es"}
    if head.endswith("y") and len(head) > 2 and head[-2] not in "aeiou":
        base = head[:-1]
        forms |= {base + "ies", base + "y"}
    if head.endswith("ies") and len(head) > 4 and head[-4] not in "aeiou":
        base = head[:-3]
        forms |= {base + "y", base + "ies"}
    return sorted(forms, key=len, reverse=True)


def _item_used(item: str, steps_joined: str) -> bool:
    if not item:
        return False
    tokens = _item_tokens(item)
    if not tokens:
        return False
    for token in tokens:
        if any(
            _word_in(steps_joined, form) for form in _head_noun_forms(token)
        ):
            return True
    return False


def _verb_counts_as_heating(verb: str, after: str, line_items: set[str]) -> bool:
    """Whether a heat verb at the start of a clause really heats something.

    `after` is the text following the verb, up to the end of the sentence.
    Three shapes are not heating: "bring" counts only when the rest of the
    sentence, up to a comma, semicolon, or "then", brings something to a
    boil or a simmer — the search crosses "and", so "bring the broth and
    water to a boil" counts; "toast" and "stew" standing alone at the end
    of a clause are the dish, not the action; and "warm", "brown", or
    "toast" before a food — a FOOD_PHRASES entry, a pantry exception, or
    an ingredient line of this recipe — is an adjective on that food
    ("warm water", "brown rice"). The food skip applies only to those
    three verbs, which double as adjectives; "boil water" still heats.
    """
    if verb == "bring":
        scope = re.split(r"[,;]|\bthen\b", after, maxsplit=1)[0]
        return bool(re.search(r"\bto a (?:boil|simmer)\b", scope))
    clause = re.split(r"[,;]|\band\b|\bthen\b", after, maxsplit=1)[0]
    words = re.sub(r"[^\w\s]", " ", clause).split()
    if verb in ("toast", "stew") and not words:
        return False
    if verb in ("warm", "brown", "toast"):
        pair = f"{verb} {words[0]}" if words else verb
        if pair in FOOD_PHRASES:
            return False
        if words and words[0] in PANTRY_EXCEPTIONS:
            return False
        if any(item == pair or item.startswith(pair + " ") for item in line_items):
            return False
    return True


def check_coherence(recipe: dict, where: str) -> list[Finding]:
    findings = []
    steps_text = [step.get("text", "") for _, step in _all_steps(recipe)]
    steps_joined = " ".join(steps_text).lower()

    # An unused section is reported once, as the section; its lines are
    # not reported separately.
    unused_sections = set()
    for section in recipe.get("ingredientSections", []):
        section_name = (section.get("name") or "").lower()
        name_used = _item_used(section_name, steps_joined)
        lines_used = any(_item_used(line.get("item", "").lower(), steps_joined)
                         for line in section.get("lines", []))
        if not (name_used or lines_used):
            unused_sections.add(id(section))
            findings.append(
                Finding(
                    ERROR, "COHERENCE_SECTION_UNUSED", where,
                    f"ingredient section '{section.get('name', '')}' is never used",
                )
            )

    # Every ingredient line is used in some step, by its item or by its
    # section's name. Lines of an unused section are not reported; the
    # section carries the defect.
    for section, line in _all_lines(recipe):
        if id(section) in unused_sections:
            continue
        item = (line.get("item") or "").lower()
        section_name = (section.get("name") or "").lower()
        used = _item_used(item, steps_joined)
        if not used and _item_used(section_name, steps_joined):
            used = True
        if not used:
            findings.append(
                Finding(
                    ERROR, "COHERENCE_LINE_UNUSED", where,
                    f"ingredient line '{line.get('text', '')}' is never used in a step",
                )
            )

    # A step uses a food with no line (warning the reviewer must clear).
    line_words = " ".join(
        [line.get("item", "") for _, line in _all_lines(recipe)]
        + [line.get("text", "") for _, line in _all_lines(recipe)]
    ).lower()
    for text in steps_text:
        lowered = text.lower()
        for food in COMMON_FOODS:
            if re.search(rf"(?<![a-z]){re.escape(food)}(?![a-z])", lowered) and food not in line_words:
                findings.append(
                    Finding(
                        WARNING, "COHERENCE_FOOD_NO_LINE", where,
                        f"step mentions '{food}' with no ingredient line;"
                        " the reviewer must clear it",
                    )
                )

    # Each timer equals the lower bound of the time in its step.
    for _, step in _all_steps(recipe):
        text = step.get("text", "")
        timers = step.get("timers", [])
        bounds = {_time_seconds(m) for m in TIME_RE.finditer(text)}
        for timer in timers:
            if timer not in bounds:
                findings.append(
                    Finding(
                        ERROR, "COHERENCE_TIMER", where,
                        f"timer {timer}s does not match a time in the step"
                        f" '{text[:60]}' (lower bounds: {sorted(bounds)})",
                    )
                )

    # total is at least prep + cook.
    times = recipe.get("times") or {}
    prep, cook, total = times.get("prep"), times.get("cook"), times.get("total")
    if None not in (prep, cook, total) and total < prep + cook:
        findings.append(
            Finding(
                ERROR, "COHERENCE_TOTAL_TIME", where,
                f"total {total}s is less than prep {prep}s + cook {cook}s",
            )
        )

    # Step durations add up to within 25% of cook (warning). Each time in
    # a step counts once, with its lower bound; two steps of "5 minutes"
    # add up as two steps.
    if None not in (cook,) and cook > 0:
        durations = []
        for text in steps_text:
            for match in TIME_RE.finditer(text):
                durations.append(_time_seconds(match))
        summed = sum(durations)
        if summed < cook * 0.75:
            findings.append(
                Finding(
                    WARNING, "COHERENCE_COOK_TIME", where,
                    f"step durations add up to {summed}s, more than 25% below"
                    f" cook time {cook}s",
                )
            )

    # Every °C is within 3° of its °F, checked per sentence so a lone °C in
    # one sentence is not excused by an unrelated °F in the next.
    for text in steps_text:
        for sentence in _sentence_split(text):
            celsius = [float(m) for m in CELSIUS_RE.findall(sentence)]
            fahrenheit = [float(m) for m in FAHRENHEIT_RE.findall(sentence)]
            for c in celsius:
                if not any(abs(c - (f - 32) * 5 / 9) <= 3 for f in fahrenheit):
                    findings.append(
                        Finding(
                            ERROR, "COHERENCE_TEMP_MISMATCH", where,
                            f"{c}°C is not within 3° of any °F in the sentence"
                            f" '{sentence[:60]}'",
                        )
                    )

    # Oven from 200 to 550°F, frying oil from 325 to 400°F, checked per
    # sentence so a doneness temperature (165°F) in a frying step is not
    # read as the oil temperature. A sentence counts as an oven sentence
    # when it names the oven or an oven method (bake, roast, broil), so
    # "Bake at 600°F" is caught without the word "oven".
    for text in steps_text:
        for sentence in _sentence_split(text):
            lowered = sentence.lower()
            degrees = [float(m) for m in FAHRENHEIT_RE.findall(sentence)]
            oven_sentence = (
                "oven" in lowered
                or re.search(
                    r"\b(bake[sd]?|baking|roast(?:s|ed|ing)?|broil(?:s|ed|ing)?)\b",
                    lowered,
                ) is not None
            )
            # A sentence that names the oven keeps the full range check.
            # A sentence that only names an oven method (bake, roast,
            # broil) checks the set temperature alone: the number right
            # after "at", which gets the full range (an error below 150°F
            # or above 550°F, a warning outside the usual 200 to 550°F).
            # A doneness temperature ("until 165°F", "to 165°F",
            # "reaches 165°F", "registers 165°F", "reads 165°F") and any
            # other number in the sentence are not the set temperature
            # and pass.
            names_oven = "oven" in lowered
            if names_oven:
                for f in degrees:
                    if f < 150 or f > 550:
                        findings.append(
                            Finding(
                                ERROR, "COHERENCE_OVEN_TEMP", where,
                                f"oven temperature {f:g}°F is outside 150 to 550°F",
                            )
                        )
                    elif f < 200 or f > 550:
                        findings.append(
                            Finding(
                                WARNING, "COHERENCE_OVEN_TEMP", where,
                                f"oven temperature {f:g}°F is outside the usual"
                                " 200 to 550°F",
                            )
                        )
            elif oven_sentence:
                for m in FAHRENHEIT_RE.finditer(sentence):
                    before = sentence[: m.start()].rstrip()
                    if not re.search(r"\bat$", before, re.IGNORECASE):
                        continue
                    f = float(m.group(1))
                    if f < 150 or f > 550:
                        findings.append(
                            Finding(
                                ERROR, "COHERENCE_OVEN_TEMP", where,
                                f"oven temperature {f:g}°F is outside 150 to 550°F",
                            )
                        )
                    elif f < 200:
                        findings.append(
                            Finding(
                                WARNING, "COHERENCE_OVEN_TEMP", where,
                                f"oven temperature {f:g}°F is outside the usual"
                                " 200 to 550°F",
                            )
                        )
            if re.search(r"\b(fry|frying|deep-fried|shallow-fry)\b", lowered):
                for f in degrees:
                    if f > 425:
                        findings.append(
                            Finding(
                                ERROR, "COHERENCE_OIL_TEMP", where,
                                f"oil temperature {f:g}°F is above 425°F",
                            )
                        )
                    elif f < 325 or f > 400:
                        findings.append(
                            Finding(
                                WARNING, "COHERENCE_OIL_TEMP", where,
                                f"oil temperature {f:g}°F is outside the usual"
                                " 325 to 400°F",
                            )
                        )

    # Every step that heats names a temperature or a heat level. A heat
    # verb counts at the start of an imperative clause — at the start of a
    # sentence or after a comma, "and", or "then" — so "Heat the oil in a
    # skillet" and "Add the onions and cook until soft" both count. What
    # does not count is in _verb_counts_as_heating: "bring" without a boil
    # or a simmer, "toast" or "stew" alone at the end of a clause, and
    # "warm", "brown", or "toast" before a food ("warm water", "brown
    # rice"). "Boil water" counts: the food skip is only for verbs that
    # double as adjectives.
    line_items = {
        (line.get("item") or "").lower()
        for _, line in _all_lines(recipe)
    }
    line_items.discard("")
    for _, step in _all_steps(recipe):
        text = step.get("text", "")
        heats = False
        for sentence in _sentence_split(text):
            lowered = sentence.lower()
            for verb in HEAT_VERBS:
                for m in re.finditer(
                    rf"(?:^|[,;]|\band\b|\bthen\b)\s*{re.escape(verb)}\b",
                    lowered,
                ):
                    if _verb_counts_as_heating(verb, lowered[m.end():], line_items):
                        heats = True
                        break
                if heats:
                    break
            if heats:
                break
        if heats:
            lowered = text.lower()
            has_temp = bool(FAHRENHEIT_RE.search(text) or CELSIUS_RE.search(text))
            has_level = any(
                re.search(rf"(?<![a-z]){level}(?![a-z])", lowered) for level in HEAT_LEVELS
            )
            if not (has_temp or has_level):
                findings.append(
                    Finding(
                        ERROR, "COHERENCE_HEAT_NO_TEMP", where,
                        f"step '{text[:60]}' heats something with no temperature"
                        " or heat level",
                    )
                )

    return findings


# ---------------------------------------------------------------------------
# Whole-library run
# ---------------------------------------------------------------------------


def run_all(root: str, base=None) -> list[Finding]:
    findings: list[Finding] = []
    recipe_schema, module_schema = load_schemas(root)
    overlaps = load_overlaps(root)
    library: dict[str, dict] = {}

    for slug in find_modules(root):
        module_dir = f"modules/{slug}"
        manifest_path = os.path.join(root, module_dir, "module.json")
        if not os.path.exists(manifest_path):
            findings.append(
                Finding(ERROR, "SHAPE_MODULE", module_dir, "module.json is missing")
            )
            continue
        manifest, recipes = load_module(root, slug)
        findings += check_module_shape(manifest, module_schema, module_dir)
        findings += check_identity(slug, manifest, recipes, base)
        findings += check_versions(slug, manifest, recipes, base)
        for recipe_id, (path, recipe) in sorted(recipes.items()):
            where = os.path.relpath(path, root)
            shape = check_source_shape(recipe, recipe_schema, where)
            findings += shape
            if not any(f.level == ERROR for f in shape):
                findings += check_words(recipe, where)
                findings += check_prose(recipe, where)
                findings += check_coherence(recipe, where)
            library[f"{slug}/{recipe_id}"] = recipe

    findings += check_duplicates(library, overlaps)
    return findings


def run_corpus(dirpath: str) -> list[Finding]:
    """Validate each corpus file on its own, ignoring other files.

    Used for tests/bad-recipes: the controls must be sound on their own, and
    the broken recipes carry their defects alone. Cross-file checks such as
    duplicates do not apply here.
    """
    findings: list[Finding] = []
    recipe_schema, module_schema = load_schemas(REPO_DEFAULT_ROOT)
    manifest = load_json(os.path.join(dirpath, "manifest.json"))
    for name in manifest.get("controls", {}):
        path = os.path.join(dirpath, f"{name}.json")
        recipe = load_json(path)
        rel = os.path.relpath(path, REPO_DEFAULT_ROOT)
        findings += check_source_shape(recipe, recipe_schema, rel)
        findings += check_words(recipe, rel)
        findings += check_prose(recipe, rel)
        findings += check_coherence(recipe, rel)
        if os.path.splitext(os.path.basename(path))[0] != recipe.get("id"):
            findings.append(
                Finding(ERROR, "IDENTITY_FILENAME", rel,
                        f"file name does not match recipe id '{recipe.get('id')}'")
            )
    return findings


REPO_DEFAULT_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..")
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument("--base", default="origin/main", help="git ref to compare against")
    parser.add_argument(
        "--corpus",
        help="validate one tests/bad-recipes-style directory instead of the tree",
    )
    args = parser.parse_args(argv)

    if args.corpus:
        try:
            findings = run_corpus(os.path.abspath(args.corpus))
        except (json.JSONDecodeError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        errors = warnings = 0
        for finding in findings:
            print(f"{finding.level}: {finding.code}: {finding.where}: {finding.message}")
            if finding.level == ERROR:
                errors += 1
            else:
                warnings += 1
        print(f"{errors} error(s), {warnings} warning(s)")
        return 1 if errors else 0

    root = os.path.abspath(args.root)
    try:
        from importlib.metadata import version as pkg_version

        installed = pkg_version("jsonschema")
        if installed != JSONSCHEMA_PIN:
            print(
                f"warning: jsonschema {installed} installed, pinned to"
                f" {JSONSCHEMA_PIN}",
                file=sys.stderr,
            )
    except Exception:
        pass

    base = GitBase(root, args.base)
    if not base.available:
        print(
            f"warning: base ref {args.base} unavailable; identity and version"
            " checks against released state are skipped",
            file=sys.stderr,
        )

    try:
        findings = run_all(root, base)
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    errors = warnings = 0
    for finding in findings:
        print(f"{finding.level}: {finding.code}: {finding.where}: {finding.message}")
        if finding.level == ERROR:
            errors += 1
        else:
            warnings += 1
    print(f"{errors} error(s), {warnings} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())