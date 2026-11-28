import uharfbuzz as hb, json, sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.boundsPen import BoundsPen
import io
def mk(path, w=None):
    if w is None: data=open(path,'rb').read(); tt=TTFont(path)
    else:
        tt=instantiateVariableFont(TTFont(path),{'wght':w}); b=io.BytesIO(); tt.save(b); data=b.getvalue(); tt=TTFont(io.BytesIO(data))
    return hb.Font(hb.Face(hb.Blob(data))), tt
def gap(font, tt, text):
    buf=hb.Buffer(); buf.add_str(text); buf.guess_segment_properties(); hb.shape(font,buf)
    gs=tt.getGlyphSet(); order=tt.getGlyphOrder(); x=0; boxes=[]
    for info,pos in zip(buf.glyph_infos,buf.glyph_positions):
        n=order[info.codepoint]; bp=BoundsPen(gs); gs[n].draw(bp); b=bp.bounds
        if b: boxes.append((n,info.cluster,x+pos.x_offset+b[0],x+pos.x_offset+b[2]))
        x+=pos.x_advance
    # visual order LTR: glyph with cluster 0 (first letter) is rightmost. gap = left edge of first letter - right edge of second
    first=[b for b in boxes if b[1]==0][0]; second=[b for b in boxes if b[1]==1][0]
    return round(first[2]-second[3])
pairs=sys.argv[1].split(',')
fonts=[('Regular',mk('Kitab-Regular.ttf')),('500',mk('build/semibold/Kitab-VF.ttf',500)),('600',mk('build/semibold/Kitab-VF.ttf',600)),('700 (VF)',mk('build/semibold/Kitab-VF.ttf',700)),('Bold',mk('Kitab-Bold.ttf'))]
res={p:{name:gap(f,t,p) for name,(f,t) in fonts} for p in pairs}
print(json.dumps(res,ensure_ascii=False))
