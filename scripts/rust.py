#!/usr/bin/env python3
"""Lays out the source of the Rust app under our name, for the scripts that compare the two programs.

    scripts/rust.py CHECKOUT TO

CHECKOUT is one of https://github.com/uhvesta/CheapHand, and stays as it is. All that Git knows there
is copied into the folder TO, which must not be there yet, with bloodcode for cheaphand in every text
and in the names of files. Both names have nine letters, so that columns and sizes stay what they were.
"""
import subprocess
import sys
from pathlib import Path


def ours(text: str) -> str:
    for was, now in (("CHEAPHAND", "BLOODCODE"), ("CheapHand", "Bloodcode"), ("Cheaphand", "Bloodcode"), ("cheaphand", "bloodcode")):
        text = text.replace(was, now)
    return text


if len(sys.argv) != 3:
    sys.exit(__doc__)
source, to = Path(sys.argv[1]), Path(sys.argv[2])
names = subprocess.run(["git", "ls-files", "-z"], cwd=source, check=True, capture_output=True, text=True).stdout
to.mkdir(parents=True)
for name in filter(None, names.split("\0")):
    raw = (source / name).read_bytes()
    try:
        raw = ours(raw.decode()).encode()
    except UnicodeDecodeError:
        pass
    at = to / ours(name)
    at.parent.mkdir(parents=True, exist_ok=True)
    at.write_bytes(raw)
    at.chmod((source / name).stat().st_mode & 0o777)
