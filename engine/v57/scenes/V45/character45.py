import os, sys, math, time, subprocess, json
os.environ.setdefault('VTK_DEFAULT_OPENGL_WINDOW','vtkEGLRenderWindow')
os.environ.setdefault('LP_NUM_THREADS','5')
import vtk, numpy as np
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from scipy.ndimage import gaussian_filter
from PIL import Image
from pathlib import Path
D=Path(__file__).parent
ren=vtk.vtkRenderer(); ren.SetBackground(.035,.055,.075); ren.SetBackground2(.12,.17,.22); ren.GradientBackgroundOn(); ren.AutomaticLightCreationOff()
win=vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetMultiSamples(0); win.AddRenderer(ren)
ren.SetUseFXAA(True); ren.SetUseSSAO(True); ren.SetSSAORadius(.18); ren.SetSSAOBias(.007); ren.SetSSAOKernelSize(32); ren.SSAOBlurOn()
# Synthetic float environment, not photographic HDRI.
y,x=np.mgrid[0:128,0:256];u=x/256;v=y/128;env=np.zeros((128,256,3),np.float32);env[:]=[.12,.15,.20]
for cx,cy,sx,sy,I,col in [(.16,.65,.06,.12,2.2,[1,.91,.78]),(.55,.75,.09,.08,2.7,[.75,.86,1]),(.80,.56,.035,.19,1.8,[.55,.76,1])]:
 g=np.exp(-((np.minimum(abs(u-cx),1-abs(u-cx))/sx)**4+((v-cy)/sy)**4))*I;env+=g[...,None]*np.array(col)
def tex(a,srgb=False):
 a=np.ascontiguousarray(a);h,w,c=a.shape;im=vtk.vtkImageData();im.SetDimensions(w,h,1);im.GetPointData().SetScalars(numpy_to_vtk(a.reshape(-1,c),deep=True));t=vtk.vtkTexture();t.SetInputData(im);t.SetColorModeToDirectScalars();t.InterpolateOn();t.MipmapOn();t.SetUseSRGBColorSpace(srgb);return t
ENV=tex(env);ren.SetEnvironmentTexture(ENV);ren.UseImageBasedLightingOn()
for pos,col,I in [((4,-4,6),(1,.91,.78),1.12),((-2,3,4),(.72,.85,1),.55),((-4,-1,3),(.55,.78,1),.65)]:
 l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,1);l.SetColor(*col);l.SetIntensity(I);ren.AddLight(l)
# Materials
navy=(.065,.115,.18);dark=(.028,.04,.055);orange=(.95,.29,.055);reflect=(.65,.72,.73);skin=(.67,.40,.27);white=(.88,.91,.93);steel=(.29,.36,.42)
root=vtk.vtkAssembly();ren.AddActor(root);torso=vtk.vtkAssembly();root.AddPart(torso);head=vtk.vtkAssembly();root.AddPart(head)
allchar=[];details=[]
def actor(data,col,rough=.65,metal=0,pos=(0,0,0),g=None,detail=False,scalar=False):
 m=vtk.vtkPolyDataMapper();m.SetInputData(data);m.SetScalarVisibility(scalar)
 if scalar:m.SetScalarModeToUseCellData();m.SetColorModeToDirectScalars()
 a=vtk.vtkActor();a.SetMapper(m);a.SetPosition(*pos);p=a.GetProperty();p.SetInterpolationToPBR();p.SetColor(*col);p.SetRoughness(rough);p.SetMetallic(metal);(g.AddPart(a) if g else ren.AddActor(a))
 if g:allchar.append(a)
 if detail:details.append(a)
 return a
def cube(dim):
 s=vtk.vtkCubeSource();s.SetXLength(dim[0]);s.SetYLength(dim[1]);s.SetZLength(dim[2]);s.Update();return s.GetOutput()
