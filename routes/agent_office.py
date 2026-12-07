"""Local Agent Office integrates the existing BrIMMS rules and copied database.

No language model or physical device is invoked. Approval records simulated
inspections in the working copy only, using the same storage as the legacy form.
"""
import json
import secrets
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from flask import Blueprint, render_template, request, session, jsonify
from database import get_db
from routes.dashboard import login_required, role_required
from routes.inspeksi import calc_nk, calc_risk, NK_MAP, PENANGANAN_MAP, build_reasoning, save_inspection

agent_office_bp = Blueprint('agent_office', __name__)
ROOT=Path(__file__).resolve().parents[1]

def now():
    return datetime.now(timezone.utc).isoformat()

def init_agent_office():
    with closing(get_db()) as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS agent_drafts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            creator_id INTEGER NOT NULL,
            id_jembatan TEXT NOT NULL,
            parent_id INTEGER,
            payload TEXT NOT NULL,
            assessment TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'PendingReview',
            inspeksi_id INTEGER,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS agent_decisions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            draft_id INTEGER NOT NULL,
            reviewer_id INTEGER NOT NULL,
            reviewer_name TEXT NOT NULL,
            decision TEXT NOT NULL,
            note TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        ''')

def bridges():
    return json.loads((ROOT/'data/bridge_elements.json').read_text(encoding='utf-8'))

def serialize(row):
    out=dict(row)
    out['payload']=json.loads(out['payload'])
    out['assessment']=json.loads(out['assessment'])
    return out

def authorized_post():
    expected=session.get('agent_csrf')
    supplied=request.headers.get('X-Agent-CSRF','')
    return isinstance(expected,str) and bool(supplied) and secrets.compare_digest(expected,supplied)

@agent_office_bp.route('/agent-office')
@login_required
def index():
    if not session.get('agent_csrf'):
        session['agent_csrf']=secrets.token_urlsafe(32)
    return render_template('agent_office.html', bridges=bridges(), agent_csrf=session['agent_csrf'])

@agent_office_bp.route('/api/agent-office/state/<jid>')
@login_required
def state(jid):
    db=get_db()
    try:
        bridge=db.execute('SELECT * FROM jembatan WHERE id=?',(jid,)).fetchone()
        if not bridge:
            return jsonify(error='Jembatan tidak ditemukan'),404
        drafts=[serialize(r) for r in db.execute('SELECT * FROM agent_drafts WHERE id_jembatan=? ORDER BY id DESC LIMIT 30',(jid,))]
        decisions=[dict(r) for r in db.execute('SELECT d.* FROM agent_decisions d JOIN agent_drafts a ON a.id=d.draft_id WHERE a.id_jembatan=? ORDER BY d.id DESC LIMIT 100',(jid,))]
        inspection_count=db.execute('SELECT COUNT(*) FROM inspeksi WHERE id_jembatan=?',(jid,)).fetchone()[0]
        risk_count=db.execute('SELECT COUNT(*) FROM risk_register WHERE id_jembatan=?',(jid,)).fetchone()[0]
        return jsonify(bridge=dict(bridge),drafts=drafts,decisions=decisions,inspection_count=inspection_count,risk_count=risk_count)
    finally:
        db.close()

@agent_office_bp.route('/api/agent-office/drafts',methods=['POST'])
@role_required('inspector','admin')
def create_draft():
    if not authorized_post():
        return jsonify(error='Sesi verifikasi tidak valid. Muat ulang halaman.'),403
    data=request.get_json(silent=True)
    if not isinstance(data,dict):
        return jsonify(error='Payload harus berupa objek JSON'),400
    bridge=next((b for b in bridges() if b['id']==data.get('id_jembatan')),None)
    element=next((e for e in bridge['elemen'] if e['wbs_id']==data.get('wbs_id')),None) if bridge else None
    if not element:
        return jsonify(error='Jembatan atau WBS tidak dikenal'),400
    try:
        params={k:data[k] for k in ('severity','probability','impact')}
        if any(type(v) is not int or v<1 or v>5 for v in params.values()):
            raise ValueError()
    except (KeyError,ValueError,TypeError):
        return jsonify(error='Severity, Probability, dan Impact wajib bilangan bulat 1–5'),400
    desc=data.get('deskripsi','')
    damage=data.get('jenis_kerusakan','')
    if not isinstance(desc,str) or not desc.strip() or len(desc)>4000:
        return jsonify(error='Isi keterangan bukti simulasi (maksimum 4000 karakter)'),400
    if damage not in ('Retak (Crack)','Spalling','Korosi Tulangan','Deformasi','Kebocoran','Kerusakan Siar Muai','Kerusakan Bearing','Drainase Tersumbat'):
        return jsonify(error='Jenis kerusakan tidak dikenal'),400
    parent=data.get('parent_id')
    if parent is not None and (type(parent) is not int or parent<1):
        return jsonify(error='Referensi draft tidak valid'),400
    s,p,i=params.values()
    nk=calc_nk(s,p,i);risk,level=calc_risk(s,p,i);priority,handling=PENANGANAN_MAP[nk]
    assessment=dict(nk=nk,kondisi=NK_MAP[nk],risk_score=risk,risk_level=level,prioritas=priority,penanganan=handling,
        reasoning=build_reasoning(element['nama'],damage,s,p,i,nk,risk,level,NK_MAP[nk],handling),engine='BrIMMS rule-based',mode='simulation')
    payload={**params,'id_jembatan':bridge['id'],'nama_jembatan':bridge['nama'],'wbs_id':element['wbs_id'],'elemen':element['nama'],
        'tanggal':datetime.now(timezone.utc).date().isoformat(),'tipe_inspeksi':'Simulasi Agent Lab','inspector':session.get('nama','Pemeriksa'),
        'jenis_kerusakan':damage,'deskripsi':'[SIMULASI AGENT LAB] '+desc.strip(),'catatan':'Data simulasi; tidak berasal dari inspeksi lapangan.','status':'Submitted'}
    db=get_db()
    try:
        db.execute('BEGIN IMMEDIATE')
        if parent:
            old=db.execute('SELECT * FROM agent_drafts WHERE id=?',(parent,)).fetchone()
            if not old or old['status']!='NeedsEvidence' or old['id_jembatan']!=bridge['id'] or json.loads(old['payload'])['wbs_id']!=element['wbs_id'] or (old['creator_id']!=session['user_id'] and session.get('role')!='admin'):
                return jsonify(error='Draft revisi harus berasal dari permintaan bukti untuk elemen yang sama'),409
            db.execute("UPDATE agent_drafts SET status='Revised' WHERE id=?",(parent,))
        cur=db.execute('INSERT INTO agent_drafts (creator_id,id_jembatan,parent_id,payload,assessment,created_at) VALUES (?,?,?,?,?,?)',
            (session['user_id'],bridge['id'],parent,json.dumps(payload,ensure_ascii=False),json.dumps(assessment,ensure_ascii=False),now()))
        db.commit()
        row=db.execute('SELECT * FROM agent_drafts WHERE id=?',(cur.lastrowid,)).fetchone()
        return jsonify(draft=serialize(row)),201
    finally:
        db.close()

@agent_office_bp.route('/api/agent-office/drafts/<int:did>/decision',methods=['POST'])
@role_required('inspector','admin')
def decision(did):
    if not authorized_post():
        return jsonify(error='Sesi verifikasi tidak valid'),403
    data=request.get_json(silent=True)
    if not isinstance(data,dict):
        return jsonify(error='Payload harus berupa objek JSON'),400
    action=data.get('decision');note=data.get('note','')
    if action not in ('approve','reject') or not isinstance(note,str) or not note.strip() or len(note)>4000:
        return jsonify(error='Pilih keputusan dan isi alasan (maksimum 4000 karakter)'),400
    db=get_db()
    try:
        db.execute('BEGIN IMMEDIATE')
        draft=db.execute('SELECT * FROM agent_drafts WHERE id=?',(did,)).fetchone()
        if not draft:
            return jsonify(error='Draft tidak ditemukan'),404
        if draft['status']!='PendingReview':
            return jsonify(error='Draft telah diputuskan; tidak boleh dicatat dua kali'),409
        result=None
        if action=='approve':
            payload=json.loads(draft['payload'])
            payload['catatan']+=' Verifikasi oleh '+session.get('nama','Pemeriksa')+': '+note.strip()
            result=save_inspection(payload,db=db)
        db.execute('INSERT INTO agent_decisions (draft_id,reviewer_id,reviewer_name,decision,note,created_at) VALUES (?,?,?,?,?,?)',
            (did,session['user_id'],session.get('nama','Pemeriksa'),action,note.strip(),now()))
        db.execute('UPDATE agent_drafts SET status=?,inspeksi_id=? WHERE id=?',
            ('Approved' if action=='approve' else 'NeedsEvidence',result['inspeksi_id'] if result else None,did))
        db.commit()
        return jsonify(success=True,status='Approved' if action=='approve' else 'NeedsEvidence',inspection=result)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
