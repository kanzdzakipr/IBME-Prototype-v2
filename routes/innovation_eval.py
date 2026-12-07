"""Counterbalanced workflow evaluation. No fabricated participant outcomes."""
import json,secrets,hashlib,statistics
from datetime import datetime,timezone
from contextlib import closing
from flask import Blueprint,render_template,request,session,jsonify
from database import get_db
from routes.dashboard import login_required,role_required
from routes.agent_office import authorized_post,now
from routes.evidence_lab import library
from evidence_engine import assessment,text,number
bp=Blueprint('innovation_eval',__name__)

def init_innovation_eval():
    with closing(get_db()) as db:
        db.executescript('''CREATE TABLE IF NOT EXISTS evaluation_protocols(id INTEGER PRIMARY KEY,creator_id INTEGER NOT NULL,payload TEXT NOT NULL,created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS evaluation_sessions(id INTEGER PRIMARY KEY,protocol_id INTEGER NOT NULL,creator_id INTEGER NOT NULL,alias TEXT NOT NULL,purpose TEXT NOT NULL,sequence TEXT NOT NULL,assignments TEXT NOT NULL,created_at TEXT NOT NULL,UNIQUE(protocol_id,alias));
CREATE TABLE IF NOT EXISTS evaluation_trials(id INTEGER PRIMARY KEY,session_id INTEGER NOT NULL,ordinal INTEGER NOT NULL,case_id TEXT NOT NULL,mode TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'Running',started_at TEXT NOT NULL,submitted_at TEXT,payload TEXT,elapsed_seconds REAL,events TEXT NOT NULL DEFAULT '[]',UNIQUE(session_id,ordinal));
CREATE TABLE IF NOT EXISTS evaluation_references(id INTEGER PRIMARY KEY,protocol_id INTEGER NOT NULL,case_id TEXT NOT NULL,reviewer_id INTEGER NOT NULL,payload TEXT NOT NULL,created_at TEXT NOT NULL,UNIQUE(protocol_id,case_id));
CREATE TABLE IF NOT EXISTS evaluation_ratings(id INTEGER PRIMARY KEY,trial_id INTEGER NOT NULL,reviewer_id INTEGER NOT NULL,payload TEXT NOT NULL,created_at TEXT NOT NULL,UNIQUE(trial_id,reviewer_id));''');db.commit()

def body():
    d=request.get_json(silent=True)
    if not isinstance(d,dict):raise ValueError('Payload tidak valid')
    return d
def read_protocol(db,pid):
    r=db.execute('SELECT * FROM evaluation_protocols WHERE id=?',(pid,)).fetchone()
    if not r:raise ValueError('Protokol tidak ditemukan')
    return r,json.loads(r['payload'])
def pilot_cases():
    common=dict(origin='synthetic',asset_type='bridge',observed='2026-01-01',level=4,structural=True,location='Bentang 1, contoh skenario',evidence_ref='Vignette tertulis; bukan hasil pemeriksaan lapangan',bim_guid='',evidence_sufficient=True,mapping_confirmed=True,unit='m²',damaged=30,total=100,damage='Retak (Crack)',criteria=dict(S=0,R=1,F=0,P=1),reasons=dict(S='Tidak ada indikasi struktur berbahaya pada bukti kasus',R='Pakar skenario menyatakan kerusakan parah',K='Area rusak 30 dari 100 m²',F='Elemen masih berfungsi',P='Ada pengaruh pada elemen lain menurut bukti kasus'),quantity=12,rate=1200000,mobilization=2000000,contingency=10,productivity=3,price_source='Harga contoh yang sama untuk kedua workflow')
    second={**common,'structural':False,'damaged':20,'total':100,'damage':'Drainase Tersumbat','criteria':dict(S=0,R=0,F=1,P=0),'reasons':dict(S='Tidak berbahaya berdasarkan bukti kasus',R='Kerusakan ringan',K='Area rusak 20 dari 100 m²',F='Elemen tidak berfungsi',P='Tidak berpengaruh pada elemen lain'),'quantity':8,'rate':400000,'productivity':2,'mobilization':1000000,'contingency':10}
    return [dict(id='PILOT-A',title='Kasus A · Gelagar struktural',wbs_id='WBS-2-1-1',facts=common),dict(id='PILOT-B',title='Kasus B · Drainase nonstruktural',wbs_id='PILOT-DRAINASE (belum dipadankan)',facts=second)]

