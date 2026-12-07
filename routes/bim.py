from flask import Blueprint, render_template, jsonify, request
from database import get_db
from routes.dashboard import login_required
import json, os

bim_bp = Blueprint('bim', __name__)

@bim_bp.route('/bim')
@login_required
def index():
    db = get_db()
    jembatan_list = db.execute(
        "SELECT id, nama, kategori_aset, tipe, panjang, lebar FROM jembatan ORDER BY id ASC"
    ).fetchall()
    db.close()
    bridges_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'bridge_elements.json')
    with open(bridges_path, encoding='utf-8') as f:
        bridges = json.load(f)
    return render_template('bim.html', jembatan_list=jembatan_list, bridges=json.dumps(bridges))

@bim_bp.route('/api/bim/<jid>/kondisi')
@login_required
def get_kondisi(jid):
    """Return kondisi elemen dari inspeksi terbaru per elemen"""
    db = get_db()
    # Ambil NK terbaru per wbs_id untuk jembatan ini
    rows = db.execute('''
        SELECT wbs_id, elemen, nk, kondisi, jenis_kerusakan, tanggal, deskripsi
        FROM inspeksi
        WHERE id_jembatan = ? AND status != 'Draft'
        ORDER BY created_at DESC
    ''', (jid,)).fetchall()
    db.close()

    # Deduplicate: ambil yang terbaru per wbs_id
    seen = {}
    for r in rows:
        if r['wbs_id'] and r['wbs_id'] not in seen:
            seen[r['wbs_id']] = dict(r)

    # Merge dengan data static
    bridges_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'bridge_elements.json')
    with open(bridges_path, encoding='utf-8') as f:
        bridges = json.load(f)
    bridge = next((b for b in bridges if b['id'] == jid), None)
    if not bridge:
        return jsonify([])

    result = []
    for el in bridge['elemen']:
        wid = el['wbs_id']
        inspeksi_data = seen.get(wid, {})
        result.append({
            'wbs_id': wid,
            'nama': el['nama'],
            'nk': inspeksi_data.get('nk', el['nk']),
            'kondisi': inspeksi_data.get('kondisi', el['kondisi']),
            'jenis_kerusakan': inspeksi_data.get('jenis_kerusakan', '-'),
            'tanggal': inspeksi_data.get('tanggal', '-'),
            'deskripsi': inspeksi_data.get('deskripsi', '-'),
            'dari_inspeksi': bool(inspeksi_data)
        })
    return jsonify(result)

@bim_bp.route('/api/bim/<jid>/riwayat/<wbs_id>')
@login_required
def riwayat_elemen(jid, wbs_id):
    db = get_db()
    rows = db.execute('''
        SELECT tanggal, tipe_inspeksi, nk, kondisi, jenis_kerusakan, deskripsi, inspector
        FROM inspeksi WHERE id_jembatan=? AND wbs_id=?
        ORDER BY tanggal DESC LIMIT 10
    ''', (jid, wbs_id)).fetchall()
    db.close()
    return jsonify([dict(r) for r in rows])