def sphere(scale,res=32):
 s=vtk.vtkSphereSource();s.SetRadius(1);s.SetThetaResolution(res);s.SetPhiResolution(res);s.Update();tr=vtk.vtkTransform();tr.Scale(*scale);f=vtk.vtkTransformPolyDataFilter();f.SetTransform(tr);f.SetInputConnection(s.GetOutputPort());f.Update();return f.GetOutput()
def ell(pos,scale,col,g=None,rough=.65,metal=0,detail=False):return actor(sphere(scale),col,rough,metal,pos,g,detail)
def box(pos,dim,col,g=None,rough=.65,metal=0,detail=False):return actor(cube(dim),col,rough,metal,pos,g,detail)
def tube(points,r,col,g=None,rough=.6,metal=0,detail=False):
 p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.asarray(points,np.float32),deep=True));line=vtk.vtkCellArray();line.InsertNextCell(len(points));[line.InsertCellPoint(i) for i in range(len(points))];d=vtk.vtkPolyData();d.SetPoints(p);d.SetLines(line);f=vtk.vtkTubeFilter();f.SetInputData(d);f.SetRadius(r);f.SetNumberOfSides(12);f.CappingOn();f.Update();return actor(f.GetOutput(),col,rough,metal,g=g,detail=detail)
# Closed tailored lofts, with ring-by-ring garment coloration. Static connectivity, dynamic vertices.
N=40
class Loft:
 def __init__(self,nrings,col,g,rough=.72,colors=None,detail=False):
  self.nr=nrings;self.n=N;self.pts=np.zeros((nrings*N+2,3),np.float32);self.v=vtk.vtkPoints();self.v.SetData(numpy_to_vtk(self.pts,deep=False));self.d=vtk.vtkPolyData();self.d.SetPoints(self.v);cells=vtk.vtkCellArray();rgb=[]
  for j in range(nrings-1):
   for i in range(N):
    k=(i+1)%N;cells.InsertNextCell(4);[cells.InsertCellPoint(q) for q in (j*N+i,j*N+k,(j+1)*N+k,(j+1)*N+i)];rgb.append(colors[j] if colors else col)
  for i in range(N):
   k=(i+1)%N
   for tri in [(nrings*N,k,i),(nrings*N+1,(nrings-1)*N+i,(nrings-1)*N+k)]:
    cells.InsertNextCell(3);[cells.InsertCellPoint(q) for q in tri];rgb.append(col)
  self.d.SetPolys(cells);self.d.GetCellData().SetScalars(numpy_to_vtk((np.asarray(rgb)*255).astype(np.uint8),deep=True));self.norm=vtk.vtkPolyDataNormals();self.norm.SetInputData(self.d);self.norm.SplittingOff();self.norm.ConsistencyOn();self.norm.AutoOrientNormalsOn();self.norm.ComputePointNormalsOn();self.norm.Update();self.a=actor(self.norm.GetOutput(),col,rough,0,g=g,detail=detail,scalar=True);self.a.GetMapper().SetInputConnection(self.norm.GetOutputPort())
 def update(self,centers,radii,wrinkle=0,phase=0):
  centers=np.asarray(centers);radii=np.asarray(radii);theta=np.arange(N)*2*np.pi/N;rr=np.arange(self.nr)/(self.nr-1)
  for j in range(self.nr):
   t=centers[min(j+1,self.nr-1)]-centers[max(j-1,0)];t=t/np.linalg.norm(t);ref=np.array([0.,1.,0.]);u=ref-t*np.dot(ref,t);u/=np.linalg.norm(u);v=np.cross(u,t);# u lateral, v roughly depth
   w=1+wrinkle*np.sin(2*np.pi*rr[j]*5+1.5*np.cos(theta)+phase)*np.sin(np.pi*rr[j])
   self.pts[j*N:(j+1)*N]=centers[j]+(np.cos(theta)*radii[j,0]*w)[:,None]*u+(np.sin(theta)*radii[j,1]*w)[:,None]*v
  self.pts[-2:]=[centers[0],centers[-1]];self.v.GetData().Modified();self.v.Modified();self.d.Modified()
