"""Event-based camera director. Times are explicit, not wall clock."""
import numpy as np
from scipy.interpolate import PchipInterpolator
class Director:
 def __init__(self, keys):
  self.keys=keys; self.times=np.array([k[0] for k in keys],float)
  assert np.all(np.diff(self.times)>0)
  self.curves=[PchipInterpolator(self.times,np.array([k[j] for k in keys]),axis=0) for j in (1,2,3)]
 def pose(self,t):
  return tuple(c(np.clip(t,self.times[0],self.times[-1])) for c in self.curves)
 def apply(self,r,t):
  p,f,a=self.pose(t);c=r.GetActiveCamera();c.ParallelProjectionOff();c.SetPosition(*p);c.SetFocalPoint(*f);c.SetViewUp(0,0,1);c.SetViewAngle(float(a));r.ResetCameraClippingRange()

def smooth(a,b,t):
 x=np.clip((t-a)/(b-a),0,1);return x*x*(3-2*x)
