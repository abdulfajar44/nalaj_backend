# Nalaj Backend - REST API, SQLite & AI Computer Vision

Backend mandiri untuk aplikasi **RoadGuard AI / NALAJ (Deteksi & Inspeksi Kerusakan Jalan)** menggunakan **FastAPI**, **SQLite**, dan pipeline AI (**YOLOv8 + MobileNetV2 & RF-GWO**).

Lokasi proyek backend: nalaj_backend

---

## Fitur Utama

1. **Database & Penyimpanan Lokal Gratis**: Menggunakan SQLite (
alaj_server.db) dan folder lokal uploads/ untuk foto profil maupun foto hasil inspeksi.
2. **Google OAuth 2.0**: Endpoint /api/v1/auth/login-google dan /api/v1/auth/logout untuk autentikasi akun Google petugas.
3. **Manajemen Profil Petugas**: Endpoint /api/v1/profile dan /api/v1/profile/photo untuk melihat serta memperbarui Nama, NIP, Jabatan, Instansi Pelaksana, foto profil, dan statistik live inspeksi.
4. **AI Computer Vision (YOLOv8 + MobileNetV2 + RF-GWO)**: Endpoint /api/v1/detection/analyze untuk mendeteksi lokasi bounding box kerusakan jalan dan mengklasifikasikan jenis kerusakan (pothole, crack, surface_erosion), tingkat keparahan (Tinggi, Sedang, Rendah), serta estimasi dimensi.
5. **Riwayat, Statistik & Laporan PDF**: Endpoint /api/v1/inspections, /api/v1/inspections/summary/dashboard, dan /api/v1/inspections/{id}/pdf untuk riwayat inspeksi serta ekspor laporan PDF.
6. **Dokumentasi API Interaktif**: Swagger UI tersedia otomatis di http://localhost:8000/docs.

---

## Panduan Menjalankan Backend

### 1. Masuk ke Direktori Backend

`powershell
cd nalaj_backend
`

### 2. Aktifkan Virtual Environment

`powershell
# Jika belum ada virtual environment:
python -m venv .venv

# Aktifkan:
.\.venv\Scripts\Activate.ps1
`

### 3. Install Dependensi

`powershell
pip install -r requirements.txt
`

### 4. Jalankan Server FastAPI

`powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
`

Setelah server menyala:
- Swagger UI: **http://localhost:8000/docs**
- Health Check: **http://localhost:8000/health**

---

## Perintah Penggunaan Flutter (Aplikasi Frontend 
alaj)

Setelah server backend berjalan, jalankan aplikasi Flutter dari folder nalaj:

`powershell
# 1. Masuk ke folder Flutter
cd nalaj

# 2. Pasang dependensi Flutter
flutter pub get

# 3. Cek perangkat / emulator yang terhubung
flutter devices

# 4. Jalankan aplikasi di emulator / HP
flutter run

# 5. Cek analisis kode & jalankan test
flutter analyze
flutter test

# 6. Build APK rilis Android
flutter build apk --release
`

Shortcut saat lutter run aktif:
- **
**: Hot Reload
- **R**: Hot Restart
- **q**: Berhenti

---

## Koneksi dari Aplikasi Flutter ke Backend

- **Emulator Android**: http://10.0.2.2:8000
- **Perangkat Fisik (HP)**: IP Wi-Fi komputer/laptop pada jaringan yang sama (contoh: http://192.168.1.10:8000)
- **Flutter Web / Windows**: http://localhost:8000

---

## Struktur Direktori

`	ext
nalaj_backend/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── auth.py          # Google Login & Logout
│   │       ├── detection.py     # Upload foto & deteksi AI
│   │       ├── inspections.py   # CRUD Riwayat, Statistik & PDF
│   │       ├── profile.py       # Profil petugas & foto avatar
│   │       └── router.py        # Central Router
│   ├── core/
│   │   ├── config.py            # Konfigurasi aplikasi
│   │   └── database.py          # Koneksi SQLite & SQLAlchemy Base
│   ├── models/
│   │   ├── inspection.py        # Model tabel inspections
│   │   └── officer.py           # Model tabel officers
│   ├── schemas/
│   │   ├── auth.py              # Skema login & token
│   │   ├── inspection.py        # Skema inspeksi & bounding box
│   │   └── officer.py           # Skema profil petugas
│   └── services/
│       ├── google_auth.py       # Verifikasi token Google
│       ├── pdf_service.py       # Generator laporan PDF
│       └── yolo_service.py      # Deteksi YOLOv8 + RF-GWO
├── uploads/                     # Penyimpanan lokal foto profil & inspeksi
├── weights/                     # Bobot model AI (best.pt, rf_hybrid_gwo_model.joblib, class_names.json)
├── .gitignore                   # Daftar file/folder yang diabaikan Git
├── nalaj_server.db              # Database SQLite
└── requirements.txt
`
