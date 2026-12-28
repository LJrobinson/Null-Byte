"""Prepare source copies for the project's separate DirectWrite test kit."""
from hashlib import sha256

from targets import HEXAGON


# Match only the reviewed 1.121 inputs. Never patch a different kit in place.
SOURCE_SHA = {
    'reference.h': '3c09d663fa75b747f5e6af90dd33c02864814e872faa4d0a074689e2f20263da',
    'validate.cpp': '6d6f81e0915a407e1b50bbe7ad398d750165fa00644ae9cc699f54d55765d6e2',
    'pixels.h': '74b4e4b50698eb6f06d9d06531b43ac764b321b6d3ea803c71c7f7b8e42df7ec',
    'run.h': 'af81ef22c5acf130221d1ab1519f9d1f82bc2bce076f7e459eb66baa85c77de4',
}


def prepare(kit, target, report):
    texts = {}
    for filename, expected in SOURCE_SHA.items():
        raw = (kit / 'Source' / filename).read_bytes()
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f'Unexpected Windows source version in {filename}')
        texts[filename] = raw.decode('utf-8')

    def replace(name, before, after):
        if before not in texts[name]:
            raise ValueError(f'Missing source fragment in {name}: {before}')
        texts[name] = texts[name].replace(before, after)

    replace('reference.h', report['reference_1_121_sha256'], report['ttf_sha256'])
    replace('reference.h', 'FONT_BYTES=121656', f'FONT_BYTES={target.ttf.stat().st_size}')
    for name in ('validate.cpp', 'run.h'):
        replace(name, 'NullByte-Regular.ttf', target.ttf.name)
        replace(name, 'Null Byte', target.family)
    replace('run.h', 'NULL BYTE REGULAR', target.family.upper() + ' REGULAR')
    replace('run.h', 'NullByte-1.121-', target.postscript + '-1.121-')
    # Keep the old comparison values explicitly labeled as historical.
    replace('run.h', 'Ubuntu %.5f', 'Circle reference only, Ubuntu %.5f')
    for platform in ('ubuntu', 'macOS'):
        replace('run.h', platform+'_dx_px', 'circle_reference_'+platform+'_dx_px')

    w, h = report['ink_size']
    # 2048 units / 16 px per em at 12 pt. The kit multiplies by s at 24/48 pt.
    replace('validate.cpp', 'right-left-3*s', f'right-left-{w}/128.0*s')
    replace('validate.cpp', 'bottom-top-3*s', f'bottom-top-{h}/128.0*s')
    if target == HEXAGON:
        replace('validate.cpp', 'c->contours++;',
                'if(left==right && top==bottom)return; // isolated bearing point\n        c->contours++;')
    # A triangle's centroid is below its box center. Compare the box center.
    replace('pixels.h', 'double sx=0,sy=0;', '')
    replace('pixels.h', 'sx+=qx+.5;sy+=qy+.5;', '')
    replace('pixels.h', 'sx/count-cx', '(l+right+1)*.5-cx')
    replace('pixels.h', 'sy/count-cy', '(t+b+1)*.5-cy')
    replace('pixels.h', 'abs(right-l+1-3*s)', f'fabs(right-l+1-{w}/128.0*s)')
    replace('pixels.h', 'abs(b-t+1-3*s)', f'fabs(b-t+1-{h}/128.0*s)')
    return {name: text.encode('utf-8') for name, text in texts.items()}
