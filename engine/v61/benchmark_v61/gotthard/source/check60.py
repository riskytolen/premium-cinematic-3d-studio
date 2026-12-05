"""Reproduce selected native V6 frames; JPEG PSNR only for identical scene, never cross-theme quality."""
from studio60 import Construction60, ROOT, np, Image
import json,math
s=Construction60(); result=[]
for i in [567,694,820]:
 a=s.capture_frame(i);b=np.array(Image.open(ROOT/f'frame_{i:04}.jpg').convert('RGB'));m=float(np.mean((a.astype('float32')-b.astype('float32'))**2));p=100 if m==0 else 10*math.log10(255**2/m);result.append({'frame':i,'psnr_db':p,'pass':p>=30})
a=s.capture_frame(694);s.capture_frame(820);b=s.capture_frame(694);seek=bool(np.array_equal(a,b));r={'samples':result,'seek_exact':seek,'technical_pass':all(x['pass'] for x in result) and seek,'scope':'identical scene reproduction against JPEG, not general visual quality'};(ROOT/'Reproduction_V60.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2));assert r['technical_pass']
