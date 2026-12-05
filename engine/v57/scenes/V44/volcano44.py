import os, argparse, time, subprocess, math
os.environ.setdefault('VTK_DEFAULT_OPENGL_WINDOW','vtkEGLRenderWindow')
os.environ.setdefault('LP_NUM_THREADS','5')
import numpy as np, vtk, cv2
from vtk.util.numpy_support import numpy_to_vtk, vtk_to_numpy, numpy_to_vtkIdTypeArray
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image
from pathlib import Path
D=Path(__file__).parent
p=argparse.ArgumentParser();p.add_argument('--width',type=int,default=1080);p.add_argument('--height',type=int,default=1920);p.add_argument('--start',type=int,default=0);p.add_argument('--count',type=int,default=0);p.add_argument('--output',default='preview.png');p.add_argument('--baseline',action='store_true');p.add_argument('--no-volume',action='store_true');a=p.parse_args()
W,H=a.width,a.height; rng=np.random.default_rng(44);N=241; axis=np.linspace(-18,18,N,dtype=np.float32); X,Y=np.meshgrid(axis,axis); R=np.hypot(X,Y);theta=np.arctan2(Y,X);dx=axis[1]-axis[0]
def noise(shape,sigma):
 q=gaussian_filter(rng.standard_normal(shape).astype('f'),sigma);return q/(q.std()+1e-6)
n1=noise(X.shape,9);n2=noise(X.shape,3);n3=noise(X.shape,.8)
# Eroded cone: irregular radial ridges, crater depression, and winding breach on near slope.
rmod=R*(1+.075*np.sin(theta*5+.7)+.04*np.sin(theta*9+R*.32));cone=10.4*np.exp(-((rmod/6.9)**1.34));rim=1.45*np.exp(-((R-1.75)/.63)**2);crater=-3.35*np.exp(-(R/1.38)**4)
center=.78*np.sin((-Y-2)*.53)+.075*(-Y-2);channel=np.exp(-((X-center)/(.45+.035*np.maximum(-Y,0)))**2)*(1/(1+np.exp((Y+1.5)*4)))
ridges=(.55*np.sin(theta*12+R*.35)+.24*np.sin(theta*22-R*.62))*np.exp(-((R-5)/5)**2)*np.clip(R/2,0,1)
base=.20*np.sin(X*.31+Y*.17)+.18*np.cos(Y*.39-X*.22)
Z=(cone+rim+crater+base+ridges+.35*n1+.10*n2+.04*n3-1.03*channel*np.exp(-np.maximum(-Y-3,0)/15)).astype('f')
# Flatten distant terrain gradually to a broad volcanic plain.
Z=np.maximum(Z,-.45)
# Conservative local downhill transport, no momentum/pressure or physical units.
source=np.exp(-((X-.10)/.42)**2-((Y+2.15)/.48)**2);source/=source.sum();source=source.astype('f')
cache=D/'flow_cache.npz'
if not cache.exists():
 h=np.zeros_like(Z);heat=np.zeros_like(Z);states=[];temps=[];mass_added=0.;cooled=0.
 for k in range(430+120*5):
  inj=1.2*(1+.25*np.sin(k*.035));h+=source*inj;heat+=source*inj;mass_added+=inj
  head=Z+h*.8; outs=[]
  for dim,sgn in [(0,1),(0,-1),(1,1),(1,-1)]:
   drop=np.maximum(head-np.roll(head,sgn,axis=dim),0)
   if dim==0:drop[0 if sgn==1 else -1,:]=0
   else:drop[:,0 if sgn==1 else -1]=0
   outs.append(drop)
  total=sum(outs); frac=np.minimum(.60,total*.39); transfer=h*frac;temp=heat/np.maximum(h,1e-8); dh=-transfer;de=-transfer*temp
  for out,(dim,sgn) in zip(outs,[(0,1),(0,-1),(1,1),(1,-1)]):
   f=transfer*out/np.maximum(total,1e-8);dh+=np.roll(f,-sgn,axis=dim);de+=np.roll(f*temp,-sgn,axis=dim)
  h=np.maximum(h+dh,0);heat=np.maximum(heat+de,0)*.9975
  if k>=430 and (k-430)%5==0:states.append(h.copy());temps.append((heat/np.maximum(h,1e-8)).copy())
 np.savez_compressed(cache,h=np.asarray(states,dtype='f'),temp=np.asarray(temps,dtype='f'),mass_added=mass_added,mass_final=h.sum())
