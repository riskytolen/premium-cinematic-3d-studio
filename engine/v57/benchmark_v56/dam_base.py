import os, sys, math, time, subprocess, json
os.environ.setdefault('VTK_DEFAULT_OPENGL_WINDOW','vtkEGLRenderWindow')
os.environ.setdefault('LP_NUM_THREADS','4')
import vtk as v
import numpy as np
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from PIL import Image
from scipy.ndimage import gaussian_filter
from pathlib import Path
D=Path(__file__).resolve().parent
rng=np.random.default_rng(53)

def poly(points,faces,colors=None,uv=None):
 p=v.vtkPolyData(); pts=v.vtkPoints(); pts.SetData(numpy_to_vtk(np.ascontiguousarray(points,dtype=np.float32),deep=True)); p.SetPoints(pts)
 f=np.asarray(faces,dtype=np.int64); c=v.vtkCellArray(); c.SetData(numpy_to_vtkIdTypeArray(np.arange(0,(len(f)+1)*f.shape[1],f.shape[1],dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(f.ravel(),deep=True)); p.SetPolys(c)
 if colors is not None:p.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(colors,dtype=np.uint8),deep=True))
 if uv is not None:p.GetPointData().SetTCoords(numpy_to_vtk(np.asarray(uv,dtype=np.float32),deep=True))
 return p

def gridfaces(n,m):
 a=np.arange(n*m).reshape(n,m); q=np.stack([a[:-1,:-1],a[:-1,1:],a[1:,1:],a[1:,:-1]],-1).reshape(-1,4); return q

def tex(arr,srgb=True):
 arr=np.ascontiguousarray(arr,dtype=np.uint8); h,w=arr.shape[:2]; im=v.vtkImageData(); im.SetDimensions(w,h,1); im.GetPointData().SetScalars(numpy_to_vtk(arr.reshape(-1,arr.shape[2]),deep=True)); t=v.vtkTexture();t.SetInputData(im);t.InterpolateOn();t.MipmapOn();t.RepeatOn();t.SetUseSRGBColorSpace(srgb);return t

def concrete_texture():
 n=512; a=rng.normal(size=(n,n)); b=gaussian_filter(rng.normal(size=(n,n)),6);b/=b.std(); c=gaussian_filter(rng.normal(size=(n,n)),30);c/=c.std(); q=180+5*a+6*b+7*c; yy,xx=np.indices((n,n)); q-=8*((yy%128)<2); q-=5*((xx%256)<2); return tex(np.stack([q*1.04,q*1.01,q*.95],-1).clip(0,255))

