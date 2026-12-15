# AI Camera Safety Forklift

Aplikasi desktop berbasis PyQt5 untuk memantau keselamatan operasional forklift melalui kamera dan model AI. Aplikasi menyediakan tampilan monitoring, pemeriksaan koneksi perangkat, pencatatan pelanggaran, serta konfigurasi kamera, model, database, area deteksi, dan jadwal shift.

> **Status:** prototipe/operasional internal. Validasi perangkat keras, model AI, dan skema database tetap diperlukan sebelum digunakan di lingkungan produksi.

## Fitur

- Monitoring empat sumber kamera.
- Inferensi object detection menggunakan model YOLO/Ultralytics.
- Pemilihan model AI dan pengaturan koordinat area deteksi.
- Pemeriksaan koneksi kamera, SQL Server, dan perangkat MOXA melalui Modbus TCP.
- Integrasi database umum dan database OPC MOXA.
- Tampilan status seatbelt, forklift, zona, andon, dan koneksi sistem.
- Pengaturan kompresi gambar, ketebalan waktu pelanggaran, direktori riwayat, dan jadwal shift.
- Tampilan riwayat data pelanggaran.
- Mode pengujian menggunakan berkas video pada direktori `video testing/`.

## Arsitektur Singkat

```text
main.py
  └── views/
        └── view_main_window.py
              ├── backend/              # worker koneksi, status, dan integrasi perangkat
              ├── configs/              # konfigurasi runtime berbasis JSON
              ├── models/               # model YOLO (.pt atau .onnx)
              ├── assets/               # ikon aplikasi
              └── video testing/        # sumber video untuk pengujian
```

`view_main_window.py` membuat worker terpisah untuk memeriksa koneksi database, MOXA, dan kamera secara berkala. Status worker dikirim ke UI menggunakan signal PyQt.

## Prasyarat

- Windows dengan Python 3.10 atau lebih baru.
- SQL Server yang dapat diakses aplikasi.
- Microsoft ODBC Driver for SQL Server (misalnya ODBC Driver 17 atau 18).
- Perangkat MOXA yang mendukung Modbus TCP, jika integrasi MOXA digunakan.
- Kamera RTSP/stream yang valid atau berkas video untuk mode pengujian.
- Driver GPU CUDA yang sesuai jika inferensi menggunakan GPU. CPU tetap dapat digunakan, tetapi biasanya lebih lambat.

## Instalasi

Buka PowerShell dari root proyek:

```powershell
cd "C:\Users\gundu\OneDrive\Desktop\RUDIYANTO_DATA\PROJECTS\[DENSO 2] SAFETY FORKLIFT\code\AI Camera Safety Forklift"
```

Buat dan aktifkan virtual environment:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependensi Python:

```powershell
python -m pip install --upgrade pip
python -m pip install PyQt5 pyodbc requests opencv-python torch numpy ultralytics imageio-ffmpeg
```

Jika PowerShell menolak aktivasi script, gunakan:

```powershell
.\.venv\Scripts\python.exe -m pip install PyQt5 pyodbc requests opencv-python torch numpy ultralytics imageio-ffmpeg
```

## Build executable Windows

Gunakan environment aplikasi yang sudah memiliki semua dependensi, termasuk
`onnxruntime` jika menggunakan model ONNX. Instal cx_Freeze lalu jalankan:

```powershell
python -m pip install cx_Freeze
python setup.py build
```

Hasilnya adalah folder `build\exe.win-amd64-<versi-python>` yang berisi
`AI Camera Safety Forklift Milkrun.exe`. Distribusikan seluruh folder, bukan
hanya file exe. Folder build mencakup konfigurasi dan model saat ini; periksa
dan lindungi kredensial dalam konfigurasi sebelum mendistribusikannya. Kode
aplikasi dalam `backend` dan `views` juga disertakan sebagai file Python.

