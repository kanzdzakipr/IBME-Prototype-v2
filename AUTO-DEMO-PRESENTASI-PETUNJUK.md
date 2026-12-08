# Auto Demo Presentasi IBME 0.6

## Cara mulai

1. Jalankan `start-agent-lab.bat` bila server belum menyala.
2. Buka http://127.0.0.1:4532/agent-office dan login.
3. Klik **▶ Auto Demo** di kanan atas halaman. Jika belum muncul, refresh halaman.
4. Tur dimulai otomatis dari Agent Office, membuka modul aplikasi secara berurutan dan menyorot area yang dijelaskan.
5. Popup memuat penjelasan fungsi dan **Catatan Presenter** yang dapat Anda ucapkan atau kembangkan saat presentasi.

## Kontrol presentasi

- **Jeda / Lanjut otomatis**: hentikan perpindahan saat menjelaskan atau menjawab pertanyaan.
- **Sebelumnya / Berikutnya**: pindah satu tahap secara manual; otomatis dijeda.
- **Lompat ke tahap**: pilih modul yang ingin dijelaskan; otomatis dijeda.
- **Tempo**: cepat 2,5 detik, ringkas 6 detik, normal 10 detik, atau penjelasan 15 detik per tahap. Pergantian halaman menambah waktu pemuatan.
- **Ulang**: mulai kembali dari tahap pertama secara otomatis.
- **× / Esc**: keluar dari tur dan gunakan halaman seperti biasa.
- Keyboard: panah kiri/kanan untuk tahap, Spasi untuk jeda/lanjut, Tab untuk berpindah kontrol popup.

Tur lengkap sekitar 5–7 menit pada tempo normal termasuk pemuatan halaman. Pilih 15 detik dan jeda bila memerlukan penjelasan lebih panjang. Pilihan cepat terutama untuk pengecekan sebelum presentasi. Tur berhenti pada tahap selesai; tidak mengulang tanpa perintah.

## Urutan dan catatan presenter

### 1. Selamat datang di IBME

Tur ini membuka modul aplikasi secara berurutan dan menyorot bagian yang sedang dijelaskan. Gunakan Jeda saat menjawab pertanyaan; Keluar demo mengembalikan kontrol halaman.

**Narasi:** Hari ini saya menunjukkan alur dari bukti inspeksi hingga keputusan, rencana pemeliharaan dan pembuktian inovasi.

### 2. Ringkasan kondisi aset

Dashboard merangkum kondisi, inspeksi dan risiko yang tersimpan. Angka pada halaman mengikuti database kerja, sedangkan contoh di popup demo diberi label skenario.

**Narasi:** Mulai dari gambaran umum: elemen mana yang membutuhkan perhatian dan bukti apa yang sudah tersedia.

### 3. Pustaka dokumen dan WBS

Dokumen, kebijakan, SOP dan struktur WBS menjadi dasar penelusuran pekerjaan. Kesesuaian kode SOP dengan elemen aset perlu dikonfirmasi.

**Narasi:** WBS mengikat bukti, penilaian, metode dan paket pekerjaan pada aset yang sama.

### 4. BIM dan model jembatan

Viewer menghubungkan konteks geometri dengan identitas elemen. Tampilan 3D konseptual tersedia; model Autodesk mengikuti konfigurasi dan akses model yang tersedia.

**Narasi:** Temuan dapat dijelaskan dalam konteks lokasi elemen jembatan, bukan hanya sebagai foto terpisah.

### 5. Identitas elemen

Panel WBS membantu menelusuri komponen jembatan. GUID dari model lapangan harus dipadankan dengan WBS saat bukti dimasukkan.

**Narasi:** Identitas elemen yang konsisten memungkinkan temuan dan tindak lanjut ditelusuri sepanjang siklus pemeliharaan.

### 6. Perencanaan akuisisi UAV

Modul drone menampilkan perencanaan rute akuisisi. Tur ini tidak menerbangkan UAV atau menjalankan misi perangkat.

**Narasi:** Akuisisi citra diarahkan ke kebutuhan pemeriksaan elemen. Eksekusi fisik memerlukan perangkat dan persetujuan operasi.

### 7. Konteks geometri dan scanner

Visualisasi scanner mewakili konteks pengukuran geometri. Point cloud ilustratif tidak boleh disampaikan sebagai hasil pemindaian lapangan.

**Narasi:** Citra dan geometri saling melengkapi untuk memahami lokasi dan cakupan indikasi kerusakan.

### 8. Catatan inspeksi

Daftar inspeksi menyimpan riwayat pada aplikasi. Penilaian detail berpedoman yang baru berada pada modul Bukti & Penilaian; skor legacy tetap terpisah.

**Narasi:** Riwayat pemeriksaan menjadi dasar perubahan kondisi dan tindak lanjut, dengan metode penilaian yang harus disebutkan secara jelas.

