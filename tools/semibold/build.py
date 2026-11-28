import json
import sys

from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, SourceDescriptor
from fontTools.ttLib import TTFont
from fontTools.varLib import build
from fontTools.varLib.instancer import instantiateVariableFont

WGHT = float(sys.argv[1]) if len(sys.argv) > 1 else 540

from fontTools import subset

served = sorted(json.load(open('build/semibold/baseline.json'))['served'])
fonts = []
for p in ('build/semibold/R.ttf', 'build/semibold/B.ttf'):
    f = TTFont(p)
    o = subset.Options()
    o.layout_features = ['*']
    o.glyph_names = True
    o.notdef_outline = True
    o.name_IDs = ['*']
    o.hinting = False
    o.layout_closure = False
    s = subset.Subsetter(o)
    s.populate(glyphs=served)
    s.subset(f)
    fonts.append(f)
R, B = fonts
import copy
B['GSUB'] = copy.deepcopy(R['GSUB'])
from fontTools.ttLib.tables import otTables as ot


def zero_values(obj, seen=None):
    seen = seen if seen is not None else set()
    if id(obj) in seen:
        return
    seen.add(id(obj))
    if type(obj).__name__ == 'ValueRecord':
        for a in ('XPlacement', 'YPlacement', 'XAdvance', 'YAdvance'):
            if hasattr(obj, a):
                setattr(obj, a, 0)
        return
    if isinstance(obj, list):
        for x in obj:
            zero_values(x, seen)
    elif hasattr(obj, '__dict__'):
        for v in vars(obj).values():
            zero_values(v, seen)


def cov(glyphs, font):
    c = ot.Coverage()
    c.glyphs = sorted(glyphs, key=font.getGlyphID)
    return c


LR, LB = R['GPOS'].table.LookupList.Lookup, B['GPOS'].table.LookupList.Lookup
clones = {}


def zero_clone(idx):
    """Lookup index whose Regular copy is unchanged and Bold copy has zero values."""
    if idx not in clones:
        LR.append(copy.deepcopy(LR[idx]))
        z = copy.deepcopy(LB[idx])
        zero_values(z)
        LB.append(z)
        clones[idx] = len(LR) - 1
    return clones[idx]


regular_only_rules = 0
for i in range(len(LR)):
    lr, lb = LR[i], LB[i]
    if lr.LookupType not in (7, 8):
        continue
    if lr.LookupType == 7 or len(lr.SubTable) != len(lb.SubTable):
        LB[i] = copy.deepcopy(lr)
        continue
    new_r, new_b = [], []
    for sr, sb in zip(lr.SubTable, lb.SubTable):
        if getattr(sr, 'Format', 0) != 3 or getattr(sb, 'Format', 0) != 3:
            new_r.append(sr)
            new_b.append(copy.deepcopy(sr))
            continue
        keys = [('BacktrackCoverage', j) for j in range(sr.BacktrackGlyphCount)] + \
               [('InputCoverage', j) for j in range(sr.InputGlyphCount)] + \
               [('LookAheadCoverage', j) for j in range(sr.LookAheadGlyphCount)]
        Rk = [set(getattr(sr, a)[j].glyphs) for a, j in keys]
        Bk = [set(getattr(sb, a)[j].glyphs) for a, j in keys]
        if Rk == Bk or not all(b <= r for r, b in zip(Rk, Bk)):
            new_r.append(sr)
            new_b.append(copy.deepcopy(sr))
            continue
        parts = [(Bk, False)] + [(Bk[:k] + [Rk[k] - Bk[k]] + Rk[k + 1:], True)
                                 for k in range(len(keys)) if Rk[k] - Bk[k]]
        for sets, reg_only in parts:
            if not all(sets):
                continue
            for font, out in ((R, new_r), (B, new_b)):
                st = copy.deepcopy(sr)
                for (a, j), s in zip(keys, sets):
                    getattr(st, a)[j] = cov(s, font)
                if reg_only:
                    for rec in st.PosLookupRecord:
                        rec.LookupListIndex = zero_clone(rec.LookupListIndex)
                out.append(st)
            regular_only_rules += reg_only
    lr.SubTable, lb.SubTable = new_r, new_b
    lr.SubTableCount = lb.SubTableCount = len(new_r)
R['GPOS'].table.LookupList.LookupCount = len(LR)
B['GPOS'].table.LookupList.LookupCount = len(LB)
print(f'contextual kerning: {regular_only_rules} Regular-only rules fade to zero at Bold via {len(clones)} cloned lookups')
for k in ('FeatureList', 'ScriptList'):
    setattr(B['GPOS'].table, k, copy.deepcopy(getattr(R['GPOS'].table, k)))
gr, gb = R['glyf'], B['glyf']


def sig(g):
    if g.isComposite():
        return ('c', tuple(c.glyphName for c in g.components))
    if not g.numberOfContours:
        return ('e',)
    c, e, f = g.getCoordinates(gr)
    return ('s', tuple(e), tuple(x & 1 for x in f))


frozen = []
for n in R.getGlyphOrder():
    if sig(gr[n]) != sig(gb[n]):
        frozen.append(n)
        gb[n] = gr[n]
        B['hmtx'][n] = (B['hmtx'][n][0], R['hmtx'][n][1])
for t in ('glyf',):
    B[t].glyphOrder = R.getGlyphOrder()
R.save('build/semibold/R-m.ttf')
B.save('build/semibold/B-m.ttf')

ds = DesignSpaceDocument()
a = AxisDescriptor()
a.tag, a.name, a.minimum, a.default, a.maximum = 'wght', 'Weight', 400, 400, 700
ds.addAxis(a)
for path, w in (('build/semibold/R-m.ttf', 400), ('build/semibold/B-m.ttf', 700)):
    s = SourceDescriptor()
    s.path, s.location = path, {'Weight': w}
    ds.addSource(s)
vf, _, _ = build(ds)
vf.save('build/semibold/Kitab-VF.ttf')
inst = instantiateVariableFont(vf, {'wght': WGHT}, updateFontNames=False)
names = {1: 'Kitab SemiBold', 2: 'Regular', 4: 'Kitab SemiBold', 6: 'Kitab-SemiBold', 16: 'Kitab', 17: 'SemiBold'}
nt = inst['name']
nt.names = [n for n in nt.names if n.nameID not in names and n.nameID != 3]
for i, v in names.items():
    nt.setName(v, i, 3, 1, 0x409)
nt.setName(f'Kitab-SemiBold wght={WGHT:g}', 3, 3, 1, 0x409)
inst['OS/2'].usWeightClass = 600
inst['OS/2'].fsSelection = (inst['OS/2'].fsSelection & ~0b100001) | 0b1000000
inst['head'].macStyle = 0
inst.save('build/semibold/Kitab-SemiBold.ttf')
json.dump(frozen, open('build/semibold/frozen.json', 'w'), indent=1)
served = set(served)
print(f'frozen (Regular outline in Bold): {len(frozen)}; of them served: {len(served & set(frozen))}')
