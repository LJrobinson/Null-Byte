"""Names and isolated output paths for local font builds."""
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Target:
    shape: str
    family: str
    sides: int = 0

    @property
    def postscript(self):
        return self.family.replace(' ', '') + '-Regular'

    @property
    def folder(self):
        return Path(__file__).resolve().parents[1] / 'build' / self.shape

    @property
    def ufo(self):
        return self.folder / (self.postscript + '.ufo')

    @property
    def ttf(self):
        return self.folder / (self.postscript + '.ttf')

    @property
    def charmap(self):
        return self.folder / (self.postscript + '.json')


CIRCLE = Target('circle', 'Null Byte')
SQUARE = Target('square', 'Null Byte Square')
TRIANGLE = Target('triangle', 'Null Byte Triangle', 3)
PENTAGON = Target('pentagon', 'Null Byte Pentagon', 5)
HEXAGON = Target('hexagon', 'Null Byte Hexagon', 6)
POLYGONS = (TRIANGLE, PENTAGON, HEXAGON)
TARGETS = {target.shape: target for target in (CIRCLE, SQUARE, *POLYGONS)}


def add_shape_option(parser, default='circle'):
    parser.add_argument('--shape', choices=TARGETS, default=default,
                        help='Use the corresponding build directory (default: %s).'
                             % (default or 'checked-in release'))
