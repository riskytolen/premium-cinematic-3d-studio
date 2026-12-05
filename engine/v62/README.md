# V6.2 — High Contrast Narrative Highlight

Full cumulative master prompt, candidate implementation, actual A/B/C stills, QC and cue map. Prior V6.1 add-on bundled unchanged; keep the separate V6.0 production pack as historical anchor. V6.1 remains active motion benchmark; V6.2 contrast stills are additional required visual reference. Do not claim a new V6.2 motion benchmark.

## Reproduction
1. Verify `sha256sum -c SHA256SUMS.txt`. Extract `prior/V6.1_Narrative_Highlight_Production_Addon.zip` into `base61/`. Verify its SHA256SUMS.txt.
2. In `benchmark_v62`, set `V61_SOURCE` to the absolute path of `base61/benchmark_v61`. Requires VTK 9.6.2, NumPy, SciPy, OpenCV, Pillow; EGL backend. Run `python test62.py` for full native A/B/C comparison. For resource-constrained environments, run individual samples using `python test62.py --sample 525` etc.; run `python test62.py --seek` separately.
3. Preserve semantic prop registry and geometry, update scene, capture baseline, obtain visible mask through VTK selector, use locked palette and compose. `frame()` demonstrates integration. Original V6.1 cues are inherited; actual V6.2 motion clip and audio sync remain untested.
4. Inspect masks for assembly, transparencies and occlusion; fix framing of gripper. The screen-space halo is not physical light emission.
