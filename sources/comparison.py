"""Draw all five actual TTFs at the same 96 dpi scale, with pixel enlargements."""
from functools import lru_cache
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from proof import BACKGROUND, FOREGROUND, SIZES, render
from validate import EXPECTED_POINTS


def comparison(fonts, output):
    width, height = 1936, 1220
    canvas = Image.new('RGB', (width, height), BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    white, muted, rule = '#e8f5f5', '#97b4bf', '#28424f'
    candidates = [os.getenv('NULLBYTE_LABEL_FONT'), 'C:/Windows/Fonts/consola.ttf',
                  '/System/Library/Fonts/SFNSMono.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf']
    path = next(p for p in candidates if p and Path(p).is_file())

    @lru_cache(None)
    def face(px):
        return ImageFont.truetype(path, px)

    def label(x, y, s, px, color=white, anchor='lm', bold=0):
        draw.text((x, y), s, font=face(px), fill=color, anchor=anchor, stroke_width=bold)

    def ink(mask, x, y, zoom=1):
        if zoom > 1:
            mask = mask.resize((zoom*mask.width, zoom*mask.height), Image.Resampling.NEAREST)
        x, y = x-mask.width//2, y-mask.height//2
        canvas.paste(FOREGROUND, (x, y, x+mask.width, y+mask.height), mask)

    label(52, 49, 'NULL BYTE    /    REGULAR  1.121', 22, FOREGROUND)
    label(50, 114, 'Pip shapes', 68, bold=2)
    label(width-52, 55, '96 DPI   /   HARFBUZZ', 21, muted, 'rm')
    samples = ('AỲď9', 'Éa7?')
    label(width-52, 115, 'Text     ' + '    /    '.join(samples), 31, white, 'rm')
    for y in (182, 382, 520, 704, 955, 1132):
        draw.line((48, y, width-48, y), fill=rule, width=2)
    label(52, 268, 'Pip bounds', 24, white, bold=1)
    label(52, 305, 'font units', 20, muted)
    for pt, y in zip(SIZES, (451, 612, 829)):
        label(52, y-14, f'{pt} pt', 34, bold=1)
        label(52, y+24, f'{pt*4//3} px / em', 20, muted)
    label(52, 1027, '12 pt', 34, bold=1)
    label(52, 1066, '4x pixels', 20, muted)
    label(52, 1175, 'Same glyphs, advances and grid centers', 21, muted)
    label(width-52, 1175, '3 x 3 GRID    /    512 PITCH    /    2176 ADVANCE', 21, muted, 'rm')

    signatures = {pt: set() for pt in SIZES}
    for i, (target, font) in enumerate(fonts.items()):
        x = 400 + i*330
        draw.line((x-165, 207, x-165, 1106), fill=rule)
        # The hyphen is a single center pip. Render it directly from the face.
        single, _ = render((100, 100), [(font, '-', 50-204, 50+132, 384)])
        assert single.getbbox()
        ink(single, x, 241)
        label(x, 315, target.shape.title(), 29, white, 'mm', 1)
        # Report the verified ink size, excluding hexagon's bearing points.
        if target in EXPECTED_POINTS:
            w,h = [max(v)-min(v) for v in zip(*EXPECTED_POINTS[target])]
        else:
            grid = font.get_glyph_extents(font.get_nominal_glyph(ord('-')))
            w,h = grid.width, -grid.height
        label(x, 352, f'{w} x {h}', 20, muted, 'mm')
        for pt, y in zip(SIZES, (451, 612, 829)):
            scale = pt//12
            lines = [(font, s, 0, scale*(15+22*j), scale*16) for j,s in enumerate(samples)]
            mask, _ = render((68*scale, 42*scale), lines)
            ink(mask, x, y)
            signatures[pt].add(mask.tobytes())
            if pt == 12:
                ink(mask.crop((0, 0, 68, 20)), x, 1044, 4)
    assert all(len(values) == 5 for values in signatures.values()), 'Identical sample bitmaps'
    canvas.save(output, dpi=(96,96))