c=np.load(cache);states=c['h'];temps=c['temp'];print('flow mass',float(c['mass_final']),float(c['mass_added']),'states',states.shape,flush=True)
ren=vtk.vtkRenderer();ren.SetBackground(.095,.11,.155);ren.SetBackground2(.29,.32,.39);ren.GradientBackgroundOn();ren.AutomaticLightCreationOff();win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.AddRenderer(ren);win.SetSize(W,H);win.SetMultiSamples(0);ren.SetUseFXAA(True)
for pos,col,intensity in [((-20,-12,25),(1,.83,.65),1.22),((18,-13,10),(.55,.68,1),.52),((5,20,26),(1,.52,.28),.82)]:
 l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,3);l.SetColor(*col);l.SetIntensity(intensity);ren.AddLight(l)
# Mesh grid with explicit point normals and RGB. Native VTK rasterization.
ids=np.arange(N*N).reshape(N,N);tri=np.concatenate([np.stack([ids[:-1,:-1],ids[:-1,1:],ids[1:,1:]],-1).reshape(-1,3),np.stack([ids[:-1,:-1],ids[1:,1:],ids[1:,:-1]],-1).reshape(-1,3)])
def cells(f):
 q=vtk.vtkCellArray();q.SetData(numpy_to_vtkIdTypeArray(np.arange(0,3*(len(f)+1),3,dtype=np.int64),deep=True),numpy_to_vtkIdTypeArray(np.ascontiguousarray(f.ravel(),dtype=np.int64),deep=True));return q
def grid(z,colors):
 d=vtk.vtkPolyData(); pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(np.stack([X,Y,z],-1).reshape(-1,3).astype('f'),deep=True));d.SetPoints(pts);d.SetPolys(cells(tri));sc=numpy_to_vtk(np.ascontiguousarray(colors.reshape(-1,3),dtype=np.uint8),deep=True);sc.SetName('RGB');d.GetPointData().SetScalars(sc);n=numpy_to_vtk(np.zeros((N*N,3),dtype='f'),deep=True);n.SetName('Normals');d.GetPointData().SetNormals(n);return d

