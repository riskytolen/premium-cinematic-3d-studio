import os,sys,time,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image
import dam_physics as p
from dam_base import v, vtk_to_numpy,numpy_to_vtk
D=Path(__file__).resolve().parent
SUN=np.array([-0.56,-0.30,0.77]);SUN/=np.linalg.norm(SUN)
class Scene(p.Scene):
 def __init__(self,size=(1080,1920),ssao=True,shadows=False):
  super().__init__(size)
  self.r.RemoveAllLights()
  for direction,c,i in [(SUN,(1,.89,.73),1.65),((.75,-.1,.55),(.65,.80,1),.36),((.12,.75,.6),(.83,.91,1),.30)]:
   l=v.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*(np.asarray(direction)*80));l.SetFocalPoint(0,0,0);l.SetColor(*c);l.SetIntensity(i);self.r.AddLight(l)
  self.r.SetBackground(.67,.78,.83);self.r.SetBackground2(.23,.43,.62)
  self.r.SetUseSSAO(ssao);self.r.SetSSAORadius(.48);self.r.SetSSAOKernelSize(32);self.r.SetSSAOBias(.025);self.r.SSAOBlurOn();self.r.SetUseShadows(shadows)
  self.wateractors=[]
  for a in self.r.GetActors():
   for poly,*_ in self.waters:
    if a.GetMapper().GetInput() is poly:
     self.wateractors.append(a);pr=a.GetProperty();pr.SetAmbient(1);pr.SetDiffuse(0);pr.SetSpecular(0);pr.LightingOff()
   pr=a.GetProperty()
   if pr.GetTexture('albedoTex') is not None:
    pr.SetRoughness(.76);pr.SetColor(.83,.82,.79)
  # gaussian splats in 3D, not a volumetric scattering solver
  rng=np.random.default_rng(555);self.ms=rng.random((210,6));self.ms[:,0]=np.arange(210)%3
  pd=v.vtkPolyData();self.mp=v.vtkPoints();self.mp.SetData(numpy_to_vtk(np.zeros((210,3),np.float32),deep=True));pd.SetPoints(self.mp)
  self.mscale=numpy_to_vtk(np.zeros(210,np.float32),deep=True);self.mscale.SetName('radius');pd.GetPointData().AddArray(self.mscale)
  self.mopacity=numpy_to_vtk(np.zeros(210,np.float32),deep=True);self.mopacity.SetName('opacity');pd.GetPointData().AddArray(self.mopacity)
  m=v.vtkPointGaussianMapper();m.SetInputData(pd);m.SetScaleArray('radius');m.SetScaleFactor(1);m.SetOpacityArray('opacity');m.SetScalarVisibility(False);m.EmissiveOff();self.mist=v.vtkActor();self.mist.SetMapper(m);self.mist.GetProperty().SetColor(.85,.91,.93);self.mist.GetProperty().SetOpacity(.065);self.r.AddActor(self.mist)
  self.depth=v.vtkWindowToImageFilter();self.depth.SetInput(self.w);self.depth.ReadFrontBufferOff();self.depth.SetInputBufferTypeToZBuffer();self.depth.ShouldRerenderOff()
 def update(self,t):
  super().update(t)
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
 def frame(self,t):
  im=super().frame(t);self.depth.Modified();self.depth.Update();w,h,_=self.depth.GetOutput().GetDimensions();z=vtk_to_numpy(self.depth.GetOutput().GetPointData().GetScalars()).reshape(h,w)[::-1];near,far=self.r.GetActiveCamera().GetClippingRange();dist=near*far/np.maximum(far-z*(far-near),1e-6);fog=(1-np.exp(-np.maximum(dist-12,0)*.0038))*.72;fog[z>=.999999]=0
  # depth-aware atmospheric perspective, subtle neutral filmic finish
  a=im.astype(np.float32)/255;a=a*(1-fog[...,None])+np.array([.69,.79,.83])*fog[...,None];a=np.clip((a-.5)*1.045+.5,0,1);return (a*255+.5).astype(np.uint8)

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
   if i in [0,30,59,60,90,119,120,150,179]:Image.fromarray(im).save(D/f'frame_{i:03}.jpg',quality=94)
  proc.stdin.close();assert proc.wait()==0;tmp.rename(out);print(json.dumps({'start':a,'end':b,'size':s.w.GetSize(),'seconds':time.time()-start,'static_pieces':s.n_static,'ssao':s.r.GetUseSSAO()}),flush=True)
if __name__=='__main__':main()