# body from pelvis to shoulders, no primitive cylinder torso.
z=np.array([.87,.90,.94,.99,1.04,1.10,1.16,1.22,1.28,1.34,1.39,1.43,1.46,1.48]);ys=[.11,.16,.175,.175,.16,.155,.165,.18,.195,.215,.215,.19,.13,.074];xs=[.07,.11,.122,.117,.105,.10,.11,.125,.13,.13,.115,.09,.065,.05]
body=Loft(len(z),navy,torso,colors=[navy if zz<1.02 else orange if zz<1.39 else navy for zz in z[:-1]]);body.update(np.c_[np.zeros_like(z),np.zeros_like(z),z],np.c_[ys,xs],.015)
# Vest panels and reflective bands follow torso silhouette, with front gap/zipper.
def torso_curve(zz,start,end,rad=.004):
 yy=np.interp(zz,z,ys)+.004;xx=np.interp(zz,z,xs)+.004;angles=np.linspace(start,end,42);return np.c_[xx*np.cos(angles),yy*np.sin(angles),np.full(42,zz)]
for zz in [1.075,1.098,1.121]:tube(torso_curve(zz,0,2*np.pi),.009,reflect,torso,detail=True)
for side in [-1,1]:
 pts=[]
 for zz in np.linspace(1.12,1.40,22):
  yy=side*np.interp(zz,z,ys)*.53;xx=np.interp(zz,z,xs)*np.sqrt(1-(yy/np.interp(zz,z,ys))**2)+.004;pts.append((xx,yy,zz))
 tube(pts,.012,reflect,torso,detail=True)
 # chest pocket with seam and flap
 ell((.127,side*.102,1.30),(.011,.044,.052),(.78,.18,.035),torso,detail=True);box((.135,side*.102,1.326),(.013,.085,.014),dark,torso,detail=True)
# zipper line and tab, belt buckle
pts=[(np.interp(zz,z,xs)+.006,0,zz) for zz in np.linspace(1.04,1.385,28)];tube(pts,.004,dark,torso,detail=True);box((.137,0,1.24),(.008,.017,.023),steel,torso,metal=.5,detail=True)
tube(torso_curve(.99,0,2*np.pi),.018,dark,torso,detail=True);box((.132,0,.99),(.025,.05,.035),steel,torso,metal=.6,detail=True)
# head sculpt: asymmetric depth profile (face +x), ears, nose, eyes/eyebrows, helmet.
# all head parts local to neck anchor z=1.49
hz=np.array([.045,.055,.075,.105,.135,.165,.195,.225,.25,.27,.285,.295]);hy=[.035,.05,.067,.082,.087,.091,.09,.086,.077,.059,.035,.005];hx=[.035,.052,.068,.082,.088,.09,.092,.09,.083,.065,.04,.006];hc=[.01,.017,.02,.012,.006,0,-.007,-.012,-.013,-.015,-.014,-.013]
face=Loft(len(hz),skin,head,.72);face.update(np.c_[hc,np.zeros_like(hz),hz],np.c_[hy,hx])
ell((0,0,.025),(.046,.048,.065),skin,head)
for s in [-1,1]:
 ell((-.003,s*.087,.135),(.026,.018,.038),skin,head,detail=True);ell((.004,s*.098,.138),(.013,.006,.019),(.45,.23,.17),head,detail=True)
 # almond eyes recessed, iris and eyebrows (stylized)
 ell((.073,s*.039,.172),(.011,.025,.012),(.24,.12,.085),head,detail=True);ell((.079,s*.039,.172),(.008,.019,.008),(.84,.83,.78),head,detail=True);ell((.086,s*.038,.172),(.006,.009,.009),(.12,.085,.048),head,detail=True);ell((.091,s*.038,.173),(.003,.004,.004),dark,head,detail=True)
 tube([(.077,s*.018,.191),(.081,s*.038,.196),(.073,s*.060,.192)],.005,(.13,.075,.045),head,detail=True)
