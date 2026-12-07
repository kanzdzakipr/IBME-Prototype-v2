from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from database import get_db
import json, os

dashboard_bp = Blueprint('dashboard', __name__)

RADAR_DIMS = [
    {'label': 'Fondasi',          'wbs': ['WBS-1-1-1', 'WBS-1-1-2']},
    {'label': 'Pier & Abutment',  'wbs': ['WBS-1-2-1', 'WBS-1-3-2']},
    {'label': 'Gelagar',          'wbs': ['WBS-2-1-1', 'WBS-2-1-2']},
    {'label': 'Lantai & Permukaan', 'wbs': ['WBS-2-2-1', 'WBS-2-2-2', 'WBS-2-2-3']},
    {'label': 'Bearing & Siar Muai', 'wbs': ['WBS-2-3-1', 'WBS-2-4-1']},
    {'label': 'Perlengkapan',     'wbs': ['WBS-3-1-1']},
]


ROLE_LEVEL = {'viewer': 1, 'inspector': 2, 'admin': 3}

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated

def role_required(*roles):
    """Izinkan akses hanya untuk role tertentu atau lebih tinggi."""
    from functools import wraps
    min_level = min(ROLE_LEVEL.get(r, 99) for r in roles)
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                return redirect(url_for('auth.login'))
            user_level = ROLE_LEVEL.get(session.get('role', 'viewer'), 1)
            if user_level < min_level:
                from flask import abort
                abort(403)
            return f(*args, **kwargs)
        return decorated
    return decorator


@dashboard_bp.route('/dashboard')
@login_required
def index():
    db = get_db()
    total_jembatan = db.execute("SELECT COUNT(*) FROM jembatan").fetchone()[0]
    inspeksi_aktif = db.execute("SELECT COUNT(*) FROM inspeksi WHERE status != 'Draft'").fetchone()[0]
    risiko_tinggi = db.execute("SELECT COUNT(*) FROM risk_register WHERE risk_level='Tinggi' AND status='Open'").fetchone()[0]
    rekomendasi_ai = db.execute("SELECT COUNT(*) FROM risk_register WHERE status='Open'").fetchone()[0]

    kondisi_baik = db.execute("SELECT COUNT(*) FROM jembatan WHERE kondisi_global='Baik'").fetchone()[0]
    kondisi_sedang = db.execute("SELECT COUNT(*) FROM jembatan WHERE kondisi_global='Sedang'").fetchone()[0]
    kondisi_buruk = db.execute("SELECT COUNT(*) FROM jembatan WHERE kondisi_global='Buruk'").fetchone()[0]

    inspeksi_terbaru = db.execute(
        "SELECT i.*, j.nama as nama_jembatan FROM inspeksi i LEFT JOIN jembatan j ON i.id_jembatan=j.id ORDER BY i.created_at DESC LIMIT 5"
    ).fetchall()

    jembatan_list = [dict(r) for r in db.execute("SELECT * FROM jembatan").fetchall()]
    db.close()

    return render_template('dashboard.html',
        total_jembatan=total_jembatan,
        inspeksi_aktif=inspeksi_aktif,
        risiko_tinggi=risiko_tinggi,
        rekomendasi_ai=rekomendasi_ai,
        kondisi_baik=kondisi_baik,
        kondisi_sedang=kondisi_sedang,
        kondisi_buruk=kondisi_buruk,
        inspeksi_terbaru=inspeksi_terbaru,
        jembatan_list=jembatan_list
    )


@dashboard_bp.route('/api/dashboard/charts')
@login_required
def chart_data():
    """Real chart data: trend inspeksi, risk dist, NK dist, pemeliharaan status."""
    from datetime import datetime, timedelta
    db = get_db()

    # Trend inspeksi 6 bulan terakhir
    now = datetime.now()
    months, trend_counts = [], []
    for i in range(5, -1, -1):
        d = now.replace(day=1) - timedelta(days=i*28)
        ym = d.strftime('%Y-%m')
        label = d.strftime('%b %Y')
        count = db.execute(
            "SELECT COUNT(*) FROM inspeksi WHERE strftime('%Y-%m', tanggal)=? AND status!='Draft'", (ym,)
        ).fetchone()[0]
        months.append(label); trend_counts.append(count)

    # Risk level distribution
    risk_rows = db.execute(
        "SELECT risk_level, COUNT(*) as cnt FROM risk_register GROUP BY risk_level"
    ).fetchall()
    risk_dist = {'Tinggi': 0, 'Sedang': 0, 'Rendah': 0}
    for r in risk_rows:
        if r['risk_level'] in risk_dist:
            risk_dist[r['risk_level']] = r['cnt']

    # NK distribution (0–4)
    nk_rows = db.execute(
        "SELECT nk, COUNT(*) as cnt FROM inspeksi WHERE status!='Draft' GROUP BY nk ORDER BY nk"
    ).fetchall()
    nk_dist = {str(i): 0 for i in range(5)}
    for r in nk_rows:
        nk_dist[str(r['nk'])] = r['cnt']

    # Pemeliharaan status
    pem_rows = db.execute(
        "SELECT status_pekerjaan, COUNT(*) as cnt FROM pemeliharaan GROUP BY status_pekerjaan"
    ).fetchall()
    pem_status = {'Planned': 0, 'In Progress': 0, 'Selesai': 0}
    for r in pem_rows:
        if r['status_pekerjaan'] in pem_status:
            pem_status[r['status_pekerjaan']] = r['cnt']

    db.close()
    return jsonify({
        'trend': {'labels': months, 'data': trend_counts},
        'risk_dist': risk_dist,
        'nk_dist': nk_dist,
        'pem_status': pem_status,
    })


@dashboard_bp.route('/api/dashboard/radar')
@login_required
def radar_data():
    """Compute 6-dimension health scores for all or one bridge."""
    jid = request.args.get('jid')

    bridges_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'bridge_elements.json')
    with open(bridges_path, encoding='utf-8') as f:
        bridges = json.load(f)

    db = get_db()
    result = []

    for b in bridges:
        if jid and b['id'] != jid:
            continue

        # Latest inspeksi NK per wbs_id for this bridge
        rows = db.execute('''
            SELECT wbs_id, nk FROM inspeksi
            WHERE id_jembatan = ? AND status != 'Draft'
            ORDER BY created_at DESC
        ''', (b['id'],)).fetchall()

        insp_map = {}
        for r in rows:
            if r['wbs_id'] and r['wbs_id'] not in insp_map:
                insp_map[r['wbs_id']] = r['nk']

        # Fall back to static seed NK
        elem_map = {e['wbs_id']: e['nk'] for e in b.get('elemen', [])}

        scores = []
        for dim in RADAR_DIMS:
            nk_vals = [insp_map.get(w, elem_map.get(w, 0)) for w in dim['wbs']]
            avg_nk = sum(nk_vals) / len(nk_vals) if nk_vals else 0
            health = round((1 - avg_nk / 4) * 100, 1)
            scores.append(health)

        result.append({'id': b['id'], 'nama': b['nama'], 'scores': scores})

    db.close()
    return jsonify({'labels': [d['label'] for d in RADAR_DIMS], 'bridges': result})
