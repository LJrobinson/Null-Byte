"""Generate an editable UFO from the designer's nine-position alphabet."""
import argparse
from pathlib import Path
from localization import ALT_CARON
from ufoLib2 import Font
from ufoLib2.objects import Info
from build_pip_font import draw_pattern, missing, ADV as WIDTH, CAP, STEP, EM
from mapping import read_map, glyph_name, write_map, layout_features, HELPER, VERSION, PROJECT, CARONS, VARIANTS
from targets import CIRCLE, TARGETS, add_shape_option

HERE=Path(__file__).resolve().parent
COPYRIGHT=(HERE.parent/'OFL.txt').read_text(encoding="utf-8").splitlines()[0]
REPO=COPYRIGHT.split('(')[1].rstrip(')')

def create_ufo(target=CIRCLE):
    assert REPO==PROJECT
    adjective={'circle':'circular','square':'square','triangle':'equilateral triangular',
               'pentagon':'regular pentagonal','hexagon':'regular hexagonal'}[target.shape]
    f=Font()
    f.info=Info(
        familyName=target.family,styleName='Regular',styleMapStyleName='regular',
        versionMajor=1,versionMinor=int(VERSION.split('.')[1]),year=2026,unitsPerEm=EM,
        copyright=COPYRIGHT,capHeight=CAP,xHeight=CAP,ascender=1933,descender=-525,
        openTypeHeadCreated='2026/12/27 00:00:00',
        openTypeHheaAscender=1933,openTypeHheaDescender=-525,openTypeHheaLineGap=0,
        openTypeOS2TypoAscender=1933,openTypeOS2TypoDescender=-525,openTypeOS2TypoLineGap=0,
        # Only the Windows clipping rectangle follows the actual ink.
        # hhea and sTypo keep 525 units of leading on each side.
        openTypeOS2WinAscent=CAP,openTypeOS2WinDescent=0,
        # Windows retest only. Preserve the 1.120 flags (0,1,4,7) and
        # isolate charset-based font binding for U+1EF2 and U+1EF3.
        # Bit 8 is experimental. CP1258 coverage is incomplete.
        openTypeOS2CodePageRanges=[0,1,4,7,8],
        openTypeNameDesigner='LJ Robinson',openTypeNameDesignerURL='https://github.com/LJrobinson',
        openTypeNameManufacturer='The Null Byte Project Authors',openTypeNameManufacturerURL=REPO,
        openTypeNameDescription=f'Monospaced display cipher using equal {adjective} pips on a three-by-three grid.',
        openTypeNameLicense='This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org',
        openTypeNameLicenseURL='https://openfontlicense.org',
        openTypeOS2VendorID='NONE',openTypeOS2Type=[],openTypeOS2WeightClass=400,
        openTypeOS2WidthClass=5,openTypeOS2Selection=[7,8],openTypeOS2Panose=[2,0,0,9,0,0,0,0,0,0],
        openTypeOS2StrikeoutSize=104,openTypeOS2StrikeoutPosition=704,
        postscriptIsFixedPitch=True,postscriptFontName=target.postscript,
        postscriptFullName=target.family+' Regular',postscriptUnderlinePosition=-180,
        postscriptUnderlineThickness=96,
        openTypeGaspRangeRecords=[dict(rangeMaxPPEM=65535,rangeGaspBehavior=[0,1,2,3])])
    g=f.newGlyph('.notdef')
    g.width=WIDTH
    missing(g.getPen())
    order=[g.name]
    records=read_map()
    outlines=[(glyph_name(cp),[cp],entry) for cp,entry in records.items()]
    outlines.extend((name,[],dict(advance=WIDTH,positions=pat)) for name,pat in HELPER.items())
    outlines.extend((key,[],dict(advance=0,positions=pat,kind='mark'))
                    for key,pat in VARIANTS.items())
    # This unencoded component supplies the caron dot at cell 7.
    # Only the component's translation changes for d and t.
    outlines.append((ALT_CARON,[],dict(advance=0,positions='7',kind='mark')))
    for name,unicodes,entry in outlines:
        g=f.newGlyph(name)
        g.width=entry['advance']
        g.unicodes=unicodes
        if entry.get('kind')=='mark':
            g.appendAnchor(dict(name='_grid',x=0,y=CAP//2))
            g.appendAnchor(dict(name='grid',x=0,y=CAP//2))
        elif g.width:
            g.appendAnchor(dict(name='grid',x=g.width//2,y=CAP//2))
        order.append(name)
        pen=g.getPen()
        ch=entry.get('character')
        if ch in CARONS:
            base=records[ord(CARONS[ch])]
            assert set(base['positions'])<set(entry['positions'])
            pen.addComponent(base['glyph'],(1,0,0,1,0,0))
            for k in sorted(set(entry['positions'])-set(base['positions'])):
                row,col=divmod(int(k),3)
                pen.addComponent(ALT_CARON,(1,0,0,1,WIDTH//2+(col-1)*STEP,(2-row)*STEP))
            continue
        draw_pattern(pen,entry['positions'],g.width,target.shape)
    # Put all zero advances first after .notdef. The trailing fixed
    # advances then share one hmtx entry under the OpenType rules.
    f.glyphOrder=[order[0]]+sorted(order[1:],key=lambda k:f[k].width)
    f.features.text=layout_features(records)
    target.folder.mkdir(parents=True,exist_ok=True)
    f.save(target.ufo,overwrite=True)
    write_map(records,target)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    add_shape_option(parser)
    create_ufo(TARGETS[parser.parse_args().shape])
