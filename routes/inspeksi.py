from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, flash
from database import get_db
from routes.dashboard import login_required, role_required
import json, os, uuid
from werkzeug.utils import secure_filename

inspeksi_bp = Blueprint('inspeksi', __name__)

NK_MAP = {0: 'Baik', 1: 'Rusak Ringan', 2: 'Rusak Sedang', 3: 'Rusak Berat', 4: 'Kritis'}
PENANGANAN_MAP = {
    0: ('P3', 'Pemeliharaan Rutin'),
    1: ('P3', 'Pemeliharaan Rutin/Berkala'),
    2: ('P3', 'Pemeliharaan Berkala'),
    3: ('P2', 'Pemeriksaan Khusus & Perawatan'),
    4: ('P1', 'Penanganan Darurat/Rehabilitasi')
}

ALLOWED_FOTO_EXT = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}

KERUSAKAN_ADVICE = {
    'Retak (Crack)':         'Pantau lebar dan panjang retak; pertimbangkan injeksi epoksi bila lebar retak > 0,3 mm.',
    'Spalling':              'Bersihkan area spalling dari beton terlepas sebelum perbaikan patch mortar.',
    'Korosi Tulangan':       'Inspeksi mendalam diperlukan untuk mengukur kedalaman korosi dan sisa tebal selimut beton.',
    'Deformasi':             'Pengukuran defleksi berkala dan analisis kapasitas beban perlu dilakukan segera.',
    'Kebocoran':             'Investigasi sumber kebocoran dan perbaikan sistem drainase/waterproofing diprioritaskan.',
    'Kerusakan Siar Muai':   'Penggantian expansion joint dijadwalkan sebelum musim hujan untuk mencegah kerusakan lebih lanjut.',
    'Kerusakan Bearing':     'Evaluasi kapasitas bearing dan jadwalkan penggantian bila terjadi deformasi permanen.',
    'Drainase Tersumbat':    'Pembersihan dan perbaikan sistem drainase harus dilakukan segera untuk mencegah akumulasi air.',
}


def calc_risk(severity, probability, impact):
    score = severity * probability * impact
    if score >= 48:
        return score, 'Tinggi'
    elif score >= 18:
        return score, 'Sedang'
    return score, 'Rendah'


def calc_nk(severity, probability, impact):
    avg = (severity + probability + impact) / 3
    if avg <= 1: return 0
    elif avg <= 2: return 1
    elif avg <= 3: return 2
    elif avg <= 4: return 3
    return 4


def build_reasoning(elemen, jenis_kerusakan, severity, probability, impact, nk, risk_score, risk_level, kondisi, penanganan_text):
    """Generate rule-based AI reasoning text from inspection parameters."""
    s_lbl = {1: 'sangat rendah', 2: 'rendah', 3: 'sedang', 4: 'tinggi', 5: 'sangat tinggi'}
    p_lbl = {1: 'sangat kecil', 2: 'kecil', 3: 'sedang', 4: 'besar', 5: 'sangat besar'}
    i_lbl = {1: 'minimal', 2: 'ringan', 3: 'sedang', 4: 'signifikan', 5: 'kritis'}
    nk_desc = {
        0: 'tidak ditemukan kerusakan berarti pada elemen ini',
        1: 'terdapat kerusakan ringan yang belum mengganggu fungsi struktural',
        2: 'terjadi kerusakan sedang yang perlu dimonitor secara berkala',
        3: 'ditemukan kerusakan berat yang dapat mengganggu kapasitas struktural',
        4: 'kerusakan kritis terdeteksi - mengancam keselamatan pengguna jembatan',
    }

    base = (
        f"Evaluasi AI Rule-Based pada elemen {elemen or 'tidak diketahui'} menyimpulkan bahwa "
        f"{nk_desc.get(nk, 'kondisi tidak teridentifikasi')}. "
        f"Parameter inspeksi: Severity {severity}/5 ({s_lbl.get(severity,'?')}), "
        f"Probability {probability}/5 ({p_lbl.get(probability,'?')}), "
        f"Impact {impact}/5 ({i_lbl.get(impact,'?')}). "
        f"Kalkulasi Risk Score = S×P×I = {severity}×{probability}×{impact} = {risk_score} "
        f"→ tergolong Risiko {risk_level}. "
        f"Nilai Kondisi (NK) = {nk} ({kondisi}). "
        f"Priority Action Plan: {penanganan_text}."
    )

    advice = KERUSAKAN_ADVICE.get(jenis_kerusakan)
    if advice:
        base += f' Catatan teknis AI: {advice}'

    return base


@inspeksi_bp.route('/inspeksi')
@role_required('inspector', 'admin')
def index():
    db = get_db()
    jembatan_list = db.execute("SELECT id, nama FROM jembatan ORDER BY nama").fetchall()
    inspeksi_list = db.execute(
        "SELECT i.*, j.nama as jembatan_nama FROM inspeksi i LEFT JOIN jembatan j ON i.id_jembatan=j.id ORDER BY i.created_at DESC"
    ).fetchall()
    db.close()

    wbs_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'wbs.json')
    with open(wbs_path, encoding='utf-8') as f:
        wbs_data = json.load(f)

    return render_template('inspeksi.html',
        jembatan_list=jembatan_list,
        inspeksi_list=inspeksi_list,
        wbs_data=json.dumps(wbs_data)
    )


