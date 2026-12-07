# IBME 0.5 — Pembuktian inovasi dan penggunaan prototype

Revisi ini menambah instrumen penelitian dan jejak bukti; hasil penelitian tetap harus dikumpulkan. Folder aplikasi dan ZIP adalah salinan kerja. Software asli dan folder `bridge-maintenance-deploy - Copy` tidak diubah.

## Mulai menggunakan

Jalankan `start-agent-lab.bat`, kemudian buka alamat yang ditampilkan (port 4532). Preview yang disiapkan selama pengembangan memakai port 4531 dan database pengujian terpisah.

Menu baru: **Bukti & Penilaian** dan **Pembuktian Inovasi**. Akun awal salinan: `admin/admin123`, `pemeriksa/periksa123`, `viewer/viewer123`. Data yang dibuat pada preview tidak disertakan dalam database bersih pada ZIP.

## Alur yang sekarang tersedia

```mermaid
flowchart TD
 A[Bukti foto/UAV/TLS dan identitas aset] --> B[Elemen WBS dan penilaian detail]
 B --> C{Review manusia}
 C -->|Minta bukti| A
 C -->|Setujui| D[Metode, biaya, kegiatan dan kesiapan]
 D --> E{Review paket}
 E -->|Koreksi| D
 E -->|Setujui| F[Pelaksanaan dan pencatatan hasil]
 F --> G[Penilaian ulang pada elemen yang sama]
 G --> H[QA, kondisi, realisasi dan pembelajaran]
 C -->|Baseline disetujui| V[Simulasi virtual 12 bulan]
 V --> P[Alternatif strategi dan forecast bersyarat]
 P --> D
```

1. Pilih jembatan dan WBS. Masukkan asal bukti (lapangan, rekaman, atau sintetis), tanggal, lokasi, referensi bukti, GUID bila tersedia, kuantitas dan alasan setiap faktor.
2. Sistem menghitung NK detail elemen dan menyimpan draft. Review disertai alasan; permintaan bukti direvisi menjadi record baru dengan ID induk. Bukti lapangan memerlukan reviewer dari akun berbeda. Kesetaraan dua akun dengan dua orang serta kompetensinya perlu diverifikasi peneliti.
3. Assessment disetujui menjadi dasar paket. Tulis sumber SOP, kesesuaian WBS, harga, volume, kriteria QA dan kegiatan. Format kegiatan: `ID | nama | hari | pendahulu,pisah,koma | sumber daya`. Mesin menolak siklus dan menghindari dua kegiatan bersamaan pada sumber daya yang sama. Ini kalender layak awal, belum optimasi, tanpa hari libur dan kapasitas parsial.
4. Checklist metode, keselamatan, akses, sumber daya dan QA harus siap sebelum paket disetujui. NK yang memerlukan evaluasi khusus tidak langsung memperoleh paket perbaikan; terlebih dahulu lingkup investigasi.
5. Catat biaya serta tanggal realisasi, hasil QA, bukti hasil dan pembelajaran. Hubungkan assessment ulang disetujui pada elemen yang sama setelah pekerjaan. QA gagal tetap tercatat. Penilaian ulang tidak otomatis membuktikan bahwa intervensi menyebabkan perbaikan.
6. Tautan **Gunakan sebagai baseline virtual** mengambil NK assessment yang disetujui. Server mencocokkan ID, aset, status, NK dan tanggal, lalu membekukan referensi beserta hash pedoman. Pada profil ini review teknis skenario mulai NK3. Harga, durasi, deteriorasi dan efektivitas tindakan tetap asumsi eksperimen virtual; paket investigasi tidak otomatis dianggap pekerjaan yang menurunkan NK.

## Before–after yang disarankan

Pembuktian disertasi lebih kuat bila menggabungkan tiga lapisan berikut. Jangan menyatukan output proyeksi dengan pengukuran lapangan.

| Lapisan | Before | After | Ukuran utama | Status di prototype |
|---|---|---|---|---|
| Proses keputusan | Cara kerja sekarang, manual atau aplikasi lama tanpa dukungan IBME yang sedang diuji | Workflow IBME pada kasus, bukti, pedoman dan harga yang sama | Waktu, ketepatan terhadap acuan ahli, kualitas keputusan, keterlacakan | Instrumen tugas berpasangan tersedia |
| Perencanaan virtual | Monitoring/program tetap | Strategi berdasarkan kondisi dan review | Distribusi kondisi akhir, biaya virtual, backlog dan kelayakan sumber daya | Simulator 12 bulan tersedia; hasil bersyarat asumsi |
| Kinerja lapangan | Kondisi, waktu/biaya dan kendala sebelum pelaksanaan | Inspeksi ulang, realisasi dan QA setelah pelaksanaan | Perubahan kondisi, deviasi biaya/jadwal, pemenuhan QA | Pencatatan tersedia; data lapangan belum dikumpulkan |

