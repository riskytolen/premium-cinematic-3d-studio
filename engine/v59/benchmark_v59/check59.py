from diesel59 import Scene, Engine, D, KEYS, np, Image, hashlib, json
import math, subprocess

def digest(a):return hashlib.sha256(a).hexdigest()
def diff(a,b):return float(np.mean(np.abs(a.astype(np.float32)-b.astype(np.float32))))
def psnr(a,b):
 m=float(np.mean((a.astype(np.float32)-b.astype(np.float32))**2));return 100. if not m else 10*math.log10(255**2/m)
def check():
 e=Scene(); samples=[]
 for i in [21,190,252]:
  e.state(i/30);a=e.capture();b=np.array(Image.open(D/f'frame_{i:03d}.jpg').convert('RGB'));p=psnr(a,b);samples.append({'frame':i,'psnr_db':p,'pass':p>=30})
 e.state(6.33);a=e.capture();e.state(10.2);e.capture();e.state(6.33);b=e.capture();seek=digest(a)==digest(b)
 e.state(4.0,cam_t=4,reveal_t=4);a=e.capture();e.state(4.6,cam_t=4,reveal_t=4);b=e.capture();obj=diff(a,b)
 e.state(4,cam_t=4,reveal_t=4);a=e.capture();e.state(4,cam_t=5,reveal_t=4);b=e.capture();cam=diff(a,b)
 e.state(.7,cam_t=.7,reveal_t=0);a=e.capture();e.state(.7,cam_t=.7,reveal_t=.7);b=e.capture();reveal=diff(a,b)
 e.state(1.86);a=e.capture();e.shell.VisibilityOn();e.cover.VisibilityOn();b=e.capture();exit_diff=diff(a,b)
 report={'samples':samples,'seek_exact':seek,'object_only_mae':obj,'camera_only_mae':cam,'reveal_only_mae':reveal,'hidden_casing_at_exit_mae':exit_diff,'scope':'Pixel difference diagnoses motion only. Reproduction threshold 30 dB for same-scene JPEG, not visual parity. Exit comparison at same time with hidden actors enabled.'}
 report['technical_pass']=all(s['pass'] for s in samples) and seek and min(obj,cam,reveal)>.1 and exit_diff<.1
 (D/'Reproduction_V59.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));return report
if __name__=='__main__':check()
