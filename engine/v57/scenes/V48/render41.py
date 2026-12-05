import base as b
import vtk, numpy as np, time, sys, subprocess, json
from vtk.util.numpy_support import numpy_to_vtk,vtk_to_numpy
from PIL import Image
from pathlib import Path
D=Path(__file__).parent
# Native PBR needs tangents: V4 was missing them on ring meshes.
def tangents():
 for a,k in b.scene:
  if k!='metal': continue
  mesh=a.GetMapper().GetInput(); n=vtk_to_numpy(mesh.GetPointData().GetNormals()).astype(np.float64); p=vtk_to_numpy(mesh.GetPoints().GetData())
  # machining direction follows circumferential tangent, projected onto each face
  t=np.stack([-p[:,1],p[:,0],np.zeros(len(p))],axis=1); t-=n*(t*n).sum(1)[:,None]; bad=np.linalg.norm(t,axis=1)<1e-6
  t[bad]=np.cross(n[bad],np.array([0,0,1.]));bad=np.linalg.norm(t,axis=1)<1e-6;t[bad]=[1,0,0];t/=np.maximum(np.linalg.norm(t,axis=1)[:,None],1e-8)
  arr=numpy_to_vtk(t.astype('float32'),deep=True);arr.SetName('Tangents');mesh.GetPointData().SetTangents(arr);mesh.Modified();a.GetProperty().SetAnisotropy(.55);a.GetProperty().SetAnisotropyRotation(0);a.GetProperty().SetNormalScale(.32)
# Additional geometry independent of comparison
# use previous same geometry and camera for controlled test

def pipeline(mode):
 b.ren.SetPass(None);b.ren.SetUseShadows(False);b.style(True)
 if mode!='v4':tangents()
 if mode=='shadow':
  b.ren.SetUseSSAO(False);b.ren.SetUseShadows(True)
  # directional key; disable shadow generation by other light switches where supported
 if mode in ['dof','tone','combo']:
  b.ren.SetUseSSAO(False);steps=vtk.vtkRenderStepsPass();last=steps
  if mode in ['tone','combo']:
   p=vtk.vtkToneMappingPass();p.SetDelegatePass(last);p.SetToneMappingType(p.GenericFilmic);p.SetUseACES(True);p.SetExposure(1.0);last=p
  if mode in ['dof','combo']:
   p=vtk.vtkDepthOfFieldPass();p.SetDelegatePass(last);p.AutomaticFocalDistanceOff();last=p;b.ren.GetActiveCamera().SetFocalDisk(.07)
  b.ren.SetPass(last)

def save(mode):
 pipeline(mode);b.state(1.2);b.capture();s=time.perf_counter();im=b.capture();secs=time.perf_counter()-s;Image.fromarray(b.grade(im)).save(D/(mode+'.png'));print(mode,secs,im.mean(),flush=True)
if __name__=='__main__':
 b.win.SetSize(540,960)
 if sys.argv[1]=='test':
  for m in ['v4','tangent','shadow','dof','tone','combo']:save(m)
