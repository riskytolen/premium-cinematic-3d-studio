"""V5.6: camera path installed before the identical view-dependent V5.5 lighting calculation."""
import os,sys,time,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
import dam_physics as p
from dam_base import v,vtk_to_numpy,numpy_to_vtk
from dam_light import Scene as LightingScene,SUN
from camera_path import apply,pose
D=Path(__file__).resolve().parent
class Scene(LightingScene):
 def update(self,t):
  p.Scene.update(self,t);apply(self,t)
  cam=self.r.GetActiveCamera();eye=np.asarray(cam.GetPosition());H,Q=self.physics.sample(t)
  for mesh,x,y,z,kind in self.waters:
   pts=vtk_to_numpy(mesh.GetPoints().GetData());n=vtk_to_numpy(mesh.GetPointData().GetNormals()).astype(np.float32);rgb=vtk_to_numpy(mesh.GetPointData().GetScalars());base=rgb.astype(np.float32)/255
   V=(eye-pts).astype(np.float32);V/=np.maximum(1e-8,np.linalg.norm(V,axis=1,keepdims=True));ndv=np.clip(np.sum(n*V,axis=1),0,1);ref=2*ndv[:,None]*n-V
   # Schlick Fresnel of water, directional synthetic sky (no scene reflection/refraction)
   F=.0204+.9796*(1-ndv)**5;el=np.clip(ref[:,2],0,1);sky=np.array([.70,.79,.85])*(1-el[:,None])+np.array([.28,.49,.69])*el[:,None]
   clouds=np.clip(self.noise((ref[:,0]*90+180),(ref[:,1]*90+180),2)*.13+.18,0,.45)*np.clip(ref[:,2]+.3,0,1);sky=sky*(1-clouds[:,None])+np.array([.91,.92,.90])*clouds[:,None]
   foam=np.clip((base[:,0]-.14)*1.65,0,1);water=base*np.array([.72,.94,.93]);water=water*(1-foam[:,None])+base*foam[:,None];F*=1-.82*foam
   spec=np.maximum(0,ref@SUN.astype(np.float32))**(70 if kind!='chute' else 34);spec*=.55*(1-foam)
   col=water*(1-F[:,None])+sky*F[:,None]+spec[:,None]*np.array([1,.89,.67]);rgb[:]=np.clip(col*255,0,255).astype(np.uint8);mesh.GetPointData().GetScalars().Modified();mesh.Modified()
  seed=self.ms;k=seed[:,0].astype(int);age=(t+seed[:,1]*1.7)%1.7;emit=t-age; q=np.array([np.interp(emit,self.physics.times,self.physics.out[:,i],left=0) for i in range(3)]).T[np.arange(len(k)),k];strength=np.clip(q/1.25,0,1);X=np.array([-3.9,0,3.9])[k]+(seed[:,2]-.5)*(1.4+age);Y=-10.35-age*(.9+seed[:,3]*1.3);Z=.4+age*(.35+seed[:,4]*.9);opacity=strength*np.sin(np.pi*np.clip(age/1.7,0,1))*.27
  vtk_to_numpy(self.mp.GetData())[:]=np.stack([X,Y,Z],-1);self.mp.GetData().Modified();self.mp.Modified();vtk_to_numpy(self.mscale)[:]=.10+age*.18;self.mscale.Modified();vtk_to_numpy(self.mopacity)[:]=opacity;self.mopacity.Modified();self.mist.SetVisibility(bool(np.max(strength)>.01))
def main():
 mode=sys.argv[1];size=(540,960) if 'preview' in sys.argv else (1080,1920);s=Scene(size,ssao='noao' not in sys.argv,shadows='shadow' in sys.argv)
 if mode=='still':
  for t in [float(x) for x in sys.argv[2:] if x not in ['preview','noao','shadow']]:Image.fromarray(s.frame(t)).save(D/f'test_{t:g}_{size[0]}'+Path('')) if False else Image.fromarray(s.frame(t)).save(D/f'test_{t:g}_{size[0]}_{"shadow" if "shadow" in sys.argv else "noao" if "noao" in sys.argv else "ao"}.png')
 elif mode=='test':
  a=s.frame(3);s.frame(1);c=s.frame(3);print('seek',np.array_equal(a,c),'pieces',s.n_static,'physics',json.dumps(s.physics.stats));print('water actors',len(s.wateractors))
 else:
  a,b=map(int,sys.argv[2:4]);out=D/f'seg_{a:03}.mp4';tmp=out.with_suffix('.tmp.mp4');proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)],stdin=subprocess.PIPE);start=time.time()
  for i in range(a,b):
   im=s.frame(i/30);assert im.shape==(1920,1080,3);proc.stdin.write(im.tobytes())
   if i in [0,30,59,60,75,90,103,119,120,150,179]:Image.fromarray(im).save(D/f'frame_{i:03}.jpg',quality=94)
  proc.stdin.close();assert proc.wait()==0;tmp.rename(out);print(json.dumps({'start':a,'end':b,'size':s.w.GetSize(),'seconds':time.time()-start,'static_pieces':s.n_static,'ssao':s.r.GetUseSSAO()}),flush=True)
if __name__=='__main__':main()
