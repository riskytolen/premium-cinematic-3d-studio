import sys,json,os
from pathlib import Path
import numpy as np,cv2
from PIL import Image,ImageDraw,ImageFont
HERE=Path(__file__).resolve().parent
BASE=Path(os.environ.get('V61_SOURCE',str(HERE.parent/'base61'/'benchmark_v61'))).resolve()
sys.path.insert(0,str(BASE/'gotthard'/'source'))
from demo61 import Demo
from highlight62 import visible_masks,palette_rank,composite,lab,PALETTE
SAMPLES=[(525,'head'),(576,'disc'),(617,'face'),(775,'gripper'),(842,'thrust')]

def measure(a,b,m):
    # CIE76, a diagnostic threshold chosen for this pilot, not a universal standard.
    a,b=lab(a[m]),lab(b[m]);d=np.linalg.norm(a-b,axis=1)
    return {'median_deltaE76':float(np.median(d)),'p20_deltaE76':float(np.percentile(d,20)),'pct_deltaE76_ge20':float(np.mean(d>=20)*100)}

def setup():
    s=Demo();colors={};ranks={}
    for i,k in SAMPLES:
        a=s.capture_demo(i,False);m=visible_masks(s.r,{k:s.highlight.registry[k]})[k];ranks[k]=palette_rank(a,m);colors[k]=ranks[k][0][0]
    return s,colors,ranks

def frame(s,i,colors,enabled=True):
    a=s.capture_demo(i,False);active={c.target:c.weight(i/30) for c in s.highlight.cues if c.weight(i/30)>0} if enabled else {};m=visible_masks(s.r,{k:s.highlight.registry[k] for k in active}) if active else {};b,stats=composite(a,m,active,colors);return a,b,m,stats

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--sample',type=int,choices=[i for i,k in SAMPLES]);p.add_argument('--seek',action='store_true');args=p.parse_args()
    s=Demo();colors=json.loads((HERE/'Palette_V62.json').read_text())
    if args.seek:
        a,b,_,_=frame(s,576,colors);frame(s,842,colors);_,c,_,_=frame(s,576,colors);x,y,_,_=frame(s,576,colors,False)
        r={'seek_exact':bool(np.array_equal(b,c)),'off_exact':bool(np.array_equal(x,y)),'baseline_exact_after_seek':bool(np.array_equal(a,x))};print(r);assert all(r.values());(HERE/'Seek_V62.json').write_text(json.dumps(r,indent=2))
    else:
        for i,k in SAMPLES:
            if args.sample is not None and i!=args.sample:continue
            old=s.capture_demo(i,True);a,b,m,stats=frame(s,i,colors);assert a.shape==(1920,1080,3);assert np.array_equal(a,s.capture_demo(i,False))
            ranks=palette_rank(a,m[k]);assert ranks[0][0]==colors[k]
            rec={'frame':i,'target':k,'palette':colors[k],'palette_rank':ranks,'visible_pixels':int(m[k].sum()),'v61':measure(a,old,m[k]),'v62':measure(a,b,m[k]),'baseline_restore_exact':True}
            print(json.dumps(rec),flush=True);(HERE/f'reproduced_{i}.json').write_text(json.dumps(rec,indent=2))
            for label,img in [('off',a),('v61',old),('v62',b)]:Image.fromarray(img).save(HERE/f'{label}_{i}.jpg',quality=95)
