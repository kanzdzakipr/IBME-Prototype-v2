# IBME Agent Lab 0.4 — dasar prototipe disertasi

Pengembangan ini berada dalam salinan workspace Codex. Folder aplikasi asli dan folder Copy pada drive D tidak diubah. Jalankan start-agent-lab.bat, lalu buka http://127.0.0.1:4532/agent-office. Pratinjau sesi Codex menggunakan port 4531 dan database work terpisah.

## Tambahan 0.3

Halaman **Simulasi 12 Bulan** menambahkan tahun virtual persisten, kondisi skenario per WBS, pengamatan triwulanan dan QA, forecast 200 lintasan, tiga strategi, review manusia, alokasi biaya, antrean tim, serta perbandingan 100 run per strategi. Panduan lengkap dan asumsi metodologinya ada di SIMULASI-12-BULAN-PETUNJUK.md.

## Tambahan 0.4

**Alur & Demonstrasi** menampilkan flowchart inspeksi/decision support dan simulasi tahunan, peran agen, serta hubungan virtual–nyata. Mode presentasi 26 tahap memakai perhitungan modul kerja tanpa menyimpan data operasional; keputusan manusia digambarkan melalui pemeriksa skenario. Lihat ALUR-DEMONSTRASI-PETUNJUK.md untuk menjalankan presentasi dan mencoba modul terkait.

## Yang sudah berfungsi

- Agent Office: karakter agen berjalan di area kantor, karakter pemeriksa mewakili pengguna login, status pekerjaan, percakapan tugas terprogram, klik label karakter, jeda animasi, zoom dan pintasan verifikasi. Animasi merupakan representasi alur, belum eksekusi agen model AI otonom.
- Inspeksi: draft, verifikasi manusia, permintaan bukti tambahan, revisi, pencatatan NK/risiko, pembaruan sumber data BIM/dashboard/laporan melalui database aplikasi yang sama.
- AI Decision Support: foto lokal, satu kotak anotasi per foto, analisis piksel gelap dengan ambang luminans, hash SHA-256, ekspor anotasi JSON, identitas WBS, kondisi dari inspeksi terakhir, kandidat paket pekerjaan, biaya dan jadwal kalender, verifikasi manusia serta audit keputusan.
- Perencanaan biaya: (volume × harga satuan + mobilisasi) × (1 + cadangan/100). Harga dan produktivitas merupakan input pemeriksa. Sumber atau asumsi harga wajib dicatat. Pekerjaan = pembulatan ke atas volume/produktivitas; ditambah 1 hari verifikasi dan 1 hari QA. Tanggal adalah tanggal rencana pilihan pengguna, bukan waktu optimal hasil prediksi.
- Rencana hanya dapat dibuat untuk WBS dengan inspeksi tersimpan. Jika inspeksi terbaru berubah, persetujuan rencana lama ditolak. Rencana disimpan terpisah dari realisasi pemeliharaan agar tidak mengklaim pekerjaan telah dilaksanakan.

## Mencoba alur

1. Login sebagai pemeriksa (pemeriksa / periksa123) atau admin (admin / admin123).
2. Agent Office → pilih jembatan dan WBS → masukkan temuan/parameter simulasi → proses draft.
3. Temui pemeriksa → isi alasan → setujui atau minta bukti tambahan. Semua draft Agent Lab tetap ditandai simulasi.
4. Foto → biaya → jadwal → pilih WBS yang sudah memiliki inspeksi. Rencana memakai inspeksi terakhir tersimpan; draft yang masih menunggu tidak menjadi dasar rencana.
5. Opsional: pilih foto PNG/JPG/WebP maksimum 12 MB, tarik kotak area, klik Analisis area. Contoh gambar di docs/CONTOH-SINTETIS-BUKAN-FOTO-LAPANGAN.png dibuat sebagai fixture pengujian; bukan data lapangan.
6. Masukkan volume, harga, produktivitas, biaya tetap, cadangan, tanggal dan sumber harga. Buat rencana untuk verifikasi.
7. Pemeriksa memeriksa kandidat tindakan, asumsi biaya/jadwal, lalu menyetujui atau menolak dengan alasan. Untuk revisi rencana yang ditolak, buat rencana baru; keterkaitan revisi otomatis belum tersedia.
8. Unduh anotasi atau rencana/audit JSON untuk rekaman simulasi.

Foto diproses dalam browser dan tidak dikirim ke server. Rencana hanya menyimpan hash, kotak relatif, dimensi dan parameter analisis. Foto harus dipelihara terpisah bila diperlukan untuk dataset penelitian; anotasi JSON belum menjadi ground truth yang disahkan pakar. Pratinjau gambar dinormalisasi menjadi 800×500, sehingga bukan pengukuran geometris. Ganti WBS memerlukan anotasi ulang untuk mencegah pemetaan bukti yang salah.

## Hubungan dengan penelitian

Pemetaan mengacu pada Laporan UHR 1 Naufal Budi Laksono – Proofread, bagian strategi/tahap penelitian yang dibaca dari dokumen pengguna. Dokumen belum memuat model terlatih maupun pustaka harga/metode tervalidasi yang dapat langsung dijalankan.

