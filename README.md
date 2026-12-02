# SmartTask AI — Prototipe Tugas Besar Agentic AI

SmartTask AI membaca agenda kalender (manual atau impor `.ics`), memeriksa bentrokan,
memilih slot belajar yang tersedia, dan meminta persetujuan sebelum menyimpan jadwal.

## Persyaratan
- Python 3.11 atau 3.12
- Internet untuk memakai Gemini API, kecuali mode algoritma/offline
- API Key dari Google AI Studio (jangan unggah ke repositori publik)

## Instalasi di Windows (PowerShell)

```powershell
cd path\ke\SmartTask_AI_Project
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Jika Python 3.11 bukan yang tersedia, sesuaikan ke versi 3.12.
Untuk aktivasi bila PowerShell terblokir, gunakan Command Prompt:

```bat
.venv\Scripts\activate.bat
```

Pada macOS/Linux: `python3 -m venv .venv && source .venv/bin/activate`.

## API Key Gemini
Buka https://aistudio.google.com/apikey dan buat kunci API. Tempelkan di
sidebar aplikasi. Alternatif: salin `.env.example` menjadi `.env`, lalu
isi `GEMINI_API_KEY=...`. **Jangan pernah mengirim atau membagikan `.env`.**
Model yang dipilih: `gemini-3.8-flash`. Akses, kuota, dan tarif dapat berubah;
periksa pada akun Google AI Studio kalian.

## Cara demonstrasi ke dosen
1. Tekan "Isi data contoh" (hanya ketika database kosong).
2. Buka tab Kalender dan amati blok abu-abu (kegiatan kuliah).
3. Buka tab Susun Jadwal AI, tekan "Minta Gemini susun jadwal".
4. Perhatikan jejak tool (cek tugas, cek kalender, susun jadwal).
5. Buka tab Kalender untuk melihat usulan warna oranye.
6. Tekan "Setujui dan simpan"; jadwal tersimpan berwarna hijau.
7. Ubah agenda kuliah, lalu coba rencanakan ulang.

## Masukkan Google Calendar
Buka Google Calendar di komputer → Settings → Import & export → Export.
Ekstrak arsip ZIP bila perlu, lalu unggah salah satu file `.ics` pada tab
Kalender. Ini **snapshot manual**, bukan koneksi sinkron otomatis. File `.ics`
sebaiknya tidak berisi agenda sensitif. Jadwal yang sudah disetujui dapat
diunduh sebagai `.ics` dan diimpor kembali ke Google Calendar.

## Pengujian

```bash
python -m pytest -q
```

## Keterangan desain
- **Use case:** pengelolaan tugas akademik berdasarkan agenda mahasiswa.
- **Fungsional:** tambah tugas, tambah/impor kegiatan kalender, membuat rencana,
  persetujuan manusia, menyimpan/mengekspor jadwal.
- **Model AI:** satu model LLM `gemini-3.8-flash`.
- **Tools:** `cek_tugas`, `cek_kalender`, `susun_jadwal`.
- **Algoritma:** deadline-first dan pemilihan slot 30 menit, diimplementasikan
  Python agar perhitungan waktu bisa diverifikasi.
- **Dataset:** data tugas dan agenda simulasi, bukan dataset pelatihan model.
- **Database:** SQLite lokal `smarttask.db`, dibuat otomatis.
- **Keterbatasan:** perencanaan hanya 7 atau 14 hari, waktu dianggap WIB,
  estimasi durasi diisi pengguna, belum ada integrasi Google Calendar real-time,
  dan jadwal yang sudah disimpan tidak otomatis diubah saat agenda baru masuk.
- **Privasi:** saat memakai Gemini API, data tugas/agenda yang diperlukan
  dikirim ke penyedia model. Gunakan data simulasi untuk demo.
