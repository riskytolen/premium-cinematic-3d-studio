"""C1 continuous deterministic perspective camera; positions in model units."""
import numpy as np
from scipy.interpolate import PchipInterpolator
T=np.array([0.,1.4,2.45,3.45,4.55,6.])
P=np.array([[38,-65,40],[19,-38,26],[8,-19,18],[-6,-15,16],[-11,-23,14],[-7,-23,10.5]])
F=np.array([[0,-2,7],[0,-.5,8.7],[0,-.4,10.1],[0,-.7,10.4],[0,-5.6,6.2],[0,-8,4]])
A=np.array([43,39,34,34,39,43])
CURVES=[PchipInterpolator(T,x,axis=0) for x in (P,F,A)]
def pose(t):
 t=np.clip(t,0,6);return tuple(c(t) for c in CURVES)
def apply(scene,t):
 p,f,a=pose(t);cam=scene.r.GetActiveCamera();cam.ParallelProjectionOff();cam.SetPosition(*p);cam.SetFocalPoint(*f);cam.SetViewUp(0,0,1);cam.SetViewAngle(float(a));scene.r.ResetCameraClippingRange()
