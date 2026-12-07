import json,secrets
from pathlib import Path
from datetime import date
from contextlib import closing
from flask import Blueprint,render_template,request,session,jsonify,send_from_directory
from database import get_db
from routes.dashboard import login_required,role_required
from routes.agent_office import bridges,authorized_post,now
from evidence_engine import assessment,package,text,number,VERSION
bp=Blueprint('evidence_lab',__name__)
ROOT=Path(__file__).resolve().parents[1]

def library():return json.loads((ROOT/'data/evidence-library.json').read_text(encoding='utf-8'))

def init_evidence_lab():
    with closing(get_db()) as db:
        db.executescript('''CREATE TABLE IF NOT EXISTS evidence_assessments(id INTEGER PRIMARY KEY,creator_id INTEGER NOT NULL,jid TEXT NOT NULL,wbs_id TEXT NOT NULL,payload TEXT NOT NULL,result TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'PendingReview',reviewer_id INTEGER,reviewer TEXT,note TEXT,created_at TEXT NOT NULL,decided_at TEXT);
CREATE TABLE IF NOT EXISTS evidence_packages(id INTEGER PRIMARY KEY,assessment_id INTEGER NOT NULL,creator_id INTEGER NOT NULL,payload TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'PendingReview',reviewer_id INTEGER,reviewer TEXT,note TEXT,outcome TEXT,created_at TEXT NOT NULL,decided_at TEXT);
CREATE TABLE IF NOT EXISTS evidence_events(id INTEGER PRIMARY KEY,entity TEXT NOT NULL,entity_id INTEGER NOT NULL,actor_id INTEGER NOT NULL,action TEXT NOT NULL,note TEXT NOT NULL,created_at TEXT NOT NULL);''');db.commit()

def audit(db,kind,key,action,note):db.execute('INSERT INTO evidence_events(entity,entity_id,actor_id,action,note,created_at) VALUES(?,?,?,?,?,?)',(kind,key,session['user_id'],action,note,now()))
def serialize(r):
    d=dict(r)
    for key in ('payload','result','outcome'):
        if d.get(key):d[key]=json.loads(d[key])
    return d
def body():
    d=request.get_json(silent=True)
    if not isinstance(d,dict):raise ValueError('Payload tidak valid')
    return d

@bp.route('/evidence-lab')
@login_required
def index():
    session.setdefault('agent_csrf',secrets.token_urlsafe(32))
    return render_template('evidence_lab.html',bridges=bridges(),library=library())

@bp.route('/api/evidence-lab/library')
@login_required
def get_library():return jsonify(library())

@bp.route('/evidence-lab/reference/<key>')
@login_required
def reference(key):
    item=next((s for s in library()['sources'] if s['id']==key),None)
    if not item:return jsonify(error='Referensi tidak ditemukan'),404
    return send_from_directory(ROOT/'docs/reference',item['file'])

@bp.route('/api/evidence-lab/assessments')
@login_required
def listing():
    with closing(get_db()) as db:
        rows=db.execute('SELECT * FROM evidence_assessments WHERE jid=? ORDER BY id DESC LIMIT 100',(request.args.get('jid'),)).fetchall()
        packs=db.execute('SELECT p.* FROM evidence_packages p JOIN evidence_assessments a ON a.id=p.assessment_id WHERE a.jid=? ORDER BY p.id DESC LIMIT 100',(request.args.get('jid'),)).fetchall()
    return jsonify(assessments=[serialize(r) for r in rows],packages=[serialize(r) for r in packs])

@bp.route('/api/evidence-lab/assessments/<int:aid>')
@login_required
def get_assessment(aid):
    with closing(get_db()) as db:r=db.execute('SELECT * FROM evidence_assessments WHERE id=?',(aid,)).fetchone()
    if not r:return jsonify(error='Assessment tidak ditemukan'),404
    return jsonify(assessment=serialize(r))

