import importlib.util,json,shutil,sys
mods={m:importlib.util.find_spec(m) is not None for m in ["vtk","numpy","scipy","PIL"]}
bins={m:shutil.which(m) for m in ["ffmpeg","ffprobe"]}
print(json.dumps({"python":sys.version,"modules":mods,"executables":bins,"note":"Presence only; run VTK offscreen smoke and benchmark reproduction next."},indent=2))
sys.exit(0 if all(mods.values()) and all(bins.values()) else 1)