| Tahap/tema penelitian | Implementasi prototipe | Yang masih diperlukan |
|---|---|---|
| Tahap 12: WBS coding/mapping pekerjaan, biaya, waktu, data | WBS aktual aplikasi mengikat inspeksi, foto/anotasi, paket dan jadwal | Hierarki paket pekerjaan lengkap, hubungan elemen BIM dan SOP |
| Tahap 26: AI dataset development | Anotasi area, hash foto, metadata dan ekspor | Foto lapangan, label pakar, kualitas citra, pembagian train/validation/test berdasarkan jembatan/sesi agar tidak bocor |
| Tahap 27: AI condition assessment | Analisis luminans eksperimental; NK dihitung dari S/P/I menurut aturan aplikasi | Model deteksi/segmentasi kerusakan terlatih, precision/recall/F1, uji pada jembatan berbeda; ukuran fisik memerlukan kalibrasi |
| Tahap 28: prediction/prioritization | Prioritas legacy mengikuti NK BrIMMS; simulator tahunan memiliki model deteriorasi skenario dan proyeksi ordinal 200 lintasan | Kalibrasi dengan histori longitudinal, evaluasi probabilitas dan ranking; belum ada prediksi umur sisa |
| Tahap 29: maintenance recommendation | Kandidat paket menurut jenis kerusakan aplikasi; rencana biaya/waktu dan pemeriksa | SOP dan kasus perbaikan yang disahkan pakar, aturan applicability, expert agreement |
| Human in the loop | Identitas sesi, alasan wajib, persetujuan/penolakan draft dan rencana, audit | Pemisahan pembuat/pemeriksa, kompetensi reviewer, validasi otoritas dan evaluasi waktu/ketepatan keputusan |
| Physical AI / hubungan virtual–nyata | Visualisasi jembatan, rencana waypoint, TLS sintetis | Sensor/perangkat nyata, pose dan transformasi koordinat, registrasi scan, kendali aman, izin misi, telemetri, inspeksi ulang |

NK yang saat ini dihitung dari rata-rata S/P/I adalah aturan aplikasi yang diwariskan. Aturan itu belum dibuktikan sebagai metode penilaian kondisi standar dalam pengembangan ini dan harus divalidasi terhadap metodologi penelitian sebelum penggunaan ilmiah/lapangan.

## Prioritas pengembangan yang disarankan

1. **Data dan bukti yang terlacak:** foto asli, tanggal, pemeriksa, WBS/BIM GUID, posisi/pose UAV, scanner, versi model dan label pakar. Mulai satu jenis kerusakan pada satu keluarga elemen untuk validasi yang terukur.
2. **Pustaka pengetahuan perbaikan:** metode, kondisi penerapan, material, alat, volume, SOP, kontrol mutu dan keselamatan, kasus berhasil/gagal. Tautkan setiap usulan pada sumber yang dapat diperiksa.
3. **Harga dan sumber daya:** referensi harga yang dipilih pengguna sesuai lokasi/tahun, analisis satuan pekerjaan, tim/alat, akses, lalu lintas, kalender dan anggaran. Bandingkan rencana dengan realisasi.
4. **Prediksi dan optimasi:** histori kondisi per WBS, skenario menunda/merawat, batas anggaran, dependensi paket dan konflik sumber daya. Jadwal workbench biaya masih per paket independen. Simulator tahunan mengantrekan paket pada tim sehingga paket dalam satu tim tidak tumpang tindih; dependensi aktivitas SOP belum dimodelkan lengkap.
5. **Umpan balik lapangan:** hasil inspeksi sebelum/sesudah, QC dan bukti realisasi → pembaruan BIM dan knowledge base. Pengujian fisik harus mengukur kecocokan kondisi virtual dan nyata, bukan hanya perubahan warna model.
6. **Evaluasi disertasi:** bandingkan proses manual, DSS aturan dan sistem agen yang kelak dibangun pada kasus yang sama. Ukur kualitas temuan, kesepakatan pakar, kelengkapan rekomendasi, kesalahan biaya/waktu, waktu pengambilan keputusan dan jejak koreksi manusia. Rancangan ini adalah usulan evaluasi, belum hasil eksperimen.

## Batas fitur saat ini

Tidak ada model LLM/CV terlatih, layanan AI berbayar, integrasi kendali drone, registrasi TLS nyata, penghitungan volume otomatis BIM, optimasi jadwal, harga resmi atau model deteriorasi terkalibrasi. Simulator memakai probabilitas deteriorasi eksperimen yang dapat diedit. Pemetaan kandidat tindakan dibuat untuk prototipe dan memerlukan validasi; bukan resep perbaikan yang telah disahkan. Persetujuan memakai identitas sesi aplikasi dan tidak mensyaratkan pembuat/reviewer berbeda. Gate baru hanya berlaku di modul Agent Lab/perencanaan baru; form lama mengikuti alur aplikasi sebelumnya.

## Verifikasi

Pengujian Flask menggunakan database temporer terpisah: isolasi draft, rumus NK/risiko, CSRF, batas role, alasan keputusan, persetujuan atomik, duplikasi, revisi draft, kompatibilitas form lama, integrasi BIM/dashboard/laporan/UAV/TLS, asal inspeksi/WBS, validasi biaya, perhitungan kalender, perubahan inspeksi, metadata foto dan audit rencana. Pemeriksaan JavaScript dan tampilan browser juga dilakukan, termasuk anotasi gambar sintetis dan analisis piksel.

Paket ZIP memakai snapshot awal database salinan tanpa catatan pengujian Agent Lab, rencana, atau run tahunan. Akun viewer: viewer / viewer123. Konfigurasi APS dan perangkat masih harus disiapkan sendiri; .env asli tidak disertakan.
