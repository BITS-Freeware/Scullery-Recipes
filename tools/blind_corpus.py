#!/usr/bin/env python3
"""Copy the bad-recipe corpus under shuffled neutral names for a blind review.

The reviewer must not see which file carries which defect, so every recipe
in `broken`, `controls`, and `reviewer-defects` is copied into a target
directory as `recipe-01.json`, `recipe-02.json`, and so on, in a shuffled
order, with each recipe's `id` and `sourceURL` replaced to match its new
file name. The name mapping is written to a separate file *outside* the
target directory; `answers.json` and `manifest.json` are never copied.

Usage:
    python3 tools/blind_corpus.py --corpus tests/bad-recipes --out /tmp/blind

Requires the Python standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys

GROUPS = ("broken", "controls", "reviewer-defects")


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

    with open(mapping_path, "w", encoding="utf-8") as handle:
        json.dump(written, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print(f"wrote {len(written)} recipes to {out_dir}")
    print(f"mapping written to {mapping_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
