"""Null Byte's original ASCII importer and quadratic outline routines.
Adapted from work/build_pip_font.py. Compilation is now handled by build.sh.
"""
import csv
from pathlib import Path
from fontTools.pens.ttGlyphPen import TTGlyphPen

OUT = Path(__file__).resolve().parent
EM=2048
STEP=512
ADV=2176
RADIUS=192
CAP=1408

def load_patterns():
    patterns={}
    with (OUT/'ascii.csv').open(newline='') as f:
        for key,shift,base,added,ext,*_ in list(csv.reader(f))[1:]:
            if key=='SPACE':
                assert not shift and not base and not ext
                patterns[' ']=''
            else:
                assert ''.join(sorted(base+added))==ext
                assert key not in patterns and shift not in patterns
                patterns[key]=base
                patterns[shift]=ext
    assert set(map(ord,patterns))==set(range(32,127))
    assert len(set(patterns.values()))==95
    assert all(''.join(sorted(set(p)))==p and set(p)<=set('012345678') for p in patterns.values())
    return patterns

def circle(pen,cx,cy):
    # Clockwise quadratic arcs with explicit cardinal and 30-degree on-curve points.
    quarter=[((51,192),(96,166)),((141,141),(166,96)),((192,51),(192,0))]
    pen.moveTo((cx,cy+RADIUS))
    for j in range(4):
        def turn(pt):
            x,y=pt
            for _ in range(j):
                x,y=y,-x
            return (cx+x,cy+y)
        for control,end in quarter:
            pen.qCurveTo(turn(control),turn(end))
    pen.closePath()

def glyph(pat):
    pen=TTGlyphPen(None)
    for cell in pat:
        row,col=divmod(int(cell),3)
        circle(pen,ADV//2+(col-1)*STEP, CAP//2+(1-row)*STEP)
    return pen.glyph()

def missing(pen=None):
    if pen is None: pen=TTGlyphPen(None)
    for contour in (
        [(512,0),(512,CAP),(1664,CAP),(1664,0)],
        [(592,80),(1584,80),(1584,CAP-80),(592,CAP-80)]
    ):
        pen.moveTo(contour[0])
        for pt in contour[1:]:
            pen.lineTo(pt)
        pen.closePath()
    if isinstance(pen,TTGlyphPen): return pen.glyph()
