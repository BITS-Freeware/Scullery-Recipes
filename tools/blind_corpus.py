#!/usr/bin/env python3
"""Copy the bad-recipe corpus under shuffled neutral names for a blind review.

The reviewer must not see which file carries which defect, so every recipe
in `broken`, `controls`, and `reviewer-defects` is copied into a target
directory as `recipe-01.json`, `recipe-02.json`, and so on, in a shuffled
order, with each recipe's `id` and `sourceURL` replaced to match its new
file name. The name mapping is written to a separate file *outside* the
target directory; `answers.json` and `manifest.json` are never copied.

Along with the copies, `check-report.txt` lists the Tier 1 findings for
every copy under its neutral name, run with the repository's own
`tools/check.py`: every real review starts after the checks, so the
reviewer must give every recipe with an error a fix or a reject, and
must clear or uphold each warning with a reason.

Usage:
    python3 tools/blind_corpus.py --corpus tests/bad-recipes --out /tmp/blind

Requires the repository's `tools/check.py` and its pinned jsonschema.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys

import check  # the repository's Tier 1 checks, in the same directory

GROUPS = ("broken", "controls", "reviewer-defects")
REPORT_NAME = "check-report.txt"


def build_mapping(corpus_dir: str, rng: random.Random) -> list[tuple[str, str]]:
    """Return [(source file name, neutral name)] in shuffled order."""
    with open(os.path.join(corpus_dir, "manifest.json"), encoding="utf-8") as handle:
        manifest = json.load(handle)
    with open(os.path.join(corpus_dir, "answers.json"), encoding="utf-8") as handle:
        answers = json.load(handle)

    sources = []
    for group in GROUPS:
        for name in manifest.get(group, []):
            # answers.json holds each entry's file name; the file name, not
            # the group name, is what gets copied and renamed.
            file_name = answers[group][name]["file"]
            sources.append(os.path.splitext(file_name)[0])

    rng.shuffle(sources)
    mapping = []
    for index, source in enumerate(sources, start=1):
        neutral = f"recipe-{index:02d}"
        mapping.append((source, neutral))
    return mapping


def findings_for(recipe: dict, schema, neutral: str) -> list:
    """The Tier 1 findings for one copied recipe, under its neutral name.

    Same rule as the whole-library run: a shape error is the recipe's
    defect, and the content checks read a recipe the schema already
    rejected.
    """
    found = check.check_source_shape(recipe, schema, neutral)
    if any(f.level == check.ERROR for f in found):
        return found
    found += check.check_words(recipe, neutral)
    found += check.check_prose(recipe, neutral)
    found += check.check_coherence(recipe, neutral)
    return found


def write_check_report(out_dir: str, copies: list[tuple[str, dict]], schema) -> str:
    """Write check-report.txt over the copies and return its path.

    `copies` is a list of (neutral_name, copied_recipe) pairs, in the
    order the copies were written. The report names nothing but the
    neutral names, codes, and messages, so it gives nothing away.
    """
    lines = [
        "Tier 1 findings for the blind copies, under each copy's neutral name.",
        "tools/blind_corpus.py ran the Tier 1 checks over every copy in this",
        "directory. Every real review starts after the checks: give every",
        "recipe with an error a fix or a reject, and clear or uphold each",
        "warning with a reason.",
        "",
    ]
    for neutral, recipe in copies:
        found = findings_for(recipe, schema, neutral)
        errors = [f for f in found if f.level == check.ERROR]
        warnings = [f for f in found if f.level == check.WARNING]
        if not found:
            lines.append(f"{neutral}.json: no findings")
        else:
            lines.append(
                f"{neutral}.json: {len(errors)} error"
                f"{'' if len(errors) == 1 else 's'}, "
                f"{len(warnings)} warning"
                f"{'' if len(warnings) == 1 else 's'}"
            )
            for finding in found:
                lines.append(f"  {finding.level} {finding.code}: {finding.message}")
    report_path = os.path.join(out_dir, REPORT_NAME)
    with open(report_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return report_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Copy the bad-recipe corpus under shuffled neutral names.")
    parser.add_argument("--corpus", default="tests/bad-recipes", help="corpus directory")
    parser.add_argument("--out", required=True, help="target directory for the blind copy")
    parser.add_argument("--mapping", help="where to write the name mapping (default: <out>-mapping.json)")
    parser.add_argument("--seed", type=int, help="shuffle seed for a reproducible mapping")
    args = parser.parse_args(argv)

    corpus_dir = os.path.abspath(args.corpus)
    if not os.path.isdir(corpus_dir):
        print(f"error: no such directory: {corpus_dir}", file=sys.stderr)
        return 1

    rng = random.Random(args.seed)
    mapping = build_mapping(corpus_dir, rng)

    out_dir = os.path.abspath(args.out)
    if os.path.isdir(out_dir) and os.listdir(out_dir):
        print(
            f"error: the output directory is not empty: {out_dir}; "
            "stale files from an earlier run would mix into the blind copy",
            file=sys.stderr,
        )
        return 1
    os.makedirs(out_dir, exist_ok=True)

    mapping_path = os.path.abspath(args.mapping) if args.mapping else out_dir + "-mapping.json"
    if os.path.abspath(mapping_path) == out_dir or mapping_path.startswith(out_dir + os.sep):
        print("error: the mapping must live outside the blind directory", file=sys.stderr)
        return 1

    written = {}
    copies = []
    for source, neutral in mapping:
        src_path = os.path.join(corpus_dir, f"{source}.json")
        if not os.path.exists(src_path):
            print(f"error: missing recipe file: {src_path}", file=sys.stderr)
            return 1
        with open(src_path, encoding="utf-8") as handle:
            recipe = json.load(handle)
        recipe["id"] = neutral
        if "sourceURL" in recipe:
            # The source URL ends in the file's original name, which would
            # give every recipe away; replace it with the neutral name.
            recipe["sourceURL"] = f"https://scullery.cc/library/test-corpus/{neutral}"
        dst_path = os.path.join(out_dir, f"{neutral}.json")
        with open(dst_path, "w", encoding="utf-8") as handle:
            json.dump(recipe, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        written[neutral] = source
        copies.append((neutral, recipe))

    with open(mapping_path, "w", encoding="utf-8") as handle:
        json.dump(written, handle, indent=2, sort_keys=True)
        handle.write("\n")

    schema, _ = check.load_schemas(check.REPO_DEFAULT_ROOT)
    report_path = write_check_report(out_dir, copies, schema)

    print(f"wrote {len(written)} recipes to {out_dir}")
    print(f"check report written to {report_path}")
    print(f"mapping written to {mapping_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
