from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from database import get_db
import json, os

dashboard_bp = Blueprint('dashboard', __name__)

RADAR_DIMS = [
    {'label': 'Fondasi',            'wbs': ['WBS-1-1-1', 'WBS-1-1-2']},
    {'label': 'Pier & Abutment',    'wbs': ['WBS-1-2-1', 'WBS-1-3-2']},
    {'label': 'Gelagar',            'wbs': ['WBS-2-1-1', 'WBS-2-1-2']},
    {'label': 'Lantai & Permukaan', 'wbs': ['WBS-2-2-1', 'WBS-2-2-2', 'WBS-2-2-3']},
    {'label': 'Bearing & Siar Muai','wbs': ['WBS-2-3-1', 'WBS-2-4-1']},
    {'label': 'Perlengkapan',       'wbs': ['WBS-3-1-1']},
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
    jembatan_list = [dict(r) for r in db.execute("SELECT * FROM jembatan ORDER BY id ASC").fetchall()]
    total_jembatan = len(jembatan_list)
    inspeksi_aktif = db.execute("SELECT COUNT(*) FROM inspeksi WHERE status != 'Draft'").fetchone()[0]
    risiko_tinggi = db.execute("SELECT COUNT(*) FROM risk_register WHERE risk_level='Tinggi' AND status='Open'").fetchone()[0]
    rekomendasi_ai = db.execute("SELECT COUNT(*) FROM risk_register WHERE status='Open'").fetchone()[0]

    kondisi_baik = sum(1 for j in jembatan_list if j.get('kondisi_global') == 'Baik')
    kondisi_sedang = sum(1 for j in jembatan_list if j.get('kondisi_global') == 'Sedang')
    kondisi_buruk = sum(1 for j in jembatan_list if j.get('kondisi_global') == 'Buruk')

    # Metrik Khusus BUJT v2.0
    darurat_count = sum(1 for j in jembatan_list if j.get('penanganan_darurat'))
    rehab_count = sum(1 for j in jembatan_list if j.get('rehabilitasi'))
    khusus_count = sum(1 for j in jembatan_list if j.get('pml_khusus'))
    rutin_count = sum(1 for j in jembatan_list if j.get('pml_rutin'))
    nk3_count = sum(1 for j in jembatan_list if (j.get('nilai_kondisi') or 0) >= 3)
    nk2_count = sum(1 for j in jembatan_list if (j.get('nilai_kondisi') or 0) == 2)

    avg_nk = (sum((j.get('nilai_kondisi') or 0) for j in jembatan_list) / total_jembatan) if total_jembatan else 0
    fleet_health = round(max(0.0, (1.0 - avg_nk / 4.0) * 100.0), 1)

    total_biaya = db.execute("SELECT COALESCE(SUM(biaya), 0) FROM pemeliharaan").fetchone()[0]
    paket_aktif = db.execute("SELECT COUNT(*) FROM pemeliharaan").fetchone()[0]

    # Priority Watchlist (Darurat + Rehabilitasi + NK 3)
    priority_bridges = sorted(
        [j for j in jembatan_list if j.get('penanganan_darurat') or j.get('rehabilitasi') or (j.get('nilai_kondisi') or 0) >= 3],
        key=lambda x: (-(x.get('penanganan_darurat') or 0), -(x.get('nilai_kondisi') or 0), -(x.get('rehabilitasi') or 0), x['id'])
    )[:10]

    inspeksi_terbaru = db.execute(
        "SELECT i.*, j.nama as nama_jembatan, j.sta_km FROM inspeksi i LEFT JOIN jembatan j ON i.id_jembatan=j.id ORDER BY i.tanggal DESC, i.id DESC LIMIT 8"
    ).fetchall()
    db.close()

    return render_template('dashboard.html',
        total_jembatan=total_jembatan,
        inspeksi_aktif=inspeksi_aktif,
        risiko_tinggi=risiko_tinggi,
        rekomendasi_ai=rekomendasi_ai,
        kondisi_baik=kondisi_baik,
        kondisi_sedang=kondisi_sedang,
        kondisi_buruk=kondisi_buruk,
        darurat_count=darurat_count,
        rehab_count=rehab_count,
        khusus_count=khusus_count,
        rutin_count=rutin_count,
        nk3_count=nk3_count,
        nk2_count=nk2_count,
        fleet_health=fleet_health,
        total_biaya=total_biaya,
        paket_aktif=paket_aktif,
        priority_bridges=priority_bridges,
        inspeksi_terbaru=inspeksi_terbaru,
        jembatan_list=jembatan_list
    )


@dashboard_bp.route('/api/dashboard/charts')
@login_required
def chart_data():
    """Real chart data: trend inspeksi, risk dist, NK dist, BUJT actions, kategori aset."""
    from datetime import datetime, timedelta
    db = get_db()

    # Trend inspeksi 6 bulan terakhir (berdasarkan data terbaru di DB agar selalu informatif)
    latest_row = db.execute("SELECT MAX(tanggal) FROM inspeksi WHERE status!='Draft'").fetchone()
    try:
        anchor = datetime.strptime(latest_row[0][:10], '%Y-%m-%d') if (latest_row and latest_row[0]) else datetime.now()
    except Exception:
        anchor = datetime.now()

    months, trend_counts = [], []
    y, m = anchor.year, anchor.month
    month_pairs = []
    for _ in range(6):
        month_pairs.append((y, m))
        m -= 1
        if m == 0:
            m = 12
            y -= 1
    month_pairs.reverse()

    for yy, mm in month_pairs:
        ym = f'{yy:04d}-{mm:02d}'
        label = datetime(yy, mm, 1).strftime('%b %Y')
        count = db.execute(
            "SELECT COUNT(*) FROM inspeksi WHERE substr(tanggal, 1, 7)=? AND status!='Draft'", (ym,)
        ).fetchone()[0]
        months.append(label)
        trend_counts.append(count)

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
        if str(r['nk']) in nk_dist:
            nk_dist[str(r['nk'])] = r['cnt']

    # BUJT action breakdown (75 aset)
    bujt_row = db.execute('''
        SELECT
            SUM(COALESCE(pml_rutin, 0)) as rutin,
            SUM(COALESCE(pml_khusus, 0)) as khusus,
            SUM(COALESCE(rehabilitasi, 0)) as rehab,
            SUM(COALESCE(penanganan_darurat, 0)) as darurat,
            SUM(CASE WHEN COALESCE(pml_rutin,0)=0 AND COALESCE(pml_khusus,0)=0 AND COALESCE(rehabilitasi,0)=0 AND COALESCE(penanganan_darurat,0)=0 THEN 1 ELSE 0 END) as monitor
        FROM jembatan
    ''').fetchone()
    bujt_actions = {
        'Pml Rutin / Periodik': bujt_row['rutin'] or 0,
        'Penanganan Darurat': bujt_row['darurat'] or 0,
        'Rehabilitasi / Ganti': bujt_row['rehab'] or 0,
        'Pml Khusus': bujt_row['khusus'] or 0,
        'Monitoring Berkala': bujt_row['monitor'] or 0,
    }

    # Asset category breakdown
    cat_rows = db.execute(
        "SELECT COALESCE(kategori_aset, 'Lainnya') as kat, COUNT(*) as cnt FROM jembatan GROUP BY kat ORDER BY cnt DESC"
    ).fetchall()
    categories = {r['kat']: r['cnt'] for r in cat_rows}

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
        'bujt_actions': bujt_actions,
        'categories': categories,
        'pem_status': pem_status,
    })


