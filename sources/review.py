"""Recheck the five local faces, render proofs and package the three polygons."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

import uharfbuzz as hb
from fontTools.ttLib import TTFont

from comparison import comparison
from mapping import MAP, TTF, OUT
from proof import SIZES, TEXT_SHA, ROWS_SHA, sample, row_key, render_page, inspect_page
from targets import CIRCLE, SQUARE, POLYGONS, TARGETS
from validate import check, RELEASE_TTF, SQUARE_TTF


ROOT = OUT.parent
REVIEW = ROOT / 'build' / 'review'


def save_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False)+'\n', encoding='utf-8', newline='\n')


def fixtures():
    reference = json.loads(MAP.read_bytes())
    text, data = sample(reference)
    rows = json.loads(data)
    with TTFont(TTF) as font:
        encoded = {name: cp for cp, name in font.getBestCmap().items()}
        metrics = []
        for gid, name in enumerate(font.getGlyphOrder()):
            advance, lsb = font['hmtx'][name]
            cp = encoded.get(name)
            metrics.append(dict(gid=gid, name=name, unicode=f'U+{cp:04X}' if cp else None,
                                advance=advance, lsb=lsb))
    common = REVIEW / 'fixtures'
    common.mkdir(parents=True, exist_ok=True)
    save_json(common/'metrics.json', metrics)
    for name, raw in [('Latin-Core-319.txt', text), ('rows.json', data), ('Row-key.txt', row_key(rows['input']))]:
        (common/name).write_bytes(raw)
    return rows


def prepare_windows(kit, target, report):
    from native_windows import prepare
    dest = REVIEW / 'windows' / target.shape
    (dest/'Source').mkdir(parents=True, exist_ok=True)
    for name, data in prepare(kit, target, report).items():
        (dest/'Source'/name).write_bytes(data)
    for name in ('Latin-Core-319.txt', 'rows.json', 'Row-key.txt'):
        (dest/name).write_bytes((REVIEW/'fixtures'/name).read_bytes())
    (dest/target.ttf.name).write_bytes(target.ttf.read_bytes())


def windows_evidence(folder, target, digest, grids, files):
    """Include the latest matching native run only after checking its saved images."""
    results = sorted(folder.glob('Results-*/validation.json'), reverse=True)
    for path in results:
        native = json.loads(path.read_bytes())
        if native['font_sha256'] != digest:
            continue
        assert (native['sample_sha256'], native['grid_sha256']) == (TEXT_SHA, ROWS_SHA)
        root = path.parent
        pages = []
        for pt in SIZES:
            png = root/f'{target.postscript}-1.121-{pt}pt.png'
            page = inspect_page(png, grids, pt)
            assert page['png_sha256'] == native['sizes'][str(pt)]['png_sha256']
            pages.append(page)
            files.append(png)
        files.extend(root/name for name in ('Coverage.csv','Cells.csv','Glyph-runs.csv',
                                            'Validation-Report.txt','Run.log','validation.json'))
        return dict(report=path.relative_to(ROOT).as_posix(), status=native['status'],
                    windows=native['windows'], runner=native['runner'], png_checks=pages)
    return None


def summary(results):
    lines = [
        '# Null Byte 1.121 polygon review', '',
        '[Five-face comparison](Pip-comparison.png) · [Machine-readable evidence](manifest.json) '
        '· [Native handoff and Square control](../../NATIVE.md)', '',
        'Each face matches the frozen circular font for 373 code points and 389 glyph IDs and metrics. '
        'The checks cover 181 decompositions, 4,970 base and mark combinations and 196 two-mark cases. '
        'No nonempty encoded patterns collide.', '',
        '## Render checks at 96 dpi', '',
        'Each row covers 609 grids, 2,436 pips and 145 NFC/NFD crop comparisons per size. '
        'The final three columns measure separation when every pixel differing from the background counts as ink.', '',
        '| Face | Renderer | Half contrast, all sizes | Strict 12 pt | Strict 24 pt | Strict 48 pt |',
        '| --- | --- | --- | --- | --- | --- |',
    ]
    for name, item in results['variants'].items():
        runs = [('HarfBuzz', item['harfbuzz_pages'])]
        native = item.get('directwrite')
        if native:
            runs.append(('Windows DirectWrite', native['png_checks']))
        for engine, pages in runs:
            strict = ' | '.join(p['strict_background'] for p in pages)
            lines.append(f'| {name.title()} | {engine} | PASS | {strict} |')
    lines.extend(['', 'WARN identifies faint antialiasing connections. '
                  'The per-page results list the affected row and cell numbers. '
                  'Native macOS and Ubuntu runs for these polygons are pending.', ''])
    for name, item in results['variants'].items():
        stem = item['postscript']
        folder = f'../{name}/{stem}'
        lines.extend([f"## {item['family']} Regular", '',
                      f'[TTF]({folder}.ttf) · [UFO]({folder}.ufo/) · [Map]({folder}.json) · '
                      f'[Specimen]({folder}-specimen.png) · [Build checks](../{name}/validation.json)', '',
                      f"TTF SHA-256 `{item['ttf_sha256']}`", ''])
        native = item.get('directwrite')
        if native:
            path = Path(native['report']).relative_to('build/review').as_posix()
            lines.extend([f"Windows {native['windows']} {native['runner']} [{native['status']}]({path})", ''])
    (REVIEW/'Results.md').write_text('\n'.join(lines), encoding='utf-8', newline='\n')


def package(files):
    # Explicit inventory avoids including local executables or earlier test runs.
    members = sorted((file.relative_to(ROOT).as_posix(), file) for file in files)
    hashes = ''.join(f'{sha256(p.read_bytes()).hexdigest()}  {name}\n' for name, p in members)
    (REVIEW/'SHA256SUMS').write_text(hashes, encoding='utf-8', newline='\n')
    archive = REVIEW/'NullByte-1.121-Polygons.zip'
    with ZipFile(archive, 'w', compression=ZIP_DEFLATED) as z:
        for name, path in members:
            z.write(path, name)
        z.writestr('SHA256SUMS', hashes)
    with ZipFile(archive) as z:
        assert z.testzip() is None
        for name, path in members:
            assert z.read(name) == path.read_bytes(), name
    print(archive)


def review(kit):
    assert sha256(TTF.read_bytes()).hexdigest() == RELEASE_TTF
    assert sha256(SQUARE.ttf.read_bytes()).hexdigest() == SQUARE_TTF
    rows = fixtures()
    fonts = {}
    results = {'reference_sha256': RELEASE_TTF, 'square_sha256': SQUARE_TTF,
               'renderer': 'HarfBuzz '+hb.version_string(), 'dpi': 96, 'variants': {}}
    files = [ROOT/'OFL.txt', OUT/'targets.py', OUT/'check_macos.py', OUT/'proof.py',
             ROOT/'NATIVE.md', REVIEW/'Pip-comparison.png', REVIEW/'manifest.json', REVIEW/'Results.md']
    files.extend(REVIEW/'fixtures'/name for name in ('rows.json','Latin-Core-319.txt','Row-key.txt','metrics.json'))
    for target in TARGETS.values():
        path = TTF if target == CIRCLE else target.ttf
        fonts[target] = hb.Font(hb.Face(path.read_bytes()))
        report = check(target=None if target == CIRCLE else target)
        if target not in POLYGONS:
            continue
        save_json(target.folder/'validation.json', report)
        pages = []
        for pt in SIZES:
            page = target.folder / f'{target.postscript}-{pt}pt.png'
            render_page(fonts[target], fonts[CIRCLE], rows['input'], pt, page)
            pages.append(inspect_page(page, rows['grids'], pt))
            files.append(page)
        item = dict(family=target.family, postscript=target.postscript, version=report['version'],
                    file=path.relative_to(ROOT).as_posix(), bytes=path.stat().st_size,
                    ttf_sha256=report['ttf_sha256'], map_sha256=report['map_sha256'],
                    ink_size=report['ink_size'], vertices=report['vertices'],
                    axis_clearance=report['axis_clearance'], harfbuzz_pages=pages)
        results['variants'][target.shape] = item
        files.extend([path, target.charmap, target.folder/'validation.json',
                      target.folder/(target.postscript+'-specimen.png'), target.folder/'showcase.png'])
        files.extend(p for p in target.ufo.rglob('*') if p.is_file())
        if kit:
            prepare_windows(kit, target, report)
            folder = REVIEW/'windows'/target.shape
            files.extend(folder/name for name in (path.name,'Latin-Core-319.txt','Row-key.txt','rows.json'))
            files.extend(folder/'Source'/name for name in ('validate.cpp','run.h','reference.h','pixels.h'))
            item['directwrite'] = windows_evidence(folder, target, report['ttf_sha256'], rows['grids'], files)
        print(target.shape, report['ttf_sha256'], 'strict', [p['strict_background'] for p in pages])
    comparison(fonts, REVIEW/'Pip-comparison.png')
    save_json(REVIEW/'manifest.json', results)
    summary(results)
    package(files)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run the review without Python optimization.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--windows-kit', type=Path, help='Include adapted DirectWrite sources from the 1.121 kit.')
    review(parser.parse_args().windows_kit)
