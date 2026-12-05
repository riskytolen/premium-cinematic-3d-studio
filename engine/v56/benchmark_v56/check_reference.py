"""Reproduce the frozen dam scene; this does not certify new scenes."""
import json, hashlib, math, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
import dam_transition as d
D=Path(__file__).resolve().parent
s=d.Scene((1080,1920))
rows=[]
for i in (30,90,150):
    a=s.frame(i/30)
    ref=np.asarray(Image.open(D/f'frame_{i:03}.jpg').convert('RGB'))
    assert a.shape==ref.shape==(1920,1080,3)
    mse=float(np.mean((a.astype(np.float32)-ref.astype(np.float32))**2))
    psnr=10*math.log10(255**2/max(mse,1e-12))
    rows.append({'frame':i,'psnr_db_vs_saved_jpeg':round(psnr,3),'mae_rgb':round(float(np.abs(a.astype(float)-ref).mean()),3)})
a=s.frame(3);s.frame(1);c=s.frame(3)
physics=s.physics.stats
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=width,height,codec_name,pix_fmt,r_frame_rate,nb_read_frames,duration','-of','json',str(D/'V56_Dam_Benchmark.mp4')]))['streams'][0]
subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(D/'V56_Dam_Benchmark.mp4'),'-f','null','-'],check=True)
checks={'native_capture':list(s.w.GetSize())==[1080,1920],'static_input_pieces':s.n_static==947,'seek_identical':bool(np.array_equal(a,c)),'cfl':physics['max_CFL']<1,'mass_residual':physics['max_mass_residual_per_width']<1e-9,'nonnegative_depth':physics['minimum_depth']>=-1e-12,'reference_clip':probe['width']==1080 and probe['height']==1920 and probe['r_frame_rate']=='30/1' and int(probe['nb_read_frames'])==180,'reference_jpeg_similarity':all(r['psnr_db_vs_saved_jpeg']>=30 for r in rows)}
report={'scope':'Frozen V5.6 dam reference only; 30 dB is a diagnostic tolerance against saved JPEG, not a universal quality metric. Different hardware may require manual review.','checks':checks,'frames':rows,'physics':physics,'reference_video':probe,'vtk_version':d.v.vtkVersion.GetVTKVersion(),'result':'PASS' if all(checks.values()) else 'REVIEW_REQUIRED'}
(D/'reproduction_report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2));raise SystemExit(0 if all(checks.values()) else 1)