def setnorm(d,z):
 gy,gx=np.gradient(z,dx);n=np.stack([-gx,-gy,np.ones_like(z)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True);arr=d.GetPointData().GetNormals();vtk_to_numpy(arr)[:]=n.reshape(-1,3);arr.Modified()
def actor(d,rough=.85,ambient=.2,diffuse=.8):
 m=vtk.vtkPolyDataMapper();m.SetInputData(d);m.SetColorModeToDirectScalars();m.SetScalarModeToUsePointData();ac=vtk.vtkActor();ac.SetMapper(m);pr=ac.GetProperty();pr.SetInterpolationToPhong();pr.SetAmbient(ambient);pr.SetDiffuse(diffuse);pr.SetSpecular(.12);pr.SetSpecularPower(19);ren.AddActor(ac);return ac
# Geologic strata and fractured rock color variation. Ground heat tint recomputed from hot material.
strata=np.sin(Z*6.2+R*.36+1.9*n1);dry=np.clip((R-7)/7,0,1);rock=np.stack([65+24*dry,55+20*dry,53+12*dry],-1);rock+=(strata*7+n1*8+n2*5+n3*3)[...,None];rock=np.clip(rock,15,180).astype('f');ground=grid(Z,rock);setnorm(ground,Z);ga=actor(ground);ga.GetProperty().SetSpecular(.04)
uv=np.stack([(X+18)/36,(Y+18)/36],-1).astype('f');uvvtk=numpy_to_vtk(uv.reshape(-1,2),deep=True);uvvtk.SetName('UV');ground.GetPointData().SetTCoords(uvvtk)
if not a.baseline:
 trng=np.random.default_rng(445);fine=trng.normal(size=(1024,1024)).astype('f');coarse=gaussian_filter(fine,3);coarse/=coarse.std();medium=gaussian_filter(fine,.8);medium/=medium.std();tx=np.clip(214+18*coarse+13*medium+5*fine,140,255).astype('B');tx=np.repeat(tx[...,None],3,axis=2);imdata=vtk.vtkImageData();imdata.SetDimensions(1024,1024,1);imdata.GetPointData().SetScalars(numpy_to_vtk(tx.reshape(-1,3),deep=True));tex=vtk.vtkTexture();tex.SetInputData(imdata);tex.InterpolateOn();tex.MipmapOn();ga.SetTexture(tex)

# Molten surface: colored by transported heat and dynamic crust cracking; no dry triangles.
lava=grid(Z+.02,np.zeros(X.shape+(3,),dtype='B'));la=actor(lava,ambient=1.,diffuse=0.);la.GetProperty().LightingOn();la.GetProperty().SetSpecular(0)
# Shader microtexture adds molten filaments at sub-grid scale. Base colors carry temperature.
sp=la.GetShaderProperty();un=sp.GetFragmentCustomUniforms();un.SetUniformf('uTime',0.); heatarr=numpy_to_vtk(np.zeros(N*N,dtype='f'),deep=True);heatarr.SetName('Heat');lava.GetPointData().AddArray(heatarr);la.GetMapper().SetVBOShiftScaleMethod(0);la.GetMapper().MapDataArrayToVertexAttribute('heatIn','Heat',vtk.vtkDataObject.FIELD_ASSOCIATION_POINTS,-1)
if not a.baseline:
 sp.AddVertexShaderReplacement('//VTK::PositionVC::Dec',True,'//VTK::PositionVC::Dec\nout vec3 lavaPos; in float heatIn; out float heatVS;\n',False)
 sp.AddVertexShaderReplacement('//VTK::PositionVC::Impl',True,'//VTK::PositionVC::Impl\nlavaPos=vertexMC.xyz; heatVS=heatIn;\n',False)
 sp.AddFragmentShaderReplacement('//VTK::PositionVC::Dec',True,'''//VTK::PositionVC::Dec
in vec3 lavaPos; in float heatVS;
float hh(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float nn(vec2 p){vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);return mix(mix(hh(i),hh(i+vec2(1,0)),f.x),mix(hh(i+vec2(0,1)),hh(i+vec2(1,1)),f.x),f.y);}
float ridge(vec2 p){vec2 i=floor(p),f=fract(p);float a=10.,b=10.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y);vec2 o=vec2(hh(i+g),hh(i+g+17.));float d=length(g+o-f);if(d<a){b=a;a=d;}else if(d<b){b=d;}}return b-a;}
''',False)
 sp.AddFragmentShaderReplacement('//VTK::TCoord::Impl',True,'''//VTK::TCoord::Impl\nvec2 p=lavaPos.xy;vec2 q=p*5.4+vec2(.1*uTime,.6*uTime);q+=vec2(nn(q*.45),nn(q*.4+11.))*1.1;float edge=1.-smoothstep(.025,.14,ridge(q));float n=nn(q*2.6);float hot=clamp(heatVS,0.,1.);vec3 crust=mix(vec3(.07,.035,.027),vec3(.30,.075,.018),hot)*(0.7+n*.8);vec3 glow=mix(vec3(.89,.13,.009),vec3(1.,.88,.22),smoothstep(.20,.92,hot)*(.70+.30*n));float f=clamp(edge*.94+smoothstep(.27,.73,nn(q*.55))*.86+.24*hot,0.,1.);vec3 col=mix(crust,glow,f)*(.78+.22*hot);gl_FragData[0]=vec4(col,1.);''',False)
# Scattered irregular basalt blocks, one shared glyph mesh.
sphere=vtk.vtkSphereSource();sphere.SetThetaResolution(7);sphere.SetPhiResolution(5);sphere.Update();rd=sphere.GetOutput();rp=vtk_to_numpy(rd.GetPoints().GetData());rp[:]*=(1+.23*np.sin(rp[:,0]*12+rp[:,2]*7))[:,None];rd.GetPoints().Modified()
num=370;rx=rng.uniform(-12,12,num);ry=rng.uniform(-15,9,num);ix=np.clip(np.rint((rx-axis[0])/dx).astype(int),0,N-1);iy=np.clip(np.rint((ry-axis[0])/dx).astype(int),0,N-1);good=(np.hypot(rx,ry)>3)&(states[-1,iy,ix]<.018);rx=rx[good];ry=ry[good];ix=ix[good];iy=iy[good];sz=rng.uniform(.055,.26,len(rx));points=np.c_[rx,ry,Z[iy,ix]+sz*.14].astype('f');rocks=vtk.vtkPolyData();pp=vtk.vtkPoints();pp.SetData(numpy_to_vtk(points,deep=True));rocks.SetPoints(pp);sc=numpy_to_vtk(sz.astype('f'),deep=True);sc.SetName('size');rocks.GetPointData().AddArray(sc);gm=vtk.vtkGlyph3DMapper();gm.SetInputData(rocks);gm.SetSourceData(rd);gm.SetScaleArray('size');gm.SetScaleModeToScaleByMagnitude();gm.SetScaleFactor(2.);gm.ScalarVisibilityOff();ra=vtk.vtkActor();ra.SetMapper(gm);ra.GetProperty().SetColor(.17,.135,.12);ra.GetProperty().SetAmbient(.2);ren.AddActor(ra)
# Animated ballistic incandescent particles, deterministic seed and lifetime.
num=650;phase=rng.random(num);ang=rng.uniform(0,2*np.pi,num);speed=rng.uniform(.4,2.7,num);rise=rng.uniform(2.2,6,num);life=rng.uniform(.7,1.65,num);sz=rng.uniform(.012,.048,num);pcloud=vtk.vtkPolyData();pts=vtk.vtkPoints();pts.SetData(numpy_to_vtk(np.zeros((num,3),'f'),deep=True));pcloud.SetPoints(pts);ss=numpy_to_vtk(sz.astype('f'),deep=True);ss.SetName('size');pcloud.GetPointData().AddArray(ss);sm=vtk.vtkSphereSource();sm.SetThetaResolution(5);sm.SetPhiResolution(4);sm.Update();gm=vtk.vtkGlyph3DMapper();gm.SetInputData(pcloud);gm.SetSourceConnection(sm.GetOutputPort());gm.SetScaleArray('size');gm.SetScaleModeToScaleByMagnitude();gm.SetScaleFactor(2);gm.ScalarVisibilityOff();pa=vtk.vtkActor();pa.SetMapper(gm);pa.GetProperty().LightingOff();pa.GetProperty().SetColor(1,.38,.07);ren.AddActor(pa)
# True 3D scalar volume, animated procedural ash density, not fluid simulation.
vol=None
if not a.no_volume and not a.baseline:
 nv=(56,56,80);vx=np.linspace(-5,8,nv[0],dtype='f');vy=np.linspace(-5,5,nv[1],dtype='f');vz=np.linspace(7.2,20.7,nv[2],dtype='f');ZZ,YY,XX=np.meshgrid(vz,vy,vx,indexing='ij');img=vtk.vtkImageData();img.SetDimensions(*nv);img.SetOrigin(vx[0],vy[0],vz[0]);img.SetSpacing(vx[1]-vx[0],vy[1]-vy[0],vz[1]-vz[0]);den=numpy_to_vtk(np.zeros(np.prod(nv),dtype='f'),deep=True);img.GetPointData().SetScalars(den);vm=vtk.vtkSmartVolumeMapper();vm.SetInputData(img);vm.SetRequestedRenderModeToGPU();vm.SetSampleDistance(.30);ct=vtk.vtkColorTransferFunction();ct.AddRGBPoint(0,.30,.28,.29);ct.AddRGBPoint(.3,.32,.29,.29);ct.AddRGBPoint(1,.12,.115,.125);op=vtk.vtkPiecewiseFunction();op.AddPoint(0,0);op.AddPoint(.06,0);op.AddPoint(.25,.11);op.AddPoint(.6,.31);op.AddPoint(1,.42);pr=vtk.vtkVolumeProperty();pr.SetColor(ct);pr.SetScalarOpacity(op);pr.SetScalarOpacityUnitDistance(.42);pr.SetInterpolationTypeToLinear();pr.ShadeOff();vol=vtk.vtkVolume();vol.SetMapper(vm);vol.SetProperty(pr);ren.AddVolume(vol)
 nrng=np.random.default_rng(449);nn0=nrng.standard_normal(ZZ.shape).astype('f');smoke_noise=gaussian_filter(nn0,3.2);smoke_noise/=smoke_noise.std();smoke_detail=gaussian_filter(nn0,1.0);smoke_detail/=smoke_detail.std()
cam=ren.GetActiveCamera();cam.SetViewUp(0,0,1);cap=vtk.vtkWindowToImageFilter();cap.SetInput(win);cap.SetInputBufferTypeToRGB();cap.ReadFrontBufferOff();cap.ShouldRerenderOff()
def frame(i):
 t=i/30;h=states[min(i,119)];temp=temps[min(i,119)];z=Z+.024+np.minimum(h*.44,.65);active=h>.018;mask=np.any(active.ravel()[tri],axis=1)&(np.mean(h.ravel()[tri],axis=1)>.016);lava.SetPolys(cells(tri[mask]));vtk_to_numpy(lava.GetPoints().GetData())[:,2]=z.ravel();lava.GetPoints().GetData().Modified();lava.GetPoints().Modified();
 colors=np.stack([np.clip(.40+temp*.65,0,1),.07+temp*.38,.018+temp*.06],-1)
 if not a.baseline:
  qx=X*3.7+1.15*n1+.15*t;qy=Y*3.4+1.1*n2+.55*t;crack=np.maximum(np.exp(-np.abs(np.sin(qx+np.sin(qy*.8)))*6),np.exp(-np.abs(np.sin(qy+np.sin(qx*.8)))*7));f=np.clip(.25+.63*crack+.30*temp+.14*n2,0,1);cold=np.stack([.10+.11*temp,.025+.05*temp,.018+.01*temp],-1);hot=np.stack([.99+0*temp,.15+.70*temp,.012+.17*temp**2],-1);colors=cold*(1-f[...,None])+hot*f[...,None]
 vtk_to_numpy(lava.GetPointData().GetScalars())[:]=(colors.reshape(-1,3)*255).astype('B');lava.GetPointData().GetScalars().Modified();setnorm(lava,z);vtk_to_numpy(heatarr)[:]=temp.ravel();heatarr.Modified();lava.Modified();un.SetUniformf('uTime',t)
 glow=gaussian_filter(np.clip(h*.9,0,1)*temp,2.8);groundcol=rock+glow[...,None]*np.array([130,35,3]);vtk_to_numpy(ground.GetPointData().GetScalars())[:]=np.clip(groundcol,0,255).reshape(-1,3);ground.GetPointData().GetScalars().Modified();ground.Modified()
 age=(phase+t/life)%1*life;xx=np.cos(ang)*speed*age;yy=np.sin(ang)*speed*age;zz=9.45+rise*age-3.8*age**2;live=(zz>9.2)&(age<life*.92);arr=vtk_to_numpy(pts.GetData());arr[:]=np.c_[xx,yy,np.where(live,zz,-50)];pts.GetData().Modified();pts.Modified();pcloud.Modified()
 if vol is not None:
  # expanding rising billows, wind advection and multiscale density modulation
  v=np.maximum(ZZ-9.2,0);cx=.20*v+.035*v*v+.5*np.sin(v*.62-t*.8);cy=.25*np.sin(v*.8+t*.5);radius=.42+.22*v;core=np.exp(-(((XX-cx)**2+(YY-cy)**2)/(radius**2+1e-5))*1.7);texture=np.clip(.54+.24*np.roll(smoke_noise,int(t*8),axis=0)+.095*np.roll(smoke_detail,int(t*12),axis=0),.04,1.2);profile=np.clip(v/.7,0,1)*np.clip((20.5-ZZ)/2.5,0,1);density=np.clip(core*profile*texture*1.85,0,1);vtk_to_numpy(den)[:]=density.ravel();den.Modified();img.Modified()
 if i<60:
  angle=.29+.19*t/2;dist=37-2.5*t/2;cam.SetPosition(dist*np.sin(angle),-dist*np.cos(angle),18.5-.8*t);cam.SetFocalPoint(0,-1.5,8.8);cam.SetViewAngle(37)
 else:
  q=(t-2)/2;angle=.43+.10*q;dist=22-2*q;cam.SetPosition(dist*np.sin(angle),-dist*np.cos(angle)-3,15-1.5*q);cam.SetFocalPoint(.1,-4.8,5.1);cam.SetViewAngle(36)
 ren.ResetCameraClippingRange();win.Render();cap.Modified();cap.Update();im=vtk_to_numpy(cap.GetOutput().GetPointData().GetScalars()).reshape(H,W,3)[::-1].copy()
 if not a.baseline:
  # Selective low-intensity image-space bloom on orange emissive pixels; not physical GI.
  f=im.astype('f')/255.;mask=np.clip((f[:,:,0]-.63)*3,0,1)*np.clip((f[:,:,0]-f[:,:,2]-.30)*2,0,1);small=cv2.resize(f*mask[...,None],(max(W//6,1),max(H//6,1)));bl=cv2.GaussianBlur(small,(0,0),2.1);bl=cv2.resize(bl,(W,H));f=np.clip(f+.23*bl,0,1);im=(f*255).astype('B')
 return im
if not a.count:
 Image.fromarray(frame(a.start)).save(D/a.output);(D/'backend.txt').write_text(win.ReportCapabilities());print('still done',flush=True)
else:
 cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(D/a.output)];proc=subprocess.Popen(cmd,stdin=subprocess.PIPE);st=time.perf_counter()
 for i in range(a.start,a.start+a.count):
  proc.stdin.write(frame(i).tobytes());
  if (i-a.start)%10==0:print('frame',i,round(time.perf_counter()-st,2),flush=True)
 proc.stdin.close();assert proc.wait()==0;print('done',time.perf_counter()-st,flush=True)
