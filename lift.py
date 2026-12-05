#!/usr/bin/env python3
"""Raise the stems of i and j to the x-height in the built Kubet Mono files.

    pip install fonttools brotli
    python lift.py [--ref main]     # run in a kubet-mono checkout

Reads the three font files and the two language plates from the git ref and
writes the patched files into the working tree. The same input gives the
same bytes.
"""

import argparse
import io
import re
import subprocess
from pathlib import Path

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

X_HEIGHT = 524
# A stem contour is recognised by three heights that occur together nowhere
# else in the font: (top, underside of the flag serif, serif-to-stem join).
# Every point from the serif upward moves by (x-height - top).
STEMS = [
    (426, 344, 368),  # i j ı and every accented or Cyrillic form of them
    (448, 383, 403),  # the narrow i and j inside ĳ ǈ ǉ ǋ ǌ
]
# The build fails if the rule matches another glyph or misses one of these.
EXPECTED = {
    "i", "j", "i.dotless", "j.dotless", "uni0131",
    "uni00EC", "uni00ED", "uni00EE", "uni00EF",
    "uni0129", "uni012B", "uni012D", "uni012F", "uni0135",
    "uni0456", "uni0456.dotless", "uni0457", "uni0458",
    "uni0133", "uni01C8", "uni01C9", "uni01CB", "uni01CC",
}
TTF = "fonts/ttf/KubetMono-Regular.ttf"
OTF = "fonts/otf/KubetMono-Regular.otf"
WOFF2 = "fonts/web/KubetMono-Regular.woff2"
PLATES = ["docs/plates/languages-dark.svg", "docs/plates/languages-light.svg"]


def lift(ys):
    """Return the y shift for each point of one contour, or None if no stem."""
    present = {round(y) for y in ys}
    for top, serif, join in STEMS:
        if max(present) == top and {serif, join} <= present:
            return [X_HEIGHT - top if y >= serif else 0 for y in ys]
    return None


def lift_glyf(font):
    glyf, changed = font["glyf"], set()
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
    for name in font.getGlyphOrder():  # composites follow their components
        glyph = glyf[name]
        if glyph.isComposite() and any(c.glyphName in changed for c in glyph.components):
            changed.add(name)
    return changed


def lift_cff(font):
    cff = font["CFF "].cff
    top, glyphs, changed = cff[cff.fontNames[0]], font.getGlyphSet(), set()
    for name in font.getGlyphOrder():
        rec = RecordingPen()
        glyphs[name].draw(rec)
        contours = []
        for op, pts in rec.value:
            if op == "moveTo":
                contours.append([])
            contours[-1].append((op, pts))
        out, hit = [], False
        for contour in contours:
            ys = [p[1] for _, pts in contour for p in pts]
            shifts = lift(ys)
            hit = hit or shifts is not None
            shifts = iter(shifts or [0] * len(ys))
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


TOKEN = re.compile(r"[MLHVQZ]|-?\d+(?:\.\d+)?")


def lift_path(d):
    """The same lift on one SVG path of a plate (y points down)."""
    subpaths = []
    for token in TOKEN.findall(d):
        if token == "M":
            subpaths.append([])
        if token.isalpha():
            subpaths[-1].append([token, []])
        else:
            subpaths[-1][-1][1].append(float(token))

    def y_slots(command, count):
        return range(count) if command == "V" else range(0) if command == "H" else range(1, count, 2)

    hit = False
    for subpath in subpaths:
        heights = {round(-nums[i]) for cmd, nums in subpath for i in y_slots(cmd, len(nums))}
        for top, serif, join in STEMS:
            if max(heights) == top and {serif, join} <= heights:
                hit = True
                for cmd, nums in subpath:
                    for i in y_slots(cmd, len(nums)):
                        if -nums[i] >= serif:
                            nums[i] -= X_HEIGHT - top
    if not hit:
        return d
    return "".join(cmd + " ".join(f"{n:g}" for n in nums) for subpath in subpaths for cmd, nums in subpath)


def read(ref, path):
    return subprocess.run(["git", "show", f"{ref}:{path}"], check=True, capture_output=True).stdout


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ref", default="main", help="git ref that holds the unpatched files")
    args = ap.parse_args()

    for path, lifter in ((TTF, lift_glyf), (OTF, lift_cff)):
        # recalcTimestamp=False keeps head.modified, so the build is reproducible.
        font = TTFont(io.BytesIO(read(args.ref, path)), recalcTimestamp=False)
        changed = lifter(font)
        assert changed == EXPECTED, (sorted(changed - EXPECTED), sorted(EXPECTED - changed))
        font.save(path)
    web = TTFont(TTF, recalcTimestamp=False)
    web.flavor = "woff2"
    web.save(WOFF2)

    for path in PLATES:
        count = 0

        def patch(match):
            nonlocal count
            lifted = lift_path(match.group(2))
            count += lifted != match.group(2)
            return match.group(1) + lifted + '"'

        Path(path).write_text(re.sub(r'(<path id="g[0-9a-z]+" d=")([^"]*)"', patch, read(args.ref, path).decode()))
        print(f"{path}: {count} glyph outlines lifted")
    print(f"{len(EXPECTED)} glyphs changed in {TTF}, {OTF}, {WOFF2}")


if __name__ == "__main__":
    main()
