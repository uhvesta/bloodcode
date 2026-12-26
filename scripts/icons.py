#!/usr/bin/env python3
"""Makes boxes/fonts/Icons.otf and boxes/icon.blood of the drawings in boxes/icons.

Blood's ui draws text and rectangles, so the icons are letters of a font. Each fills a square of
one em as its view box does. Needs fonttools and skia-pathops.
"""
import re, sys
from pathlib import Path
from xml.etree import ElementTree
import pathops
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

HERE = Path(__file__).resolve().parent.parent / "boxes"
EM = 1024
# Where the letters of each folder start. Seti's keep the codes that VS Code's font has for them.
FIRST = {"octicon": 0xE200, "codicon": 0xE400, "plain": 0xE600, "desktop": 0xE700}
CAPS = {"round": pathops.LineCap.ROUND_CAP, "square": pathops.LineCap.SQUARE_CAP}
JOINS = {"round": pathops.LineJoin.ROUND_JOIN, "bevel": pathops.LineJoin.BEVEL_JOIN}


def shape(e):
    """The outline of one element as SVG writes a path."""
    kind = e.tag.split("}")[1]
    n = lambda k: float(e.get(k, 0))
    if kind == "path":
        return e.get("d")
    if kind == "circle":
        x, y, r = n("cx"), n("cy"), n("r")
        return f"M{x - r} {y}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0z"
    if kind == "rect":
        x, y, w, h, r = n("x"), n("y"), n("width"), n("height"), n("rx")
        a = lambda dx, dy: f"a{r} {r} 0 0 1 {dx} {dy}"
        return f"M{x + r} {y}h{w - 2 * r}{a(r, r)}v{h - 2 * r}{a(-r, r)}h{2 * r - w}{a(-r, -r)}v{2 * r - h}{a(r, -r)}z"
    sys.exit(f"no way to draw <{kind}>")


def outline(file):
    root = ElementTree.parse(file).getroot()
    left, top, w, h = map(float, root.get("viewBox").split())
    k = EM / max(w, h)
    dx, dy = (EM - w * k) / 2 - left * k, (EM - h * k) / 2 - top * k
    whole = pathops.Path()
    for e in root:
        get = lambda name: e.get(name, root.get(name))
        flip = -1 if (e.get("transform") or "") == "scale(1,-1)" else 1
        assert flip == -1 or not e.get("transform"), file
        one = pathops.Path(fillType=pathops.FillType.EVEN_ODD if get("fill-rule") == "evenodd" else pathops.FillType.WINDING)
        # Upside down, as fonts have it: y grows upwards from the bottom of the square.
        pen = TransformPen(one.getPen(), (k, 0, 0, -k * flip, dx, EM - dy))
        parse_path(shape(e), pen)
        if get("stroke") not in (None, "none"):
            one.stroke(float(get("stroke-width")) * k, CAPS.get(get("stroke-linecap"), pathops.LineCap.BUTT_CAP),
                       JOINS.get(get("stroke-linejoin"), pathops.LineJoin.MITER_JOIN), 4)
        one.convertConicsToQuads()
        one.simplify(fix_winding=True)
        whole = pathops.op(whole, one, pathops.PathOp.UNION, fix_winding=True)
    pen = T2CharStringPen(EM, None)
    whole.draw(pen)
    return pen.getCharString()


def main():
    glyphs, codes, names = {".notdef": T2CharStringPen(EM, None).getCharString()}, {}, []
    for folder in ("octicon", "codicon", "plain", "desktop", "seti"):
        for i, file in enumerate(sorted((HERE / "icons" / folder).glob("*.svg"))):
            code = int(file.stem[1:], 16) if folder == "seti" else FIRST[folder] + i
            glyph = f"{folder}.{file.stem}"
            glyphs[glyph], codes[code] = outline(file), glyph
            if folder != "seti":
                # The pictures of the desktop app go by their own names.
                names.append((file.stem if folder == "desktop" else f"{folder}/{file.stem}", code))
    fb = FontBuilder(EM, isTTF=False)
    fb.setupGlyphOrder(list(glyphs))
    fb.setupCharacterMap(codes)
    fb.setupCFF("Icons", {"FullName": "Icons"}, glyphs, {})
    fb.setupHorizontalMetrics({g: (EM, 0) for g in glyphs})
    fb.setupHorizontalHeader(ascent=EM, descent=0)
    fb.setupNameTable({"familyName": "Icons", "styleName": "Regular"})
    fb.setupOS2(sTypoAscender=EM, sTypoDescender=0, usWinAscent=EM, usWinDescent=0)
    fb.setupPost()
    fb.font["head"].created = fb.font["head"].modified = 0
    fb.font.recalcTimestamp = False
    fb.save(HERE / "fonts" / "Icons.otf")
    rows = "\n".join(f'    ("{n}", "\\u{{{c:X}}}")' for n, c in sorted(names))
    (HERE / "icon.blood").write_text(f"""/// The letters of Icons.otf. Written by scripts/icons.py.
namespace boxes

pub const ICON_NAMES: [(str, str); {len(names)}] = [
{rows}
]

/// The letter of an icon, such as "octicon/git-merge"; "" if there is no such icon.
pub fn icon(name: str) -> str {{
    let lo: u64 = 0
    let hi: u64 = {len(names)}
    while lo < hi {{
        let mid = (lo + hi) / 2
        if ICON_NAMES[mid].0 == name {{ return ICON_NAMES[mid].1.clone() }}
        if name < ICON_NAMES[mid].0 {{ hi = mid }} else {{ lo = mid + 1 }}
    }}
    ""
}}
""")


main()