@bp.route('/api/evidence-lab/assessments',methods=['POST'])
@role_required('admin','inspector')
def create_assessment():
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        d=body();b=next((b for b in bridges() if b['id']==d.get('jid')),None);e=next((e for e in b['elemen'] if e['wbs_id']==d.get('wbs_id')),None) if b else None
        if not e:raise ValueError('Jembatan / WBS tidak valid')
        result=assessment(d)
        observed=date.fromisoformat(d.get('observed',''))
        if not 2000<=observed.year<=2090:raise ValueError('Tanggal pengamatan tidak valid')
        if d.get('origin') not in ('field','replay','synthetic'):raise ValueError('Asal bukti wajib dipilih')
        if d['origin']=='field' and observed>date.today():raise ValueError('Pengamatan lapangan tidak boleh bertanggal masa depan')
        d={**d,'element':e['nama'],'observed':observed.isoformat(),'evidence_ref':text(d.get('evidence_ref'),'Referensi bukti',1000),'location':text(d.get('location'),'Lokasi elemen',500),'bim_guid':str(d.get('bim_guid',''))[:200],'level':number(d.get('level'),'Level elemen',4,5,True),'damage':text(d.get('damage'),'Jenis kerusakan',100),'mapping_confirmed':d.get('mapping_confirmed') is True,'version':VERSION,'source_hash':library()['sources'][0]['sha256']}
        if not d['mapping_confirmed']:raise ValueError('Konfirmasi lingkup elemen/WBS terlebih dahulu')
        for k in ('id','result','status','reviewer'):d.pop(k,None)
        parent=d.get('parent_id')
        with closing(get_db()) as db:
            db.execute('BEGIN IMMEDIATE')
            if parent is not None:
                old=db.execute('SELECT * FROM evidence_assessments WHERE id=?',(parent,)).fetchone()
                if not old or old['status']!='NeedsEvidence' or old['jid']!=b['id'] or old['wbs_id']!=e['wbs_id']:raise ValueError('Revisi harus merujuk assessment yang meminta bukti pada elemen sama')
            cur=db.execute('INSERT INTO evidence_assessments(creator_id,jid,wbs_id,payload,result,created_at) VALUES(?,?,?,?,?,?)',(session['user_id'],b['id'],e['wbs_id'],json.dumps(d,ensure_ascii=False),json.dumps(result,ensure_ascii=False),now()));aid=cur.lastrowid;audit(db,'assessment',aid,'create','Revisi #'+str(parent) if parent else 'Draft assessment');db.commit()
        return jsonify(id=aid,result=result),201
    except (ValueError,TypeError,OverflowError) as exc:return jsonify(error=str(exc)),400

def decide_row(db,table,key,d):
    r=db.execute('SELECT * FROM '+table+' WHERE id=?',(key,)).fetchone()
    if not r:raise ValueError('Record tidak ditemukan')
    if r['status']!='PendingReview':raise ValueError('Record sudah diputuskan')
    if d.get('decision') not in ('approve','reject'):raise ValueError('Keputusan tidak valid')
    note=text(d.get('note'),'Alasan keputusan')
    return r,note

@bp.route('/api/evidence-lab/assessments/<int:aid>/decision',methods=['POST'])
@role_required('admin','inspector')
def decide_assessment(aid):
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        d=body()
        with closing(get_db()) as db:
            db.execute('BEGIN IMMEDIATE');r,note=decide_row(db,'evidence_assessments',aid,d);p=json.loads(r['payload']);a=json.loads(r['result'])
            if d['decision']=='approve':
                if not a['evidence_sufficient']:raise ValueError('Bukti belum cukup: minta bukti tambahan lalu buat revisi')
                if p['origin']=='field' and r['creator_id']==session['user_id']:raise ValueError('Assessment lapangan memerlukan pemeriksa berbeda dari pembuat')
                if a['special_review'] and d.get('technical') is not True:raise ValueError('Konfirmasi kebutuhan evaluasi teknis khusus wajib diisi')
            status='Approved' if d['decision']=='approve' else 'NeedsEvidence'
            db.execute('UPDATE evidence_assessments SET status=?,reviewer_id=?,reviewer=?,note=?,decided_at=? WHERE id=?',(status,session['user_id'],session.get('nama'),note,now(),aid));audit(db,'assessment',aid,d['decision'],note);db.commit()
        return jsonify(status=status)
    except (ValueError,TypeError) as exc:return jsonify(error=str(exc)),400

@bp.route('/api/evidence-lab/packages',methods=['POST'])
@role_required('admin','inspector')
def create_package():
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        d=body()
        with closing(get_db()) as db:
            a=db.execute('SELECT * FROM evidence_assessments WHERE id=?',(d.get('assessment_id'),)).fetchone()
            if not a or a['status']!='Approved':raise ValueError('Paket memerlukan assessment disetujui')
            p=package(d,json.loads(a['result']));p.update(jid=a['jid'],wbs_id=a['wbs_id'],assessment_id=a['id'],origin=json.loads(a['payload'])['origin'])
            if p['start']<json.loads(a['payload'])['observed']:raise ValueError('Rencana tidak boleh mendahului pengamatan')
            cur=db.execute('INSERT INTO evidence_packages(assessment_id,creator_id,payload,created_at) VALUES(?,?,?,?)',(a['id'],session['user_id'],json.dumps(p,ensure_ascii=False),now()));pid=cur.lastrowid;audit(db,'package',pid,'create','Draft paket dengan dependensi dan kesiapan');db.commit()
        return jsonify(id=pid,payload=p),201
    except (ValueError,TypeError,OverflowError) as exc:return jsonify(error=str(exc)),400

@bp.route('/api/evidence-lab/packages/<int:pid>')
@login_required
def get_package(pid):
    with closing(get_db()) as db:r=db.execute('SELECT * FROM evidence_packages WHERE id=?',(pid,)).fetchone()
    if not r:return jsonify(error='Paket tidak ditemukan'),404
    return jsonify(package=serialize(r))

