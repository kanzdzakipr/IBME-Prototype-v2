# IBME Agent Lab 0.3 — Simulasi pemeliharaan 12 bulan

Jalankan start-agent-lab.bat dan buka http://127.0.0.1:4532/year-simulation. Pratinjau Codex memakai http://127.0.0.1:4531/year-simulation dengan database pengujian terpisah. Login pemeriksa/periksa123 atau admin/admin123; viewer/viewer123 dapat membaca.

## Mencoba

1. Pilih jembatan dan aktifkan WBS yang ingin diuji. Default pilot adalah Gelagar Utama. NK awal skenario 2, biaya paket Rp20 juta dan durasi 6 hari adalah contoh yang dapat diganti.
2. Tetapkan tanggal, strategi, peluang deteriorasi, anggaran, jumlah tim, jeda review, peluang keberhasilan tindakan dan seed. Isi dasar baseline serta sumber/asumsi biaya. Durasi adalah total hari kalender paket termasuk QA.
3. Buat simulasi. Strategi kondisi & review dapat mengusulkan paket sejak baseline bila NK diketahui ≥2. Putuskan setiap usulan dengan alasan dan target kondisi; NK 4/5 memerlukan konfirmasi evaluasi teknis khusus dalam skenario.
4. Persetujuan mengalokasikan anggaran dan tim. Gunakan Maju 1 bulan atau Jalankan. Waktu otomatis berhenti saat ada keputusan manusia yang tertunda. Paket yang kekurangan anggaran menjadi Deferred tanpa mengalokasikan dana; waktu dapat dilanjutkan.
5. Saat pekerjaan selesai, biaya terealisasi dan QA virtual mencatat target tercapai atau belum. Keberhasilan bukan konsekuensi otomatis dari persetujuan.
6. Tinjau forecast, grafik pengamatan, kalender tim dan jejak keputusan. Jalankan hingga bulan 12, lalu ekspor JSON. Buka bagian skenario untuk melanjutkan run tersimpan; Segarkan juga mengambil keadaan terbaru.
7. Hitung perbandingan tiga strategi. Perbandingan dimulai ulang dari baseline dengan pemeriksa virtual, sehingga hasilnya berbeda dari keputusan manusia pada run interaktif.

## Parameter awal untuk eksperimen

| Parameter | Default | Arti |
|---|---|---|
| Horizon | 12 bulan | Waktu virtual, bukan penjadwalan komputer selama setahun |
| Peluang deteriorasi tahunan | 15% | Asumsi; uji sensitivitas 5/15/30% |
| Peluang target tindakan tercapai | 80% | Asumsi; perlu kalibrasi sebelum dipakai sebagai estimasi empiris |
| Anggaran | Rp50 juta | Input; dibandingkan dengan total paket yang dialokasikan |
| Tim | 1 | Satu tim hanya menangani satu paket pada satu waktu |
| Review | 3 hari | Jeda kalender skenario setelah keputusan |
| Akuisisi | Baseline, 3/6/9/12 dan QA | Pengamatan virtual; belum sambungan sensor langsung |
| Seed | 2026 | Parameter + keputusan + seed yang sama menghasilkan perjalanan yang sama |

Probabilitas bulanan dihitung sebagai 1 − (1 − p tahunan)^(1/12). Pada setiap langkah bulanan, satu elemen dapat memburuk maksimum satu kelas; NK dibatasi 0–5. Probabilitas konstan dan tidak dipelajari dari dataset. Nilai 100% disediakan sebagai stress test, bukan laju kondisi lapangan.

## Definisi hasil dan aturan waktu

