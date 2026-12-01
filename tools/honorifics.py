"""Import the honorific SVGs in sources/honorifics/ (map.tsv: codes, file, phrase, optional scale) into a Kitab SFD.

fontforge -quiet -lang=py -script tools/honorifics.py Kitab-Regular.sfd
Each SVG is scaled to fit a BOX_W x BOX_H box, centred on CENTER_Y, with SIDE units either side,
roughly the size of Kitab's own honorifics.
"""
import sys
from pathlib import Path

import fontforge
import psMat

BOX_W, BOX_H, CENTER_Y, SIDE = 2300, 1800, 550, 80
EXTRA_CODES = {0xE100: [0xFBC3]}

src = Path(__file__).resolve().parent.parent / 'sources/honorifics'
path = sys.argv[1]
font = fontforge.open(path)


def glyph_for(cp):
    if cp in font:
        return font[cp]
    name = f'uni{cp:04X}' if cp <= 0xFFFF else f'u{cp:05X}'
    return font.createChar(cp, name)


def add_alt(g, codes):
    alts = [a for a in (g.altuni or ()) if a[0] not in codes]
    g.altuni = tuple(alts) + tuple((c, -1, 0) for c in codes) or None


for line in (src / 'map.tsv').read_text(encoding='utf-8').splitlines():
    codes, name, _, *extra = line.split('\t')
    cps = [int(c, 16) for c in codes.split(',')]
    g = glyph_for(cps[0])
    g.foreground = fontforge.layer()
    g.importOutlines(str(src / f'smp-{name}.svg'))
    x0, y0, x1, y1 = g.boundingBox()
    s = min(BOX_W / (x1 - x0), BOX_H / (y1 - y0)) * (float(extra[0]) if extra else 1)
    m = psMat.compose(psMat.compose(psMat.translate(-x0, -(y0 + y1) / 2), psMat.scale(s)), psMat.translate(SIDE, CENTER_Y))
    layer = g.foreground
    layer.transform(m)
    g.foreground = layer
    g.removeOverlap()
    g.round()
    g.correctDirection()
    g.width = round((x1 - x0) * s) + 2 * SIDE
    g.vwidth = font.ascent + font.descent
    g.glyphclass = 'baseglyph'
    if cps[1:]:
        add_alt(g, cps[1:])

for cp, extra in EXTRA_CODES.items():
    if cp in font:
        add_alt(font[cp], extra)

font.save(path)
