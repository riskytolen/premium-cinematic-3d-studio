# Benchmark library — two volumes
Keep the original filenames in a single folder:
- V6.0_Latest_Benchmark_Lock_Production_Pack.zip (full production plus nested V5.x anchors).
- V6.2_High_Contrast_Production_Addon.zip (V6.2 still evidence plus nested V6.1 motion).
Both original archives are immutable and separate from the skill. `assets/benchmark-lock.json` lists exact hashes, nested paths, source and video names. Verify before extraction. Extract only into a new working directory; the script never runs archive code. Read source and README before executing historical checkers; their environment/path assumptions can differ. V5.4.1 legacy archive has no root SHA256SUMS; integrity is inherited from the parent member hash, not an independent per-file check. Do not replace benchmark videos with screenshots. A new motion candidate must pass the production gates before promotion.