- NK awal 0–5 adalah input eksperimen tersendiri. Skor legacy rata-rata S/P/I dan penyimpanan inspeksi tidak diubah; tidak ada konversi otomatis yang mengklaim ekuivalensi dengan pedoman PU.
- Lingkungan menyimpan kondisi internal yang belum diketahui agen. Antarmuka dan forecast menggunakan pengamatan terakhir. Kondisi internal baru terungkap pada akuisisi terjadwal atau QA.
- Forecast menjalankan 200 lintasan dari pengamatan terakhir ke akhir tahun. Hanya tindakan berstatus Scheduled yang dimasukkan. P10/median/P90 adalah kuantil kelas ordinal; peluang ≥4 dan distribusi kelas bersyarat asumsi.
- Monitoring hanya mengamati. Program tetap mengusulkan paket pada bulan 6. Kondisi & review mengusulkan pada baseline serta bulan 3/6/9 bila kondisi teramati ≥2. Forecast ditampilkan sebagai dukungan keputusan; aturan usulan saat ini memakai kondisi teramati.
- Biaya dialokasikan = Scheduled + Completed. Biaya selesai = Completed, termasuk tindakan yang gagal mencapai target. Sisa anggaran = anggaran − biaya dialokasikan. Harga adalah total paket input; simulator belum menghitung ulang volume dari BIM atau harga satuan SOP.
- Jadwal memakai tanggal harian dan antrean tim, dengan jeda review. Mesin kondisi bekerja bulanan: deteriorasi periode dijalankan dahulu, kemudian efek paket yang telah selesai sebelum batas bulan dan QA dicatat. Ini pendekatan bulanan; kejadian cuaca harian dan urutan intra-bulan belum dimodelkan.
- Perbandingan menggunakan 100 lintasan tiap strategi, baseline serta kejadian eksternal yang dipasangkan, dan pemeriksa virtual yang menyetujui usulan layak anggaran. NK terburuk adalah maksimum kelas elemen pada akhir tahun. WBS tindak lanjut menghitung elemen unik dengan NK akhir ≥2 atau paket belum selesai; bukan jumlah usulan berulang.
- Run, alasan, reviewer dan revisi tersimpan di tabel year_simulations. Konflik revisi dari beberapa tab ditolak; Segarkan sebelum mengulang keputusan. Ekspor memuat keadaan publik, forecast, audit dan hasil perbandingan bila sudah dihitung. Keadaan lingkungan tersembunyi tidak diekspor sebelum observasi.

## Hubungan dengan materi penelitian

Dataset archive (4) menyediakan citra dan label cracks dengan format kotak/poligon; belum dilatih atau dihubungkan ke penilaian NK pada versi ini. archive (3) menyediakan data proyek, termasuk 210 baris Bridge, tetapi belum menunjukkan histori longitudinal berulang per WBS yang diperlukan untuk mengestimasi deteriorasi. Nilai aktual biaya/durasi tidak dipakai sebagai prediktor yang seolah telah diketahui sebelum pelaksanaan.

SOP Gelagar Utama pengguna memuat pemeriksaan, rencana kerja, work permit dan pengadaan. Pemetaan kode SOP 1.2.1.1 ke elemen aplikasi WBS-2-1-1 perlu konfirmasi lingkup. Biaya, durasi dan target paket dapat diisi dari lingkup yang dipilih; pustaka metode rinci dan dependensi aktivitas SOP belum diimpor otomatis. Persiapan bersama tidak semestinya dihitung ulang untuk setiap elemen.

Rujukan yang ditautkan dalam aplikasi: [Prosedur pemeliharaan jembatan](https://binamarga.pu.go.id/index.php/nspk/detail/sopupmdjbm-13-tentang-prosedur-pemeliharaan-jembatan), [Pedoman pemeriksaan 01/P/BM/2022](https://binamarga.pu.go.id/index.php/nspk/detail/no-01pbm2022-pedoman-pemeriksaan-jembatan), dan [Perencanaan/pemrograman 05/P/BM/2025](https://binamarga.pu.go.id/uploads/files/2087/05PBM2025-Pedoman-Perencanaan-dan-Pemrograman-Penanganan-Jembatan.pdf). Nilai probabilitas simulator bukan angka yang diklaim berasal dari pedoman tersebut.

## Verifikasi versi ini

Pengujian menggunakan database temporer: human/technical gate, alasan keputusan, CSRF/peran, batas kondisi, forecast dari pengamatan, penyelesaian dan biaya, anggaran, antrean satu/dua tim, kalender, perbandingan strategi, persistensi, revisi bersamaan dan isolasi dari tabel inspeksi/risiko/pemeliharaan lama. Tampilan browser diuji untuk persetujuan, langkah waktu, jeda review dan perbandingan. Sumber aplikasi di drive D tetap tidak berubah; ZIP memakai snapshot awal tanpa run pengujian.