@bp.route('/innovation-evaluation')
@login_required
def index():
    session.setdefault('agent_csrf',secrets.token_urlsafe(32))
    return render_template('innovation_evaluation.html')

@bp.route('/api/innovation-evaluation/protocols')
@login_required
def protocols():
    with closing(get_db()) as db:rows=db.execute('SELECT * FROM evaluation_protocols ORDER BY id DESC LIMIT 50').fetchall()
    return jsonify(protocols=[{**dict(r),'payload':json.loads(r['payload'])} for r in rows])

@bp.route('/api/innovation-evaluation/protocols',methods=['POST'])
@role_required('admin','inspector')
def create_protocol():
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        d=body();name=text(d.get('name'),'Nama protokol',150);hypothesis=text(d.get('hypothesis'),'Pertanyaan pembuktian',1000)
        ids=d.get('assessment_ids',[])
        if not isinstance(ids,list) or (ids and (len(ids)!=2 or len(set(ids))!=2)):raise ValueError('Gunakan tepat dua assessment berbeda atau dua kasus pilot')
        with closing(get_db()) as db:
            cases=[]
            for aid in ids:
                a=db.execute('SELECT * FROM evidence_assessments WHERE id=?',(aid,)).fetchone()
                if not a or a['status']!='Approved':raise ValueError('Kasus harus memakai assessment disetujui')
                f=json.loads(a['payload']);f.update(quantity=number(d.get('quantity',12),'Volume acuan',.001,1e6),rate=number(d.get('rate',1200000),'Harga acuan',0,1e12),mobilization=number(d.get('mobilization',2000000),'Mobilisasi',0,1e12),contingency=number(d.get('contingency',10),'Cadangan',0,100),productivity=number(d.get('productivity',3),'Produktivitas',.001,1e6),price_source=text(d.get('price_source','Asumsi harga pilot; perlu diganti sesuai sumber penelitian'),'Sumber harga',500))
                cases.append(dict(id='ASSESS-'+str(aid),assessment_id=aid,title=f['element']+' · assessment #'+str(aid),wbs_id=a['wbs_id'],facts=f))
            p=dict(name=name,hypothesis=hypothesis,cases=cases or pilot_cases(),version='IBME-Eval-0.5',source_hash=library()['sources'][0]['sha256'],design='Kasus A dan B masing-masing dikerjakan manual dan IBME; urutan AB/BA diseimbangkan, kasus diselingi. Ukur efek latihan/periode; estimasi deskriptif belum membuktikan kausalitas.',baseline_tools=text(d.get('baseline_tools','Pedoman + formulir manual; tanpa dukungan IBME'),'Perangkat baseline',1000),before='Workflow saat ini dengan pedoman, bukti dan parameter harga yang sama; alat baseline dibekukan dalam protokol',after='Proses IBME dengan kalkulasi, referensi dan dukungan keputusan; keputusan akhir tetap pengguna',metrics=['Waktu dinding server','Waktu aktif browser (laporan klien)','Kesesuaian NK terhadap acuan pakar independen','Kesalahan estimasi terhadap acuan pakar','Kualitas keputusan dan keterlacakan melalui penilaian buta','Permintaan bukti dan revisi yang dicatat'],limitations='Kasus sintetis dapat menguji proses kerja, bukan keandalan struktur nyata atau penghematan biaya aktual. Dataset peserta dan penilaian pakar harus dikumpulkan; demo otomatis tidak menjadi peserta penelitian.')
            cur=db.execute('INSERT INTO evaluation_protocols(creator_id,payload,created_at) VALUES(?,?,?)',(session['user_id'],json.dumps(p,ensure_ascii=False),now()));db.commit();pid=cur.lastrowid
        return jsonify(id=pid,payload=p),201
    except (ValueError,TypeError,OverflowError) as exc:return jsonify(error=str(exc)),400