ell((.091,0,.145),(.027,.019,.028),skin,head,detail=True);ell((.109,0,.132),(.013,.025,.012),skin,head,detail=True)
tube([(.090,-.025,.101),(.097,0,.098),(.090,.025,.101)],.0035,(.35,.15,.12),head,detail=True)
# Helmet hemispheric closed shell loft, brim and molded ribs.
zh=np.array([.214,.221,.235,.251,.274,.296,.315,.326,.33]);yr=[.103,.112,.11,.105,.097,.082,.06,.035,.005];xr=[.115,.123,.122,.115,.103,.086,.06,.035,.005];hc2=[-.008]*len(zh)
hat=Loft(len(zh),white,head,.32);hat.update(np.c_[hc2,np.zeros_like(zh),zh],np.c_[yr,xr]);
ell((.032,0,.217),(.153,.114,.010),white,head,rough=.38,detail=True)
for sy in [-.033,.033]:tube([(-.106,sy,.247),(-.07,sy,.298),(-.025,sy,.326),(.028,sy,.319),(.075,sy,.286)],.004,(.75,.79,.82),head,detail=True)
# Chin strap.
for s in [-1,1]:tube([(-.035,s*.100,.219),(.01,s*.091,.13),(.046,s*.057,.068)],.005,dark,head,detail=True)
# Limbs: flexible mesh ring profiles, continuous knee and elbow geometry.
# ring coordinate from joint A to B to C. Densify and round bend with tangent blend.
fractions=np.array([0,.07,.16,.27,.39,.47,.50,.53,.60,.70,.82,.92,1.])
leg_r=np.array([[.092,.10],[.095,.102],[.089,.096],[.082,.091],[.071,.077],[.060,.066],[.060,.066],[.059,.066],[.068,.075],[.067,.077],[.052,.059],[.043,.05],[.041,.046]])
arm_r=np.array([[.059,.059],[.076,.076],[.071,.073],[.065,.066],[.054,.055],[.048,.049],[.048,.049],[.048,.048],[.055,.056],[.052,.051],[.043,.044],[.034,.036],[.032,.034]])
def joint_centers(a,b,c):
 f=fractions;return np.array([a+(b-a)*(q*2) if q<=.5 else b+(c-b)*((q-.5)*2) for q in f])
legs=[];arms=[];feet=[];hands=[]
for side in [-1,1]:
 legs.append(Loft(len(fractions),navy,root,.78,colors=[reflect if i in (9,10) else navy for i in range(len(fractions)-1)]));arms.append(Loft(len(fractions),navy,root,.75,colors=[orange if i<3 else reflect if i in (8,9) else navy for i in range(len(fractions)-1)]))
 foot=vtk.vtkAssembly();root.AddPart(foot);feet.append(foot)
 # footwear geometry, separate rubber sole, heel, toe cap, laces
 ell((.055,0,-.085),(.142,.070,.052),dark,foot,rough=.65);ell((.008,0,-.025),(.076,.063,.10),(.12,.105,.085),foot);ell((.09,0,-.061),(.096,.066,.055),(.13,.12,.10),foot);ell((.06,0,-.123),(.149,.072,.017),(.035,.038,.042),foot,detail=True)
 for i in range(4):tube([(.035+i*.017,-.035,-.023-i*.004),(.038+i*.017,.035,-.023-i*.004)],.004,steel,foot,detail=True)
 for i in range(5):box((-.045+i*.044,0,-.133),(.022,.132,.008),dark,foot,detail=True)
 hand=vtk.vtkAssembly();root.AddPart(hand);hands.append(hand);ell((0,0,-.038),(.040,.037,.062),dark,hand,rough=.8);ell((.020,-side*.030,-.031),(.021,.019,.036),dark,hand,detail=True)
 for i in range(4):ell((.002,(-.024+i*.016),-.078),(.024,.010,.024),dark,hand,detail=True)
