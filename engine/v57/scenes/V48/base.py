import os,sys,time,subprocess
os.environ.setdefault('VTK_DEFAULT_OPENGL_WINDOW','vtkEGLRenderWindow');os.environ.setdefault('LP_NUM_THREADS','5')
import vtk,numpy as np
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
from PIL import Image
from scipy.ndimage import gaussian_filter
from pathlib import Path
D=Path(__file__).parent
rng=np.random.default_rng(82)
def texture(a,srgb=False):
 a=np.ascontiguousarray(a);h,w,c=a.shape;im=vtk.vtkImageData();im.SetDimensions(w,h,1);im.GetPointData().SetScalars(numpy_to_vtk(a.reshape(-1,c),deep=True));t=vtk.vtkTexture();t.SetInputData(im);t.SetColorModeToDirectScalars();t.InterpolateOn();t.MipmapOn();t.SetUseSRGBColorSpace(srgb);return t
n=rng.normal(size=(256,256));st=gaussian_filter(n,(.5,8));st/=st.std();f=.045*st+.02*n
metal=texture((np.clip((.85+f)[...,None]*np.array([.97,1,1.02]),0,1)*255).astype('uint8'),True)
orm=texture((np.stack([np.ones_like(f),np.clip(.32+f*1.2,.17,.5),np.full_like(f,.95)],-1)*255).astype('uint8'))
ny,nx=np.gradient(gaussian_filter(n,1));nn=np.stack([-nx*.35,-ny*.35,np.ones_like(n)],-1);nn/=np.linalg.norm(nn,axis=-1,keepdims=True);normal=texture(((nn*.5+.5)*255).astype('uint8'))
floor=texture((np.clip((.36+.05*n+.15*gaussian_filter(n,5))[...,None]*np.array([.85,.95,1]),0,1)*255).astype('uint8'),True)
y,x=np.mgrid[0:128,0:256];U=x/256;V=y/128;env=np.zeros((128,256,3),np.float32);env[:]=[.12,.15,.2]
for cx,cy,sx,sy,I,col in [(.12,.62,.05,.16,3,[1,.88,.72]),(.55,.72,.09,.07,4,[.75,.88,1]),(.79,.55,.022,.20,2,[.5,.75,1])]:
 g=np.exp(-((np.minimum(abs(U-cx),1-abs(U-cx))/sx)**4+((V-cy)/sy)**4))*I;env+=g[...,None]*np.array(col)
ENV=texture((np.clip(env/2.1,0,1)*255).astype("uint8"))
def ring(n,r,inner,h,tooth=True):
 a=[];rs=[]
 for i in range(n):
  for f,d in ([(0,-.10),(.18,-.10),(.34,.09),(.66,.09),(.82,-.10)] if tooth else [(0,0)]):a.append((i+f)*2*np.pi/n);rs.append(r+d)
 m=len(a);points=[];uv=[];faces=[]
 for z,off,inside in [(-h/2,-.025,0),(-h/2+.025,0,0),(h/2-.025,0,0),(h/2,-.025,0),(h/2,0,1),(-h/2,0,1)]:
  for ang,rr in zip(a,rs):
   rad=inner if inside else rr+off;x,y=rad*np.cos(ang),rad*np.sin(ang);points.append((x,y,z));uv.append((.5+x/(2*r+.3),.5+y/(2*r+.3)))
 for j in range(6):
  for i in range(m):
   q=(i+1)%m;k=(j+1)%6;faces.append((j*m+i,j*m+q,k*m+q,k*m+i))
 p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.array(points,np.float32),deep=True));c=vtk.vtkCellArray()
 for face in faces:
  c.InsertNextCell(4)
  for i in face:c.InsertCellPoint(i)
 d=vtk.vtkPolyData();d.SetPoints(p);d.SetPolys(c);d.GetPointData().SetTCoords(numpy_to_vtk(np.array(uv,np.float32),deep=True));norm=vtk.vtkPolyDataNormals();norm.SetInputData(d);norm.SetFeatureAngle(35);norm.ConsistencyOn();norm.Update();return norm.GetOutput()
def cube(a,b,c):
 s=vtk.vtkCubeSource();s.SetXLength(a);s.SetYLength(b);s.SetZLength(c);s.Update();return s.GetOutput()
def cyl(r,h,n=48):
 s=vtk.vtkCylinderSource();s.SetRadius(r);s.SetHeight(h);s.SetResolution(n);tr=vtk.vtkTransform();tr.RotateX(90);f=vtk.vtkTransformPolyDataFilter();f.SetTransform(tr);f.SetInputConnection(s.GetOutputPort());f.Update();return f.GetOutput()
ren=vtk.vtkRenderer();ren.SetBackground(.025,.04,.065);ren.SetBackground2(.09,.13,.18);ren.GradientBackgroundOn();ren.AutomaticLightCreationOff();win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.AddRenderer(ren);win.SetMultiSamples(0);scene=[]
def add(d,col,m,r,pos=(0,0,0),kind=None,g=None):
 mapper=vtk.vtkPolyDataMapper();mapper.SetInputData(d);a=vtk.vtkActor();a.SetMapper(mapper);a.SetPosition(*pos);p=a.GetProperty();p.SetInterpolationToPBR();p.SetColor(*col);p.SetMetallic(m);p.SetRoughness(r);scene.append((a,kind));(g.AddPart(a) if g else ren.AddActor(a));return a
