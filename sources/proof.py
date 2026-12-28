"""Shape the 1.121 native sample and audit actual rendered pixels at 96 dpi."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import unicodedata as ud

from PIL import Image


SIZES = (12, 24, 48)
BACKGROUND = (9, 16, 24)
FOREGROUND = (36, 244, 179)
TEXT_SHA = '003523d554016244978839fffd24f1aba0871e2cf2d0ee51bad0d68e36808e63'
ROWS_SHA = '9a2fa6361b87b376e236cb2204d37554627d6e208b0250a8528a2a68dbcf10ff'


def sample(reference):
    """Recover the exact input and masks of the original 32-row native kit."""
    core = [r for r in reference['records'].values() if r['gf_latin_core']]
    inventory = [(' ' if r['kind'] == 'mark' else '') + r['character'] for r in core]
    accented = [r['character'] for r in core if 'decomposition' in r]
    accented.sort(key=lambda c: c not in 'Ỳỳ')
    pairs = [t for c in accented for t in (c, ud.normalize('NFD', c))]
    rows = [inventory[i:i+20] for i in range(0, len(inventory), 20)]
    rows += [[]] + [pairs[i:i+20] for i in range(0, len(pairs), 20)]
    grids = [[reference['glyphs'][ud.normalize('NFC', t)[-1]] for t in row] for row in rows]
    text = '\n'.join(map(''.join, rows)).encode('utf-8')
    data = json.dumps(dict(input=rows, grids=grids), ensure_ascii=False, indent=1).encode('utf-8')
    assert sha256(text).hexdigest() == TEXT_SHA and sha256(data).hexdigest() == ROWS_SHA
    return text, data


def row_key(rows):
    text = ('Null Byte Regular 1.121  /  96 dpi\n'
            'Inventory in Unicode order, 20 cells per row. Marks overlay U+0020.\n'
            'Starting at row 18, each entry is a pair of adjacent cells, NFC then NFD.\n\n')
    for i, row in enumerate(rows):
        names = (f'U+{ord(cell[-1]):04X}' for cell in row[::2 if i >= 17 else 1])
        text += f'{i+1:02d}   ' + '  '.join(names) + '\n'
    raw = text.encode('utf-8')
    assert sha256(raw).hexdigest() == 'f31b25697262398b3808cd96b7bf78bca13f001b435ae82a10f10abc9c2ac3a5'
    return raw


def page(pt):
    scale = pt // 12
    width = 17 * scale
    height, ascent, step = {12: (870, 16, 21), 24: (1478, 31, 40), 48: (2694, 61, 78)}[pt]
    baselines = [16 + ascent + r * (step + 5461 / 1024) for r in range(32)]
    return (32 + 20 * width, height), width, baselines


def draw_text(raster, font, text, x, baseline, ppem):
    """Use real glyph IDs and offsets from one complete shaped line."""
    import uharfbuzz as hb
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.language = 'en-US'
    hb.shape(font, buf)
    scale = ppem / 2048
    run = []
    for item, pos in zip(buf.glyph_infos, buf.glyph_positions):
        assert item.codepoint and not pos.y_advance, text
        raster.transform = (scale, 0, 0, -scale, x + pos.x_offset * scale,
                            baseline - pos.y_offset * scale)
        raster.draw_glyph(font, item.codepoint)
        x += pos.x_advance * scale
        run.append((item.codepoint, pos.x_advance, pos.x_offset, pos.y_offset))
    return run


def render(size, lines):
    import uharfbuzz as hb
    raster = hb.RasterDraw()
    raster.extents = hb.RasterExtents(0, 0, *size)
    runs = [draw_text(raster, *line) for line in lines]
    pixels = raster.render()
    mask = Image.frombytes('L', size, pixels.buffer, 'raw', 'L', pixels.extents.stride, 1)
    return mask, runs


def render_page(font, reference_font, rows, pt, output):
    size, advance, bases = page(pt)
    lines = [(font, ''.join(row), 16, bases[r], pt * 4 // 3)
             for r, row in enumerate(rows) if row]
    mask, runs = render(size, lines)
    for row, run in zip(filter(bool, rows), runs, strict=True):
        expected = []
        for cell in row:
            for c in ud.normalize('NFC', cell):
                gid = reference_font.get_nominal_glyph(ord(c))
                expected.append((gid, 0, -1088, 0) if ud.combining(c) else (gid, 2176, 0, 0))
        assert run == expected, (pt, row)
        assert sum(g[1] for g in run) * pt * 4 / (3 * 2048) == advance * len(row)
    assert sum(map(len, runs)) == 623
    image = Image.new('RGB', size, BACKGROUND)
    image.paste(FOREGROUND, (0, 0, *size), mask)
    image.save(output, dpi=(96, 96))


def components(coords, seeds=None):
    """Require one occupied site per four-connected component at half contrast."""
    remaining = set(coords)
    count = 0
    while remaining:
        stack = [remaining.pop()]
        count += 1
        sites = 0
        while stack:
            x, y = stack.pop()
            if seeds is not None and (x, y) in seeds:
                sites += 1
            for p in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
                if p in remaining:
                    remaining.remove(p)
                    stack.append(p)
        if seeds is not None:
            assert sites == 1, 'Extra or merged half-contrast pip'
    return count


def inspect_page(path, grids, pt):
    """Measure a saved RGB page. Report faint connections independently."""
    size, advance, bases = page(pt)
    image = Image.open(path).convert('RGB')
    assert image.size == size and image.getpixel((0, 0)) == BACKGROUND
    scale = pt // 12
    cells = pips = pairs = strict_components = 0
    warnings = []
    # Clear each checked region on a copy to catch unexpected ink elsewhere.
    outside = image.copy()
    for r, row in enumerate(grids):
        base = bases[r]
        top, bottom = round(base)-14*scale, round(base)+3*scale
        for col, pattern in enumerate(row):
            x = 16 + col * advance
            box = (x, top, x + advance, bottom)
            cell = image.crop(box)
            outside.paste(BACKGROUND, box)
            if r >= 17 and col % 2:
                assert cell.tobytes() == image.crop((x-advance, top, x, bottom)).tobytes(), (r, col)
                pairs += 1
            pixels = cell.load()
            half, ink = set(), set()
            for y in range(cell.height):
                for u in range(advance):
                    rgb = pixels[u, y]
                    if rgb != BACKGROUND:
                        ink.add((u, y))
                    if rgb[1] > 130:
                        half.add((u, y))
            sites = [(int((4.5 + 4*(k%3))*scale), int(base - (9.5 - 4*(k//3))*scale) - top)
                     for k in range(9)]
            seen = ''.join(str(i) for i, p in enumerate(sites) if p in half)
            location = (path.name, r+1, col+1)
            assert seen == pattern, (location, seen, pattern)
            assert components(half, set(sites)) == len(pattern), ('half contrast', location)
            assert bool(ink) == bool(pattern), ('blank', location)
            assert all(0 < u < advance-1 and 0 < y < cell.height-1 for u, y in ink), ('edges', location)
            distinct = components(ink)
            if distinct != len(pattern):
                warnings.append([r+1, col+1])
            strict_components += distinct
            cells += 1
            pips += len(seen)
    assert outside.getcolors(1) == [(size[0]*size[1], BACKGROUND)], 'Ink outside sample cells'
    assert (cells, pips, pairs) == (609, 2436, 145)
    return dict(point_size=pt, pixels_per_em=16*scale, grids=cells, half_contrast_pips=pips,
                half_contrast='PASS', nfc_nfd_equal_crops=pairs, clipping='none detected',
                strict_background='WARN' if warnings else 'PASS', strict_components=strict_components,
                strict_warning_cells=warnings, png_sha256=sha256(path.read_bytes()).hexdigest())


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run the pixel checks without Python optimization.')
    parser = argparse.ArgumentParser(description='Check a native 96 dpi PNG against the 1.121 sample.')
    parser.add_argument('rows', type=Path)
    parser.add_argument('pt', type=int, choices=SIZES)
    parser.add_argument('png', type=Path)
    args = parser.parse_args()
    data = args.rows.read_bytes()
    assert sha256(data).hexdigest() == ROWS_SHA
    print(json.dumps(inspect_page(args.png, json.loads(data)['grids'], args.pt), indent=2))
