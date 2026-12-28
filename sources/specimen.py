"""Render the selected local Null Byte build at fixed baselines."""
import argparse
import json
import os
from pathlib import Path
from functools import lru_cache
from collections import Counter
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from mapping import required, SEPARATORS
from targets import TARGETS, add_shape_option

parser=argparse.ArgumentParser(description=__doc__)
add_shape_option(parser)
target=TARGETS[parser.parse_args().shape]
MAP,TTF=target.charmap,target.ttf
data=json.loads(MAP.read_text(encoding='utf-8'))
chars=data['glyphs']
pairs=data['case_pairs']
us=data['us']
folder=MAP.parent
W,H=3264,4568
L=120
R=W-L
bg='#091018'
mint='#24f4b3'
white='#e8f5f5'
slate='#97b4bf'
dim='#819da9'
rule='#29414e'
im=Image.new('RGB',(W,H),bg)
d=ImageDraw.Draw(im)

def find_label():
    for path in [os.getenv('NULLBYTE_LABEL_FONT'),'/System/Library/Fonts/SFNSMono.ttf',
                 '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf','C:/Windows/Fonts/consola.ttf']:
        if path and Path(path).is_file():
            f=TTFont(path,fontNumber=0)
            needed=required()
            if not needed-set(f.getBestCmap()):
                return path
    raise RuntimeError('Set NULLBYTE_LABEL_FONT to a monospace TTF with GF Latin Core coverage.')

label_file=find_label()
# Use the installed supplemental label face only for code points missing
# from the regular proof face. No label font is included in the package.
missing_labels=set(map(ord,chars))-SEPARATORS-set(TTFont(label_file,fontNumber=0).getBestCmap())
secondary=os.getenv('NULLBYTE_FALLBACK_FONT','/System/Library/Fonts/Supplemental/Arial.ttf')
if missing_labels:
    assert missing_labels<=set(TTFont(secondary,fontNumber=0).getBestCmap())
fallback=ImageFont.truetype(secondary,37,layout_engine=ImageFont.Layout.BASIC) if missing_labels else None
@lru_cache(None)
def face(pixels,is_null=False):
    return ImageFont.truetype(str(TTF) if is_null else label_file,pixels,layout_engine=ImageFont.Layout.BASIC)

def text(x,y,s,size,color=white,anchor='ls',weight=0):
    f=fallback if len(s)==1 and ord(s) in missing_labels else face(size)
    box=d.textbbox((x,y),s,font=f,anchor=anchor,stroke_width=weight)
    assert 0<=box[0] and box[2]<W and 0<=box[1] and box[3]<H,(s,box)
    d.text((x,y),s,font=f,fill=color,anchor=anchor,stroke_width=weight)

def line(y,x1=L,x2=R,width=2):
    d.line((x1,y,x2,y),fill=rule,width=width)

def heading(y,num,title,detail):
    line(y)
    text(L,y+65,num,36,mint,weight=1)
    text(L+96,y+65,title,40,weight=1)
    text(R,y+64,detail,28,slate,'rs')

