import argparse
from ctypes import CDLL, Structure, c_char_p, c_void_p, c_uint16, c_uint32, c_double, c_long, c_bool
from pathlib import Path
from targets import TARGETS, add_shape_option
def system_framework(name):
    return CDLL('/System/Library/Frameworks/'+name+'.framework/'+name)
def api(lib,name,restype,*argtypes):
    f=getattr(lib,name)
    f.argtypes=argtypes
    f.restype=restype
    return f
class CGSize(Structure):
    _fields_=[('width',c_double),('height',c_double)]
import json
parser=argparse.ArgumentParser()
add_shape_option(parser,default=None)
target=TARGETS.get(parser.parse_args().shape)
base=Path(__file__).resolve().parents[1]
file=target.ttf if target else base/'fonts/ttf/nullbyte/NullByte-Regular.ttf'
charmap=target.charmap if target else base/'documentation/NullByte-Regular.json'
data=json.loads(charmap.read_text(encoding='utf-8'))
records=list(data['records'].values())
count=len(records)

cg=system_framework('CoreGraphics')
ct=system_framework('CoreText')
cf=system_framework('CoreFoundation')
provider=api(cg,'CGDataProviderCreateWithFilename',c_void_p,c_char_p)(bytes(file))
assert provider
graphics=api(cg,'CGFontCreateWithDataProvider',c_void_p,c_void_p)(provider)
assert graphics
font=api(ct,'CTFontCreateWithGraphicsFont',c_void_p,c_void_p,c_double,c_void_p,c_void_p)(graphics,2048,None,None)
assert font
assert api(ct,'CTFontGetGlyphCount',c_long,c_void_p)(font)==count+1+len(data['unencoded'])+len(data['component_pip'])
assert api(ct,'CTFontGetSymbolicTraits',c_uint32,c_void_p)(font)&(1<<10)
chars=(c_uint16*count)(*[ord(record['character']) for record in records]); gids=(c_uint16*count)()
assert api(ct,'CTFontGetGlyphsForCharacters',c_bool,c_void_p,c_void_p,c_void_p,c_long)(font,chars,gids,count)
assert len(set(gids))==count and not 0 in gids
advances=(CGSize*count)()
w=api(ct,'CTFontGetAdvancesForGlyphs',c_double,c_void_p,c_uint32,c_void_p,c_void_p,c_long)(font,1,gids,advances,count)
print('macOS CoreText',count,'glyphs. Total advance',w)
assert w==sum(r['advance'] for r in records) and all(g.width==r['advance'] and g.height==0 for g,r in zip(advances,records))
for handle in (font,graphics,provider):
    api(cf,'CFRelease',None,c_void_p)(handle)
print('PASS: macOS Core Text loaded the TTF as monospaced. All 373 characters mapped with the correct individual advances.')