@inspeksi_bp.route('/api/inspeksi/upload-foto', methods=['POST'])
@role_required('inspector', 'admin')
def upload_foto():
    if 'foto' not in request.files:
        return jsonify({'error': 'Tidak ada file foto'}), 400
    file = request.files['foto']
    if not file.filename:
        return jsonify({'error': 'Filename kosong'}), 400

    ext = os.path.splitext(secure_filename(file.filename))[1].lower()
    if ext not in ALLOWED_FOTO_EXT:
        return jsonify({'error': f'Tipe file tidak diizinkan ({ext})'}), 400

    fname = f"{uuid.uuid4().hex}{ext}"
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)
    file.save(os.path.join(upload_dir, fname))

    return jsonify({'success': True, 'path': f'uploads/{fname}'})


@inspeksi_bp.route('/api/inspeksi', methods=['POST'])
@role_required('inspector', 'admin')
def submit_inspeksi():
    return jsonify(save_inspection(request.get_json()))


def save_inspection(data, db=None):
    """Shared original calculation and storage; caller may own the transaction."""
    severity = int(data.get('severity', 1))
    probability = int(data.get('probability', 1))
    impact = int(data.get('impact', 1))
    searability = int(data.get('searability', 1))
    nk = calc_nk(severity, probability, impact)
    kondisi = NK_MAP.get(nk, 'Baik')
    risk_score, risk_level = calc_risk(severity, probability, impact)
    status = data.get('status', 'Submitted')
    penanganan_code, penanganan_text = PENANGANAN_MAP.get(nk, ('P3', 'Pemeliharaan Rutin'))

    elemen = data.get('elemen', '')
    jenis_kerusakan = data.get('jenis_kerusakan', '')
    foto_path = data.get('foto_path')

    owns_db = db is None
    if owns_db:
        db = get_db()
    cur = db.execute('''
        INSERT INTO inspeksi (id_jembatan, nama_jembatan, tanggal, tipe_inspeksi, inspector,
            jabatan, email_telp, komponen, elemen, wbs_id, jenis_kerusakan, tingkat_kerusakan,
            lokasi_chainase, deskripsi, severity, searability, probability, impact,
            nk, kondisi, catatan, foto_path, status)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    ''', (
        data.get('id_jembatan'), data.get('nama_jembatan'), data.get('tanggal'),
        data.get('tipe_inspeksi'), data.get('inspector'), data.get('jabatan'),
        data.get('email_telp'), data.get('komponen'), elemen,
        data.get('wbs_id'), jenis_kerusakan, data.get('tingkat_kerusakan'),
        data.get('lokasi_chainase'), data.get('deskripsi'),
        severity, searability, probability, impact, nk, kondisi,
        data.get('catatan'), foto_path, status
    ))
    inspeksi_id = cur.lastrowid

    db.execute('''
        INSERT INTO risk_register (id_inspeksi, id_jembatan, wbs_id, elemen,
            jenis_kerusakan, probability, impact, severity, risk_score, risk_level,
            penanganan, prioritas, status)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
    ''', (
        inspeksi_id, data.get('id_jembatan'), data.get('wbs_id'), elemen,
        jenis_kerusakan, probability, impact, severity,
        risk_score, risk_level, penanganan_text, penanganan_code, 'Open'
    ))

    existing = db.execute("SELECT kondisi_global FROM jembatan WHERE id=?", (data.get('id_jembatan'),)).fetchone()
    if existing:
        current = existing['kondisi_global']
        kondisi_map = {'Baik': 0, 'Sedang': 1, 'Buruk': 2}
        nk_to_global = {0: 'Baik', 1: 'Baik', 2: 'Sedang', 3: 'Buruk', 4: 'Buruk'}
        new_global = nk_to_global[nk]
        if kondisi_map.get(new_global, 0) > kondisi_map.get(current, 0):
            db.execute("UPDATE jembatan SET kondisi_global=? WHERE id=?", (new_global, data.get('id_jembatan')))

    if owns_db:
        db.commit()
        db.close()

    reasoning = build_reasoning(
        elemen, jenis_kerusakan, severity, probability, impact,
        nk, risk_score, risk_level, kondisi, penanganan_text
    )

    bms_rec = None
    try:
        from bms_ai_engine import recommend_custom
        bms_rec = recommend_custom({
            'wbs_id': data.get('wbs_id') or 'WBS-2-1-1',
            'damage_type': jenis_kerusakan,
            'nk': nk,
            'is_emergency': nk >= 4 or (data.get('tipe_inspeksi') == 'Darurat'),
        })
    except Exception:
        bms_rec = None

    return {
        'success': True,
        'inspeksi_id': inspeksi_id,
        'nk': nk,
        'kondisi': kondisi,
        'risk_score': risk_score,
        'risk_level': risk_level,
        'penanganan': penanganan_text,
        'prioritas': penanganan_code,
        'reasoning': reasoning,
        'bms_recommendation': bms_rec,
    }


@inspeksi_bp.route('/api/inspeksi/list')
@login_required
def list_inspeksi():
    db = get_db()
    rows = db.execute(
        "SELECT i.*, j.nama as jembatan_nama FROM inspeksi i LEFT JOIN jembatan j ON i.id_jembatan=j.id ORDER BY i.created_at DESC LIMIT 50"
    ).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])


@inspeksi_bp.route('/api/jembatan/<jid>/elemen')
@login_required
def get_elemen(jid):
    bridges_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'bridge_elements.json')
    with open(bridges_path, encoding='utf-8') as f:
        bridges = json.load(f)
    bridge = next((b for b in bridges if b['id'] == jid), None)
    if not bridge:
        return jsonify([])
    return jsonify(bridge['elemen'])


@inspeksi_bp.route('/api/risk-register')
@login_required
def risk_register():
    db = get_db()
    rows = db.execute(
        "SELECT r.*, j.nama as jembatan_nama FROM risk_register r LEFT JOIN jembatan j ON r.id_jembatan=j.id ORDER BY r.risk_score DESC"
    ).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])
