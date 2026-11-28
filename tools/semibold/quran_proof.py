# /// script
# requires-python = ">=3.12"
# dependencies = ["fonttools", "uharfbuzz", "freetype-py", "numpy"]
# ///
"""Proof Kitab-SemiBold.ttf over every distinct word of a Quran text against Regular and Bold.

uv run tools/semibold/quran_proof.py ~/dev/quran-text/quran-text/quran-uthmani.txt [wght]
Writes build/semibold/quran-proof.json (flagged words) and prints a summary.
"""
import json
import re
import sys
from collections import Counter, defaultdict

import freetype
import numpy as np
import uharfbuzz as hb
from fontTools.ttLib import TTFont

TEXT = sys.argv[1]
WGHT = float(sys.argv[2]) if len(sys.argv) > 2 else 540
T = (WGHT - 400) / 300
PX = 128  # pixels per em for collision rasters (2048 units -> 16 units/px)
FONTS = {'R': 'Kitab-Regular.ttf', 'S': 'Kitab-SemiBold.ttf', 'B': 'Kitab-Bold.ttf'}
BASE_RANGE = [(0x600, 0x6FF), (0x8A0, 0x8FF), (0xFD3E, 0xFD3F), (0xFDF2, 0xFDF2)]
PHRASES = set(map(ord, '۞۩')) | set(range(0xFD40, 0xFD50)) | {0xFDFA, 0xFDFB, 0xFDFD, 0xFDFE, 0xFDFF}


class Font:
    def __init__(self, path):
        self.tt = TTFont(path)
        self.order = self.tt.getGlyphOrder()
        self.cmap = self.tt.getBestCmap()
        gdef = self.tt['GDEF'].table.GlyphClassDef.classDefs
        self.mark = {n for n, c in gdef.items() if c == 3}
        self.hb = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
        self.ft = freetype.Face(path)
        self.ft.set_char_size(PX * 64)
        self.scale = PX / self.tt['head'].unitsPerEm
        self.cache = {}

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf)
        return [(self.order[i.codepoint], i.cluster, p.x_advance, p.x_offset, p.y_offset)
                for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def bitmap(self, name):
        if name not in self.cache:
            self.ft.load_glyph(self.order.index(name), freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
            g = self.ft.glyph
            bm = g.bitmap
            a = np.array(bm.buffer, dtype=np.uint8).reshape(bm.rows, bm.pitch)[:, :bm.width] > 96
            self.cache[name] = (a, g.bitmap_left, g.bitmap_top)
        return self.cache[name]

    def masks(self, run):
        out, x = [], 0
        for name, _, adv, xo, yo in run:
            a, left, top = self.bitmap(name)
            px = round((x + xo) * self.scale) + left
            py = -round(yo * self.scale) - top  # y down
            out.append((a, px, py))
            x += adv
        return out


def overlap(m1, m2):
    (a, x1, y1), (b, x2, y2) = m1, m2
    if not a.size or not b.size:
        return 0
    l, r = max(x1, x2), min(x1 + a.shape[1], x2 + b.shape[1])
    t, bt = max(y1, y2), min(y1 + a.shape[0], y2 + b.shape[0])
    if l >= r or t >= bt:
        return 0
    return int((a[t - y1:bt - y1, l - x1:r - x1] & b[t - y2:bt - y2, l - x2:r - x2]).sum())


def collisions(font, run):
    ms = font.masks(run)
    out = {}
    for i in range(len(run)):
        for j in range(i + 1, len(run)):
            if run[i][0] in font.mark or run[j][0] in font.mark:
                v = overlap(ms[i], ms[j])
                if v:
                    out[(i, j)] = v
    return out


def main():
    F = {k: Font(v) for k, v in FONTS.items()}
    text = open(TEXT, encoding='utf-8').read()
    words = Counter(re.findall(r'\S+', text))
    chars = {ord(c) for c in text if not c.isspace()}
    base_chars = {c for c in chars if any(a <= c <= b for a, b in BASE_RANGE) and c not in PHRASES}
    missing = sorted(hex(c) for c in base_chars if c not in F['S'].cmap)
    phrase_chars = sorted(chr(c) for c in chars & PHRASES)

    stats = Counter()
    flagged = defaultdict(list)
    for w, n in words.items():
        if any(ord(c) in PHRASES for c in w):
            stats['skipped (phrase glyphs, served by Regular)'] += 1
            continue
        r, s, b = (F[k].shape(w) for k in 'RSB')
        stats['words'] += 1
        stats['occurrences'] += n
        if any(g[0] == '.notdef' for g in s):
            flagged['notdef'].append(w)
            continue
        if [g[0] for g in s] != [g[0] for g in r]:
            flagged['glyphs differ from Regular'].append(w)
            continue
        same_b = [g[0] for g in b] == [g[0] for g in r]
        if same_b:
            worst = 0
            for gr, gs, gb in zip(r, s, b):
                for k in (2, 3, 4):
                    exp = gr[k] + T * (gb[k] - gr[k])
                    worst = max(worst, abs(gs[k] - exp))
            if worst > 3:
                flagged['position off the R→B line'].append((w, round(worst)))
        else:
            stats['Bold picks different glyphs (position check skipped)'] += 1
        cr, cs = collisions(F['R'], r), collisions(F['S'], s)
        cb = collisions(F['B'], b) if same_b else {}
        for pair, v in cs.items():
            if v < 6:
                continue
            vr, vb = cr.get(pair, 0), cb.get(pair, 0) if same_b else None
            if vr == 0 and (vb is None or vb == 0):
                flagged['new collision (not in Regular or Bold)'].append((w, s[pair[0]][0], s[pair[1]][0], v))
            elif vb is not None and v > max(vr, vb) * 1.5 + 6:
                flagged['collision worse than both Regular and Bold'].append((w, s[pair[0]][0], s[pair[1]][0], v, vr, vb))
    print(f'text: {TEXT}  wght {WGHT:g}')
    for k, v in stats.items():
        print(f'  {k}: {v}')
    print(f'  base characters missing from SemiBold: {missing or "none"}')
    print(f'  phrase characters in text (Regular serves them): {" ".join(phrase_chars) or "none"}')
    for k, v in flagged.items():
        print(f'  FLAG {k}: {len(v)}  e.g. {v[:6]}')
    if not flagged:
        print('  no flags')
    json.dump({k: v for k, v in flagged.items()}, open('build/semibold/quran-proof.json', 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
