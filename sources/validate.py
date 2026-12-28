"""Independent checks against the compiled TrueType data and pinned GF list."""
import argparse
from fontTools.agl import toUnicode
from localization import ROLES, REFERENCE, LANGUAGES, ALT_CARON, canonical_pairs
BASELINE_TTF='3f7ca6bb1e4b5182495931004cc91947db809393dae0b408613e2261760f150c'
BASELINE_OUTLINES='defe175c0b1d64d166a66f70781549dc8a5b90e2fdf1ece41f7c8b80ea9c58c4'
BASELINE_MARKS='b4775cca9faef218dd708215a2f61aef3ce44960f9da29b56cb13a39bfdd35f8'
import hashlib
import json
from pathlib import Path
import unicodedata as ud
from itertools import product
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.ttLib.sfnt import calcChecksum
from mapping import MAP, NAM, OUT, TTF, SEPARATORS, BLOB, HELPER, FAMILY, VERSION, PROJECT, CARONS, VARIANTS, read_map, nfd, required
from build_pip_font import load_patterns, ADV, EM, STEP, CAP, RADIUS, glyph
from targets import CIRCLE, SQUARE, TRIANGLE, PENTAGON, HEXAGON, TARGETS, add_shape_option

RELEASE_TTF='5228e71ad76f02accd715d13ea87e89d5354502f597b527994df08f92e17b4b1'
SQUARE_TTF='7dd38883d223d38b605b098d51ec3f787f5c822f879cb5d68ad41cd59015c60d'
# Independent, nearest-unit vertex references in y-up coordinates. Each ring
# is clockwise and centered on its own bounds, including the two odd rings.
EXPECTED_POINTS={
    SQUARE:[(-192,192),(192,192),(192,-192),(-192,-192)],
    TRIANGLE:[(0,166),(192,-166),(-192,-166)],
    PENTAGON:[(0,183),(192,43),(119,-183),(-119,-183),(-192,43)],
    HEXAGON:[(0,192),(166,96),(166,-96),(0,-192),(-166,-96),(-166,96)],
}
ASCII_SHA='fa529475fa467195ff6752b7971e3caab75c80aa6f13d89798aab065b892f582'
ORIGINAL='f2cc593c3fa4f25a9eb0424c339012e4437024d1551444458fa4b59aec9bce6a'
OFL_SHA='f982c322d5b7513f042f9cd3ecfe6808cff73a966cb30bf9c771065218a9b12b'

LEGACY_MAP='473263ca266a6c2a87f4b02d9c2618f72795ed3ac82b906d0bf1d5d4af64f2be'
PRIOR_TTF='01c033da5f00b64c91395e1a894fc9a3bceba71647d271030762bd481353d49d'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def fingerprint(f,all_chars=False):
    rows=[]
    for i in (sorted(f.getBestCmap()) if all_chars else range(32,127)):
        name=f.getBestCmap()[i]
        q,e,a=f['glyf'][name].getCoordinates(f['glyf'])
        rows.append((i,name,f['hmtx'][name],list(q),list(e),list(a)))
    return digest(json.dumps(rows,separators=(',',':')).encode())

