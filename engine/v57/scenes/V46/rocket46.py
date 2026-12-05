import os, argparse, math, time, subprocess
os.environ.setdefault('VTK_DEFAULT_OPENGL_WINDOW','vtkEGLRenderWindow');os.environ.setdefault('LP_NUM_THREADS','4')
import vtk,numpy as np,cv2
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
from scipy.ndimage import gaussian_filter,map_coordinates
from PIL import Image
from pathlib import Path
D=Path(__file__).parent
p=argparse.ArgumentParser();p.add_argument('--width',type=int,default=1080);p.add_argument('--height',type=int,default=1920);p.add_argument('--start',type=int,default=0);p.add_argument('--count',type=int,default=0);p.add_argument('--output',default='test.png');p.add_argument('--baseline',action='store_true');a=p.parse_args();W,H=a.width,a.height
rng=np.random.default_rng(460); ren=vtk.vtkRenderer();ren.SetBackground(.075,.105,.16);ren.SetBackground2(.35,.46,.58);ren.GradientBackgroundOn();ren.AutomaticLightCreationOff();win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.SetSize(W,H);win.SetMultiSamples(0);win.AddRenderer(ren);ren.SetUseFXAA(True)
# PBR synthetic environment: float map, not photographic HDRI.
y,x=np.mgrid[0:64,0:128];u=x/128;v=y/64;env=np.zeros((64,128,3),np.float32);env[:]=[.12,.18,.26]
for cx,cy,sx,sy,I,col in [(.18,.68,.08,.18,2.8,[1,.79,.53]),(.57,.73,.12,.17,1.8,[.68,.83,1]),(.83,.55,.05,.25,1.1,[.8,.9,1])]:
 g=np.exp(-((np.minimum(abs(u-cx),1-abs(u-cx))/sx)**2+((v-cy)/sy)**2))*I;env+=g[...,None]*np.array(col)
img=vtk.vtkImageData();img.SetDimensions(128,64,1);img.GetPointData().SetScalars(numpy_to_vtk(env.reshape(-1,3),deep=True));tex=vtk.vtkTexture();tex.SetInputData(img);tex.SetColorModeToDirectScalars();tex.InterpolateOn();tex.MipmapOn();ren.SetEnvironmentTexture(tex);ren.UseImageBasedLightingOn()
for pos,col,I in [((-8,-5,14),(1,.85,.67),1.2),((8,-6,10),(.65,.81,1),.7),((2,9,11),(1,.62,.37),1.0)]:
 l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,4);l.SetColor(*col);l.SetIntensity(I);ren.AddLight(l)
firelight=vtk.vtkLight();firelight.SetLightTypeToSceneLight();firelight.PositionalOn();firelight.SetColor(1,.27,.045);firelight.SetConeAngle(180);firelight.SetAttenuationValues(1,.09,.045);firelight.SetIntensity(2.1);ren.AddLight(firelight)
root=vtk.vtkAssembly();ren.AddActor(root)
def actor(d,col,rough=.65,metal=0,g=None,pos=(0,0,0),lit=True):
 m=vtk.vtkPolyDataMapper();m.SetInputData(d);m.ScalarVisibilityOff();ac=vtk.vtkActor();ac.SetMapper(m);ac.SetPosition(*pos);pr=ac.GetProperty();pr.SetColor(*col);pr.SetInterpolationToPBR();pr.SetRoughness(rough);pr.SetMetallic(metal);pr.SetLighting(lit);(g.AddPart(ac) if g else ren.AddActor(ac));return ac
def box(pos,dim,col,g=None,rough=.6,metal=0):
 s=vtk.vtkCubeSource();s.SetXLength(dim[0]);s.SetYLength(dim[1]);s.SetZLength(dim[2]);s.Update();return actor(s.GetOutput(),col,rough,metal,g,pos)
def tube(pts,r,col,g=None,rough=.6,metal=0,sides=10):
 pp=vtk.vtkPoints();pp.SetData(numpy_to_vtk(np.array(pts,'f'),deep=True));d=vtk.vtkPolyData();d.SetPoints(pp);c=vtk.vtkCellArray();c.InsertNextCell(len(pts));[c.InsertCellPoint(i) for i in range(len(pts))];d.SetLines(c);f=vtk.vtkTubeFilter();f.SetInputData(d);f.SetRadius(r);f.SetNumberOfSides(sides);f.CappingOn();f.Update();return actor(f.GetOutput(),col,rough,metal,g)
