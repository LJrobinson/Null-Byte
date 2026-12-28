# Null Byte — build and engineering notes

Run commands from the repository root. See [README](../README.md) for the five-form overview and [candidate hashes](release-candidate-1.121.md) for the exact frozen files.

## Build

Use Python 3.12 from the project root. The build reads the checked-in assignments and glyph list without rerunning the solver.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 sources/build.py
python3 sources/specimen.py
```

Circles are the default. Each build writes an editable UFO, a TTF, a JSON character map and `validation.json` under `build/<shape>/`. Git ignores these directories. The [release UFO](../sources/NullByte-Regular.ufo), [TTF](../fonts/ttf/nullbyte/NullByte-Regular.ttf), [map](../documentation/NullByte-Regular.json) and published specimens stay in place. The Bash entry point `bash sources/build.sh` accepts the same options.

### Pip shapes

Each shape has a separate family and PostScript name. The 384-unit Square and the circular release serve as controls. Triangle, Pentagon and Hexagon use the same 384 × 384 maximum box. The generator uniformly scales an upright regular polygon, centers its bounding box on the original pip position, then rounds the coordinates to font units.

| Shape | Build command | Output font |
| --- | --- | --- |
| Circle (default) | `python sources/build.py` | `build/circle/NullByte-Regular.ttf` |
| Square | `python sources/build.py --shape square` | `build/square/NullByteSquare-Regular.ttf` |
| Triangle | `python sources/build.py --shape triangle` | `build/triangle/NullByteTriangle-Regular.ttf` |
| Pentagon | `python sources/build.py --shape pentagon` | `build/pentagon/NullBytePentagon-Regular.ttf` |
| Hexagon | `python sources/build.py --shape hexagon` | `build/hexagon/NullByteHexagon-Regular.ttf` |

To reproduce the three polygon builds and specimens in Windows PowerShell, use the project virtual environment. The review command reads the frozen circular TTF and existing Square build, checks both hashes and writes the comparison and native handoff under `build/review/`.

```powershell
foreach ($shape in 'triangle', 'pentagon', 'hexagon') {
    .\.venv\Scripts\python.exe sources\build.py --shape $shape
    .\.venv\Scripts\python.exe sources\specimen.py --shape $shape
}
.\.venv\Scripts\python.exe sources\review.py
```

Pass `--windows-kit "path/to/Null Byte Windows 1.121"` to `review.py` to include the adapted DirectWrite sources and any matching local runs. The kit directory remains read-only. See [native validation](../NATIVE.md) for the input checksums, expected geometry, preserved Square results and platform instructions.

The specimen command reads the selected build and saves its images in the same directory. Set `NULLBYTE_LABEL_FONT` to a local monospaced font with full Latin Core support if the default label font is unavailable. Use `NULLBYTE_FALLBACK_FONT` for any missing auxiliary labels. Label fonts are not bundled.

### Validation

Each variant runs the mapping, metrics, localization and shaping checks. The validator compares every contour against its expected shape and all 389 glyphs, including marks and components, against the pinned v1.121 assignments. It requires byte-identical character mapping, metrics and layout tables. The polygon maps include clockwise vertices, maximum box and actual ink size.

Run `python sources/validate.py --shape triangle` with the desired shape to recheck a local build. Without a shape, standalone validation reads the checked-in release. Circle builds retain the 1.111 outline and metric fingerprint and the optional pixel comparisons against 1.000 and 1.101.

```sh
python3 sources/validate.py --shape circle --original /path/to/original/NullByte-Regular.ttf --previous /path/to/1.101/NullByte-Regular.ttf --baseline /path/to/1.111/NullByte-Regular.ttf
```

On macOS, `python3 sources/check_macos.py` checks the release's monospaced flag and every advance with Core Text. Add the corresponding `--shape` option for a local build.

## Editing

- [ascii.csv](../sources/ascii.csv) is the original assignment table. [build_pip_font.py](../sources/build_pip_font.py) retains the original importer, grid dimensions and quadratic circle construction.
- [extensions.csv](../sources/extensions.csv) holds the 224 additions to 1.000. [auxiliary.csv](../sources/auxiliary.csv) adds the 52 new assignments. Edit position columns as text. [mapping.py](../sources/mapping.py) defines the layout features, structural controls and JSON schema.
- [generate.py](../sources/generate.py), [build.py](../sources/build.py) and [finish.py](../sources/finish.py) extend the 1.001 review build. Regenerating the selected build replaces direct edits to its UFO. Keep lasting design edits in the CSV files or generator. To compile a manually edited UFO, skip generation, run the Fontmake command from `build.py` with the corresponding paths, then run `finish.py` with the same shape.
- [assign.py](../sources/assign.py) documents the original global assignment for Core. [assign_auxiliary.py](../sources/assign_auxiliary.py) solves the added case pairs together. These tools overwrite `extensions.csv` and `auxiliary.csv`, respectively. Run them only when redesigning the map. The optional solver uses `numpy==2.3.5` and `scipy==1.18.1`. The normal build needs neither.
- [GF_Latin_Core.nam](../sources/GF_Latin_Core.nam) is a pinned copy of the [official list](https://github.com/googlefonts/glyphsets/blob/main/data/results/nam/GF_Latin_Core.nam). The validator checks its Git blob ID before measuring coverage.

- [GF_Latin_Core.txt](../sources/GF_Latin_Core.txt) pins the [production-name inventory](https://github.com/googlefonts/glyphsets/blob/main/data/results/txt/prod-names/GF_Latin_Core.txt). [localization.py](../sources/localization.py) records the reference hashes, localized roles and canonical combining sequences.

## Release history

- **2026-12-27 · 1.121** — Windows font selection test for U+1EF2 and U+1EF3. Added explicit Windows BMP, Y-grave and canonical composition checks.
- **2026-12-27 · 1.120** — Added all five Core roles to the validation checklist, implemented eight language systems, normalized equivalent accent input and aligned Windows clipping limits with the outline bounds. Added citation metadata and a community gallery.
- **2026-12-27 · 1.111** — Named the family Null Byte, preserved the PostScript name and expanded the map to 373 code points. This is the immutable regression baseline.
- **2026-12-27 · 1.101** — Extended NullByte to the encoded Latin Core repertoire plus two separators.
- **2026-12-19 · 1.001** — Prepared the original alphabet as an editable review project.
- **2026-12-18 · 1.000** — Established the 95 printable ASCII mappings, including space.
