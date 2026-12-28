# Null Byte

<p align="center">
  <img src="documentation/assets/null-byte-hero.gif" alt="Null Byte typeset in five animated pip shapes, with every glyph position held constant." width="100%">
</p>

<p align="center">
  <strong>Five forms. One alphabet.</strong><br>
  A geometric, monospaced display typeface built on a 3 × 3 grid.
</p>

<p align="center">
  <a href="#choose-your-form">Get the fonts</a> ·
  <a href="#decode-the-grid">Decode the grid</a> ·
  <a href="#validation">Validation</a> ·
  <a href="documentation/BUILD.md">Build from source</a> ·
  <a href="SHOWCASE.md">Showcase</a>
</p>

**Null Byte** replaces conventional letterforms with geometric pips. Every character is a position pattern, not a miniature Latin letter. Switch the shape of every pip without changing the underlying text, glyph mapping or rhythm. Designed by **LJ Robinson** for experimental typography, puzzles, science-fiction UI, and short messages.

`5 static families` · `3 × 3 grid` · `373 encoded characters` · `389 glyphs` · `OFL 1.1`

## Choose your form

![Null Byte written in Circle, Square, Triangle, Pentagon and Hexagon using the actual five fonts.](documentation/assets/null-byte-five-forms.png)

| Form | Family name | TrueType |
|---|---|---|
| ● Circle | Null Byte | [NullByte-Regular.ttf](fonts/ttf/nullbyte/NullByte-Regular.ttf) |
| ■ Square | Null Byte Square | [NullByteSquare-Regular.ttf](fonts/ttf/nullbyte/NullByteSquare-Regular.ttf) |
| ▲ Triangle | Null Byte Triangle | [NullByteTriangle-Regular.ttf](fonts/ttf/nullbyte/NullByteTriangle-Regular.ttf) |
| ⬟ Pentagon | Null Byte Pentagon | [NullBytePentagon-Regular.ttf](fonts/ttf/nullbyte/NullBytePentagon-Regular.ttf) |
| ⬢ Hexagon | Null Byte Hexagon | [NullByteHexagon-Regular.ttf](fonts/ttf/nullbyte/NullByteHexagon-Regular.ttf) |

Download a TTF using GitHub's file download control, then open it and install it through your operating system's font manager. The five distinct family names let you install them alongside one another. These are static fonts, not variable axes. For an unanimated view of the header, see the [still specimen](documentation/assets/null-byte-hero.png).

## Decode the grid

Each glyph occupies nine possible sites, numbered left to right, top to bottom. For the original lowercase ASCII letters and digits, exactly two pips identify each base character. Uppercase letters and shifted digits add a third pip while preserving both of the original sites. A blank cell represents a space; zero has its own two-pip pattern.

| Grid | a — sites 68 | A — sites 468 | 1 — sites 05 | ! — sites 045 |
|:---:|:---:|:---:|:---:|:---:|
| `0 1 2` | ○ ○ ○ | ○ ○ ○ | ● ○ ○ | ● ○ ○ |
| `3 4 5` | ○ ○ ○ | ○ ● ○ | ○ ○ ● | ○ ● ● |
| `6 7 8` | ● ○ ● | ● ○ ● | ○ ○ ○ | ○ ○ ○ |

The character map is the same for all five forms. Read the [complete mapping JSON](documentation/NullByte-Regular.json), [full encoded specimen](documentation/NullByte-Regular-specimen.png) or [assignment sources](sources/ascii.csv).

The glyphs are visual encodings, not encryption. The underlying Unicode text remains intact; copy, paste and screen readers can still access it. Use readable captions for content meant to be accessible, and keep source text for exact transcription.

## Engineering the form

![Verified pip bounding boxes and specimens at several font sizes](documentation/assets/native-size-comparison.png)

Every pip is centered on the original grid. All forms share these metrics:

| Parameter | Value |
|---|---:|
| Units per em | 2,048 |
| Fixed spacing-glyph advance | 2,176 |
| Grid pitch | 512 |
| Maximum pip bounds | 384 × 384 |
| Minimum vector gap | 128 |

Triangle, Pentagon and Hexagon are regular polygons with a single uppermost vertex. Each fits inside the Square bounding box with uniform scaling; no stretching, glyph reassignment, or change to advance width is used.

## Validation

The five TTFs are pinned at the local **1.121 five-shape release candidate**. The new polygon test matrix uses the exact binaries in this repository; it does not claim Google Fonts acceptance.

| New polygon form | Windows | macOS | Ubuntu |
|---|---|---|---|
| Triangle | PASS / PASS / PASS | WARN / WARN / PASS | WARN / PASS / PASS |
| Pentagon | PASS / PASS / PASS | WARN / WARN / PASS | WARN / PASS / PASS |
| Hexagon | PASS / PASS / PASS | WARN / PASS / PASS | WARN / PASS / PASS |

Native results in order: 12, 24 and 48 pt at 96 DPI. **27/27 functional passes, 19 strict passes, 8 warnings, zero failures.** The warnings are faint antialiasing bridges at smaller sizes, not outline collisions. Every new polygon specimen passed 319/319 GF Latin Core characters, 609/609 grid cells, 2,436/2,436 distinct pips at half contrast and 145/145 canonical accent pairs, with no missing glyphs, clipping or fallback. All 48 pt cases passed both pixel thresholds. Circle and Square have separate historical evidence.

- [Exact release-candidate hashes](documentation/release-candidate-1.121.md)
- [Native validation methodology](NATIVE.md)
- [Coverage, localization and historical compatibility notes](documentation/COMPATIBILITY.md)

## Build and contribute

Build the original circle or any individual form from the existing editable sources. The generator reads the pinned assignments rather than rerunning the solver.

```sh
python sources/build.py --shape triangle
python sources/specimen.py --shape triangle
python sources/validate.py --shape triangle
```

For environment setup, all build targets, reproducibility, native tests, source editing and release history, see [Build from source](documentation/BUILD.md).

Make something weird with Null Byte? Share the setting and the plain text in the [community showcase](SHOWCASE.md). We'd love to see what you create.

## Credits & license

LJ Robinson designed the original alphabet and directed the grid, spacing, Shift behavior and punctuation. OpenAI ChatGPT and Codex assisted with assignment, extended glyph design, font engineering, OpenType localization, specimens, documentation and validation.

Null Byte is licensed under the [SIL Open Font License 1.1](OFL.txt), with no Reserved Font Names. See [authors](AUTHORS.txt), [contributors](CONTRIBUTORS.txt) and [citation metadata](CITATION.cff).

<p align="center"><img src="documentation/assets/null-byte-hero.png" alt="Null Byte circle form, displayed as a terminal-style wordmark." width="60%"></p>