### 9. Agen berkoordinasi

Karakter merepresentasikan pembagian tugas: koordinasi, BIM/WBS, akuisisi, penilaian serta metode-biaya-jadwal. Animasi membantu menjelaskan alur kerja.

**Narasi:** Kantor agen membuat koordinasi proses lebih mudah dipahami oleh operator dan pemeriksa.

### 10. Draft temuan

Input jenis kerusakan, bukti dan parameter membentuk draft yang masih harus ditinjau manusia. Pada tur, formulir hanya diperlihatkan; tidak dikirim otomatis.

**Narasi:** Usulan sistem belum menjadi keputusan terverifikasi sebelum pemeriksa menilai kecukupan buktinya.

### 11. Human in the loop

Pemeriksa dapat menyetujui atau meminta bukti tambahan dengan alasan. Revisi menjaga hubungan dengan temuan sebelumnya.

**Narasi:** Di sini manusia dapat menghentikan alur, meminta klarifikasi, dan mempertanggungjawabkan keputusan.

### 12. Bukti visual dan anotasi

Workbench menerima foto dan anotasi area temuan. Analisis luminans yang tersedia belum merupakan model deteksi kerusakan terlatih.

**Narasi:** Foto merupakan bukti yang perlu ditinjau; hasil analisis visual tidak otomatis menentukan keselamatan struktur.

### 13. Estimasi biaya dan durasi

Volume, harga, produktivitas, mobilisasi dan cadangan membentuk estimasi. Parameter contoh di popup bukan tarif resmi atau biaya realisasi.

**Narasi:** Keputusan dihubungkan dengan kebutuhan sumber daya dan biaya yang sumbernya dapat ditelusuri.

### 14. Pedoman dan lingkup penilaian

Pedoman BUJT Jalan Tol untuk jembatan dan lereng tersedia sebagai referensi. Metode lereng terpisah; penilaian elemen baru tidak mengubah skor inspeksi legacy.

**Narasi:** Setiap aturan keputusan harus jelas sumber, versi dan lingkup penerapannya.

### 15. Penilaian detail elemen

Bukti ditautkan ke WBS, lokasi, tanggal, asal pengamatan dan faktor S/R/K/F/P. Hasil masih menunggu review; agregasi kondisi seluruh jembatan tidak dilakukan otomatis.

**Narasi:** Kita dapat menelusuri alasan setiap faktor, kemudian reviewer memutuskan apakah bukti sudah cukup.

### 16. Metode, biaya dan kesiapan

Paket menyimpan dasar metode, harga, dependensi aktivitas, sumber daya dan kriteria QA. Kesiapan akses, keselamatan serta metode ditinjau sebelum persetujuan.

**Narasi:** Rekomendasi berkembang menjadi paket kegiatan yang bisa diperiksa kelayakannya, bukan sekadar daftar tindakan.

### 17. Tutup siklus dengan inspeksi ulang

Hasil pekerjaan mencatat realisasi, QA dan assessment ulang pada elemen yang sama. QA gagal dan pembelajaran tetap dicatat.

**Narasi:** Kondisi tidak otomatis dianggap membaik setelah pekerjaan dibayar; bukti hasil dan pemeriksaan ulang harus tersedia.

### 18. Prioritas dan risiko

Risk Register menampilkan prioritas dari data aplikasi. Daftar operasional yang kosong tidak diisi dengan hasil demo.

**Narasi:** Tim dapat menelusuri risiko dan menentukan tindak lanjut, sambil mempertahankan hubungan dengan sumber inspeksinya.

### 19. Tetapkan tahun virtual

Atur baseline kondisi, strategi, peluang deteriorasi, biaya, anggaran, jumlah tim, jeda review dan seed. Tur tidak membuat run kerja baru.

**Narasi:** Simulasi menguji konsekuensi keputusan selama satu tahun; parameter dan asumsi dibekukan agar hasil dapat ditelusuri.

### 20. Demo dinamis satu tahun

Pada halaman ini kita tampilkan cuplikan skenario baca saja: alokasi, pengamatan dan forecast. Popup berikut menggunakan hasil mesin demo, bukan data penelitian.

**Narasi:** Persetujuan mengalokasikan anggaran terlebih dahulu; efek tindakan baru dicatat setelah pekerjaan dan QA virtual.

### 21. Forecast dan alternatif strategi

Contoh akhir tahun membandingkan tiga strategi menggunakan kejadian eksternal yang dipasangkan. Hasilnya bersyarat asumsi dan memakai pemeriksa virtual.

**Narasi:** Kita membandingkan biaya, kondisi akhir serta kebutuhan tindak lanjut dari alternatif keputusan.

### 22. Bekukan protokol before–after

Tetapkan kasus, bukti, harga dan alat baseline yang sama. Workflow pembanding dapat berupa aplikasi lama Anda, bukan harus proses kertas.

