from flask import Blueprint, request, jsonify
from database import get_db
from routes.dashboard import login_required
import os, uuid
from werkzeug.utils import secure_filename

pemeliharaan_bp = Blueprint('pemeliharaan', __name__)

ALLOWED_EXT = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
UPLOAD_DIR  = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'uploads')


def _save_file(file_obj, prefix=''):
    if not file_obj or not file_obj.filename:
        return None
    ext = os.path.splitext(secure_filename(file_obj.filename))[1].lower()
    if ext not in ALLOWED_EXT:
        return None
    fname = f"{prefix}{uuid.uuid4().hex}{ext}"
    file_obj.save(os.path.join(UPLOAD_DIR, fname))
    return f'uploads/{fname}'


@pemeliharaan_bp.route('/api/pemeliharaan', methods=['POST'])
@login_required
def submit_pemeliharaan():
    data = request.get_json() or {}

    jid   = data.get('id_jembatan', '').strip()
    tipe  = data.get('tipe', '').strip()
    pj    = data.get('penanggung_jawab', '').strip()
    tgl   = data.get('tanggal', '').strip()

    if not jid or not tipe or not pj or not tgl:
        return jsonify({'error': 'Field wajib: Jembatan, Tipe, Penanggung Jawab, Tanggal'}), 400

    db = get_db()
    db.execute("""
        INSERT INTO pemeliharaan
          (id_jembatan, nama_jembatan, tanggal, tipe, penanggung_jawab, jabatan,
           wbs_id, elemen, jenis_pekerjaan, metode, material,
           volume, satuan, biaya, kontraktor, status_pekerjaan, foto_path, catatan)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    """, (
        jid,
        data.get('nama_jembatan', ''),
        tgl, tipe, pj,
        data.get('jabatan', ''),
        data.get('wbs_id', ''),
        data.get('elemen', ''),
        data.get('jenis_pekerjaan', ''),
        data.get('metode', ''),
        data.get('material', ''),
        data.get('volume') or None,
        data.get('satuan', 'ls'),
        data.get('biaya') or None,
        data.get('kontraktor', ''),
        data.get('status_pekerjaan', 'Planned'),
        data.get('foto_path'),
        data.get('catatan', ''),
    ))
    db.commit()
    rec_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
    db.close()
    return jsonify({'success': True, 'id': rec_id})


@pemeliharaan_bp.route('/api/pemeliharaan/list')
@login_required
def list_pemeliharaan():
    db = get_db()
    rows = db.execute("""
        SELECT p.*, j.nama as jembatan_nama
        FROM pemeliharaan p
        LEFT JOIN jembatan j ON p.id_jembatan = j.id
        ORDER BY p.created_at DESC LIMIT 100
    """).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@pemeliharaan_bp.route('/api/inspeksi/inventarisasi', methods=['POST'])
@login_required
def submit_inventarisasi():
    """Batch insert satu inspeksi per elemen dari form Inventarisasi."""
    data    = request.get_json() or {}
    jid     = data.get('id_jembatan', '').strip()
    jnama   = data.get('nama_jembatan', '')
    tgl     = data.get('tanggal', '').strip()
    pj      = data.get('penanggung_jawab', '').strip()
    jabatan = data.get('jabatan', '')
    catatan = data.get('catatan', '')
    elemen  = data.get('elemen', [])   # [{wbs_id, nama, nk, catatan_elemen}]

    if not jid or not tgl or not pj or not elemen:
        return jsonify({'error': 'Field wajib: Jembatan, Tanggal, Penanggung Jawab, dan minimal 1 elemen'}), 400

    NK_MAP  = {0:'Baik', 1:'Rusak Ringan', 2:'Rusak Sedang', 3:'Rusak Berat', 4:'Kritis'}
    PENANGANAN = {0:'Pemeliharaan Rutin', 1:'Pemeliharaan Rutin/Berkala',
                  2:'Pemeliharaan Berkala', 3:'Pemeriksaan Khusus & Perawatan',
                  4:'Penanganan Darurat/Rehabilitasi'}
    PRIORITAS  = {0:'P3', 1:'P3', 2:'P3', 3:'P2', 4:'P1'}

    db = get_db()
    inserted = 0
    for el in elemen:
        nk      = int(el.get('nk', 0))
        kondisi = NK_MAP.get(nk, 'Baik')
        s = max(1, nk)
        p = max(1, nk - 1) if nk > 0 else 1
        i = max(1, nk)
        risk_score = s * p * i
        risk_level = 'Tinggi' if risk_score >= 48 else 'Sedang' if risk_score >= 18 else 'Rendah'
        penanganan = PENANGANAN.get(nk, 'Pemeliharaan Rutin')
        prioritas  = PRIORITAS.get(nk, 'P3')

        db.execute("""
            INSERT INTO inspeksi
              (id_jembatan, nama_jembatan, tanggal, tipe_inspeksi, inspector, jabatan,
               komponen, elemen, wbs_id, jenis_kerusakan, tingkat_kerusakan,
               severity, probability, impact, nk, kondisi, catatan, status, created_at)
            VALUES (?,?,?,'Inventarisasi',?,?,?,?,?,?,?,?,?,?,?,?,?,'Submitted',datetime('now'))
        """, (
            jid, jnama, tgl, pj, jabatan,
            el.get('komponen', 'Bangunan Atas'),
            el.get('nama', ''),
            el.get('wbs_id', ''),
            el.get('jenis_kerusakan', 'Retak (Crack)') if nk > 0 else '-',
            el.get('tingkat', 'Rendah'),
            s, p, i, nk, kondisi,
            el.get('catatan_elemen', catatan),
        ))
        insp_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]

        if nk > 0:
            db.execute("""
                INSERT INTO risk_register
                  (id_inspeksi, id_jembatan, wbs_id, elemen, jenis_kerusakan,
                   probability, impact, severity, risk_score, risk_level,
                   penanganan, prioritas, status, created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,'Open',datetime('now'))
            """, (insp_id, jid, el.get('wbs_id'), el.get('nama'),
                  el.get('jenis_kerusakan', 'Retak (Crack)') if nk > 0 else '-',
                  p, i, s, risk_score, risk_level, penanganan, prioritas))
        inserted += 1

    # Update kondisi_global jembatan dari NK tertinggi
    max_nk = max(int(el.get('nk', 0)) for el in elemen)
    KONDISI_G = {0:'Baik', 1:'Baik', 2:'Sedang', 3:'Sedang', 4:'Buruk'}
    db.execute("UPDATE jembatan SET kondisi_global=? WHERE id=?", (KONDISI_G.get(max_nk, 'Sedang'), jid))

    db.commit()
    db.close()
    return jsonify({'success': True, 'inserted': inserted})