@dashboard_bp.route('/api/dashboard/radar')
@login_required
def radar_data():
    """Compute 6-dimension health scores for selected bridge + fleet average benchmark."""
    jid = request.args.get('jid')

    bridges_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'bridge_elements.json')
    with open(bridges_path, encoding='utf-8') as f:
        bridges = json.load(f)

    db = get_db()
    rows_all = db.execute('''
        SELECT id_jembatan, wbs_id, nk FROM inspeksi
        WHERE status != 'Draft'
        ORDER BY tanggal DESC, id DESC
    ''').fetchall()
    db.close()

    insp_by_bridge = {}
    for r in rows_all:
        bm = insp_by_bridge.setdefault(r['id_jembatan'], {})
        if r['wbs_id'] and r['wbs_id'] not in bm:
            bm[r['wbs_id']] = r['nk']

    def compute_scores(b):
        insp_map = insp_by_bridge.get(b['id'], {})
        elem_map = {e['wbs_id']: e['nk'] for e in b.get('elemen', [])}
        scores = []
        for dim in RADAR_DIMS:
            nk_vals = [insp_map.get(w, elem_map.get(w, 0)) for w in dim['wbs']]
            avg_nk = sum(nk_vals) / len(nk_vals) if nk_vals else 0
            scores.append(round((1 - avg_nk / 4) * 100, 1))
        return scores

    # Rata-rata koridor (benchmark 75 jembatan)
    all_scores = [compute_scores(b) for b in bridges]
    fleet_avg = [
        round(sum(sc[i] for sc in all_scores) / len(all_scores), 1)
        for i in range(len(RADAR_DIMS))
    ] if all_scores else [0] * len(RADAR_DIMS)

    target_bridges = [b for b in bridges if (not jid or b['id'] == jid)]
    if not target_bridges and bridges:
        target_bridges = [bridges[0]]

    result = [{'id': b['id'], 'nama': b['nama'], 'scores': compute_scores(b)} for b in target_bridges[:5]]
    return jsonify({
        'labels': [d['label'] for d in RADAR_DIMS],
        'bridges': result,
        'fleet_avg': fleet_avg,
    })
