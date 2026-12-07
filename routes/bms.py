import json
import os
from flask import Blueprint, render_template, jsonify, request, session, send_from_directory, abort
from database import get_db
from routes.dashboard import login_required, role_required
from bms_ai_engine import (
    load_bms_kb,
    classify_bridge_bms,
    recommend_for_bridge,
    recommend_custom,
    get_policy_catalog,
)

bms_bp = Blueprint('bms', __name__)
BRIDGES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'bridge_elements.json')
MASTER_POLICY_DIR = os.path.abspath(
    os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        '..',
        'Materi Disertasi',
        '7. KEBIJAKAN UTAMA DISERTASI (REV 2025 - IBME)',
    )
)
POLICY_DOWNLOAD_MAP = {
    'ibme-pol-00': '00_KEBIJAKAN_UTAMA_DISERTASI_IBME_REV2025.docx',
    'ibme-ped-01': '01_PEDOMAN_STR_ATAS_REV2025.docx',
    'ibme-ped-02': '02_PEDOMAN_STR_BAWAH_REV2025.docx',
    'ibme-sop-01': '03_SOP_PROSES_BISNIS_REV2025.xlsx',
    'ibme-sop-rekap': '03b_REKAP_133_SOP_KOMPONEN_WBS_REV2025.xlsx',
    'ibme-smkk-01': '04_PEDOMAN_TERPADU_SMK3_SMKK_REV2025.docx',
    'ibme-smkk-xlsx': '04b_SAFETY_PLAN_IBPRP_SMKK_REV2025.xlsx',
    'ibme-smm-01': '05_MANUAL_SMM_JEMBATAN_REV2025.docx',
}


def _load_elements_map():
    if not os.path.exists(BRIDGES_PATH):
        return {}
    with open(BRIDGES_PATH, encoding='utf-8') as f:
        return {b['id']: b.get('elemen', []) for b in json.load(f)}


def _enriched_bridges(db):
    rows = [dict(r) for r in db.execute("SELECT * FROM jembatan ORDER BY id ASC").fetchall()]
    for b in rows:
        b['bms'] = classify_bridge_bms(b)
    return rows


@bms_bp.route('/bms')
@login_required
def index():
    db = get_db()
    bridges = _enriched_bridges(db)
    inspeksi = [dict(r) for r in db.execute(
        "SELECT i.*, j.sta_km, j.kategori_aset, j.nomor_aset FROM inspeksi i "
        "LEFT JOIN jembatan j ON i.id_jembatan = j.id "
        "ORDER BY i.tanggal DESC, i.id DESC LIMIT 200"
    ).fetchall()]
    packages = [dict(r) for r in db.execute(
        "SELECT p.*, j.sta_km, j.nilai_kondisi, j.penanganan_darurat, j.kategori_aset "
        "FROM pemeliharaan p LEFT JOIN jembatan j ON p.id_jembatan = j.id "
        "ORDER BY p.id DESC LIMIT 200"
    ).fetchall()]
    db.close()

    kb = load_bms_kb()
    counts = {
        'inventarisasi': len(bridges),
        'inspeksi': len(inspeksi),
        'rutin': sum(1 for b in bridges if b['bms']['bms_bucket'] == 'rutin'),
        'berkala': sum(1 for b in bridges if b['bms']['bms_bucket'] == 'berkala'),
        'rehabilitasi': sum(1 for b in bridges if b['bms']['bms_bucket'] == 'rehabilitasi'),
        'darurat': sum(1 for b in bridges if b['bms']['is_darurat']),
        'pkg_rutin': sum(1 for p in packages if p.get('tipe') == 'Pemeliharaan Rutin'),
        'pkg_berkala': sum(1 for p in packages if p.get('tipe') == 'Pemeliharaan Berkala'),
        'pkg_rehab': sum(1 for p in packages if p.get('tipe') == 'Rehabilitasi'),
        'policies': len(kb.get('policy_catalog', [])),
        'dissertation_policies': len(kb.get('dissertation_primary_policies', [])),
    }

    init_tab = request.args.get('tab', 'inventarisasi')
    init_sub = request.args.get('sub', 'rutin')
    init_jid = request.args.get('jid', '')

    return render_template(
        'bms_workspace.html',
        bridges=bridges,
        inspeksi=inspeksi,
        packages=packages,
        counts=counts,
        kb=kb,
        init_tab=init_tab,
        init_sub=init_sub,
        init_jid=init_jid,
    )