# ring mesh lathe with normal computation; rocket exterior is original procedural model.
def lathe(rings,n=96):
 th=np.arange(n)*2*np.pi/n;points=np.concatenate([np.c_[r*np.cos(th),r*np.sin(th),np.full(n,z)] for z,r in rings]).astype('f');d=vtk.vtkPolyData();pp=vtk.vtkPoints();pp.SetData(numpy_to_vtk(points,deep=True));d.SetPoints(pp);c=vtk.vtkCellArray()
 for j in range(len(rings)-1):
  for i in range(n):
   k=(i+1)%n;c.InsertNextCell(4);[c.InsertCellPoint(q) for q in (j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i)]
 for j,rev in [(0,True),(len(rings)-1,False)]:
  c.InsertNextCell(n);[c.InsertCellPoint(j*n+i) for i in (range(n-1,-1,-1) if rev else range(n))]
 d.SetPolys(c);nn=vtk.vtkPolyDataNormals();nn.SetInputData(d);nn.ConsistencyOn();nn.AutoOrientNormalsOn();nn.SplittingOff();nn.Update();return nn.GetOutput()
white=(.82,.87,.90); dark=(.035,.055,.08); steel=(.34,.39,.44); orange=(.82,.21,.055)
# Civil launch vehicle: fuselage, stage interfaces, interstage, fairing, nozzle bells.
actor(lathe([(0.0,.62),(.09,.72),(.24,.77),(3.55,.77),(3.65,.73),(3.72,.70)]),white,.33,.12,root)
actor(lathe([(3.70,.70),(3.75,.75),(4.02,.75),(4.12,.65),(4.17,.64)]),dark,.42,.30,root)
actor(lathe([(4.15,.64),(4.25,.67),(5.22,.67),(5.29,.64)]),white,.31,.1,root)
# curved payload fairing
rs=[(5.27,.64),(5.42,.70),(5.65,.70)]+[(5.65+1.42*q,.70*(max(0,1-q*q))**.69+.006) for q in np.linspace(.04,1,32)]
actor(lathe(rs),white,.29,.08,root)
for z,r in [(.28,.775),(1.0,.775),(3.48,.775),(4.29,.675),(5.20,.675)]:
 actor(lathe([(z-.024,r),(z+.024,r)],64),steel,.43,.55,root)
# broad graphic bands and panel line details, no branding
for z in [1.30,1.48,3.13]: actor(lathe([(z,.778),(z+.10,.778)],80),dark,.5,.15,root)
for th in np.linspace(0,2*np.pi,8,endpoint=False):
 x,y=.779*np.cos(th),.779*np.sin(th);tube([(x,y,.3),(x,y,1.0)],.014,steel,root,metal=.6)
 tube([(x,y,3.48),(x,y,3.62)],.027,steel,root,metal=.5)
for th in np.linspace(0,2*np.pi,4,endpoint=False):
 # launch vehicle service raceways
 rr=.784; x,y=rr*np.cos(th),rr*np.sin(th);tube([(x,y,.45),(x,y,3.10)],.035,white,root,.45,.15)
# engine shroud + three stylized nozzle bells, illustrative only
actor(lathe([(-.28,.53),(-.18,.69),(.04,.67)],80),dark,.45,.65,root)
for cx,cy in [(0,-.31),(.27,.16),(-.27,.16)]:
 ac=actor(lathe([(-.76,.245),(-.73,.27),(-.55,.21),(-.33,.115),(-.22,.12)],64),steel,.31,.78,root,(cx,cy,0))
# launch pad and launch tower (truss with walkways)
box((0,0,-.24),(65,65,.45),(.075,.095,.12));box((0,0,.05),(6.2,5.6,.28),(.27,.31,.34));box((0,0,.27),(3.2,3.2,.22),(.19,.22,.24))
for s in [-1,1]:
 box((s*2.55,0,.215),(.13,5.3,.015),(.9,.55,.08));box((0,s*2.5,.215),(5.0,.13,.015),(.9,.55,.08))