@bp.route('/api/innovation-evaluation/protocols/<int:pid>/reference',methods=['POST'])
@role_required('admin','inspector')
def reference(pid):
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        d=body()
        with closing(get_db()) as db:
            db.execute('BEGIN IMMEDIATE');r,p=read_protocol(db,pid)
            if db.execute('SELECT 1 FROM evaluation_sessions WHERE protocol_id=?',(pid,)).fetchone():raise ValueError('Acuan dikunci setelah sesi dimulai; buat protokol baru untuk mengubah acuan')
            if d.get('case_id') not in [c['id'] for c in p['cases']]:raise ValueError('Kasus tidak valid')
            ref=dict(nk=number(d.get('nk'),'NK acuan',0,5,True),cost=number(d.get('cost'),'Biaya acuan',0,1e12),days=number(d.get('days'),'Durasi acuan',1,365,True),action=d.get('action'),basis=text(d.get('basis'),'Dasar penilaian pakar',2000),expertise=text(d.get('expertise'),'Kompetensi penilai',500),reviewer=session.get('nama'),independent=session['user_id']!=r['creator_id'])
            if ref['action'] not in ('routine','special','rehab'):raise ValueError('Tindakan acuan tidak valid')
            if db.execute('SELECT 1 FROM evaluation_references WHERE protocol_id=? AND case_id=?',(pid,d['case_id'])).fetchone():raise ValueError('Acuan sudah dicatat; buat protokol baru untuk revisi')
            db.execute('INSERT INTO evaluation_references(protocol_id,case_id,reviewer_id,payload,created_at) VALUES(?,?,?,?,?)',(pid,d['case_id'],session['user_id'],json.dumps(ref,ensure_ascii=False),now()));db.commit()
        return jsonify(reference=ref),201
    except (ValueError,TypeError) as exc:return jsonify(error=str(exc)),400

@bp.route('/api/innovation-evaluation/protocols/<int:pid>/sessions',methods=['POST'])
@role_required('admin','inspector')
def create_session(pid):
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        d=body();alias=text(d.get('alias'),'Kode peserta anonim',50)
        if d.get('consent') is not True:raise ValueError('Persetujuan partisipasi perlu dicatat')
        if d.get('purpose') not in ('instrument','user_test'):raise ValueError('Tujuan sesi tidak valid')
        with closing(get_db()) as db:
            db.execute('BEGIN IMMEDIATE');r,p=read_protocol(db,pid)
            if db.execute('SELECT 1 FROM evaluation_sessions WHERE protocol_id=? AND alias=?',(pid,alias)).fetchone():raise ValueError('Kode peserta sudah digunakan pada protokol ini')
            counts=dict(db.execute('SELECT sequence,COUNT(*) FROM evaluation_sessions WHERE protocol_id=? AND purpose=? GROUP BY sequence',(pid,d['purpose'])).fetchall())
            seq='AB' if counts.get('AB',0)<=counts.get('BA',0) else 'BA'
            a,b=p['cases'];modes=['manual','ibme','ibme','manual'] if seq=='AB' else ['ibme','manual','manual','ibme']
            assignments=[dict(case_id=c['id'],mode=modes[i],ordinal=i) for i,c in enumerate([a,b,a,b])]
            cur=db.execute('INSERT INTO evaluation_sessions(protocol_id,creator_id,alias,purpose,sequence,assignments,created_at) VALUES(?,?,?,?,?,?,?)',(pid,session['user_id'],alias,d['purpose'],seq,json.dumps(assignments),now()));sid=cur.lastrowid;db.commit()
        return jsonify(id=sid,sequence=seq,assignments=assignments),201
    except (ValueError,TypeError) as exc:return jsonify(error=str(exc)),400

@bp.route('/api/innovation-evaluation/sessions/<int:sid>')
@login_required
def session_state(sid):
    with closing(get_db()) as db:
        r=db.execute('SELECT * FROM evaluation_sessions WHERE id=?',(sid,)).fetchone()
        if not r:return jsonify(error='Sesi tidak ditemukan'),404
        _,p=read_protocol(db,r['protocol_id']);trials=[{**dict(t),'payload':json.loads(t['payload']) if t['payload'] else None,'events':json.loads(t['events'])} for t in db.execute('SELECT * FROM evaluation_trials WHERE session_id=? ORDER BY ordinal',(sid,))]
    return jsonify(session={**dict(r),'assignments':json.loads(r['assignments'])},protocol=p,trials=trials)

