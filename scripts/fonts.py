#!/usr/bin/env python3
"""Takes the joined letters out of the fonts in boxes/fonts.

CheapHand shows code by the letters that are in it: `->` is two of them, not an arrow. GPUI is told
so by a feature of its text (`calt: 0`). Blood's ui has no such thing on every platform, so the
fonts themselves come without what `calt`, `liga` and `clig` do. Needs fonttools.

    scripts/fonts.py FROM_DIR    # the fonts as their makers give them out
"""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent.parent / "boxes" / "fonts"
JOIN = {"calt", "liga", "clig"}

for f in sorted(HERE.iterdir()):
    if f.name == "Icons.otf" or f.suffix not in {".otf", ".ttf"}:
        continue
    font = TTFont(Path(sys.argv[1]) / f.name)
    subs = font["GSUB"].table
    for record in subs.FeatureList.FeatureRecord:
        if record.FeatureTag in JOIN:
            record.Feature.LookupListIndex = []
            record.Feature.LookupCount = 0
    font.save(f)
    print(f.name)
