import render41 as r
import base as b
import vtk, numpy as np, cv2, time, subprocess, sys, json
from scipy.ndimage import gaussian_filter
from PIL import Image,ImageDraw
from pathlib import Path
from vtk.util.numpy_support import vtk_to_numpy
D=Path(__file__).parent
# Controlled metal textures: finely machined, with subtle roughness variation.
n=512;y,x=np.mgrid[-1:1:complex(n),-1:1:complex(n)];rad=np.sqrt(x*x+y*y);rng=np.random.default_rng(14);noise=rng.normal(size=(n,n));fine=gaussian_filter(noise,.7);fine/=fine.std();brush=.011*np.sin(2*np.pi*rad*110)+.007*fine
b.metal=b.texture((np.clip((.88+brush)[...,None]*np.array([.98,1,1.02]),0,1)*255).astype('uint8'),True)
b.orm=b.texture((np.stack([np.ones_like(brush),np.clip(.34+brush*2,.26,.42),np.full_like(brush,.90)],-1)*255).astype('uint8'))
height=.004*np.sin(2*np.pi*rad*100)+.001*fine;dy,dx=np.gradient(height);norm=np.stack([-dx*15,-dy*15,np.ones_like(dx)],-1);norm/=np.linalg.norm(norm,axis=2,keepdims=True);b.normal=b.texture(((norm*.5+.5)*255).astype('uint8'))
# Subtle matte studio ground rather than heavy noise
matte=.25+.006*fine+.014*gaussian_filter(noise,10);b.floor=b.texture((np.clip(matte[...,None]*np.array([.86,.94,1]),0,1)*255).astype('uint8'),True)
# Larger environment with controlled soft boxes; linear synthetic HDR values
Y,X=np.mgrid[0:256,0:512];U=X/512;V=Y/256;env=np.zeros((256,512,3),np.float32);env[:]=[.08,.105,.15]
for cx,cy,sx,sy,I,col in [(.12,.66,.07,.16,1.8,[1,.83,.65]),(.52,.72,.12,.07,2.4,[.82,.92,1]),(.79,.57,.023,.22,2.2,[.55,.76,1])]:
 g=np.exp(-((np.minimum(abs(U-cx),1-abs(U-cx))/sx)**4+((V-cy)/sy)**4))*I;env+=g[...,None]*np.array(col)
# float texture (not photographic HDRI)
b.ENV=b.texture(env.astype('float32'))
# frame entire mechanism rather than cutting off the lower gear
def state(t):
 b.state(t);cam=b.ren.GetActiveCamera();a=.31+.12*np.sin(t*.8);d=13.6-.7*np.sin(np.pi*min(t/4,1));cam.SetPosition(d*np.sin(a),-d*np.cos(a)*.52,d*.9);cam.SetFocalPoint(0,0,.48);cam.SetViewAngle(39);b.ren.ResetCameraClippingRange()
# depth-aware defocus. Preserve mechanism; blur remote ground only.
def depth():
 w=vtk.vtkWindowToImageFilter();w.SetInput(b.win);w.SetInputBufferTypeToZBuffer();w.ReadFrontBufferOff();w.ShouldRerenderOff();w.Update();im=w.GetOutput();W,H,_=im.GetDimensions();return vtk_to_numpy(im.GetPointData().GetScalars()).reshape(H,W)[::-1].copy()
def post(im,z):
 h,w=im.shape[:2];near,far=b.ren.GetActiveCamera().GetClippingRange();dist=near*far/np.maximum(far-(far-near)*z,1e-6);foc=b.ren.GetActiveCamera().GetDistance();amount=np.clip((dist-foc-2.0)/7,0,.9).astype('float32');amount=cv2.GaussianBlur(amount,(0,0),1.0);blur=cv2.GaussianBlur(im,(0,0),max(1,w/180));out=im.astype('float32')*(1-amount[...,None])+blur*amount[...,None]
 # restrained LDR grade, not physical HDR tone mapping
 out/=255.;out=np.clip((out-.5)*1.035+.5,0,1);out=out**.97;return b.grade((out*255).astype('uint8'))
def setup(adv):
 b.style(True);b.ren.SetUseSSAO(True);b.ren.SetSSAOKernelSize(32);b.ren.SetSSAORadius(.36);b.ren.SetSSAOBias(.012)
 if adv:r.tangents()
 # float environment and reduced direct light preserve specular highlights
 for l in b.ren.GetLights():l.SetIntensity(l.GetIntensity()*.74)

def sample(W,H,scale=1):
 b.win.SetSize(round(W*scale),round(H*scale));setup(True);state(1.2);b.capture();s=time.perf_counter();im=b.capture();z=depth();p=post(im,z);print('full frame',time.perf_counter()-s,'range',im.min(),im.max(),flush=True)
 if scale!=1:p=cv2.resize(p,(W,H),interpolation=cv2.INTER_AREA)
 Image.fromarray(p).save(D/'V41_FullHD.png');return p
if __name__=='__main__':
 if sys.argv[1]=='still':sample(1080,1920,1.25);sys.exit()
 W,H=map(int,sys.argv[2:4]);fps=30;count=int(sys.argv[4]);scale=float(sys.argv[5]);b.win.SetSize(round(W*scale),round(H*scale));setup(True);state(0);b.capture();s=time.perf_counter();p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),'-i','-','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(D/'V41_Benchmark.mp4')],stdin=subprocess.PIPE)
 start=int(sys.argv[6]) if len(sys.argv)>6 else 0
 for i in range(start,start+count):
  state(i/fps);im=post(b.capture(),depth());
  if scale!=1:im=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA)
  p.stdin.write(im.tobytes())
  if i%15==0: print(i,round(time.perf_counter()-s,2),flush=True)
 p.stdin.close();assert p.wait()==0;print('done',time.perf_counter()-s,flush=True)
