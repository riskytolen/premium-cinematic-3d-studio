import sys,time,subprocess
import base as b
import production as p
import vtk,numpy as np
from vtk.util.numpy_support import numpy_to_vtk
from PIL import Image
from pathlib import Path
D=Path(__file__).parent

def mesh(pts,faces,uv):
 q=vtk.vtkPoints();q.SetData(numpy_to_vtk(np.array(pts,np.float32),deep=True));c=vtk.vtkCellArray()
 for f in faces:
  c.InsertNextCell(len(f))
  for i in f:c.InsertCellPoint(int(i))
 m=vtk.vtkPolyData();m.SetPoints(q);m.SetPolys(c);m.GetPointData().SetTCoords(numpy_to_vtk(np.array(uv,np.float32),deep=True));tr=vtk.vtkTriangleFilter();tr.SetInputData(m);norm=vtk.vtkPolyDataNormals();norm.SetInputConnection(tr.GetOutputPort());norm.SetFeatureAngle(40);norm.ConsistencyOn();norm.AutoOrientNormalsOn();norm.Update();return norm.GetOutput()
def involute(n):
 r=n*.05;root=r-.125;tip=r+.1;rb=r*np.cos(np.deg2rad(20));inv=lambda x:np.tan(x)-x;rad=np.linspace(max(root,rb),tip,8);a=np.pi/(2*n)+inv(np.deg2rad(20))-inv(np.arccos(rb/rad));pts=[]
 for i in range(n):
  seq=[(-np.pi/n,root),(-a[0]-.012,root)]+list(zip(-a,rad))+[(0,tip)]+list(zip(a[::-1],rad[::-1]))+[(a[0]+.012,root)]
  pts += [(rr*np.cos(i*2*np.pi/n+ang),rr*np.sin(i*2*np.pi/n+ang)) for ang,rr in seq]
 return np.array(pts)
def circle(r,n=72):
 a=np.arange(n)*2*np.pi/n;return np.c_[r*np.cos(a),r*np.sin(a)]
def ring(prof,inner,h,bev=.025):
 n=len(prof);r=np.linalg.norm(prof,axis=1);u=prof/r[:,None];loops=[]
 for z,rr in [(-h/2,r-bev),(-h/2+bev,r),(h/2-bev,r),(h/2,r-bev),(h/2,np.full(n,inner+bev)),(h/2-bev,np.full(n,inner)),(-h/2+bev,np.full(n,inner)),(-h/2,np.full(n,inner+bev))]:loops.append(np.c_[u*rr[:,None],np.full(n,z)])
 pts=np.concatenate(loops);faces=[(j*n+i,j*n+(i+1)%n,((j+1)%8)*n+(i+1)%n,((j+1)%8)*n+i) for j in range(8) for i in range(n)];return mesh(pts,faces,pts[:,:2]/(2*r.max()+.2)+.5)
def washer(ro,ri,h):return ring(circle(ro),ri,h,min(.012,h*.22,(ro-ri)*.22))
def rect(w,d,r):
 pts=[]
 for x,y,a in [(w/2-r,d/2-r,0),(-w/2+r,d/2-r,90),(-w/2+r,-d/2+r,180),(w/2-r,-d/2+r,270)]:
  for t in np.linspace(a,a+90,8):pts.append((x+r*np.cos(np.deg2rad(t)),y+r*np.sin(np.deg2rad(t))))
 return np.array(pts)
def box(w,d,h,r=.08,bev=.025):
 r=min(r,w*.45,d*.45);bev=min(bev,h*.23,w*.15,d*.15);loops=[]
 for z,off in [(-h/2,bev),(-h/2+bev,0),(h/2-bev,0),(h/2,bev)]:loops.append(np.c_[rect(w-2*off,d-2*off,max(.004,r-off)),np.full(32,z)])
 n=32;pts=np.concatenate(loops);faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(3) for i in range(n)];faces+=[tuple(reversed(range(n))),tuple(range(3*n,4*n))];return mesh(pts,faces,pts[:,:2]/[w,d]+.5)
