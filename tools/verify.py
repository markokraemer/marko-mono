#!/usr/bin/env python3
"""Prove that Marko Mono differs from Kubet Mono only in the i and j stems.

    pip install fonttools brotli uharfbuzz
    python tools/verify.py

Compares every built file against the upstream file at the fork commit and
exits 1 on the first difference that is not the intended one.
"""

import io
import subprocess
import sys

import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

from fork import EXPECTED, NEW, NEW_PS, OLD, OLD_PS, STEMS, UPSTREAM_REF, X_HEIGHT

FILES = ["ttf/{}-Regular.ttf", "otf/{}-Regular.otf", "web/{}-Regular.woff2"]
RENAMED = {1, 3, 4, 6}  # family, unique id, full name, PostScript name
LIFTS = {X_HEIGHT - top for top, _, _ in STEMS}
SAMPLE = (
    "Filipino English Italiano jinx ijíìîïĩīĭįĵı ĳǈǉǋǌ іїј "
    "if (i < j) { xi[j] = fi; } 0O 1lI| => != <= é í ĵ Ą́ б"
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


def compare(path):
    old_bytes = subprocess.run(
        ["git", "show", f"{UPSTREAM_REF}:fonts/{path.format(OLD_PS)}"], check=True, capture_output=True
    ).stdout
    new_bytes = open(f"fonts/{path.format(NEW_PS)}", "rb").read()
    old, new = TTFont(io.BytesIO(old_bytes)), TTFont(io.BytesIO(new_bytes))
    label = path.format(NEW_PS)

    check(old.getGlyphOrder() == new.getGlyphOrder(), f"{label}: glyph order")
    check(sorted(old.keys()) == sorted(new.keys()), f"{label}: table list")

    # 1. Outlines: only EXPECTED differ, only in y, only by the stem lift.
    old_glyphs, new_glyphs = old.getGlyphSet(), new.getGlyphSet()
    differing, moved = set(), 0
    for name in old.getGlyphOrder():
        a, b = outline(old_glyphs, name), outline(new_glyphs, name)
        check(new_glyphs[name].width == old_glyphs[name].width, f"{label}: {name} advance")
        if a == b:
            continue
        differing.add(name)
        lifted = []
        check([op for op, _ in a] == [op for op, _ in b], f"{label}: {name} segment types")
        for (_, pa), (_, pb) in zip(a, b):
            for (xa, ya), (xb, yb) in zip(pa, pb):
                check(xa == xb, f"{label}: {name} x moved {xa} -> {xb}")
                check(yb - ya in LIFTS | {0}, f"{label}: {name} y moved by {yb - ya}")
                if yb != ya:
                    lifted.append(yb)
        moved += len(lifted)
        check(max(lifted) == X_HEIGHT, f"{label}: {name} stem top is {max(lifted)}, not {X_HEIGHT}")
    check(differing == EXPECTED, f"{label}: changed glyphs {sorted(differing ^ EXPECTED)}")

    # 2. Every table that holds no outline and no name is the same bytes.
    same = 0
    for tag in old.keys():
        if tag in ("GlyphOrder", "glyf", "loca", "CFF ", "name", "head"):
            continue
        equal = old.getTableData(tag) == new.getTableData(tag)
        check(equal, f"{label}: table {tag} changed")
        same += equal
    skip = {"checkSumAdjustment", "modified", "tableTag"}
    head_old = {k: v for k, v in vars(old["head"]).items() if k not in skip}
    head_new = {k: v for k, v in vars(new["head"]).items() if k not in skip}
    check(head_old == head_new, f"{label}: head changed")

    # 3. Names: four records carry the new family name, the rest are equal.
    for a, b in zip(old["name"].names, new["name"].names):
        key = (a.platformID, a.platEncID, a.langID, a.nameID)
        check(key == (b.platformID, b.platEncID, b.langID, b.nameID), f"{label}: name order")
        want = a.toUnicode()
        if a.nameID in RENAMED:
            want = want.replace(OLD, NEW).replace(OLD_PS, NEW_PS)
            check(OLD not in b.toUnicode() and OLD_PS not in b.toUnicode(), f"{label}: name {a.nameID} keeps the old name")
        check(b.toUnicode() == want, f"{label}: name {a.nameID} is {b.toUnicode()!r}")
    check(len(old["name"].names) == len(new["name"].names), f"{label}: name count")

    # 4. CFF: untouched charstrings are the same bytes; dictionaries are equal.
    if "CFF " in old:
        co, cn = old["CFF "].cff, new["CFF "].cff
        to, tn = co[co.fontNames[0]], cn[cn.fontNames[0]]
        check(cn.fontNames == [f"{NEW_PS}-Regular"], f"{label}: CFF font name {cn.fontNames}")
        for name in old.getGlyphOrder():
            if name not in EXPECTED:
                so, sn = to.CharStrings[name], tn.CharStrings[name]
                so.decompile(), sn.decompile()
                check(so.program == sn.program, f"{label}: charstring {name} changed")
        names = {"FullName", "FamilyName", "charset", "Encoding", "CharStrings", "Private"}
        do = {k: v for k, v in to.rawDict.items() if k not in names}
        dn = {k: v for k, v in tn.rawDict.items() if k not in names}
        check(do == dn, f"{label}: CFF top dict {do} != {dn}")
        check(to.Private.rawDict.keys() == tn.Private.rawDict.keys(), f"{label}: CFF private dict")

    # 5. Layout: the same text shapes to the same glyphs at the same positions.
    for features in ({}, {"ss01": True, "ss02": True}):
        check(shape(old_bytes, features) == shape(new_bytes, features), f"{label}: shaping {features}")

    print(f"ok   {label}: {len(differing)} glyphs differ, {moved} points lifted, {same} tables byte-identical")


def main():
    for path in FILES:
        compare(path)
    ttf = TTFont(f"fonts/{FILES[0].format(NEW_PS)}")
    web = TTFont(f"fonts/{FILES[2].format(NEW_PS)}")
    for tag in ttf.keys():
        if tag not in ("GlyphOrder", "head"):
            check(ttf.getTableData(tag) == web.getTableData(tag), f"woff2: table {tag} differs from the ttf")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
