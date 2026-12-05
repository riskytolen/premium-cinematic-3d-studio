from pathlib import Path
import json,hashlib,subprocess,math
p=Path(__file__).resolve().parent; starts=[504,549,594,639,684,729,774,819,864]; logs=[json.loads((p/f'seg_{s}.json').read_text()) for s in starts];N=394
assert logs[0]['start']==504 and logs[-1]['end']==898 and all(x['end']==y['start'] for x,y in zip(logs,logs[1:]))
assert all(x['native']==[1080,1920] and len(x['raw_hashes'])==x['end']-x['start'] for x in logs)
hashes=[h for x in logs for h in x['raw_hashes']];assert len(hashes)==len(set(hashes))==N
(p/'concat.txt').write_text(''.join(f"file '{p/f'seg_{s}.mp4'}'\n" for s in starts))
def run(args):subprocess.run(args,check=True)
base=p/'V61_Highlight_Clean.mp4';final=p/'V61_Narrative_Highlight.mp4'
run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',str(p/'concat.txt'),'-ss','16.8','-i',str(p/'gotthard/Voice_Mix.m4a'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-ar','48000','-b:a','192k','-t',str(N/30),'-movflags','+faststart',str(base)])
# Embed subtitle as a soft track (does not re-encode or reduce quality of native frames).
run(['ffmpeg','-y','-v','error','-i',str(base),'-i',str(p/'Subtitle_V61.srt'),'-map','0:v','-map','0:a','-map','1:0','-c:v','copy','-c:a','copy','-c:s','mov_text','-metadata:s:s:0','language=ind','-disposition:s:0','default','-movflags','+faststart',str(final)])
def verify(f):
 j=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(f)]));v=next(s for s in j['streams'] if s['codec_type']=='video');a=next(s for s in j['streams'] if s['codec_type']=='audio');assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_frames']))==(1080,1920,'30/1',N);assert abs(float(v['duration'])-N/30)<.001;assert abs(float(a['duration'])-N/30)<.05
 run(['ffmpeg','-v','error','-i',str(f),'-map','0:v','-map','0:a','-f','null','-'])
 frames=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp_time','-of','json',str(f)]))['frames'];pts=[float(x['best_effort_timestamp_time']) for x in frames];assert len(pts)==N and max(abs(x-i/30) for i,x in enumerate(pts))<.002
 return {'file':f.name,'width':v['width'],'height':v['height'],'fps':v['r_frame_rate'],'frames':int(v['nb_frames']),'video_duration':float(v['duration']),'audio_duration':float(a['duration']),'audio_sample_rate':a['sample_rate'],'full_decode':'PASS','pts_uniform':True,'size_bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
qc={'status':'TECHNICAL_PASS / VISUAL_REVIEW_REQUIRED','benchmark_active':'6.1','source_v60_hashes_verified':69,'source_v60_reproduction':json.loads((p/'gotthard/Reproduction_V60.json').read_text()),'highlight_test':json.loads((p/'tests.json').read_text()),'baseline_parity':json.loads((p/'baseline_parity.json').read_text()),'diesel_still_test':json.loads((p/'Diesel_Highlight_Test.json').read_text()),'raw_unique_frames':len(set(hashes)),'render_elapsed_total_seconds':sum(x['elapsed'] for x in logs),'files':[verify(base),verify(final)],'limitations':['Five cues authored manually with actual word timing; no automatic object recognition.','PBR tint, not physical emission or bloom/outline.','Rock-face group is illustrative; gripper partly cropped.','13.13-second enhancement benchmark, not new 60-second production.','Soft subtitle track may need enabling in player.','Full cross-theme visual parity not yet established.']}
(p/'QC_V61.json').write_text(json.dumps(qc,indent=2));print(json.dumps(qc['files'],indent=2));print('render seconds',qc['render_elapsed_total_seconds'])