for i in range(12):box((0,-4-i*1.0,.002),(.12,.51,.012),(.52,.58,.61))
# truss structure at x=-3.7; varied diagonals
cx=-3.9; cy=.4; coords=[(cx+dx,cy+dy) for dx in [-.58,.58] for dy in [-.58,.58]]
for xx,yy in coords:tube([(xx,yy,.15),(xx,yy,9.7)],.075,steel,metal=.55)
for z in np.arange(.6,9.7,1.4):
 for i,j in [(0,1),(0,2),(1,3),(2,3)]:
  x1,y1=coords[i];x2,y2=coords[j];tube([(x1,y1,z),(x2,y2,z)],.046,steel,metal=.5);tube([(x1,y1,z),(x2,y2,min(z+1.35,9.7))],.036,steel,metal=.45)
for z in [2.1,4.9,7.7,9.7]:
 box((cx,cy,z),(1.6,1.55,.10),(.28,.33,.36),metal=.4)
 for yy in [cy-.75,cy+.75]:tube([(cx-.72,yy,z+.4),(cx+.72,yy,z+.4)],.025,orange)
# retracted gantry arm and launch support buildings
for z in [3.4,6.4]:box((-2.9,.4,z),(1.05,.36,.16),(.42,.45,.46),metal=.45)
for i in range(7):
 xx=-8+i*2.9; yy=8+1.2*(i%2);box((xx,yy,.65),(2.3,1.9,1.3),(.20,.25,.29));box((xx,yy,1.36),(2.4,2.0,.13),(.32,.36,.39));box((xx,yy-.96,.71),(1.25,.04,.62),(.09,.13,.16),metal=.3)
# plume: continuous turbulent mesh, local shader coordinates (VBO shift-scale disabled).
M,N=65,72;ss=np.linspace(0,1,M,dtype='f');th=np.linspace(0,2*np.pi,N,endpoint=False,dtype='f');S,T=np.meshgrid(ss,th,indexing='ij');verts=np.zeros((M*N,3),'f');pp=vtk.vtkPoints();pp.SetData(numpy_to_vtk(verts,deep=False));pl=vtk.vtkPolyData();pl.SetPoints(pp);cc=vtk.vtkCellArray()
for j in range(M-1):
 for i in range(N):
  k=(i+1)%N;cc.InsertNextCell(4);[cc.InsertCellPoint(q) for q in (j*N+i,(j+1)*N+i,(j+1)*N+k,j*N+k)]
pl.SetPolys(cc);pa=actor(pl,(1,.37,.04),g=root,lit=False);pa.GetMapper().SetVBOShiftScaleMethod(0);sp=pa.GetShaderProperty();un=sp.GetFragmentCustomUniforms();un.SetUniformf('uTime',0);un.SetUniformf('uLength',3)
if not a.baseline:
 sp.AddVertexShaderReplacement('//VTK::PositionVC::Dec',True,'//VTK::PositionVC::Dec\nout vec3 flamePos;\n',False)
 sp.AddVertexShaderReplacement('//VTK::PositionVC::Impl',True,'//VTK::PositionVC::Impl\nflamePos=vertexMC.xyz;\n',False)
 sp.AddFragmentShaderReplacement('//VTK::PositionVC::Dec',True,'''//VTK::PositionVC::Dec
 in vec3 flamePos;
 float hash21(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
 float noise21(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+1.),f.x),f.y);}
 ''',False)
 sp.AddFragmentShaderReplacement('//VTK::TCoord::Impl',True,'''//VTK::TCoord::Impl
 float s=clamp((-flamePos.z-.70)/uLength,0.,1.);float theta=atan(flamePos.y,flamePos.x);vec2 q=vec2(theta*3.1,s*20.-uTime*13.);float n=noise21(q)*.55+noise21(q*2.13)*.30+noise21(q*4.3)*.15;
 float streak=.5+.5*sin(theta*13.+s*32.+n*6.-uTime*9.);float rings=pow(.5+.5*cos(s*35.-uTime*7.+n*1.3),5.);float heat=clamp((1.-s)*.95+n*.44+streak*.14+rings*.18-.12,0.,1.);
 vec3 hot=mix(vec3(.85,.12,.014),vec3(1.,.56,.08),smoothstep(.05,.68,heat));hot=mix(hot,vec3(1.,.96,.80),smoothstep(.76,1.,heat));hot*=(1.-smoothstep(.73,1.,s));gl_FragData[0]=vec4(hot,1.);
 ''',False)
