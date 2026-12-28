"""Read editable patterns, emit the public character map and OpenType layout."""
import csv
import hashlib
import json
import unicodedata as ud
from localization import (LANGUAGES, LOCAL, ALT_CARON, ROLES, REFERENCE,
                          canonical_features, localized_features)
from fontTools.agl import UV2AGL
from build_pip_font import OUT, ADV, STEP, RADIUS, CAP, EM, VERTICES, load_patterns
from targets import CIRCLE, SQUARE

NAM=OUT/'GF_Latin_Core.nam'
SOURCE='https://github.com/googlefonts/glyphsets/blob/main/data/results/nam/GF_Latin_Core.nam'
BLOB='1d861a25c49089d1b8818c7a284afff576424ef3'
MAP=OUT.parent/'documentation/NullByte-Regular.json'
TTF=OUT.parent/'fonts/ttf/nullbyte/NullByte-Regular.ttf'
FAMILY=CIRCLE.family
VERSION='1.121'
PROJECT='https://github.com/LJrobinson/Null-Byte'
SEPARATORS={0x2028,0x2029}
CARONS={'Ľ':'L','ď':'d','ľ':'l','ť':'t'}
# Contextual mark variants keep all original pips. They provide a visible
# accent when the new, denser base already contains every pip of the mark.
MARK_ALTS={'gravecomb':'012346','circumflexcomb':'01356','macroncomb':'01236',
           'brevecomb':'012345','commaaccentcomb':'15678','cedillacomb':'235678',
           'ogonekcomb':'12678'}

# The four-corner dotted circle masks a few distinguishing positions.
# Preserve the mark design and add a cue for each ambiguous preview.
CIRCLE_ALTS={'gravecomb':'02347','dotaccentcomb':'01567','cedillacomb':'0345678'}
VARIANTS={**{k+'.alt':v for k,v in MARK_ALTS.items()},
          **{k+'.circle':v for k,v in CIRCLE_ALTS.items()}}
HELPER={'iogonek.dotless':'01468',**LOCAL}
MARK_NAMES=dict(zip((0x300,0x301,0x302,0x303,0x304,0x306,0x307,0x308,0x30A,0x30B,0x30C,0x326,0x327,0x328),
    ('gravecomb acutecomb circumflexcomb tildecomb macroncomb brevecomb dotaccentcomb '
     'dieresiscomb ringcomb hungarumlautcomb caroncomb commaaccentcomb cedillacomb ogonekcomb').split()))

def required():
    return {int(s.split()[0],16) for s in NAM.read_text(encoding='utf-8').splitlines() if s.startswith('0x')}

def glyph_name(cp):
    # The Adobe list calls U+00B7 'periodcentered' and U+0301 'acutecomb'.
    return MARK_NAMES.get(cp, UV2AGL.get(cp,'uni%04X'%cp))

def nfd(ch):
    return ud.normalize('NFD',ch)

def read_map():
    table={ord(c):p for c,p in load_patterns().items()}
    with (OUT/'extensions.csv').open(encoding='utf-8',newline='') as src:
        for r in csv.DictReader(src):
            cp=int(r['unicode'][2:],16)
            assert cp not in table and r['character']==chr(cp)
            table[cp]=r['positions']
    assert set(table)==required()
    core=set(table)
    with (OUT/'auxiliary.csv').open(encoding='utf-8',newline='') as src:
        for r in csv.DictReader(src):
            cp=int(r['unicode'][2:],16)
            assert cp not in table and r['character']==chr(cp) and r['name']==ud.name(chr(cp))
            table[cp]=r['positions']
    table.update(dict.fromkeys(SEPARATORS,''))
    populated=[p for p in table.values() if p]
    assert len(set(populated))==len(populated)
    result={}
    for cp,p in sorted(table.items()):
        ch=chr(cp)
        assert p==''.join(sorted(set(p))) and set(p)<=set('012345678')
        kind=('separator' if cp in SEPARATORS else 'space' if cp in (32,160) else
              'mark' if ud.category(ch)=='Mn' else 'spacing')
        assert bool(p)==(kind in ('mark','spacing'))
        entry=dict(codepoint='U+%04X'%cp,character=ch,name=ud.name(ch),glyph=glyph_name(cp),
                   positions=p,kind=kind,advance=ADV if kind in ('space','spacing') else 0,
                   gf_latin_core=cp in core)
        if len(nfd(ch))>1:
            entry['decomposition']=['U+%04X'%ord(c) for c in nfd(ch)]
        result[cp]=entry
    return result

def case_pairs(records):
    # Treat sharp S as a single-glyph pair. The dotless letters have no
    # independent encoded uppercase partner. U+0130 decomposes to I + dot.
    for cp in sorted(records):
        lo=chr(cp)
        if not lo.islower() or lo in 'ıȷſ':
            continue
        hi='ẞ' if lo=='ß' else lo.upper()
        if hi!=lo and len(hi)==1 and ord(hi) in records:
            yield lo,hi

