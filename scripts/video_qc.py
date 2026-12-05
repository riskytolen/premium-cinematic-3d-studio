import argparse,json,subprocess,sys
from fractions import Fraction
a=argparse.ArgumentParser()
a.add_argument("video");a.add_argument("--duration",type=float,default=60);a.add_argument("--audio",action="store_true")
a.add_argument("--width",type=int,default=1080);a.add_argument("--height",type=int,default=1920);a.add_argument("--fps",type=int,default=30)
x=a.parse_args()
m=json.loads(subprocess.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-show_format","-of","json",x.video]))
v=next(s for s in m["streams"] if s["codec_type"]=="video")
audio=next((s for s in m["streams"] if s["codec_type"]=="audio"),None)
checks={"resolution":(v["width"],v["height"])==(x.width,x.height),"fps":Fraction(v["avg_frame_rate"])==x.fps,"frames":int(v.get("nb_read_frames","0"))==round(x.duration*x.fps),"video_duration":abs(float(v.get("duration",m["format"]["duration"]))-x.duration)<=1/x.fps,"codec":v["codec_name"]=="h264","pixel_format":v.get("pix_fmt")=="yuv420p","audio":not x.audio or bool(audio and audio["codec_name"]=="aac" and audio.get("sample_rate")=="48000")}
checks["decode"]=subprocess.run(["ffmpeg","-v","error","-xerror","-i",x.video,"-f","null","-"]).returncode==0
print(json.dumps({"checks":checks,"status":"TECHNICAL_PASS" if all(checks.values()) else "FAIL","limitations":"Does not establish native capture, frame uniqueness, constant PTS, audio sync or visual parity. G/H gates still required."},indent=2))
sys.exit(0 if all(checks.values()) else 1)
