import json,subprocess,hashlib
from pathlib import Path
from PIL import Image,ImageDraw
from diesel58 import Engine,np
D=Path(__file__).resolve().parent
E=Engine();t=.25;E.state(t);a=E.capture();E.state(1.1, t);b=E.capture();E.state(t,3.17);c=E.capture();E.state(3.17);q=E.capture();E.state(t);d=E.capture();E.state(3.17);w=E.capture();E.volume.VisibilityOff();novol=E.capture();delta=lambda a,b:float(np.abs(a.astype(np.int16)-b.astype(np.int16)).mean())
assert np.array_equal(a,d) and np.array_equal(q,w);assert delta(a,b)>.1 and delta(a,c)>.1
Image.fromarray(w).save(D/'Native_Combustion.jpg',quality=95)
# Matched-time A/B, geometry/camera identical, only VFX layer disabled.
E.vfx=False;E.state(3.17);base=E.capture();E.vfx=True;E.state(3.17);adv=E.capture();assert delta(base,adv)>.01
ims=[(base,'VFX OFF'),(adv,'V5.8  VFX ON')];out=Image.new('RGB',(1080,990),(14,20,28));dr=ImageDraw.Draw(out)
for j,(img,label) in enumerate(ims):out.paste(Image.fromarray(img).resize((540,960)),(540*j,0));dr.text((540*j+15,969),label,fill=(240,245,255))
out.save(D/'Comparison_V58.jpg',quality=94)
report={'seek_identical_intake':True,'seek_identical_combustion':True,'object_only_mean_abs_pixel_delta':delta(a,b),'camera_only_mean_abs_pixel_delta':delta(a,c),'vfx_ab_mean_abs_pixel_delta':delta(base,adv),'volume_only_mean_abs_pixel_delta':delta(w,novol),'volume_grid':[48,48,56],'backend':E.win.GetClassName(),'vtk_version':__import__('vtk').vtkVersion.GetVTKVersion(),'source_sha256':hashlib.sha256((D/'diesel58.py').read_bytes()).hexdigest()};(D/'Diagnostics_V58.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
