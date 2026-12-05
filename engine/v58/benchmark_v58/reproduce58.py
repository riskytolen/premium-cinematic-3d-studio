from pathlib import Path
import json, math
from PIL import Image
from diesel58 import Engine,np
D=Path(__file__).resolve().parent
e=Engine(); results=[]
for n in [22,95,157]:
 e.state(n/30); a=e.capture(); b=np.asarray(Image.open(D/f'frame_{n:03d}.jpg').convert('RGB')); mse=float(np.mean((a.astype(np.float32)-b.astype(np.float32))**2)); psnr=100. if mse==0 else 10*math.log10(255**2/mse); results.append({'frame':n,'psnr_db':psnr,'pass':psnr>=30})
report={'status':'PASS' if all(x['pass'] for x in results) else 'FAIL','samples':results,'threshold_db':30,'scope':'Same-scene reproduction versus JPEG only; not cross-theme visual parity'}
(D/'Reproduction_V58.json').write_text(json.dumps(report,indent=2));print(report);assert report['status']=='PASS'