@bp.route('/api/evidence-lab/packages/<int:pid>/decision',methods=['POST'])
@role_required('admin','inspector')
def decide_package(pid):
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        d=body()
        with closing(get_db()) as db:
            db.execute('BEGIN IMMEDIATE');r,note=decide_row(db,'evidence_packages',pid,d);p=json.loads(r['payload']);a=db.execute('SELECT * FROM evidence_assessments WHERE id=?',(r['assessment_id'],)).fetchone()
            if d['decision']=='approve':
                if not p['ready']:raise ValueError('Metode, keselamatan, akses, sumber daya dan QA harus siap sebelum persetujuan')
                if not a or a['status']!='Approved':raise ValueError('Assessment acuan tidak disetujui')
                if p['origin']=='field' and r['creator_id']==session['user_id']:raise ValueError('Paket lapangan memerlukan pemeriksa berbeda')
            status='Approved' if d['decision']=='approve' else 'Rejected'
            db.execute('UPDATE evidence_packages SET status=?,reviewer_id=?,reviewer=?,note=?,decided_at=? WHERE id=?',(status,session['user_id'],session.get('nama'),note,now(),pid));audit(db,'package',pid,d['decision'],note);db.commit()
        return jsonify(status=status)
    except (ValueError,TypeError) as exc:return jsonify(error=str(exc)),400

@bp.route('/api/evidence-lab/packages/<int:pid>/outcome',methods=['POST'])
@role_required('admin','inspector')
def outcome(pid):
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        d=body();cost=number(d.get('actual_cost'),'Biaya aktual',0,1e12);start=date.fromisoformat(d.get('actual_start',''));end=date.fromisoformat(d.get('actual_end',''))
        if end<start:raise ValueError('Tanggal selesai mendahului mulai')
        if type(d.get('qa_passed'))!=bool:raise ValueError('Hasil QA wajib dipilih')
        evidence=text(d.get('evidence'),'Bukti hasil pekerjaan',1500);note=text(d.get('note'),'Catatan pembelajaran',2000)
        with closing(get_db()) as db:
            db.execute('BEGIN IMMEDIATE');r=db.execute('SELECT * FROM evidence_packages WHERE id=?',(pid,)).fetchone()
            if not r or r['status']!='Approved' or r['outcome']:raise ValueError('Paket belum disetujui atau hasil sudah tercatat')
            p=json.loads(r['payload']);a=db.execute('SELECT * FROM evidence_assessments WHERE id=?',(d.get('after_assessment_id'),)).fetchone()
            if not a or a['status']!='Approved' or a['id']==r['assessment_id'] or a['jid']!=p['jid'] or a['wbs_id']!=p['wbs_id']:raise ValueError('Pilih assessment ulang disetujui pada elemen yang sama')
            before=db.execute('SELECT payload FROM evidence_assessments WHERE id=?',(r['assessment_id'],)).fetchone()
            if not 2000<=start.year<=2090 or not 2000<=end.year<=2090 or start.isoformat()<json.loads(before['payload'])['observed']:raise ValueError('Tanggal aktual harus pada/setelah pengamatan awal')
            after=json.loads(a['payload'])
            if after['observed']<end.isoformat():raise ValueError('Pengamatan ulang harus pada/setelah pekerjaan selesai')
            if p['origin']=='field' and (end>date.today() or after['origin']!='field'):raise ValueError('Hasil lapangan memerlukan pengamatan lapangan dan tanggal aktual')
            o=dict(actual_cost=cost,actual_start=start.isoformat(),actual_end=end.isoformat(),actual_days=(end-start).days+1,qa_passed=d['qa_passed'],evidence=evidence,note=note,after_assessment_id=a['id'],after_nk=json.loads(a['result'])['nk'],origin=after['origin'] if p['origin']==after['origin'] else 'mixed',actor=session.get('nama'),recorded_at=now())
            db.execute('UPDATE evidence_packages SET outcome=?,status=? WHERE id=?',(json.dumps(o,ensure_ascii=False),'Completed',pid));audit(db,'package',pid,'outcome',note);db.commit()
        return jsonify(outcome=o)
    except (ValueError,TypeError,OverflowError) as exc:return jsonify(error=str(exc)),400

@bp.route('/api/evidence-lab/export')
@login_required
def export():
    with closing(get_db()) as db:
        aa=[serialize(r) for r in db.execute('SELECT * FROM evidence_assessments ORDER BY id')];pp=[serialize(r) for r in db.execute('SELECT * FROM evidence_packages ORDER BY id')];events=[dict(r) for r in db.execute('SELECT * FROM evidence_events ORDER BY id')]
    return jsonify(library=library(),assessments=aa,packages=pp,events=events,exported_at=now())