drawn=[]
def cell(k,x,y,px=96,record=True):
    # The image origin is tied to nominal advance, never to the ink box.
    f=face(px,True)
    width=f.getlength(k)
    assert width in [0,px*17//16]
    d.text((x-width//2,y+px*11//32),k,font=f,fill=mint,anchor='ls')
    # Read off every grid site from the rendered image, including empty cells.
    p=''
    for i in range(9):
        r,c=divmod(i,3)
        if im.getpixel((x+(c-1)*px//4,y+(r-1)*px//4))==(36,244,179):
            p+=str(i)
    assert p==chars[k],(repr(k),p,chars[k])
    if record:
        drawn.append(ord(k))

def entry(c,x,y):
    cell(c,x,y)
    text(x,y+98,c,37,white,'ms')
    text(x,y+140,'%04X'%ord(c),24,dim,'ms')

def row(s,y):
    for i,c in enumerate(s):
        entry(c,W//2+(2*i-len(s)+1)*56,y)

def keyboard(s,y,space,desc):
    for i,c in enumerate(s):
        entry(c,L+56+i*112,y)
    x=L+112*21+72
    d.line((x,y-44,x,y+137),fill=rule,width=2)
    cell(space,x+120,y+37)
    d.rectangle((x+66,y-9,x+174,y+85),outline=rule,width=2)
    text(x+220,y+34,desc,30,white,'ls',1)
    text(x+220,y+78,'U+%04X'%ord(space),25,slate)

def proof(s,y,px):
    advance=17*px//16
    for i,c in enumerate(s):
        cell(c,W//2+(2*i-len(s)+1)*advance//2,y,px,False)

# A live setting above the inventory shows unequal negative space.
text(L-3,164,target.family,134,mint,weight=3)
text(R,99,'REGULAR   /   V'+data['version'],39,white,'rs',1)
text(R,159,'LJ ROBINSON     •     GF LATIN CORE     /     319 ENCODED',30,slate,'rs')
line(227)
proof('Zażółć gęślą jaźń',364,160)
text(W//2,513,'Zażółć gęślą jaźń',45,white,'ms')
heading(590,'01','US keyboard','47 SHIFT PAIRS    /    2 SPACES')
row('abcdefghijklmnopqrstuvwxyz',739)
row('ABCDEFGHIJKLMNOPQRSTUVWXYZ',948)
line(1128)
keys=''.join(k for k in us if not k.isalpha())
keyboard(keys,1210,' ','SPACE')
keyboard(''.join(us[k] for k in keys),1413,'\u00a0','NO-BREAK SPACE')
heading(1620,'02','Extended Latin','81 CASE PAIRS    /    SHIFT ADDS ONE PIP')
lo=''.join(sorted((k for k in pairs if ord(k)>127 and ord(k) in required()),key=lambda c:ord(pairs[c])))
assert len(lo)==81
for i in range(3):
    part=lo[27*i:27*i+27]
    y=1770+440*i
    row(part,y)
    row(''.join(pairs[c] for c in part),y+202)
    if i<2: line(y+383)
heading(3067,'03','Other letters, accents and symbols','47 SPACING CHARACTERS')
row('İıȷªº¢£¥€©®™°§¶×÷−–—¡¿·•',3210)
row('‹›«»‘’‚“”„…¨¯´¸ˆˇ˘˙˚˛˜˝',3417)
heading(3620,'04','Combining marks','14 ZERO-ADVANCE OVERLAYS    /    SHOWN ON BLANK CELLS')
titles=['GRAVE','ACUTE','CIRC.','TILDE','MACRON','BREVE','DOT','DIAER.','RING','DBL AC.','CARON','COMMA','CEDILLA','OGONEK']
marks=[r['character'] for r in data['records'].values() if r['kind']=='mark']
for i,(m,label) in enumerate(zip(marks,titles)):
    x=L+108+i*216
    cell(m,x,3767)
    text(x,3851,label,24,white,'ms')
    text(x,3889,'U+%04X'%ord(m),23,slate,'ms')
heading(3944,'05','Additional characters','24 CASE PAIRS    /    4 OTHER CHARACTERS')
added=''.join(sorted((k for k in pairs if ord(k) not in required()),key=lambda c:ord(pairs[c])))
assert len(added)==24
for i,k in enumerate(added):
    entry(k,L+56+i*112,4103)
    entry(pairs[k],L+56+i*112,4318)
d.line((L+24*112+40,4050,L+24*112+40,4456),fill=rule,width=2)
for c,x,y in [('ſ',R-205,4103),('ʻ',R-74,4103),('₹',R-205,4318),('◌',R-74,4318)]:
    entry(c,x,y)
line(4499)
text(L,4545,'LABELS IN HEX    /    3 × 3 GRID    /    FIXED ADVANCE 2176',24,slate)
text(R,4545,'ADDITIONAL BLANK CONTROLS    U+2028 LINE    U+2029 PARAGRAPH',24,slate,'rs')
assert Counter(drawn)==Counter(set(map(ord,chars))-SEPARATORS)
im.save(folder/(target.postscript+'-specimen.png'),optimize=True)

# A compact, captioned README specimen generated from the same compiled TTF.
card=Image.new('RGB',(760,506),bg)
art=ImageDraw.Draw(card)
art.text((36,55),target.family.upper(),font=face(28),fill=white,anchor='ls',stroke_width=1)
art.text((724,54),'REGULAR   /   '+data['version'],font=face(16),fill=mint,anchor='rs')
for i,word in enumerate(('Echo','Morning','MIDNIGHT')):
    y=86+134*i
    art.line((36,y,724,y),fill=rule,width=1)
    art.text((36,y+73),f'{i+1:02}',font=face(14),fill=slate,anchor='ls')
    art.text((78,y+73),word,font=face(18),fill=white,anchor='ls')
    art.text((226,y+87),word,font=face(56,True),fill=mint,anchor='ls')
card.save(folder/'showcase.png',optimize=True)
print(f'Verified {len(drawn)} cells, {9*len(drawn):,} grid sites and two blank control labels.')
