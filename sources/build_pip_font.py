"""Null Byte's original ASCII importer and pip outline routines.
Adapted from work/build_pip_font.py. Compilation is now handled by build.sh.
"""
import csv
from functools import partial
from math import cos, sin, tau
from pathlib import Path
from fontTools.pens.ttGlyphPen import TTGlyphPen
from targets import HEXAGON, POLYGONS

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

def square(pen,cx,cy):
    # Clockwise, sharing all four extrema with the original circle.
    pen.moveTo((cx-RADIUS,cy+RADIUS))
    pen.lineTo((cx+RADIUS,cy+RADIUS))
    pen.lineTo((cx+RADIUS,cy-RADIUS))
    pen.lineTo((cx-RADIUS,cy-RADIUS))
    pen.closePath()

def polygon_vertices(sides):
    """Clockwise from the apex in font coordinates. Round only at the end."""
    ring=[(sin(tau*i/sides),cos(tau*i/sides)) for i in range(sides)]
    xs,ys=zip(*ring)
    # For odd polygons the center of the bounding box differs from the circumcenter.
    mx,my=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
    scale=2*RADIUS/max(max(xs)-min(xs),max(ys)-min(ys))
    return tuple((round((x-mx)*scale),round((y-my)*scale)) for x,y in ring)

def polygon(pen,cx,cy,*,vertices):
    x,y=vertices[0]
    pen.moveTo((cx+x,cy+y))
    for x,y in vertices[1:]:
        pen.lineTo((cx+x,cy+y))
    pen.closePath()

VERTICES={t.shape:polygon_vertices(t.sides) for t in POLYGONS}
PIPS={'circle':circle,'square':square,
      **{name:partial(polygon,vertices=v) for name,v in VERTICES.items()}}

def draw_pattern(pen,pat,width,shape='circle'):
    draw=PIPS[shape]
    centers=[]
    for cell in pat:
        row,col=divmod(int(cell),3)
        center=(width//2+(col-1)*STEP,CAP//2+(1-row)*STEP)
        draw(pen,*center)
        centers.append(center)
    if shape==HEXAGON.shape and centers:
        # The ink is 26 units narrower on each side. Isolated points at the
        # original extremes retain the glyph origin and both logical bearings.
        for (x,y),offset in ((min(centers),-RADIUS),(max(centers),RADIUS)):
            pen.moveTo((x+offset,y))
            pen.endPath()

def glyph(pat,shape='circle'):
    pen=TTGlyphPen(None)
    draw_pattern(pen,pat,ADV,shape)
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
