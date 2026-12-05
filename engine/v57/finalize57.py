"""Validate current suite and build the two reels; no claims of visual equivalence."""
from pathlib import Path
import subprocess as sp,json,hashlib,numpy as np
from profiles57 import PROFILES,route
from camera57 import CameraPath
D=Path(__file__).resolve().parent;R=D/'results';NAMES=['mechanical','anatomy','architecture','product']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def probe(p):
 q=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=codec_name,width,height,pix_fmt,r_frame_rate,nb_read_frames,duration','-of','json',str(p)]))['streams'][0];return q
def qc(p,n):
 q=probe(p);assert (q['width'],q['height'],q['r_frame_rate'],q['codec_name'],q['pix_fmt'],int(q['nb_read_frames']))==(1080,1920,'30/1','h264','yuv420p',n)
 raw=sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(p),'-map','0:v:0','-f','framemd5','-']);hashes=[l.split(b',')[-1].strip() for l in raw.splitlines() if not l.startswith(b'#')];assert len(hashes)==n and len(set(hashes))==n;return {**q,'unique_frames':len(set(hashes)),'sha256':sha(p)}
rows={}
for theme in NAMES:
 parts=[R/f'{theme}_{i:03d}.mp4' for i in (0,30)];logs=[json.loads(x.with_suffix('.json').read_text()) for x in parts]
 for p,l in zip(parts,logs):assert sha(p)==l['sha256'] and l['seek_exact'] and l['native']==[1080,1920] and l['ssao'] and l['ibl'];qc(p,30)
 diag=json.loads((R/f'{theme}_diagnostic.json').read_text());assert all(x['changed'] for x in diag.values());cam=CameraPath(PROFILES[theme]['camera'],2);p,f,a=map(np.array,zip(*(cam.pose(i/30) for i in range(60))));v=f-p;v/=np.linalg.norm(v,axis=1)[:,None];ang=np.rad2deg(np.arccos(np.clip(np.sum(v[:-1]*v[1:],axis=1),-1,1)));rows[theme]={'segments':logs,'isolated_motion':diag,'max_camera_step':float(np.linalg.norm(np.diff(p,axis=0),axis=1).max()),'max_camera_direction_step_deg':float(ang.max()),'max_fov_step_deg':float(abs(np.diff(a)).max())}
paths=[R/f'{x}_{i:03d}.mp4' for x in NAMES for i in (0,30)]
def concat(paths,out):
 f=D/(out.stem+'_concat.txt');f.write_text(''.join(f"file '{p.relative_to(D)}'\n" for p in paths));sp.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(f),'-c','copy','-movflags','+faststart',str(out)],check=True)
new=D/'V57_Cross_Theme_Benchmark.mp4';concat(paths,new);nqc=qc(new,240)
reel=D/'V57_Reference_Reel.mp4';dam=D/'benchmark_v56/V56_Dam_Benchmark.mp4';concat([dam]+paths,reel);rq=qc(reel,420)
routecases=[('Cara kerja roda gigi','mechanical'),('Cara kerja jantung','anatomy'),('Pembuatan gedung','architecture'),('Promosi parfum','product'),('Pintu air bendungan','dam'),('Mesin konstruksi bangunan',None),('Benda asing',None)];tests=[]
for s,exp in routecases:
 r=route(s);assert r['profile']==exp;tests.append(r)
report={'version':'5.7','status':'TECHNICAL_PASS / VISUAL_REVIEW_REQUIRED','reference_suite':{'dam':'V5.6 unchanged, reproduced 3 samples','new':'V5.7 4 x 2-second clips'},'reference_reproduction':json.loads((D/'benchmark_v56/reproduction_report.json').read_text()),'new_clip':nqc,'reference_reel':rq,'themes':rows,'routing_tests':tests,'visual_review':{'mechanical':'Hero gears fully visible; plate intentionally touches/crops edge. No meshing contact validation.','anatomy':'Vessels now within frame; stylized outer heart, no clinical completeness or cutaway test.','architecture':'Revised side glazing, fins, roof equipment, parapets, paving and bollards; remains small stylized building, not construction simulation.','product':'Label remains more legible; stylized fictional metal atomizer, not glass/physical transmission.','scope':'Sampled frames at 0, 1, 1.97 seconds; not continuous playback or independent user evaluation. New themes not proven equal to dam detail, no arbitrary asset generation.'},'new_render_seconds_including_diagnostics_and_decode':sum(l['seconds_including_diagnostics_decode'] for r in rows.values() for l in r['segments']),'source_hash':{str(p.relative_to(D)):sha(p) for p in sorted(D.rglob('*.py'))},'audio':'No narration by design, visual benchmark only','ray_tracing':'Not used'}
(D/'QC_V57.json').write_text(json.dumps(report,indent=2));print('NEW',nqc,'REEL',rq,'seconds',report['new_render_seconds_including_diagnostics_and_decode']);print('MOTION',[(k,v['isolated_motion']) for k,v in rows.items()]);print('ROUTING',len(tests))
