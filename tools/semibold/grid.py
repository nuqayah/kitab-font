import json, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
names = json.load(open(sys.argv[1])) if sys.argv[1].endswith('.json') else sys.argv[1].split(',')
if isinstance(names, dict): names = [n for n, v in names.items() if v['status'] == 'fixed']
vf = TTFont('build/semibold/Kitab-VF.ttf')
fonts = [instantiateVariableFont(TTFont('build/semibold/Kitab-VF.ttf'), {'wght': w}) for w in (400, 600, 700)]
cell, cols = 220, 12
rows = []
for i, n in enumerate(names):
    x0, y0 = (i % cols) * cell, (i // cols) * cell * 3
    for k, f in enumerate(fonts):
        gs = f.getGlyphSet()
        if n not in gs: continue
        p = SVGPathPen(gs); gs[n].draw(p)
        s = cell / 2600
        rows.append(f'<g transform="translate({x0+cell*0.25},{y0+k*cell+cell*0.62}) scale({s},{-s})"><path d="{p.getCommands()}"/></g>')
    rows.append(f'<text font-family="Helvetica" x="{x0+4}" y="{y0+12}" font-size="10" fill="#c00">{n}</text>')
H = ((len(names) + cols - 1) // cols) * cell * 3
open(sys.argv[2], 'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{cols*cell}" height="{H}"><rect width="100%" height="100%" fill="white"/>{"".join(rows)}</svg>')
