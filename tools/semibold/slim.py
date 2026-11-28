import io, sys
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

TOL = 1.0


def slim(g, glyf):
    coords, ends, flags = g.getCoordinates(glyf)
    out_c, out_f, out_e, st = [], [], [], 0
    for e in ends:
        pts = [(tuple(coords[i]), flags[i] & 1) for i in range(st, e + 1)]
        st = e + 1
        changed = True
        while changed and len(pts) > 3:
            changed = False
            n = len(pts)
            for i in range(n):
                (p, on), (a, aon), (b, bon) = pts[i], pts[i - 1], pts[(i + 1) % n]
                if not on and aon and bon:
                    # off-curve on the straight line a-b -> line segment
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    L = (dx * dx + dy * dy) ** 0.5 or 1
                    d = abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / L
                    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (L * L)
                    if d <= TOL and 0 < t < 1:
                        del pts[i]; changed = True; break
                if on and not aon and not bon:
                    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    if abs(m[0] - p[0]) <= TOL and abs(m[1] - p[1]) <= TOL:
                        del pts[i]; changed = True; break
        out_c += [p for p, _ in pts]; out_f += [on for _, on in pts]; out_e.append(len(out_c) - 1)
    g.coordinates = GlyphCoordinates(out_c); g.flags = bytearray(out_f); g.endPtsOfContours = out_e


f = TTFont(sys.argv[1])
glyf = f['glyf']
n0 = n1 = 0
for n in glyf.keys():
    g = glyf[n]
    if g.isComposite() or g.numberOfContours <= 0: continue
    n0 += len(g.coordinates); slim(g, glyf); n1 += len(g.coordinates)
print(f'points {n0} -> {n1}')
f.save(sys.argv[2])
