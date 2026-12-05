<h1 align="center">Marko Mono</h1>

<p align="center"><a href="https://github.com/kubet/kubet-mono">Kubet Mono</a> with one change: i and j reach the x-height.<br>
879 characters · 271 languages · box drawing, braille, Powerline</p>

<p align="center">
  <a href="fonts/ttf/MarkoMono-Regular.ttf">TTF</a> ·
  <a href="fonts/otf/MarkoMono-Regular.otf">OTF</a> ·
  <a href="fonts/web/MarkoMono-Regular.woff2">WOFF2</a> ·
  <a href="OFL.txt">License (OFL 1.1)</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/plates/stem-dark.png">
  <img alt="Filipino jinx in Kubet Mono, where i and j stop below the x-height, and in Marko Mono, where they reach it" src="docs/plates/stem-light.png" width="880">
</picture>

## The change

In Kubet Mono 0.002 the stems of i and j stop at 426 units. Every other lowercase letter reaches the x-height, 524. The two letters look one size too small next to their neighbours.

Marko Mono lifts the top of those stems, with their flag serif, to 524. Dots, accents, widths, spacing, anchors and OpenType features stay where they were.

- 23 glyphs change: `i j ı`, `ì í î ï ĩ ī ĭ į ĵ`, Cyrillic `і ї ј`, the digraphs `ĳ ǈ ǉ ǋ ǌ`, and the three unencoded dotless forms that carry combining accents.
- 904 glyphs are the same outlines as upstream, point for point.
- `cmap`, `GSUB`, `GPOS`, `GDEF`, `hmtx`, `hhea`, `OS/2`, `post` and `maxp` are byte-identical to upstream. `name` differs in four records (family, unique ID, full name, PostScript name). `head` differs in its checksum.

`tools/fork.py` builds the fonts from the upstream files. `tools/verify.py` compares the result with upstream and fails on any other difference.

```sh
pip install fonttools brotli uharfbuzz pillow
python tools/fork.py     # fonts/
python tools/verify.py   # proof: only the i and j stems moved
python tools/plates.py   # docs/plates/
```

## Install

```sh
# macOS
curl -L -o ~/Library/Fonts/MarkoMono-Regular.ttf \
  https://github.com/markokraemer/marko-mono/raw/main/fonts/ttf/MarkoMono-Regular.ttf

# Linux
curl -L --create-dirs -o ~/.local/share/fonts/MarkoMono-Regular.ttf \
  https://github.com/markokraemer/marko-mono/raw/main/fonts/ttf/MarkoMono-Regular.ttf && fc-cache -f
```

Windows: download the TTF, right-click, Install.

```jsonc
// VS Code
"editor.fontFamily": "Marko Mono"
```

```ini
# Ghostty
font-family = Marko Mono
# zero with a vertical bar
font-feature = ss01
# l with slabs on both sides
font-feature = ss02
```

Marko Mono installs next to Kubet Mono. The two fonts have different family and PostScript names.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/plates/languages-dark.svg">
  <img alt="271 languages, each named in its own language" src="docs/plates/languages-light.svg" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/plates/pairs-dark.svg">
  <img alt="Look-alike pairs: 0O 1lI| rn m cl d vv w 5S 2Z 8B 6b g9q" src="docs/plates/pairs-light.svg" width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/plates/water-dark.png">
  <img alt="Waterfall from 9 to 24 px, each size at its real size" src="docs/plates/water-light.png" width="880">
</picture>

<details>
<summary>Datasheet</summary>

| | |
| --- | --- |
| Base | Kubet Mono 0.002, commit [`2f88af9`](https://github.com/kubet/kubet-mono/commit/2f88af9) |
| Version | 0.002 · 2026-12-05 |
| Advance | 600 of 1000 units, fixed |
| Cap height · x-height | 700 · 524 |
| Line height | 1.332 em |
| Features | `ss01` vertical-bar zero, `ss02` slab l, `locl` Serbian upright б (Macedonian keeps the default) |
| Coverage | Latin-1, Latin Extended-A, Cyrillic U+0400–045F, box drawing, block elements, braille, Powerline |
| Languages | 271 by [hyperglot](https://github.com/rosettatype/hyperglot) (base characters) |

| File | SHA-256 |
| --- | --- |
| `fonts/ttf/MarkoMono-Regular.ttf` | `170d2e7a805e586d7bdc135ceed3fbbb14f71c35cb68e851073bbcdecceccdf7` |
| `fonts/otf/MarkoMono-Regular.otf` | `38168ade855a10adaa506772ebc79ad8c0f74d0e6ab1f50d7ca9dc8ff870b45a` |
| `fonts/web/MarkoMono-Regular.woff2` | `e4af33017752b6216cf9d1e373d760c9b38b089ae32864dc36646535584fdeb0` |

</details>

## Credit

Kubet Mono is the work of Vukašin Kubet ([drop.table](https://dropthetable.com)). Its design record, its legibility measurements and its specimen are in the [upstream repository](https://github.com/kubet/kubet-mono). Those measurements were taken with the upstream i and j and do not describe Marko Mono.

## License

[SIL Open Font License 1.1](OFL.txt), the license of Kubet Mono. Use it, ship it in your apps, sites and packages, and modify it. Don't sell the font by itself, keep the license with it, and keep modified versions under the OFL.

[FONTLOG.txt](FONTLOG.txt) records the change and keeps the upstream acknowledgements.

© 2026 Vukašin Kubet. Modified 2026 by Marko Kraemer.
