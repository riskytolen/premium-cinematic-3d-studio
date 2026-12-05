import os, sys, time, math, subprocess, argparse
os.environ.setdefault('VTK_DEFAULT_OPENGL_WINDOW','vtkEGLRenderWindow'); os.environ.setdefault('LP_NUM_THREADS','5')
import numpy as np, vtk
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy, numpy_to_vtkIdTypeArray
from scipy.interpolate import CubicSpline
from skimage.measure import marching_cubes
from PIL import Image
from pathlib import Path
D=Path(__file__).parent
P=argparse.ArgumentParser();P.add_argument('--shot',choices=['outer','section','plain'],default='outer');P.add_argument('--width',type=int,default=1080);P.add_argument('--height',type=int,default=1920);P.add_argument('--start',type=int,default=0);P.add_argument('--count',type=int,default=0);P.add_argument('--output',default='preview.png');A=P.parse_args()
ren=vtk.vtkRenderer();ren.SetBackground(.025,.035,.061);ren.SetBackground2(.115,.145,.19);ren.GradientBackgroundOn();ren.AutomaticLightCreationOff();win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.AddRenderer(ren);win.SetSize(A.width,A.height);win.SetMultiSamples(0);ren.SetUseFXAA(True)
if A.shot!='plain':
 ren.SetUseSSAO(True);ren.SetSSAORadius(.16);ren.SetSSAOBias(.008);ren.SetSSAOKernelSize(24);ren.SSAOBlurOn()
 def tex(a):
  a=np.ascontiguousarray(a);h,w,c=a.shape;d=vtk.vtkImageData();d.SetDimensions(w,h,1);d.GetPointData().SetScalars(numpy_to_vtk(a.reshape(-1,c),deep=True));t=vtk.vtkTexture();t.SetInputData(d);t.SetColorModeToDirectScalars();t.InterpolateOn();t.MipmapOn();return t
 y,x=np.mgrid[0:128,0:256];u=x/256;v=y/128;env=np.zeros((128,256,3),np.float32);env[:]=[.07,.085,.12]
 for cx,cy,sx,sy,i,col in [(.12,.67,.08,.15,1.3,[1,.83,.72]),(.55,.72,.11,.08,1.5,[.82,.93,1]),(.79,.55,.04,.20,2,[.55,.75,1])]:
  g=np.exp(-((np.minimum(abs(u-cx),1-abs(u-cx))/sx)**4+((v-cy)/sy)**4))*i;env+=g[...,None]*np.array(col)
 ren.SetEnvironmentTexture(tex(env));ren.UseImageBasedLightingOn()
for pos,c,i in [((-4,-5,7),(1,.87,.79),.90),((4,-3,2),(.72,.84,1),.40),((2,3,5),(.64,.81,1),1.35)]:
 l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,0);l.SetColor(*c);l.SetIntensity(i);ren.AddLight(l)
assembly=vtk.vtkAssembly();ren.AddActor(assembly);animated=[]
def poly(p,f):
 p=np.ascontiguousarray(p,np.float32);f=np.ascontiguousarray(f,np.int64);pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(p,deep=True));ca=vtk.vtkCellArray();ca.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(f)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(f.ravel(),deep=True));d=vtk.vtkPolyData();d.SetPoints(pts);d.SetPolys(ca);return d

def normals(d):
 n=vtk.vtkPolyDataNormals();n.SetInputData(d);n.SplittingOff();n.ConsistencyOn();n.AutoOrientNormalsOn();n.Update();return n.GetOutput()
def actor(d,col,rough=.45,metal=0,colors=None,animate=True):
 d=normals(d);m=vtk.vtkPolyDataMapper();m.SetInputData(d)
 if colors is not None:
  d.GetPointData().SetScalars(numpy_to_vtk(np.ascontiguousarray(colors,np.uint8),deep=True));m.SetColorModeToDirectScalars();m.SetScalarModeToUsePointData();m.ScalarVisibilityOn()
 else:m.ScalarVisibilityOff()
 a=vtk.vtkActor();a.SetMapper(m);p=a.GetProperty();p.SetInterpolationToPBR();p.SetColor(*col);p.SetMetallic(metal);p.SetRoughness(rough);p.SetBaseIOR(1.39);assembly.AddPart(a)
 if animate:animated.append((d,vtk_to_numpy(d.GetPoints().GetData()).copy(),vtk_to_numpy(d.GetPointData().GetNormals()).copy()))
 return a