Salin lisensi yang valid untuk komputer tujuan ke `licenses\license.lic` dan
public key ke `licenses\public_key.pem` di dalam folder build. File
`configs\config.ini` harus sesuai dengan lisensi. Private key tidak disertakan.
Periksa kembali path model, kamera, database, dan direktori riwayat pada komputer
tujuan; driver ODBC dan perangkat MOXA tetap harus tersedia di sana.
Diagnostik performa streaming (device, waktu inferensi, dan laju frame) ditulis
setiap lima detik ke
`%LOCALAPPDATA%\AI Camera Safety Forklift Milkrun\performance.log`.

## Konfigurasi

Semua konfigurasi runtime berada di `configs/`:

| File | Kegunaan |
| --- | --- |
| `config_camera.json` | Sumber kamera atau video untuk kamera 1-6 |
| `config_model_ai.json` | Path model deteksi YOLO `.pt` atau `.onnx` yang digunakan |
| `config_coordinates.json` | Koordinat area deteksi setiap kamera |
| `config_database.json` | Koneksi database utama |
| `config_database_moxa.json` | Koneksi database OPC MOXA |
| `config_tables.json` | Nama tabel, FID perangkat tetap, dan pemetaan `FDEVICES` |
| `config_moxa_forklift.json` | IP/port perangkat MOXA forklift |
| `config_moxa_zone.json` | IP/port perangkat MOXA zona |
| `config_compress_image.json` | Pengaturan kompresi gambar |
| `config_compress_videos.json` | Target ukuran dan resolusi maksimum video terkompresi |
| `config_directory_history.json` | Direktori penyimpanan riwayat |
| `config_shift_schedule.json` | Jadwal shift |
| `config_thickness.json` | Pengaturan overlay timestamp, confidence, dan IoU deteksi |

Sebelum menjalankan aplikasi:

Pastikan nilai pada `devices` di `config_tables.json` sesuai dengan `FDEVICES`
di database. `config_signals.json` tidak lagi digunakan sebagai sumber pemetaan.
Rotary Zone B tidak digunakan dan tidak dipantau.
FID `fid_signal_seatbelt_flt_A/B` adalah ID baris seatbelt di tabel sinyal;
`fid_seatbelt_flt_A/B` adalah ID baris pada tabel input MOXA. Pastikan keduanya
sesuai tabel masing-masing sebelum mengubah konfigurasi.
Pastikan semua nama tabel di `config_tables.json` sesuai dengan database yang
digunakan; nama tabel dapat memakai awalan skema seperti `dbo.nama_tabel`.

1. Ubah seluruh host, port, username, dan password database sesuai lingkungan target.
2. Pastikan sumber RTSP kamera dapat diakses dari jaringan PC tujuan. Untuk model,
   gunakan path relatif seperti `models\best_4_east.pt`; jika path absolut dari PC
   pembuat tidak tersedia, aplikasi akan mencoba file dengan nama yang sama di
   folder `models` paket.
3. Pastikan `models/best_3_west.pt` atau model pilihan tersedia.
4. Sesuaikan koordinat pada `config_coordinates.json` dengan resolusi kamera.
5. Pastikan alamat MOXA dapat dijangkau jika worker MOXA diaktifkan.