**Narasi:** Nilai tambah inovasi diuji terhadap cara kerja yang memang digunakan saat ini.

### 23. Tugas peserta dan urutan seimbang

Setiap peserta mengerjakan kasus pada mode baseline dan IBME. Waktu serta keputusan dicatat. Sesi latihan atau demonstrasi dikecualikan dari ringkasan penelitian.

**Narasi:** Kecepatan perlu dinilai bersama kualitas keputusan; efek latihan dan urutan juga perlu diperhatikan.

### 24. Acuan ahli dan penilaian keluaran

Acuan ditetapkan sebelum sesi dimulai. Penilai melihat keluaran tanpa label mode; kompetensi dan independensi profesional perlu diverifikasi peneliti.

**Narasi:** Kita memeriksa kesesuaian keputusan, keterlacakan dan kelayakan melalui instrumen yang disepakati.

### 25. Laporan dan keluaran penelitian

Laporan merangkum data aplikasi. Ekspor jejak bukti dan hasil berpasangan tersedia pada modul terkait untuk analisis penelitian. Tur tidak menekan tombol unduh otomatis.

**Narasi:** Keluaran akhir harus dapat diperiksa ulang: bukti, alasan, reviewer, parameter dan hasilnya.

### 26. Presentasi selesai

Seluruh modul utama sudah diperlihatkan. Gunakan Ulang untuk mengulang tur, Sebelumnya untuk meninjau, atau Keluar demo untuk mencoba aplikasi sendiri. Demo rinci 29 tahap juga tersedia pada halaman ini.

**Narasi:** IBME menghubungkan bukti, manusia, keputusan dan pembelajaran; validasi lapangan serta komponen AI tetap membutuhkan pengujian penelitian.

## Contoh dinamis

Popup memperlihatkan alur koreksi manusia, foto sintetis, estimasi Rp18.040.000, baseline virtual, alokasi sebelum biaya realisasi, dan perbandingan tiga strategi. Perhitungan biaya dan hasil virtual diambil dari mesin demo baca saja yang sama dengan demonstrasi rinci 29 tahap. Pada halaman Alur & Demonstrasi, tur memilih cuplikan alokasi dan perbandingan agar scene/output halaman ikut berubah.

Tur ini merupakan penjelajahan fitur dan skenario presentasi. Tur tidak mengisi, menyetujui, atau mengirim formulir operasional; tidak membuat inspeksi, paket, run kerja, atau peserta penelitian. Angka pada dashboard utama tetap mengikuti database kerja dan dapat kosong. Contoh di popup ditandai sebagai skenario/sintetis. Model CV terlatih, koneksi alat fisik dan hasil penelitian tidak dibuat seolah telah tersedia.

Tur mengikuti hak akses akun. Pada akun viewer, tahap inspeksi memperlihatkan ringkasan dashboard karena formulir inspeksi memerlukan pemeriksa/admin. Tur tidak mengubah hak akses.

Posisi, tempo dan status tur disimpan di sessionStorage tab browser agar dapat berlanjut saat berpindah halaman. Browser harus mengizinkan penyimpanan sesi situs. Menutup tab mengakhiri sesi tur. Tur yang lebih dari dua jam tidak dilanjutkan otomatis. Saat beralih ke tab lain, tur dijeda; pindah halaman oleh tur sendiri tetap melanjutkan otomatis.

Tur dimulai dari halaman yang sedang dibuka dan dapat meninggalkan input formulir yang belum disimpan ketika berpindah modul. Mulailah presentasi setelah pekerjaan input selesai. Tutup tur sebelum mengoperasikan formulir; lapisan popup menahan interaksi pointer pada halaman di belakangnya.

## Checklist sebelum sidang/presentasi

- Pastikan server lokal tetap berjalan; alamat lokal tidak dapat dibuka langsung dari komputer penguji.
- Login sebelum mulai, dan pastikan halaman pertama serta gambar/scene sudah dimuat.
- Coba tempo cepat untuk memastikan seluruh modul dapat dibuka. Pilih normal/penjelasan saat presentasi.
- Jeda pada review manusia, keterlacakan pedoman, serta pembuktian baseline–IBME untuk membahas kontribusi penelitian.
- Untuk animasi proses tahunan lebih rinci, keluar dari tur dan gunakan menu Alur & Demonstrasi yang memuat 29 tahap skenario.

## Verifikasi

Pengujian route dan target elemen dilakukan untuk admin, pemeriksa dan viewer. Pemeriksaan juga mencakup ketersediaan contoh demo, perhitungan biaya, dan tidak adanya perubahan tabel operasional oleh request baca. Pengujian browser mencakup popup, jeda/lanjut, perpindahan otomatis lintas modul, cuplikan dinamis, akhir tur dan pengulangan. Data penelitian tidak ditambahkan.
