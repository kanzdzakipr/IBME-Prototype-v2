from flask import Blueprint, render_template, jsonify, request, send_file
from database import get_db
from routes.dashboard import login_required
import json, os, io, secrets
from flask import session

pages_bp = Blueprint('pages', __name__)

BRIDGES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'bridge_elements.json')


def _bridges():
    with open(BRIDGES_PATH, encoding='utf-8') as f:
        return json.load(f)


# ── RISK REGISTER ──────────────────────────────────────────────
@pages_bp.route('/risk-register')
@login_required
def risk_register():
    db = get_db()
    rows = db.execute('''
        SELECT r.*, j.nama as jembatan_nama
        FROM risk_register r
        LEFT JOIN jembatan j ON r.id_jembatan = j.id
        ORDER BY r.risk_score DESC
    ''').fetchall()
    jembatan_list = db.execute("SELECT id, nama FROM jembatan ORDER BY nama").fetchall()

    stats = {
        'total': len(rows),
        'open': sum(1 for r in rows if r['status'] == 'Open'),
        'p1': sum(1 for r in rows if r['prioritas'] == 'P1'),
        'p2': sum(1 for r in rows if r['prioritas'] == 'P2'),
        'tinggi': sum(1 for r in rows if r['risk_level'] == 'Tinggi'),
    }
    db.close()
    return render_template('risk_register.html',
        risks=[dict(r) for r in rows],
        jembatan_list=jembatan_list,
        stats=stats)


@pages_bp.route('/api/risk-register/<int:rid>/status', methods=['POST'])
@login_required
def update_risk_status(rid):
    data = request.get_json() or {}
    new_status = data.get('status', 'Open')
    if new_status not in ('Open', 'In Progress', 'Resolved'):
        return jsonify({'error': 'Status tidak valid'}), 400
    db = get_db()
    db.execute("UPDATE risk_register SET status=? WHERE id=?", (new_status, rid))
    db.commit()
    db.close()
    return jsonify({'success': True})


# ── AI DECISION SUPPORT ────────────────────────────────────────
@pages_bp.route('/ai-decision')
@login_required
def ai_decision():
    session.setdefault('agent_csrf', secrets.token_urlsafe(32))
    db = get_db()
    risks = db.execute('''
        SELECT r.*, j.nama as jembatan_nama
        FROM risk_register r
        LEFT JOIN jembatan j ON r.id_jembatan = j.id
        ORDER BY r.risk_score DESC
    ''').fetchall()
    inspeksi = db.execute('''
        SELECT i.*, j.nama as jembatan_nama
        FROM inspeksi i
        LEFT JOIN jembatan j ON i.id_jembatan = j.id
        WHERE i.status != 'Draft'
        ORDER BY i.created_at DESC LIMIT 30
    ''').fetchall()
    jembatan_list = db.execute("SELECT id, nama FROM jembatan ORDER BY nama").fetchall()

    # Priority matrix data (probability vs impact quadrants)
    matrix = {'q1': [], 'q2': [], 'q3': [], 'q4': []}
    for r in risks:
        p, i = r['probability'] or 1, r['impact'] or 1
        if p >= 3 and i >= 3:   matrix['q1'].append(dict(r))   # High-High
        elif p >= 3:             matrix['q2'].append(dict(r))   # High-Low
        elif i >= 3:             matrix['q3'].append(dict(r))   # Low-High
        else:                    matrix['q4'].append(dict(r))   # Low-Low

    db.close()
    return render_template('ai_decision.html',
        risks=[dict(r) for r in risks],
        inspeksi=[dict(r) for r in inspeksi],
        jembatan_list=jembatan_list,
        matrix=matrix)


# ── LAPORAN ────────────────────────────────────────────────────
@pages_bp.route('/laporan')
@login_required
def laporan():
    db = get_db()
    jembatan_list = db.execute("SELECT * FROM jembatan ORDER BY nama").fetchall()
    db.close()
    return render_template('laporan.html', jembatan_list=[dict(j) for j in jembatan_list])