# industrial environment: corridor floor, support beams, railing, pipework, overhead lights
box((1.5,0,-.13),(13,5,.25),(.18,.23,.28),rough=.72,metal=.2)
for X in np.arange(-4.8,7.8,.75):
 box((X,0,.001),(.009,4.8,.004),(.075,.10,.13));
 for Y in [-1.42,1.42]:box((X,Y,.003),(.70,.065,.007),(.72,.38,.065),rough=.55)
for Y in [-2.0,2.0]:
 box((1.5,Y,-.02),(13,.13,.12),steel,rough=.5,metal=.65)
for X in np.arange(-4.5,8,1.5):
 box((X,1.78,.56),(.075,.075,1.12),steel,metal=.65);box((X,1.78,.075),(.19,.17,.11),dark,metal=.5)
for Z in [.58,1.08]:tube([(-5,1.78,Z),(8,1.78,Z)],.032,(.76,.43,.08),rough=.42,metal=.55)
box((1.5,2.35,1.7),(13,.15,3.4),(.16,.22,.27),rough=.82)
for X in np.arange(-4.5,8,1.7):
 box((X,2.21,1.7),(.16,.20,3.4),steel,rough=.55,metal=.35);box((X,2.10,1.58),(.89,.05,.80),(.10,.15,.20));box((X,2.067,1.58),(.74,.02,.66),(.19,.32,.39),rough=.36,metal=.25)
 # long overhead light bars with ambient white surfaces
 a=box((X,2.03,2.80),(.95,.12,.08),(.73,.88,1),rough=.35);a.GetProperty().SetAmbient(.9)
for Z in [2.40,2.52]:tube([(-5,2.10,Z),(8,2.10,Z)],.045,(.30,.39,.45),rough=.46,metal=.65)
# gait with stance lock in world coordinates and analytic planar two-bone IK
period=1.1;speed=.72;stance=.62;L1=.46;L2=.43;ankleZ=.142;step_log=[]
def ankle(t,side):
 phase=(t/period+(0 if side<0 else .5))%1.;span=speed*period*stance
 if phase<stance:x=span/2-speed*period*phase;lift=0;pitch=0
 else:
  q=(phase-stance)/(1-stance);# smooth swing + stance-matching endpoint velocity
  x=(-span/2)*(2*q**3-3*q*q+1)+(span/2)*(-2*q**3+3*q*q) -speed*period*(1-stance)*(q**3-2*q*q+q+q**3-q*q)
  lift=.145*np.sin(np.pi*q)**2;pitch=0 # keep outsole level for clearance
 return np.array([x,side*.10,ankleZ+lift]),phase,pitch

def knee_ik(hip,ank):
 d=ank-hip;dist=np.linalg.norm(d);cl=np.clip(dist,abs(L1-L2)+1e-5,L1+L2-1e-5);unit=d/dist;a=(L1*L1-L2*L2+cl*cl)/(2*cl);h=np.sqrt(max(0,L1*L1-a*a));forward=np.array([1.,0,0]);perp=forward-unit*np.dot(forward,unit);perp/=np.linalg.norm(perp);return hip+a*unit+h*perp,dist

