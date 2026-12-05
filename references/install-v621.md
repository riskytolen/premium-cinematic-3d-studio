# Premium Cinematic 3D Studio — V6.2.1
## Instalasi dan penggunaan
Paket ini adalah Agent Skill modular, bukan engine yang berjalan mandiri. Benchmark Library terdiri dari dua arsip asli yang tidak diubah.

### 1. File yang dibutuhkan
- Premium_Cinematic_Studio_Skill_V6.2.1.zip
- V6.0_Latest_Benchmark_Lock_Production_Pack.zip
- V6.2_High_Contrast_Production_Addon.zip

Ekstrak ZIP Skill; jangan ekstrak kedua ZIP benchmark secara manual sebelum verifikasi. Simpan keduanya di satu folder benchmark. Nama folder skill harus `premium-cinematic-3d-studio`.

### 2. Hermes Agent (Linux / WSL, profil default)
Dari direktori berisi ketiga ZIP:
```bash
mkdir -p ~/.hermes/skills ~/cinematic-benchmark-library
unzip Premium_Cinematic_Studio_Skill_V6.2.1.zip -d ~/.hermes/skills
cp V6.0_Latest_Benchmark_Lock_Production_Pack.zip V6.2_High_Contrast_Production_Addon.zip ~/cinematic-benchmark-library/
cd ~/.hermes/skills/premium-cinematic-3d-studio
python scripts/benchmark.py verify --library ~/cinematic-benchmark-library
python scripts/preflight.py
```
Gunakan `python3` bila `python` tidak tersedia. Python 3.11+ diperlukan untuk verifier (hashlib.file_digest). Gunakan terminal dan filesystem yang benar-benar dapat diakses agent. Instal dependensi hanya jika perlu dan diizinkan; gunakan Python environment terpisah. FFmpeg/FFprobe harus tersedia pada PATH. VTK offscreen wajib diuji.
Buka ulang sesi Hermes, lalu panggil:
```
/premium-cinematic-3d-studio Buat animasi 60 detik tentang cara kerja mesin jet pesawat. Benchmark ada di ~/cinematic-benchmark-library.
```
Jika profil atau backend terminal berbeda, gunakan lokasi skill dan library sesuai profil/backend tersebut.

### 3. ChatGPT
Jika fitur Personal Skills tersedia pada akun/workspace: Plugins > Skills > Create > Upload from your computer. Pilih ZIP skill. Arsip benchmark tetap harus tersedia untuk sesi yang menjalankan produksi.
Jika tidak ada menu Skills, unggah tiga ZIP ke chat atau proyek ChatGPT dan minta baca SKILL.md di ZIP pertama sebagai workflow. Ini bukan instalasi Skill permanen. Tidak menjamin environment punya semua dependensi.
Contoh: "Gunakan SKILL.md V6.2.1 dan kedua arsip benchmark. Buat animasi 60 detik cara kerja mesin jet; jalankan G0–G6 dan H0–H7."

### 4. Pengembangan berikutnya
Edit modul terkait dan pertahankan kontrak utama. Uji render aktual sebelum promosi benchmark. Versi arsitektur 6.2.1 tidak menaikkan benchmark gerak 6.1. V6.2 masih kandidat still-pilot. Simpan manifest baru dengan hash nyata dan bukti QC.
File assets/architecture-qc.json mencatat pengujian konversi saat ini. Belum ada tes instalasi lintas platform atau render ulang dalam konversi ini.

Referensi platform:
- https://agentskills.io/specification
- https://hermes-agent.nousresearch.com/docs/user-guide/features/skills
- https://help.openai.com/en/articles/20001066-skills-in-chatgpt
