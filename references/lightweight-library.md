# V6.2.2 Integrated lightweight library
This architecture reorganizes storage only. V6.2 visual rules supersede historical defaults; active motion reference remains V6.1. The historical G0–G6 and H0–H7 gates remain mandatory.

## Start
Run `python scripts/verify_core.py` to check exact source and selected evidence hashes, then `python scripts/preflight.py` for dependency presence. Use source paths below as starting points, not turnkey universal engines. Inspect old scripts for absolute paths, required media, EGL/VTK compatibility, and output locations before execution; copy to a new project directory. Resolve missing media or path dependencies explicitly. Do not execute source blindly.

| Theme/capability | Source starting point |
|---|---|
| Diesel, VFX | `engine/v58/benchmark_v58/diesel58.py` |
| Mechanical director | `engine/v59/benchmark_v59/diesel59.py` and `director59.py` in the same directory |
| Dam | `engine/v56/benchmark_v56/dam_transition.py` |
| Cross-theme | `engine/v57/render57.py` and `scenes/` |
| Gotthard V6.0 retained copy | `engine/v61/benchmark_v61/gotthard/source/studio60.py` |
| Narrative highlight | `engine/v61/benchmark_v61/highlight61.py` and `gotthard/source/demo61.py` |
| Contrast highlight candidate | `engine/v62/benchmark_v62/highlight62.py` and `test62.py` |

`benchmarks/core-lock.json` provides hashes, provenance and available stills. `benchmarks/external-media.json` lists excluded videos, images and audio. `assets/benchmark-lock.json` retains original full archive hashes; `scripts/benchmark.py verify --library PATH` remains the full archive verifier. No new release asset is claimed to exist. For comparisons needing full motion/audio or removed original frames, locate the applicable original archive/media and check its hash when available. Core verification alone does not pass G0, G4, H0, H5 or final QC. If relevant evidence is missing, state REVIEW_REQUIRED/BLOCKED rather than lowering the threshold.

V6.0 original ZIP could not be fully verified during conversion because the mounted copy was incomplete. The source copy from the verified V6.1 ZIP and separately available V6.0 local QC/stills are retained with explicit provenance. This is not a fresh reproduction test.

No resolution or graphics settings changed. Original selected stills are byte-identical to archive entries; derived preview JPEGs are for browsing only, not native quality metrics. Full-motion V6.1 remains external. No V6.2 motion benchmark promotion.