# Implicit field, x positive is patient's left, y negative is anterior, z superior.
lo=np.array([-1.7,-1.3,-2.0]);hi=np.array([1.7,1.3,1.65]);step=.025
X,Y,Z=np.meshgrid(*[np.arange(l,h+step,step,dtype=np.float32) for l,h in zip(lo,hi)],indexing='ij')
def ell(x,y,z,c,r,angle=0):
 xx=x-c[0]; yy=y-c[1]; zz=z-c[2];co=np.cos(angle);si=np.sin(angle);u=co*xx-si*zz;w=si*xx+co*zz
 return (np.sqrt((u/r[0])**2+(yy/r[1])**2+(w/r[2])**2)-1)*min(r)
def smin(a,b,k):
 h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def outer(x,y,z,detail=True):
 a=ell(x,y,z,(.27,.02,-.44),(.86,.77,1.30),-.33);b=ell(x,y,z,(-.39,-.20,-.24),(.81,.77,.99),-.19);c=ell(x,y,z,(-.75,.03,.57),(.57,.63,.66),-.10);d=ell(x,y,z,(.57,.28,.67),(.62,.64,.59),.1)
 f=smin(smin(a,b,.28),smin(c,d,.19),.23)
 if detail:
  groove=np.exp(-((x-(.08+.29*(-z))) / .105)**2)*np.exp(-((y+.78)/.42)**2)*np.exp(-((z+.45)/1.05)**4)
  f+=.048*groove + .004*np.sin(18*x+9*z+2*np.sin(7*y))*np.sin(14*y-8*z+np.sin(9*x))+.002*np.sin(43*x+13*y+3*np.sin(8*z))*np.sin(38*z+2*np.sin(11*y))
 return f
F=outer(X,Y,Z,A.shot!='plain');section=A.shot=='section'
def cavities(x,y,z):
 # Simplified four chambers: thinner RV/RA, thick LV. Paths and septum are schematic.
 lv=ell(x,y,z,(.39,.02,-.49),(.47,.45,.91),-.32);rv=ell(x,y,z,(-.44,-.12,-.32),(.48,.50,.73),-.14);ra=ell(x,y,z,(-.73,.03,.58),(.39,.42,.39));la=ell(x,y,z,(.57,.27,.61),(.40,.42,.39))
 return np.minimum(np.minimum(lv,rv),np.minimum(ra,la))
if section:F=np.maximum(np.maximum(F,-cavities(X,Y,Z)),-Y+.015)
v,f,_,_=marching_cubes(F,0,spacing=(step,step,step));v+=lo;d=poly(v,f);x,y,z=v.T
base=np.array([.42,.075,.085]);grain=.019*np.sin(16*x+11*z+2*np.sin(7*y))*np.sin(19*y-4*z+np.sin(8*x))+.012*np.sin(54*x+33*y+3*np.sin(11*z))*np.cos(42*z-12*y+np.sin(7*x));variation=.055*np.sin(5*x-3*z+2*y)+.035*np.cos(9*z+4*y);rgb=base[None,:]+(grain+variation)[:,None]*np.array([1,.38,.31]);
if section:
 cut=np.abs(y-.015)<.018;inner=(np.abs(cavities(x,y,z))<.055)&~cut;rgb[cut]=np.array([.64,.24,.20])+grain[cut,None]*.6;rgb[inner]*=.75
actor(d,(.55,.14,.14),.31 if A.shot!='plain' else .62,colors=(np.clip(rgb,0,1)*255).astype(np.uint8) if A.shot!='plain' else None)
# Smooth variable-radius tube, ring-end walls where visible, spline tangents via parallel transport.
def path(controls,n=100):
 a=np.array(controls,float);t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))];t/=t[-1];return CubicSpline(t,a,axis=0,bc_type='natural')(np.linspace(0,1,n))
