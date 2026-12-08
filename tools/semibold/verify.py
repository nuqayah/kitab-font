import json
import sys

import uharfbuzz as hb

sys.path.insert(0, 'tools/semibold')
from dev import haus, samp
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

SAMPLES = [
    'بسم الله الرحمن الرحيم',
    'الْحَمْدُ لِلَّهِ رَبِّ الْعَالَمِينَ',
    'مَالِكِ يَوْمِ الدِّينِ',
    'إِيَّاكَ نَعْبُدُ وَإِيَّاكَ نَسْتَعِينُ',
    'اهْدِنَا الصِّرَاطَ الْمُسْتَقِيمَ',
    'صِرَاطَ الَّذِينَ أَنْعَمْتَ عَلَيْهِمْ غَيْرِ الْمَغْضُوبِ عَلَيْهِمْ وَلَا الضَّالِّينَ',
    'وَإِنَّكَ لَعَلَىٰ خُلُقٍ عَظِيمٍ',
    'لا لأ لإ لآ فبالله والله تالله',
    'أَنۢبِـُٔونِی ٱلنَّبِیِّـۧنَ یَسۡتَحۡیِۦۤ لَلۡـَٔاخِرَةَ',
    'قال رحمه الله: «كتاب» ﴿قُلْ هُوَ ٱللَّهُ أَحَدٌ﴾ ۝١٢ ؟ ، ؛',
    'رك رع دع وا را فلله ريح',
]


def shape(path_or_blob, text, var=None):
    blob = hb.Blob.from_file_path(path_or_blob) if isinstance(path_or_blob, str) else hb.Blob(path_or_blob)
    font = hb.Font(hb.Face(blob))
    if var:
        font.set_variations(var)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def names(path):
    return TTFont(path).getGlyphOrder()


vf = 'build/semibold/Kitab-VF.ttf'
frozen = set(json.load(open('build/semibold/frozen.json')))
_g = TTFont(vf)['glyf']
def deps(n):
    g = _g[n]
    return {n} | (set().union(*(deps(c.glyphName) for c in g.components)) if g.isComposite() else set())
frozen = {n for n in _g.keys() if deps(n) & frozen}
for ref, w in (('Kitab-Regular.ttf', 400), ('Kitab-Bold.ttf', 700)):
    rn, vn = names(ref), names(vf)
    bad = []
    for t in SAMPLES:
        a = [(rn[g], *r) for g, *r in shape(ref, t)]
        b = [(vn[g], *r) for g, *r in shape(vf, t, {'wght': w})]
        if a != b:
            diffs = [(x, y) for x, y in zip(a, b) if x != y]
            if w == 700:
                diffs = [(x, y) for x, y in diffs if x[0] not in frozen]
            if diffs or len(a) != len(b):
                bad.append((t, diffs[:4]))
    print(f'shaping vs {ref} at wght={w}: {len(SAMPLES) - len(bad)}/{len(SAMPLES)} samples identical')
    for t, d in bad:
        print('   ', t, d)
    inst = instantiateVariableFont(TTFont(vf), {'wght': w})
    reff = TTFont(ref)
    worst = []
    for n in inst.getGlyphOrder():
        if n in reff.getGlyphOrder() and not (w == 700 and n in frozen) and inst['glyf'][n].numberOfContours:
            worst.append((round(haus(samp(reff, n), samp(inst, n)), 2), n))
    worst.sort(reverse=True)
    print(f'   outline max deviation vs {ref} (excluding frozen at 700): {worst[:4]}')

from fontTools.varLib import interpolatable
R, B = TTFont('build/semibold/R-m.ttf'), TTFont('build/semibold/B-m.ttf')
probs = interpolatable.test([R.getGlyphSet(), B.getGlyphSet()], names=['R', 'B'], glyphs=R.getGlyphOrder())
bad = sorted(g for g, ps in probs.items() if any(p['type'] in ('wrong_start_point', 'contour_order', 'node_count', 'contour_count') for p in ps))
print(f'masters: start point / contour order / structure mismatches: {bad or "none"}')