@bp.route('/api/innovation-evaluation/sessions/<int:sid>/start',methods=['POST'])
@role_required('admin','inspector')
def start_trial(sid):
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        with closing(get_db()) as db:
            db.execute('BEGIN IMMEDIATE');r=db.execute('SELECT * FROM evaluation_sessions WHERE id=?',(sid,)).fetchone()
            if not r or r['creator_id']!=session['user_id']:raise ValueError('Sesi tidak ditemukan atau dibuat oleh akun lain')
            running=db.execute("SELECT * FROM evaluation_trials WHERE session_id=? AND status='Running'",(sid,)).fetchone()
            if running:return jsonify(id=running['id'],ordinal=running['ordinal'],started_at=running['started_at'])
            ordinal=db.execute('SELECT COUNT(*) FROM evaluation_trials WHERE session_id=?',(sid,)).fetchone()[0];aa=json.loads(r['assignments'])
            if ordinal>=len(aa):raise ValueError('Seluruh tugas sesi selesai')
            a=aa[ordinal];stamp=now();cur=db.execute('INSERT INTO evaluation_trials(session_id,ordinal,case_id,mode,started_at) VALUES(?,?,?,?,?)',(sid,ordinal,a['case_id'],a['mode'],stamp));db.commit()
        return jsonify(id=cur.lastrowid,ordinal=ordinal,started_at=stamp),201
    except ValueError as exc:return jsonify(error=str(exc)),400

@bp.route('/api/innovation-evaluation/trials/<int:tid>/event',methods=['POST'])
@role_required('admin','inspector')
def trial_event(tid):
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        d=body()
        if d.get('kind') not in ('reference_open','support_used','request_evidence','revision','hidden','visible'):raise ValueError('Jenis kejadian tidak valid')
        with closing(get_db()) as db:
            db.execute('BEGIN IMMEDIATE');r=db.execute('SELECT t.*,s.creator_id FROM evaluation_trials t JOIN evaluation_sessions s ON s.id=t.session_id WHERE t.id=?',(tid,)).fetchone()
            if not r or r['status']!='Running' or r['creator_id']!=session['user_id']:raise ValueError('Tugas tidak aktif atau milik akun lain')
            events=json.loads(r['events'])
            if len(events)>=200:raise ValueError('Batas catatan kejadian tercapai')
            events.append(dict(kind=d['kind'],note=str(d.get('note',''))[:500],at=now()));db.execute('UPDATE evaluation_trials SET events=? WHERE id=?',(json.dumps(events),tid));db.commit()
        return jsonify(recorded=True)
    except (ValueError,TypeError) as exc:return jsonify(error=str(exc)),400

@bp.route('/api/innovation-evaluation/trials/<int:tid>/support')
@login_required
def support(tid):
    with closing(get_db()) as db:
        r=db.execute('SELECT t.*,s.protocol_id,s.creator_id FROM evaluation_trials t JOIN evaluation_sessions s ON s.id=t.session_id WHERE t.id=?',(tid,)).fetchone()
        if not r:return jsonify(error='Tugas tidak ditemukan'),404
        if r['mode']!='ibme' or r['status']!='Running' or r['creator_id']!=session['user_id']:return jsonify(error='Dukungan tersedia pada tugas IBME yang aktif'),403
        _,p=read_protocol(db,r['protocol_id']);c=next(c for c in p['cases'] if c['id']==r['case_id']);f=c['facts'];a=assessment(f)
    total=round((f['quantity']*f['rate']+f['mobilization'])*(1+f['contingency']/100),2)
    return jsonify(assessment=a,estimated_cost=total,work_days=__import__('math').ceil(f['quantity']/f['productivity']),total_days=__import__('math').ceil(f['quantity']/f['productivity'])+2,note='Contoh kalender 1 verifikasi + pekerjaan + 1 QA; kesesuaian metode dan durasi harus ditinjau.')