def tube(controls,radii,col,n=100,sides=24,hollow=False):
 q=path(controls,n);tt=np.gradient(q,axis=0);tt/=np.linalg.norm(tt,axis=1,keepdims=True);u=np.cross(tt[0],[0,1,0]);
 if np.linalg.norm(u)<.1:u=np.cross(tt[0],[1,0,0])
 u/=np.linalg.norm(u);frames=[]
 for tangent in tt:
  u=u-tangent*np.dot(u,tangent);u/=np.linalg.norm(u);frames.append((u.copy(),np.cross(tangent,u)))
 uv=np.array(frames);theta=np.arange(sides)*2*np.pi/sides;rad=np.interp(np.linspace(0,1,n),np.linspace(0,1,len(radii)),radii);direction=uv[:,0,None,:]*np.cos(theta)[None,:,None]+uv[:,1,None,:]*np.sin(theta)[None,:,None];pts=q[:,None,:]+rad[:,None,None]*direction;faces=[]
 for k in range(n-1):
  for j in range(sides):
   a=k*sides+j;b=k*sides+(j+1)%sides;c=b+sides;e=a+sides;faces.extend([(a,b,c),(a,c,e)])
 pts=pts.reshape(-1,3);faces=np.array(faces)
 if hollow:
  inner=(q[:,None,:]+(rad*.75)[:,None,None]*direction).reshape(-1,3);off=len(pts);fs=[faces,faces[:,::-1]+off];ends=[]
  for k in (0,n-1):
   for j in range(sides):
    a=k*sides+j;b=k*sides+(j+1)%sides;ends.extend([(a,b,b+off),(a,b+off,a+off)])
  pts=np.vstack([pts,inner]);faces=np.vstack([*fs,ends])
 actor(poly(pts,faces),col,.31 if hollow else .36)
# Anatomically motivated major vessels. Anatomical completeness not claimed.
red=(.50,.075,.065);dark=(.34,.038,.055);ven=(.27,.065,.105)
tube([(.25,.34,.53),(.24,.36,1.32),(.25,.36,1.83),(.56,.37,2.13),(1.03,.45,2.12),(1.32,.55,1.75),(1.34,.68,1.35)],[.31,.34,.31,.29],red,hollow=True,sides=40)
for a,b,r in [((.48,.37,2.05),(.32,.36,2.76),.135),((.78,.40,2.12),(.81,.46,2.79),.105),((1.03,.47,2.06),(1.24,.62,2.65),.105)]:tube([a,((a[0]+b[0])/2,a[1],(a[2]+b[2])/2),b],[r*1.13,r],red,hollow=True,n=50)
tube([(-.84,.19,1.04 if section else .50),(-.96,.18,1.25),(-.95,.20,2.25)],[.29,.25,.25],ven,hollow=True,sides=36)
tube([(-.86,.30,.25),(-.93,.45,-.25),(-.92,.55,-1.12)],[.26,.24],ven,hollow=True,sides=36)
tube([(-.14,-.37,1.13 if section else .48),(-.20,-.39,1.33 if section else 1.15),(-.10,-.34,1.67),(.35,-.16,1.82),(.94,.02,1.64),(1.53,.08,1.48)],[.31,.30,.25,.20],ven,hollow=True,sides=36)
tube([(-.08,-.31,1.63),(-.51,-.08,1.73),(-1.23,.20,1.63),(-1.62,.33,1.52)],[.23,.19,.17],ven,hollow=True,sides=32)
for z0 in (.65,1.02):tube([(.63,.48,z0),(1.15,.68,z0+.15),(1.63,.70,z0+.15)],[.18,.15],dark,hollow=True,n=55)
# Coronary vessels follow the surface via numerical front-surface intersection.
def front(x,z):
 yy=np.linspace(-1.25,.25,180);f=outer(x,yy,z,True);ind=np.flatnonzero(f<0)
 if len(ind) and ind[0]>0:
  j=ind[0];return yy[j-1]+(yy[j]-yy[j-1])*f[j-1]/(f[j-1]-f[j])
 return yy[ind[0]] if len(ind) else -.2
def coronary(coords,rads,col):
 q=path([(x,0,z) for x,z in coords],75);pts=[(x,front(x,z)-.025,z) for x,_,z in q];tube(pts,rads,col,n=95,sides=14)
if not section and A.shot!='plain':
 coronary([(.20,.88),(.03,.57),(.02,.20),(.19,-.30),(.39,-.80),(.65,-1.42)],[.065,.052,.041,.025,.012],(.62,.15,.10))
 coronary([(.02,.22),(-.33,.07),(-.58,-.24),(-.78,-.59)],[.045,.034,.016],(.58,.12,.09))
 coronary([(.18,-.32),(.48,-.18),(.83,-.43),(.97,-.65)],[.033,.022,.011],(.60,.12,.08))
 coronary([(-.13,.68),(-.43,.50),(-.77,.43),(-1.09,.12),(-1.00,-.30)],[.056,.041,.027,.013],(.62,.14,.08))
 coronary([(-.53,.44),(-.65,.12),(-.76,-.26)],[.032,.021,.01],(.59,.13,.09))
 coronary([(.20,.52),(.46,.43),(.80,.43),(1.03,.15)],[.043,.025,.012],(.57,.11,.08))
