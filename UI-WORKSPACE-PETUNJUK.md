# Workspace IBME

Pembaruan tampilan 29 Oktober 2026. Alamat lokal: http://127.0.0.1:4532/bim

## Navigasi

- Tab atas mengelompokkan seluruh modul: Berkas, Ringkasan, BIM, Peta & UAV, Scanner TLS, Pemeriksaan, Pemeliharaan, Agen, Simulasi, Penelitian, Laporan, dan Panduan.
- Ribbon di bawah tab berisi alat modul yang sedang dibuka.
- **Cari fitur** atau **Ctrl+K** membuka pencarian modul. Esc menutup pencarian.
- Ikon layar penuh membuka tampilan presentasi. Pada ruang BIM, ikon fokus menyembunyikan ribbon dan panel untuk memperluas model; klik kembali untuk mengembalikan tata letak.

## Ruang BIM

- Panel kiri menampilkan WBS. Klik elemen untuk melihat identitas, kondisi, rekomendasi, dan riwayat pada panel kanan.
- Mode Normal, Wireframe, BIM Kondisi, Heatmap, X-Ray dan TLS Cloud memakai fungsi viewer yang sudah ada.
- **Peta / GPS + BIM** membuka peta koordinat aset berdampingan dengan model. Pada layar kecil, peta dan model disusun vertikal.
- **Foto & bukti**, **Point cloud / TLS**, atau **Kantor Agen** membuka panel kerja di bagian bawah.
- Panel kerja menyediakan tab Bukti, GPS/UAV, Scanner, Agen, Biaya/WBS, Risiko, Simulasi, Penelitian, dan Laporan. Pilihan jembatan diteruskan ke pemilih aset pada modul terkait.
- Slider **Tinggi** mengatur ukuran panel. **Buka penuh** menampilkan modul sebagai halaman utama. Tautan antar-modul dari isi panel juga membuka halaman utama.
- Tombol Elemen, Properti dan Panel kerja mengatur panel yang terlihat. Preferensi panel desktop disimpan pada browser. Pada ponsel, panel Elemen dan Properti dibuka bergantian sebagai panel samping.

## Presentasi

**Auto Demo** tetap membuka panduan presentasi lintas modul, dengan jeda, pilihan tahap, tempo dan catatan presenter. Tur hanya memperlihatkan fungsi dan contoh baca saja; input kerja tetap dilakukan melalui formulir masing-masing modul.

## Identitas visual

Logo IBME menggabungkan bentuk jembatan dan simpul data. Warna utama biru tinta (#142D3B), aksen tembaga (#B9693D), serta permukaan abu terang. Tombol utama menggunakan warna tinta agar teks mudah dibaca. Warna kondisi tetap memakai makna semula.

## Lingkup pembaruan

Pembaruan mengubah susunan tampilan, navigasi, logo dan ukuran area viewer. Modul, aturan akses, formulir, perhitungan, data dan jejak audit tetap memakai aplikasi yang ada. Tampilan menyerupai ruang kerja perangkat BIM; fungsi Autodesk APS mengikuti konfigurasi model/token yang sudah tersedia. Peta memakai koordinat aset tersimpan dan rencana UAV. NK legacy pada viewer tetap dibedakan dari penilaian detail dalam Bukti & Penilaian.

Cadangan file tampilan sebelumnya tersedia dalam folder `backups/ui-workspace-*`. Manifest di folder tersebut mencatat file lama dan baru agar pengembalian tampilan dapat dilakukan tanpa mengganti database.
