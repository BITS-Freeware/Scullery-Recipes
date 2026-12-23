#!/usr/bin/env python3
"""Runs Tier 2, the pinned scullery-library-check program.

Tier 2 checks a recipe the way the app reads it (docs/ROADMAP.md, Quality
checks and CI). The program is a Linux build that comes from this
repository's tools-vN release. This script downloads it once into .tools/,
refuses a download whose SHA-256 isn't the one below, and runs it.

Usage:
    python tools/library_check.py check modules
    python tools/library_check.py check modules/<slug> --readings readings.tsv
    python tools/library_check.py --help

The exit code is the program's own: 1 when it finds an error. To move to a
new version of the checks, change VERSION and SHA256 together.

It needs Linux on x86-64 and libsqlite3 (Ubuntu's libsqlite3-0 package).
"""

import hashlib
import io
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request

VERSION = "tools-v1"
SHA256 = "703ced548f60796c04cd11e02e8fe2c4d7ef7fd717f476ed4c9374d50b807721"

NAME = "scullery-library-check"
URL = (
    "https://github.com/BITS-Freeware/Scullery-Recipes/releases/download/"
    f"{VERSION}/{NAME}-linux-x86_64.tar.gz"
)
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CACHE = os.path.join(REPO_ROOT, ".tools")


def runs_here():
    """Whether this machine can run the program."""
    return platform.system() == "Linux" and platform.machine() == "x86_64"


def unpack(data, folder, sha256=SHA256):
    """Checks a downloaded package and unpacks it into a new folder."""
    found = hashlib.sha256(data).hexdigest()
    if found != sha256:
        raise ValueError(f"{VERSION} has SHA-256 {found}, not the pinned {sha256}; it was not used")
    os.makedirs(os.path.dirname(folder), exist_ok=True)
    # Unpacked beside its place and then moved, so a stopped run never
    # leaves half a program behind.
    staging = tempfile.mkdtemp(dir=os.path.dirname(folder))
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as package:
            package.extractall(staging, filter="data")
        os.replace(staging, folder)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def program():
    """The path of the pinned program, downloaded if it isn't here yet."""
    # The folder's name carries the SHA-256, so a new pin never runs an
    # old download.
    folder = os.path.join(CACHE, f"{VERSION}-{SHA256[:12]}")
    if not os.path.isdir(folder):
        with urllib.request.urlopen(URL, timeout=120) as response:
            unpack(response.read(), folder)
    return os.path.join(folder, NAME, NAME)


def main(arguments):
    if not runs_here():
        print("Tier 2 did not run: the program needs Linux on x86-64.", file=sys.stderr)
        return 2
    try:
        path = program()
    except (OSError, ValueError, tarfile.TarError) as error:
        print(f"Tier 2 did not run: {error}", file=sys.stderr)
        return 2
    return subprocess.run([path, *arguments], check=False).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