# Section particles: schematic chamber flow in open section, oxygenation-coded tones of red.
particles=[]
if section:
 sphere=vtk.vtkSphereSource();sphere.SetRadius(.045);sphere.SetThetaResolution(12);sphere.SetPhiResolution(8);sphere.Update()
 for controls,col in [([(-.66,-.10,.60),(-.79,-.10,.49),(-.78,-.10,.68),(-.66,-.10,.74),(-.66,-.10,.60)],(.55,.08,.12)), ([(.47,.04,.66),(.64,.04,.54),(.69,.04,.72),(.47,.04,.77),(.47,.04,.66)],(.88,.13,.09)), ([(-.48,-.10,.03),(-.65,-.10,-.35),(-.48,-.10,-.82),(-.25,-.10,-.44),(-.48,-.10,.03)],(.55,.08,.12)), ([(.35,-.10,.12),(.18,-.10,-.42),(.57,-.10,-1.08),(.72,-.10,-.61),(.35,-.10,.12)],(.88,.13,.09))]:
  q=path(controls,200)
  for i in range(7):
   a=actor(sphere.GetOutput(),col,.31,animate=False);a.SetScale(1,.40,1);particles.append((a,q,i/7))
cam=ren.GetActiveCamera();cam.SetViewUp(0,0,1)
def state(t):
 phase=(t*1.2)%1;beat=np.exp(-((phase-.19)/.13)**2);atr=np.exp(-((phase-.84)/.10)**2);s=0.075*beat
 # Smooth nonuniform regional deformation, anchored near base; twist small and strongest at apex.
 for d,p,n in animated:
  w=np.clip((1.1-p[:,2])/2.5,0,1);th=.075*beat*w;co=np.cos(th);si=np.sin(th);scale=1-s*w-.025*atr*(1-w);q=p.copy();q[:,0]=(p[:,0]*co-p[:,1]*si)*scale;q[:,1]=(p[:,0]*si+p[:,1]*co)*scale;q[:,2]=p[:,2]+.11*beat*w
  vtk_to_numpy(d.GetPoints().GetData())[:]=q;d.GetPoints().GetData().Modified();d.GetPoints().Modified();nn=vtk_to_numpy(d.GetPointData().GetNormals());nn[:,0]=n[:,0]*co-n[:,1]*si;nn[:,1]=n[:,0]*si+n[:,1]*co;nn[:,2]=n[:,2];d.GetPointData().GetNormals().Modified();d.Modified()
 for a,q,p in particles:
  u=(p+t*.62)%1;pos=q[int(u*(len(q)-1))].copy();w=np.clip((1.1-pos[2])/2.5,0,1);th=.075*beat*w;sc=1-s*w-.025*atr*(1-w);xx,yy=pos[:2];pos[0]=(xx*np.cos(th)-yy*np.sin(th))*sc;pos[1]=(xx*np.sin(th)+yy*np.cos(th))*sc;pos[2]+=.11*beat*w;a.SetPosition(*pos)
 ang= .18+ .17*np.sin(t*1.4) if not section else .015+.06*np.sin(t*1.2);dist=11.15-.35*np.sin(t*.9);cam.SetPosition(dist*np.sin(ang),-dist*np.cos(ang),2.15 if not section else 1.55);cam.SetFocalPoint(0,0,.48);cam.SetViewAngle(35);ren.ResetCameraClippingRange()
w=vtk.vtkWindowToImageFilter();w.SetInput(win);w.SetInputBufferTypeToRGB();w.ReadFrontBufferOff();w.ShouldRerenderOff()
def capture(t):
 state(t);win.Render();w.Modified();w.Update();return vtk_to_numpy(w.GetOutput().GetPointData().GetScalars()).reshape(A.height,A.width,3)[::-1].copy()
if not A.count:
 im=capture(A.start/30);Image.fromarray(im).save(D/A.output);print('preview',A.shot,'vertices',sum(len(p) for _,p,_ in animated),flush=True);(D/'backend.txt').write_text(win.ReportCapabilities());sys.exit()
cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{A.width}x{A.height}','-r','30','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(D/A.output)];proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);start=time.perf_counter()
for i in range(A.start,A.start+A.count):
 proc.stdin.write(capture(i/30).tobytes());
 if (i-A.start)%10==0:print(A.shot,i,round(time.perf_counter()-start,2),flush=True)
proc.stdin.close();assert proc.wait()==0;print('done',time.perf_counter()-start,flush=True)