Deteksi pelanggaran Zone A menggunakan status seatbelt dan koneksi MOXA forklift A;
Zone B menggunakan forklift B. Setelah jeda seatbelt berakhir, person dan forklift
yang terdeteksi dalam koordinat zona yang sama (termasuk pada kamera berbeda)
langsung memicu suara peringatan, yang diulang selama kedua objek terdeteksi
bersama. Ketika deteksi terputus di semua zona, suara yang sedang diputar tetap
berjalan sampai selesai tanpa mengulang. Setelah 5 detik terdeteksi
terus-menerus, sesi pelanggaran dimulai terpisah per zona; hitungan direset jika
deteksi terputus. Hasil deteksi kamera dipakai
maksimal 1 detik ketika frame berikutnya belum tersedia. Tiap kamera hanya
menyimpan frame terbaru yang belum diproses; frame lama dilewati agar antrean
tidak menambah delay. Inferensi berjalan setiap kali frame baru tersedia, jadi
laju tampilan beranotasi tetap dibatasi kemampuan model dan perangkat. Kamera yang mendeteksi
objek menghasilkan foto dan video beranotasi serta catatan database. Setiap kamera
yang terlibat merekam satu video 10 detik per pelanggaran, termasuk ketika
pelanggaran berakhir lebih cepat. Frame terakhir diulang bila frame baru terlambat;
peringatan dicatat jika frame tidak tersedia selama 1 detik. Saat streaming dijeda
atau aplikasi ditutup, rekaman yang belum selesai dihentikan lebih awal. Pastikan
koordinat kamera untuk masing-masing zona dan nama kelas model sesuai. Inferensi
model menampilkan prediksi dengan confidence mulai dari 0.25. Confidence Threshold
di pengaturan hanya menentukan minimum confidence objek agar memenuhi syarat
pelanggaran di zona; IoU Threshold mengatur penyaringan overlap oleh model. Nilai
yang tersimpan di `config_thickness.json` diperbarui otomatis saat inferensi.
Status bar kamera yang mendeteksi person atau forklift dalam zona yang sedang
mengalami pelanggaran berwarna merah; kamera lainnya hijau. Status kembali hijau
saat person dan forklift tidak lagi terdeteksi bersama dalam zona tersebut dan
koneksi MOXA normal. Saat koneksi MOXA terputus, status bar berkedip serempak
merah dan oranye setiap detik: kamera 1–3 mengikuti forklift A, kamera 4–6
mengikuti forklift B, dan seluruh kamera mengikuti MOXA Zone. Warna merah
pelanggaran tetap diprioritaskan di atas kedipan koneksi.

Saat aplikasi utama berjalan, data `TB_H_VIOLATION` diperiksa setiap detik di
background. Dialog pelanggaran tampil otomatis bila ada data dan akan tampil
kembali setelah ditutup selama data tersebut belum di-unlock.

Foto pelanggaran dikompresi sesuai `target_size_kb` (1 KB = 1024 byte) dan
`target_quality` maksimum pada pengaturan gambar. Resolusi dikurangi jika
perlu agar memenuhi target. Video yang melebihi target pada pengaturan video
dikompresi menggunakan FFmpeg di background, dengan resolusi maksimum 1280×720
dan target awal 10.000 KB; keduanya dapat diubah melalui menu **Compress Videos
Settings**. File video yang sudah di bawah target tidak diubah. Blob database
diambil dari file yang sama setelah kompresi selesai. Jika kompresi gagal,
file asli dipertahankan, kesalahan dicatat, dan blob video tidak disimpan.

Untuk model ONNX, pasang `onnxruntime` untuk CPU atau `onnxruntime-gpu` untuk CUDA,
sesuai lingkungan dan dependensi CUDA yang tersedia. Model harus berupa model
deteksi Ultralytics dengan batch 1 atau batch dinamis; setiap kamera diproses
secara terpisah. Model ONNX dengan resolusi input tetap harus menggunakan ukuran
640 × 640. Jika CUDA tidak tersedia di ONNX Runtime, inferensi ONNX menggunakan CPU.

### Keamanan konfigurasi

File JSON saat ini menyimpan kredensial secara langsung. Jangan membagikan atau meng-commit kredensial nyata. Gunakan akun database dengan hak akses minimum, ganti password bawaan, dan pertimbangkan memindahkan secret ke environment variable atau secret manager sebelum deployment.

## Menjalankan Aplikasi

Jalankan dari root proyek agar import modul dan path aset bekerja sesuai struktur aplikasi:

```powershell
.\.venv\Scripts\python.exe main.py
```

Aplikasi akan membuka jendela utama dalam mode fullscreen. Menu utama menyediakan:

- **File:** start, pause, minimize, logout, dan exit.
- **Settings:** konfigurasi database, kamera, model, koordinat, kompresi, direktori, dan shift.
- **Record Data Violation:** melihat catatan pelanggaran.
- **Help:** informasi aplikasi.

## Pengujian dengan Video

Untuk pengujian tanpa kamera langsung, gunakan berkas pada `video testing/`. Contoh konfigurasi sumber video:

```json
{
  "camera_1": "video testing/WEST_CAM1.mp4",
  "camera_2": "video testing/WEST_CAM2.mp4",
  "camera_3": "video testing/WEST_CAM3.mp4",
  "camera_4": "video testing/WEST_CAM4.mp4"
}
```

Pastikan aplikasi dijalankan dari root proyek karena path tersebut relatif terhadap current working directory.

## Konversi Model ke ONNX

Skrip konversi menggunakan Ultralytics. Dari root proyek, jalankan:

```powershell
python models/convert_pt_onnx.py
```

Secara default, skrip mengonversi `models/best_3_west.pt` ke ONNX dengan ukuran input 640. Model dan opsi ekspor dapat diubah:

```powershell
python models/convert_pt_onnx.py models/best_3_west.pt --imgsz 640 --output models/best_3_west.onnx
```

Gunakan `--dynamic` untuk dimensi input dinamis, `--opset <versi>` untuk memilih ONNX opset, atau `--no-simplify` untuk menonaktifkan penyederhanaan model.

## Struktur Direktori

```text
.
├── main.py
├── imports.py
├── assets/
├── backend/
├── configs/
├── models/
├── views/
└── video testing/
```

## Troubleshooting

### `ModuleNotFoundError`

Pastikan virtual environment aktif dan dependensi ter-install pada interpreter yang sama dengan yang digunakan untuk menjalankan `main.py`.

### `pyodbc` gagal terhubung

Periksa SQL Server aktif, host/port dapat dijangkau, kredensial benar, database tersedia, dan Microsoft ODBC Driver sudah terpasang.

### Kamera tidak tampil

Pada PC tujuan, uji setiap URL RTSP menggunakan VLC. Pastikan PC memiliki rute
ke jaringan/VLAN kamera, kredensial valid, dan firewall tidak memblokir RTSP.
Jika VLC bisa menampilkan stream tetapi aplikasi tidak, coba ubah encoding kamera
dari H.265/HEVC ke H.264. Periksa juga `model_path` pada
`config_model_ai.json` dan pastikan seluruh folder hasil build dipindahkan.

### Model tidak ditemukan atau inferensi gagal

Periksa `model_path` pada `config_model_ai.json`, keberadaan file `.pt` atau `.onnx`, versi `torch`/`ultralytics`, ONNX Runtime untuk model ONNX, dan kompatibilitas driver GPU jika CUDA digunakan.

### MOXA berstatus offline

Pastikan alamat IP dan port pada konfigurasi benar, perangkat berada pada jaringan yang sama, dan port Modbus TCP tidak diblokir firewall.

## Catatan Pengembangan

- Belum tersedia file dependency terpin seperti `requirements.txt`; versi paket perlu distandardisasi sebelum deployment berulang.
- Konfigurasi dan kredensial sebaiknya dipisahkan dari source control.
- Uji end-to-end perlu mencakup kamera nyata, koneksi SQL Server, perangkat MOXA, dan skenario kehilangan koneksi.
- Berkas `__pycache__/` dan media uji berukuran besar sebaiknya dikelola melalui aturan ignore atau penyimpanan artefak terpisah.

## Lisensi

Belum ditentukan. Tambahkan informasi lisensi dan pemilik hak cipta sebelum distribusi di luar organisasi.
"# AI-Camera-Safety-Forklift-DMIA-Milkrun" 
"# Denso2-Bus-AC-AI-Camera-Safety-Forklift" 
"# Denso2-South-AI-Camera-Safety-Forklift" 
