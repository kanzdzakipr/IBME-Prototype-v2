import json, math, secrets
from contextlib import closing
from datetime import date
from flask import Blueprint, render_template, request, session, jsonify
from database import get_db
from routes.dashboard import login_required, role_required
from routes.agent_office import authorized_post, bridges, now
from simulation_engine import new_run, public, approve, advance, compare, record
bp=Blueprint('year_simulation',__name__)

def init_year_simulation():
 with closing(get_db()) as db:
  db.execute("CREATE TABLE IF NOT EXISTS year_simulations (id INTEGER PRIMARY KEY AUTOINCREMENT,id_jembatan TEXT NOT NULL,creator_id INTEGER NOT NULL,payload TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL)")
  db.commit()

def numeric(d,key,lo,hi,integer=False):
 v=d.get(key)
 if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi or (integer and type(v)!=int):raise ValueError('Parameter '+key+' tidak valid')
 return v

@bp.route('/year-simulation')
@login_required
def index():
 session.setdefault('agent_csrf',secrets.token_urlsafe(32))
 return render_template('year_simulation.html',bridges=bridges())

@bp.route('/api/year-simulation/runs')
@login_required
def listing():
 jid=request.args.get('jid')
 with closing(get_db()) as db:
  rows=db.execute('SELECT id,payload,created_at FROM year_simulations WHERE id_jembatan=? ORDER BY id DESC LIMIT 30',(jid,)).fetchall()
  out=[]
  for r in rows:
   s=json.loads(r['payload']);out.append({'id':r['id'],'month':s['month'],'policy':s['config']['policy'],'created_at':r['created_at']})
 return jsonify(runs=out)

@bp.route('/api/year-simulation/runs',methods=['POST'])
@role_required('admin','inspector')
def create():
 if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
 d=request.get_json(silent=True)
 if not isinstance(d,dict):return jsonify(error='Payload tidak valid'),400
 try:
  c=d.get('config');aa=d.get('assets')
  if not isinstance(c,dict) or not isinstance(aa,list) or not aa:raise ValueError('Parameter dan elemen wajib diisi')
  if c.get('policy') not in ('monitor','fixed','adaptive'):raise ValueError('Strategi tidak valid')
  start=date.fromisoformat(c.get('start',''))
  if not 2000<=start.year<=2090:raise ValueError('Tahun mulai harus 2000–2090')
  cfg={'start':start.isoformat(),'policy':c['policy'],'p_annual':numeric(c,'p_annual',0,1),'effectiveness':numeric(c,'effectiveness',0,1),'budget':numeric(c,'budget',0,1e12),'teams':numeric(c,'teams',1,10,True),'review_days':numeric(c,'review_days',1,60,True),'seed':numeric(c,'seed',0,1000000,True),'baseline_source':str(c.get('baseline_source','')).strip(),'cost_source':str(c.get('cost_source','')).strip(),'condition_label':'NK skenario 0–5; bukan konversi otomatis skor legacy'}
  if not cfg['baseline_source'] or not cfg['cost_source'] or len(cfg['baseline_source'])>500 or len(cfg['cost_source'])>500:raise ValueError('Dasar kondisi dan biaya wajib diisi, maksimum 500 karakter')
  b=next((b for b in bridges() if b['id']==d.get('jid')),None)
  if not b:raise ValueError('Jembatan tidak ditemukan')
  known={e['wbs_id']:e for e in b['elemen']};seen=set();assets=[]
  if len(aa)>len(known):raise ValueError('Jumlah elemen tidak valid')
  for a in aa:
   if not isinstance(a,dict):raise ValueError('Elemen tidak valid')
   wbs=a.get('wbs_id')
   if wbs not in known or wbs in seen:raise ValueError('WBS tidak valid atau duplikat')
   seen.add(wbs);assets.append({'wbs_id':wbs,'name':known[wbs]['nama'],'nk':numeric(a,'nk',0,5,True),'cost':numeric(a,'cost',1,1e12),'duration':numeric(a,'duration',1,365,True)})
   if a.get('assessment_id') is not None:
    with closing(get_db()) as db:ref=db.execute('SELECT * FROM evidence_assessments WHERE id=?',(a['assessment_id'],)).fetchone()
    if not ref or ref['status']!='Approved' or ref['jid']!=b['id'] or ref['wbs_id']!=wbs:raise ValueError('Baseline memerlukan assessment disetujui pada aset yang sama')
    rp=json.loads(ref['payload']);rr=json.loads(ref['result'])
    if assets[-1]['nk']!=rr['nk'] or start.isoformat()<rp['observed']:raise ValueError('NK/tanggal baseline berbeda dari assessment acuan')
    assets[-1].update(technical_threshold=3,assessment_ref={'id':ref['id'],'observed':rp['observed'],'origin':rp['origin'],'source_hash':rp['source_hash'],'result':rr,'evidence_ref':rp['evidence_ref']})

 except (ValueError,TypeError,OverflowError) as e:return jsonify(error=str(e)),400
 s=new_run(cfg,assets)
 with closing(get_db()) as db:
  cur=db.execute('INSERT INTO year_simulations(id_jembatan,creator_id,payload,created_at,updated_at) VALUES(?,?,?,?,?)',(b['id'],session['user_id'],json.dumps(s,ensure_ascii=False),now(),now()));db.commit();sid=cur.lastrowid
 return jsonify(id=sid,state=public(s)),201

@bp.route('/api/year-simulation/runs/<int:sid>')
@login_required
def get(sid):
 with closing(get_db()) as db:r=db.execute('SELECT payload FROM year_simulations WHERE id=?',(sid,)).fetchone()
 if not r:return jsonify(error='Simulasi tidak ditemukan'),404
 return jsonify(id=sid,state=public(json.loads(r['payload'])))

@bp.route('/api/year-simulation/runs/<int:sid>/action',methods=['POST'])
@role_required('admin','inspector')
def action(sid):
 if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
 d=request.get_json(silent=True)
 if not isinstance(d,dict):return jsonify(error='Payload tidak valid'),400
 with closing(get_db()) as db:
  db.execute('BEGIN IMMEDIATE');r=db.execute('SELECT payload FROM year_simulations WHERE id=?',(sid,)).fetchone()
  if not r:return jsonify(error='Simulasi tidak ditemukan'),404
  s=json.loads(r['payload'])
  if type(d.get('revision'))!=int or d['revision']!=s['revision']:return jsonify(error='Simulasi berubah pada tab lain; segarkan dulu'),409
  try:
   if d.get('action')=='advance':advance(s)
   elif d.get('action')=='decision':approve(s,d.get('task_id'),d.get('decision'),d.get('note'),session.get('nama','Pemeriksa'),d.get('target'),d.get('technical',False))
   else:raise ValueError('Aksi tidak valid')
  except ValueError as e:return jsonify(error=str(e)),400
  s['revision']+=1;record(s);db.execute('UPDATE year_simulations SET payload=?,updated_at=? WHERE id=?',(json.dumps(s,ensure_ascii=False),now(),sid));db.commit()
 return jsonify(id=sid,state=public(s))

@bp.route('/api/year-simulation/runs/<int:sid>/compare')
@login_required
def comparison(sid):
 with closing(get_db()) as db:r=db.execute('SELECT payload FROM year_simulations WHERE id=?',(sid,)).fetchone()
 if not r:return jsonify(error='Simulasi tidak ditemukan'),404
 return jsonify(compare(json.loads(r['payload'])))