class Scene:
 def __init__(self,detail=True,size=(1080,1920)):
  self.detail=detail;self.r=v.vtkRenderer();self.r.SetBackground(.50,.68,.79);self.r.SetBackground2(.12,.25,.38);self.r.GradientBackgroundOn();self.r.UseFXAAOn();self.r.AutomaticLightCreationOff()
  self.w=v.vtkEGLRenderWindow();self.w.SetOffScreenRendering(1);self.w.SetMultiSamples(0);self.w.AddRenderer(self.r);self.w.SetSize(*size)
  for pos,col,inten in [((-30,-35,55),(1,.90,.76),1.1),((40,15,35),(.64,.80,1),.65),((0,45,60),(1,.97,.89),.55)]:
   l=v.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,8);l.SetColor(*col);l.SetIntensity(inten);self.r.AddLight(l)
  # synthetic studio/environment sky for rough PBR surfaces
  h,w=64,128; yy,xx=np.mgrid[0:h,0:w]; s=yy/(h-1); env=np.stack([.30+.55*s,.36+.54*s,.43+.5*s],-1); sun=np.exp(-((xx-28)**2+(yy-45)**2)/95);env+=sun[...,None]*.45
  self.env=tex((env.clip(0,1)*255).astype(np.uint8));self.env.SetColorModeToDirectScalars();self.r.SetEnvironmentTexture(self.env);self.r.UseImageBasedLightingOn()
  self.concrete=concrete_texture();self.static={};self.gates=[];self.waters=[];self.flow=[];self.n_static=0
  self.build();self.capture=v.vtkWindowToImageFilter();self.capture.SetInput(self.w);self.capture.ReadFrontBufferOff();self.capture.SetInputBufferTypeToRGB();self.capture.ShouldRerenderOff()
 def actor(self,p,color=(1,1,1),metal=0,rough=.75,texture=None,scalar=False,norm=True,add=True):
  if norm:
   f=v.vtkPolyDataNormals();f.SetInputData(p);f.SplittingOff();f.ConsistencyOn();f.AutoOrientNormalsOn();f.Update();p=f.GetOutput()
  m=v.vtkPolyDataMapper();m.SetInputData(p);m.SetScalarVisibility(scalar)
  if scalar:m.SetColorModeToDirectScalars()
  a=v.vtkActor();a.SetMapper(m);pr=a.GetProperty();pr.SetColor(*color);pr.SetInterpolationToPBR();pr.SetMetallic(metal);pr.SetRoughness(rough)
  if texture:pr.SetBaseColorTexture(texture)
  if add:self.r.AddActor(a)
  return a
 def box(self,x,y,z,dx,dy,dz,col,metal=0,rough=.65,dynamic=False,texture=False):
  c=v.vtkCubeSource();c.SetCenter(x,y,z);c.SetXLength(dx);c.SetYLength(dy);c.SetZLength(dz);c.Update();p=c.GetOutput()
  if dynamic:return self.actor(p,col,metal,rough,self.concrete if texture else None,norm=False)
  self.batch(p,col,metal,rough,texture)
 def batch(self,p,col,metal=0,rough=.7,texture=False):
  k=(tuple(col),metal,rough,texture); self.static.setdefault(k,[]).append(p);self.n_static+=1
 def rod(self,a,b,r,col,metal=.4,rough=.45,res=12,dynamic=False):
  # cylinder along y local
  a=np.array(a);b=np.array(b);d=b-a;L=np.linalg.norm(d);c=v.vtkCylinderSource();c.SetRadius(r);c.SetHeight(L);c.SetResolution(res);c.CappingOn();c.Update();t=v.vtkTransform();t.Translate(*((a+b)/2));u=d/L; axis=np.cross([0,1,0],u); dot=np.clip(u[1],-1,1)
  if np.linalg.norm(axis)>1e-8:t.RotateWXYZ(np.degrees(np.arccos(dot)),*axis)
  elif dot<0:t.RotateX(180)
  f=v.vtkTransformPolyDataFilter();f.SetInputConnection(c.GetOutputPort());f.SetTransform(t);f.Update();p=f.GetOutput()
  if dynamic:return self.actor(p,col,metal,rough,norm=False)
  self.batch(p,col,metal,rough)
 def prism(self,x0,x1,profile,col,texture=True):
  # per-face vertices & UV, true surface profile
  P=[];F=[];UV=[]; n=len(profile)
  for j in range(n):
   y,z=profile[j];Y,Z=profile[(j+1)%n];k=len(P);P.extend([(x0,y,z),(x1,y,z),(x1,Y,Z),(x0,Y,Z)]);F.append([k,k+1,k+2,k+3]);l=math.hypot(Y-y,Z-z);UV.extend([(0,0),((x1-x0)/5,0),((x1-x0)/5,l/5),(0,l/5)])
  p=poly(P,F,uv=UV); f=v.vtkPolyDataNormals();f.SetInputData(p);f.SplittingOff();f.Update();self.batch(f.GetOutput(),col,0,.88,texture)
  # end caps as triangles (fan for convex body); chute profile separately handled
  for x in [x0,x1]:
   p=poly([(x,y,z) for y,z in profile],[[0,j,j+1] for j in range(1,n-1)]);self.batch(p,col,0,.88,False)
 def terrain(self):
  def height(x,y):
   edge=10.8+1.1*np.sin(y*.13)+.7*np.sin(y*.29);q=np.maximum(np.abs(x)-edge,0);z=-1.6+1.3*q+.7*np.sin(x*.5+y*.2)*np.minimum(q,2)+.8*np.cos(y*.26-x*.22)*np.minimum(q,3); z+=1.2*np.sin(x*.19)*np.sin(y*.17)*np.minimum(q,3);return z
  self.height=height
  x,y=np.meshgrid(np.linspace(-78,78,340),np.linspace(-95,115,390));z=height(x,y); n=.5+.25*np.sin(x*1.8+y*.9)+.15*np.cos(y*2.8-x*.4)+.1*np.sin(x*7.5+y*4.2); mix=np.clip((z-6)/18,0,1); green=np.stack([71+29*n,99+34*n,56+24*n],-1);rock=np.stack([119+35*n,111+31*n,95+28*n],-1);col=green*(1-mix[...,None])+rock*mix[...,None];p=poly(np.stack([x,y,z],-1).reshape(-1,3),gridfaces(*x.shape),col.reshape(-1,3));self.actor(p,scalar=True,rough=.98).GetProperty().SetInterpolationToPhong()
  # conifer clusters away from structure, batched cones and trunks
  if self.detail:
   for _ in range(200):
    X=float(rng.uniform(13,38)*rng.choice([-1,1]));Y=float(rng.uniform(-40,54));Z=float(height(X,Y));H=float(rng.uniform(.9,2.5));
    if Z<.3:continue
    self.rod((X,Y,Z),(X,Y,Z+H*.7),H*.035,(.20,.14,.08),0,.95,res=6)
    for j in range(3):
     c=v.vtkConeSource();c.SetDirection(0,0,1);c.SetCenter(X,Y,Z+H*(.48+.23*j));c.SetRadius(H*(.24-.048*j));c.SetHeight(H*.62);c.SetResolution(8);c.Update();self.batch(c.GetOutput(),[(.10,.22,.11),(.13,.29,.15),(.19,.34,.17)][j],0,.95)
 def surface(self,x,y,z,kind):
  p=poly(np.stack([x,y,z],-1).reshape(-1,3),gridfaces(*x.shape),np.full((x.size,3),130,np.uint8));a=self.actor(p,scalar=True,rough=.23,norm=False);a.GetProperty().SetInterpolationToPhong();a.GetProperty().SetAmbient(.55);a.GetProperty().SetDiffuse(.45);a.GetProperty().SetSpecular(.22);a.GetProperty().SetSpecularPower(35);p.GetPointData().SetNormals(numpy_to_vtk(np.tile(np.array([0,0,1],np.float32),(x.size,1)),deep=True));self.waters.append((p,x,y,z.copy(),kind));return a
 def build(self):
  self.terrain();C=(.90,.88,.83) if self.detail else (.67,.66,.63);steel=(.12,.25,.30);dark=(.19,.23,.24); yellow=(.90,.53,.12)
  # dam face from crest at y=0,z=10 to toe y=-9,z=0
  profile=[(2,-1),(-10,-1),(-9,0),(-.9,10),(2,10)]
  for a,b in [(-14,-9),(-9,-5.9),(5.9,9),(9,14)]:self.prism(a+.025,b-.025,profile,C,self.detail)
  # three curved spillway chutes and piers, central bays
  yy=np.linspace(-10,0,70); zz=self.chute(yy)
  for x0,x1 in [(-5.8,-2.05),(-1.85,1.85),(2.05,5.8)]:
   self.prism(x0,x1,[(2,-1),(-10,-1)]+list(zip(yy,zz))+[(2,9.2)],C,self.detail)
  for X in [-5.9,-1.95,1.95,5.9]:
   self.prism(X-.22,X+.22,[(2,0),(-10,0),(-10,1.1),(-6,3.8),(-1,11.8),(2,11.8)],C,self.detail)
  self.box(0,1.35,10.25,28,1.35,.5,C,texture=self.detail)
  self.box(0,1.35,10.53,28,1.25,.10,(.25,.28,.30))
  # basin, wing walls
  self.box(0,-15,-.45,13,11,1.0,C,texture=self.detail)
  for X in [-6.4,6.4]:self.box(X,-15,.65,.46,11,2.0,C,texture=self.detail)
  if self.detail:
   # rails and piers, gantry, hoists, panel ribs, drainage joints
   for Y in [.73,1.96]:
    self.rod((-13.9,Y,11.05),(13.9,Y,11.05),.045,dark)
    self.rod((-13.9,Y,10.83),(13.9,Y,10.83),.026,dark)
    for X in np.linspace(-13.8,13.8,46):self.rod((X,Y,10.58),(X,Y,11.06),.028,dark)
   for X in [-5.9,-1.95,1.95,5.9]:
    self.box(X,.0,12.3,.30,.36,2.1,steel,.65,.37);self.box(X,-.8,12.3,.30,.36,2.1,steel,.65,.37)
   for Y in [0,-.8]:self.box(0,Y,13.32,12.4,.32,.42,yellow,.4,.4)
   for X in [-3.9,0,3.9]:
    self.box(X,-.4,13.68,.8,.72,.45,steel,.65,.35)
    self.rod((X-.3,-.4,13.72),(X+.3,-.4,13.72),.27,yellow,.45,.35)
   for X in [-12,-9,-7,7,9,12]:
    for Y in [-8,-5,-2]:
     Z=(Y+9)*10/8.1+.02;self.rod((X-.7,Y,Z),(X+.7,Y,Z),.025,(.40,.40,.36),0,.95)
   for X in np.linspace(-5,5,6):self.box(X,-17.7,.18,.65,1.1,.65,C,texture=True)
   # service house atop outer dam, windows and roof
   self.box(10,1,11.38,3.0,1.65,1.55,C,texture=True);self.box(10,1,12.25,3.25,1.9,.2,steel,.3,.5)
   for X in [9.1,10,10.9]:self.box(X,.15,11.48,.59,.035,.60,(.13,.29,.38),.45,.2)
  for i,X in enumerate([-3.9,0,3.9]):
   # gate panel y=-.25, closed bottom near spillway crest
   parts=[self.box(X,-.22,10.7,3.48,.18,2.85,steel,.65,.36,True)]
   if self.detail:
    for Z in np.linspace(9.5,11.9,5):parts.append(self.box(X,-.35,Z,3.48,.13,.13,steel,.7,.32,True))
    for U in [-1.48,0,1.48]:parts.append(self.box(X+U,-.36,10.7,.12,.16,2.85,steel,.65,.35,True))
    for U in [-1.25,1.25]:parts.append(self.rod((X+U,-.22,11.9),(X+U,-.22,13.5),.058,(.73,.73,.67),.8,.25,dynamic=True))
    for U in [-1.48,0,1.48]:
     for Z in [9.5,10.7,11.9]:parts.append(self.rod((X+U,-.43,Z),(X+U,-.49,Z),.062,(.43,.49,.49),.75,.35,res=8,dynamic=True))
   self.gates.append(parts)
  for (col,m,r,t),ps in self.static.items():
   f=v.vtkAppendPolyData();[f.AddInputData(p) for p in ps];f.Update();self.actor(f.GetOutput(),col,m,r,self.concrete if t else None,norm=False)
  # water upstream extends into valley, clipped naturally by terrain
  x,y=np.meshgrid(np.linspace(-50,50,200),np.linspace(.02,110,220));self.surface(x,y,np.full_like(x,9.8),'reservoir')
  x,y=np.meshgrid(np.linspace(-14,14,120),np.linspace(-94,-10.02,220));self.surface(x,y,np.full_like(x,.22),'river')
  for X in [-3.9,0,3.9]:
   x,y=np.meshgrid(np.linspace(X-1.65,X+1.65,42),np.linspace(-10.15,.12,120));a=self.surface(x,y,self.chute(y)+.08,'chute');self.flow.append(a)
  # foam particles in stilling basin, point glyphs
  self.foam_seed=rng.random((430 if self.detail else 90,4));p=v.vtkPolyData();self.foam_points=v.vtkPoints();self.foam_points.SetData(numpy_to_vtk(np.zeros((len(self.foam_seed),3),np.float32),deep=True));p.SetPoints(self.foam_points);s=v.vtkSphereSource();s.SetRadius(.045);s.SetThetaResolution(5);s.SetPhiResolution(5);m=v.vtkGlyph3DMapper();m.SetInputData(p);m.SetSourceConnection(s.GetOutputPort());m.ScalingOff();m.ScalarVisibilityOff();a=v.vtkActor();a.SetMapper(m);a.GetProperty().SetColor(.86,.95,.96);a.GetProperty().LightingOff();self.r.AddActor(a);self.foam_actor=a
 @staticmethod
 def chute(y):
  u=np.clip(-np.asarray(y)/10,0,1);return .12+9.05*(1-u)**1.65
 def update(self,t):
  # central gate lifts, outer gates partially open later; deterministic state
  def smooth(a):a=np.clip(a,0,1);return a*a*(3-2*a)
  g=[.50*smooth((t-2.4)/1.7),1.43*smooth((t-.6)/2.1),.40*smooth((t-3.1)/1.6)]
  for i,parts in enumerate(self.gates):
   for a in parts:a.SetPosition(0,0,g[i])
  j=0
  for p,x,y,z,kind in self.waters:
   if kind=='chute':
    strength=g[j]/1.43;self.flow[j].SetVisibility(bool(strength>.015));j+=1
    wave=np.sin(9*x+12*y+16*t)*.04+np.sin(17*y+22*t+x*3)*.035
    Z=z+.11*strength+wave*strength+.78*strength*np.exp(np.minimum(y,0)/.75)
    f=np.clip(.44+.29*np.sin(x*11+1.4*np.sin(y*2.4+4*t)+.6*np.sin(x*2.8+y*.7))+.21*np.sin(y*15+22*t+x*2.9)+.15*np.sin(y*31+42*t+x*17),0,1);f=f**1.6
    col=np.array([43,123,145])+f[...,None]*np.array([180,120,105]);
   else:
    wave=np.sin(x*2.2+y*.75+t*2.6)*.035+np.sin(y*3.1-x*.55+t*3.7)*.023
    Z=z+wave; f=.5+.20*np.sin(x*2.2+y*.75+t*2.6+1.4*np.sin(y*.32+x*.15))+.15*np.sin(y*3.1-x*.55+t*3.7+np.sin(x*.36))+.10*np.sin(x*6+y*4+t*5);base=np.array([22,103,125]) if kind=='reservoir' else np.array([35,115,130]);col=base+f[...,None]*np.array([25,46,48]);
    if kind=='river':
     turb=np.exp(-((y+13)/4.3)**2)*np.exp(-(x/5.8)**4)*min(1,sum(g)); foam=np.maximum(0,np.sin(x*9+y*7+t*9)+np.sin(y*16+t*19)-.05)*.43*turb;col=col+foam[...,None]*np.array([160,130,114]);Z+=.12*turb*np.sin(x*7+y*9+t*12)
   dy,dx=np.gradient(Z,y[:,0],x[0,:]);nn=np.stack([-dx,-dy,np.ones_like(dx)],-1);nn/=np.linalg.norm(nn,axis=-1,keepdims=True);vtk_to_numpy(p.GetPointData().GetNormals())[:]=nn.reshape(-1,3);p.GetPointData().GetNormals().Modified();vtk_to_numpy(p.GetPoints().GetData())[:,2]=Z.ravel();p.GetPoints().GetData().Modified();p.GetPoints().Modified();vtk_to_numpy(p.GetPointData().GetScalars())[:]=col.clip(0,255).reshape(-1,3).astype(np.uint8);p.GetPointData().GetScalars().Modified();p.Modified()
  u=(self.foam_seed[:,0]+t*.68)%1; x=(self.foam_seed[:,1]-.5)*10.2; y=-10.1-u*10.4;z=.30+np.sin(np.pi*u)*self.foam_seed[:,2]*.95*min(1,sum(g)); self.foam_actor.SetVisibility(t>1.1);vtk_to_numpy(self.foam_points.GetData())[:]=np.stack([x,y,z],-1);self.foam_points.GetData().Modified();self.foam_points.Modified()
  # 3 meaningful camera moves, no orthographic fallback
  s=min(2,int(t//2));u=(t-2*s)/2;u=np.clip(u,0,1);e=u*u*(3-2*u)
  def lerp(a,b):return np.array(a)*(1-e)+np.array(b)*e
  if s==0:pos=lerp((38,-65,40),(22,-46,31));foc=lerp((0,-2,7),(0,0,8));fov=43
  elif s==1:pos=lerp((13,-20,19),(-8,-15,16));foc=lerp((0,-.5,9),(0,-.7,10.4));fov=34
  else:pos=lerp((-18,-30,14),(-8,-23,11));foc=lerp((0,-7,5),(0,-8,4));fov=43
  cam=self.r.GetActiveCamera();cam.ParallelProjectionOff();cam.SetPosition(*pos);cam.SetFocalPoint(*foc);cam.SetViewUp(0,0,1);cam.SetViewAngle(fov);self.r.ResetCameraClippingRange()
 def frame(self,t):
  self.update(t);self.w.Render();self.capture.Modified();self.capture.Update();im=self.capture.GetOutput();w,h,_=im.GetDimensions();assert (w,h)==self.w.GetSize();return vtk_to_numpy(im.GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy()

def main():
 mode=sys.argv[1]; detail='base' not in sys.argv;sz=(540,960) if 'preview' in sys.argv else (1080,1920);s=Scene(detail,sz)
 if mode=='still':
  t=float(sys.argv[2]);im=s.frame(t);Image.fromarray(im).save(D/f'{"advanced" if detail else "baseline"}_{t:g}_{sz[0]}.png'); print('actors',s.r.GetActors().GetNumberOfItems(),'static pieces',s.n_static,'size',sz)
 else:
  a,b=map(int,sys.argv[2:4]); out=D/f'seg_{a:03d}.mp4';tmp=out.with_suffix('.tmp.mp4'); cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920','-r','30','-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)];proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);start=time.time()
  for i in range(a,b):
   im=s.frame(i/30);proc.stdin.write(im.tobytes());
   if i in [0,30,59,60,90,119,120,150,179]:Image.fromarray(im).save(D/f'frame_{i:03d}.jpg',quality=94)
  proc.stdin.close();assert proc.wait()==0;tmp.rename(out);print(json.dumps({'start':a,'end':b,'render_size':s.w.GetSize(),'seconds':time.time()-start,'actors':s.r.GetActors().GetNumberOfItems(),'static_pieces':s.n_static}),flush=True)
if __name__=='__main__':main()
