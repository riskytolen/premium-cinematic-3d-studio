# Premium Cinematic 3D Studio — V6.2.2

Lightweight integrated Agent Skill. Original production source and selected evidence live alongside the instructions. The original archive library remains available separately for full motion comparisons.

## Quick start
```bash
git clone https://github.com/riskytolen/premium-cinematic-3d-studio.git
cd premium-cinematic-3d-studio
python scripts/verify_core.py
python scripts/preflight.py
```
Read `SKILL.md` and `references/lightweight-library.md`. For ChatGPT, give the repository URL and direct the agent to read these files, inspect the relevant source, and retrieve any required original media. Rendering and file availability depend on the environment.

## Versions and evidence
- Architecture: 6.2.2; production policy: 6.2; active motion reference: 6.1.
- V6.2 remains still-pilot; no new motion benchmark passed in this storage migration.
- `engine/`: original scene-specific Python source and support data, from verified archives.
- `benchmarks/`: selected original stills, previews, provenance and external-media manifest.
- `assets/benchmark-lock.json`: original full archive lock, preserved; `scripts/benchmark.py` still verifies those archives.
- V6.0 full archive was incomplete during migration; the verified V6.1 pack contains a retained V6.0 source copy, but its equivalence to the full original archive has not been independently established.
- Some original media is omitted from core. Use original files when required by a reproduction or motion-quality gate. Do not claim complete parity from structural checks.

See `references/lightweight-library.md` for source map and QC policy. The previous installation guide remains at `references/install-v621.md`.
