25. FINAL EXPORT & TECHNICAL QC
MP4 H.264, yuv420p, AAC 48kHz, target 1080x1920 native, 30 FPS, faststart, CRF 17–20 sesuai kebutuhan. Contoh (sesuaikan input aktual): ffmpeg -framerate 30 -i frames/frame_%06d.png -i final_audio.wav -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -movflags +faststart Final_Video.mp4
Gunakan FFprobe untuk codec, duration, resolution, fps, frame count, audio, pixel format. Gunakan FFmpeg decode test untuk error; periksa frame awal/tengah/akhir dan beberapa titik transisi. Validasi narasi, subtitle, audio mix jika tersedia. Laporkan native versus export resolution, backend software/GPU, render pass yang aktif, apakah ray tracing/solver benar-benar dipakai, dan fitur yang tidak berjalan.

