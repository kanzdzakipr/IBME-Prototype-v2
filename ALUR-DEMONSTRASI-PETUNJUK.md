> Revisi 0.5: demo sekarang 29 tahap. Tiga tahap baru menjelaskan penilaian berpedoman, inspeksi ulang, dan pembuktian manual–IBME. Lihat PEMBUKTIAN-INOVASI-PETUNJUK.md untuk alur terbaru; penjelasan 26 tahap di bawah merupakan versi 0.4.

# Alur & Demonstrasi — IBME Agent Lab 0.4

Jalankan start-agent-lab.bat, login, lalu pilih **AI & Laporan → Alur & Demonstrasi**. Alamat launcher: http://127.0.0.1:4532/prototype-guide. Pratinjau Codex: http://127.0.0.1:4531/prototype-guide.

## Presentasi otomatis

1. Pilih cakupan **Kedua jalur · lengkap** untuk cerita menyeluruh, atau satu jalur bila waktu terbatas.
2. Pilih tempo 6 detik/tahap untuk presentasi ringkas (26 tahap, sekitar 2 menit 36 detik), 10 detik untuk penjelasan, atau 2,5 detik untuk tinjauan cepat.
3. Klik **Mulai / lanjutkan demo**. Tampilan bergeser ke area presentasi: kantor agen, narasi, bukti, parameter, keputusan dan output berubah mengikuti tahap.
4. Gunakan **Jeda presentasi**, **Lanjut satu tahap**, **Sebelumnya**, atau klik kartu urutan untuk menjelaskan bagian tertentu. **Ulang dari awal** memulihkan tahap pertama.
5. Demo otomatis dijeda ketika tab tidak aktif atau berpindah ke tab Flowchart. Ini mencegah presentasi terlewat saat menjelaskan modul lain. Klik lanjutkan saat kembali.
6. **Ekspor materi demo** mengunduh JSON berisi narasi, skenario, perhitungan dan cuplikan keadaan. **Buka modul kerja terkait** membuka modul asli pada tab lain agar input serta keputusan dapat dicoba sendiri.

## Urutan cerita

| Bagian | Yang diperlihatkan | Pesan untuk audiens |
|---|---|---|
| Aset dan bukti | Jembatan, Gelagar Utama, WBS-2-1-1, ilustrasi UAV/TLS, gambar sintetis dan ROI | Bukti perlu terikat pada identitas elemen |
| Penilaian | S/P/I 3/3/3, NK legacy 2, risiko 27 | Penilaian memakai fungsi BrIMMS yang sama |
| Review inspeksi | Minta bukti tambahan → revisi → persetujuan skenario | Manusia dapat mengoreksi temuan |
| Decision support | Kandidat tindakan, volume 12 m, harga Rp1,2 juta/m, mobilisasi Rp2 juta, cadangan 10% | Total Rp18,04 juta; jadwal 1 hari verifikasi + 4 pekerjaan + 1 QA |
| Review rencana | Pemeriksa meninjau lingkup, metode, biaya dan jadwal | Rencana disetujui belum berarti pekerjaan terealisasi |
| Baseline virtual | NK skenario 2, budget Rp40 juta, satu tim, paket Rp20 juta/6 hari, seed 2026 | Baseline ditetapkan tersendiri, bukan konversi otomatis NK legacy |
| Forecast dan review | 200 lintasan, antrean PendingReview, keputusan pemeriksa demo | Pengamatan dan tindakan yang disetujui menentukan forecast |
| Tahun virtual | Alokasi, penyelesaian, QA, deteriorasi dan pengamatan triwulanan sampai bulan 12 | Alokasi belum mengubah kondisi; biaya selesai dan hasil QA dicatat saat paket selesai |
| Perbandingan | Monitoring, program bulan 6, kondisi & review; 100 run per strategi | Bandingkan biaya, kondisi akhir dan WBS tindak lanjut pada asumsi yang sama |

Keberhasilan tindakan demo diset 100% supaya perubahan akibat tindakan terlihat konsisten. Peluang deteriorasi tahunan 30% adalah parameter demonstrasi, bukan hasil kalibrasi. Paket Rp20 juta di simulator adalah asumsi terpisah dari contoh workbench Rp18,04 juta; transfer otomatis rencana ke baseline belum tersedia.

## Flowchart interaktif

Pilih **Flowchart & alur** untuk melihat kedua jalur berdampingan. Diagram memperlihatkan cabang revisi, review, penundaan anggaran serta loop bulanan. Klik tahap untuk membaca masukan, proses, keluaran dan membuka modul terkait. Bagian bawah menjelaskan siklus virtual–nyata yang dituju serta peran agen/pemeriksa.

Jalur operasional merespons input pengguna; koneksi sensor real time otomatis belum tersedia. Jalur virtual menggunakan kelas NK skenario 0–5 yang ditetapkan pengguna, terpisah dari NK legacy 0–4. Demo menyajikan pembagian proses yang diprogram; karakter belum masing-masing berupa agen AI otonom.

## Isolasi dan verifikasi

Demo menggunakan endpoint baca saja. Perhitungan NK/risiko, estimasi biaya/jadwal dan mesin tahunan memakai fungsi yang sama dengan modul kerja. Tahap persetujuan dan penyimpanan operasional adalah cuplikan cerita yang diberi label skenario; demo tidak menulis inspeksi, risiko, rencana atau run tahunan. Akun viewer juga dapat memutar demo tanpa memperoleh kewenangan keputusan pada modul kerja.

Pengujian memeriksa autentikasi, semua peran, tidak adanya perubahan database, koreksi manusia, alokasi sebelum realisasi, cuplikan 0–12 bulan, kondisi lingkungan tersembunyi, dan perbandingan strategi. Pengujian modul inspeksi, workbench biaya dan simulator tahunan tetap lolos setelah penambahan ini.