def geometry(f,name,target=CIRCLE):
    if target in EXPECTED_POINTS:
        shape=EXPECTED_POINTS[target]
        ref_flags=[1]*len(shape)
    else:
        ref,_,ref_flags=glyph('4').getCoordinates(None)
        shape=[(x-ADV//2,y-CAP//2) for x,y in ref]
    width,lsb=f['hmtx'][name]
    g=f['glyf'][name]
    assert lsb==getattr(g,'xMin',0)
    points,ends,flags=g.getCoordinates(f['glyf'])
    start=0
    cells=[]
    centers=[]
    bearings=[]
    for end in ends:
        path=points[start:end+1]
        on_curve=list(flags[start:end+1])
        start=end+1
        if target==HEXAGON and len(path)==1:
            assert on_curve==[1] and centers,name
            bearings.append(path[0])
            if len(bearings)==2:
                # One pair per simple glyph, including translated components.
                left,ly=min(centers)
                right,ry=max(centers)
                assert bearings==[(left-192,ly),(right+192,ry)],name
                centers.clear()
                bearings.clear()
            continue
        assert not bearings,name
        xs,ys=zip(*path)
        cx,cy=(min(xs)+max(xs))//2,(min(ys)+max(ys))//2
        assert [(x-cx,y-cy) for x,y in path]==shape and on_curve==list(ref_flags),name
        centers.append((cx,cy))
        col,dx=divmod(cx-width//2,STEP)
        row,dy=divmod(CAP//2-cy,STEP)
        assert dx==dy==0 and abs(row)<=1 and abs(col)<=1
        cells.append(str(3*(row+1)+col+1))
    if target==HEXAGON:
        assert not centers and not bearings,name
        pairs=len(g.components) if g.isComposite() else int(bool(cells))
        assert len(ends)==len(cells)+2*pairs,name
    assert len(cells)==len(set(cells)),name
    return ''.join(sorted(cells))

def check_variant(f,info,target):
    # Compare with the frozen font, independently of the editable assignments.
    assert digest(TTF.read_bytes())==RELEASE_TTF, 'Expected the v1.121 release TTF'
    points=EXPECTED_POINTS[target]
    size=[max(axis)-min(axis) for axis in zip(*points)]
    assert max(size)==384 and all(-192<=v<=192 for p in points for v in p)
    inset=(384-size[1])//2
    with TTFont(TTF) as release:
        assert f.getGlyphOrder()==release.getGlyphOrder()
        for tag in ('cmap','hmtx','hhea','OS/2','post','GDEF','GPOS','GSUB'):
            assert f.reader[tag]==release.reader[tag],f'{tag} differs from v1.121'
        for name in release.getGlyphOrder():
            g,old=f['glyf'][name],release['glyf'][name]
            if name=='.notdef':
                assert g.getCoordinates(f['glyf'])==old.getCoordinates(release['glyf'])
                continue
            pat=geometry(f,name,target)
            assert pat==geometry(release,name),name
            if pat:
                assert (g.xMin,g.xMax)==(old.xMin,old.xMax),name
                assert (g.yMin,g.yMax)==(old.yMin+inset,old.yMax-inset),name
    expected=json.loads(MAP.read_text(encoding='utf-8'))
    expected['family']=target.family
    grid=expected['grid']
    grid['pip_shape']=target.shape
    assert grid.pop('diameter')==384
    if target==SQUARE:
        grid['side']=384
    else:
        grid.update(orientation='vertex up',max_box=[384,384],ink_size=size,
                    vertices_from_box_center=[list(p) for p in points])
    assert info==expected, 'Variant character map differs from v1.121'

def check(original=None,previous=None,baseline=None,*,target=None):
    if not __debug__:
        raise RuntimeError('Run the validator without Python optimization.')
    # With no target, standalone validation still reads the shipped files.
    ttf,charmap=(target.ttf,target.charmap) if target else (TTF,MAP)
    target=target or CIRCLE
    raw=ttf.read_bytes()
    f=TTFont(ttf,checkChecksums=2)
    for tag in f.reader.keys():
        f.reader[tag]
        f[tag]
    assert calcChecksum(raw)==0xb1b0afba
    assert f['post'].isFixedPitch==1 and f['OS/2'].panose.bProportion==9 and f['OS/2'].fsType==0
    assert f['head'].unitsPerEm==EM and 'kern' not in f
    assert {x.FeatureTag for x in f['GPOS'].table.FeatureList.FeatureRecord}=={'mark','mkmk'}
    assert {x.FeatureTag for x in f['GSUB'].table.FeatureList.FeatureRecord}=={'ccmp','locl','case'}
    scripts={s.ScriptTag:s.Script for s in f['GSUB'].table.ScriptList.ScriptRecord}
    latn=scripts['latn']
    assert {r.LangSysTag.strip() for r in latn.LangSysRecord}==set(LANGUAGES)
    feats=f['GSUB'].table.FeatureList.FeatureRecord
    for lang in latn.LangSysRecord:
        assert 'locl' in {feats[i].FeatureTag for i in lang.LangSys.FeatureIndex}
    for script in scripts.values():
        assert 'locl' not in {feats[i].FeatureTag for i in script.DefaultLangSys.FeatureIndex}
    os2,hhea,head=f['OS/2'],f['hhea'],f['head']
    assert (head.yMax,-head.yMin)==(os2.usWinAscent,os2.usWinDescent)==(1408,0)
    assert (hhea.ascent,hhea.descent,hhea.lineGap)==(1933,-525,0)
    assert (os2.sTypoAscender,os2.sTypoDescender,os2.sTypoLineGap)==(1933,-525,0)
    assert os2.fsSelection & (1<<7) and hhea.ascent-head.yMax==head.yMin-hhea.descent==525
    ofl=(OUT.parent/'OFL.txt').read_bytes()
    assert digest(ofl)==OFL_SHA and ofl.decode().splitlines()[0]==f['name'].getDebugName(0)
    names={0:f'Copyright 2026 The {FAMILY} Project Authors ({PROJECT})',
           1:target.family,2:'Regular',3:VERSION+';NONE;'+target.postscript,
           4:target.family+' Regular',5:'Version '+VERSION,6:target.postscript,
           8:'The Null Byte Project Authors',9:'LJ Robinson',11:PROJECT,
           14:'https://openfontlicense.org'}
    for i,wanted in names.items():
        assert {r.toUnicode() for r in f['name'].names if r.nameID==i}=={wanted},i
    assert 'SIL Open Font License, Version 1.1' in f['name'].getDebugName(13)
    assert round(f['head'].fontRevision,3)==float(VERSION)
    zero_width=sum(w==0 for w,lsb in f['hmtx'].metrics.values())
    assert f['hhea'].numberOfHMetrics==zero_width+2
    nam=NAM.read_bytes()
    assert hashlib.sha1(b'blob %d\0'%len(nam)+nam).hexdigest()==BLOB
    core=required()
    cmap=f.getBestCmap()
    assert len(core)==319 and len(cmap)==373 and (core|SEPARATORS)<=set(cmap)
    assert {0x25cc,0x20b9}<=set(cmap)
    assert len(set(cmap.values()))==len(cmap)
    assert all(t.cmap==cmap for t in f['cmap'].tables if t.isUnicode())
    assert set(f.getGlyphOrder())==set(cmap.values())|set(HELPER)|set(VARIANTS)|{'.notdef',ALT_CARON}
    prod=(OUT/'GF_Latin_Core.txt').read_bytes()
    assert hashlib.sha1(b'blob %d\0'%len(prod)+prod).hexdigest()==REFERENCE['production_names']
    names=[s for s in prod.decode().splitlines() if s and not s.startswith('#')]
    extra={n for n in names if '.' in n}
    assert len(names)==len(set(names))==324
    assert {ord(toUnicode(n)) for n in names if n not in extra}==core
    assert {ALT_CARON if n=='uni030C.alt' else n for n in extra}==set(ROLES.values())
    assert f.getGlyphOrder()[0]=='.notdef' and set(ROLES.values()).isdisjoint(cmap.values())
    assert geometry(f,ALT_CARON,target)=='7' and f['hmtx'][ALT_CARON][0]==0
    assert f['GDEF'].table.GlyphClassDef.classDefs[ALT_CARON]==3
    info=json.loads(charmap.read_text(encoding='utf-8'))
    assert (info['family'],info['version'],info['repository'])==(target.family,VERSION,PROJECT)
    if target!=CIRCLE:
        check_variant(f,info,target)
    else:
        assert fingerprint(f,True)==BASELINE_OUTLINES
        assert fingerprint(f)==ASCII_SHA
    records=read_map()
    assert {cp for cp,r in records.items() if r['gf_latin_core']}==core
    assert set(records)==set(cmap)
    assert list(info['records'].values())==list(records.values())
    assert info['source']['sha256']==digest(nam)
    patterns={}
    seen={}
    marks=[]
    blanks=[]
    for cp,name in cmap.items():
        ch=chr(cp)
        r=records[cp]
        pat=geometry(f,name,target)
        patterns[ch]=pat
        assert pat==r['positions'] and r['glyph']==name
        is_mark=ud.category(ch)=='Mn'
        w=0 if is_mark or cp in SEPARATORS else ADV
        assert f['hmtx'][name][0]==r['advance']==w
        if is_mark:
            marks.append(ch)
            assert f['GDEF'].table.GlyphClassDef.classDefs[name]==3
        if pat:
            assert pat not in seen,(ch,seen.get(pat))
            seen[pat]=ch
        else:
            blanks.append(cp)
    assert set(blanks)=={32,160,0x2028,0x2029}
    for name,pat in HELPER.items():
        assert geometry(f,name,target)==pat and f['hmtx'][name][0]==ADV
        if name=='i.loclTRK':
            assert pat==patterns['i']
        else:
            assert pat not in seen and pat not in VARIANTS.values()
    assert len(set(HELPER.values()))==len(HELPER)
    assert info['core_roles']==ROLES and info['unencoded']=={**HELPER,**VARIANTS}
    for name,pat in VARIANTS.items():
        assert geometry(f,name,target)==pat and pat not in seen
        assert f['hmtx'][name][0]==0 and f['GDEF'].table.GlyphClassDef.classDefs[name]==3
    assert len(set(VARIANTS.values()))==len(VARIANTS)
    for accented,base in CARONS.items():
        g=f['glyf'][cmap[ord(accented)]]
        assert g.isComposite() and g.components[0].glyphName==cmap[ord(base)]
        assert {c.glyphName for c in g.components[1:]}=={ALT_CARON}
    prior={chr(cp):patterns[chr(cp)] for cp in core|SEPARATORS}
    assert digest(json.dumps(prior,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode())==LEGACY_MAP
    assert patterns==info['glyphs'] and len(marks)==14
    assert load_patterns()=={k:p for k,p in patterns.items() if 32<=ord(k)<=126}
    assert len(info['us'])==47 and len(info['case_pairs'])==131
    for a,b in info['us'].items():
        assert set(patterns[a])<set(patterns[b])
    for a,b in info['case_pairs'].items():
        assert set(patterns[a])<set(patterns[b]) and len(patterns[b])==len(patterns[a])+1
        base=nfd(a)[0]
        if base!=a:
            assert set(patterns[base])<set(patterns[a])
            assert set(patterns[b])-set(patterns[a])==set(patterns[base.upper()])-set(patterns[base])
    for a,b in ('()','[]','{}','<>',',.','/\\','?|','«»','‹›','‘’','“”'):
        assert ''.join(sorted('210543876'[int(i)] for i in patterns[a]))==patterns[b]


    face=hb.Font(hb.Face(raw))
    def shape(text,lang='und',features=None):
        buf=hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        buf.language=lang
        hb.shape(face,buf,features)
        return [(f.getGlyphName(i.codepoint),v.x_advance,v.x_offset,v.y_offset) for i,v in zip(buf.glyph_infos,buf.glyph_positions)]
    # Some engines compose before feature application. Check the GSUB
    # entries independently to verify the font implements the same pairs.
    def ids(s,lang='und',features=None):
        return [r[0] for r in shape(s,lang,features)]
    for lang in ('und','en','tr','az','kk','tt','crh','ro','ro-MD','mo','ca'):
        for sample in ('iıIİ','l·l','L·L','Şş','S\u0327s\u0327','Ţţ','l·L','a·a'):
            assert shape(sample,lang,{'locl':False})==shape(sample)
        assert ids('iıIİ',lang)==(['i.loclTRK'] if lang in ('tr','az','kk','tt','crh') else ['i'])+ids('ıIİ')
        assert ids('Şş',lang)==ids('S\u0327s\u0327',lang)==ids('Șș' if lang in ('ro','mo','ro-MD') else 'Şş')
        assert ids('Ţţl·La·a',lang)==ids('Ţţl·La·a')
        for letter,suffix in [('l',''),('L','.case')]:
            dot='periodcentered.loclCAT'+suffix if lang=='ca' else 'periodcentered'
            assert shape(letter+'·'+letter,lang)==[(g,ADV,0,0) for g in (letter,dot,letter)]
    assert ids('l·l','ca',{'case':True})[1]=='periodcentered.loclCAT.case'
    for s in ('ÍJ́','íj́'):
        run=shape(s,'nl')
        assert run==shape(nfd(s),'nl') and sum(r[1] for r in run)==2*ADV
        assert run[1][0]==cmap[ord('ȷ' if s[0]=='í' else 'J')] and run[2]==('acutecomb',0,-ADV//2,0)
    for a,b,c,d in canonical_pairs(records):
        assert shape(a+b)==shape(c+d)==shape(nfd(a+b)),(a,b,c,d)
    look=next(l for l in f['GSUB'].table.LookupList.Lookup if l.LookupType==4 and l.LookupFlag==0)
    ligs={(a,*lig.Component):lig.LigGlyph for sub in look.SubTable for a,entries in sub.ligatures.items() for lig in entries}
    decomposed=[c for c in patterns if len(nfd(c))>1]
    assert len(ligs)==len(decomposed)==181
    for c in decomposed:
        assert shape(nfd(c))==shape(c)==[(cmap[ord(c)],ADV,0,0)]
        assert ligs[tuple(cmap[ord(x)] for x in nfd(c))]==cmap[ord(c)]
    # Require a real Windows BMP mapping as well as the preferred cmap.
    # Test the Unicode bases and combining grave, never a spacing grave.
    win_cmap=f['cmap'].getcmap(3,1)
    assert win_cmap is not None and win_cmap.cmap==cmap
    assert os2.ulUnicodeRange1 & (1<<29) and os2.ulCodePageRange1==0x193
    ygrave={}
    for composed,base_letter,expected in [('Ỳ','Y','02458'),('ỳ','y','0245')]:
        decomp=base_letter+'\u0300'
        assert nfd(composed)==decomp
        name=win_cmap.cmap[ord(composed)]
        assert f.getGlyphID(name)>0 and geometry(f,name,target)==expected
        assert f['glyf'][name].numberOfContours==len(expected)+(2 if target==HEXAGON else 0)
        assert ligs[(cmap[ord(base_letter)],cmap[0x300])]==name
        for lang in ('und','en','cy','vi'):
            assert shape(decomp,lang)==shape(composed,lang)==[(name,ADV,0,0)]
        ygrave[f'U+{ord(composed):04X}']=dict(glyph=name,gid=f.getGlyphID(name),
            positions=expected,advance=ADV,components=[f'U+{ord(c):04X}' for c in decomp])
    assert shape('A\u00a0B')==[(cmap[ord(c)],ADV,0,0) for c in 'A\u00a0B']
    assert all(shape(c)==[(cmap[ord(c)],ADV,0,0)] for c in patterns if c not in marks and ord(c) not in SEPARATORS)
    for m in marks:
        assert shape(' '+m)==[('space',ADV,0,0),(cmap[ord(m)],0,-ADV//2,0)]
    for m1,m2 in product(marks,repeat=2):
        cluster=shape('x'+m1+m2)
        assert len(cluster)==3 and cluster[0]==('x',ADV,0,0)
        assert all(z[1:]==(0,-ADV//2,0) for z in cluster[1:])
    shape_pips={cmap[ord(c)]:set(p) for c,p in patterns.items()}
    shape_pips.update({name:set(p) for name,p in {**HELPER,**VARIANTS}.items()})
    dotted=set()
    variants=set()
    bases=[c for c in patterns if records[ord(c)]['kind']=='spacing']
    runs=[]
    for b,m in product(bases,marks):
        cluster=shape(b+m)
        runs.append([b+m,''.join(sorted(set().union(*(shape_pips[r[0]] for r in cluster))))])
        assert cluster[0][1:]==(ADV,0,0) and len(cluster) in (1,2),(b,m,cluster)
        assert all(x[0]!='.notdef' for x in cluster)
        if len(cluster)==2:
            assert cluster[1][1:]==(0,-ADV//2,0),(b,m,cluster)
            a,v=cluster[0][0],cluster[1][0]
            assert shape_pips[v]-shape_pips[a],(b,m,cluster)
            if v in VARIANTS:
                variants.add(v)
            if b=='◌':
                dotted.add(''.join(sorted(shape_pips[a]|shape_pips[v])))
    assert len(dotted)==14 and dotted.isdisjoint(seen)
    assert digest(json.dumps(runs,separators=(',',':')).encode())==BASELINE_MARKS
    assert variants==set(VARIANTS)
    for base,sub in zip('ijį',[cmap[0x131],cmap[0x237],'iogonek.dotless']):
        assert shape(base+'\u030b')[0][0]==sub
    result={'family':target.family,'version':VERSION,'repository':PROJECT,'pip_shape':target.shape,
            'mapped_codepoints':len(cmap),'unchanged_1_101_patterns':len(prior),
            'added_codepoints':len(set(cmap)-set(core)-SEPARATORS),
            'distinct_dotted_circle_previews':len(dotted),
            'numberOfHMetrics':f['hhea'].numberOfHMetrics,'zero_advance_glyphs':zero_width,'ttf_sha256':digest(raw),'map_sha256':digest(charmap.read_bytes()),
            'gf_latin_core_git_blob':BLOB,'required':len(core),'covered':len(core&set(cmap)),
            'missing':sorted(core-set(cmap)),'retained_non_core':['U+2028','U+2029'],
            'distinct_visible_spacing':len(seen)-len(marks),'nonspacing_marks':len(marks),
            'encoded_nonempty_pattern_collisions':0,'blank_codepoints':['U+%04X'%c for c in sorted(blanks)],
            'spacing_advance':ADV,'case_pairs_plus_one':len(info['case_pairs']),
            'all_us_shift_inheritance':47,'matched_nfc_nfd':len(decomposed),
            'spacing_mark_tests':len(bases)*len(marks),'two_mark_attachment_tests':len(marks)**2,
            'harfbuzz':hb.version_string(),'ofl_sha256':digest(ofl)}
    if target!=CIRCLE:
        result.update(reference_1_121_sha256=RELEASE_TTF,
                      glyphs_matching_1_121_grids_and_metrics=len(f.getGlyphOrder()))
        if target==SQUARE:
            result.update(pip_side=2*RADIUS)
        else:
            size=info['grid']['ink_size']
            result.update(ink_size=size,axis_clearance=[STEP-d for d in size],
                          vertices=EXPECTED_POINTS[target],pitch=STEP,
                          unchanged_tables=['cmap','hmtx','hhea','OS/2','post','GDEF','GPOS','GSUB'])
    else:
        result.update(pip_diameter=2*RADIUS,printable_ascii_matching_reference=95,
                      ascii_outline_metrics_sha256=ASCII_SHA,baseline_outline_metrics=BASELINE_OUTLINES,
                      unchanged_1_111=373)
    result.update(default_mark_grids_matching_1_111=len(runs),core_entries=len(names),core_unencoded_roles=ROLES,
        locl_systems=list(LANGUAGES),dutch_sequences=2,canonical_pairs=len(list(canonical_pairs(records))),
        win=[os2.usWinAscent,os2.usWinDescent],typo_and_hhea=[1933,-525,0],use_typo_metrics=True)
    result.update(y_grave=ygrave,windows_bmp_core_coverage=len(core & set(win_cmap.cmap)),
                  core_nfc_nfd=sum(ord(c) in core for c in decomposed),
                  windows_codepage_mask=hex(os2.ulCodePageRange1))
    if baseline:
        assert digest(baseline.read_bytes())==BASELINE_TTF
        base=TTFont(baseline)
        assert fingerprint(base,True)==BASELINE_OUTLINES
        old=hb.Font(hb.Face(baseline.read_bytes()))
        for s in [*patterns,*(nfd(c) for c in decomposed),*(p[0] for p in runs)]:
            buf=hb.Buffer();buf.add_str(s);buf.guess_segment_properties();buf.language='und'
            hb.shape(old,buf)
            expected=[(base.getGlyphName(i.codepoint),p.x_advance,p.x_offset,p.y_offset)
                      for i,p in zip(buf.glyph_infos,buf.glyph_positions)]
            assert shape(s)==expected,s
        result.update(baseline_sha256=BASELINE_TTF,default_run_matches=len(patterns)+len(decomposed)+len(runs))
    if original:
        from PIL import ImageFont
        assert digest(original.read_bytes())==ORIGINAL and fingerprint(TTFont(original))==ASCII_SHA
        sizes=[16,32,64,96,128,256,320]
        for size in sizes:
            fonts=[ImageFont.truetype(str(p),size) for p in (original,ttf)]
            for ch in map(chr,range(32,127)):
                assert len({(face.getbbox(ch,anchor='ls'),face.getlength(ch),bytes(face.getmask(ch))) for face in fonts})==1
        result.update(original_sha256=ORIGINAL,ascii_render_sizes=sizes,ascii_render_matches=len(sizes)*95)
    if previous:
        from PIL import ImageFont
        assert digest(previous.read_bytes())==PRIOR_TTF
        old=TTFont(previous)
        assert set(old.getBestCmap())==core|SEPARATORS
        for cp,old_name in old.getBestCmap().items():
            assert old['hmtx'][old_name]==f['hmtx'][cmap[cp]]
            assert geometry(old,old_name)==patterns[chr(cp)]
        sizes=[13,16,17,23,32,55,64,73,96,128,256,320]
        for size in sizes:
            fonts=[ImageFont.truetype(str(p),size) for p in (previous,ttf)]
            for ch in prior:
                assert len({(face.getbbox(ch,anchor='ls'),face.getlength(ch),bytes(face.getmask(ch))) for face in fonts})==1,(size,ch)
        result.update(previous_sha256=PRIOR_TTF,prior_render_sizes=sizes,prior_render_matches=len(sizes)*len(prior))
    return result

def parse_args(default_shape=None):
    parser=argparse.ArgumentParser()
    add_shape_option(parser,default_shape)
    parser.add_argument('--original',type=Path,help='Optional path to the unchanged 1.000 TTF')
    parser.add_argument('--previous',type=Path,help='Optional path to the 1.101 TTF')
    parser.add_argument('--baseline',type=Path,help='Optional immutable v1.111 reference TTF')
    parser.add_argument('--report',type=Path)
    args=parser.parse_args()
    if args.shape not in (None,'circle') and (args.original or args.previous):
        parser.error('--original and --previous compare circular raster images and require circle pips')
    return args

def run_validation(args):
    result=check(args.original,args.previous,args.baseline,target=TARGETS.get(args.shape))
    report=json.dumps(result,indent=2)+'\n'
    if args.report:
        args.report.write_text(report,encoding='utf-8',newline='\n')
    print(report,end='')

if __name__=='__main__':
    run_validation(parse_args())
