---
name: premium-cinematic-3d-studio
description: Produce or revise cinematic 3D explainer videos, engineering cutaways, educational animations, and motion benchmarks using VTK, ElevenLabs, narrative-driven high-contrast object highlights, native Full HD rendering and verified benchmark quality gates. Use for requests to make, render, or improve 3D animation videos.
compatibility: Requires Python 3.11+, VTK OpenGL offscreen rendering, NumPy, SciPy, Pillow, FFmpeg and FFprobe for production; the integrated source library and relevant external motion benchmark media and an authorized ElevenLabs workflow for narration.
metadata:
  version: "6.2.2"
  production-policy: "6.2"
  active-motion-benchmark: "6.1"
---

# Premium Cinematic 3D Studio

## Mandatory contract
- Read [V6.2 contract](references/00-00-v62-contract.md) first. It overrides conflicting historical instructions.
- Quality First, Motion First, Cinematic First, Narrative Driven, High Contrast Visual Clarity. No speed-driven reductions. VTK OpenGL is the primary 3D renderer; OSPRay remains off.
- Default: 60 s, 9:16, native 1080 × 1920, 30 FPS, H.264 CRF17 or equivalent, AAC 48 kHz, original ElevenLabs narration (Indonesian unless specified otherwise), synchronized subtitles and relevant SFX.
- Deliver actual MP4, not just a plan. No upscale, fake rendering, duplicate frames to fill time or invented QC. If blocked, return actual partial output and status.
- Active motion benchmark: V6.1 with V6.0 full production, V5.9 mechanics, V5.8 VFX, V5.7 cross-theme, V5.6 dam anchors. V6.2 is an additional still-pilot visual requirement, not a validated motion benchmark.

## 1. Preflight and benchmark lock
1. Read [Integrated lightweight library](references/lightweight-library.md). Run `python scripts/verify_core.py` and inspect the resulting core lock. This verifies source and selected reference evidence, not motion quality.
2. Run `python scripts/preflight.py`. Select applicable source from `engine/` and examine dependencies, reference frames and QC. Use the verified V6.1 archive's V6.0 source copy as a candidate, with its recorded provenance.
3. Retrieve relevant full-motion/audio evidence listed in `benchmarks/external-media.json` from original archives or user-supplied media, if required by the gate. Use `scripts/benchmark.py verify --library PATH` for full original archive verification. If relevant evidence is missing, report BLOCKED or REVIEW_REQUIRED and do not silently waive a gate.
4. Execute the relevant reproduction checker and smoke test. Work on a copy of source, not the reference library. Read [G0–G6](references/06-06-v56-quality-gates.md) and [production integration](references/02-02-v60-production.md). Apply H0–H7 from the V6.2 contract. Structural checks are not render tests.

## 2. Route the theme
Run `python scripts/theme.py "USER THEME"` for advisory module suggestions. Human/agent reasoning can override the lexical route, especially mixed or unknown themes. Read only the relevant reference modules from `assets/source-index.json` and the list below, plus mandatory contract and gates.
- All themes: research (12), art direction (13), geometry (14, 37, 48), materials (15, 36), lighting (16, 51), motion (18, 46, 49), camera (03, 20, 43, 53), output (27, 32, 33).
- Mechanical: 03, 04, 37, 49; use V5.9 and V5.8 source for relevant mechanisms, not diesel geometry for unrelated subjects.
- Anatomy: 38 and 05; use organic modeling, verify anatomy and physiological limitations.
- Architecture/construction: 02, 37, 19, 48; Gotthard and V5.7 architecture are relevant references.
- Fluids/environment: 39, 49, 51; preserve V5.6 physical causality, validate solver assumptions.
- Characters: 40; do not claim skeletal animation or physical accuracy without evidence.
- Products: 05, 15, 36, 37; use appropriate product geometry and materials.
- VFX: 04, 17, 22, 41. Use effects only as narrative/physical events require.

## 3. Research, script and timeline
Verify factual content using reliable sources. Read 12, 23, 24, 25, 26. Define shot timeline, semantic object IDs, actual voice timestamps, camera focus and highlight cues. Use the user's audio if supplied. If ElevenLabs is unavailable, state the blocker; never pass another TTS off as ElevenLabs. For a technical benchmark, manual cue timing and no narration are acceptable if disclosed.
Create project files from `assets/shot-template.json` and `assets/highlight-cue-template.json` as appropriate. Templates are examples, not evidence.

## 4. Build, animate, direct
Use real mesh geometry, PBR/IBL, appropriate lighting, environmental detail and deterministic global time. Reuse tested source modules where relevant and document actual provenance. Use camera paths and event focus from V5.9/V6.0. Test camera-only and object-only motion independently. Do not fake physical solvers. Inspect close-up geometry, framing, visibility and continuity.

## 5. High-contrast narrative highlights
Read the full V6.2 contract and V6.1 reference (01). Select target IDs semantically, lock a contrasting palette per cue based on visible baseline object and surroundings, preserve detail, and use contour, localized halo and subtle dimming. Use V6.2 candidate `highlight62.py` from verified library, with its source-specific dependencies; do not assume universal mask compatibility. Respect occlusion and preserve color where pedagogically necessary. Check DeltaE diagnostic thresholds from H2, mobile readability, timing, overlapping cues, restore and seek. The V6.2 candidate requires a genuine 6–12 s motion pilot before approval. No physical glow claim for screen-space compositing.

## 6. Pilot, final production and QC
Follow G0–G6 and H0–H7. Render native pilot, compare actual latest references, revise failures, freeze source/asset configuration and render full frame-by-frame. Keep checkpoint hashes and audio alignment. Do not sacrifice quality for speed. Run `python scripts/video_qc.py /path/to/final.mp4 --duration 60 --audio` (adapt duration, omit --audio for silent benchmark). This validates file metadata/decode, not artistic quality or native capture provenance. Inspect all critical shots and record per-gate evidence; never promote a candidate based on technical metrics alone. Output clean render, final MP4, subtitle, source, timeline and QC when available. State reused vs new frames and all limitations.

## 7. Updates
Architecture version and active benchmark version are independent. Only update the lock after a real benchmark passes its scope and retain older relevant anchors. Source slices in `assets/source-index.json` preserve the entire V6.2 master prompt, including historical constraints subordinate to V6.2. Read additional slices when needed. Do not treat historical claims as new test results.
