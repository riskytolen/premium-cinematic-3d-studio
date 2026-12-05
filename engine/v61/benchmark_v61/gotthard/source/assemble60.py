"""Rebuild clean benchmark from verified native segments. No scaling or video retiming."""
from studio60 import ROOT, digest, probe
import json,subprocess

def run(*args):subprocess.run(['ffmpeg','-v','error','-y',*map(str,args)],check=True,cwd=ROOT)
rows=json.loads((ROOT/'Segment_Manifest.json').read_text());paths=[];expected=0
for m in rows:
 assert m['start']==expected;expected=m['end']
 p=ROOT/m['path'];assert digest(p)==m['sha256'],p
 q=probe(p);assert (q['width'],q['height'],q['r_frame_rate'],int(q['nb_frames']))==(1080,1920,'30/1',m['end']-m['start']);paths.append(p)
assert expected==1800
(ROOT/'rebuild_concat.txt').write_text(''.join(f"file '{p.resolve()}'\n" for p in paths))
run('-f','concat','-safe','0','-i','rebuild_concat.txt','-i','Voice_Mix.m4a','-map','0:v','-map','1:a','-c','copy','-movflags','+faststart','Rebuilt_Clean.mp4')
for i in range(3):
 offset=i*20
 vf=f'setpts=PTS+{offset}/TB,ass=Subtitle_ElevenLabs.ass,setpts=N/(30*TB)'
 run('-ss',offset,'-i','Rebuilt_Clean.mp4','-vf',vf,'-frames:v',600,'-an','-c:v','libx264','-threads',4,'-preset','fast','-crf',17,'-pix_fmt','yuv420p','-r',30,'-fps_mode','cfr',f'rebuild_cap_{i}.mp4')
(ROOT/'rebuild_caps.txt').write_text(''.join(f"file 'rebuild_cap_{i}.mp4'\n" for i in range(3)))
run('-f','concat','-safe','0','-i','rebuild_caps.txt','-i','Voice_Mix.m4a','-map','0:v','-map','1:a','-c','copy','-movflags','+faststart','Rebuilt_Final.mp4')
q=probe(ROOT/'Rebuilt_Final.mp4');assert int(q['nb_frames'])==1800 and (q['width'],q['height'],q['r_frame_rate'])==(1080,1920,'30/1')
run('-i','Rebuilt_Final.mp4','-f','null','-');print('PASS: rebuilt 1800 frames, 1080x1920, 30fps')
