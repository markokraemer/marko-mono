#!/usr/bin/env python3
"""Rebuild the README plates for Marko Mono.

    pip install fonttools pillow
    python tools/plates.py

- languages-*.svg, pairs-*.svg: the upstream plates hold one outline per
  glyph. The i and j outlines get the same lift as the font (tools/fork.py);
  every other byte of the plate is upstream's.
- water-*.png: the size waterfall, drawn again with the built font.
- stem-*.png: Kubet Mono over Marko Mono with the x-height drawn.
"""

import io
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from fork import NEW, NEW_PS, OLD, OLD_PS, STEMS, UPSTREAM_REF, X_HEIGHT

PLATES = Path("docs/plates")
FONT = f"fonts/ttf/{NEW_PS}-Regular.ttf"
THEMES = {
    # background, text, labels, accent
    "dark": ("#0b0b0b", "#ededed", "#6b6b6b", "#ff7a1a"),
    "light": ("#ffffff", "#000000", "#8a8a8a", "#e05c00"),
}


def upstream(path):
    return subprocess.run(["git", "show", f"{UPSTREAM_REF}:{path}"], check=True, capture_output=True).stdout


# --- SVG plates -----------------------------------------------------------

TOKEN = re.compile(r"[MLHVQZ]|-?\d+(?:\.\d+)?")


def lift_path(d):
    """Apply the stem lift to one SVG path (y points down, so heights are negated)."""
    subpaths = []  # each: list of [command, [numbers]]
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


def svg_plates():
    for name in ("languages", "pairs"):
        for theme in THEMES:
            path = f"docs/plates/{name}-{theme}.svg"
            source = upstream(path).decode()
            count = 0

            def patch(match):
                nonlocal count
                lifted = lift_path(match.group(2))
                count += lifted != match.group(2)
                return match.group(1) + lifted + '"'

            out = re.sub(r'(<path id="g[0-9a-z]+" d=")([^"]*)"', patch, source)
            out = out.replace(OLD, NEW)
            Path(path).write_text(out)
            print(f"{path}: {count} glyph outlines lifted")


# --- Raster plates --------------------------------------------------------

def spaced(draw, xy, text, font, fill, advance):
    for i, ch in enumerate(text):
        draw.text((xy[0] + i * advance, xy[1]), ch, font=font, fill=fill, anchor="ls")


def water_plates():
    """The upstream waterfall layout at 2x: every size at its real size on a 880 px wide image."""
    line = "Sphinx of black quartz, judge my vow. 0O 1lI| {} =>"
    rows = [(9, 150), (10, 184), (11, 221), (12, 262), (13, 306), (14, 354), (16, 408), (18, 469), (20, 537), (24, 619)]
    for theme, (bg, fg, dim, _) in THEMES.items():
        im = Image.new("RGB", (1760, 692), bg)
        draw = ImageDraw.Draw(im)
        label = ImageFont.truetype(FONT, 20)
        spaced(draw, (64, 96), "SIZES · PX", label, dim, 15.6)
        for size, baseline in rows:
            draw.text((88, baseline), str(size), font=label, fill=dim, anchor="rs")
            draw.text((136, baseline), line, font=ImageFont.truetype(FONT, size * 2), fill=fg, anchor="ls")
        im.save(PLATES / f"water-{theme}.png", optimize=True)
        print(f"docs/plates/water-{theme}.png")


def stem_plates():
    """Kubet Mono over Marko Mono, same words, with the x-height drawn through both."""
    old = upstream(f"fonts/ttf/{OLD_PS}-Regular.ttf")
    text, size, left = "Filipino jinx", 168, 64
    rows = [
        (old, "KUBET MONO 0.002 · i AND j STOP AT 426 OF 1000", 268),
        (FONT, f"MARKO MONO · i AND j REACH THE X-HEIGHT, {X_HEIGHT}", 588),
    ]
    for theme, (bg, fg, dim, accent) in THEMES.items():
        im = Image.new("RGB", (1760, 692), bg)
        draw = ImageDraw.Draw(im)
        label = ImageFont.truetype(FONT, 20)
        for source, caption, baseline in rows:
            spaced(draw, (left, baseline - 196), caption, label, dim, 15.6)
            xh = baseline - round(size * X_HEIGHT / 1000)
            draw.line([(left, xh), (1760 - left, xh)], fill=accent, width=2)
            face = io.BytesIO(source) if isinstance(source, bytes) else source
            draw.text((left, baseline), text, font=ImageFont.truetype(face, size), fill=fg, anchor="ls")
        im.save(PLATES / f"stem-{theme}.png", optimize=True)
        print(f"docs/plates/stem-{theme}.png")


if __name__ == "__main__":
    svg_plates()
    water_plates()
    stem_plates()
