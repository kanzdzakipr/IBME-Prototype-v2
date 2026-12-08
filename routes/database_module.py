from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from database import get_db
from routes.dashboard import login_required
import json, os

db_module_bp = Blueprint('db_module', __name__)

@db_module_bp.route('/database')
@login_required
def index():
    db = get_db()
    docs = db.execute("SELECT * FROM documents ORDER BY kategori, tahun DESC").fetchall()
    db.close()

    wbs_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'wbs.json')
    with open(wbs_path, encoding='utf-8') as f:
        wbs_data = json.load(f)

    return render_template('database.html', docs=docs, wbs_data=json.dumps(wbs_data))

@db_module_bp.route('/api/documents/search')
@login_required
def search_docs():
    q = request.args.get('q', '').lower()
    kategori = request.args.get('kategori', '')
    db = get_db()
    if kategori:
        docs = db.execute(
            "SELECT * FROM documents WHERE kategori=? ORDER BY tahun DESC", (kategori,)
        ).fetchall()
    else:
        docs = db.execute("SELECT * FROM documents ORDER BY tahun DESC").fetchall()
    db.close()

    results = []
    for d in docs:
        if q in d['judul'].lower() or q in (d['deskripsi'] or '').lower() or q in (d['tags'] or '').lower():
            results.append({
                'id': d['id'], 'judul': d['judul'], 'kategori': d['kategori'],
                'sumber': d['sumber'], 'tahun': d['tahun'], 'deskripsi': d['deskripsi'],
                'url': d['url'], 'tags': json.loads(d['tags'] or '[]')
            })
    return jsonify(results)