def setup(mode):
 if mode=='baseline':p.setup(True);return
 for a,k in list(b.scene):
  m=a.GetMapper().GetInput();dims=np.array(m.GetBounds())[1::2]-np.array(m.GetBounds())[::2]
  if m.GetNumberOfPoints()==24 and min(dims)>.04:a.GetMapper().SetInputData(box(*dims))
 for g,n,r,col in zip(b.gears,[26,18],[1.3,.9],[(.78,.82,.86),(.9,.59,.27)]):
  parts=list(g.GetParts());parts[0].GetMapper().SetInputData(ring(involute(n),r*.68,.32,.026));parts[1].VisibilityOff()
  for z,ro,ri,h in [(.215,r*.67,r*.60,.055),(.255,r*.31,r*.25,.09),(.32,r*.24,r*.15,.055)]:b.add(washer(ro,ri,h),col,.9,.29,(0,0,z),'metal',g)
  for j in range(6):
   a=j*np.pi/3;x=r*.23*np.cos(a);y=r*.23*np.sin(a);b.add(washer(.095,.045,.025),(.35,.39,.43),.88,.32,(x,y,.285),g=g);b.add(ring(circle(.067,6),.028,.065,.008),(.62,.66,.69),.82,.27,(x,y,.32),g=g)
  for rr in [r*.78,r*.82]:b.add(washer(rr,rr-.015,.018),(.42,.46,.49),.85,.36,(0,0,.176),g=g)
 for yy in [-1,1.2]:
  b.add(washer(.57,.43,.10),(.42,.46,.50),.82,.34,(0,yy,.42))
  for j in range(8):
   a=j*np.pi/4;b.add(washer(.055,.023,.035),(.55,.59,.62),.8,.3,(.54*np.cos(a),yy+.54*np.sin(a),.49))
 for sx in [-1,1]:
  for y in [-2,-.8,.5,1.75]:b.add(box(.26,.14,.19),(.20,.24,.30),.65,.48,(sx*1.62,y,.22))
 p.setup(True)
def arch_setup():
 b.ren.RemoveAllViewProps();b.scene.clear();b.ren.SetBackground(.05,.075,.10);b.ren.SetBackground2(.18,.24,.31)
 def part(w,d,h,pos,col,m=0,r=.55):return b.add(box(w,d,h),col,m,r,pos)
 part(12,12,.22,(0,0,-.2),(.18,.22,.24),0,.85);part(5.6,3.5,.28,(0,0,.05),(.58,.54,.48),0,.77)
 for k in range(3):
  z=.3+k*1.28;part(5.1,3.1,.18,(0,0,z),(.72,.68,.60),0,.7)
  for x in [-2.35,-1.55,-.77,0,.77,1.55,2.35]:part(.095,.16,1.10,(x,-1.43,z+.62),(.22,.26,.29),.65,.38)
  for x in [-1.95,-1.16,-.39,.39,1.16,1.95]:part(.67,.075,.98,(x,-1.37,z+.62),(.12,.27,.34),.45,.18)
  for x in [-2.48,2.48]:part(.14,2.96,1.12,(x,0,z+.62),(.60,.57,.52),0,.7)
  for y in [-1.45,1.45]:part(5.0,.1,.065,(0,y,z+1.13),(.45,.43,.38),.2,.6)
 part(5.4,3.4,.23,(0,0,4.12),(.74,.71,.64),0,.65);part(4.7,2.7,.14,(0,0,4.30),(.24,.27,.28),.25,.65)
 for x in [-2.65,2.65]:part(.24,.23,3.85,(x,-1.35,2.1),(.48,.40,.28),.2,.52)
 for i in range(4):part(2.2,.28,.09,(0,-1.95-i*.24,.06-i*.025),(.52,.49,.44),0,.82)
 for x in [-3.4,3.4]:
  part(.85,.85,.35,(x,-.9,.12),(.42,.38,.32),0,.8);s=vtk.vtkSphereSource();s.SetThetaResolution(18);s.SetPhiResolution(12);s.SetRadius(.27);s.Update()
  for j in range(9):
   a=j*2.4;leaf=b.add(s.GetOutput(),(.13+.025*(j%3),.30+.025*(j%4),.16),0,.8,(x+.23*np.cos(a),-.9+.23*np.sin(a),.39+.12*(j%3)));leaf.SetScale(.9,.8,1.25)
 # V5.7: facade mullions, recessed side glazing, horizontal sunshades,
 # rooftop parapets and equipment, paved forecourt, landscaping and bollards.
 for k in range(3):
  z=.3+k*1.28
  for sx in [-1,1]:
   for yy in [-.91,.0,.91]:
    part(.045,.68,.86,(sx*2.565,yy,z+.63),(.10,.22,.29),.35,.23)
    for dy in [-.35,.35]:part(.075,.045,.98,(sx*2.61,yy+dy,z+.63),(.48,.49,.46),.4,.4)
   part(.20,2.95,.10,(sx*2.60,0,z+1.13),(.72,.70,.65),0,.68)
  for xx in [-1.95,-1.16,-.39,.39,1.16,1.95]:
   part(.70,.24,.075,(xx,-1.49,z+1.12),(.63,.61,.55),.2,.5)
   part(.68,.07,.04,(xx,-1.52,z+.17),(.55,.54,.48),.3,.45)
 for y in [-1.50,1.50]:part(5.25,.095,.22,(0,y,4.39),(.68,.66,.59),0,.68)
 for x in [-2.57,2.57]:part(.095,2.92,.22,(x,0,4.39),(.68,.66,.59),0,.68)
 for x in [-.65,.65]:
  part(.85,.64,.30,(x,.58,4.49),(.32,.38,.40),.35,.5)
  for j in range(6):part(.71,.035,.022,(x,.35+j*.09,4.652),(.19,.23,.26),.6,.45)
 for i in range(7):
  for j in range(3):part(.70,.42,.028,(-2.34+i*.78,-2.35-j*.49,-.035),(.39+.018*((i+j)%3),.42,.43),0,.79)
 for sx in [-1,1]:
  for j in range(3):
   x=sx*(1.75+j*.45);part(.085,.085,.43,(x,-3.77,.14),(.21,.25,.28),.55,.5);part(.092,.092,.05,(x,-3.77,.38),(.67,.57,.32),.6,.4)
 b.style(True)
 for l in b.ren.GetLights():l.SetIntensity(l.GetIntensity()*.72)
 b.ren.SetSSAORadius(.42)
 global roof_parts;roof_parts=[(a,a.GetPosition()[2]) for a,k in b.scene if a.GetPosition()[2]>4]
