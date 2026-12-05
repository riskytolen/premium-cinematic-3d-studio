import os, math, sys, time, subprocess, json
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy,numpy_to_vtk
from PIL import Image
from pathlib import Path
P=Path(__file__).resolve().parent
W,H=map(int,os.getenv('SIZE','540x960').split('x')); FPS=int(os.getenv('FPS','30')); D=60; TAU=2*np.pi
# Coordinates: x longitudinal, y transverse, z vertical. Camera sees negative y.
steel=(.60,.67,.72); dark=(.12,.15,.18); alum=(.42,.48,.53); chrome=(.78,.83,.87); gold=(.68,.43,.16); rubber=(.026,.032,.039); red=(.65,.045,.035); blue=(.05,.48,.95)
def rgb(c): return c

def renderer():
 r=vtk.vtkRenderer();r.SetBackground(.026,.040,.063);r.SetBackground2(.12,.18,.23);r.GradientBackgroundOn();r.AutomaticLightCreationOff()
 for pos,col,inten in [((-4,-5,8),(1,.88,.75),1.1),((5,-3,5),(.66,.82,1),.85),((1,5,6),(.64,.83,1),1.5),((0,-8,0),(1,1,1),.35)]:
  l=vtk.vtkLight();l.SetPosition(*pos);l.SetFocalPoint(0,0,1);l.SetColor(*col);l.SetIntensity(inten);r.AddLight(l)
 return r

def actor(r,poly,col,metal=.0,rough=.4,opacity=1):
 m=vtk.vtkPolyDataMapper();m.SetInputData(poly);a=vtk.vtkActor();a.SetMapper(m);p=a.GetProperty();p.SetInterpolationToPBR();p.SetColor(*col);p.SetMetallic(metal);p.SetRoughness(rough);p.SetOpacity(opacity);r.AddActor(a);return a

def mesh(points,faces):
 p=vtk.vtkPoints();p.SetData(numpy_to_vtk(np.asarray(points,dtype=np.float32),deep=True));c=vtk.vtkCellArray()
 for f in faces:
  c.InsertNextCell(len(f));[c.InsertCellPoint(int(i)) for i in f]
 poly=vtk.vtkPolyData();poly.SetPoints(p);poly.SetPolys(c);n=vtk.vtkPolyDataNormals();n.SetInputData(poly);n.SplittingOn();n.SetFeatureAngle(45);n.ConsistencyOn();n.Update();return n.GetOutput()
def source(s): s.Update();return s.GetOutput()
def sphere(r,center,scale,col,metal=0,rough=.4):
 s=vtk.vtkSphereSource();s.SetThetaResolution(32);s.SetPhiResolution(24);a=actor(r,source(s),col,metal,rough);a.SetPosition(*center);a.SetScale(*(np.array(scale)*2));return a

def cube(r,center,size,col,metal=0,rough=.4):
 s=vtk.vtkCubeSource();s.SetXLength(size[0]);s.SetYLength(size[1]);s.SetZLength(size[2]);a=actor(r,source(s),col,metal,rough);a.SetPosition(*center);return a

def cyl(r,center,rad,length,col,axis='z',metal=.4,rough=.36,res=48):
 s=vtk.vtkCylinderSource();s.SetRadius(rad);s.SetHeight(length);s.SetResolution(res);a=actor(r,source(s),col,metal,rough);a.SetPosition(*center)
 if axis=='z':a.RotateX(90)
 elif axis=='x':a.RotateZ(90)
 return a

def tube(r,pts,rad,col,metal=.2,rough=.4,res=12):
 p=vtk.vtkPoints();[p.InsertNextPoint(*q) for q in pts];l=vtk.vtkCellArray();l.InsertNextCell(len(pts));[l.InsertCellPoint(i) for i in range(len(pts))];d=vtk.vtkPolyData();d.SetPoints(p);d.SetLines(l);f=vtk.vtkTubeFilter();f.SetInputData(d);f.SetRadius(rad);f.SetNumberOfSides(res);f.CappingOn();return actor(r,source(f),col,metal,rough)
