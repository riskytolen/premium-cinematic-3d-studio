import os,sys,json,time,subprocess,math
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter,map_coordinates
from PIL import Image
import dam_base as b
from dam_base import v, vtk_to_numpy,numpy_to_vtk
D=Path(__file__).resolve().parent
FPS=30; N=120; DT=1/300; END=6.0; DX=10.2/N

def gate(t):
 def smooth(a):a=np.clip(a,0,1);return a*a*(3-2*a)
 return np.array([.50*smooth((t-2.4)/1.7),1.43*smooth((t-.6)/2.1),.40*smooth((t-3.1)/1.6)])

class Transport:
 def __init__(self):
  self.s=(np.arange(N)+.5)*DX; edges=np.arange(N+1)*DX
  self.vel=np.sqrt(1.6**2+2*9.81*.66*np.maximum(0,b.Scene.chute(0)-b.Scene.chute(-edges)))
  self.tau=np.cumsum(DX/((self.vel[:-1]+self.vel[1:])*.5)); self.tau-=self.tau[0]
  self.times=np.arange(round(END/DT)+1)*DT; h=np.zeros((3,N)); self.history=[h.copy()]; self.out=[np.zeros(3)]; inp=np.zeros(3); out=np.zeros(3); errors=[]
  for t in self.times[:-1]:
   # Reduced kinematic transport: prescribed gravity-driven speed, not momentum/pressure solver.
   qin=.58*gate(t)*self.vel[0]; flux=np.concatenate([qin[:,None],h*self.vel[None,1:]],axis=1)
   h+=DT/DX*(flux[:,:-1]-flux[:,1:]); inp+=DT*qin;out+=DT*flux[:,-1]
   errors.append(np.max(np.abs(inp-out-h.sum(axis=1)*DX)));self.history.append(h.copy());self.out.append(flux[:,-1].copy())
  self.history=np.array(self.history);self.out=np.array(self.out)
  self.stats={'model':'conservative 1D upwind transport, prescribed effective gravity acceleration; not CFD','dx':DX,'dt':DT,'max_CFL':float(self.vel.max()*DT/DX),'velocity_start':float(self.vel[0]),'velocity_end':float(self.vel[-1]),'inflow_per_width':inp.tolist(),'outflow_per_width':out.tolist(),'storage_per_width':(h.sum(axis=1)*DX).tolist(),'max_mass_residual_per_width':float(max(errors)),'minimum_depth':float(self.history.min()),'central_arrival_s_at_q_gt_0.02':float(self.times[np.where(self.out[:,1]>.02)[0][0]])}
 def sample(self,t):
  z=np.clip(t/DT,0,len(self.times)-1); i=min(int(z),len(self.times)-2);u=z-i;return self.history[i]*(1-u)+self.history[i+1]*u,self.out[i]*(1-u)+self.out[i+1]*u

def field(p,x,y,Z,col):
 dy,dx=np.gradient(Z,y[:,0],x[0,:]);nn=np.stack([-dx,-dy,np.ones_like(dx)],-1);nn/=np.linalg.norm(nn,axis=-1,keepdims=True)
 vtk_to_numpy(p.GetPointData().GetNormals())[:]=nn.reshape(-1,3);p.GetPointData().GetNormals().Modified();vtk_to_numpy(p.GetPoints().GetData())[:,2]=Z.ravel();p.GetPoints().GetData().Modified();p.GetPoints().Modified();vtk_to_numpy(p.GetPointData().GetScalars())[:]=col.clip(0,255).reshape(-1,3).astype(np.uint8);p.GetPointData().GetScalars().Modified();p.Modified()

