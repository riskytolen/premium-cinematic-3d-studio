"""Generalized V5.6 PCHIP camera interpolation."""
import numpy as np
from scipy.interpolate import PchipInterpolator
class CameraPath:
 def __init__(self,keys,duration):
  self.duration=duration;t=np.linspace(0,duration,len(keys));self.curves=[PchipInterpolator(t,np.array([x[j] for x in keys]),axis=0) for j in range(3)]
 def pose(self,t):return tuple(c(np.clip(t,0,self.duration)) for c in self.curves)
 def apply(self,r,t):
  p,f,a=self.pose(t);c=r.GetActiveCamera();c.ParallelProjectionOff();c.SetPosition(*p);c.SetFocalPoint(*f);c.SetViewUp(0,0,1);c.SetViewAngle(float(a));r.ResetCameraClippingRange()
