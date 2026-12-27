"""Set menu metadata for Null Byte Regular."""
from fontTools.ttLib import TTFont, newTable
from fontTools.otlLib.builder import buildStatTable
from generate import HERE

path=HERE.parent/'fonts/ttf/nullbyte/NullByte-Regular.ttf'
font=TTFont(path,recalcTimestamp=False)
for name_id in (16,17):
    font['name'].removeNames(nameID=name_id)
font['meta']=newTable('meta')
font['meta'].data={'dlng':'Latn','slng':'Latn'}
buildStatTable(font,[dict(tag='wght',name='Weight',values=[dict(value=400,name='Regular',flags=2)]),
                     dict(tag='ital',name='Italic',values=[dict(value=0,name='Roman',linkedValue=1,flags=2)])])
font.save(path)
