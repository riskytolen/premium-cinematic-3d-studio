"""New product and astronomical demonstration assets, VTK only."""
import numpy as np, vtk
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
from scipy.ndimage import gaussian_filter
from PIL import Image,ImageDraw,ImageFont

def setup(theme,w,h,expose=False):
 r=vtk.vtkRenderer();r.SetBackground(.014,.021,.038);r.SetBackground2(.13,.18,.24);r.GradientBackgroundOn();r.AutomaticLightCreationOff();win=vtk.vtkRenderWindow();win.SetOffScreenRendering(1);win.AddRenderer(r);win.SetSize(w,h);win.SetMultiSamples(0);r.SetUseFXAA(True)
 def tex(a,srgb=False):
  a=np.ascontiguousarray(a);hh,ww,c=a.shape;im=vtk.vtkImageData();im.SetDimensions(ww,hh,1);im.GetPointData().SetScalars(numpy_to_vtk(a.reshape(-1,c),deep=True));t=vtk.vtkTexture();t.SetInputData(im);t.SetColorModeToDirectScalars();t.InterpolateOn();t.MipmapOn();t.SetUseSRGBColorSpace(srgb);return t
 def actor(data,col,metal=0,rough=.5,group=None):
  m=vtk.vtkPolyDataMapper();m.SetInputData(data);a=vtk.vtkActor();a.SetMapper(m);p=a.GetProperty();p.SetInterpolationToPBR();p.SetColor(*col);p.SetMetallic(metal);p.SetRoughness(rough);(group.AddPart(a) if group else r.AddActor(a));return a
 def lathe(profile,n=128):
  z,rad=np.array(profile).T;th=np.arange(n+1)*2*np.pi/n;pts=np.stack([rad[:,None]*np.cos(th),rad[:,None]*np.sin(th),np.broadcast_to(z[:,None],(len(z),n+1))],-1).reshape(-1,3);cells=vtk.vtkCellArray()
  for j in range(len(z)-1):
   for i in range(n):
    k=j*(n+1)+i;cells.InsertNextCell(4,[k,k+1,k+n+2,k+n+1])
  d=vtk.vtkPolyData();p=vtk.vtkPoints();p.SetData(numpy_to_vtk(pts,deep=True));d.SetPoints(p);d.SetPolys(cells);uv=np.stack(np.meshgrid(np.linspace(0,1,n+1),np.linspace(0,1,len(z))),-1).reshape(-1,2);ar=numpy_to_vtk(uv,deep=True);d.GetPointData().SetTCoords(ar);normal=vtk.vtkPolyDataNormals();normal.SetInputData(d);normal.SplittingOff();normal.ConsistencyOn();normal.Update();return normal.GetOutput()
 root=vtk.vtkAssembly();r.AddActor(root);cam=r.GetActiveCamera();cam.SetViewUp(0,0,1)
 if theme=='product':
  yy,xx=np.mgrid[0:96,0:192];u=xx/192;v=yy/96;env=np.zeros((96,192,3),np.float32);env[:]=[.10,.13,.18]
  for cx,cy,sx,sy,I,col in [(.12,.58,.035,.23,3.0,[1,.85,.65]),(.53,.72,.10,.10,2.4,[.7,.85,1]),(.82,.50,.045,.25,3.4,[.85,.94,1])]:env+=np.exp(-((np.minimum(abs(u-cx),1-abs(u-cx))/sx)**4+((v-cy)/sy)**4))[...,None]*I*np.array(col)
  r.SetEnvironmentTexture(tex(env));r.UseImageBasedLightingOn();r.SetUseSSAO(True);r.SetSSAORadius(.28);r.SetSSAOKernelSize(24);r.SSAOBlurOn()
  for pos,c,I in [((-4,-5,6),(1,.88,.73),1.1),((4,-3,4),(.63,.81,1),.6),((2,4,6),(.73,.87,1),1.2)]:
   l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,1.6);l.SetColor(*c);l.SetIntensity(I);r.AddLight(l)
  # Solid anodized aluminum fragrance atomizer; no simulated glass claim.
  actor(lathe([(0,0),(0,.62),(.035,.70),(.10,.75),(.18,.76),(2.38,.76),(2.48,.74),(2.55,.64),(2.58,0)]),(.055,.19,.21),.82,.25,root)
  actor(lathe([(2.55,0),(2.55,.44),(2.59,.50),(2.68,.50),(2.72,.46),(2.72,0)]),(.72,.48,.19),.90,.24,root)
  actor(lathe([(2.69,0),(2.69,.55),(2.74,.60),(3.20,.60),(3.27,.55),(3.28,0)]),(.12,.15,.17),.84,.29,root)
  for z in [.13,.19,2.36,2.42,2.77,3.15]:actor(lathe([(z,.60 if z>2.7 else .755),(z+.012,.605 if z>2.7 else .766),(z+.022,.60 if z>2.7 else .755)]),(.72,.50,.24),.9,.25,root)
  actor(lathe([(-.24,0),(-.24,1.25),(-.19,1.35),(-.04,1.35),(0,1.30),(0,0)]),(.10,.12,.15),.65,.31)
  actor(lathe([(-.35,0),(-.35,8),(-.26,8),(-.26,0)]),(.05,.065,.08),.10,.52)
  # Texture-backed label, UV mapped to a curved patch facing camera.
  im=Image.new('RGB',(640,512),(11,43,46));dr=ImageDraw.Draw(im)
  font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf';bold='/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
  dr.rectangle((18,18,622,494),outline=(188,150,87),width=3);dr.line((150,138,490,138),fill=(188,150,87),width=2)
  for s,y,f in [('N O R A',180,ImageFont.truetype(bold,73)),('EAU DE PARFUM',290,ImageFont.truetype(font,29)),('50 ml',390,ImageFont.truetype(font,22))]:dr.text((320,y),s,font=f,anchor='mm',fill=(240,223,184))
  th=np.linspace(-np.pi/2-.59,-np.pi/2+.59,80);zz=np.linspace(.66,1.95,10);x,y=np.meshgrid(th,zz);pts=np.stack([.768*np.cos(x),.768*np.sin(x),y],-1).reshape(-1,3);poly=vtk.vtkPolyData();p=vtk.vtkPoints();p.SetData(numpy_to_vtk(pts,deep=True));poly.SetPoints(p);cc=vtk.vtkCellArray()
  for j in range(9):
   for i in range(79):k=j*80+i;cc.InsertNextCell(4,[k,k+1,k+81,k+80])
  poly.SetPolys(cc);poly.GetPointData().SetTCoords(numpy_to_vtk(np.stack(np.meshgrid(np.linspace(0,1,80),np.linspace(0,1,10)),-1).reshape(-1,2),deep=True));nn=vtk.vtkPolyDataNormals();nn.SetInputData(poly);nn.Update();label=actor(nn.GetOutput(),(1,1,1),.08,.5,root);label.GetProperty().SetBaseColorTexture(tex(np.array(im)[::-1],True))
  def state(i):
   t=i/30;az=np.deg2rad(12+12*np.sin(t*1.4));d=8.9-.9*t;cam.SetPosition(d*np.sin(az),-d*np.cos(az),3.3-.3*t);cam.SetFocalPoint(0,0,1.5);cam.SetViewAngle(36);root.SetOrientation(0,0,-9*t)
 else:
  r.GradientBackgroundOff();r.SetBackground(.006,.009,.021)
  # Fictional ringed giant, not observational astronomy data.
  rng=np.random.default_rng(49);u,v=np.meshgrid(np.linspace(0,1,1024),np.linspace(0,1,512));n=gaussian_filter(rng.normal(size=u.shape),[2,15]);n/=n.std();bands=.48+.17*np.sin(v*76+1.0*np.sin(u*18))+.12*np.sin(v*151+.5*n)+.035*n;bands=np.clip(bands,0,1);rgb=np.stack([.37+.51*bands,.26+.43*bands,.19+.33*bands],-1);s=vtk.vtkTexturedSphereSource();s.SetRadius(1.25);s.SetThetaResolution(160);s.SetPhiResolution(96);s.Update();pl=actor(s.GetOutput(),(1,1,1),0,.85,root);pl.SetTexture(tex((rgb*255).astype('B'),True));pl.GetProperty().SetInterpolationToPhong();pl.GetProperty().SetAmbient(.08);pl.GetProperty().SetDiffuse(.92)
  for j in range(44):
   a=1.53+j*.027;gap=.008 if j%9==0 else .001;rad=a+.022-gap;d=lathe([(0,a),(0,rad)],180);tone=.30+.16*np.sin(j*2.4)+.08*np.sin(j*.42);ring=actor(d,(tone+.15,tone+.07,tone),0,.9,root);ring.GetProperty().SetInterpolationToPhong();ring.GetProperty().SetAmbient(.32);ring.GetProperty().SetDiffuse(.68)
  root.SetOrientation(22,0,-20)
  l=vtk.vtkLight();l.SetLightTypeToSceneLight();l.SetPosition(-5,-5,5);l.SetFocalPoint(0,0,0);l.SetIntensity(1.2);l.SetColor(1,.93,.82);r.AddLight(l)
  # Deterministic stars as 3D points.
  pts=vtk.vtkPoints();cells=vtk.vtkCellArray();N=1600;xyz=rng.normal(size=(N,3));xyz=xyz/np.linalg.norm(xyz,axis=1)[:,None]*42
  pts.SetData(numpy_to_vtk(xyz,deep=True));
  for i in range(N):cells.InsertNextCell(1,[i])
  d=vtk.vtkPolyData();d.SetPoints(pts);d.SetVerts(cells);stars=actor(d,(.67,.78,.96));stars.GetProperty().LightingOff();stars.GetProperty().SetPointSize(1.6)
  def state(i):
   t=i/30;az=.15+.22*t;cam.SetPosition(10.8*np.sin(az),-10.8*np.cos(az),4.6-.5*t);cam.SetFocalPoint(0,0,0);cam.SetViewAngle(38);pl.SetOrientation(0,0,t*16)
 cap=vtk.vtkWindowToImageFilter();cap.SetInput(win);cap.ReadFrontBufferOff();cap.ShouldRerenderOff()
 def capture():
  r.ResetCameraClippingRange();win.Render();cap.Modified();cap.Update();return vtk_to_numpy(cap.GetOutput().GetPointData().GetScalars()).reshape(h,w,3)[::-1].copy()
 def frame(i):
  state(i);return capture()
 if expose:return state,capture,r,win
 return frame,win
