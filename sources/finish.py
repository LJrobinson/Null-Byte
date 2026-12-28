"""Set menu metadata on the selected local build."""
import argparse
from fontTools.ttLib import TTFont, newTable
from fontTools.otlLib.builder import buildStatTable
from targets import TARGETS, add_shape_option

def finish(target):
    font=TTFont(target.ttf,recalcTimestamp=False)
    for name_id in (16,17):
        font['name'].removeNames(nameID=name_id)
    font['meta']=newTable('meta')
    font['meta'].data={'dlng':'Latn','slng':'Latn'}
    buildStatTable(font,[dict(tag='wght',name='Weight',values=[dict(value=400,name='Regular',flags=2)]),
                          dict(tag='ital',name='Italic',values=[dict(value=0,name='Roman',linkedValue=1,flags=2)])])
    font.save(target.ttf)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    add_shape_option(parser)
    finish(TARGETS[parser.parse_args().shape])