plane=vtk.vtkPlaneSource();plane.SetOrigin(-14,-14,-.22);plane.SetPoint1(14,-14,-.22);plane.SetPoint2(-14,14,-.22);plane.Update();add(plane.GetOutput(),(.4,.43,.47),0,.9,kind='floor')
add(cube(3.7,5.65,.36),(.16,.20,.24),.65,.42);add(cube(3.5,5.45,.12),(.24,.3,.36),.7,.4,(0,0,.24))
for sx in [-1,1]:
 add(cube(.12,5.25,.15),(.12,.18,.24),.65,.42,(sx*1.55,0,.37))
 for yy in np.linspace(-2.4,2.4,8):add(cyl(.085,.08,6),(.58,.62,.65),.8,.28,(sx*1.55,yy,.48))
gears=[]
for nt,r,yy,col in [(26,1.30,-1.0,(.78,.82,.86)),(18,.90,1.20,(.9,.59,.27))]:
 add(cyl(.49,.20),(.16,.20,.24),.75,.34,(0,yy,.42));add(ring(64,.43,.3,.08,False),(.6,.64,.68),.8,.32,(0,yy,.55));add(cyl(.18,.8),(.63,.67,.7),.82,.27,(0,yy,.78))
 for j in range(6):
  a=j*np.pi/3;add(cyl(.06,.07,6),(.54,.58,.61),.7,.25,(.4*np.cos(a),yy+.4*np.sin(a),.55))
 g=vtk.vtkAssembly();g.SetPosition(0,yy,.91);ren.AddActor(g);gears.append(g);inner=r*.68
 add(ring(nt,r,inner,.32),col,.9,.31,kind='metal',g=g);add(ring(72,inner+.05,inner-.045,.08,False),col,.88,.31,(0,0,.20),'metal',g);add(cyl(r*.3,.38),col,.85,.31,g=g)
 for j in range(6):
  a=j*np.pi/3;l=inner-r*.24;dist=r*.24+l/2;part=add(cube(l+.08,r*.19,.22),col,.87,.35,(dist*np.cos(a),dist*np.sin(a),0),g=g);part.SetOrientation(0,0,j*60);add(cyl(.065,.065,6),(.18,.22,.26),.8,.3,(r*.23*np.cos(a),r*.23*np.sin(a),.24),g=g)
 add(cyl(.13,.15,6),(.65,.69,.72),.8,.25,(0,0,.36),g=g)
for xx in [-1.2,1.2]:
 for yy in [-2.2,2.2]:add(cyl(.17,.1),(.33,.36,.39),.8,.36,(xx,yy,.35));add(cyl(.11,.14,6),(.62,.66,.7),.8,.25,(xx,yy,.44))
def style(adv):
 ren.RemoveAllLights();ren.SetUseSSAO(adv);ren.SetUseFXAA(adv)
 if adv:ren.SetEnvironmentTexture(ENV);ren.UseImageBasedLightingOn();ren.SetSSAORadius(.42);ren.SetSSAOBias(.012);ren.SetSSAOKernelSize(32);ren.SSAOBlurOn()
 else:ren.UseImageBasedLightingOff()
 for pos,col,I in ([((3,-4,7),(1,.91,.80),.78),((-4,3,5),(.70,.82,1),.60),((0,5,3),(.8,.9,1),.42)] if adv else [((3,-4,7),(1,1,1),.55),((-4,3,5),(1,1,1),.32)]):
  l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,0);l.SetColor(*col);l.SetIntensity(I);ren.AddLight(l)
 for a,k in scene:
  p=a.GetProperty();p.RemoveAllTextures()
  if adv and k=='metal':p.SetBaseColorTexture(metal);p.SetORMTexture(orm);p.SetNormalTexture(normal)
  if adv and k=='floor':p.SetBaseColorTexture(floor)
def state(t):
 theta=100*t;gears[0].SetOrientation(0,0,theta);gears[1].SetOrientation(0,0,-theta*26/18+10);a=.29+.09*np.sin(t*.85);d=12.6-.45*np.sin(np.pi*min(t/6,1));cam=ren.GetActiveCamera();cam.SetPosition(d*np.sin(a),-d*np.cos(a)*.59,d*.83);cam.SetFocalPoint(0,.1,.45);cam.SetViewUp(0,0,1);cam.SetViewAngle(37);ren.ResetCameraClippingRange()
def capture():
 win.Render();w=vtk.vtkWindowToImageFilter();w.SetInput(win);w.ReadFrontBufferOff();w.ShouldRerenderOff();w.Update();im=w.GetOutput();W,H,_=im.GetDimensions();return vtk_to_numpy(im.GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy()
def grade(im):
 h,w=im.shape[:2];yy,xx=np.mgrid[-1:1:complex(h),-1:1:complex(w)];v=np.clip(1-.10*(xx*xx+yy*yy),.8,1);return np.clip(im*v[...,None],0,255).astype('uint8')
if __name__=='__main__':
 win.SetSize(540,960);state(1.2)
 if sys.argv[1]=='test':
  for adv in [False,True]:
   style(adv);capture();s=time.perf_counter();im=capture();print('ADV',adv,'seconds',time.perf_counter()-s,flush=True);Image.fromarray(grade(im) if adv else im).save(D/('Advanced.png' if adv else 'Baseline.png'))
  (D/'backend.txt').write_text(win.ReportCapabilities());sys.exit()
 W,H=map(int,sys.argv[2:4]);win.SetSize(W,H);style(True);state(0);capture();fps=30;dur=6
 p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'VTK_V4_Benchmark.mp4')],stdin=subprocess.PIPE);s=time.perf_counter()
 for i in range(fps*dur):
  state(i/fps);p.stdin.write(grade(capture()).tobytes());
  if i%30==0:print(i,round(time.perf_counter()-s,1),flush=True)
 p.stdin.close();assert p.wait()==0
