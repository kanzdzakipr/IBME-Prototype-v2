# BrIMMS AI - Bridge E-Maintenance System

Sistem manajemen pemeliharaan jembatan berbasis AI untuk disertasi S3.
Stack: Python/Flask · SQLite · Three.js · Autodesk Forge Viewer · Leaflet.js

---

## Instalasi Cepat

### 1. Clone & Install
```bash
git clone <repo-url>
cd bridge-maintenance
pip install -r requirements.txt
```

### 2. Environment Variables
```bash
cp .env.example .env
```
Edit `.env`:
```
SECRET_KEY=ganti_dengan_string_acak_panjang
FLASK_DEBUG=0

# Opsional - untuk Autodesk Forge Viewer otomatis
FORGE_CLIENT_ID=your_client_id
FORGE_CLIENT_SECRET=your_client_secret
```

### 3. Jalankan (Development)
```bash
python app.py
# atau
start.bat
```
Akses: **http://localhost:5000**

### 4. Jalankan (Production)
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

---

## Akun Default

| Username | Password | Role | Akses |
|----------|----------|------|-------|
| `admin` | `admin123` | Admin | Penuh - termasuk manajemen user & settings |
| `pemeriksa` | `periksa123` | Inspector | Input inspeksi + semua halaman view |
| `viewer` | `viewer123` | Viewer | View-only, tanpa form inspeksi |

> **Penting:** Ganti password default setelah pertama login via Settings → Password.

---

## Modul Aplikasi

| URL | Modul | Deskripsi |
|-----|-------|-----------|
| `/dashboard` | Dashboard KPI | Peta jembatan, statistik kondisi, radar chart 6D, AI priority action |
| `/database` | Database & Dokumen | Knowledge base, dokumen teknis, pencarian |
| `/inspeksi` | Inspeksi & Form | Form inspeksi digital, log inspeksi, tab pemeliharaan |
| `/bim` | BIM & 3D Viewer | Autodesk Forge Viewer + Three.js fallback, WBS binding, TLS simulation |
| `/drone-route` | Drone Route Planning | Leaflet map, waypoint otomatis, GSD kalkulasi |
| `/laser-scanner` | Laser Scanner TLS | Simulasi scan, animasi point cloud, tabel deviasi |
| `/ai-decision` | AI Decision Support | Matriks prioritas 2×2, radar chart, top-10 risiko |
| `/risk-register` | Risk Register | Tabel risiko, filter, update status, detail S/P/I |
| `/laporan` | Laporan | Print-ready report, export Excel (.xlsx) |
| `/settings` | Settings (Admin) | Manajemen user, ganti password, production checklist |

---

## Arsitektur Data Flow

```
Form Inspeksi
    │
    ▼
Kalkulasi NK (Nilai Kondisi 0-4)
    │
    ├── Risk Register (auto-insert, sort by risk_score)
    │       └── AI Priority Action Plan (dashboard)
    │
    ├── kondisi_global jembatan (update otomatis)
    │
    └── Radar Chart 6 Dimensi (dashboard real-time)
            └── BIM Color Override (NK → warna elemen)
```

---

## Struktur Folder

```
bridge-maintenance/
├── app.py                  # Entry point Flask
├── database.py             # Schema SQLite + seed data
├── extensions.py           # Flask-Limiter
├── requirements.txt
├── .env.example
├── start.bat               # One-click run (Windows)
├── seed_demo.py            # Seed data demo realistis
├── aps_upload.py           # Helper upload RVT ke APS
├── data/
│   ├── bridge.db           # SQLite database
│   └── bridge_elements.json
├── routes/
│   ├── auth.py             # Login/logout
│   ├── dashboard.py        # Dashboard + login_required + role_required
│   ├── inspeksi.py         # Form inspeksi + risk register API
│   ├── bim.py              # BIM viewer page
│   ├── forge.py            # Autodesk Forge OAuth + token API
│   ├── pages.py            # Risk register, AI decision, laporan, drone, laser
│   ├── settings.py         # Settings + user management
│   ├── database_module.py  # Database & dokumen
│   └── pemeliharaan.py     # Log pemeliharaan
├── templates/              # Jinja2 HTML templates
└── static/
    └── uploads/            # Foto kerusakan (auto-created)
```

---

## Role & Hak Akses

| Fitur | Admin | Inspector | Viewer |
|-------|:-----:|:---------:|:------:|
| Dashboard, BIM, Laporan, AI | ✅ | ✅ | ✅ |
| Input Inspeksi & Pemeliharaan | ✅ | ✅ | ❌ |
| Settings & Manajemen User | ✅ | ❌ | ❌ |

---

## BIM Viewer - Autodesk Forge

**Mode otomatis** (butuh APS credentials di .env):
```
FORGE_CLIENT_ID=...
FORGE_CLIENT_SECRET=...
```

**Mode manual** (untuk demo):
1. Buka model di Autodesk Viewer (viewer.autodesk.com)
2. Gunakan bookmarklet "BrIMMS Token" → token otomatis disalin
3. Paste di BIM Viewer → "Muat Autodesk BIM"

Atau klik **"Buka BIM Viewer"** untuk buka model di tab baru tanpa token.

---

## API Endpoints Utama

| Method | Endpoint | Deskripsi |
|--------|----------|-----------|
| GET | `/api/dashboard/radar` | Data radar chart 6 dimensi |
| GET | `/api/dashboard/charts` | Trend inspeksi, distribusi risk, distribusi NK |
| POST | `/api/inspeksi` | Submit inspeksi baru |
| GET | `/api/inspeksi/list` | List inspeksi per jembatan |
| GET | `/api/bim/{jid}/kondisi` | Kondisi WBS per elemen |
| GET | `/api/laporan/{jid}` | Data laporan jembatan |
| GET | `/api/laporan/{jid}/export` | Export Excel (.xlsx) |
| POST | `/api/drone-route/generate` | Generate waypoints drone |
| GET | `/api/laser-scanner/{jid}/scan` | Simulasi TLS scan |
| GET | `/api/forge/token` | Get APS access token |

---

## Deployment VPS (Ubuntu/Debian)

```bash
# 1. Setup
sudo apt update && sudo apt install python3-pip nginx -y
pip install -r requirements.txt
cp .env.example .env && nano .env   # set SECRET_KEY

# 2. Gunicorn sebagai service
gunicorn -w 4 -b 127.0.0.1:5000 app:app --daemon

# 3. Nginx reverse proxy
# /etc/nginx/sites-available/brimms:
#   server {
#     listen 80;
#     server_name yourdomain.com;
#     location / { proxy_pass http://127.0.0.1:5000; }
#     location /static { alias /path/to/bridge-maintenance/static; }
#   }

# 4. SSL (opsional)
sudo certbot --nginx -d yourdomain.com
```

**Deploy dengan Docker (VPS Hostinger dkk.):** lihat `PETUNJUK-DEPLOY-HOSTINGER-VPS.txt` -
tinggal `docker compose up -d --build`, sudah termasuk gunicorn di dalam image.

---

## Tech Stack

- **Backend**: Python 3.x · Flask · SQLite · Gunicorn
- **Frontend**: Vanilla JS · Chart.js · Leaflet.js · Three.js · Font Awesome
- **BIM**: Autodesk Platform Services (APS/Forge) Viewer SDK v7
- **Auth**: Werkzeug password hashing · Flask-Session · Flask-Limiter
- **Export**: openpyxl (Excel)
