import json, sys, numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from scipy.spatial import cKDTree
class S(BasePen):
    def __init__(s,gs): super().__init__(gs); s.p=[]
    def _moveTo(s,p): s.c=p; s.start=p
    def _closePath(s): s._lineTo(s.start)
    def _lineTo(s,p):
        a=np.array(s.c); b=np.array(p); s.p+=list(a+(b-a)*np.linspace(0,1,300)[:,None]); s.c=p
    def _qCurveToOne(s,c,p):
        a,c1,b=map(np.array,(s.c,c,p)); t=np.linspace(0,1,300)[:,None]; s.p+=list((1-t)**2*a+2*(1-t)*t*c1+t*t*b); s.c=p
def samp(f,n):
    gs=f.getGlyphSet(); pen=S(gs); gs[n].draw(pen); return np.array(pen.p)
def haus(a,b): return max(cKDTree(b).query(a)[0].max(), cKDTree(a).query(b)[0].max())
if __name__=='__main__':
    res=json.load(open('build/semibold/fix.json'))
    for tag,orig,new in [('R','Kitab-Regular.ttf','build/semibold/R.ttf'),('B','Kitab-Bold.ttf','build/semibold/B.ttf')]:
        o,nn=TTFont(orig),TTFont(new)
        w=sorted(((round(haus(samp(o,n),samp(nn,n)),2),n) for n,v in res.items() if v['status']=='fixed'),reverse=True)
        print(tag,'Hausdorff worst',w[:6],'median',w[len(w)//2][0])
