# V6.1 — Narrative Object Highlight

Mandatory target: V6.1 highlight benchmark and retained V6.0 suite. VTK OpenGL EGL, Quality First, native 1080×1920 / 30 FPS. No OSPRay or quality-driven speed compromises.

## Actual test
Gotthard V6.0 frames 504–897 are freshly rendered with the original camera, motion, VFX and 999 input geometry pieces. Five semantic groups are highlighted from actual ElevenLabs word timings adjusted using the existing audio tempo (1.0801632667). The original V6.0 audio mix is excerpted over the exact same interval. This is an enhancement benchmark, not a new 60-second production. Diesel V5.9 additionally demonstrates material highlighting on vtkAssembly components in three native A/B still tests; those cues are manual and have no audio.

`highlight61.py` is reusable. Register actual actors or assemblies, define `Cue` with adjusted audio start and end, and call `HighlightDirector.state(t)` after updating scene state. The implementation changes the selected actor's base color using a smoothstep envelope, leaves roughness/metallicity/geometry unchanged, and restores original color deterministically. Does not yet implement physical emission, local bloom, depth-aware outlines, or automatic semantic recognition. The Gotthard adapter splits existing material batches for cutter discs and thrust cylinders to isolate parts, then copies their original parent transforms and visibility. The rock-face highlight is schematic; it colors the cut excavation surface group, not the whole mountain. Gripper is partly cropped in the current camera path. Semantic mapping is authored manually.

## Run
Extract this pack. Verify SHA256SUMS.txt; keep the separately supplied V6.0 pack as the historical reference, not a substitute for V6.1. `cd benchmark_v61/gotthard/source`; `python check60.py` verifies three existing V6.0 reference frames, `python demo61.py --test` generates five native A/B samples and tests seek/restoration; `python demo61.py --start 504 --end 549` renders one segment. Continue 549–594, etc. to 898. Source uses VTK 9.6.2, NumPy, SciPy, Pillow and FFmpeg. `python diesel_highlight_test.py` in benchmark_v61 tests assemblies (manual cue). For original V6.0 full workflow, consult separate V6.0 pack.

Benchmark parity is a minimum target, not a guarantee across themes. New production must pass G0–G6 and semantic timing/visibility QC; visual review remains required. See QC_V61.json and Highlight_Cues.json. Do not claim untested glow/bloom/outline, CAD or physical fracture simulation.

Distribution note: the cumulative single ZIP could not be uploaded. This add-on contains new tested modules, media, cue map and QC; the V6.0 pack must be kept separately with the hash specified in BENCHMARK_ACTIVE.json.
