import io
import json
import os
from flask import Blueprint, render_template, jsonify, request, send_file
from database import get_db
from routes.dashboard import login_required, role_required

portfolio_bp = Blueprint('portfolio', __name__)
BRIDGES_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'bridge_elements.json')


def _load_elements_map():
    if not os.path.exists(BRIDGES_PATH):
        return {}
    with open(BRIDGES_PATH, encoding='utf-8') as f:
        return {b['id']: b.get('elemen', []) for b in json.load(f)}


@portfolio_bp.route('/portfolio')
@login_required
def index():
    db = get_db()
    rows = [dict(r) for r in db.execute("SELECT * FROM jembatan ORDER BY id ASC").fetchall()]
    db.close()

    summary = {
        'total': len(rows),
        'darurat': sum(1 for r in rows if r.get('penanganan_darurat')),
        'rehab': sum(1 for r in rows if r.get('rehabilitasi')),
        'khusus': sum(1 for r in rows if r.get('pml_khusus')),
        'rutin': sum(1 for r in rows if r.get('pml_rutin')),
        'nk3': sum(1 for r in rows if (r.get('nilai_kondisi') or 0) >= 3),
        'nk2': sum(1 for r in rows if (r.get('nilai_kondisi') or 0) == 2),
        'verified': sum(1 for r in rows if r.get('status_bujt') == 'Terverifikasi'),
    }
    categories = sorted({r.get('kategori_aset') or 'Lainnya' for r in rows})
    return render_template('portfolio.html', bridges=rows, summary=summary, categories=categories)


@portfolio_bp.route('/api/portfolio')
@login_required
def api_list():
    db = get_db()
    rows = [dict(r) for r in db.execute("SELECT * FROM jembatan ORDER BY id ASC").fetchall()]
    db.close()
    return jsonify({'bridges': rows, 'total': len(rows)})


@portfolio_bp.route('/api/portfolio/<jid>')
@login_required
def api_detail(jid):
    db = get_db()
    bridge = db.execute("SELECT * FROM jembatan WHERE id=?", (jid,)).fetchone()
    if not bridge:
        db.close()
        return jsonify({'error': 'Aset jembatan tidak ditemukan'}), 404

    inspeksi = [dict(r) for r in db.execute(
        "SELECT * FROM inspeksi WHERE id_jembatan=? ORDER BY tanggal DESC LIMIT 15", (jid,)
    ).fetchall()]
    risks = [dict(r) for r in db.execute(
        "SELECT * FROM risk_register WHERE id_jembatan=? ORDER BY risk_score DESC LIMIT 15", (jid,)
    ).fetchall()]
    pemeliharaan = [dict(r) for r in db.execute(
        "SELECT * FROM pemeliharaan WHERE id_jembatan=? ORDER BY tanggal DESC LIMIT 10", (jid,)
    ).fetchall()]
    db.close()

    elemen = _load_elements_map().get(jid, [])
    return jsonify({
        'bridge': dict(bridge),
        'elemen': elemen,
        'inspeksi': inspeksi,
        'risks': risks,
        'pemeliharaan': pemeliharaan,
    })


@portfolio_bp.route('/api/portfolio/<jid>/status', methods=['POST'])
@role_required('inspector', 'admin')
def api_update_status(jid):
    data = request.get_json(silent=True) or {}
    new_status = data.get('status_bujt')
    if new_status not in ('Draft', 'Review', 'Terverifikasi'):
        return jsonify({'error': 'Status tidak valid (gunakan Draft, Review, atau Terverifikasi)'}), 400
    db = get_db()
    cur = db.execute("UPDATE jembatan SET status_bujt=? WHERE id=?", (new_status, jid))
    db.commit()
    db.close()
    if cur.rowcount == 0:
        return jsonify({'error': 'Aset tidak ditemukan'}), 404
    return jsonify({'success': True, 'id': jid, 'status_bujt': new_status})


@portfolio_bp.route('/api/portfolio/export')
@login_required
def export_portfolio():
    """Export seluruh matriks 75 aset jembatan BUJT ke Excel (.xlsx)."""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
    except ImportError:
        return jsonify({'error': 'openpyxl tidak terpasang'}), 500

    db = get_db()
    rows = [dict(r) for r in db.execute("SELECT * FROM jembatan ORDER BY id ASC").fetchall()]
    db.close()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Matriks Aset BUJT'

    hdr_fill = PatternFill('solid', fgColor='0B192C')
    hdr_font = Font(bold=True, color='FFFFFF', size=10)
    yes_fill = PatternFill('solid', fgColor='DCFCE7')
    emg_fill = PatternFill('solid', fgColor='FEE2E2')
    rehab_fill = PatternFill('solid', fgColor='FEF3C7')
    thin = Border(
        left=Side(style='thin', color='CBD5E1'), right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'), bottom=Side(style='thin', color='CBD5E1'),
    )
    center = Alignment(horizontal='center', vertical='center', wrap_text=True)
    left = Alignment(horizontal='left', vertical='center', wrap_text=True)

    ws.merge_cells('A1:N1')
    ws['A1'] = 'IBME 2.0 — REKAPITULASI INSPEKSI & PENANGANAN JEMBATAN KORIDOR TOL ALPHA (TERANONIMISASI)'
    ws['A1'].font = Font(bold=True, size=13, color='0B192C')
    ws['A1'].alignment = center
    ws.row_dimensions[1].height = 28

    headers = [
        'No', 'ID Aset', 'Nomor Aset', 'Nama Jembatan (Anonim)', 'Kategori', 'Ruas', 'STA / KM',
        'Tanggal Inspeksi', 'Pml Rutin / Periodik', 'Pml Khusus', 'Rehabilitasi / Penggantian',
        'Penanganan Darurat', 'Nilai Kondisi (NK)', 'Status'
    ]
    for col_idx, text in enumerate(headers, 1):
        cell = ws.cell(row=3, column=col_idx, value=text)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = center
        cell.border = thin
    ws.row_dimensions[3].height = 26

    for idx, r in enumerate(rows, 1):
        row_num = idx + 3
        vals = [
            idx, r['id'], r.get('nomor_aset') or '-', r['nama'], r.get('kategori_aset') or '-',
            r.get('ruas') or '-', r.get('sta_km') or '-', r.get('tanggal_inspeksi') or '-',
            'Ya' if r.get('pml_rutin') else 'Tidak',
            'Ya' if r.get('pml_khusus') else 'Tidak',
            'Ya' if r.get('rehabilitasi') else 'Tidak',
            'Ya' if r.get('penanganan_darurat') else 'Tidak',
            r.get('nilai_kondisi') if r.get('nilai_kondisi') is not None else '-',
            r.get('status_bujt') or 'Draft',
        ]
        for c_idx, val in enumerate(vals, 1):
            cell = ws.cell(row=row_num, column=c_idx, value=val)
            cell.border = thin
            cell.alignment = left if c_idx in (4, 5, 6) else center
            if c_idx == 12 and val == 'Ya':
                cell.fill = emg_fill
                cell.font = Font(bold=True, color='B91C1C')
            elif c_idx == 11 and val == 'Ya':
                cell.fill = rehab_fill
                cell.font = Font(bold=True, color='B45309')
            elif c_idx in (9, 10) and val == 'Ya':
                cell.fill = yes_fill
                cell.font = Font(bold=True, color='15803D')

    for col in ws.columns:
        max_len = max(len(str(c.value or '')) for c in col if c.row >= 3)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(max_len + 3, 10), 42)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(
        buf,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name='IBME_v2_Portofolio_75_Jembatan_BUJT_Anonim.xlsx'
    )
