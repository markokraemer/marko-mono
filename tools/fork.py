#!/usr/bin/env python3
"""Build Marko Mono from Kubet Mono.

Marko Mono is Kubet Mono with one change: the stems of i and j rise to the
x-height (524) instead of stopping at 426 (448 in the narrow digraphs).
Everything else is the upstream font: outlines, metrics, features, anchors.

    pip install fonttools brotli
    python tools/fork.py            # reads Kubet Mono from git, writes fonts/

The upstream files are read from the commit the fork was cut from, so the
build needs no second checkout.
"""

import argparse
import io
import subprocess
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

UPSTREAM_REF = "2f88af9"  # kubet/kubet-mono main, 2026-11-14 (OFL 1.1)
OLD, NEW = "Kubet Mono", "Marko Mono"
OLD_PS, NEW_PS = "KubetMono", "MarkoMono"
X_HEIGHT = 524

# A stem contour is recognised by three heights that occur together nowhere
# else in the font: its top, the underside of its flag serif, and the point
# where the serif's curve meets the stem. Every point from the serif upward
# moves by (x-height - top); the rest of the contour stays.
#   (top, serif underside, curve join)
STEMS = [
    (426, 344, 368),  # i j ı and every accented or Cyrillic form of them
    (448, 383, 403),  # the narrow i and j inside ĳ ǈ ǉ ǋ ǌ
]

# The complete set of glyphs the rule may touch. The build fails if the rule
# matches any other glyph, or misses one of these.
EXPECTED = {
    "i", "j", "i.dotless", "j.dotless", "uni0131",        # i j ı
    "uni00EC", "uni00ED", "uni00EE", "uni00EF",            # ì í î ï
    "uni0129", "uni012B", "uni012D", "uni012F", "uni0135",  # ĩ ī ĭ į ĵ
    "uni0456", "uni0456.dotless", "uni0457", "uni0458",    # і ї ј
    "uni0133", "uni01C8", "uni01C9", "uni01CB", "uni01CC",  # ĳ ǈ ǉ ǋ ǌ
}


def lift(ys):
    """Return the y shift for each point of one contour, or None if no stem."""
    present = {round(y) for y in ys}
    for top, serif, join in STEMS:
        if max(present) == top and {serif, join} <= present:
            dy = X_HEIGHT - top
            return [dy if y >= serif else 0 for y in ys]
    return None


def lift_glyf(font):
    """Edit TrueType outlines in place. Composites follow their components."""
    glyf = font["glyf"]
    changed = set()
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if glyph.numberOfContours <= 0:
            continue
        coords, start = glyph.coordinates, 0
        for end in glyph.endPtsOfContours:
            shifts = lift([coords[i][1] for i in range(start, end + 1)])
            if shifts:
                for i, dy in zip(range(start, end + 1), shifts):
                    coords[i] = (coords[i][0], coords[i][1] + dy)
                changed.add(name)
            start = end + 1
    # Report composites too, so both formats are checked against one list.
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if glyph.isComposite() and any(c.glyphName in changed for c in glyph.components):
            changed.add(name)
    return changed


def lift_cff(font):
    """Redraw the affected CFF charstrings. CFF has no components."""
    cff = font["CFF "].cff
    top = cff[cff.fontNames[0]]
    glyphs = font.getGlyphSet()
    changed = set()
    for name in font.getGlyphOrder():
        rec = RecordingPen()
        glyphs[name].draw(rec)
        contours, hit = [], False
        for op, pts in rec.value:
            if op == "moveTo":
                contours.append([])
            contours[-1].append((op, pts))
        out = []
        for contour in contours:
            ys = [p[1] for _, pts in contour for p in pts]
            shifts = iter(lift(ys) or [0] * len(ys))
            hit = hit or lift(ys) is not None
            for op, pts in contour:
                out.append((op, tuple((x, y + next(shifts)) for x, y in pts)))
        if not hit:
            continue
        assert glyphs[name].width == top.Private.defaultWidthX, name
        pen = T2CharStringPen(None, None)  # None = the default width, 600
        for op, pts in out:
            getattr(pen, op)(*pts)
        top.CharStrings[name] = pen.getCharString(top.Private, cff.GlobalSubrs)
        changed.add(name)
    return changed


def rename(font):
    for record in font["name"].names:
        text = record.toUnicode()
        if record.nameID in (1, 3, 4, 6, 16, 17, 18, 20, 21):
            record.string = text.replace(OLD, NEW).replace(OLD_PS, NEW_PS)
    if "CFF " in font:
        cff = font["CFF "].cff
        top = cff[cff.fontNames[0]]
        cff.fontNames[0] = cff.fontNames[0].replace(OLD_PS, NEW_PS)
        top.FullName = top.FullName.replace(OLD, NEW)
        top.FamilyName = top.FamilyName.replace(OLD, NEW)


def upstream(ref, path):
    data = subprocess.run(["git", "show", f"{ref}:{path}"], check=True, capture_output=True).stdout
    # Keep upstream's head.modified, so the same input gives the same bytes.
    return TTFont(io.BytesIO(data), recalcTimestamp=False)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ref", default=UPSTREAM_REF, help="git ref that holds Kubet Mono")
    ap.add_argument("--out", default="fonts", type=Path)
    args = ap.parse_args()

    ttf = upstream(args.ref, f"fonts/ttf/{OLD_PS}-Regular.ttf")
    otf = upstream(args.ref, f"fonts/otf/{OLD_PS}-Regular.otf")
    for font, lifter in ((ttf, lift_glyf), (otf, lift_cff)):
        changed = lifter(font)
        assert changed == EXPECTED, (sorted(changed - EXPECTED), sorted(EXPECTED - changed))
        rename(font)

    for sub in ("ttf", "otf", "web"):
        (args.out / sub).mkdir(parents=True, exist_ok=True)
    ttf.save(args.out / "ttf" / f"{NEW_PS}-Regular.ttf")
    otf.save(args.out / "otf" / f"{NEW_PS}-Regular.otf")
    web = TTFont(args.out / "ttf" / f"{NEW_PS}-Regular.ttf", recalcTimestamp=False)
    web.flavor = "woff2"
    web.save(args.out / "web" / f"{NEW_PS}-Regular.woff2")
    print(f"{NEW}: {len(EXPECTED)} glyphs changed, written to {args.out}/")


if __name__ == "__main__":
    main()
