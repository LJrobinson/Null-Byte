"""Build and validate one local Null Byte font with the current Python."""
import os
import subprocess
import sys

from finish import finish
from generate import create_ufo
from targets import TARGETS
from validate import parse_args, run_validation


def build(target):
    create_ufo(target)
    subprocess.run([
        sys.executable, '-B', '-m', 'fontmake', '-u', target.ufo, '-o', 'ttf',
        '--keep-direction', '--keep-overlaps', '--no-autohint', '--no-production-names',
        '--output-path', target.ttf,
    ], check=True, env={**os.environ, 'SOURCE_DATE_EPOCH': '1798329600'})
    finish(target)


if __name__ == '__main__':
    args = parse_args(default_shape='circle')
    target = TARGETS[args.shape]
    build(target)
    if args.report is None:
        args.report = target.folder / 'validation.json'
    run_validation(args)
