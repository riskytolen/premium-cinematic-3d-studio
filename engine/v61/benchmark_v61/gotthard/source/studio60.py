"""V6.0 integration: speech-timed camera and contact VFX; actual native VTK frames.
Source timeline is not a video retime. Retained shots are explicitly documented.
"""
from tunnel import Scene, np, v, tube, transform, cube, rockmesh, numpy_to_vtk, vtk_to_numpy, Image, GOLD, STEEL, DARK
from director59 import Director
from pathlib import Path
import json, hashlib, subprocess, time, argparse, math
ROOT=Path(__file__).resolve().parents[1]
FPS=30; W,H=1080,1920
class Timeline:
 def __init__(self, root=ROOT):
  self.shots=json.loads((root/'Shot_Timeline.json').read_text());self.voice=json.loads((root/'Voice_Timeline.json').read_text());self.rate=float(self.voice['tempo']);self.phrases=self.voice['phrases'];self.n=round(self.voice['target_duration']*FPS)
  assert self.shots[0]['start_frame']==0 and self.shots[-1]['end_frame']==self.n
  assert all(a['end_frame']==b['start_frame'] for a,b in zip(self.shots,self.shots[1:]));assert all(a['start_frame']<a['end_frame'] for a in self.shots)
  assert all(0<=a<b<=self.voice['original_duration']+.01 for a,b,_ in self.phrases)
  assert all(a[1]<=b[0] for a,b in zip(self.phrases,self.phrases[1:]))
 def cue(self,text):
  m=[a/self.rate for a,b,s in self.phrases if text.casefold() in s.casefold()];assert len(m)==1,(text,m);return m[0]
 def source_time(self,i):
  sh=next(s for s in self.shots if s['start_frame']<=i<s['end_frame']);u=(i-sh['start_frame'])/(sh['end_frame']-sh['start_frame']);return sh['source_timeline_start']+(sh['source_timeline_end']-sh['source_timeline_start'])*u
 def report(self):return {'frames':self.n,'duration':self.n/FPS,'phrases':len(self.phrases),'shots':len(self.shots),'tempo':self.rate,'contiguous':True,'cue_source':'existing ElevenLabs phrase timings, not new speech generation'}