# particles from plume; analytic seeded motion, no flow solver.
P=420;phase=rng.random(P);angles=rng.uniform(0,2*np.pi,P);vel=rng.uniform(.14,.85,P);life=rng.uniform(.28,.88,P);size=rng.uniform(.012,.035,P).astype('f');cloud=vtk.vtkPolyData();pt=vtk.vtkPoints();pt.SetData(numpy_to_vtk(np.zeros((P,3),'f'),deep=True));cloud.SetPoints(pt);sc=numpy_to_vtk(size,deep=True);sc.SetName('size');cloud.GetPointData().AddArray(sc);src=vtk.vtkSphereSource();src.SetThetaResolution(6);src.SetPhiResolution(5);gm=vtk.vtkGlyph3DMapper();gm.SetInputData(cloud);gm.SetSourceConnection(src.GetOutputPort());gm.SetScaleArray('size');gm.SetScaleModeToScaleByMagnitude();gm.SetScaleFactor(2);gm.ScalarVisibilityOff();sparks=vtk.vtkActor();sparks.SetMapper(gm);sparks.GetProperty().LightingOff();sparks.GetProperty().SetColor(1,.46,.09);ren.AddActor(sparks)
# True 3D density volume (procedural advected puffs, not CFD); generated in world coordinates.
vol=None
if not a.baseline:
 nv=(64,64,96);vx=np.linspace(-6,6,nv[0],dtype='f');vy=np.linspace(-6,6,nv[1],dtype='f');vz=np.linspace(-.04,14,nv[2],dtype='f');ZZ,YY,XX=np.meshgrid(vz,vy,vx,indexing='ij');vi=vtk.vtkImageData();vi.SetDimensions(*nv);vi.SetOrigin(vx[0],vy[0],vz[0]);vi.SetSpacing(vx[1]-vx[0],vy[1]-vy[0],vz[1]-vz[0]);da=numpy_to_vtk(np.zeros(np.prod(nv),'f'),deep=True);vi.GetPointData().SetScalars(da);vm=vtk.vtkGPUVolumeRayCastMapper();vm.SetInputData(vi);vm.SetAutoAdjustSampleDistances(False);vm.SetImageSampleDistance(1.8);vm.SetSampleDistance(.25);ct=vtk.vtkColorTransferFunction();ct.AddRGBPoint(0,.28,.34,.43);ct.AddRGBPoint(.25,.48,.51,.54);ct.AddRGBPoint(.65,.72,.70,.66);ct.AddRGBPoint(1,.88,.84,.76);op=vtk.vtkPiecewiseFunction();op.AddPoint(0,0);op.AddPoint(.055,0);op.AddPoint(.17,.06);op.AddPoint(.43,.20);op.AddPoint(.75,.38);op.AddPoint(1,.55);pr=vtk.vtkVolumeProperty();pr.SetColor(ct);pr.SetScalarOpacity(op);pr.SetScalarOpacityUnitDistance(.36);pr.SetInterpolationTypeToLinear();pr.ShadeOff();vol=vtk.vtkVolume();vol.SetMapper(vm);vol.SetProperty(pr);ren.AddVolume(vol)
 nr=np.random.default_rng(461);n=nr.standard_normal(ZZ.shape).astype('f');n0=gaussian_filter(n,2.2);n0/=n0.std();n1=gaussian_filter(n,.85);n1/=n1.std();billow=np.clip(.69+.37*n0+.14*n1,.05,1.65)
cam=ren.GetActiveCamera();cam.SetViewUp(0,0,1);cap=vtk.vtkWindowToImageFilter();cap.SetInput(win);cap.SetInputBufferTypeToRGB();cap.ReadFrontBufferOff();cap.ShouldRerenderOff()
def altitude(t):return 1.36+.52*t*t+.28*t

