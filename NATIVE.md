# Null Byte 1.121 polygon review

Use the three TTFs in `build/triangle`, `build/pentagon` and `build/hexagon` as private fonts. Each folder contains the editable UFO, character map, build checks, specimens and three HarfBuzz reference pages. Identify the exact bytes under test using `build/review/manifest.json`. The archive includes a root `SHA256SUMS` file. From its extracted root use `shasum -a 256 -c SHA256SUMS` on macOS or `sha256sum -c SHA256SUMS` on Ubuntu.

## What to compare

All three use 2,048 units per em, a fixed 2,176 advance for spacing glyphs, 512-unit pitch and the same 3 × 3 grid as circular 1.121. Each regular polygon has one uppermost vertex. Fit uses a single scale and centers the bounding box before rounding to integer font coordinates. The visible bounds and gaps between adjacent boxes are in font units.

| Family | PostScript name | Ink width × height | Horizontal / vertical gaps |
| --- | --- | ---: | ---: |
| Null Byte Triangle | NullByteTriangle-Regular | 384 × 332 | 128 / 180 |
| Null Byte Pentagon | NullBytePentagon-Regular | 384 × 366 | 128 / 146 |
| Null Byte Hexagon | NullByteHexagon-Regular | 332 × 384 | 180 / 128 |

Compare **bounding-box centers**. The centroid of an upright triangle is below its box center. The Hexagon UFO and TTF have two isolated, non-drawing points on each nonempty simple pip glyph. They preserve the original [horizontal sidebearings](https://learn.microsoft.com/en-us/typography/opentype/spec/hmtx) without stretching the hexagons. Composite glyphs inherit those points. Count only polygons with area as pips. The outline validator checks every point, including these bearing points and the unchanged missing-glyph box.

## Native inputs and acceptance checks

1. Use the exact `Latin-Core-319.txt` and `rows.json` under `build/review/fixtures`. Keep LF separators, the empty row, spaces, combining marks and decomposed sequences. The original `Row-key.txt` identifies the shared circular reference sample. Render the text. Use the expected grids only to score the result.
2. Check the resolved file SHA-256, face index 0, family and PostScript name. Record OS, renderer version, DPI, sizes, any fallback runs and synthesized styles. Compare all 373 encoded mappings and all 389 glyph IDs, advances and left sidebearings with `metrics.json`. The TTF map and the manifest include per-shape ink bounds and clockwise vertices relative to the box center.
3. At 96 dpi render full rows without wrapping at 12, 24 and 48 pt (16, 32 and 64 px per em). Use 17, 34 and 68 px cell advances. Use opaque #091018 with #24F4B3 ink. The 32-row pages are 372 × 870, 712 × 1478 and 1392 × 2694 px. Keep 16 px margins. The exact baselines are in `sources/proof.py` under `page()`.
4. At each size expect 319 Core code points, 609 cell grids, 2,436 pips and 145 adjacent NFC/NFD pairs with identical glyph sequences and RGB crops. Check the 14 marks on spaces, Y-grave glyph IDs 366 and 367, no missing glyphs, no fallback, no off-grid ink, no clipping and no new collisions.
5. Report four-connected foreground components at half contrast (green above 130) and with all non-background pixels separately. A faint antialiasing connection at the strict threshold warrants a warning even when all pips remain separate at half contrast. Keep the PNGs, coverage, glyph runs, cell measurements and warnings in a new results folder per face and renderer.

## Platform handoff

**Windows** uses the isolated DirectWrite collection, Direct2D software renderer and WIC readback. The optional `build/review/windows/<shape>/` folders contain adapted sources and exact TTF copies for this workflow. Each copy uses its own family, file hash and dimensions. The original circle executable pins a different file. To reproduce a run with Zig 0.14.1, run the following from a variant's Windows folder. The archive contains source and evidence only. Local executables stay outside the archive.

```powershell
zig c++ -std=c++17 -Os -nostdlib++ -fno-rtti -fno-exceptions -fno-strict-aliasing -Wall -Wextra -Wformat -Werror -Wno-unused-parameter -target x86_64-windows-gnu Source/validate.cpp -ldwrite -ld2d1 -lwindowscodecs -lole32 -luuid -lbcrypt -s -o Validate-x64.exe
.\Validate-x64.exe
```

**macOS** can preflight each private face with `python3 sources/check_macos.py --shape triangle` from the archive root. Repeat with `pentagon` and `hexagon`. Run the native Core Text sample using that same file and verify the backing face for every run. The preflight checks glyph coverage and advances. A full rendering run is still required.

**Ubuntu** should use the existing Pango/Cairo sample with a private Fontconfig font set for each TTF. Select its exact family and Regular style, check the backing path of every resolved font and record missing or fallback runs. Keep the original test's grayscale antialiasing, line positions and 96 dpi scale.

For any native PNG matching the page layout, the following command repeats the independent pixel checks with Python and Pillow. Replace the point size and input path for each image.

```sh
python3 sources/proof.py build/review/fixtures/rows.json 12 path/to/native-12pt.png
```

## Square control supplied by the project

The preserved Square TTF has SHA-256 `7dd38883d223d38b605b098d51ec3f787f5c822f879cb5d68ad41cd59015c60d`. The supplied macOS Core Text and Ubuntu Pango/Cairo results matched all 373 character mappings and 389 glyph metrics. At each size both passed 319/319 Core, 609/609 grids, 2,436/2,436 pips and 145/145 NFC/NFD pairs, with no missing glyphs, fallback, clipping or unintended mapping collisions. The square side is 384, grid pitch 512, minimum vector gap 128 and advance 2,176.

| Supplied Square evidence | 12 pt | 24 pt | 48 pt |
| --- | --- | --- | --- |
| macOS strict background | WARN | WARN | PASS |
| Ubuntu strict background | WARN | PASS | PASS |
| Both platforms at half contrast | PASS | PASS | PASS |

The warnings record faint antialiased edges connecting at smaller sizes. These results apply only to the specified Square file. The three polygon variants require their own native platform reports.