Untuk aplikasi lama yang sudah mengintegrasikan BIM/UAV/TLS, baseline jangan diganti menjadi proses kertas yang lebih lemah hanya agar selisih terlihat besar. Isikan alat, versi, prosedur dan bantuan yang diizinkan dalam kolom **Perangkat baseline** sebelum protokol dibekukan. Peserta boleh menggunakan alat baseline tersebut ketika timer manual berjalan; keluaran akhirnya dicatat pada formulir tugas. Penggunaan alat lain harus dicatat moderator.

### Prosedur pengujian proses

1. Tetapkan satu pertanyaan utama, misalnya: apakah waktu dari bukti tersedia hingga keputusan layak review berkurang tanpa menurunkan kualitas? Tentukan ukuran utama dan batas kualitas yang dapat diterima sebelum melihat hasil. Keberhasilan bukan sekadar tombol lebih cepat.
2. Siapkan dua kasus pilot untuk uji instrumen. Untuk pengumpulan data, gunakan assessment disetujui dengan ID bukti yang dapat dibuka dan data harga/produktivitas terverifikasi. Data dua kasus saat ini terlalu terbatas untuk generalisasi seluruh jembatan.
3. Bekukan protokol, paket bukti, pedoman, alat baseline dan parameter biaya. Protokol baru diperlukan bila acuan berubah. Acuan pakar ditetapkan sebelum sesi; biaya acuan adalah estimasi lingkup yang sama, bukan otomatis biaya aktual.
4. Dapatkan persetujuan partisipasi dan catat kode anonim, kompetensi peserta, pelatihan, versi sistem serta konteks pengujian dalam administrasi penelitian. Checkbox aplikasi hanya mencatat konfirmasi operator; bukan pengganti dokumen persetujuan/etik.
5. Latih peserta pada contoh di luar kasus uji. Sesi `Uji instrumen / demonstrasi` untuk latihan tidak masuk ringkasan penelitian.
6. Setiap peserta mengerjakan A dan B masing-masing dengan workflow baseline dan IBME. Urutan AB: A-manual, B-IBME, A-IBME, B-manual. Urutan BA: A-IBME, B-manual, A-manual, B-IBME. Pembagian diseimbangkan berdasarkan jumlah sesi dalam setiap tujuan. Ini counterbalancing deterministik, belum randomisasi; catat alasan penempatan peserta dan efek periode.
7. Kasus berulang dapat menimbulkan ingatan/latihan. Beri jeda dan pertimbangkan kasus paralel yang setara pada studi utama. Urutan seimbang mengurangi ketimpangan urutan, tidak menghilangkan efek latihan. Moderator menjaga alat yang diizinkan; aplikasi ini bukan lingkungan ujian terkunci dan tidak mencegah bantuan dari tab lain.
8. Timer dinding server dimulai saat tugas dibuka dan berhenti saat keputusan dikirim. Waktu aktif hanya estimasi browser sejak tugas dibuka pada halaman ini; reload menyebabkan cakupan pencatatan aktif tidak lengkap. Catat gangguan, periode latihan, permintaan bukti dan revisi. Peristiwa yang tidak dicatat tidak boleh diasumsikan nol secara empiris.
9. Pada mode IBME, dukungan penilaian dan perhitungan tersedia; pengguna tetap membuat keputusan akhir. Jawaban terkirim tidak dapat ditimpa. Pembuat protokol dan operator berhak membaca data; penilaian tanpa label mode di UI tidak berarti kerahasiaan penuh terhadap administrator.
10. Penilai berbeda melihat keluaran tanpa label mode, peserta, waktu dan urutan. Gunakan rubrik yang disepakati dan kalibrasi penilai; rubrik awal 1/3/5 harus diperinci menjadi indikator penilaian pada instrumen utama. Skor dari akun pembuat sendiri tidak dipakai sebagai skor independen. Independensi akun hanyalah penanda administratif, bukan bukti bebas konflik kepentingan.
11. Ekspor JSON berisi protokol beku, asal kasus, sesi, keputusan, waktu, kejadian, acuan dan skor penilai. Hanya pasangan lengkap `Pengumpulan data peserta` masuk ringkasan. Ringkasan menghitung rata-rata selisih kasus dalam peserta lalu median antar peserta; pasangan kasus dalam orang yang sama tidak dihitung sebagai orang independen tambahan.
12. Analisis penelitian selanjutnya menggunakan data peserta sebagai unit, mempertimbangkan variasi kasus, periode dan urutan. Laporkan besaran efek serta interval ketidakpastian dan data hilang, bukan hanya signifikan/tidak. Tentukan ukuran sampel dari pilot dan target efek dengan pembimbing/statistisi; belum ada angka sampel atau p-value yang dibuat aplikasi ini.

