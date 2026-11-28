import re, json, sys, os
os.makedirs('build/semibold', exist_ok=True)
from collections import Counter, defaultdict
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.varLib import interpolatable

src = open('subset.mjs').read()
text = re.search(r'chars_text = `(.*?)`', src, re.S).group(1).replace('\n', '').replace('\\\\', '\\')
unis = []
for r in re.findall(r"'U\+([0-9A-F]+)(?:-([0-9A-F]+))?'", src.split('const chars_text')[0]):
    a = int(r[0], 16); b = int(r[1] or r[0], 16); unis += range(a, b + 1)
R, B = TTFont('Kitab-Regular.ttf'), TTFont('Kitab-Bold.ttf')
opts = subset.Options(); opts.layout_features = ['*']
s = subset.Subsetter(opts); s.populate(text=text, unicodes=unis + [0x20])
s._prune_pre_subset(R); s._closure_glyphs(R)
served = set(s.glyphs_retained)
glyf_r, glyf_b = R['glyf'], B['glyf']
# leaf outlines used by served glyphs
leaves, comp_mismatch = set(), []
def walk(n):
    g = glyf_r[n]
    if g.isComposite():
        cr = [c.glyphName for c in g.components]
        gb = glyf_b[n]
        cb = [c.glyphName for c in gb.components] if gb.isComposite() else None
        if cr != cb: comp_mismatch.append(n)
        for c in cr: walk(c)
    elif g.numberOfContours: leaves.add(n)
for n in served: walk(n)
gsr, gsb = R.getGlyphSet(), B.getGlyphSet()
targets = sorted(leaves | set(comp_mismatch))
probs = interpolatable.test([gsr, gsb], names=['R', 'B'], glyphs=targets)
kinds = Counter(); per = defaultdict(set)
for g, ps in probs.items():
    for p in ps:
        kinds[p['type']] += 1; per[g].add(p['type'])
arabic = lambda n: n.startswith(('uni06','uni07','uni08','uniF','_'))
bad = set(per)
print(f'served glyphs {len(served)}; leaf outlines {len(leaves)}; composites w/ differing components {len(comp_mismatch)}')
print(f'leaf/mismatched glyphs with problems: {len(bad)} (arabic {sum(map(arabic,bad))}, other {len(bad)-sum(map(arabic,bad))})')
print('problem types (count of glyphs):', Counter(t for v in per.values() for t in v).most_common())
# glyphs that have only "soft" problems
hard = {'contour_count','node_count','node_incompatibility','missing'}
softonly = [g for g,v in per.items() if not (v & hard)]
print('soft-only (order/start/direction/kink etc):', len(softonly))
print('hard (point/contour structure):', len(bad)-len(softonly))
json.dump({'served': sorted(served), 'targets': targets, 'problems': {g: sorted(v) for g,v in per.items()}, 'comp_mismatch': comp_mismatch}, open('build/semibold/baseline.json','w'), indent=1)