def state(t,shot=None):
 phase=t/period*2*np.pi;bob=.018*(1-np.cos(2*phase));sway=.016*np.sin(phase);root.SetPosition(speed*t,0,0);torso.SetPosition(0,sway,bob);torso.SetOrientation(0,1.5*np.sin(phase),3*np.sin(phase));head.SetPosition(.018,sway,1.49+bob);head.SetOrientation(1.5*np.sin(phase),-1.5*np.sin(2*phase),-2*np.sin(phase))
 records=[]
 for i,side in enumerate([-1,1]):
  ank,p,pitch=ankle(t,side);hip=np.array([.0,side*.09+sway,.957+bob]);knee,dist=knee_ik(hip,ank);legs[i].update(joint_centers(hip,knee,ank),leg_r,.024,phase);feet[i].SetPosition(*ank);feet[i].SetOrientation(0,pitch,side*2)
  # opposite arm swing, elbow flexes as hand moves forwards
  swing=-.42*np.cos(2*np.pi*p);sh=np.array([0,side*.177+sway,1.393+bob]);el=sh+np.array([.285*np.sin(swing),side*.077,-.285*np.cos(swing)]);flex=.27+.17*(1+np.sin(2*np.pi*p));wr=el+np.array([.255*np.sin(swing+flex),-side*.016,-.255*np.cos(swing+flex)]);arms[i].update(joint_centers(sh,el,wr),arm_r,.022,phase);hands[i].SetPosition(*wr);hands[i].SetOrientation(0,-np.degrees(swing+flex),0)
  records.append(dict(side=side,phase=float(p),foot_world_x=float(ank[0]+speed*t),foot_world_y=float(ank[1]),foot_z=float(ank[2]),hip_knee=float(np.linalg.norm(knee-hip)),knee_ankle=float(np.linalg.norm(ank-knee)),reach=float(dist)))
 cam=ren.GetActiveCamera();shot=(0 if t<2 else 1) if shot is None else shot
 if shot==0:
  a=-.87+.16*np.sin(t*.8);d=3.35-.22*np.sin(np.pi*min(t/2,1));cam.SetPosition(speed*t+d*np.cos(a),d*np.sin(a),1.48+.10*np.cos(t));cam.SetFocalPoint(speed*t+.02,0,.94);cam.SetViewAngle(36)
 else:
  q=t-2;a=-1.52+.20*np.sin(q*1.4);d=2.10-.10*np.sin(q);cam.SetPosition(speed*t+d*np.cos(a),d*np.sin(a),.64+.07*q);cam.SetFocalPoint(speed*t+.03,0,.51);cam.SetViewAngle(38)
 cam.SetViewUp(0,0,1);ren.ResetCameraClippingRange();return records

def capture():
 win.Render();w=vtk.vtkWindowToImageFilter();w.SetInput(win);w.ReadFrontBufferOff();w.ShouldRerenderOff();w.Update();im=w.GetOutput();W,H,_=im.GetDimensions();return vtk_to_numpy(im.GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy()

def grade(im):
 h,w=im.shape[:2]; yy,xx=np.ogrid[-1:1:complex(h),-1:1:complex(w)];v=np.clip(1-.075*(xx*xx+yy*yy),.84,1);return np.clip(im*v[...,None],0,255).astype(np.uint8)

if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='test':
  win.SetSize(540,960);t=float(sys.argv[2]) if len(sys.argv)>2 else .37;state(t);s=time.perf_counter();im=grade(capture());print('render seconds',time.perf_counter()-s,flush=True);Image.fromarray(im).save(D/f'test_{t:.2f}.png');(D/'backend.txt').write_text(win.ReportCapabilities());sys.exit()
 if mode=='still':
  win.SetSize(1080,1920);t=float(sys.argv[2]);state(t);Image.fromarray(grade(capture())).save(D/sys.argv[3]);sys.exit()
 start,count,W,H=map(int,sys.argv[2:6]);win.SetSize(W,H);state(start/30);capture();out=D/f'seg{start:03d}.mp4';p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','30','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE);s=time.perf_counter()
 for f in range(start,start+count):
  records=state(f/30);step_log.append({'frame':f,'feet':records});p.stdin.write(grade(capture()).tobytes())
  if f%10==0:print('frame',f,'elapsed',round(time.perf_counter()-s,2),flush=True)
 p.stdin.close();assert p.wait()==0;(D/f'gait{start:03d}.json').write_text(json.dumps(step_log));print('complete',count,'seconds',time.perf_counter()-s,flush=True)