@bms_bp.route('/api/bms/overview')
@login_required
def api_overview():
    db = get_db()
    bridges = _enriched_bridges(db)
    insp_cnt = db.execute("SELECT COUNT(*) FROM inspeksi").fetchone()[0]
    pkg_rows = db.execute("SELECT tipe, COUNT(*) as cnt, COALESCE(SUM(biaya),0) as total_biaya FROM pemeliharaan GROUP BY tipe").fetchall()
    db.close()

    kb = load_bms_kb()
    return jsonify({
        'total_assets': len(bridges),
        'total_inspections': insp_cnt,
        'buckets': {
            'Pemeliharaan Rutin': sum(1 for b in bridges if b['bms']['bms_bucket'] == 'rutin'),
            'Pemeliharaan Berkala': sum(1 for b in bridges if b['bms']['bms_bucket'] == 'berkala'),
            'Rehabilitasi': sum(1 for b in bridges if b['bms']['bms_bucket'] == 'rehabilitasi'),
            'Penanganan Darurat': sum(1 for b in bridges if b['bms']['is_darurat']),
        },
        'work_packages': [dict(r) for r in pkg_rows],
        'kb_meta': kb['meta'],
    })


@bms_bp.route('/api/bms/recommend/<jid>')
@login_required
def api_recommend_bridge(jid):
    db = get_db()
    row = db.execute("SELECT * FROM jembatan WHERE id=?", (jid,)).fetchone()
    if not row:
        db.close()
        return jsonify({'error': f'Jembatan {jid} tidak ditemukan'}), 404
    insps = [dict(r) for r in db.execute(
        "SELECT * FROM inspeksi WHERE id_jembatan=? ORDER BY tanggal DESC, id DESC LIMIT 10", (jid,)
    ).fetchall()]
    db.close()

    elements = _load_elements_map().get(jid, [])
    rec = recommend_for_bridge(dict(row), elements=elements, inspections=insps)
    return jsonify(rec)


@bms_bp.route('/api/bms/recommend/custom', methods=['POST'])
@login_required
def api_recommend_custom():
    payload = request.get_json(silent=True) or {}
    rec = recommend_custom(payload)
    return jsonify(rec)


@bms_bp.route('/bms/policy-doc/<doc_id>/download')
@login_required
def download_dissertation_policy(doc_id):
    """Unduh dokumen Kebijakan Utama Disertasi (Rev. 2025) melalui allowlist aman."""
    fname = POLICY_DOWNLOAD_MAP.get((doc_id or '').strip().lower())
    if not fname:
        abort(404)
    full_path = os.path.join(MASTER_POLICY_DIR, fname)
    if not os.path.isfile(full_path):
        abort(404)
    return send_from_directory(MASTER_POLICY_DIR, fname, as_attachment=True)


@bms_bp.route('/api/bms/references')
@login_required
def api_references():
    phase = request.args.get('phase', 'all')
    q = request.args.get('q', '')
    docs = get_policy_catalog(phase=phase, query=q)
    kb = load_bms_kb()
    return jsonify({
        'total': len(docs),
        'meta': kb['meta'],
        'references': docs,
    })


@bms_bp.route('/api/bms/work-package', methods=['POST'])
@role_required('inspector', 'admin')
def api_create_work_package():
    """Simpan hasil rekomendasi AI BMS langsung sebagai paket kerja resmi (Rutin / Berkala / Rehabilitasi)."""
    data = request.get_json(silent=True) or {}
    jid = (data.get('id_jembatan') or '').strip()
    tipe = (data.get('tipe') or '').strip()
    if not jid or tipe not in ('Pemeliharaan Rutin', 'Pemeliharaan Berkala', 'Rehabilitasi'):
        return jsonify({'error': 'id_jembatan dan tipe BMS valid (Pemeliharaan Rutin / Pemeliharaan Berkala / Rehabilitasi) wajib diisi'}), 400

    db = get_db()
    b = db.execute("SELECT nama FROM jembatan WHERE id=?", (jid,)).fetchone()
    if not b:
        db.close()
        return jsonify({'error': 'Jembatan tidak ditemukan'}), 404

    cur = db.execute('''
        INSERT INTO pemeliharaan (
            id_jembatan, nama_jembatan, tanggal, tipe, penanggung_jawab, jabatan,
            wbs_id, elemen, jenis_pekerjaan, metode, material, volume, satuan,
            biaya, kontraktor, status_pekerjaan, catatan
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    ''', (
        jid,
        b['nama'],
        data.get('tanggal') or '2026-12-06',
        tipe,
        data.get('penanggung_jawab') or session.get('nama', 'Admin IBME'),
        data.get('jabatan') or 'BMS Asset Engineer',
        data.get('wbs_id') or 'WBS-2-1-1',
        data.get('elemen') or 'Elemen Struktur',
        data.get('jenis_pekerjaan') or f'{tipe} (Rekomendasi AI BMS)',
        data.get('metode') or 'Sesuai SOP Standar Bina Marga BMS',
        data.get('material') or 'Material Spesifikasi Umum Bina Marga 2018',
        float(data.get('volume') or 25.0),
        data.get('satuan') or 'm²',
        float(data.get('biaya') or 150_000_000),
        data.get('kontraktor') or 'PT Karya Struktur Nusantara',
        data.get('status_pekerjaan') or 'Planned',
        data.get('catatan') or 'Dibuat otomatis dari AI Rekomendasi Standar BMS IBME 2.0.',
    ))
    db.commit()
    new_id = cur.lastrowid
    db.close()
    return jsonify({'success': True, 'id': new_id, 'tipe': tipe})
