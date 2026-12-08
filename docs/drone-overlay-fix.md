# Fix: Posisi Drone Overlay di BIM Viewer (Autodesk Forge)

**File terkait:** `templates/bim.html` (fungsi `startForgeDrone`, `getStructuralBBox`, `boxFromDbIds`, `collectAllLeafDbIds`, `collectBridgeLeafDbIds`)
**Gejala awal:** drone UAV overlay di BIM & 3D Viewer (mode Autodesk BIM) hover jauh dari jembatan, orbit di atas terrain/site, bukan mengelilingi model jembatan.

## Root cause

Drone overlay butuh tahu "di mana jembatannya" untuk menentukan pusat & radius orbit. Cara mencarinya awalnya lewat `forgeViewer.search(categoryName, ..., ['Category'])` - cari elemen berdasarkan nama kategori Revit (Structural Framing, Floors, dst).

Ternyata untuk model yang di-upload (`BIM P1.rvt`), property `Category` **tidak terindeks** untuk full-text search di Model Derivative (OTG/SVF2) - `forgeViewer.search()` selalu mengembalikan 0 hasil untuk semua kategori, walaupun instance tree-nya sendiri sudah lengkap dan valid (dikonfirmasi lewat panel "Info Objek" yang berhasil resolve elemen by name, mis. `Floor [309675]`).

Karena search selalu kosong, kode jatuh ke fallback: bounding box **seluruh model** (`forgeViewer.model.getBoundingBox()`), yang otomatis mencakup terrain/site/jalan approach di sekitar jembatan - bukan cuma jembatannya. Drone pun orbit di sekitar pusat bbox itu, yang letaknya di tengah terrain, bukan di tengah jembatan.

Percobaan pertama (outlier rejection berbasis median+MAD pada hasil search) tidak berpengaruh sama sekali karena akar masalahnya bukan di situ - `dbIds` yang masuk ke fungsi itu memang selalu kosong duluan.

## Solusi

Karena property search index tidak bisa diandalkan di model ini, deteksi jembatan dipindah ke jalur yang tidak butuh index sama sekali: **jalan langsung di instance tree**.

1. **`collectAllLeafDbIds()`** - walk instance tree dari root, kumpulkan semua dbId elemen leaf (tanpa anak). Cuma butuh tree sudah terbentuk (`OBJECT_TREE_CREATED_EVENT`), tidak butuh search index.

2. **`collectBridgeLeafDbIds()`** - dari semua leaf, saring pakai nama elemen (`tree.getNodeName(id)`) yang match regex komponen jembatan (`BRIDGE_NAME_RE`: floor, deck, girder, gelagar, railing, abutment, pier, dst). Fallback ke semua leaf kalau hasil match < 5 elemen (model lain mungkin punya konvensi penamaan berbeda).

3. **`boxFromDbIds()`** - dari kumpulan dbId kandidat, hitung bounding box gabungan dengan strategi **seed-cluster**:
   - Tiap elemen dihitung `span` (dimensi terbesar) dan `elong` (rasio dimensi terbesar : kedua terbesar).
   - **Seed** = elemen paling memanjang (`elong >= 3`, khas gelagar/dek) dengan span terbesar. Elemen lebar seperti terrain (elong rendah) tidak akan pernah jadi seed.
   - Elemen lain ikut digabung hanya kalau center-nya ada di sekitar seed (`pad = seed.span * 0.15`, minimal 8 unit) **dan** span-nya sendiri tidak jauh lebih besar dari seed (`spanCap = seed.span * 1.5`) - ini yang menolak terrain raksasa walau posisinya kebetulan dekat dengan jembatan.
   - Guard tambahan: kalau box hasil gabungan masih jauh lebih besar dari span seed (`> seed.span * 1.6`), mundur paksa ke box seed + padding saja.

4. **`getStructuralBBox()`** - urutan pencarian: tree-walk + filter nama (utama) → category search per-kategori → category search gabungan semua kategori WBS → tree-walk tanpa filter nama (jaring pengaman terakhir). Category search sengaja tidak dihapus - model lain yang property index-nya berfungsi normal tetap bisa pakai jalur ini.

5. **`startForgeDrone()`** - menyimpan flag `structuralFound` (`true` kalau langkah 1-4 berhasil dapat box jembatan, bukan fallback bbox seluruh model). Kalau `true`, cap jangkauan orbit (`rangeSpan`, `orbitRadiusWidth`, `orbitRadiusUp`) dilonggarkan supaya drone benar-benar menyapu seluruh bentang jembatan. Kalau fallback ke bbox seluruh model (site/terrain ikut kehitung), cap lama tetap dipasang supaya drone tidak "berpatroli" sejauh seluruh terrain.

## Kalau bug serupa muncul lagi di model lain

- Buka DevTools console saat load `/bim` (mode Autodesk BIM aktif). Kalau ada `console.warn('[drone-bbox] error', ...)`, itu exception asli - selidiki dari situ.
- Kalau drone tetap salah posisi tanpa error, kemungkinan besar `BRIDGE_NAME_RE` tidak cocok dengan konvensi penamaan elemen di model itu - cek nama elemen asli via panel Info Objek, lalu sesuaikan regex-nya.
- `collectBridgeLeafDbIds()` fallback ke semua leaf kalau match < 5 - untuk model dengan elemen sangat sedikit (mis. demo model kecil), angka ini mungkin perlu diturunkan.
