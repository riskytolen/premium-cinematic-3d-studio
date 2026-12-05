from studio60 import Construction60,ROOT,np,Image,v, W,H
from highlight61 import HighlightDirector,Cue
import argparse,json,hashlib,time,subprocess
# Actual ElevenLabs word alignment in original 64.809796-second audio, divided by original tempo.
WORDS=[('head',18.216,19.69,'kepala pemotong'),('disc',20.224,20.979,'cakram baja'),('face',21.188,22.628,'permukaan batuan keras'),('gripper',27.376,29.663,'sepatu gripper'),('thrust',29.779,31.161,'silinder hidrolik')]
class Demo(Construction60):
 def rd(self,a,b,r,col,metal=.4,rough=.45,g='static',res=16):
  # Split existing batches only, never replace meshes. Exact source calls identify subcomponents.
  if g=='head' and abs(r-.225)<1e-6:g='disc'
  if g=='body' and any(abs(r-q)<1e-6 for q in [.34,.20]) and a[0]>=-6 and b[0]<=-1.5:g='thrust'
  super().rd(a,b,r,col,metal,rough,g,res)
 def state(self,i,enabled=True):
  ts=super().state(i)
  # Each child batch inherits transform/visibility from original parent after its state update.
  for child,parent in [('disc','head'),('thrust','body')]:
   p=self.anim[parent][0]
   for a in self.anim[child]:a.SetPosition(p.GetPosition());a.SetOrientation(p.GetOrientation());a.SetVisibility(p.GetVisibility())
  self.active=self.highlight.state(i/30,enabled)
  return ts
 def __init__(self,size=(W,H)):
  super().__init__(size);registry={k:self.anim[k] for k in ['head','disc','face','gripper','thrust']};registry['head']=registry['head']+registry['disc']
  rate=self.timeline.rate;self.highlight=HighlightDirector(registry,[Cue(k,a/rate,b/rate,l) for k,a,b,l in WORDS]);self.enabled=True
 def capture_demo(self,i,enabled=True):
  self.state(i,enabled);self.w.Render();self.capture.Modified();self.capture.Update();im=self.capture.GetOutput();w,h,_=im.GetDimensions();assert (w,h)==self.w.GetSize();from studio60 import vtk_to_numpy;return vtk_to_numpy(im.GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--start',type=int);p.add_argument('--end',type=int);p.add_argument('--test',action='store_true');a=p.parse_args();s=Demo();outdir=ROOT.parent;outdir.mkdir(exist_ok=True)
 if a.test:
  results=[]
  for i in [525,576,617,775,842]:
   off=s.capture_demo(i,False);on=s.capture_demo(i,True);Image.fromarray(off).save(outdir/f'off_{i}.jpg',quality=95);Image.fromarray(on).save(outdir/f'on_{i}.jpg',quality=95);delta=np.max(abs(off.astype('int16')-on.astype('int16')),axis=2);results.append({'frame':i,'active':s.active,'changed_pixels':int((delta>8).sum()),'native':[W,H]});print(results[-1],flush=True)
  on=s.capture_demo(576);s.capture_demo(842);assert np.array_equal(on,s.capture_demo(576));off=s.capture_demo(576,False);s.capture_demo(842);assert np.array_equal(off,s.capture_demo(576,False));(outdir/'tests.json').write_text(json.dumps({'ab':results,'seek_exact':True,'restore_exact':True,'pieces':s.n_input,'registry':{k:len(a) for k,a in s.highlight.registry.items()}},indent=2))
 else:
  out=outdir/f'seg_{a.start}.mp4';t0=time.perf_counter();proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p',str(out)],stdin=subprocess.PIPE);hashes=[]
  for i in range(a.start,a.end):
   im=s.capture_demo(i);assert im.shape==(H,W,3);proc.stdin.write(im.tobytes());hashes.append(hashlib.sha256(im).hexdigest())
  proc.stdin.close();assert proc.wait()==0;(outdir/f'seg_{a.start}.json').write_text(json.dumps({'start':a.start,'end':a.end,'native':[W,H],'raw_hashes':hashes,'elapsed':time.perf_counter()-t0}));print(a.start,a.end,round(time.perf_counter()-t0,2),flush=True)
