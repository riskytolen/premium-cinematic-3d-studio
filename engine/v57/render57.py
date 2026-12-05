import os,sys,json,time,subprocess,hashlib,argparse
from pathlib import Path
os.environ.setdefault('VTK_DEFAULT_OPENGL_WINDOW','vtkEGLRenderWindow');os.environ.setdefault('LP_NUM_THREADS','4');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np
from PIL import Image
from profiles57 import PROFILES
from camera57 import CameraPath
D=Path(__file__).resolve().parent;W,H=1080,1920
p=argparse.ArgumentParser();p.add_argument('theme',choices=['mechanical','anatomy','architecture','product']);p.add_argument('--start',type=int,default=0);p.add_argument('--count',type=int,default=30);p.add_argument('--diagnostics-only',action='store_true');p.add_argument('--reproduce',action='store_true');a=p.parse_args();theme=a.theme
assert 0<=a.start<a.start+a.count<=60
path=CameraPath(PROFILES[theme]['camera'],2)
if theme in ['mechanical','architecture']:
 sys.path.insert(0,str(D/'scenes/V48'));import camera48 as c,geometry42 as g,base as b
 if theme=='mechanical':c.setup(W,H);state=lambda i:c.state(i+72);capture=b.capture
 else:b.win.SetSize(W,H);g.arch_setup();state=lambda i:g.arch_state(i/30);capture=b.capture
 r,win=b.ren,b.win
elif theme=='anatomy':
 f=D/'scenes/V43/heart43.py';sys.argv=[str(f),'--width',str(W),'--height',str(H),'--shot','outer'];ns={'__file__':str(f),'__name__':'v57_adapter'};exec(compile(f.read_text().split('\nif not A.count:')[0],str(f),'exec'),ns)
 r,win=ns['ren'],ns['win'];state=lambda i:ns['state'](i/30)
 def capture():
  win.Render();w=ns['w'];w.Modified();w.Update();return ns['vtk_to_numpy'](w.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy()
else:
 sys.path.insert(0,str(D/'scenes'));from new49 import setup;state,capture,r,win=setup('product',W,H,expose=True)
def frame(i,mode='full'):
 state(0 if mode=='camera_only' else i);path.apply(r,0 if mode=='object_only' else i/30);im=capture();assert tuple(win.GetSize())==(W,H) and im.shape==(H,W,3) and im.dtype==np.uint8;return im
if a.reproduce:
 rows=[]
 for i in (0,30,59):
  img=frame(i);ref=np.asarray(Image.open(D/'results'/f'{theme}_frame_{i:03d}.jpg').convert('RGB'));mse=np.mean((img.astype(np.float32)-ref.astype(np.float32))**2);psnr=float(10*np.log10(255**2/max(float(mse),1e-12)));rows.append({'frame':i,'psnr_db':psnr})
 x=frame(0);frame(15);y=frame(0);ok=bool(np.array_equal(x,y)) and all(row['psnr_db']>=30 for row in rows);print(json.dumps({'theme':theme,'samples':rows,'seek_exact':bool(np.array_equal(x,y)),'pass':ok}),flush=True);sys.exit(0 if ok else 1)
out=D/'results'/f'{theme}_{a.start:03d}.mp4';tmp=out.with_suffix('.tmp.mp4');beg=time.monotonic();x=frame(a.start);frame(min(59,a.start+10));y=frame(a.start);seek=bool(np.array_equal(x,y));print('seek',theme,seek,flush=True)
if a.start==0:
 diag={}
 for mode in ['camera_only','object_only']:
  j=5 if theme=='anatomy' and mode=='object_only' else 25;x=frame(0,mode);y=frame(j,mode);diag[mode]={'frames':[0,j],'mean_abs_rgb_delta':float(np.abs(x.astype(np.int16)-y.astype(np.int16)).mean()),'changed':not np.array_equal(x,y)}
  for j,img in [(0,x),(j,y)]:Image.fromarray(img).save(D/'results'/f'{theme}_{mode}_{j}.jpg',quality=94)
 (D/'results'/f'{theme}_diagnostic.json').write_text(json.dumps(diag,indent=2))
if a.diagnostics_only:sys.exit(0)
proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)],stdin=subprocess.PIPE)
try:
 for i in range(a.start,a.start+a.count):
  im=frame(i);proc.stdin.write(im.tobytes())
  if i in (0,15,29,30,45,59):Image.fromarray(im).save(D/'results'/f'{theme}_frame_{i:03d}.jpg',quality=94)
 proc.stdin.close();assert proc.wait()==0
except BaseException:
 proc.kill();proc.wait();raise
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(tmp),'-f','null','-'],check=True);tmp.rename(out)
report={'theme':theme,'start':a.start,'count':a.count,'native':[W,H],'seek_exact':seek,'seconds_including_diagnostics_decode':time.monotonic()-beg,'backend':win.GetClassName(),'ssao':bool(r.GetUseSSAO()),'ibl':bool(r.GetUseImageBasedLighting()),'sha256':hashlib.sha256(out.read_bytes()).hexdigest()};out.with_suffix('.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
