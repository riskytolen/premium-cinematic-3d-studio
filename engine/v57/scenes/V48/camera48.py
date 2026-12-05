"""V4.8 deterministic shot director: illustrative paired gears, no CAD claim."""
import os
os.environ.setdefault('VTK_DEFAULT_OPENGL_WINDOW','vtkEGLRenderWindow')
os.environ.setdefault('LP_NUM_THREADS','4')
import argparse, json, math, time
from pathlib import Path
import numpy as np, cv2
from PIL import Image
import geometry42 as g
import base as b
import production as p
D=Path(__file__).parent
FPS=30; N=300
cv2.setNumThreads(1)
# Frame ranges are half-open. The camera is positioned relative to the focus point.
# [azimuth (degrees, measured from -Y), elevation, radius, FOV, focal point]
SHOTS=[
 dict(name='01 — Reveal / fast punch-in',start=0,end=72,cue='Input gear; assembly reveal',ease='quintic punch-in',a=[19,58,14.2,36,[0,.1,.60]],b=[24,62,8.0,36,[0,-.78,.95]],moves=[.20,.51]),
 dict(name='02 — Macro / gear engagement',start=72,end=156,cue='Roda gigi mengatur perbandingan',ease='smooth macro tracking',a=[69,44,5.2,35,[0,.31,1.02]],b=[48,53,4.5,35,[0,.31,1.03]],moves=[0,1]),
 dict(name='03 — Driven gear / orbit',start=156,end=228,cue='Kecepatan dan torsi',ease='smooth orbit',a=[-25,61,7.0,35,[0,1.2,.98]],b=[-65,47,7.8,35,[0,1.15,.90]],moves=[0,1]),
 dict(name='04 — Pull-out / system reveal',start=228,end=300,cue='Complete gear train, speed ramp',ease='quintic pull-out',a=[-65,47,7.8,35,[0,1.15,.90]],b=[18,63,14.1,36,[0,.05,.55]],moves=[.08,.58]),
]
# Integrated angular speed (degrees/sec) provides position continuity.
# speed changes linearly across knots; angle is analytically integrated.
KNOTS=np.array([0,.4,2.4,5.2,7.6,8.5,10.]); SPEED=np.array([18,32,46,32,55,110,75.])
AREAS=np.r_[0,np.cumsum(np.diff(KNOTS)*(SPEED[1:]+SPEED[:-1])*.5)]
def angle(t):
 t=float(np.clip(t,0,KNOTS[-1]));i=min(np.searchsorted(KNOTS,t,side='right')-1,len(KNOTS)-2);dt=t-KNOTS[i];return AREAS[i]+SPEED[i]*dt+.5*(SPEED[i+1]-SPEED[i])/(KNOTS[i+1]-KNOTS[i])*dt**2

def pose(i,baseline=False):
 t=i/FPS; sh=next(x for x in SHOTS if x['start']<=i<x['end']); u=(i-sh['start'])/(sh['end']-sh['start']-1);x,y=sh['moves'];v=np.clip((u-x)/(y-x),0,1);e=v**3*(10+v*(-15+6*v));A,B=sh['a'],sh['b'];az,el,d,fov=np.array(A[:4])*(1-e)+np.array(B[:4])*e;target=np.array(A[4])*(1-e)+np.array(B[4])*e
 if baseline:az,el,d,fov,target=19,58,14.2,36,np.array([0,.1,.60])
 az,el=np.deg2rad([az,el]);direction=np.array([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)]);pos=target+direction*d
 return sh, pos,target,float(fov),float(angle(t))

def setup(w=1080,h=1920):
 b.win.SetSize(w,h);g.setup('advanced');b.ren.SetSSAOKernelSize(24)
 # precompute grade mask to avoid redundant allocation each frame
 global vignette
 yy,xx=np.mgrid[-1:1:complex(h),-1:1:complex(w)];vignette=np.clip(1-.07*(xx*xx+yy*yy),.86,1).astype(np.float32)

def state(i,baseline=False):
 sh,pos,target,fov,a=pose(i,baseline);b.gears[0].SetOrientation(0,0,a);b.gears[1].SetOrientation(0,0,-a*26/18+10)
 cam=b.ren.GetActiveCamera();cam.SetPosition(*pos);cam.SetFocalPoint(*target);cam.SetViewUp(0,0,1);cam.SetViewAngle(fov);b.ren.ResetCameraClippingRange()
 return sh

def frame(i,baseline=False):
 state(i,baseline);im=b.capture();return np.clip(im.astype(np.float32)*vignette[...,None],0,255).astype(np.uint8)

if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--preview',action='store_true');a.add_argument('--width',type=int,default=540);a.add_argument('--height',type=int,default=960);args=a.parse_args();setup(args.width,args.height)
 if args.preview:
  for i in [0,29,71,72,110,155,156,192,227,228,267,299]:Image.fromarray(frame(i)).save(D/f'preview_{i:03d}.jpg',quality=92)
  Image.fromarray(frame(110,True)).save(D/'baseline_110.jpg',quality=92)
  (D/'backend.txt').write_text(b.win.ReportCapabilities())
