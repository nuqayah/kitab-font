"""Spike: make Kitab Bold point-compatible with Regular without changing either shape.

Each contour is expanded to explicit quadratic segments between the original on-curve
points ("runs"). When the two masters have the same on-curve count per contour, every run
is equalised by splitting segments (de Casteljau, lossless) at matching arc-length
fractions. Output: compatible R'/B' glyf outlines (all points explicit).
"""
import json
import math
import sys
from collections import Counter

import numpy as np
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphCoordinates
from scipy.optimize import linear_sum_assignment


def contours_of(font, name):
    g = font['glyf'][name]
    coords, ends, flags = g.getCoordinates(font['glyf'])
    out, st = [], 0
    for e in ends:
        out.append([(tuple(coords[i]), bool(flags[i] & 1)) for i in range(st, e + 1)])
        st = e + 1
    return out


def runs_of(contour):
    """List of runs; each run is a list of quadratic segments (p0, c, p1) between explicit on-curves.
    A contour with no on-curve point gets an implied start."""
    pts = contour
    if not any(on for _, on in pts):
        (a, _), (b, _) = pts[-1], pts[0]
        pts = [(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), True)] + pts
    i0 = next(i for i, (_, on) in enumerate(pts) if on)
    pts = pts[i0:] + pts[:i0] + [pts[i0]]
    runs, cur, last_on, ctrl = [], [], pts[0][0], None
    for p, on in pts[1:]:
        if on:
            if ctrl is None:
                cur.append((last_on, mid(last_on, p), p))
            else:
                cur.append((last_on, ctrl, p))
            runs.append(cur)
            cur, last_on, ctrl = [], p, None
        else:
            if ctrl is not None:
                m = mid(ctrl, p)
                cur.append((last_on, ctrl, m))
                last_on = m
            ctrl = p
    return runs