**Arah selisih:** `IBME − baseline`. Nilai negatif untuk waktu berarti lebih cepat. Skor keputusan lebih tinggi berarti lebih baik. Ketepatan NK dan tindakan hanya dapat dievaluasi bila ada acuan ahli yang disepakati; kedekatan biaya/durasi terhadap acuan bukan penghematan aktual. NK bersifat ordinal, sehingga jangan otomatis memperlakukan jarak antarkelas sebagai perubahan struktural kontinu.

### Membuktikan kontribusi AI secara khusus

Uji manual–IBME saat ini membuktikan, jika data mendukung, manfaat alur sistem terintegrasi dan dukungan berbasis aturan. Belum memisahkan manfaat tampilan, integrasi data dan model AI. Untuk klaim komponen AI, tambahkan studi ablation: (a) sistem terintegrasi tanpa model AI, (b) sistem yang sama dengan AI, dengan kasus dan alat lainnya dipertahankan. Mode ablation dan model terlatih belum tersedia dalam revisi ini.

Computer vision memerlukan evaluasi sendiri: dataset uji terpisah berdasarkan jembatan/sesi akuisisi, audit duplikasi citra, label tervalidasi, prediksi yang disimpan bersama versi model, serta metrik sesuai tugas deteksi/segmentasi. Gunakan kasus sulit/negatif dan catat kebutuhan review manusia. Dataset retak satu kelas tidak membuktikan kemampuan mendeteksi seluruh jenis kerusakan atau menentukan keselamatan jembatan. Modul foto yang ada masih anotasi/analisis luminans, bukan detektor terlatih.

Forecast memerlukan riwayat kondisi dan penanganan dengan waktu yang konsisten, kalibrasi deteriorasi, validasi pada periode/jembatan yang tidak digunakan kalibrasi, dan pengujian sensitivitas anggaran, tim, cuaca, peluang deteriorasi serta efektivitas. Parameter 12 bulan saat ini hipotetis. Bandingkan strategi menggunakan seed kejadian eksternal yang sama; keputusan manusia interaktif berbeda dari pemeriksa virtual pada fitur perbandingan strategi.

Physical AI memerlukan demonstrasi hubungan tindakan perangkat dengan umpan balik pengamatan yang dapat diaudit: rencana misi → persetujuan → eksekusi UAV/scanner atau replay berstempel waktu → bukti → pembaruan aset. Animasi agen dan gambar UAV belum membuktikan kendali fisik. Konektor perangkat, sinkronisasi telemetri dan kontrol fisik belum diimplementasikan.

## Hubungan dengan variabel disertasi

Nama UI tetap mengikuti pekerjaan pengguna. Hubungan konstruk berada pada metadata ekspor dan tabel berikut agar evaluasi dapat ditelusuri tanpa menjadikan halaman aplikasi daftar variabel.

| Alur pengguna | Konstruk terkait | Bukti yang dikumpulkan |
|---|---|---|
| Aset, WBS dan keterlacakan bukti | X1 WBS; X4 teknologi; X6 sistem informasi | Identitas elemen, GUID, lokasi, asal/tanggal bukti dan sumber aturan |
| Review dan kesiapan pekerjaan | X2 tata kelola; X3 mutu/keselamatan | Pembuat/reviewer, alasan keputusan, checklist metode, keselamatan, akses dan QA |
| Pengetahuan dan dukungan keputusan | X5 manajemen pengetahuan; X7 AI | Rujukan metode, alasan rekomendasi, koreksi manusia dan pembelajaran; kontribusi model AI masih perlu diuji |
| Kondisi dan kualitas keputusan | Y1.1 kondisi/reliabilitas; Y1.3.1 kualitas keputusan | NK elemen, QA/penilaian ulang dan kesesuaian terhadap acuan ahli; bukan bukti umur layan otomatis |
| Biaya, waktu dan koordinasi | Y1.2 efektivitas manajemen | Waktu tugas, biaya/jadwal rencana/realisasi, dependensi dan penggunaan sumber daya |
| Adaptasi dan pembelajaran | Y1.3.2 adaptabilitas; Y1.3.3 pembelajaran | Permintaan bukti, revisi dan catatan pembelajaran; dampak organisasi memerlukan instrumen tambahan |

Hubungan konstruk bukan indikator tervalidasi otomatis. Hasil uji proses melengkapi model konseptual/SEM; tidak menggantikan validasi instrumen atau mengubah hubungan statistik menjadi bukti sebab-akibat. Kesesuaian indikator akhir perlu diselaraskan dengan kuesioner dan definisi operasional penelitian, terutama kondisi/reliabilitas, efisiensi manajemen, kualitas keputusan, adaptabilitas serta pembelajaran organisasi.

## Pedoman yang disertakan