def gear_state(t):
 p.state(t);c=b.ren.GetActiveCamera();c.SetPosition(*(np.array(c.GetPosition())*1.13));c.SetFocalPoint(0,0,.6);b.ren.ResetCameraClippingRange()
def arch_state(t):
 u=np.clip(t/0.9,0,1);u=u*u*(3-2*u)
 for a,z in roof_parts:a.SetPosition(a.GetPosition()[0],a.GetPosition()[1],z+1.0*(1-u))
 c=b.ren.GetActiveCamera();a=.60+.12*t;c.SetPosition(14*np.sin(a),-14*np.cos(a),9.2);c.SetFocalPoint(0,0,2.2);c.SetViewUp(0,0,1);c.SetViewAngle(44);b.ren.ResetCameraClippingRange()
def capture():return p.post(b.capture(),p.depth())
def render(mode,start=0,count=0,W=720,H=1280):
 b.win.SetSize(W,H)
 if mode=='arch':arch_setup();fn=arch_state
 else:setup(mode);fn=gear_state
 if mode=="shadow":b.ren.SetUseSSAO(False);b.ren.SetUseShadows(True)
 fn(start/30);b.capture();s=time.perf_counter()
 if not count:
  fn(1.2);im=capture();Image.fromarray(im).save(D/(mode+'.png'));print(mode,'points',sum(a.GetMapper().GetInput().GetNumberOfPoints() for a,k in b.scene),'actors',len(b.scene),'seconds',time.perf_counter()-s,flush=True);(D/(mode+'_backend.txt')).write_text(b.win.ReportCapabilities());return
 out=D/f'{mode}_{start:03d}.mp4';proc=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r','30','-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
 for i in range(start,start+count):
  fn(i/30);proc.stdin.write(capture().tobytes())
  if i%15==0:print(mode,i,round(time.perf_counter()-s,2),flush=True)
 proc.stdin.close();assert proc.wait()==0;print('done',mode,count,round(time.perf_counter()-s,2),flush=True)
if __name__=='__main__':render(sys.argv[1],*map(int,sys.argv[2:]))