def layout_features(records):
    bases=[r['glyph'] for r in records.values() if r['advance']]+list(HELPER)
    marks=[r['glyph'] for r in records.values() if r['kind']=='mark']
    marks.extend(VARIANTS)
    marks.append(ALT_CARON)
    top=[glyph_name(cp) for cp in records if ud.combining(chr(cp))==230]
    top.extend(k for k in VARIANTS if k.split('.')[0] in top)
    defs,canonical=canonical_features(records,glyph_name)
    fea=['languagesystem DFLT dflt;', 'languagesystem latn dflt;',
         *(f'languagesystem latn {tag};' for tag in LANGUAGES),
         '@Bases = ['+' '.join(bases)+'];','@Marks = ['+' '.join(marks)+'];',
         'table GDEF { GlyphClassDef @Bases, , @Marks, ; } GDEF;',
         '@Top = ['+' '.join(top)+'];',
         *defs, 'feature ccmp {', 'lookup Compose {']
    for cp,r in records.items():
        if 'decomposition' in r:
            a,b=nfd(chr(cp))
            fea.append('  sub %s %s by %s;'%(glyph_name(ord(a)),glyph_name(ord(b)),r['glyph']))
    # Position any remaining mark in the preceding cell. Both anchors map
    # to the same grid center, so no pip can cross a cell boundary.
    # A decomposed lower mark can have no matching precomposed base in
    # this cmap. Let an available top accent compose across that mark,
    # retaining the lower mark for GPOS, as in HarfBuzz normalization.
    fea+=['} Compose;', *canonical, 'lookup ComposeTop {',
          'lookupflag UseMarkFilteringSet @Top;']
    for cp,r in records.items():
        if 'decomposition' in r:
            a,b=nfd(chr(cp))
            if ud.combining(b)==230:
                fea.append(f"  sub {glyph_name(ord(a))} {glyph_name(ord(b))} by {r['glyph']};")
    fea+=['} ComposeTop;', 'lookup SoftDot {','lookupflag UseMarkFilteringSet @Top;',
          "sub [i j %s]' @Top by [%s %s iogonek.dotless];" % (
              glyph_name(0x12f),glyph_name(0x131),glyph_name(0x237)),
          '} SoftDot;', 'lookup VisibleMarks {','lookupflag 0;']
    for key,variant in MARK_ALTS.items():
        main=next(r for r in records.values() if r['glyph']==key)
        hidden=[r['glyph'] for r in records.values() if r['advance'] and
                set(main['positions'])<=set(r['positions'])]
        assert hidden and set(main['positions'])<set(variant)
        fea.append("  sub [%s] %s' by %s.alt;"%(' '.join(hidden),key,key))
    for key in CIRCLE_ALTS:
        fea.append("  sub %s %s' by %s.circle;"%(glyph_name(0x25CC),key,key))
    fea+=['} VisibleMarks;', '} ccmp;', *localized_features(glyph_name), f'markClass @Marks <anchor 0 {CAP//2}> @MC;',
          'feature mark {', f'  pos base @Bases <anchor {ADV//2} {CAP//2}> mark @MC;',
          '} mark;', 'feature mkmk {', f'  pos mark @Marks <anchor 0 {CAP//2}> mark @MC;',
          '} mkmk;']
    return '\n'.join(fea)+'\n'

def write_map(records,target=CIRCLE):
    glyphs={r['character']:r['positions'] for r in records.values()}
    with (OUT/'ascii.csv').open(newline='') as src:
        us={a:b for a,b,*_ in list(csv.reader(src))[1:] if a!='SPACE'}
    case=dict(case_pairs(records))
    data={'family':target.family,'style':'Regular','version':VERSION,'repository':PROJECT,
          'source':{'url':SOURCE,'git_blob':BLOB,'sha256':hashlib.sha256(NAM.read_bytes()).hexdigest()},
          'grid':{'indices':[[0,1,2],[3,4,5],[6,7,8]],'units_per_em':EM,'advance':ADV,
                  'diameter':2*RADIUS,'pitch':STEP,'column_centers':[ADV//2+i*STEP for i in (-1,0,1)],
                  'row_centers':[CAP//2+i*STEP for i in (1,0,-1)],
                  'mark_origin':'x=0 at the center of the base cell after attachment'},
          'glyphs':glyphs,'unencoded':{**HELPER,**VARIANTS},
          'contextual_mark_variants':{k:k+'.alt' for k in MARK_ALTS},
          'circle_mark_variants':{k:k+'.circle' for k in CIRCLE_ALTS},
          'core_roles':ROLES,'reference_blobs':REFERENCE,
          'localized':{'language_systems':LANGUAGES,'positions':LOCAL,'aliases':{'i.loclTRK':'i'}},
          'component_pip':{ALT_CARON:'7'},'us':us,'case_pairs':case,
          'records':{r['codepoint']:r for r in records.values()}}
    if target==SQUARE:
        data['grid']['pip_shape']='square'
        data['grid']['side']=data['grid'].pop('diameter')
    elif target.sides:
        grid=data['grid']
        box=grid.pop('diameter')
        points=VERTICES[target.shape]
        grid.update(pip_shape=target.shape,orientation='vertex up',max_box=[box,box],
                    vertices_from_box_center=points,
                    ink_size=[max(axis)-min(axis) for axis in zip(*points)])
    target.folder.mkdir(parents=True,exist_ok=True)
    target.charmap.write_text(json.dumps(data,ensure_ascii=False,indent=2).replace('\u2028',r'\u2028').replace('\u2029',r'\u2029')+'\n',encoding='utf-8',newline='\n')
