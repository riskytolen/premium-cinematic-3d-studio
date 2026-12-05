import os,sys,math,time,json,subprocess,hashlib,argparse
os.environ.setdefault('VTK_DEFAULT_OPENGL_WINDOW','vtkEGLRenderWindow');os.environ.setdefault('LP_NUM_THREADS','4')
from motor_geometry import *
from camera57 import CameraPath
from scipy.ndimage import gaussian_filter
from pathlib import Path
D=Path(__file__).resolve().parent
W,H=1080,1920
# Four-stroke direct injection, single cylinder cutaway; illustrative dimensional units.
def port_cut(sign,flange=False):
 centers=np.array([(1.86,.02,3.94),(1.68,.02,3.94)] if flange else [(1.72,.02,3.94),(1.32,.02,3.94),(.92,.02,3.81),(.40,.02,3.53)])
 centers[:,0]*=sign;P=[];F=[];n=25
 for j,c in enumerate(centers):
  t=centers[min(j+1,len(centers)-1)]-centers[max(0,j-1)];t/=np.linalg.norm(t);up=np.cross(t,[0,1,0]);up/=np.linalg.norm(up)
  for rad in ([.285,.168] if flange else [.215,.165]):
   for a in np.linspace(-np.pi/2,np.pi/2,n):P.append(c+rad*(np.cos(a)*np.array([0,1,0])+np.sin(a)*up))
 for j in range(len(centers)-1):
  for k in range(n-1):
   for l in [0,1]:
    i=(j*2+l)*n+k;F.append([i,i+1,i+2*n+1,i+2*n] if l==0 else [i,i+2*n,i+2*n+1,i+1])
  for k in [0,n-1]:
   i=j*2*n+k;F.append([i,i+n,i+3*n,i+2*n])
 for j in [0,len(centers)-1]:
  for k in range(n-1):
   i=j*2*n+k;F.append([i,i+1,i+n+1,i+n])
 return mesh(P,F)
