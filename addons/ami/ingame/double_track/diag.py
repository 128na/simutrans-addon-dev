"""斜め（画面で縦）の直線を走る車両の、左右の端の中点の x を行ごとに測る。中心線の画面の x = 224。"""
# ruff: noqa: F821  opening・label は下の exec で measure.py から取り込む
import json, numpy as np
from PIL import Image
exec(open('work/1103/measure.py',encoding='utf-8').read().replace('\nmain()\n','\n'))
res={}
for d in ('work/1103','work/1103/meet'):
    for line in open(d+'/log.jsonl',encoding='utf-8'):
        r=json.loads(line)
        if r['spot']!='diag': continue
        a=np.array(Image.open(d+'/shots/'+r['file']).convert('RGB')).astype(int)
        b=np.array(Image.open(f"work/1103/bg/o{r['o']:02d}_diag.png").convert('RGB')).astype(int)
        diff=np.abs(a-b).sum(axis=2)>24; diff[:178]=False; diff[540:]=False
        diff=opening(diff)
        for c in label(diff):
            ys,xs=c[:,0],c[:,1]
            if len(ys)<300 or abs(xs.mean()-224)>40: continue
            mids,ws=[],[]
            for y in np.unique(ys):
                x=xs[ys==y]; w=x.max()-x.min()+1
                if 8<=w<=18: mids.append((x.max()+x.min())/2); ws.append(w)
            if len(mids)>20: res.setdefault(r['o'],[]).append((float(np.median(mids))-224, float(np.median(ws)), r['file']))
for o,v in sorted(res.items()):
    s=np.array([x[0] for x in v])
    print(f"o={o}: 件数 {len(s)}  中心線からの横ずれ 左 {sorted(set(np.round(s[s<0],1).tolist()))}  右 {sorted(set(np.round(s[s>0],1).tolist()))}  車体の幅 {sorted(set(x[1] for x in v))}")