def ringmesh(ro,ri,length,axis='z',start=0,end=TAU,n=64):
 pts=[];faces=[];angles=np.linspace(start,end,n+1)
 for a in angles:
  for rad,z in [(ro,-length/2),(ro,length/2),(ri,length/2),(ri,-length/2)]:
   q=(rad*np.cos(a),rad*np.sin(a),z);pts.append(q if axis=='z' else (q[0],q[2],q[1]))
 for i in range(n):
  for j in range(4):faces.append([4*i+j,4*(i+1)+j,4*(i+1)+(j+1)%4,4*i+(j+1)%4])
 if end-start<TAU-.001:faces.extend([[0,1,2,3],[4*n+3,4*n+2,4*n+1,4*n]])
 return mesh(pts,faces)
def ring(r,center,ro,ri,length,col,axis='z',metal=.4,rough=.35,start=0,end=TAU):
 a=actor(r,ringmesh(ro,ri,length,axis,start,end),col,metal,rough);a.SetPosition(*center);return a

def torus(r,center,major,minor,col,metal=0,rough=.5):
 u=np.linspace(0,TAU,65)[:-1];v=np.linspace(0,TAU,25)[:-1];pts=[((major+minor*np.cos(b))*np.cos(a),minor*np.sin(b),(major+minor*np.cos(b))*np.sin(a)) for a in u for b in v];faces=[[i*24+j,((i+1)%64)*24+j,((i+1)%64)*24+(j+1)%24,i*24+(j+1)%24] for i in range(64) for j in range(24)];a=actor(r,mesh(pts,faces),col,metal,rough);a.SetPosition(*center);return a

def group(r,actors):
 a=vtk.vtkAssembly();[r.RemoveActor(q) or a.AddPart(q) for q in []]
 for q in actors:r.RemoveActor(q);a.AddPart(q)
 r.AddActor(a);return a

def gear(r,center,rad,teeth,width,col):
 n=teeth*4;pts=[];faces=[]
 for i in range(n):
  ang=TAU*i/n;rr=rad*(1 if i%4 in (1,2) else .87)
  pts.extend([(rr*np.cos(ang),-width/2,rr*np.sin(ang)),(rr*np.cos(ang),width/2,rr*np.sin(ang))])
 pts.extend([(0,-width/2,0),(0,width/2,0)])
 for i in range(n):
  j=(i+1)%n;faces.extend([[2*i,2*j,2*j+1,2*i+1],[2*n,2*j,2*i],[2*n+1,2*i+1,2*j+1]])
 a=actor(r,mesh(pts,faces),col,.42,.28);a.SetPosition(*center);return a

def wheel(r,x,z,scale=1):
 parts=[torus(r,(0,0,0),.58*scale,.13*scale,rubber,0,.7),ring(r,(0,0,0),.49*scale,.42*scale,.16*scale,dark,'y',.4),cyl(r,(0,0,0),.16*scale,.31*scale,steel,'y')]
 for i in range(5):
  a=i*TAU/5; b=a+.35;parts.append(tube(r,[(.12*scale*np.cos(a),0,.12*scale*np.sin(a)),(.30*scale*np.cos(b),0,.30*scale*np.sin(b)),(.45*scale*np.cos(a),0,.45*scale*np.sin(a))],.038*scale,alum,.5))
 parts += [ring(r,(0,-.17*scale,0),.34*scale,.21*scale,.035*scale,chrome,'y',.65)]
 for i in range(14):
  a=i*TAU/14;parts.append(cyl(r,(.28*scale*np.cos(a),-.195*scale,.28*scale*np.sin(a)),.018*scale,.018*scale,dark,'y',.2,res=8))
 # tire groove strips: thin ribs at tread shoulders
 for i in range(24):
  a=i*TAU/24;parts.append(tube(r,[(.695*scale*np.cos(a),-.047*scale,.695*scale*np.sin(a)),(.702*scale*np.cos(a+.07),.047*scale,.702*scale*np.sin(a+.07))],.008*scale,dark,0,.9,6))
 g=group(r,parts);g.SetPosition(x,0,z);return g