def frame(i):
 t=i/30.;z=altitude(t);root.SetPosition(0,0,z);length=min(4.6,max(.40,z-.84));un.SetUniformf('uTime',t);un.SetUniformf('uLength',length)
 # turbulent geometry advances independently of camera and shader
 shape=(.42+.24*np.maximum(np.sin(np.pi*S),0)**.85)*np.maximum(1-S,0)**.72+.008;mod=1+.065*np.sin(7*T+S*27-t*15)+.035*np.sin(13*T-S*35+t*11);rr=shape*mod
 verts[:]=np.stack([rr*np.cos(T)+.12*S*np.sin(11*S-t*5),rr*np.sin(T)+.09*S*np.cos(9*S-t*6),-.70-length*S],-1).reshape(-1,3);pp.GetData().Modified();pp.Modified();pl.Modified()
 firelight.SetPosition(0,0,z-.9);firelight.SetFocalPoint(0,0,z-2.0);firelight.SetIntensity(2.0+.27*np.sin(t*31))
 age=((phase+t/life)%1)*life;birth=np.maximum(t-age,0);az=altitude(birth)-.76-age*5.2;rad=.28+vel*age+age**2*.4;data=vtk_to_numpy(pt.GetData());data[:]=np.c_[rad*np.cos(angles),rad*np.sin(angles),np.where(az>.10,az,-40)];pt.GetData().Modified();pt.Modified();cloud.Modified()
 if vol:
  # ground-spreading billow ring + trailing exhaust column with time-dependent width.
  r=np.sqrt((XX-.40*t)**2+(YY+.17*t)**2);spread=.85+.7*t;ground=np.exp(-((r-spread*.58)/(spread*.92))**2-((ZZ-(.49+.11*t))/(.46+.12*t))**2)*(1.05+min(t,.9)*.45)
  below=z-.72-ZZ;radius=.38+.26*np.maximum(below,0);trail=np.exp(-((XX-.12*below)**2+(YY+.07*below)**2)/(radius**2+.01)*1.5)*np.clip(below/.45,0,1)*np.clip(ZZ/.32,0,1)*np.exp(-np.maximum(below,0)*.13)
  # moving irregular density patterns, avoid changing randomness per frame.
  b=((1-(t*5)%1)*np.roll(billow,int(t*5),axis=2)+((t*5)%1)*np.roll(billow,int(t*5)+1,axis=2));density=np.clip((ground+trail*1.38)*b,0,1);vtk_to_numpy(da)[:]=density.ravel();da.Modified();vi.Modified()
 if i<60:
  q=t/2;ang=.36+.17*q;dist=17.7-1.1*q;cam.SetPosition(dist*np.sin(ang),-dist*np.cos(ang),z+3.35+1.05*q);cam.SetFocalPoint(-.65,0,z+2.65);cam.SetViewAngle(41)
 else:
  q=(t-2)/2;ang=.70+.20*q;dist=14.7-.5*q;cam.SetPosition(dist*np.sin(ang),-dist*np.cos(ang),z+1.85);cam.SetFocalPoint(0,0,z-.65);cam.SetViewAngle(46)
 ren.ResetCameraClippingRange();win.Render();cap.Modified();cap.Update();im=vtk_to_numpy(cap.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy()
 if not a.baseline:
  f=im.astype('f')/255.;mask=np.clip((f[:,:,0]-.62)*3.4,0,1)*np.clip((f[:,:,0]-f[:,:,2]-.24)*2.8,0,1);sm=cv2.resize(f*mask[...,None],(W//6,H//6),interpolation=cv2.INTER_AREA);blur=cv2.resize(cv2.GaussianBlur(sm,(0,0),2.3),(W,H));f=np.clip(f+.30*blur,0,1);im=(f*255).astype('B')
 return im
if not a.count:
 Image.fromarray(frame(a.start)).save(D/a.output);(D/'backend.txt').write_text(win.ReportCapabilities());print('still',a.start,flush=True)
else:
 cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(D/a.output)];pr=subprocess.Popen(cmd,stdin=subprocess.PIPE);st=time.perf_counter()
 for i in range(a.start,a.start+a.count):
  pr.stdin.write(frame(i).tobytes());
  if (i-a.start)%10==0:print('frame',i,round(time.perf_counter()-st,2),flush=True)
 pr.stdin.close();assert pr.wait()==0;print('done',time.perf_counter()-st,flush=True)