@bp.route('/api/innovation-evaluation/trials/<int:tid>/submit',methods=['POST'])
@role_required('admin','inspector')
def submit(tid):
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        d=body();answer=dict(nk=number(d.get('nk'),'NK keputusan',0,5,True),action=d.get('action'),cost=number(d.get('cost'),'Estimasi biaya',0,1e12),days=number(d.get('days'),'Durasi',1,365,True),reason=text(d.get('reason'),'Alasan keputusan',3000),evidence=text(d.get('evidence'),'Rujukan bukti',1500),safety=text(d.get('safety'),'Prasyarat keselamatan',1500),qa=text(d.get('qa'),'Kriteria QA',1500),confidence=number(d.get('confidence'),'Keyakinan',1,5,True))
        if answer['action'] not in ('routine','special','rehab'):raise ValueError('Tindakan tidak valid')
        with closing(get_db()) as db:
            db.execute('BEGIN IMMEDIATE');r=db.execute('SELECT t.*,s.creator_id FROM evaluation_trials t JOIN evaluation_sessions s ON s.id=t.session_id WHERE t.id=?',(tid,)).fetchone()
            if not r or r['status']!='Running' or r['creator_id']!=session['user_id']:raise ValueError('Tugas sudah selesai atau milik akun lain')
            elapsed=(datetime.now(timezone.utc)-datetime.fromisoformat(r['started_at'])).total_seconds()
            answer['active_seconds_client']=number(d.get('active_seconds_client',0),'Waktu aktif browser',0,elapsed+5)
            db.execute("UPDATE evaluation_trials SET status='Submitted',submitted_at=?,payload=?,elapsed_seconds=? WHERE id=?",(now(),json.dumps(answer,ensure_ascii=False),elapsed,tid));db.commit()
        return jsonify(submitted=True,elapsed_seconds=elapsed)
    except (ValueError,TypeError,OverflowError) as exc:return jsonify(error=str(exc)),400

@bp.route('/api/innovation-evaluation/protocols/<int:pid>/blind')
@role_required('admin','inspector')
def blind(pid):
    with closing(get_db()) as db:
        _,p=read_protocol(db,pid);rows=db.execute("SELECT t.* FROM evaluation_trials t JOIN evaluation_sessions s ON s.id=t.session_id WHERE s.protocol_id=? AND t.status='Submitted' ORDER BY t.id",(pid,)).fetchall()
        out=[]
        for r in rows:
            token=hashlib.sha256(f'blind:{pid}:{r["id"]}'.encode()).hexdigest()[:10]
            ratings=[json.loads(x['payload']) for x in db.execute('SELECT payload FROM evaluation_ratings WHERE trial_id=? AND reviewer_id=?',(r['id'],session['user_id']))]
            out.append(dict(trial_id=r['id'],blind_code=token,case=next(c for c in p['cases'] if c['id']==r['case_id']),answer=json.loads(r['payload']),ratings=ratings))
    # Hide timing and self-confidence from the rater; no mode/participant/order labels.
    for item in out:
        item['answer'].pop('active_seconds_client',None);item['answer'].pop('confidence',None)
    return jsonify(trials=sorted(out,key=lambda t:t['blind_code']))

@bp.route('/api/innovation-evaluation/trials/<int:tid>/rating',methods=['POST'])
@role_required('admin','inspector')
def rating(tid):
    if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
    try:
        d=body();p={k:number(d.get(k),k,1,5,True) for k in ('quality','traceability','feasibility')};p.update(note=text(d.get('note'),'Alasan penilaian',2000),expertise=text(d.get('expertise'),'Kompetensi penilai',500))
        with closing(get_db()) as db:
            r=db.execute("SELECT t.*,s.creator_id,s.protocol_id FROM evaluation_trials t JOIN evaluation_sessions s ON s.id=t.session_id WHERE t.id=? AND t.status='Submitted'",(tid,)).fetchone()
            if not r:raise ValueError('Tugas belum selesai')
            p['independent']=session['user_id']!=r['creator_id'];p['reviewer']=session.get('nama')
            if db.execute('SELECT 1 FROM evaluation_ratings WHERE trial_id=? AND reviewer_id=?',(tid,session['user_id'])).fetchone():raise ValueError('Penilai sudah memberi skor pada tugas ini')
            db.execute('INSERT INTO evaluation_ratings(trial_id,reviewer_id,payload,created_at) VALUES(?,?,?,?)',(tid,session['user_id'],json.dumps(p,ensure_ascii=False),now()));db.commit()
        return jsonify(rating=p),201
    except (ValueError,TypeError) as exc:return jsonify(error=str(exc)),400

