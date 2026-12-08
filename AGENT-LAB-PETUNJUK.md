> Versi 0.5 menambah Bukti & Penilaian dan Pembuktian Inovasi. Baca [petunjuk penelitian terbaru](PEMBUKTIAN-INOVASI-PETUNJUK.md) untuk penilaian tertaut pedoman, baseline virtual, QA/realisasi, dan rancangan before–after.

# Agent Office Lab untuk BrIMMS AI

Ini adalah salinan kerja aplikasi BrIMMS AI dari folder yang diberikan. Folder sumber di drive D dan folder asli tanpa Copy tidak diubah. Environment rahasia, virtual environment, sesi login dan Git tidak disalin. Database disalin dengan snapshot lokal yang konsisten.

## Menjalankan

Gunakan Python dan dependensi requirements.txt seperti aplikasi awal. Untuk menyiapkan lingkungan baru di folder ini:

```powershell
py -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe app.py
```

Pada komputer yang sama, jalankan **start-agent-lab.bat**. Launcher menggunakan virtual environment di folder ini jika tersedia, atau Python dari folder Copy yang diberikan. File yang dijalankan tetap berasal dari salinan kerja baru; tidak mengubah sumber di drive D. Alamat laboratorium adalah `http://127.0.0.1:4532/agent-office`, berbeda dari port 5000 aplikasi awal.

Login dengan akun pada database salinan, lalu pilih **AI & Laporan → Agent Office Lab**. Jika menjalankan app.py secara langsung dengan langkah di atas, gunakan `http://localhost:5000/agent-office`. .env dari aplikasi asal tidak disertakan; integrasi APS memerlukan konfigurasi tersendiri seperti aplikasi awal.

## Alur yang ditambahkan

1. Pilih jembatan serta elemen WBS dari data BrIMMS.
2. Masukkan jenis kerusakan, parameter S/P/I 1–5, dan keterangan bukti simulasi.
3. Draft dihitung dengan fungsi NK, risiko, prioritas, dan penjelasan aturan yang sudah ada. Draft belum masuk ke inspeksi atau Risk Register.
4. Pemeriksa atau admin wajib memberi alasan dan memilih Setujui atau Minta bukti tambahan. Identitas reviewer berasal dari sesi login. Viewer hanya membaca.
5. Persetujuan menambah inspeksi berlabel **Simulasi Agent Lab** dan risiko pada database salinan menggunakan logika penyimpanan aplikasi awal. Persetujuan dan pencatatan menjadi satu transaksi; persetujuan ulang draft yang sama ditolak.
6. BIM, dashboard, AI Decision Support dan laporan membaca tabel inspeksi dan risiko yang sama. Warna model konseptual mengambil NK dari API BIM.
7. Penolakan menyimpan permintaan bukti tambahan. Revisi draft membuat record baru dengan referensi ke draft lama; tidak menambah bukti secara otomatis.

Drone Route dan TLS memakai endpoint aplikasi awal. Route menghasilkan rencana waypoint, bukan perintah penerbangan. Endpoint TLS masih menghasilkan deviasi sintetis dari simulasi. Model isometrik kantor merupakan geometri konseptual, bukan pengganti model APS; akses BIM yang sudah ada tetap tersedia.

Semua keputusan draft tersimpan di SQLite dan dapat diunduh sebagai JSON. Ekspor tidak mencakup foto atau point cloud mentah. Tidak ada API model bahasa/detektor, perangkat drone, atau scanner fisik yang dipanggil.

## Berkas yang berubah

- app.py: registrasi blueprint dan inisialisasi tabel tambahan.
- routes/inspeksi.py: fungsi penyimpanan lama menjadi helper save_inspection agar form dan modul agen memakai aturan serta transaksi yang sama.
- templates/base.html: tambahan navigasi Agent Office Lab.
- routes/agent_office.py: draft, keputusan, revisi dan status.
- templates/agent_office.html dan static/agent-office*: antarmuka dan visualisasi.

Data simulasi yang disetujui akan ikut memengaruhi dashboard dan laporan database salinan. Gunakan salinan ini sebagai laboratorium. Pemindahan modul ke aplikasi asli perlu diputuskan terpisah, termasuk pemisahan data simulasi dari data operasional.

## Batas penerapan Human-in-the-Loop

Gerbang persetujuan baru berlaku untuk draft Agent Office. Form inspeksi lama tetap mengikuti alur semula dan tidak diwajibkan lewat gerbang ini. Persetujuan memakai peran inspector/admin aplikasi, bukan identitas atau penandatanganan profesional terverifikasi.

## Pembaruan 0.2

Agent Office sekarang memiliki karakter agen/pemeriksa bergerak, interaksi tugas, jeda dan zoom. AI Decision Support memiliki workbench foto/anotasi, kandidat pekerjaan WBS, estimasi biaya, jadwal dan verifikasi rencana. Lihat IBME-PROTOTIPE-PENELITIAN.md untuk pemetaan penelitian, langkah penggunaan dan batas implementasi.

## Pembaruan 0.3 — Simulasi 12 Bulan

Pilih **AI & Laporan → Simulasi 12 Bulan** untuk menjalankan tahun virtual. Mulai dari satu elemen Gelagar Utama, tetapkan baseline dan asumsi paket, lalu putuskan usulan pekerjaan sebelum waktu dilanjutkan. Run, keputusan, anggaran dan kalender tersimpan terpisah dari inspeksi serta realisasi aplikasi lama. Lihat **SIMULASI-12-BULAN-PETUNJUK.md** untuk parameter, alur dan definisi hasil.

## Pembaruan 0.4 — Alur & Demonstrasi

Menu **Alur & Demonstrasi** memuat flowchart interaktif kedua jalur serta demonstrasi otomatis 26 tahap. Tersedia cakupan per jalur, tempo, jeda/lanjut, langkah manual, ulang dan ekspor materi. Demo tidak menulis data operasional; keputusan pemeriksa ditampilkan sebagai skrip skenario. Panduan presentasi tersedia pada **ALUR-DEMONSTRASI-PETUNJUK.md**.