class Scene(b.Scene):
 def __init__(self,size=(1080,1920)):
  super().__init__(True,size);self.physics=Transport();rng=np.random.default_rng(540)
  self.noises=[]
  for sigma in [(4,1.3),(1.3,1.3),(2.5,3.5)]:
   f=gaussian_filter(rng.normal(size=(512,512)),sigma,mode='wrap');self.noises.append((f/f.std()).astype(np.float32))
  self.foam_actor.VisibilityOff();self.splash_seed=rng.random((1500,6));self.splash_seed[:,0]=np.arange(1500)%3
  p=v.vtkPolyData();self.sp=v.vtkPoints();self.sp.SetData(numpy_to_vtk(np.zeros((1500,3),np.float32),deep=True));p.SetPoints(self.sp);sc=numpy_to_vtk(np.ones(1500,np.float32),deep=True);sc.SetName('size');p.GetPointData().SetScalars(sc);self.sp_scale=sc
  s=v.vtkSphereSource();s.SetRadius(1);s.SetThetaResolution(5);s.SetPhiResolution(4);m=v.vtkGlyph3DMapper();m.SetInputData(p);m.SetSourceConnection(s.GetOutputPort());m.SetScaleArray('size');m.SetScaleModeToScaleByMagnitude();m.SetScaleFactor(1);m.ScalingOn();m.ScalarVisibilityOff();a=v.vtkActor();a.SetMapper(m);a.GetProperty().SetColor(.86,.94,.95);a.GetProperty().SetOpacity(.85);a.GetProperty().LightingOff();self.r.AddActor(a);self.sp_actor=a
 def noise(self,x,y,k=0):return map_coordinates(self.noises[k],[y%512,x%512],order=1,mode='grid-wrap',prefilter=False)
 def update(self,t):
  # reuse exact same V5.3 camera and gate movement, then replace water dynamics.
  super().update(t); self.foam_actor.VisibilityOff(); H,Q=self.physics.sample(t);j=0
  for p,x,y,z,kind in self.waters:
   if kind=='chute':
    s=np.clip(-y,0,10.2); dep=np.interp(s,self.physics.s,H[j],left=H[j,0],right=H[j,-1]);tau=np.interp(s,self.physics.s,self.physics.tau);wet=np.clip(dep/.025,0,1);X=x-[-3.9,0,3.9][j]
    # anisotropic stochastic pattern advected in travel time; no repeating sine grid
    u=X*25+70*j+3*np.sin(s*.65+t*.6); vv=(tau-t)*48
    n=self.noise(u,vv,0); n2=self.noise(u*1.8+13,vv*2.4,1); n3=self.noise(u*.48+9,vv*.68,2)
    foam=np.clip((n+.37*n2+.32*n3-.20)/1.65,0,1)**1.4;foam*=.58+.40*np.clip(s/10,0,1)
    Z=self.chute(y)-.12+wet*(.15+dep*.52+(.022*n+.012*n2)*np.clip(dep/.10,0,1));base=np.array([37,108,129])+np.clip(n3[...,None],-2,2)*np.array([8,12,13]);col=base+(np.array([222,238,235])-base)*foam[...,None];self.flow[j].SetVisibility(bool(H[j].max()>.003));j+=1
   else:
    # Irregular directional ripples, with basin turbulence driven by outlet flux.
    if kind=='reservoir':
     n=self.noise(x*8+t*.9,y*8-t*1.4,2);n2=self.noise(x*20-t*2,y*14+t*2,1);Z=z+.027*n+.009*n2;col=np.array([27,91,112])+n[...,None]*np.array([4,8,10])+n2[...,None]*np.array([2,4,4]);
    else:
     n=self.noise(x*9+2*np.sin(y*.7+t),y*9+t*17,2);n2=self.noise(x*20+5*np.sin(y*.9+t),y*24+t*38,1);Z=z+.026*n+.008*n2;col=np.array([31,100,117])+n[...,None]*np.array([5,9,10]);
     for i,X in enumerate([-3.9,0,3.9]):
      strength=np.clip(Q[i]/1.25,0,1);d=np.maximum(0,-y-10);spread=.85+.17*d;band=np.exp(-((x-X-.28*np.sin(d*1.4+t*2))/(spread))**2)*np.exp(-d/4.7)*strength
      a=self.noise((x-X)*19+7*np.sin(d*1.9+t*1.2)+i*50,(d-t*2.7)*23,0); f=np.clip((a+.52*n2+.38)/1.8,0,1)*band
      Z+=band*(.09+.095*n+.03*n2);col+=f[...,None]*np.array([175,145,125])
   field(p,x,y,Z,col)
  # Outlet-triggered ballistic spray; particles travel downstream and land; no spray before arrival.
  seed=self.splash_seed; k=seed[:,0].astype(int); age=(t+seed[:,1]*1.25)%1.25;emit=t-age; qe=np.array([np.interp(emit,self.physics.times,self.physics.out[:,i],left=0) for i in range(3)]).T[np.arange(len(k)),k]; strength=np.clip(qe/1.25,0,1);life=(.24+.42*seed[:,2]);vz=9.81*life/2;alive=(age<life)&(qe>.025)&(seed[:,5]<strength);X=np.array([-3.9,0,3.9])[k]+(seed[:,3]-.5)*2.7+(seed[:,4]-.5)*1.5*age;Y=-10.2-(1.3+3.0*seed[:,4])*age;Z=.27+vz*age-4.905*age**2;Z=np.where(alive,Z,-3);vtk_to_numpy(self.sp.GetData())[:]=np.stack([X,Y,Z],-1);self.sp.GetData().Modified();self.sp.Modified();vtk_to_numpy(self.sp_scale)[:]=np.where(alive,.014+.028*seed[:,2],0);self.sp_scale.Modified()

def main():
 mode=sys.argv[1];size=(540,960) if 'preview' in sys.argv else (1080,1920);s=Scene(size);(D/'physics.json').write_text(json.dumps(s.physics.stats,indent=2));
 if mode=='still':
  for t in map(float,[x for x in sys.argv[2:] if x!='preview']):Image.fromarray(s.frame(t)).save(D/f'advanced_{t:g}_{size[0]}.png')
 elif mode=='test':
  import hashlib
  a=s.frame(3);s.frame(1);c=s.frame(3);print('seek_equal',np.array_equal(a,c));print(json.dumps(s.physics.stats))
 else:
  a,b_=map(int,sys.argv[2:4]);out=D/f'seg_{a:03}.mp4';tmp=out.with_suffix('.tmp.mp4');proc=subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)],stdin=subprocess.PIPE);start=time.time()
  for i in range(a,b_):
   im=s.frame(i/30);assert im.shape==(1920,1080,3);proc.stdin.write(im.tobytes());
   if i in [0,30,59,60,90,119,120,150,179]:Image.fromarray(im).save(D/f'frame_{i:03}.jpg',quality=94)
  proc.stdin.close();assert proc.wait()==0;tmp.rename(out);print(json.dumps({'start':a,'end':b_,'render_size':s.w.GetSize(),'seconds':time.time()-start,'static_pieces':s.n_static}),flush=True)
if __name__=='__main__':main()
