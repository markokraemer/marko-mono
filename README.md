# Tools for the Kubet Mono i and j stem fix

- `lift.py` writes the patched font files and language plates from a git ref.
- `verify.py` proves that the working tree differs from a git ref only in the i and j stems.
- `before-after.png` shows `main` and the patched font with the x-height drawn.

Run both scripts in a kubet-mono checkout: `pip install fonttools brotli uharfbuzz`, then `python lift.py --ref main` and `python verify.py --ref main`.
