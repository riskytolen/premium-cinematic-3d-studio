import os,sys,math,time,json,subprocess,hashlib
os.environ.setdefault('LP_NUM_THREADS','4')
from dam_base import Scene as Base, v, np, poly, gridfaces, tex, vtk_to_numpy, numpy_to_vtk, gaussian_filter
from scipy.interpolate import PchipInterpolator
from PIL import Image
from pathlib import Path
D=Path(__file__).parent
R=np.random.default_rng(573)
GOLD=(.88,.53,.12); STEEL=(.27,.31,.33); DARK=(.115,.15,.17); CONC=(.68,.67,.63); RUST=(.54,.29,.13); TEAL=(.12,.34,.37)

def smooth(x): x=np.clip(x,0,1);return x*x*(3-2*x)
def transform(p,pos=(0,0,0),rot=0):
 t=v.vtkTransform();t.Translate(*pos);t.RotateX(rot);f=v.vtkTransformPolyDataFilter();f.SetTransform(t);f.SetInputData(p);f.Update();return f.GetOutput()
def tube(a,b,r,res=16):
 a=np.asarray(a);b=np.asarray(b);d=b-a;L=np.linalg.norm(d);c=v.vtkCylinderSource();c.SetRadius(r);c.SetHeight(L);c.SetResolution(res);c.CappingOn();c.Update();t=v.vtkTransform();t.Translate(*((a+b)/2));u=d/L;axis=np.cross([0,1,0],u);dot=np.clip(u[1],-1,1)
 if np.linalg.norm(axis)>1e-8:t.RotateWXYZ(np.degrees(np.arccos(dot)),*axis)
 elif dot<0:t.RotateX(180)
 f=v.vtkTransformPolyDataFilter();f.SetTransform(t);f.SetInputConnection(c.GetOutputPort());f.Update();return f.GetOutput()
def cube(x,y,z,dx,dy,dz):
 c=v.vtkCubeSource();c.SetCenter(x,y,z);c.SetXLength(dx);c.SetYLength(dy);c.SetZLength(dz);c.Update();return c.GetOutput()
def ring(x0,x1,r0,r1,a0=0,a1=2*np.pi,n=64,cy=0,cz=0):
 # closed annular sector, actual thickness, face and wall normals
 a=np.linspace(a0,a1,n+1);P=[];F=[]
 for i in range(n):
  b,c=a[i:i+2];q=lambda x,r,t:(x,cy+r*np.cos(t),cz+r*np.sin(t));j=len(P);P += [q(x0,r0,b),q(x0,r1,b),q(x0,r1,c),q(x0,r0,c),q(x1,r0,b),q(x1,r1,b),q(x1,r1,c),q(x1,r0,c)];F += [[j+k for k in s] for s in [(0,3,2,1),(4,5,6,7),(0,4,7,3),(1,2,6,5)]]
  if i==0:F.append([j,j+1,j+5,j+4])
  if i==n-1:F.append([j+3,j+7,j+6,j+2])
 p=poly(P,F); f=v.vtkPolyDataNormals();f.SetInputData(p);f.ConsistencyOn();f.AutoOrientNormalsOn();f.SplittingOn();f.Update();return f.GetOutput()
def merge(ps):
 f=v.vtkAppendPolyData();[f.AddInputData(p) for p in ps];f.Update();return f.GetOutput()
def rockmesh(center,r,seed):
 rng=np.random.default_rng(seed);s=v.vtkSphereSource();s.SetRadius(r);s.SetThetaResolution(9);s.SetPhiResolution(7);s.Update();p=s.GetOutput();q=vtk_to_numpy(p.GetPoints().GetData());q[:]*=rng.uniform(.72,1.25,(len(q),1));q[:]+=center;p.GetPoints().Modified();f=v.vtkPolyDataNormals();f.SetInputData(p);f.Update();return f.GetOutput()

