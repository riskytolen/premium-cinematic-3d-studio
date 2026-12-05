# V5.5 dam lighting benchmark
Run with Python, VTK 9.6.2 EGL, NumPy, SciPy, Pillow and FFmpeg available.
`OPENBLAS_NUM_THREADS=1 python dam_light.py test` checks deterministic seek at native Full HD.
`OPENBLAS_NUM_THREADS=1 python dam_light.py still 1 3 5 preview` generates internal previews.
Render using `OPENBLAS_NUM_THREADS=1 python dam_light.py render START END` for ranges 0 30, 30 60, 60 90, 90 120, 120 150, 150 180. Use concat.txt with ffmpeg -f concat -safe 0 -i concat.txt -c copy -movflags +faststart V55_Dam_Benchmark.mp4. Do not use shadow option for production; this combination failed shader compilation.
Inherited geometry and physics files are unmodified. New lighting layer is dam_light.py. See QC.txt for limitations. V5.5 is the active required quality reference under the V5.5.1 policy. This does not certify universal parity or a real dam design. Run check_reference.py for reproduction checks.