class Engine:
 def __init__(self,size=(1080,1920),vfx=True):
  self.vfx=vfx; self.r=r=renderer();r.SetBackground(.032,.047,.067);r.SetBackground2(.13,.19,.24);r.UseFXAAOn();r.SetUseSSAO(True);r.SetSSAORadius(.19);r.SetSSAOBias(.008);r.SetSSAOKernelSize(32);r.SSAOBlurOn()
  self.win=vtk.vtkEGLRenderWindow();self.win.SetOffScreenRendering(1);self.win.AddRenderer(r);self.win.SetMultiSamples(0);self.win.SetSize(*size)
  # environment texture as in V5.7 synthetic studio lighting profile
  y,x=np.mgrid[0:128,0:256];u=x/256;v=y/128;env=np.zeros((128,256,3),np.float32);env[:]=[.13,.17,.22]
  for cx,cy,sx,sy,I,col in [(.12,.62,.05,.16,2,[1,.88,.72]),(.55,.72,.09,.07,2.4,[.75,.88,1]),(.79,.55,.022,.20,1.8,[.5,.75,1])]:
   g=np.exp(-((np.minimum(abs(u-cx),1-abs(u-cx))/sx)**4+((v-cy)/sy)**4))*I;env+=g[...,None]*np.array(col)
  a=np.ascontiguousarray(np.clip(env/1.7,0,1)*255,dtype=np.uint8);im=vtk.vtkImageData();im.SetDimensions(256,128,1);im.GetPointData().SetScalars(numpy_to_vtk(a.reshape(-1,3),deep=True));self.env=vtk.vtkTexture();self.env.SetInputData(im);self.env.SetColorModeToDirectScalars();self.env.InterpolateOn();self.env.MipmapOn();r.SetEnvironmentTexture(self.env);r.UseImageBasedLightingOn()
  self.build();self.path=CameraPath([((3.9,-11.9,5.2),(0,0,2.35),37),((2.1,-11.2,4.5),(0,0,2.35),37),((1.2,-10.4,4.85),(0,0,2.55),37),((-1.8,-10.3,4.3),(0,0,2.55),37),((-3.0,-11.5,4.2),(0,0,2.35),37)],6)
  self.cap=vtk.vtkWindowToImageFilter();self.cap.SetInput(self.win);self.cap.ReadFrontBufferOff();self.cap.ShouldRerenderOff()
 def build(self):
  r=self.r; S=(.60,.65,.70); A=(.36,.42,.47); B=(.115,.25,.30); C=(.80,.83,.84); G=(.73,.43,.15); Dk=(.085,.12,.15); cut=(.56,.65,.67)
  # machined base and rear block, cut at open front. Back half liner and coolant jacket.
  cube(r,(0,0,-.10),(4.7,3.3,.18),Dk,.5,.42);cube(r,(0,.1,.05),(3.8,2.4,.15),A,.72,.35)
  for x in [-1.38,1.38]:
   for y in [-.84,.84]:
    cyl(r,(x,y,.13),.16,.08,C,metal=.85,res=6);cyl(r,(x,y,.18),.085,.07,S,metal=.85,res=6)
  ring(r,(0,0,2.64),.775,.67,1.72,C,metal=.82,rough=.24,start=0,end=np.pi)
  ring(r,(0,0,2.64),1.04,.87,1.72,B,metal=.30,rough=.48,start=0,end=np.pi)
  for z in np.linspace(1.87,3.43,10):ring(r,(0,0,z),1.12,.93,.075,B,metal=.35,rough=.43,start=0,end=np.pi)
  for x in [-.96,.96]:
   cube(r,(x,.02,2.64),(.17,.16,1.77),cut,.72,.36)
   for z in [1.87,2.2,2.65,3.08,3.43]:cyl(r,(x,-.09,z),.063,.085,C,'y',.85,.28,6)
   cyl(r,(x,.33,2.65),.07,1.84,G,metal=.72)
  # rear crankcase, split front edge, main bearings and mounting flange
  ring(r,(0,.24,.88),1.10,.94,.80,B,'y',.45,.43,start=0,end=2*np.pi)
  ring(r,(0,.71,.88),1.09,.32,.12,A,'y',.7,.35)
  for j in range(12):
   a=j*TAU/12;cyl(r,(1.035*np.cos(a),-.19,.88+1.035*np.sin(a)),.060,.075,C,'y',.8,.3,6)
  # head deck: actual rear half cut; twin exposed poppet valves, diesel injector, fuel rail
  ring(r,(0,0,3.65),1.08,.67,.29,A,metal=.62,rough=.38,start=0,end=np.pi)
  ring(r,(0,0,3.51),.79,.67,.048,G,metal=.55,rough=.36,start=0,end=np.pi)
  cube(r,(0,.53,3.96),(1.86,.60,.39),B,.32,.42);cube(r,(0,.54,4.21),(1.91,.60,.10),A,.65,.35)
  for x in [-.85,.85]:
   cyl(r,(x,.1,3.92),.07,.62,S,metal=.82);cyl(r,(x,.1,4.25),.125,.10,C,metal=.82,res=6)
  for sign,col in [(-1,(.16,.39,.50)),(1,(.48,.27,.18))]:
   x=sign; actor(r,port_cut(x),A,.65,.37)
   actor(r,port_cut(x,True),col,.48,.40);ring(r,(0,0,0),.26,.17,.1,C,'y',.8) if False else None
   for yy in [-.03,.37]:cyl(r,(1.77*x,yy,3.94),.055,.12,C,'x',.8,.28,6)
  self.valves=[]
  for x in [-.35,.35]:
   parts=[cyl(r,(0,0,0),.235,.058,C,metal=.9,rough=.22),cyl(r,(0,0,.40),.045,.8,S,metal=.8),cyl(r,(0,0,.83),.115,.08,A,metal=.8)]
   coil=[(.114*np.cos(a),.114*np.sin(a),.26+a/TAU*.067) for a in np.linspace(0,TAU*7,200)];parts.append(tube(r,coil,.021,G,.83,.29,12));g=group(r,parts);self.valves.append((g,x))
  # injector body and nozzle: no spark plug
  for z,rad,h,col in [(3.65,.057,.30,C),(3.88,.115,.28,S),(4.10,.16,.18,G),(4.28,.115,.23,A),(4.45,.13,.10,C)]:cyl(r,(0,-.035,z),rad,h,col,metal=.82,res=48 if z!=4.10 else 6)
  tube(r,[(0,-.035,4.49),(0,-.035,4.66),(.45,.08,4.76),(1.22,.08,4.76)],.044,C,.86,.27,20)
  cyl(r,(.78,.08,4.76),.105,.96,G,'x',.65,.33)
  for x in [.40,1.16]:cyl(r,(x,.08,4.76),.14,.13,S,'x',.8,.3,6)
  # piston profile with genuine concave bowl, machined bevel and grooves; all coordinates local to wrist pin
  prof=[(.0,-.28),(.49,-.28),(.63,-.23),(.645,-.16),(.645,.14),(.625,.16),(.625,.187),(.645,.19),(.645,.23),(.625,.24),(.625,.266),(.645,.27),(.63,.30),(.38,.30),(.31,.25),(.24,.17),(.12,.14),(.0,.14)]
  a=np.linspace(0,TAU,97);P=[(rr*np.cos(t),rr*np.sin(t),z) for rr,z in prof for t in a];F=[];n=len(a)
  for j in range(len(prof)-1):
   for k in range(n-1):F.append([j*n+k,j*n+k+1,(j+1)*n+k+1,(j+1)*n+k])
  pa=[actor(r,mesh(P,F),C,.84,.26),cyl(r,(0,0,0),.15,1.17,S,'y',.83,.25)]
  for z in [.175,.251]:pa.append(ring(r,(0,0,z),.648,.618,.020,Dk,metal=.65,rough=.36))
  self.piston=group(r,pa)
  # actual rigid slider-crank: shaft and two counterweighted webs plus eccentric journal
  cr=[cyl(r,(0,0,0),.20,1.37,C,'y',.86,.24),cyl(r,(0,0,.62),.16,.74,C,'y',.86,.25)]
  for y in [-.42,.42]:
   cr += [cyl(r,(0,y,-.16),.54,.16,A,'y',.8,.33),cube(r,(0,y,.25),(.43,.13,.71),S,.78,.32),cyl(r,(0,y,.62),.25,.16,S,'y',.8,.3)]
  cr += [cyl(r,(0,1.00,0),.69,.18,A,'y',.74,.34),ring(r,(0,1.13,0),.67,.55,.07,C,'y',.87,.28)]
  for j in range(32):
   a=j*TAU/32;part=cube(r,(.69*np.cos(a),1.00,.69*np.sin(a)),(.085,.19,.075),S,.82,.29);part.SetOrientation(0,-j*360/32,0);cr.append(part)
  self.crank=group(r,cr);self.crank.SetPosition(0,0,.85)
  rod=[ring(r,(0,0,0),.23,.161,.20,S,'y',.85,.27),ring(r,(0,0,1.65),.19,.151,.18,S,'y',.85,.27),cube(r,(0,0,.825),(.24,.19,1.33),A,.78,.34),cube(r,(0,-.107,.825),(.115,.035,1.24),C,.87,.28)]
  for x in [-.14,.14]:rod.append(cyl(r,(x,-.12,0),.050,.08,G,'y',.75,.32,6))
  self.rod=group(r,rod)
  # coolant pipe, fittings, flanges, back support, service hardware
  for side in [-1,1]:
   tube(r,[(side*1.10,.44,2.13),(side*1.38,.44,2.13),(side*1.51,.44,1.72),(side*1.51,.44,1.45),(side*.95,.58,1.28)],.075,(.14,.34,.38),.45,.4,24)
   for z in [2.13,1.45]:cyl(r,(side*1.51,.44,z),.125,.10,G,metal=.68,res=6)
  self.seed=np.random.default_rng(580).random((1500,6));self.particles=self.glyph(1500);self.spray=self.glyph(480);self.spark=self.glyph(360,True);self.spark[-1].GetProperty().SetOpacity(1.0)
  self.make_volume();self.heat=vtk.vtkLight();self.heat.SetLightTypeToSceneLight();self.heat.SetPositional(1);self.heat.SetPosition(0,-.20,3.38);self.heat.SetFocalPoint(0,0,2.6);self.heat.SetConeAngle(120);self.heat.SetColor(1,.39,.08);self.heat.SetIntensity(0);r.AddLight(self.heat)
 def make_volume(self):
  # True 3D scalar volume for the illustrative combustion plume (not CFD).
  nx,ny,nz=48,48,56;self.volimg=vtk.vtkImageData();self.volimg.SetDimensions(nx,ny,nz);self.volimg.SetOrigin(-.64,-.64,2.15);self.volimg.SetSpacing(1.28/(nx-1),1.28/(ny-1),1.34/(nz-1));self.vz,self.vy,self.vx=np.mgrid[2.15:3.49:complex(nz),-.64:.64:complex(ny),-.64:.64:complex(nx)];self.density=np.zeros((nz,ny,nx),np.float32);self.volimg.GetPointData().SetScalars(numpy_to_vtk(self.density.ravel(),deep=False));self.volmap=vtk.vtkSmartVolumeMapper();self.volmap.SetInputData(self.volimg);self.volmap.SetRequestedRenderModeToGPU();self.volmap.SetSampleDistance(.025);prop=vtk.vtkVolumeProperty();prop.ShadeOn();prop.SetAmbient(.85);prop.SetDiffuse(.15);prop.SetSpecular(0);prop.SetInterpolationTypeToLinear();color=vtk.vtkColorTransferFunction();alpha=vtk.vtkPiecewiseFunction()
  for x,c,a in [(0,(0,0,0),0),(.15,(.3,.08,.025),0),(.32,(.85,.15,.025),.015),(.62,(1,.48,.045),.07),(1,(1,.85,.27),.15)]:color.AddRGBPoint(x,*c);alpha.AddPoint(x,a)
  prop.SetColor(color);prop.SetScalarOpacity(alpha);prop.SetScalarOpacityUnitDistance(.14);self.volume=vtk.vtkVolume();self.volume.SetMapper(self.volmap);self.volume.SetProperty(prop);self.r.AddVolume(self.volume);self.volume.VisibilityOff()
 def volume_state(self,u,top):
  t=u-2.;active=self.vfx and 0<=t<.72;self.volume.SetVisibility(bool(active))
  if not active:return
  x,y,z=self.vx,self.vy,self.vz;rho=np.sqrt(x*x+y*y);ang=np.arctan2(y,x);h=max(.04,3.49-top);q=np.clip((3.49-z)/h,0,1);front=np.clip(t/.20,0,1);env=np.exp(-((q-.28-.35*front)/(.16+.26*front))**2)*np.exp(-(rho/(.17+.38*front))**2);noise=.68+.18*np.sin(27*x+19*z-11*t)*np.cos(21*y-13*z+7*t)+.14*np.sin(37*y+16*x+27*z);plume=.8+.2*np.cos(6*ang+4*q);d=env*noise*plume*min(1,t/.035)*np.clip((.72-t)/.24,0,1);d*=((z>top+.018)&(z<3.475)&(rho<.62));self.density[:]=d;self.volimg.GetPointData().GetScalars().Modified();self.volimg.Modified()
 def glyph(self,n,soft=False):
  p=vtk.vtkPolyData();pt=vtk.vtkPoints();xyz=np.zeros((n,3),np.float32);pt.SetData(numpy_to_vtk(xyz,deep=False));p.SetPoints(pt);rgb=np.zeros((n,3),np.uint8);sc=np.zeros(n,np.float32);c=numpy_to_vtk(rgb,deep=False);c.SetName('rgb');p.GetPointData().SetScalars(c);s=numpy_to_vtk(sc,deep=False);s.SetName('size');p.GetPointData().AddArray(s);sp=vtk.vtkSphereSource();sp.SetRadius(1);sp.SetThetaResolution(8);sp.SetPhiResolution(6);m=vtk.vtkGlyph3DMapper();m.SetInputData(p);m.SetSourceConnection(sp.GetOutputPort());m.SetColorModeToDirectScalars();m.SetScaleArray('size');m.SetScaleModeToScaleByMagnitude();m.ScalingOn();
  if soft:
   m=vtk.vtkPointGaussianMapper();m.SetInputData(p);m.SetColorModeToDirectScalars();m.SetScaleArray("size");m.SetScaleFactor(1.0);m.EmissiveOn();m.SetBoundScale(3.0)
  a=vtk.vtkActor();a.SetMapper(m);pr=a.GetProperty();pr.SetInterpolationToPhong();pr.SetAmbient(.78);pr.SetDiffuse(.25);self.r.AddActor(a);return p,xyz,rgb,sc,a
 def put(self,obj,xyz,col,size):
  p,x,c,s,a=obj;x[:]=xyz;c[:]=col;s[:]=size;p.GetPoints().GetData().Modified();p.GetPointData().GetScalars().Modified();p.GetPointData().GetArray('size').Modified();p.Modified();a.SetVisibility(bool(self.vfx and np.max(s)>0))
 def state(self,t,cam_t=None):
  u=t/6*4;phase=int(u)%4;f=u%1;ang=u*np.pi;cx=.62*np.sin(ang);cz=.85+.62*np.cos(ang);pz=cz+np.sqrt(1.65**2-cx**2);top=pz+.30
  self.crank.SetOrientation(0,np.degrees(ang),0);self.rod.SetPosition(cx,0,cz);self.rod.SetOrientation(0,np.degrees(np.arctan2(-cx,pz-cz)),0);self.piston.SetPosition(0,0,pz)
  for i,(g,x) in enumerate(self.valves):g.SetPosition(x,0,3.49-(.21*np.sin(np.pi*f)**.75 if phase==[0,3][i] else 0))
  b=self.seed;N=len(b);a=b[:,0]*TAU+.3*np.sin(ang+b[:,3]*TAU);rad=.62*np.sqrt(b[:,1]);h=max(.018,3.485-top);xyz=np.stack([rad*np.cos(a),rad*np.sin(a),top+.012+b[:,2]*max(.001,h-.02)],1)
  # air parcels fill progressively, compressed parcels remain; burn releases heat in expansion.
  active=np.ones(N,bool); col=np.array([77,179,247]);sz=.008+.011*b[:,4]
  if phase==0:active=b[:,5]<f;col=np.array([62,178,245])
  elif phase==1:col=np.array([82+int(135*f),164+int(38*f),244-int(126*f)])
  elif phase==2:col=np.array([226-int(75*f),106+int(30*f),33+int(94*f)]);sz*=.72+.12*f
  else:active=b[:,5]>(f);col=np.array([148,144,133])
  self.put(self.particles,xyz,col,sz*active)
  # inlet/outlet paths visible outside engine, trajectory terminates at valve aperture.
  bb=b[:480];q=(bb[:,0]+f*1.8)%1; sign=-1 if phase==0 else 1; q=q if phase==0 else 1-q
  X=sign*(1.92-1.55*q);Z=3.94-.43*q;Y=.025+(bb[:,1]-.5)*.22;flow=np.stack([X,Y,Z+(bb[:,2]-.5)*.16],1)
  self.put(self.spray,flow,np.array([64,185,253] if phase==0 else [174,166,150]),(.011+.010*bb[:,3])*(phase in [0,3]))
  # six conical diesel spray plumes; start just before TDC, flame only after compression ignition
  bb=b[:360];inj=(u-1.91);age=np.clip(inj-bb[:,0]*.14,0,.45);on=(inj>=bb[:,0]*.14)&(inj<.48);theta=np.floor(bb[:,1]*6)*TAU/6+(bb[:,2]-.5)*.42;rr=np.minimum(.58,age*1.7);zz=np.maximum(top+.012,3.46-age*.78-(bb[:,3]-.5)*.045);flame=np.stack([rr*np.cos(theta),rr*np.sin(theta)-.035,zz],1);hot=np.clip((u-2.0)/.12,0,1);cols=np.tile(np.array([220+35*hot,210-75*hot,170-135*hot],np.uint8),(len(bb),1));self.put(self.spark,flame,cols,(.008+.031*hot)*on)
  self.volume_state(u,top);self.heat.SetIntensity(float(0.8*np.exp(-((u-2.13)/.16)**2)) if self.vfx else 0)
  self.path.apply(self.r,t if cam_t is None else cam_t)
  return {'phase':phase,'crank_deg':float(np.degrees(ang)),'rod_length':float(np.hypot(cx,pz-cz)),'piston_z':float(pz),'chamber_height':float(h)}
 def capture(self):
  self.win.Render();self.cap.Modified();self.cap.Update();im=self.cap.GetOutput();w,h,_=im.GetDimensions();assert (w,h)==self.win.GetSize();return vtk_to_numpy(im.GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--preview',action='store_true');p.add_argument('--start',type=int,default=0);p.add_argument('--count',type=int,default=30);p.add_argument('--baseline',action='store_true');a=p.parse_args();e=Engine((540,960) if a.preview else (W,H),not a.baseline)
 if a.preview:
  for t in [.75,2.25,3.17,3.85,5.25]:e.state(t);Image.fromarray(e.capture()).save(D/f'preview_{t}.jpg',quality=95)
 else:
  out=D/f'seg_{a.start:03d}.mp4';cmd=['ffmpeg','-y','-loglevel','error','-threads','2','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-an','-c:v','libx264','-threads','3','-preset','fast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(out)];proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);t0=time.perf_counter();data=[]
  for i in range(a.start,a.start+a.count):
   d=e.state(i/30);im=e.capture();assert im.shape==(H,W,3);proc.stdin.write(im.tobytes());data.append({'frame':i,**d,'sha256':hashlib.sha256(im).hexdigest()})
   if i in [0,22,45,67,90,95,110,135,157,179]:Image.fromarray(im).save(D/f'frame_{i:03d}.jpg',quality=95)
  proc.stdin.close();assert proc.wait()==0;(D/f'seg_{a.start:03d}.json').write_text(json.dumps({'native':[W,H],'frames':data,'elapsed':time.perf_counter()-t0},indent=2));print(out,round(time.perf_counter()-t0,2),flush=True)
