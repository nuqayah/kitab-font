# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools>=4.60"]
# ///
"""Classify each Kitab glyph by lineage: Scheherazade 2.100 x1.30, Scheherazade New x0.8965, or Kitab's own.

uv run tools/provenance.py [Regular|Bold]
Expects misc/Scheherazade-2.100/ and misc/ScheherazadeNew-4.400/ (both OFL, kept out of git).
"""
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.statisticsPen import StatisticsPen
from fontTools.ttLib import TTFont

SCALE_OLD = 1.2997
SCALE_NEW = 0.8965
FIRST_COMMIT = "f6d6408"


def load(p):
    f = TTFont(p)
    return f, f.getGlyphSet(), f.getBestCmap()


def stats(gs, n):
    b, s = BoundsPen(gs), StatisticsPen(glyphset=gs)
    gs[n].draw(b)
    gs[n].draw(s)
    return b.bounds, abs(s.area), s.meanY, s.stddevX, s.stddevY


def same_at(a, b, scale):
    (ba, aa, mya, sxa, sya), (bb, ab, myb, sxb, syb) = a, b
    if not ba or not bb or not ab:
        return False
    return (abs(aa / (ab * scale * scale) - 1) < 0.018 and abs(sxa - scale * sxb) <= 3
            and abs(sya - scale * syb) <= 3 and abs(mya - scale * myb) <= 4)


def pairs(a, b):
    m = {n: n for n in a[0].getGlyphOrder() if n in b[1]}
    for cp, n in a[2].items():
        if cp in b[2]:
            m[n] = b[2][cp]
    return m


def main(weight="Regular"):
    root = Path(__file__).resolve().parent.parent
    with tempfile.NamedTemporaryFile(suffix=".ttf") as k0f:
        k0f.write(subprocess.check_output(["git", "-C", root, "show", f"{FIRST_COMMIT}:Kitab-{weight}.ttf"]))
        k0f.flush()
        K = load(root / f"Kitab-{weight}.ttf")
        O = load(root / f"misc/Scheherazade-2.100/Scheherazade-{weight}.ttf")
        N = load(root / f"misc/ScheherazadeNew-4.400/ScheherazadeNew-{weight}.ttf")
        K0 = load(k0f.name)
        mo, mn, m0 = pairs(K, O), pairs(K, N), pairs(K, K0)
        cat, ex = Counter(), {}
        for n in K[0].getGlyphOrder():
            if not n.startswith(("uni06", "uni07", "uni08", "uniF", "uniE", "_")):
                continue
            a = stats(K[1], n)
            if not a[0]:
                continue
            o = n in mo and same_at(a, stats(O[1], mo[n]), SCALE_OLD)
            nw = n in mn and same_at(a, stats(N[1], mn[n]), SCALE_NEW)
            if o or nw:
                k = {(1, 1): "old+new", (1, 0): "old only", (0, 1): "new only"}[(int(o), int(nw))]
            elif n not in m0:
                k = "kitab: added after first commit"
            elif same_at(a, stats(K0[1], m0[n]), 1.0):
                k = "kitab: present at first commit"
            else:
                k = "kitab: changed after first commit"
            cat[k] += 1
            ex.setdefault(k, []).append(n)
    print(f"Kitab {weight}, Arabic-range glyphs with outlines: {sum(cat.values())}")
    for k, v in cat.most_common():
        print(f"{v:5}  {k:36} e.g. {' '.join(ex[k][:10])}")


if __name__ == "__main__":
    main(*sys.argv[1:])
