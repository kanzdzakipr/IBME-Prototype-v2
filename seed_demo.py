"""
BrIMMS AI - Demo Data Seeder
Jalankan: python seed_demo.py
Mengisi data inspeksi + risk register yang realistis dan bervariasi untuk semua jembatan.
"""
import sqlite3, os, json
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'bridge.db')

NK_MAP       = {0:'Baik', 1:'Rusak Ringan', 2:'Rusak Sedang', 3:'Rusak Berat', 4:'Kritis'}
PENANGANAN   = {0:'Pemeliharaan Rutin', 1:'Pemeliharaan Rutin/Berkala',
                2:'Pemeliharaan Berkala', 3:'Pemeriksaan Khusus & Perawatan',
                4:'Penanganan Darurat/Rehabilitasi'}
PRIORITAS    = {0:'P3', 1:'P3', 2:'P3', 3:'P2', 4:'P1'}
KONDISI_GLOBAL = {'BRG-001':'Sedang', 'BRG-002':'Baik'}

def calc_risk(s, p, i):
    score = s * p * i
    if score >= 48: return score, 'Tinggi'
    elif score >= 18: return score, 'Sedang'
    return score, 'Rendah'

def ago(days):
    return (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')

# ─── DATA INSPEKSI ──────────────────────────────────────────────────────────
# Format: (id_jembatan, nama_jembatan, tanggal, tipe, inspector, jabatan,
#           komponen, elemen, wbs_id, jenis_kerusakan, tingkat_kerusakan,
#           lokasi_chainase, deskripsi, severity, probability, impact, nk, catatan)

INSPEKSI = [

  # ══════════════════════════════════════════════════════
  # BRG-001 - Jembatan Jalan Raya Purwakarta (Sedang)
  # ══════════════════════════════════════════════════════

  ('BRG-001','Jembatan Jalan Raya Purwakarta', ago(180), 'Rutin',
   'Ir. Budi Santoso', 'Insinyur Jembatan',
   'Bangunan Bawah','Fondasi Tiang','WBS-1-1-1',
   'Retak (Crack)','Ringan','0+050',
   'Retak rambut pada kepala tiang, belum menembus tulangan. Lebar retak ±0.1 mm.',
   2, 2, 1, 1, 'Monitor setiap 6 bulan'),

  ('BRG-001','Jembatan Jalan Raya Purwakarta', ago(150), 'Rutin',
   'Ir. Budi Santoso', 'Insinyur Jembatan',
   'Bangunan Bawah','Dinding Pier + Abutment','WBS-1-2-1',
   'Korosi Tulangan','Sedang','0+080',
   'Korosi tulangan terlihat pada sudut pier, selimut beton mengelupas sebagian. Diameter terkikis ±15%.',
   3, 3, 3, 2, 'Perlu patch repair dan proteksi katodik'),

  ('BRG-001','Jembatan Jalan Raya Purwakarta', ago(90), 'Khusus',
   'Dr. Andi Fauzan', 'Kepala Inspeksi Struktural',
   'Bangunan Atas','Siar Muai','WBS-2-3-1',
   'Kerusakan Siar Muai','Berat','1+100',
   'Expansion joint pecah dan terlepas sebagian. Air hujan masuk langsung ke gelagar. Kerusakan berlanjut ke beton lantai.',
   5, 4, 4, 4, 'Penggantian siar muai segera sebelum musim hujan berikutnya'),

  ('BRG-001','Jembatan Jalan Raya Purwakarta', ago(90), 'Khusus',
   'Dr. Andi Fauzan', 'Kepala Inspeksi Struktural',
   'Bangunan Atas','Elastomer/Bearing','WBS-2-4-1',
   'Kerusakan Bearing','Berat','1+050',
   'Bearing pad mengalami deformasi permanen ±35 mm. Dislokasi lateral dari posisi semula.',
   4, 4, 4, 3, 'Penggantian bearing pad dijadwalkan Q1 tahun depan'),

  ('BRG-001','Jembatan Jalan Raya Purwakarta', ago(60), 'Detail',
   'Ir. Rahmat Hidayat', 'Engineer Struktur',
   'Bangunan Atas','Gelagar Utama','WBS-2-1-1',
   'Retak (Crack)','Sedang','0+600',
   'Retak diagonal pada badan gelagar, panjang 45 cm, lebar 0.4 mm. Diduga akibat beban lebih dari kendaraan berat.',
   4, 3, 3, 3, 'Injeksi epoksi dan pasang monitoring crack meter'),

  ('BRG-001','Jembatan Jalan Raya Purwakarta', ago(45), 'Detail',
   'Ir. Rahmat Hidayat', 'Engineer Struktur',
   'Bangunan Atas','Struktur Lantai','WBS-2-2-1',
   'Spalling','Berat','0+400',
   'Spalling beton lantai area ±4 m², beton terlepas hingga tulangan terekspos. Kedalaman spalling 5–8 cm.',
   4, 4, 4, 3, 'Perbaikan patch mortar dengan material epoksi'),

  ('BRG-001','Jembatan Jalan Raya Purwakarta', ago(20), 'Rutin',
   'Ahmad Faisal, S.T.', 'Teknisi Jembatan',
   'Perlengkapan','Railing','WBS-3-1-1',
   'Deformasi','Ringan','0+200',
   'Railing bengkok akibat terbentur kendaraan. Panjang 3 m. Tidak mengancam keselamatan struktural.',
   2, 2, 2, 1, 'Penggantian railing pada jadwal perawatan rutin'),

  # ══════════════════════════════════════════════════════
  # BRG-002 - Jembatan Jalan Tol Serpong Cinere (Baik)
  # ══════════════════════════════════════════════════════

  ('BRG-002','Jembatan Jalan Tol Serpong Cinere', ago(200), 'Rutin',
   'Ir. Dewi Kusuma', 'Insinyur Jembatan',
   'Bangunan Bawah','Fondasi Tiang','WBS-1-1-1',
   'Drainase Tersumbat','Ringan','0+000',
   'Saluran drainase di sekitar kepala fondasi tersumbat lumpur dan vegetasi. Genangan air saat hujan.',
   1, 2, 1, 0, 'Bersihkan saluran drainase tiap 3 bulan'),

  ('BRG-002','Jembatan Jalan Tol Serpong Cinere', ago(160), 'Rutin',
   'Ir. Dewi Kusuma', 'Insinyur Jembatan',
   'Bangunan Bawah','Dinding Pier + Abutment','WBS-1-2-1',
   'Retak (Crack)','Ringan','0+030',
   'Retak rambut halus pada permukaan abutment, pola menyebar (map cracking). Lebar < 0.1 mm.',
   2, 2, 1, 1, 'Aplikasi cat pelindung waterproofing pada area retak'),

  ('BRG-002','Jembatan Jalan Tol Serpong Cinere', ago(120), 'Rutin',
   'Siti Aminah, S.T.', 'Teknisi Jembatan',
   'Bangunan Atas','Gelagar Utama','WBS-2-1-1',
   'Korosi Tulangan','Ringan','0+400',
   'Titik karat pada permukaan bawah gelagar, belum merusak tulangan. Luasan ±0.5 m².',
   2, 2, 2, 1, 'Ampelas dan cat anti karat pada area terdampak'),

  ('BRG-002','Jembatan Jalan Tol Serpong Cinere', ago(90), 'Rutin',
   'Siti Aminah, S.T.', 'Teknisi Jembatan',
   'Bangunan Atas','Elastomer/Bearing','WBS-2-4-1',
   'Kerusakan Bearing','Ringan','0+800',
   'Bearing pad mengalami deformasi ringan, masih dalam batas toleransi. Pergeseran lateral 5 mm.',
   2, 2, 2, 1, 'Monitor setiap 6 bulan, catat perkembangan pergeseran'),

  ('BRG-002','Jembatan Jalan Tol Serpong Cinere', ago(30), 'Rutin',
   'Ir. Dewi Kusuma', 'Insinyur Jembatan',
   'Bangunan Atas','Struktur Lantai','WBS-2-2-1',
   'Retak (Crack)','Ringan','0+600',
   'Retak memanjang pada permukaan perkerasan lantai, panjang 2 m, lebar 0.15 mm.',
   2, 1, 2, 1, 'Pengisian celah dengan sealant sebelum retak melebar'),

]

# ─── RISK REGISTER TAMBAHAN (status bervariasi) ────────────────────────────
# Format: (id_inspeksi_ref_idx, id_jembatan, wbs_id, elemen, jenis, prob, impact, sev, penanganan, status_override)
# idx = index dalam INSPEKSI (0-based), status_override: None=auto, else 'In Progress'/'Resolved'

RISK_OVERRIDES = {
  # BRG-001
  1: 'In Progress',   # Korosi pier → sedang ditangani
  2: 'Open',         # Siar muai kritis → darurat
  3: 'In Progress',   # Bearing → sedang perbaikan
  4: 'Open',         # Gelagar retak → belum tertangani
  5: 'In Progress',   # Spalling lantai → sedang patch
  6: 'Resolved',     # Railing → sudah diperbaiki
  # BRG-002
  7: 'Resolved',     # Drainase → sudah dibersihkan
  8: 'Resolved',     # Retak abutment → sudah cat
  9: 'In Progress',   # Korosi gelagar → sedang dicat
  10: 'Open',        # Bearing → monitor
  11: 'Open',        # Retak lantai → belum ditangani
}


def seed():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    # Hapus data lama kecuali yang diinput manual (status = 'Submitted')
    print('[SEED] Menghapus data demo lama...')
    c.execute("DELETE FROM inspeksi WHERE inspector IN ('Ir. Budi Santoso','Dr. Andi Fauzan','Ir. Rahmat Hidayat','Ahmad Faisal, S.T.','Ir. Dewi Kusuma','Siti Aminah, S.T.','Prof. Ir. Syamsul Bahri','Dr. Ir. Fitra Maulana')")
    deleted_insp = c.rowcount

    # Hapus risk register lama (yang id_inspeksi-nya tidak ada di inspeksi)
    c.execute("DELETE FROM risk_register WHERE id_jembatan IN ('BRG-001','BRG-002','BRG-003')")
    # NOTE: 'BRG-003' kept in the IN-list so a stale demo bridge is cleaned up on reseed even after removal from bridge_elements.json
    deleted_risk = c.rowcount
    print(f'[SEED] Dihapus: {deleted_insp} inspeksi, {deleted_risk} risk register')

    insp_ids = []
    for idx, row in enumerate(INSPEKSI):
        (jid, jnama, tanggal, tipe, inspector, jabatan,
         komponen, elemen, wbs_id, jenis, tingkat,
         lokasi, deskripsi, severity, probability, impact, nk, catatan) = row

        kondisi   = NK_MAP[nk]
        risk_score, risk_level = calc_risk(severity, probability, impact)
        penanganan = PENANGANAN[nk]
        prioritas  = PRIORITAS[nk]

        c.execute("""
            INSERT INTO inspeksi
              (id_jembatan, nama_jembatan, tanggal, tipe_inspeksi, inspector, jabatan,
               komponen, elemen, wbs_id, jenis_kerusakan, tingkat_kerusakan,
               lokasi_chainase, deskripsi, severity, probability, impact, nk,
               kondisi, catatan, status, created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,'Submitted',datetime('now'))
        """, (jid, jnama, tanggal, tipe, inspector, jabatan,
              komponen, elemen, wbs_id, jenis, tingkat,
              lokasi, deskripsi, severity, probability, impact, nk,
              kondisi, catatan))
        insp_id = c.lastrowid
        insp_ids.append(insp_id)

        status = RISK_OVERRIDES.get(idx, 'Open') or 'Open'

        c.execute("""
            INSERT INTO risk_register
              (id_inspeksi, id_jembatan, wbs_id, elemen, jenis_kerusakan,
               probability, impact, severity, risk_score, risk_level,
               penanganan, prioritas, status, created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,datetime('now'))
        """, (insp_id, jid, wbs_id, elemen, jenis,
              probability, impact, severity, risk_score, risk_level,
              penanganan, prioritas, status))

    # Update kondisi_global jembatan
    for jid, kondisi in KONDISI_GLOBAL.items():
        c.execute("UPDATE jembatan SET kondisi_global=? WHERE id=?", (kondisi, jid))

    conn.commit()
    conn.close()

    print(f'[SEED] Berhasil insert {len(INSPEKSI)} inspeksi + {len(INSPEKSI)} risk register')
    print()
    print('[SEED] Ringkasan data:')

    # Summary per bridge
    from collections import Counter
    by_jid = {}
    for row in INSPEKSI:
        jid = row[0]
        nk  = row[16]
        by_jid.setdefault(jid, []).append(nk)

    bridge_names = {
        'BRG-001': 'Jembatan Jalan Raya Purwakarta (Sedang)',
        'BRG-002': 'Jembatan Jalan Tol Serpong Cinere (Baik)',
    }
    for jid, nks in by_jid.items():
        cnt = Counter(nks)
        p_counts = Counter(PRIORITAS[nk] for nk in nks)
        print(f'  {bridge_names.get(jid, jid)}: {len(nks)} inspeksi')
        print(f'    NK: {dict(sorted(cnt.items()))}')
        print(f'    Prioritas: {dict(sorted(p_counts.items()))}')

    # Risk status summary
    conn2 = sqlite3.connect(DB_PATH)
    conn2.row_factory = sqlite3.Row
    c2 = conn2.cursor()
    risks = c2.execute("SELECT prioritas, status, risk_level FROM risk_register").fetchall()
    conn2.close()

    p_cnt   = Counter(r['prioritas'] for r in risks)
    lvl_cnt = Counter(r['risk_level'] for r in risks)
    st_cnt  = Counter(r['status'] for r in risks)
    print()
    print(f'  Total risk register: {len(risks)}')
    print(f'  Prioritas : {dict(sorted(p_cnt.items()))}')
    print(f'  Level     : {dict(lvl_cnt.items())}')
    print(f'  Status    : {dict(st_cnt.items())}')
    print()
    print('[SEED] Selesai. Restart server untuk melihat perubahan.')


if __name__ == '__main__':
    if not os.path.exists(DB_PATH):
        print(f'[ERROR] Database tidak ditemukan: {DB_PATH}')
        print('        Jalankan app.py sekali dulu untuk inisialisasi DB.')
        exit(1)
    seed()