@pages_bp.route('/api/laporan/<jid>/export')
@login_required
def laporan_export(jid):
    """Export laporan inspeksi + risk register ke Excel (.xlsx)."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        return jsonify({'error': 'openpyxl belum terinstall. Jalankan: pip install openpyxl'}), 500

    db = get_db()
    bridge  = db.execute("SELECT * FROM jembatan WHERE id=?", (jid,)).fetchone()
    inspeksi_list = db.execute(
        "SELECT * FROM inspeksi WHERE id_jembatan=? AND status!='Draft' ORDER BY tanggal DESC", (jid,)
    ).fetchall()
    risks = db.execute(
        "SELECT * FROM risk_register WHERE id_jembatan=? ORDER BY risk_score DESC", (jid,)
    ).fetchall()
    db.close()

    if not bridge:
        return jsonify({'error': 'Jembatan tidak ditemukan'}), 404

    wb = openpyxl.Workbook()

    # Styles
    HDR_FILL  = PatternFill('solid', fgColor='07182F')
    HDR_FONT  = Font(bold=True, color='FFFFFF', size=10)
    TITLE_FONT= Font(bold=True, size=14, color='07182F')
    SUB_FONT  = Font(size=10, color='334155')
    CENTER    = Alignment(horizontal='center', vertical='center', wrap_text=True)
    LEFT      = Alignment(horizontal='left',  vertical='center', wrap_text=True)
    THIN      = Border(
        left=Side(style='thin', color='E2E8F0'), right=Side(style='thin', color='E2E8F0'),
        top=Side(style='thin', color='E2E8F0'), bottom=Side(style='thin', color='E2E8F0'),
    )
    FILLS = {
        'Baik':        PatternFill('solid', fgColor='DCFCE7'),
        'Rusak Ringan':PatternFill('solid', fgColor='DBEAFE'),
        'Rusak Sedang':PatternFill('solid', fgColor='FEF3C7'),
        'Rusak Berat': PatternFill('solid', fgColor='FEE2E2'),
        'Kritis':      PatternFill('solid', fgColor='7F1D1D'),
    }
    FONTS_NK = {
        'Baik':        Font(color='15803D', bold=True, size=9),
        'Rusak Ringan':Font(color='1D4ED8', bold=True, size=9),
        'Rusak Sedang':Font(color='B45309', bold=True, size=9),
        'Rusak Berat': Font(color='B91C1C', bold=True, size=9),
        'Kritis':      Font(color='FFFFFF', bold=True, size=9),
    }

    def set_hdr(ws, row, cols):
        for col_idx, val in enumerate(cols, 1):
            c = ws.cell(row=row, column=col_idx, value=val)
            c.font = HDR_FONT; c.fill = HDR_FILL; c.alignment = CENTER; c.border = THIN

    def auto_width(ws, min_w=10, max_w=40):
        for col in ws.columns:
            length = max(len(str(c.value or '')) for c in col)
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(length + 2, min_w), max_w)

    # ── Sheet 1: Ringkasan ──────────────────────────────────────
    ws1 = wb.active
    ws1.title = 'Ringkasan'
    ws1.row_dimensions[1].height = 30
    ws1.merge_cells('A1:F1')
    t = ws1['A1']
    t.value = f'LAPORAN INSPEKSI - {bridge["nama"].upper()}'
    t.font = TITLE_FONT; t.alignment = CENTER

    info = [
        ('ID Jembatan', bridge['id']),
        ('Nama', bridge['nama']),
        ('Lokasi', bridge['lokasi']),
        ('Panjang / Lebar', f'{bridge["panjang"]} m / {bridge["lebar"]} m'),
        ('Tahun Bangun', bridge['tahun_bangun']),
        ('Kondisi Global', bridge['kondisi_global']),
        ('Total Inspeksi', len(inspeksi_list)),
        ('Total Risiko', len(risks)),
    ]
    for i, (k, v) in enumerate(info, 3):
        ws1.cell(row=i, column=1, value=k).font = Font(bold=True, size=10)
        ws1.cell(row=i, column=2, value=str(v)).font = SUB_FONT

    # ── Sheet 2: Log Inspeksi ───────────────────────────────────
    ws2 = wb.create_sheet('Log Inspeksi')
    hdrs = ['No','Tanggal','Tipe','Elemen','WBS ID','Jenis Kerusakan','Severity','Probability','Impact',
            'NK','Kondisi','Risk Score','Risk Level','Inspector','Status']
    set_hdr(ws2, 1, hdrs)
    for i, r in enumerate(inspeksi_list, 2):
        vals = [i-1, r['tanggal'], r['tipe_inspeksi'], r['elemen'], r['wbs_id'],
                r['jenis_kerusakan'], r['severity'], r['probability'], r['impact'],
                r['nk'], r['kondisi'],
                (r['severity'] or 1)*(r['probability'] or 1)*(r['impact'] or 1),
                None, r['inspector'], r['status']]
        for j, v in enumerate(vals, 1):
            c = ws2.cell(row=i, column=j, value=v)
            c.alignment = LEFT; c.border = THIN
        cond_cell = ws2.cell(row=i, column=11)
        cond = r['kondisi'] or ''
        if cond in FILLS:
            cond_cell.fill  = FILLS[cond]
            cond_cell.font  = FONTS_NK[cond]
    auto_width(ws2)

    # ── Sheet 3: Risk Register ──────────────────────────────────
    ws3 = wb.create_sheet('Risk Register')
    hdrs3 = ['No','WBS ID','Elemen','Jenis Kerusakan','Severity','Probability','Impact',
             'Risk Score','Risk Level','Penanganan','Prioritas','Status']
    set_hdr(ws3, 1, hdrs3)
    LVL_FILL = {'Tinggi': PatternFill('solid',fgColor='FEE2E2'), 'Sedang': PatternFill('solid',fgColor='FEF3C7'), 'Rendah': PatternFill('solid',fgColor='DCFCE7')}
    LVL_FONT = {'Tinggi': Font(color='B91C1C',bold=True,size=9), 'Sedang': Font(color='B45309',bold=True,size=9), 'Rendah': Font(color='15803D',bold=True,size=9)}
    for i, r in enumerate(risks, 2):
        vals3 = [i-1, r['wbs_id'], r['elemen'], r['jenis_kerusakan'],
                 r['severity'], r['probability'], r['impact'],
                 round(r['risk_score']), r['risk_level'],
                 r['penanganan'], r['prioritas'], r['status']]
        for j, v in enumerate(vals3, 1):
            c = ws3.cell(row=i, column=j, value=v)
            c.alignment = LEFT; c.border = THIN
        lvl = r['risk_level'] or ''
        if lvl in LVL_FILL:
            lvl_cell = ws3.cell(row=i, column=8)
            lvl_cell.fill = LVL_FILL[lvl]; lvl_cell.font = LVL_FONT[lvl]
    auto_width(ws3)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    safe_name = bridge['nama'].replace(' ', '_')
    return send_file(
        buf,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'Laporan_{safe_name}.xlsx'
    )


@pages_bp.route('/api/laporan/<jid>')
@login_required
def laporan_data(jid):
    db = get_db()
    bridge = db.execute("SELECT * FROM jembatan WHERE id=?", (jid,)).fetchone()
    inspeksi_list = db.execute(
        "SELECT * FROM inspeksi WHERE id_jembatan=? AND status!='Draft' ORDER BY tanggal DESC",
        (jid,)).fetchall()
    risks = db.execute(
        "SELECT * FROM risk_register WHERE id_jembatan=? ORDER BY risk_score DESC",
        (jid,)).fetchall()
    db.close()

    bridges = _bridges()
    bridge_elem = next((b for b in bridges if b['id'] == jid), None)

    return jsonify({
        'bridge': dict(bridge) if bridge else None,
        'elemen': bridge_elem.get('elemen', []) if bridge_elem else [],
        'inspeksi': [dict(r) for r in inspeksi_list],
        'risks': [dict(r) for r in risks],
    })


# ── DRONE ROUTE ────────────────────────────────────────────────
@pages_bp.route('/drone-route')
@login_required
def drone_route():
    db = get_db()
    jembatan_list = db.execute("SELECT * FROM jembatan ORDER BY nama").fetchall()
    db.close()
    return render_template('drone_route.html',
        jembatan_list=[dict(j) for j in jembatan_list])


@pages_bp.route('/api/drone-route/generate', methods=['POST'])
@login_required
def generate_route():
    """Generate waypoints based on bridge geometry and UAV parameters."""
    data = request.get_json() or {}
    jid = data.get('jid')
    altitude = float(data.get('altitude', 30))
    speed = float(data.get('speed', 5))
    overlap = float(data.get('overlap', 70)) / 100
    sensor_fov = float(data.get('fov', 90))

    db = get_db()
    bridge = db.execute("SELECT * FROM jembatan WHERE id=?", (jid,)).fetchone()
    db.close()
    if not bridge:
        return jsonify({'error': 'Jembatan tidak ditemukan'}), 404

    import math
    lat, lng = bridge['lat'], bridge['lng']
    panjang = bridge['panjang'] or 100  # meters
    lebar = bridge['lebar'] or 9

    # Ground sampling distance & strip width from altitude + FOV
    gsd = altitude * math.tan(math.radians(sensor_fov / 2)) * 2
    strip_w = gsd * (1 - overlap)

    # Convert meters to degrees (~0.00001 deg = 1.1m at equator)
    deg_per_m = 1 / 111320
    strips = max(2, math.ceil(lebar / strip_w) + 2)

    waypoints = []
    strip_spacing = (lebar * deg_per_m) / max(strips - 1, 1)

    for i in range(strips):
        z_offset = -lebar / 2 * deg_per_m + i * strip_spacing
        if i % 2 == 0:
            waypoints.append({'lat': lat + z_offset, 'lng': lng - panjang / 2 * deg_per_m, 'alt': altitude, 'n': len(waypoints) + 1})
            waypoints.append({'lat': lat + z_offset, 'lng': lng + panjang / 2 * deg_per_m, 'alt': altitude, 'n': len(waypoints) + 1})
        else:
            waypoints.append({'lat': lat + z_offset, 'lng': lng + panjang / 2 * deg_per_m, 'alt': altitude, 'n': len(waypoints) + 1})
            waypoints.append({'lat': lat + z_offset, 'lng': lng - panjang / 2 * deg_per_m, 'alt': altitude, 'n': len(waypoints) + 1})

    # Total distance
    total_dist = 0
    for i in range(1, len(waypoints)):
        dlat = (waypoints[i]['lat'] - waypoints[i-1]['lat']) * 111320
        dlng = (waypoints[i]['lng'] - waypoints[i-1]['lng']) * 111320
        total_dist += math.sqrt(dlat**2 + dlng**2)

    flight_time = total_dist / speed  # seconds

    return jsonify({
        'waypoints': waypoints,
        'stats': {
            'total_dist': round(total_dist),
            'flight_time': round(flight_time),
            'strips': strips,
            'area': round(panjang * lebar),
            'gsd': round(gsd, 1),
        }
    })


# ── LASER SCANNER ──────────────────────────────────────────────
@pages_bp.route('/laser-scanner')
@login_required
def laser_scanner():
    db = get_db()
    jembatan_list = db.execute("SELECT * FROM jembatan ORDER BY nama").fetchall()
    db.close()
    return render_template('laser_scanner.html',
        jembatan_list=[dict(j) for j in jembatan_list])


@pages_bp.route('/api/laser-scanner/<jid>/scan')
@login_required
def scan_data(jid):
    """Return simulated TLS scan deviation data per element."""
    import random, hashlib
    db = get_db()
    insp_rows = db.execute(
        "SELECT wbs_id, nk FROM inspeksi WHERE id_jembatan=? AND status!='Draft' ORDER BY created_at DESC",
        (jid,)).fetchall()
    db.close()

    insp_map = {}
    for r in insp_rows:
        if r['wbs_id'] and r['wbs_id'] not in insp_map:
            insp_map[r['wbs_id']] = r['nk']

    bridges = _bridges()
    bridge = next((b for b in bridges if b['id'] == jid), None)
    if not bridge:
        return jsonify({'error': 'Not found'}), 404

    TOLERANCE = 5.0  # mm

    # Seed random per bridge for reproducibility
    seed = int(hashlib.md5(jid.encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)

    scan_results = []
    total_pts = 0
    anomalies = 0

    for el in bridge.get('elemen', []):
        nk = insp_map.get(el['wbs_id'], el['nk'])
        # Higher NK → higher deviation
        base_dev = nk * 3.5 + rng.uniform(0, 2)
        max_dev = base_dev + rng.uniform(0, nk * 2)
        pts = rng.randint(2000, 8000)
        anom = int(pts * (nk * 0.05 + rng.uniform(0, 0.03)))
        total_pts += pts
        anomalies += anom
        status = 'Kritis' if max_dev > 15 else 'Perhatian' if max_dev > TOLERANCE else 'Normal'
        scan_results.append({
            'wbs_id': el['wbs_id'],
            'nama': el['nama'],
            'nk': nk,
            'kondisi': el['kondisi'],
            'points': pts,
            'anomalies': anom,
            'avg_deviation': round(base_dev, 2),
            'max_deviation': round(max_dev, 2),
            'tolerance': TOLERANCE,
            'status': status,
        })

    scanned_area = sum(rng.randint(8, 80) for _ in bridge.get('elemen', []))

    return jsonify({
        'bridge': bridge['nama'],
        'results': scan_results,
        'summary': {
            'total_points': total_pts,
            'total_anomalies': anomalies,
            'scanned_area': scanned_area,
            'max_deviation': round(max(r['max_deviation'] for r in scan_results), 2) if scan_results else 0,
            'elements_normal': sum(1 for r in scan_results if r['status'] == 'Normal'),
            'elements_warning': sum(1 for r in scan_results if r['status'] == 'Perhatian'),
            'elements_critical': sum(1 for r in scan_results if r['status'] == 'Kritis'),
        }
    })