def mid(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


def qpt(s, t):
    (x0, y0), (x1, y1), (x2, y2) = s
    u = 1 - t
    return (u * u * x0 + 2 * u * t * x1 + t * t * x2, u * u * y0 + 2 * u * t * y1 + t * t * y2)


def qlen(s, n=16):
    pts = [qpt(s, i / n) for i in range(n + 1)]
    return sum(math.dist(pts[i], pts[i + 1]) for i in range(n))


def split(s, t):
    p0, c, p1 = s
    a = (p0[0] + (c[0] - p0[0]) * t, p0[1] + (c[1] - p0[1]) * t)
    b = (c[0] + (p1[0] - c[0]) * t, c[1] + (p1[1] - c[1]) * t)
    m = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    return (p0, a, m), (m, b, p1)


def fractions(run):
    ls = [qlen(s) for s in run]
    tot = sum(ls) or 1
    acc, out = 0, []
    for l in ls[:-1]:
        acc += l
        out.append(acc / tot)
    return out


def refine(run, targets):
    """Split `run` so that it has segment boundaries at the given arc-length fractions (plus its own)."""
    own = fractions(run)
    need = len(targets) - len(own)
    if need <= 0:
        return run
    # choose which target fractions to add: those farthest from existing boundaries
    cand = sorted(targets, key=lambda f: -min([abs(f - o) for o in own] + [f, 1 - f]))
    return split_at(run, sorted(cand[:need]))


def split_at(run, add):
    ls = [qlen(s) for s in run]
    tot = sum(ls) or 1
    out, acc, si = [], 0.0, 0
    segs = list(run)
    bounds = []
    for s in segs:
        bounds.append((acc / tot, (acc + qlen(s)) / tot))
        acc += qlen(s)
    for (lo, hi), s in zip(bounds, segs):
        inner = [f for f in add if lo < f < hi]
        rest, base = s, lo
        for f in inner:
            span = hi - base
            t = (f - base) / span if span else 0.5
            a, rest = split(rest, t)
            out.append(a)
            base = f
        out.append(rest)
    return out


def equalise(ra, rb):
    fa, fb = fractions(ra), fractions(rb)
    if len(ra) == len(rb):
        if all(abs(x - y) < 0.15 for x, y in zip(fa, fb)):
            return ra, rb
        return split_at(ra, fb), split_at(rb, fa)
    if len(ra) < len(rb):
        return refine(ra, fractions(rb)), rb
    return ra, refine(rb, fractions(ra))


def signed_area(runs):
    a = 0
    for run in runs:
        for p0, c, p1 in run:
            a += (p0[0] * c[1] - c[0] * p0[1]) + (c[0] * p1[1] - p1[0] * c[1])
    return a / 2


def reverse_runs(runs):
    return [[(p1, c, p0) for p0, c, p1 in reversed(run)] for run in reversed(runs)]


def oncurves(runs):
    return np.array([run[0][0] for run in runs], float)


def contour_stats(runs):
    p = np.array([s[0] for run in runs for s in run], float)
    return np.r_[p.mean(0), p.std(0), abs(signed_area(runs)) ** 0.5]


def match_contours(ca, cb):
    sa = np.array([contour_stats(c) for c in ca])
    sb = np.array([contour_stats(c) for c in cb])
    scale = np.r_[sa[:, :2].std(0) + 50, sa[:, 2:4].std(0) + 50, sa[:, 4].std() + 50]
    cost = np.abs((sa[:, None] - sb[None]) / scale).sum(-1)
    r, c = linear_sum_assignment(cost)
    return [cb[j] for j in c[np.argsort(r)]]


def make_compatible(R, B, name):
    ra = [runs_of(c) for c in contours_of(R, name)]
    rb = [runs_of(c) for c in contours_of(B, name)]
    if len(ra) != len(rb):
        return None, 'contour count'
    rb = match_contours(ra, rb) if len(ra) > 1 else rb
    oa, ob = [], []
    for ca, cb in zip(ra, rb):
        if (signed_area(ca) > 0) != (signed_area(cb) > 0):
            cb = reverse_runs(cb)
        ca, cb = align(ca, cb)
        xa, xb = [], []
        for run_a, run_b in zip(ca, cb):
            ea, eb = equalise(run_a, run_b)
            if len(ea) != len(eb):
                return None, 'refine failed'
            xa += ea
            xb += eb
        oa.append(xa)
        ob.append(xb)
    return (oa, ob), None


def positions(runs):
    ls = [sum(qlen(sg) for sg in run) for run in runs]
    tot = sum(ls) or 1
    return np.cumsum([0] + ls[:-1]) / tot, tot


def norm(pts):
    pts = pts - pts.mean(0)
    return pts / (pts.std() + 1e-9)


def split_run_at(run, f):
    """Split a run at arc-length fraction f into two runs (lossless; new explicit on-curve)."""
    ls = [qlen(sg) for sg in run]
    tot, acc = sum(ls) or 1, 0.0
    for i, (sg, l) in enumerate(zip(run, ls)):
        if acc + l >= f * tot or i == len(run) - 1:
            t = min(max((f * tot - acc) / (l or 1), 0.05), 0.95)
            a, b = split(sg, t)
            return run[:i] + [a], [b] + run[i + 1:]
        acc += l


def split_span(runs, fr):
    """Split consecutive runs at arc-length fractions `fr` of their total length (lossless)."""
    ls = [sum(qlen(sg) for sg in run) for run in runs]
    tot, acc, out = sum(ls) or 1, 0.0, []
    for k, (run, l) in enumerate(zip(runs, ls)):
        lo, hi = acc / tot, (acc + l) / tot
        rest, base = run, lo
        for f in [f for f in fr if lo <= f < hi or (k == len(runs) - 1 and f >= hi)]:
            left, rest = split_run_at(rest, (f - base) / ((hi - base) or 1))
            out.append(left)
            base = f
        out.append(rest)
        acc += l
    return out


def align(ca, cb, gap=0.5):
    """Match on-curves of two contours (cyclic, monotone DP; either side may have on-curves the other
    lacks), then split each side's runs where the other has an unmatched on-curve."""
    n, m = len(ca), len(cb)
    pa = norm(oncurves(ca))
    ua, _ = positions(ca)
    best = None
    for r in range(m):
        Br = cb[r:] + cb[:r]
        cost = np.linalg.norm(pa[:, None] - norm(oncurves(Br))[None], axis=-1) + 4 * np.abs(ua[:, None] - positions(Br)[0][None])
        dp = np.zeros((n + 1, m + 1))
        dp[:, 0], dp[0, :] = gap * np.arange(n + 1), gap * np.arange(m + 1)
        bk = np.zeros((n + 1, m + 1), int)
        bk[1:, 0], bk[0, 1:] = 1, 2
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                opts = (dp[i - 1, j - 1] + cost[i - 1, j - 1], dp[i - 1, j] + gap, dp[i, j - 1] + gap)
                k = int(np.argmin(opts))
                dp[i, j], bk[i, j] = opts[k], k
        if best is None or dp[n, m] < best[0]:
            best = (dp[n, m], r, bk)
    _, r, bk = best
    cb = cb[r:] + cb[:r]
    pairs, i, j = [], n, m
    while i or j:
        k = bk[i, j]
        i, j = (i - 1, j - 1) if k == 0 else (i - 1, j) if k == 1 else (i, j - 1)
        if k == 0:
            pairs.append((i, j))
    a0, b0 = pairs[-1] if pairs else (0, 0)
    ca, cb = ca[a0:] + ca[:a0], cb[b0:] + cb[:b0]
    anchors = [(i - a0, j - b0) for i, j in reversed(pairs or [(0, 0)])] + [(n, m)]
    oa, ob = [], []
    for (i0, j0), (i1, j1) in zip(anchors, anchors[1:]):
        sa, sb = ca[i0:i1], cb[j0:j1]
        fa, fb = positions(sa)[0][1:].tolist(), positions(sb)[0][1:].tolist()
        oa += split_span(sa, fb)
        ob += split_span(sb, fa)
    return oa, ob


def to_glyph(contours):
    coords, flags, ends = [], [], []
    for segs in contours:
        for p0, c, _ in segs:
            coords += [p0, c]
            flags += [1, 0]
        ends.append(len(coords) - 1)
    g = Glyph()
    g.numberOfContours = len(contours)
    g.coordinates = GlyphCoordinates([(round(x), round(y)) for x, y in coords])
    g.flags = bytearray(flags)
    g.endPtsOfContours = ends
    g.program = None
    from fontTools.ttLib.tables import ttProgram
    g.program = ttProgram.Program()
    g.program.fromBytecode(b'')
    return g


if __name__ == '__main__':
    R, B = TTFont('Kitab-Regular.ttf'), TTFont('Kitab-Bold.ttf')
    base = json.load(open('build/semibold/baseline.json'))
    def struct(f, n):
        g = f['glyf'][n]
        if g.isComposite():
            return [c.glyphName for c in g.components]
        c, e, fl = g.getCoordinates(f['glyf'])
        return (list(e), [x & 1 for x in fl])
    names = []
    for n in base['served']:
        gr, gb = R['glyf'][n], B['glyf'][n]
        if gr.isComposite() and gb.isComposite():
            cr, cb = struct(R, n), struct(B, n)
            if cr != cb and sorted(cr) == sorted(cb):
                order = {}
                comps = list(gb.components)
                gb.components = [comps.pop([c.glyphName for c in comps].index(name)) for name in cr]
        elif not gr.isComposite() and not gb.isComposite() and gr.numberOfContours and struct(R, n) != struct(B, n):
            names.append(n)
    res, why = {}, Counter()
    for n in names:
        out, err = make_compatible(R, B, n)
        if err:
            why[err] += 1
            res[n] = {'status': 'unfixed', 'reason': err}
            continue
        oa, ob = out
        res[n] = {'status': 'fixed', 'points': sum(len(c) * 2 for c in oa)}
        for F, c in ((R, oa), (B, ob)):
            g = to_glyph(c)
            g.recalcBounds(F['glyf'])
            F['glyf'][n] = g
            F['hmtx'][n] = (F['hmtx'][n][0], g.xMin)
    fixed = [n for n, v in res.items() if v['status'] == 'fixed']
    print(f'tried {len(names)} simple glyphs: fixed {len(fixed)}, unfixed {dict(why)}')
    R.save('build/semibold/R.ttf')
    B.save('build/semibold/B.ttf')
    json.dump(res, open('build/semibold/fix.json', 'w'), indent=1)
