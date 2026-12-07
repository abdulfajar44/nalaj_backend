# NALAJ Backend — REST API & AI Deteksi Kerusakan Jalan

Backend REST API untuk aplikasi **NALAJ / RoadGuard AI (Deteksi & Inspeksi Kerusakan Jalan)** menggunakan **FastAPI**, **SQLite** (lokal tanpa biaya), dan pipeline AI hybrid (**YOLOv8 + MobileNetV2 + Random Forest GWO**).

---

## Prasyarat

- **Python 3.10+** (disarankan 3.11–3.13)
- **Git** *(opsional, untuk clone/push repository)*
- **Flutter SDK** *(jika menjalankan aplikasi mobile/web frontend)*

---

## 1. Setup Awal (Instalasi)

Buka terminal / PowerShell lalu masuk ke folder backend:

```powershell
cd C:\Users\User\(sesuaikan)\nalaj_backend
```

### Buat & Aktifkan Virtual Environment

```powershell
# 1. Buat virtual environment (cukup sekali di awal)
python -m venv .venv

# 2. Aktifkan virtual environment
.\.venv\Scripts\Activate.ps1
```

> **Catatan PowerShell:** Jika muncul error *Execution Policy* saat mengaktifkan `.venv`, jalankan perintah berikut lalu ulangi langkah aktivasi:
> ```powershell
> Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
> ```

### Install Dependensi

```powershell
pip install -r requirements.txt
```

> Proses ini juga akan memasang `ultralytics`, `torch`, `torchvision`, `scikit-learn`, `joblib`, dan `reportlab`. Saat pertama kali dijalankan, `MobileNetV2` akan mengunduh bobot pretrained ImageNet (~14 MB) secara otomatis.

---

## 2. Menjalankan Server Backend

Pastikan `.venv` sudah aktif, lalu jalankan Uvicorn:

```powershell
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Atau tanpa mengaktifkan `.venv` secara manual:

```powershell
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Verifikasi Server Berjalan

Setelah server menyala, buka di browser:
- **Health Check:** `http://localhost:8000/health`
- **Dokumentasi Interaktif (Swagger UI):** `http://localhost:8000/docs`

Database SQLite (`nalaj_server.db`) dan folder `uploads/` akan otomatis dibuat saat server pertama kali dijalankan.

---

## 3. Cara Kerja Pipeline AI

Endpoint `POST /api/v1/detection/analyze` memproses foto jalan melalui 2 tahap:

1. **Tahap 1 — YOLOv8 (`weights/best.pt`)**
   Mendeteksi lokasi kerusakan (*bounding box* `x, y, w, h`) dan mengestimasi dimensi kerusakan.
2. **Tahap 2 — MobileNetV2 + RF-GWO (`weights/rf_hybrid_gwo_model.joblib`)**
   Mengekstrak 1280 fitur dari setiap area *bounding box* dan mengklasifikasikan jenis kerusakan berdasarkan `weights/class_names.json`:
   - `crack` → Retakan Jalan
   - `pothole` → Lubang Jalan
   - `surface_erosion` → Erosi / Aus Permukaan Jalan

Jika tidak ada kerusakan terdeteksi, API mengembalikan status **Kondisi Jalan Normal** (`is_normal: true`).

---

## 4. Menghubungkan dengan Aplikasi Flutter

Sesuaikan **Base URL** di aplikasi Flutter berdasarkan perangkat yang digunakan:

| Perangkat Pengujian | Base URL | Keterangan |
| :--- | :--- | :--- |
| **Emulator Android** | `http://10.0.2.2:8000` | `10.0.2.2` adalah IP khusus emulator untuk mengakses `localhost` komputer |
| **HP Fisik (Wi-Fi)** | `http://<IP-Laptop>:8000` | Contoh: `http://192.168.1.10:8000` (cek dengan `ipconfig`, pastikan 1 jaringan Wi-Fi) |
| **Flutter Web / Windows** | `http://localhost:8000` | Berjalan di perangkat yang sama dengan backend |

### Menjalankan Aplikasi Flutter

```powershell
cd ..\nalaj
flutter pub get
flutter run
```

Shortcut saat `flutter run` aktif:
- `r` : Hot Reload
- `R` : Hot Restart
- `q` : Berhenti

---

## 5. Daftar Endpoint Utama

| Method | Endpoint | Fungsi |
| :--- | :--- | :--- |
| `GET` | `/health` | Cek status server |
| `POST` | `/api/v1/auth/login-google` | Login dengan Google `id_token` (mendukung `mock_token` untuk testing) |
| `GET` / `PUT` | `/api/v1/profile` | Ambil atau perbarui profil petugas |
| `POST` | `/api/v1/detection/analyze` | Upload foto jalan & deteksi kerusakan dengan AI |
| `GET` / `POST` | `/api/v1/inspections` | Ambil riwayat atau simpan hasil inspeksi |
| `GET` | `/api/v1/inspections/summary/dashboard` | Statistik ringkasan inspeksi |
| `GET` | `/api/v1/inspections/{id}/pdf` | Unduh laporan inspeksi dalam format PDF |

---

## 6. Struktur Direktori

```text
nalaj_backend/
├── app/
│   ├── api/v1/
│   │   ├── auth.py              # Login & autentikasi Google
│   │   ├── detection.py         # Upload foto & endpoint deteksi AI
│   │   ├── inspections.py       # Riwayat inspeksi, statistik & laporan PDF
│   │   ├── profile.py           # Manajemen profil petugas
│   │   └── router.py            # Central API router
│   ├── core/
│   │   ├── config.py            # Pengaturan aplikasi & path database
│   │   └── database.py          # Koneksi SQLite & SQLAlchemy Base
│   ├── models/                  # Model tabel SQLite (officer, inspection)
│   ├── schemas/                 # Skema request/response Pydantic
│   ├── services/
│   │   ├── google_auth.py       # Verifikasi token Google OAuth
│   │   ├── pdf_service.py       # Generator laporan PDF
│   │   └── yolo_service.py      # Pipeline YOLOv8 + MobileNetV2 + RF-GWO
│   └── main.py                  # Entrypoint FastAPI & static files
├── weights/
│   ├── best.pt                  # Model YOLOv8 (object detection)
│   ├── rf_hybrid_gwo_model.joblib # Model Random Forest + GWO
│   └── class_names.json         # Daftar kelas: crack, pothole, surface_erosion
├── uploads/                     # Foto hasil upload (diabaikan Git)
├── .gitignore                   # Daftar file/folder yang diabaikan Git
├── nalaj_server.db              # Database SQLite (otomatis dibuat)
└── requirements.txt             # Daftar dependensi Python
```
