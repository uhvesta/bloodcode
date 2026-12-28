#!/usr/bin/env python3
"""Takes the joined letters out of the fonts in boxes/fonts.

Bloodcode shows code by the letters that are in it: `->` is two of them, not an arrow. GPUI is told
so by a feature of its text (`calt: 0`). Blood's ui has no such thing on every platform, so the
fonts themselves come without what `calt`, `liga` and `clig` do. JetBrains Mono is given slanted
letters of its own, as GPUI slants those of a font that has none. Needs fonttools.

    scripts/fonts.py FROM_DIR    # the fonts as their makers give them out
"""
import math
import sys
from pathlib import Path
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent.parent / "boxes" / "fonts"
JOIN = {"calt", "liga", "clig"}
SLANTED = "JetBrainsMono-Slanted.ttf"


def slanted(font):
    """Every letter leaning 14 degrees to the right, as wide as it was."""
    glyphs = font.getGlyphSet()
    new = {}
    for name in font.getGlyphOrder():
        flat = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(flat)
        pen = TTGlyphPen(None)
        flat.replay(TransformPen(pen, (1, 0, math.tan(math.radians(14)), 1, 0, 0)))
        new[name] = pen.glyph()
    for name, glyph in new.items():
        font["glyf"][name] = glyph
        wide, _ = font["hmtx"][name]
        glyph.recalcBounds(font["glyf"])
        font["hmtx"][name] = (wide, getattr(glyph, "xMin", 0) or 0)
    for table in ("fpgm", "prep", "cvt ", "gasp", "hdmx", "VDMX", "LTSH"):
        if table in font:
            del font[table]
    font["post"].italicAngle = -14
    for record in font["name"].names:
        if record.nameID in (2, 4, 6, 17):
            record.string = record.toUnicode().replace("Regular", "Slanted")

for f in sorted(HERE.iterdir()):
    if f.name in ("Icons.otf", SLANTED) or f.suffix not in {".otf", ".ttf"}:
        continue
    font = TTFont(Path(sys.argv[1]) / f.name)
    subs = font["GSUB"].table
    for record in subs.FeatureList.FeatureRecord:
        if record.FeatureTag in JOIN:
            record.Feature.LookupListIndex = []
            record.Feature.LookupCount = 0
    font.save(f)
    print(f.name)
    if f.name == "JetBrainsMono-Regular.ttf":
        slanted(font)
        font.save(HERE / SLANTED)
        print(SLANTED)