class Scene(Base):
 def __init__(self,mode,size=(1080,1920)):
  self.mode=mode;self.groups={};self.anim={};self.n_input=0;self.rng=np.random.default_rng(570);super().__init__(True,size)
  self.r.RemoveAllLights();self.r.SetUseSSAO(True);self.r.SetSSAORadius(.42);self.r.SetSSAOKernelSize(24);self.r.SetSSAOBias(.022);self.r.SSAOBlurOn()
  if mode=='mountain':
   self.r.SetBackground(.50,.66,.77);self.r.SetBackground2(.20,.39,.57)
   lights=[((-25,-40,60),(1,.91,.77),1.55),((35,10,45),(.68,.83,1),.48),((0,45,50),(1,.95,.85),.32)]
  else:
   self.r.SetBackground(.055,.079,.095);self.r.SetBackground2(.15,.20,.23)
   lights=[((10,-14,13),(1,.86,.65),1.16),((-14,-7,8),(.62,.79,1),.60),((3,12,14),(1,.94,.79),.38)]
  for p,c,i in lights:
   l=v.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*p);l.SetFocalPoint(0,0,0);l.SetColor(*c);l.SetIntensity(i);self.r.AddLight(l)
  self.r.ResetCameraClippingRange()
 def add(self,p,col,metal=0,rough=.7,group='static',texture=False):
  self.groups.setdefault(group,{}).setdefault((tuple(col),metal,rough,texture),[]).append(p);self.n_input+=1
 def bx(self,x,y,z,dx,dy,dz,col,metal=0,rough=.65,g='static',texture=False):self.add(cube(x,y,z,dx,dy,dz),col,metal,rough,g,texture)
 def rd(self,a,b,r,col,metal=.4,rough=.45,g='static',res=16):self.add(tube(a,b,r,res),col,metal,rough,g)
 def rg(self,x0,x1,r0,r1,col,metal=.4,rough=.55,g='static',a0=0,a1=2*np.pi,n=64,cy=0,cz=0):self.add(ring(x0,x1,r0,r1,a0,a1,n,cy,cz),col,metal,rough,g)
 def flush(self):
  for g,sets in self.groups.items():
   self.anim[g]=[]
   for (c,m,r,t),ps in sets.items():self.anim[g].append(self.actor(merge(ps),c,m,r,self.concrete if t else None,norm=False))
 def move(self,g,x=0,y=0,z=0,rot=0,visible=True):
  for a in self.anim.get(g,[]):a.SetPosition(x,y,z);a.SetOrientation(rot,0,0);a.SetVisibility(bool(visible))
 def build(self):
  if self.mode=='mountain':self.mountain()
  elif self.mode=='train':self.tunnel_wall(finished=True);self.railway();self.train()
  else:self.tunnel_wall();self.tbm();self.support();self.muck()
  self.flush()
 def mountain(self):
  # alpine relief: rugged multi-peak terrain, valley and snow at high elevation. Cutaway block for parallel tunnels.
  def h(x,y):
   ridge=23*np.exp(-((x+10)/19)**2-((y-6)/19)**2)+19*np.exp(-((x-13)/14)**2-((y-9)/15)**2)+11*np.exp(-((x+30)/13)**2-((y-19)/18)**2)+9*np.exp(-((x-29)/10)**2-((y-22)/14)**2)
   ridge+= (1.7*np.sin(.46*x+.16*y)+1.3*np.cos(.71*y-.31*x)+.62*np.sin(1.8*x+1.13*y)+.3*np.cos(3.4*y-1.7*x))*np.minimum(ridge/8,1);return np.maximum(ridge,.1)
  self.height=h
  x,y=np.meshgrid(np.linspace(-49,49,250),np.linspace(-4,45,170));z=h(x,y);n=.5+.22*np.sin(x*1.9+y*.8)+.15*np.cos(y*3.1-x*.8)+.12*np.sin(8*x-7*y);rock=np.stack([119+40*n,112+38*n,103+30*n],-1);green=np.stack([57+39*n,85+47*n,53+31*n],-1);w=np.clip((z-8)/11,0,1);col=green*(1-w[...,None])+rock*w[...,None];snow=np.clip((z-23)/5,0,1);col=col*(1-snow[...,None])+np.array([220,228,231])*snow[...,None];p=poly(np.stack([x,y,z],-1).reshape(-1,3),gridfaces(*x.shape),col.reshape(-1,3));self.actor(p,scalar=True,rough=.95).GetProperty().SetInterpolationToPhong()
  # cut face down to base; strata follow mountain profile, two tracks shown as longitudinal open cut at front
  xx=np.linspace(-49,49,300);top=h(xx,np.full_like(xx,-4));levels=np.linspace(0,1,84);X,U=np.meshgrid(xx,levels);Z=-4+(top[None,:]+4)*U;Y=-4+np.zeros_like(Z);noise=np.sin(Z*1.35+X*.19+np.sin(X*.3)*.9)+.44*np.sin(X*2.1+Z*4.5)+.24*np.cos(X*8+Z*13);c=np.stack([110+22*noise,94+20*noise,79+16*noise],-1);p=poly(np.stack([X,Y,Z],-1).reshape(-1,3),gridfaces(*X.shape),c.reshape(-1,3));self.actor(p,scalar=True,rough=.96).GetProperty().SetInterpolationToPhong()
  # two longitudinal paths in front of cut face, vertically offset as schematic two parallel bores in perspective
  for j,z0 in enumerate([.7]):
   self.bx(0,-4.10,z0,85,.23,1.25,DARK,0,.9)
   for k in range(0,85,2):self.bx(-42+k,-4.25,z0-.49,1.85,.23,.10,CONC,0,.85)
   self.bx(0,-4.38,z0-.35,85,.12,.075,(.55,.60,.61),.7,.38)
   self.bx(0,-4.39,z0+.34,85,.11,.06,(.40,.45,.46),.5,.44)
   for k in range(12):
    p=-40+7*k;self.bx(p,-4.43,z0, .10,.18,1.2,(.32,.37,.38),.3,.6)
   self.bx(0,-4.58,z0,1.65,.54,.88,GOLD,.4,.45,g='route'+str(j))
   self.rd((-.87,-4.58,z0),(-1.1,-4.58,z0),.45,STEEL,.7,.4,g='route'+str(j))
  # foreground scale road and valley trees, realistic variation
  self.bx(0,-8,-4.1,100,8,.2,(.23,.28,.24))
  for _ in range(255):
   X=float(self.rng.uniform(-47,47));Y=float(self.rng.uniform(-2,32));Z=float(h(X,Y));H=float(self.rng.uniform(.65,1.6))
   if Z>18:continue
   self.rd((X,Y,Z),(X,Y,Z+H*.7),H*.04,(.24,.17,.10),0,.94,res=6)
   for k in range(3):
    c=v.vtkConeSource();c.SetDirection(0,0,1);c.SetCenter(X,Y,Z+H*(.45+.23*k));c.SetHeight(H*.7);c.SetRadius(H*(.28-.055*k));c.SetResolution(9);c.Update();self.add(c.GetOutput(),[(.13,.26,.15),(.19,.33,.19),(.23,.38,.21)][k],0,.95)
 def tunnel_wall(self,finished=False):
  # actual longitudinal cutaway (near wall removed), rough rock shell with varying radial profile
  x,th=np.meshgrid(np.linspace(-25,25,180),np.linspace(-.95,2.10,105));rad=5.22+.15*np.sin(x*1.4+th*13)+.09*np.cos(x*3.8-th*19)+.055*np.sin(x*11+th*29);y=rad*np.cos(th);z=rad*np.sin(th);n=np.sin(x*1.8+th*18)+.5*np.sin(x*6.6-th*47)+.3*np.cos(x*13+th*75);c=np.stack([108+25*n,100+23*n,91+21*n],-1);p=poly(np.stack([x,y,z],-1).reshape(-1,3),gridfaces(*x.shape),c.reshape(-1,3));a=self.actor(p,scalar=True,rough=.94);a.GetProperty().SetInterpolationToPhong();a.GetProperty().SetAmbient(.23)
  # thickness of cut rock around the exposed arch (not a floating surface)
  X,U=np.meshgrid(np.linspace(-25,25,180),np.linspace(0,1,18));A=2.1;RR=5.22+1.9*U+.12*np.sin(X*1.4+A*13)+.13*U*np.sin(X*2.3);N=np.sin(X*2.4+U*16)+.5*np.cos(X*6-U*21);C=np.stack([101+19*N,89+17*N,76+13*N],-1);P=poly(np.stack([X,RR*np.cos(A),RR*np.sin(A)],-1).reshape(-1,3),gridfaces(*X.shape),C.reshape(-1,3));self.actor(P,scalar=True,rough=.95).GetProperty().SetInterpolationToPhong()
  self.bx(0,0,-4.65,50,11,.75,(.32,.30,.26),0,.95,texture=True)
  self.bx(0,4.3,-3.98,50,1.0,.38,CONC,0,.8,texture=True)
  for X in np.arange(-24,25,2):
   self.bx(X,4.8,-3.72,.13,.34,.13,(.77,.67,.38),.3,.5)
  for y0 in [3.75,4.05]:self.rd((-25,y0,-3.7),(25,y0,-3.7),.045,DARK,.65,.35)
  if finished:
   for X in np.arange(-24,25,2.1):self.rg(X,X+2.07,4.63,4.95,(.69,.70,.68),0,.8,a0=-.94,a1=2.12,n=52)
   for X in np.arange(-23,24,4):self.bx(X,4.15,1.6,.72,.15,.21,(.92,.92,.79),0,.4)
  else:
   # exposed far wall has localized shotcrete and steel arches behind excavation, not shield segments
   for X in np.arange(-24,-3,2.1):
    self.rg(X,X+2.04,4.85,5.02,CONC,0,.87,a0=-.94,a1=2.1,n=44)
    self.rg(X,X+.10,4.76,4.86,STEEL,.65,.46,a0=-.94,a1=2.1,n=36)
   for X in np.arange(-24,21,2.5):
    for A in np.linspace(-.15,1.88,8):
     Y=4.96*np.cos(A);Z=4.96*np.sin(A);self.rd((X,Y,Z),(X,5.12*np.cos(A),5.12*np.sin(A)),.085,STEEL,.5,.48,res=8)
   # rough rock at excavation face, near side is open cutaway so cutterhead stays readable
   for k in range(100):
    Y=float(self.rng.uniform(-4.0,4.0));Z=float(self.rng.uniform(-3.6,4.4));
    if Y*Y+Z*Z<22 and Y>1.4:self.add(rockmesh((4.65+self.rng.uniform(-.1,.4),Y,Z),self.rng.uniform(.16,.48),k),( .39,.35,.31),0,.93,'face')
   self.rg(4.65,5.05,4.45,5.1,(.37,.34,.30),0,.96,'face',a0=-.35,a1=2.0,n=45)
  for X in np.arange(-24,24,4):
   self.rd((X,4.6,1.8),(X,4.3,1.7),.07,DARK,.5,.5)
   self.bx(X,4.22,1.65,.63,.18,.15,(.95,.87,.64),0,.38)
 def tbm(self):
  # main cutting wheel with segmented plates, actual annular open slots, hub, cutters and fasteners
  self.rg(-.4,.15,4.35,4.73,STEEL,.67,.4,'head',n=96)
  self.rg(-.45,.13,.55,1.05,RUST,.65,.47,'head',n=64)
  self.rd((-.65,0,0),(.3,0,0),.56,STEEL,.75,.30,'head',res=48)
  for k in range(9):
   a=2*np.pi*k/9;self.rg(-.35,.13,1.05,4.33,GOLD,.58,.49,'head',a+.055,a+2*np.pi/9-.13,16)
   self.rg(.135,.23,1.10,4.32,STEEL,.7,.42,'head',a+.08,a+.15,4)
   for rr in [1.45,2.12,2.86,3.56,4.12,4.53]:
    ang=a+.22+rr*.024;y=rr*np.cos(ang);z=rr*np.sin(ang);tangent=np.array([0,-np.sin(ang),np.cos(ang)]);p=np.array([.26,y,z]);
    self.add(transform(cube(.16,rr,0,.32,.48,.51),(0,0,0),np.degrees(ang)),DARK,.45,.54,'head')
    self.rd(p-tangent*.19,p+tangent*.19,.225,STEEL,.8,.28,'head',res=24)
    self.rd(p-tangent*.24,p+tangent*.24,.095,(.65,.67,.64),.8,.28,'head',res=12)
   for rr in [1.17,4.56]:
    for ang in [a+.1,a+.43]:self.rd((.14,rr*np.cos(ang),rr*np.sin(ang)),(.25,rr*np.cos(ang),rr*np.sin(ang)),.087,DARK,.75,.42,'head',res=8)
  # rotating head independent from machine chassis; main bearing and partial shield
  self.rg(-1.2,-.42,1.5,3.85,STEEL,.7,.45,'body',n=72)
  self.rg(-2.9,-1.15,3.35,4.58,GOLD,.38,.5,'body',a0=-.50,a1=2.20,n=64)
  self.rd((-8.0,0,0),(-1.0,0,0),1.48,TEAL,.45,.43,'body',res=48)
  for j in range(8):
   a=j*np.pi/4; y=2.1*np.cos(a);z=2.1*np.sin(a);self.rd((-6,y,z),(-1.6,y,z),.34,STEEL,.7,.35,'body',res=20)
   self.rd((-4.7,y,z),(-2.1,y,z),.20,(.72,.76,.76),.84,.22,'body',res=20)
  self.bx(-6.2,0,-2.0,6.4,4.2,.78,GOLD,.35,.5,'body');self.bx(-8.0,0,-2.7,3.5,4.5,.70,DARK,.4,.7,'body')
  # gripper shoes (lateral support on tunnel wall) + thrust cylinders
  for s in [-1,1]:
   self.rd((-6.5,s*.9,.0),(-6.5,s*3.72,.0),.52,TEAL,.5,.42,'gripper',res=24)
   self.rd((-6.5,s*2.9,0),(-6.5,s*4.46,0),.30,(.66,.70,.70),.8,.28,'gripper',res=24)
   self.bx(-6.5,s*4.45,0,2.4,.35,2.3,GOLD,.35,.56,'gripper')
   for z in [-.75,0,.75]:self.bx(-6.5,s*4.64,z,2.24,.12,.12,STEEL,.6,.45,'gripper')
  # backup gantries, conveyor and pipes
  for X in [-11,-15,-19]:
   self.bx(X,0,-2.88,3.7,5.7,.42,GOLD,.35,.55,'body')
   for y in [-2.5,2.5]:
    self.bx(X,y,-1.2,.25,.28,3.0,STEEL,.55,.5,'body');self.bx(X,y,.3,3.5,.20,.18,STEEL,.55,.50,'body')
   self.bx(X,1.65,-1.65,2.3,1.1,1.8,TEAL,.25,.5,'body');self.bx(X,1.03,-1.4,1.5,.04,.9,(.11,.21,.24),.35,.3,'body')
   for y in [-2.0,2.0]:self.rd((X-.8,y,-3.18),(X+.8,y,-3.18),.34,DARK,.1,.8,'body',res=24)
  self.bx(-10.4,0,-.88,19.6,1.28,.18,DARK,.12,.72,'body');
  for y in [-.77,.77]:self.bx(-10.4,y,-.82,19.6,.14,.43,STEEL,.58,.45,'body')
  for X in np.linspace(-20,-1,33):self.rd((X,-.62,-.97),(X,.62,-.97),.14,STEEL,.6,.42,'body',res=12)
  for y,z,col in [(2.8,1.1,TEAL),(3.05,1.1,GOLD),(2.8,1.42,RUST)]:self.rd((-20,y,z),(-2,y,z),.12,col,.3,.5,'body')
  for X in [-10,-14,-18]:
   for y in [-2.6,2.6]:self.bx(X,y,.18,.9,.25,.21,(.88,.88,.72),0,.35,'body')
  # hazard stripes on visible working deck
  for X in np.arange(-19.7,-8,.48):self.bx(X,-2.82,-2.62,.24,.08,.10,DARK,.2,.6,'body')
 def support(self):
  # new shotcrete section advances from behind machine; visible bolting and curved ribs
  for j in range(7):
   x=-3.0+j*1.45
   self.rg(x,x+1.40,4.79,4.96,(.66,.66,.62),0,.85,'support'+str(j),a0=-.94,a1=2.10,n=48)
   self.rg(x,x+.11,4.70,4.79,STEEL,.68,.42,'support'+str(j),a0=-.94,a1=2.10,n=44)
   for a in np.linspace(-.18,1.9,9):self.rd((x+.23,4.75*np.cos(a),4.75*np.sin(a)),(x+.23,5.08*np.cos(a),5.08*np.sin(a)),.072,STEEL,.6,.44,'support'+str(j),res=10)
  # permanent cast lining illustrated separately, not precast ring erector
  for j in range(10):
   x=-20+j*3.3;self.rg(x,x+3.25,4.45,4.72,(.72,.72,.69),0,.73,'lining'+str(j),a0=-.94,a1=2.10,n=64)
  for j in range(10):
   x=-24+j*4.8
   for y in [-.79,.79]:self.bx(x+2.39,y,-3.98,4.76,.14,.19,STEEL,.8,.26,'track'+str(j))
   for xx in np.arange(x+.3,x+4.8,.60):self.bx(xx,0,-4.22,.27,2.3,.22,CONC,0,.9,'track'+str(j))
  # formwork arch and construction carriage
  self.rg(-2.8,-.2,4.13,4.42,GOLD,.45,.42,'form',a0=-.94,a1=2.1,n=64)
  for x in [-2.7,-.35]:self.rg(x,x+.11,3.97,4.12,STEEL,.65,.45,'form',a0=-.94,a1=2.1,n=50)
  for y in [-2.8,2.8]:self.bx(-1.5,y,-3.4,3.2,.32,2.0,TEAL,.4,.6,'form')
 def muck(self):
  # individual irregular rock chips on belt, gravity-fed from cutterhead; dynamic glyphs
  n=360;self.seed=self.rng.random((n,5));p=v.vtkPolyData();self.chippts=v.vtkPoints();self.chippts.SetData(numpy_to_vtk(np.zeros((n,3),np.float32),deep=True));p.SetPoints(self.chippts);size=numpy_to_vtk((.08+.20*self.seed[:,3]).astype(np.float32),deep=True);size.SetName('size');p.GetPointData().AddArray(size);m=v.vtkGlyph3DMapper();m.SetInputData(p);m.SetSourceData(rockmesh((0,0,0),1,4));m.SetScaleArray('size');m.SetScaleModeToScaleByMagnitude();m.SetScalarVisibility(False);self.chips=v.vtkActor();self.chips.SetMapper(m);self.chips.GetProperty().SetColor(.42,.34,.25);self.chips.GetProperty().SetInterpolationToPBR();self.chips.GetProperty().SetRoughness(.94);self.r.AddActor(self.chips)
 def railway(self):
  for Y in [-.79,.79]:
   self.bx(0,Y,-3.98,50,.13,.19,STEEL,.85,.25);self.bx(0,Y,-3.86,50,.20,.065,(.67,.70,.71),.9,.22)
  for X in np.arange(-24.5,25,.62):self.bx(X,0,-4.22,.27,2.3,.22,CONC,0,.9)
  self.rd((-25,0,4.12),(25,0,4.12),.035,(.62,.39,.15),.8,.32)
  for X in np.arange(-24,25,5):self.rd((X,0,4.12),(X,0,4.72),.04,STEEL,.5,.5)
 def train(self):
  # stylized Swiss passenger train, tapered nose profile loft and carriages, windows, bogies
  for j in range(3):
   x=-j*7.3
   xs=[x-3.35,x+2.2,x+3.1,x+3.7] if j==0 else [x-3.35,x+3.35];rs=[1,1,.85,.50] if j==0 else [1,1];P=[]
   for X,r in zip(xs,rs):
    for a in np.linspace(0,2*np.pi,48,endpoint=False):P.append((X,1.20*r*np.sign(np.cos(a))*abs(np.cos(a))**.47,-2.28+1.34*r*np.sign(np.sin(a))*abs(np.sin(a))**.5))
   F=[]
   for k in range(len(xs)-1):
    for a in range(48):F.append([k*48+a,k*48+(a+1)%48,(k+1)*48+(a+1)%48,(k+1)*48+a])
   p=poly(P,F);nf=v.vtkPolyDataNormals();nf.SetInputData(p);nf.Update();self.add(nf.GetOutput(),(.83,.85,.84),.25,.35,'train')
   self.bx(x,0,-3.10,6.6,2.38,.22,(.72,.09,.10),.25,.40,'train')
   for Y in [-1.18,1.18]:
    for X in np.linspace(x-2.75,x+2.25,7):self.bx(X,Y,-1.97,.63,.05,.67,(.075,.15,.20),.38,.24,'train')
   for X in [x-2.2,x+2.2]:
    for Y in [-.82,.82]:self.rd((X,Y-.11,-3.55),(X,Y+.11,-3.55),.38,DARK,.35,.62,'train',res=24)
  self.bx(2.95,0,-1.75,.43,1.62,.56,(.07,.15,.20),.40,.22,'train')
  for Y in [-.54,.54]:self.bx(3.45,Y,-2.63,.18,.24,.17,(.98,.91,.68),0,.3,'train')
 def camera(self,pts,u):
  # V5.6 camera_path.py uses PCHIP on position, focus and FOV; same implementation on theme-specific keyframes
  tt=np.linspace(0,1,len(pts));P,F,A=zip(*pts);pos=PchipInterpolator(tt,P,axis=0)(u);foc=PchipInterpolator(tt,F,axis=0)(u);fov=float(PchipInterpolator(tt,A)(u));cam=self.r.GetActiveCamera();cam.ParallelProjectionOff();cam.SetPosition(*pos);cam.SetFocalPoint(*foc);cam.SetViewUp(0,0,1);cam.SetViewAngle(fov);self.r.ResetCameraClippingRange()
 def update(self,t):
  shot=int(min(11,t//5));u=np.clip((t-5*shot)/5,0,1)
  if self.mode=='mountain':
   for j in range(1):self.move('route'+str(j),-35+70*smooth(min(1,(t+2*j)/10)),visible=t<12)
  elif self.mode=='train':self.move('train',-14+31*smooth((t-50)/10))
  else:
   x=-1+5.1*smooth((t-10)/28); angle=-(t-10)*80;working=t<35
   # body and rotating cutterhead share global advance; face retreats with cut, chips constrained to excavation and conveyor
   self.move('head',x,rot=angle,visible=working);self.move('body',x,visible=working); self.move('gripper',-1+np.floor((x+1)/.80)*.80+.80*smooth(((x+1)% .80-.64)/.16),visible=working);self.move('face',x-3.9,visible=t<38)
   for j in range(7):self.move('support'+str(j),visible=(t>32+j*.9 and (-3+j*1.45+1.4)<x-1.0) or t>=40)
   for j in range(10):self.move('lining'+str(j),visible=t>40+j*.55)
   self.move('form',-12+13*smooth((t-40)/10),visible=40<=t<46)
   for j in range(10):self.move('track'+str(j),visible=t>45+j*.45)
   q=(self.seed[:,0]+t*.38)%1; xx=x-.25-19*q;y=(self.seed[:,1]-.5)*1.04;z=-.66+self.seed[:,2]*.22
   front=q<.08;xx[front]=x-.05-1.5*q[front]/.08; y[front]=(self.seed[front,1]-.5)*6*(1-q[front]/.08);z[front]=2.2*(1-q[front]/.08)-.65+(.3-self.seed[front,2])*1.2
   vtk_to_numpy(self.chippts.GetData())[:]=np.stack([xx,y,z],-1);self.chippts.GetData().Modified();self.chippts.Modified();self.chips.SetVisibility(working)
  self.camera(CAM[shot],u)

# Each shot deliberately composed for a vertical viewport. 5s each, continuous motion inside, intentional cuts between narrative scales.
CAM=[
 [((46,-105,67),(0,3,10),43),((22,-92,49),(0,0,9),43),((-11,-85,38),(0,0,8),43)],
 [((-11,-85,38),(0,0,8),43),((-25,-66,25),(-8,-3,3),40),((-34,-43,17),(-15,-4,1),40)],
 [((16,-27,13),(-1,0,-.4),42),((10,-19,9),(-1,0,-.2),39),((8,-15,5),(-1,0,0),38)],
 [((17,-15,9),(1,0,0),41),((17,-10,5),(1,0,0),40),((16,-7,3),(1,0,0),39)],
 [((14,-11,6),(2,0,1.0),39),((10,-7,3),(2.5,0,1.5),36),((11,-6,1.5),(3,0,.3),36)],
 [((8,-21,10),(-4,0,-.2),42),((3,-17,8),(-4,0,0),40),((-2,-16,5),(-3.5,0,-.3),39)],
 [((1,-19,10),(-8,0,-1),40),((-8,-14,8),(-9,0,-.7),37),((-16,-10,5),(-12,0,-.7),35)],
 [((3,-20,9),(-3,1,1),42),((2,-16,7),(-1,1,1.6),39),((5,-13,5),(1,1,1.6),38)],
 [((-2,-18,9),(-13,0,.3),41),((-2,-16,8),(-11,0,.5),39),((3,-15,6),(-7,0,.6),39)],
 [((-3,-16,9),(-8,1,.5),40),((2,-15,7),(-4,1,.4),38),((8,-15,5),(1,1,.0),39)],
 [((1,-22,10),(-12,0,-1.3),41),((7,-20,8),(-8,0,-1.5),40),((11,-20,7),(1,0,-1.7),40)],
 [((11,-20,7),(1,0,-1.7),40),((19,-23,9),(9,0,-1.6),42),((28,-30,13),(15,0,-1.4),43)]
]
def mode_for(i):return 'mountain' if i<2 else 'train' if i>=10 else 'construction'
def render(a,b,size=(1080,1920),still=False):
 shot=a//150;mode=mode_for(shot);s=Scene(mode,size);print('scene',shot,mode,'pieces',s.n_input,'actors',s.r.GetActors().GetNumberOfItems(),flush=True)
 if still:
  for i in range(a,b):Image.fromarray(s.frame(i/30)).save(D/f'preview_{i:04}.jpg',quality=93)
  return
 out=D/f'seg_{a:04}.mp4';tmp=out.with_suffix('.tmp.mp4');start=time.time();proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{size[0]}x{size[1]}','-r','30','-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)],stdin=subprocess.PIPE)
 for i in range(a,b):
  im=s.frame(i/30);assert im.shape==(size[1],size[0],3);proc.stdin.write(im.tobytes())
  if i%150 in (0,75,149):Image.fromarray(im).save(D/f'frame_{i:04}.jpg',quality=94)
 proc.stdin.close();assert proc.wait()==0;tmp.rename(out);subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(out),'-f','null','-'],check=True);print(json.dumps({'start':a,'end':b,'size':size,'pieces':s.n_input,'seconds':time.time()-start,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}),flush=True)
if __name__=='__main__':
 a,b=map(int,sys.argv[1:3]);render(a,b,(540,960) if 'preview' in sys.argv else (1080,1920),'still' in sys.argv)