def report(db,pid):
    r,p=read_protocol(db,pid);sessions=[dict(s) for s in db.execute('SELECT * FROM evaluation_sessions WHERE protocol_id=?',(pid,))]
    refs={x['case_id']:json.loads(x['payload']) for x in db.execute('SELECT * FROM evaluation_references WHERE protocol_id=?',(pid,))}
    trials=[dict(t) for t in db.execute('SELECT t.*,s.alias,s.purpose,s.sequence FROM evaluation_trials t JOIN evaluation_sessions s ON s.id=t.session_id WHERE s.protocol_id=? ORDER BY t.id',(pid,))]
    for t in trials:
        t['payload']=json.loads(t['payload']) if t['payload'] else None;t['events']=json.loads(t['events']);t['ratings']=[json.loads(x['payload']) for x in db.execute('SELECT payload FROM evaluation_ratings WHERE trial_id=?',(t['id'],))]
    pairs=[]
    for ss in sessions:
        if ss['purpose']!='user_test':continue
        for c in p['cases']:
            tt=[t for t in trials if t['session_id']==ss['id'] and t['case_id']==c['id'] and t['status']=='Submitted'];a=next((t for t in tt if t['mode']=='manual'),None);b=next((t for t in tt if t['mode']=='ibme'),None)
            if not a or not b:continue
            ref=refs.get(c['id']);independent=ref and ref['independent']
            pair=dict(alias=ss['alias'],case_id=c['id'],sequence=ss['sequence'],before_seconds=a['elapsed_seconds'],after_seconds=b['elapsed_seconds'],delta_seconds=b['elapsed_seconds']-a['elapsed_seconds'],before_nk=a['payload']['nk'],after_nk=b['payload']['nk'],reference_available=bool(independent))
            if independent:
                pair.update(nk_correct_before=a['payload']['nk']==ref['nk'],nk_correct_after=b['payload']['nk']==ref['nk'],action_correct_before=a['payload']['action']==ref['action'],action_correct_after=b['payload']['action']==ref['action'],cost_error_before=abs(a['payload']['cost']-ref['cost']),cost_error_after=abs(b['payload']['cost']-ref['cost']),days_error_before=abs(a['payload']['days']-ref['days']),days_error_after=abs(b['payload']['days']-ref['days']))
            for metric in ('quality','traceability','feasibility'):
                av=[v[metric] for v in a['ratings'] if v['independent']];bv=[v[metric] for v in b['ratings'] if v['independent']]
                pair[metric+'_before']=statistics.mean(av) if av else None;pair[metric+'_after']=statistics.mean(bv) if bv else None
            pairs.append(pair)
    participant_deltas=[dict(alias=alias,mean_delta_seconds=statistics.mean(x['delta_seconds'] for x in pairs if x['alias']==alias)) for alias in sorted(set(x['alias'] for x in pairs))]
    summary=dict(user_sessions=sum(s['purpose']=='user_test' for s in sessions),instrument_sessions=sum(s['purpose']=='instrument' for s in sessions),completed_pairs=len(pairs),participants_with_pairs=len(set(p['alias'] for p in pairs)),median_delta_seconds=statistics.median([p['delta_seconds'] for p in pairs]) if pairs else None,independent_reference_pairs=sum(p['reference_available'] for p in pairs),interpretation='Delta = IBME − manual; negatif berarti waktu lebih singkat. Pasangan kasus berulang dalam peserta bukan sampel independen. Laporkan efek periode/latihan dan variasi antar peserta; belum ada klaim signifikan/kausal atau penghematan biaya aktual.')
    summary['median_participant_delta_seconds']=statistics.median(x['mean_delta_seconds'] for x in participant_deltas) if participant_deltas else None
    return dict(participant_deltas=participant_deltas,protocol_id=pid,protocol=p,references=refs,sessions=[{**s,'assignments':json.loads(s['assignments'])} for s in sessions],trials=trials,pairs=pairs,summary=summary,construct_mapping=library()['construct_mapping'],exported_at=now())

@bp.route('/api/innovation-evaluation/protocols/<int:pid>/report')
@login_required
def get_report(pid):
    try:
        with closing(get_db()) as db:return jsonify(report(db,pid))
    except ValueError as exc:return jsonify(error=str(exc)),404
