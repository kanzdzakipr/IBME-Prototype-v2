# IBME — Intelligent Bridge Maintenance Ecosystem (v2.0)

Prototipe web disertasi untuk **Preservasi Jembatan Jalan Tol Berbasis BIM 6D, BMS 2025, & Kecerdasan Buatan** — mengelola **75 aset jembatan teranonimisasi** pada koridor virtual **Koridor Tol Alpha (`BUJT-A01` – `BUJT-A75`)**.

---

## Struktur Versi Repository

| Branch / Tag | Isi | Keterangan |
| :--- | :--- | :--- |
| **`main`** (Tag `v2.0`) | **IBME Prototype v2.0** | Versi aktif & siap deploy (75 aset, 7 model BIM 3D, BMS 2025 + AI Engine, peta tanpa API key) |
| **`v1-baseline`** (Tag `v1.0`) | **IBME Prototype v1.0** | Baseline awal disertasi sebelum pembaruan antarmuka & skala koridor (arsip pembanding) |

---

## Fitur Utama IBME 2.0

1. **Multi-Model 3D BIM Parametrik (`/bim`)**
   - **7 arketipe model 3D BIM** yang otomatis terbentuk sesuai `kategori_aset`, `tipe`, dan dimensi (`panjang × lebar`) jembatan:
     1. *Overpass PC-I Girder* (28 aset) — 5 gelagar prategang, pilar portal, pagar anti-lempar, melintasi tol 2×3 lajur
     2. *Interchange Twin Box Girder* (13 aset) — 4 bentang viaduk, pilar *hammerhead* tinggi, median + PJU ganda
     3. *JPO Warren Truss* (7 aset) — rangka baja 14 panel, kanopi lengkung semi-transparan, tangga akses
     4. *Jembatan Sungai Cutwater* (8 aset) — 3 bentang lebar, pilar pemecah arus segitiga, badan sungai & rip-rap
     5. *Local Road T-Beam* (16 aset) — 2 bentang balok T beton bertulang, railing pipa baja
     6. *Twin-Cell Box Culvert* (2 aset) — gorong-gorong 2 sel dengan jalan tol melintas di atasnya
     7. *Flyover Rel Kereta Api* (1 aset) — 4 bentang PC-U girder melintasi jalur rel ganda + catenary LAA
   - Seluruh 12 elemen WBS (`WBS-1-1-1` s.d. `WBS-3-1-1`) interaktif dengan mode **Normal**, **Wireframe**, **BIM Kondisi (NK 0–4)**, **Heatmap**, **X-Ray**, **TLS LiDAR Point Cloud**, dan simulasi **Drone UAV**.
   - Dilengkapi *Quick-Switcher* 7 tipe model BIM di sudut kiri bawah viewer.

2. **Workspace Standar BMS 2025 & AI Rekomendasi (`/bms`)**
   - Alur resmi *Bridge Management System* (BMS): **Inventarisasi**, **Inspeksi (Inventarisasi / Rutin / Detail S-R-K-F-P / Khusus NDT)**, **Pemeliharaan Rutin**, **Pemeliharaan Berkala**, **Rehabilitasi & Tindakan Darurat**, serta tab **Kebijakan Utama Disertasi (Rev. 2025)**.
   - **AI Rekomendasi (`bms_ai_engine.py`)** berbasis 70 referensi kebijakan nasional & standar BUJT teranonimisasi + Tier-1 Pedoman/SOP/SMK3/SMM Disertasi (Rev. 2.0), mendukung simulasi penilaian S-R-K-F-P dan kriteria retak I/II/III.

3. **Dashboard Eksekutif & Peta Koridor Tanpa API Key (`/dashboard`, `/drone-route`)**
   - 6 kartu KPI live, Radar Kesehatan 6 Dimensi (dibandingkan rata-rata 75 aset), Watchlist Prioritas, dan AI Priority Action Plan.
   - Peta Leaflet interaktif dengan **4 basemap gratis tanpa API key** (*Carto Voyager*, *OpenStreetMap*, *Esri World Imagery Satellite*, *Carto Dark*) + *auto-failover* & fallback offline SVG.

4. **Portofolio 75 Aset BUJT (`/portfolio`) & Modul Pendukung**
   - Matriks inspeksi 75 aset dengan filter cepat, *Slide-Over Asset Detail Drawer*, status verifikasi, dan ekspor Excel (`/api/portfolio/export`).
   - Dilengkapi modul **Risk Register (`/risk-register`)**, **Simulasi Multi-Tahun (`/year-simulation`)**, **Evidence Lab (`/evidence-lab`)**, **Laser Scanner TLS (`/laser-scanner`)**, **Agent Office (`/agent-office`)**, dan **Database Regulasi + SMK3/SMM (`/database`)**.

---

## Cara Menjalankan Secara Lokal

### Prasyarat
- Python 3.10+ (disarankan 3.11)

### Instalasi & Menjalankan
```bash
git clone https://github.com/<USERNAME>/<NAMA-REPO>.git
cd <NAMA-REPO>

python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt
python app.py
```

Aplikasi berjalan di **http://127.0.0.1:5050** (database SQLite `data/bridge.db` beserta 75 aset jembatan, 112 inspeksi, 112 risk register, dan 25 paket pemeliharaan akan **terbentuk dan terisi otomatis** saat pertama kali dijalankan).

### Menjalankan dengan Docker
```bash
docker build -t ibme-v2 .
docker run -p 5000:5000 -e SECRET_KEY="ganti-dengan-kunci-rahasia-anda" ibme-v2
```

### Deploy Online (Render / Railway)
Repository ini sudah siap di-deploy langsung menggunakan `Dockerfile` atau perintah start:
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn -w 2 -b 0.0.0.0:$PORT --timeout 120 app:app`
- **Environment Variable:** `SECRET_KEY` (isi string acak yang kuat)

---

## Akun Demo (Tersedia Tombol Isi Cepat 1-Klik di Halaman Login)

| Peran | Username | Password |
| :--- | :--- | :--- |
| Administrator | `admin` | `admin123` |
| Pemeriksa / Inspector | `pemeriksa` | `periksa123` |
| Viewer | `viewer` | `viewer123` |

---

## Catatan Kerahasiaan & Anonimisasi
Seluruh data jembatan dalam repository ini telah **dianonimisasi** menjadi koridor virtual (*Koridor Tol Alpha*). Dokumen referensi PDF internal (`docs/reference/`) dan variabel rahasia (`.env`) dikecualikan melalui `.gitignore`.