class Construction60(Scene):
 def __init__(self,size=(W,H),vfx=True):
  self.timeline=Timeline();self.vfx=vfx;super().__init__('construction',size)
  t=self.timeline;c=t.cue
  # Continuous trajectory from rotating head to disc/rock contact to hydraulic grippers.
  self.keys=[(16.8,(16,-19,4.0),(1,0,.2),42),
   (c('Kepala pemotong'),(16,-20,4.5),(1,0,.1),41),
   (c('menekan cakram'),(14,-15,2.7),(1.6,.0,.1),40),
   (c('ke permukaan'),(13,-12,2.4),(2.2,.8,.25),38),
   (c('Tekanan tinggi'),(12.8,-11,2.0),(2.6,.8,.15),37),
   (c('menjadi kepingan'),(12,-10.8,1.2),(3.2,1.35,-.3),37),
   (c('bukan melelehkannya'),(12,-13,2.1),(2.9,.3,-.15),40),
   (c('Sepatu gripper'),(10,-18,4.0),(-1.8,0,-.2),42),
   (c('Silinder hidrolik'),(3.5,-17,5.0),(-3.2,0,-.15),40),
   (29.9333333333,(-2,-16,5),(-3.5,0,-.3),39)]
  self.director=Director(self.keys)
  self.make_vfx()
 def tbm(self):
  super().tbm()
  # Additional cutter-holder fasteners and machined rims: attached to rotating head.
  for k in range(9):
   a=2*np.pi*k/9
   for rr in [1.45,2.12,2.86,3.56,4.12,4.53]:
    ang=a+.22+rr*.024; radial=np.array([0,np.cos(ang),np.sin(ang)]);tan=np.array([0,-np.sin(ang),np.cos(ang)]);p=np.array([.26,rr*np.cos(ang),rr*np.sin(ang)])
    for s in [-1,1]:
     q=p+s*.23*tan
     self.rd(q-.035*tan,q+.035*tan,.133,(.61,.65,.67),.86,.26,'head',res=24)
     b=p+s*.31*radial-.055*np.array([1,0,0]);self.rd(b,b+.08*np.array([1,0,0]),.065,(.48,.51,.52),.74,.36,'head',res=6)
 def make_vfx(self):
  rng=np.random.default_rng(6031);self.pseed=rng.random((300,7));self.dseed=rng.random((360,7))
  def make(n,soft):
   p=v.vtkPolyData();xyz=np.zeros((n,3),np.float32);pt=v.vtkPoints();pt.SetData(numpy_to_vtk(xyz,deep=False));p.SetPoints(pt);s=np.zeros(n,np.float32);sa=numpy_to_vtk(s,deep=False);sa.SetName('size');p.GetPointData().AddArray(sa)
   if soft:
    m=v.vtkPointGaussianMapper();m.SetScaleArray('size');m.SetScaleFactor(1);m.SetBoundScale(3);m.EmissiveOff()
   else:
    m=v.vtkGlyph3DMapper();m.SetSourceData(rockmesh((0,0,0),1,73));m.SetScaleArray('size');m.SetScaleModeToScaleByMagnitude()
   m.SetInputData(p);m.ScalarVisibilityOff();a=v.vtkActor();a.SetMapper(m);a.GetProperty().SetColor(*((.65,.56,.43) if soft else (.44,.37,.30)));a.GetProperty().SetOpacity(.12 if soft else 1)
   if not soft:a.GetProperty().SetInterpolationToPBR();a.GetProperty().SetRoughness(.92)
   self.r.AddActor(a);return p,xyz,s,a
  self.fragment=make(len(self.pseed),False);self.dust=make(len(self.dseed),True)
 def particles(self,ts,gt):
  x=-1+5.1*(lambda u:u*u*(3-2*u))(np.clip((ts-10)/28,0,1))
  # Spawn at the exposed rock/cutter contact band, not over the entire face. Ballistic fragments and dissipating dust.
  amount=np.clip((gt-self.timeline.cue('ke permukaan'))/.4,0,1)*np.clip((self.timeline.cue('Sepatu gripper')-gt)/.5,0,1)
  for seed,obj,soft in [(self.pseed,self.fragment,False),(self.dseed,self.dust,True)]:
   p,xyz,s,a=obj; age=(gt*(1.15 if soft else 2.0)+seed[:,0])%1; theta=-.65+1.7*seed[:,1];rad=2.1+2.0*seed[:,2];y=rad*np.cos(theta);z=rad*np.sin(theta)
   dt=age*(1.0 if soft else .50);xyz[:,0]=x+.39+dt*(.15+.55*seed[:,3]);xyz[:,1]=y-dt*(.5+.9*seed[:,4]);xyz[:,2]=np.maximum(-4.1,z+dt*(.25+1.0*seed[:,5])-3.7*dt*dt)
   if soft:s[:]=(.045+.11*age)*np.sin(np.pi*age)*amount
   else:s[:]=(.018+.065*seed[:,6])*np.sin(np.pi*age)**.45*amount
   p.GetPoints().GetData().Modified();p.GetPointData().GetArray('size').Modified();p.Modified();a.SetVisibility(bool(self.vfx and amount>.001))
 def state(self,i):
  gt=i/FPS;ts=self.timeline.source_time(i);super().update(ts);self.director.apply(self.r,gt);self.particles(ts,gt);return ts
 def capture_frame(self,i):
  ts=self.state(i);self.w.Render();self.capture.Modified();self.capture.Update();im=self.capture.GetOutput();w,h,_=im.GetDimensions();assert (w,h)==self.w.GetSize();return vtk_to_numpy(im.GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy()
def probe(path):
 q=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,nb_frames,codec_name','-of','json',str(path)]))['streams'][0];return q
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def render(start,end):
 out=ROOT/'segments'/f'v60_{start:04}.mp4';tmp=out.with_suffix('.tmp.mp4');log=out.with_suffix('.json');s=Construction60();t0=time.perf_counter();proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)],stdin=subprocess.PIPE);hashes=[]
 for i in range(start,end):
  im=s.capture_frame(i);assert im.shape==(H,W,3);proc.stdin.write(im.tobytes());hashes.append(hashlib.sha256(im).hexdigest())
  if i in [504,550,567,600,630,631,694,756,757,820,897]:Image.fromarray(im).save(ROOT/f'frame_{i:04}.jpg',quality=95)
 proc.stdin.close();assert proc.wait()==0;q=probe(tmp);assert int(q['nb_frames'])==end-start and (q['width'],q['height'])==(W,H);tmp.rename(out);log.write_text(json.dumps({'start':start,'end':end,'native':[W,H],'sha256':digest(out),'raw_hashes':hashes,'elapsed':time.perf_counter()-t0,'source_sha':digest(__file__)},indent=2));print(start,end,round(time.perf_counter()-t0,2),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--preview',action='store_true');p.add_argument('--start',type=int);p.add_argument('--end',type=int);a=p.parse_args()
 if a.preview:
  s=Construction60((540,960));
  for i in [504,550,600,630,694,756,820,897]:Image.fromarray(s.capture_frame(i)).save(ROOT/f'preview_{i:04}.jpg',quality=93)
 else:render(a.start,a.end)
