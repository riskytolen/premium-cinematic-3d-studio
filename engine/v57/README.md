V5.7 Cross-theme benchmark suite
Active target: V5.7 with original V5.6 dam anchor retained. Technical PASS, visual parity REVIEW_REQUIRED.
1. Extract and verify SHA256SUMS.txt (sha256sum -c SHA256SUMS.txt).
2. Python + VTK 9.6.2, NumPy, SciPy, scikit-image, OpenCV, Pillow, FFmpeg/FFprobe; EGL headless. No OSPRay.
3. Run python check_reference57.py to reproduce 15 samples. Run python finalize57.py for the saved clip technical checks and 7 routing cases.
4. To re-render four test themes: python render57.py THEME --start 0 --count 30 then --start 30 --count 30; themes mechanical, anatomy, architecture, product. Then finalize57.py. The original dam code and benchmark are in benchmark_v56.
5. The 8s clip is newly rendered; the 14s reel incorporates the exact 6s original dam clip. No VO in graphics benchmark.
6. Routing is only a keyword suggestion, not autonomous asset generation. Use new models/scene adapters and the G0-G6 visual gates for new topics. The previous complete pack is preserved as history.