- Referensi Pedoman Pemeriksaan Jembatan BUJT (Keputusan Direksi 159/KPTS/2022, berkas PDF lokal dikecualikan dari repository publik demi kerahasiaan). Tabel penilaian PDF53 (halaman tercetak 31), kelas PDF54–55, rekomendasi uraian utama PDF56–57. Faktor S/R/K/F/P biner; K memakai ≥30% struktural atau ≥50% nonstruktural. Cakupan penilaian Level 4/5; agregasi tingkat jembatan dan metode rutin tersendiri belum diimplementasikan.
- Contoh formulir PDF241 berbeda batas rekomendasi dari uraian utama 8.3.5.3. Prototype memilih uraian utama sebagai draft aturan dan mencatat perbedaan tersebut. Ini pilihan implementasi yang harus diverifikasi ahli/pengelola, bukan klaim bahwa penerbit telah menyelesaikan perbedaan dokumen.
- Referensi Pedoman Pemeriksaan Lereng Jalan BUJT (Keputusan Direksi 175/KPTS/2023, berkas PDF lokal dikecualikan dari repository publik). PDF92 (tercetak 64), bagian 9.3 memakai R=0,9H+C. Lereng bukan metode NK jembatan. Klasifikasi lereng otomatis belum tersedia karena batas kategori pada tabel perlu diklarifikasi; referensi disediakan sebagai konteks aset sekitar.
- SHA-256 berkas referensi dicatat di `data/evidence-library.json` untuk ketertelusuran audit. Sumber ini merupakan profil operasional BUJT jalan tol teranonimisasi, bukan dinyatakan sebagai pedoman PU dengan nomor lain.
- SOP pengguna memberi pola kegiatan, tetapi padanan `1.2.1.1 Gelagar Utama` dengan `WBS-2-1-1` harus dikonfirmasi. Durasi 1/1/4/1 hari pada formulir merupakan contoh yang dapat diubah, bukan kutipan durasi SOP atau bukti produktivitas empiris.

## Demonstrasi revisi

Menu **Alur & Demonstrasi** sekarang memiliki 29 tahap: demonstrasi sebelumnya ditambah penilaian berpedoman, kesiapan/inspeksi ulang, dan pembuktian manual–IBME. Autoplay tetap hanya presentasi; tidak memasukkan hasil peserta.

Urutan presentasi sekitar 6–10 menit:

1. Tampilkan kantor agen dan jalankan demo; berhenti pada tahap penilaian resmi untuk membuka Bukti & Penilaian.
2. Gunakan asal bukti sintetis. Isi faktor dan alasan; tunjukkan hasil NK dan review dengan alasan. Untuk contoh lapangan, gunakan data yang benar dan akun reviewer berbeda.
3. Susun paket investigasi, checklist dan kalender; tunjukkan bahwa persetujuan tidak dianggap perbaikan kondisi. Buka tautan baseline untuk melihat hubungan dengan simulator dan asumsi virtualnya.
4. Buka Pembuktian Inovasi. Buat protokol pilot, buat sesi `Uji instrumen / demonstrasi`, lalu kerjakan empat tugas. Tunjukkan bahwa bantuan hanya muncul dalam tugas IBME.
5. Tunjukkan dashboard hasil: sesi demonstrasi tercatat tetapi peserta penelitian tetap nol. Buka contoh keluaran tanpa label mode dan ekspor protokol/data untuk audit.
6. Untuk studi nyata, buat protokol baru, bekukan acuan ahli sebelum sesi pertama, dan gunakan peserta serta bukti yang memenuhi rancangan penelitian. Jangan mengganti label demonstrasi menjadi peserta setelah pengujian selesai.

## Verifikasi revisi

Pemeriksaan otomatis menggunakan database sementara: ambang K, hash sumber, siklus/dependensi/sumber daya, review teknis dan maker-checker, QA gagal, hasil satu kali, baseline simulasi tertaut, penguncian protokol, urutan AB/BA, timer server, larangan bantuan dalam tugas baseline, jawaban tidak dapat ditimpa, penilaian berbeda akun, pengeluaran sesi instrumen dan pasangan per peserta. Workflow lama, simulasi tahunan dan demo baca saja juga diuji ulang. Browser memverifikasi pengajuan assessment serta empat tugas instrumen. Database kemasan tetap snapshot awal tanpa record pengujian baru.

Yang belum dapat diselesaikan oleh revisi kode: validasi pakar sesungguhnya, rekrutmen peserta, pengumpulan realisasi lapangan, pelatihan/validasi model CV, kalibrasi forecast, studi ablation AI, integrasi dan verifikasi perangkat fisik, serta validasi psikometrik indikator. Semua ini adalah pekerjaan pembuktian penelitian berikutnya, bukan hasil yang boleh diisi otomatis oleh demo.
