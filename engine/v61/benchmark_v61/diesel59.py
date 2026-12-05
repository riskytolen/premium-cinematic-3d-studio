from diesel58 import Engine,ring,cyl,cube,group,np,Image,Path,subprocess,hashlib,json,time,argparse
from director59 import Director,smooth
D=Path(__file__).resolve().parent
FPS=30; W,H=1080,1920; DURATION=12
# Local phase cues derived from parent 6-second illustrative 720-degree cycle.
KEYS=[(0,(-3.9,-13.2,6.2),(0,0,2.3),37),(1.2,(-2.5,-12.3,5.8),(0,0,2.42),37),(2.2,(-2.5,-8.2,4.8),(-.22,0,3.13),37),(3.0,(-1.3,-8.5,4.2),(0,0,2.73),37),(4.2,(1.6,-8.7,4.4),(0,0,2.75),36),(5.55,(1.0,-5.8,4.35),(0,-.02,3.54),34),(6.35,(-.65,-5.1,4.10),(0,-.03,3.42),34),(7.25,(-1.2,-7.6,3.8),(0,0,2.6),36),(8.4,(-2.4,-7.6,2.15),(0,0,1.22),36),(9.35,(-1.4,-10.1,3.9),(.25,0,2.65),37),(10.35,(1.9,-8.2,4.8),(.28,0,3.12),37),(12,(3.2,-12.7,5.3),(0,0,2.4),37)]
class Scene(Engine):
 def __init__(self,size=(W,H),vfx=True):
  super().__init__(size,vfx);self.director=Director(KEYS);r=self.r;B=(.115,.25,.30);A=(.36,.42,.47);C=(.80,.83,.84)
  # Removable visualization shell only; parent mechanical model is unchanged.
  a=[ring(r,(0,0,2.64),1.04,.87,1.72,B,metal=.30,rough=.48,start=np.pi+.018,end=2*np.pi-.018),ring(r,(0,0,2.64),.775,.67,1.72,C,metal=.82,rough=.24,start=np.pi+.018,end=2*np.pi-.018)]
  for z in np.linspace(1.87,3.43,10):a.append(ring(r,(0,0,z),1.12,.93,.075,B,metal=.35,rough=.43,start=np.pi+.018,end=2*np.pi-.018))
  for x in [-.72,.72]:
   for z in [1.96,2.55,3.24]:a.append(cyl(r,(x,-.78,z),.063,.075,C,'y',.85,.28,6))
  self.shell=group(r,a)
  a=[cyl(r,(0,-.69,.88),1.00,.12,B,'y',.45,.43),ring(r,(0,-.77,.88),.67,.28,.055,A,'y',.7,.35),cyl(r,(0,-.80,.88),.27,.085,A,'y',.7,.35)]
  for j in range(8):
   ang=j*np.pi/4;a.append(cyl(r,(.86*np.cos(ang),-.79,.88+.86*np.sin(ang)),.073,.07,C,'y',.8,.3,6))
  self.cover=group(r,a)
 def state(self,t,cam_t=None,reveal_t=None):
  # Parent animation uses its original six-second cycle. No phase resets.
  st=super().state(t/2,0);ct=t if cam_t is None else cam_t;rt=t if reveal_t is None else reveal_t
  a=float(smooth(.18,1.65,rt));b=float(smooth(.40,1.85,rt));self.shell.SetPosition(4.8*a,-.30*a,.13*a);self.cover.SetPosition(-4.8*b,-.35*b,-.10*b)
  # Actors exit frame, not dissolving through the engine. Hide only after full separation.
  self.shell.SetVisibility(rt<1.86);self.cover.SetVisibility(rt<1.86);self.director.apply(self.r,ct)
  p,f,ang=self.director.pose(ct);p=p.copy();f=f.copy()
  # Small camera compensation tracks the piston during compression; based on camera timeline, independent of isolation state.
  track=float(smooth(3.0,3.5,ct)*(1-smooth(4.7,5.3,ct)));u=ct/3;cx=.62*np.sin(u*np.pi);pz=.85+.62*np.cos(u*np.pi)+np.sqrt(1.65**2-cx**2);dz=.24*track*(pz-2.5);p[2]+=dz;f[2]+=dz;c=self.r.GetActiveCamera();c.SetPosition(*p);c.SetFocalPoint(*f);self.r.ResetCameraClippingRange();return {**st,'time':t,'camera':p.tolist(),'target':f.tolist(),'fov':float(ang),'shell':a,'cover':b}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--preview',action='store_true');p.add_argument('--start',type=int,default=0);p.add_argument('--count',type=int,default=30);a=p.parse_args();e=Scene((540,960) if a.preview else (W,H))
 if a.preview:
  for t in [0,.7,1.5,2.5,4.2,5.7,6.35,7.3,8.4,10.35,11.8]:e.state(t);Image.fromarray(e.capture()).save(D/f'preview_{t:.2f}.jpg',quality=93)
 else:
  out=D/f'seg_{a.start:03d}.mp4';proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE);t0=time.perf_counter();data=[]
  for i in range(a.start,a.start+a.count):
   d=e.state(i/FPS);im=e.capture();assert im.shape==(H,W,3);proc.stdin.write(im.tobytes());data.append({'frame':i,**d,'sha256':hashlib.sha256(im).hexdigest()})
   if i in [0,21,45,75,126,171,190,219,252,310,359]:Image.fromarray(im).save(D/f'frame_{i:03d}.jpg',quality=95)
  proc.stdin.close();assert proc.wait()==0;(D/f'seg_{a.start:03d}.json').write_text(json.dumps({'native':[W,H],'frames':data,'elapsed':time.perf_counter()-t0},indent=2));print(out,round(time.perf_counter()-t0,2),flush=True)
