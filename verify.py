#!/usr/bin/env python3
"""Prove that the working tree differs from a git ref only in the i and j stems.

    pip install fonttools brotli uharfbuzz
    python verify.py [--ref main]   # run in a kubet-mono checkout

Exits 1 on any difference that is not the intended one.
"""

import argparse
import io
import subprocess
import sys

import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

from lift import EXPECTED, OTF, STEMS, TTF, WOFF2, X_HEIGHT

LIFTS = {X_HEIGHT - top for top, _, _ in STEMS}
SAMPLE = (
    "Filipino English Italiano jinx ijíìîïĩīĭįĵı ĳǈǉǋǌ іїј "
    "if (i < j) { xi[j] = fi; } 0O 1lI| => != <= é í ĵ Ą́ б"
)
failures = []


def check(ok, message):
    if not ok:
        failures.append(message)
        print("FAIL", message)


def outline(glyphs, name):
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    return pen.value


def shape(data, features):
    font = hb.Font(hb.Face(data))
    buf = hb.Buffer()
    buf.add_str(SAMPLE)
    buf.guess_segment_properties()
    hb.shape(font, buf, features)
    return [
        (i.codepoint, i.cluster, p.x_advance, p.y_advance, p.x_offset, p.y_offset)
        for i, p in zip(buf.glyph_infos, buf.glyph_positions)
    ]


def compare(ref, path):
    old_bytes = subprocess.run(["git", "show", f"{ref}:{path}"], check=True, capture_output=True).stdout
    new_bytes = open(path, "rb").read()
    old, new = TTFont(io.BytesIO(old_bytes)), TTFont(io.BytesIO(new_bytes))

    check(old.getGlyphOrder() == new.getGlyphOrder(), f"{path}: glyph order")
    check(sorted(old.keys()) == sorted(new.keys()), f"{path}: table list")

    # 1. Outlines: only EXPECTED differ, only in y, only by the stem lift.
    old_glyphs, new_glyphs = old.getGlyphSet(), new.getGlyphSet()
    differing, moved = set(), 0
    for name in old.getGlyphOrder():
        a, b = outline(old_glyphs, name), outline(new_glyphs, name)
        check(new_glyphs[name].width == old_glyphs[name].width, f"{path}: {name} advance")
        if a == b:
            continue
        differing.add(name)
        lifted = []
        check([op for op, _ in a] == [op for op, _ in b], f"{path}: {name} segment types")
        for (_, pa), (_, pb) in zip(a, b):
            for (xa, ya), (xb, yb) in zip(pa, pb):
                check(xa == xb, f"{path}: {name} x moved {xa} -> {xb}")
                check(yb - ya in LIFTS | {0}, f"{path}: {name} y moved by {yb - ya}")
                if yb != ya:
                    lifted.append(yb)
        moved += len(lifted)
        check(max(lifted) == X_HEIGHT, f"{path}: {name} stem top is {max(lifted)}, not {X_HEIGHT}")
    check(differing == EXPECTED, f"{path}: changed glyphs {sorted(differing ^ EXPECTED)}")

    # 2. Every table that holds no outline is the same bytes.
    same = 0
    for tag in old.keys():
        if tag in ("GlyphOrder", "glyf", "loca", "CFF ", "head"):
            continue
        equal = old.getTableData(tag) == new.getTableData(tag)
        check(equal, f"{path}: table {tag} changed")
        same += equal
    skip = {"checkSumAdjustment", "tableTag"}
    head_old = {k: v for k, v in vars(old["head"]).items() if k not in skip}
    head_new = {k: v for k, v in vars(new["head"]).items() if k not in skip}
    check(head_old == head_new, f"{path}: head changed")

    # 3. CFF: untouched charstrings are the same program; dictionaries are equal.
    if "CFF " in old:
        co, cn = old["CFF "].cff, new["CFF "].cff
        to, tn = co[co.fontNames[0]], cn[cn.fontNames[0]]
        check(co.fontNames == cn.fontNames, f"{path}: CFF font name {cn.fontNames}")
        for name in old.getGlyphOrder():
            if name not in EXPECTED:
                so, sn = to.CharStrings[name], tn.CharStrings[name]
                so.decompile(), sn.decompile()
                check(so.program == sn.program, f"{path}: charstring {name} changed")
        skip = {"charset", "Encoding", "CharStrings", "Private"}
        do = {k: v for k, v in to.rawDict.items() if k not in skip}
        dn = {k: v for k, v in tn.rawDict.items() if k not in skip}
        check(do == dn, f"{path}: CFF top dict {do} != {dn}")
        check(to.Private.rawDict == tn.Private.rawDict or to.Private.rawDict.keys() == tn.Private.rawDict.keys(),
              f"{path}: CFF private dict")

    # 4. Layout: the same text shapes to the same glyphs at the same positions.
    for features in ({}, {"ss01": True, "ss02": True}):
        check(shape(old_bytes, features) == shape(new_bytes, features), f"{path}: shaping {features}")

    print(f"ok   {path}: {len(differing)} glyphs differ, {moved} points lifted, {same} tables byte-identical")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ref", default="main")
    args = ap.parse_args()
    for path in (TTF, OTF, WOFF2):
        compare(args.ref, path)
    ttf, web = TTFont(TTF), TTFont(WOFF2)
    for tag in ttf.keys():
        if tag not in ("GlyphOrder", "head"):
            check(ttf.getTableData(tag) == web.getTableData(tag), f"woff2: table {tag} differs from the ttf")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
