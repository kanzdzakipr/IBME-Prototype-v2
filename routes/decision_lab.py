"""Research workflow prototype. Rates, productivity and dates are user assumptions."""
import json, math
from contextlib import closing
from datetime import date, timedelta
from flask import Blueprint, request, session, jsonify
from database import get_db
from routes.dashboard import login_required, role_required
from routes.agent_office import bridges, authorized_post, now
from routes.inspeksi import PENANGANAN_MAP
bp=Blueprint('decision_lab',__name__)
METHODS={
 'Retak (Crack)':('Investigasi retak dan pemilihan metode perbaikan','m'),
 'Spalling':('Evaluasi area beton terkelupas dan usulan patch repair','m²'),
 'Korosi Tulangan':('Evaluasi korosi dan usulan pemulihan beton/tulangan','m²'),
 'Deformasi':('Pengukuran ulang dan evaluasi struktur oleh ahli','paket'),
 'Kebocoran':('Investigasi kebocoran dan usulan perbaikan drainase/waterproofing','m²'),
 'Kerusakan Siar Muai':('Evaluasi siar muai dan usulan perbaikan/penggantian','m'),
 'Kerusakan Bearing':('Evaluasi bearing dan usulan perbaikan/penggantian','unit'),
 'Drainase Tersumbat':('Inspeksi dan usulan pembersihan drainase','m')}

def init_decision_lab():
 with closing(get_db()) as db:
  db.execute("CREATE TABLE IF NOT EXISTS maintenance_plans (id INTEGER PRIMARY KEY AUTOINCREMENT, id_jembatan TEXT NOT NULL, creator_id INTEGER NOT NULL, payload TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'PendingReview', reviewer TEXT, note TEXT, created_at TEXT NOT NULL, decided_at TEXT)")
  db.commit()

def number(d,key,low,high):
 v=d.get(key)
 if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not low<=v<=high:raise ValueError('Nilai '+key+' tidak valid')
 return v

def serialize(r):
 d=dict(r);d['payload']=json.loads(d['payload']);return d

def estimate_packet(quantity,rate,productivity,mobilization,contingency,start,method):
 duration=math.ceil(quantity/productivity)
 base=round(quantity*rate+mobilization,2);total=round(base*(1+contingency/100),2)
 phases=[{'name':'Verifikasi teknis, SOP, mutu dan keselamatan','start':start.isoformat(),'end':start.isoformat(),'days':1},
  {'name':method,'start':(start+timedelta(days=1)).isoformat(),'end':(start+timedelta(days=duration)).isoformat(),'days':duration},
  {'name':'Inspeksi ulang, QA dan pembaruan BIM/WBS','start':(start+timedelta(days=duration+1)).isoformat(),'end':(start+timedelta(days=duration+1)).isoformat(),'days':1}]
 return {'base':base,'total':total,'schedule':phases}

@bp.route('/api/decision-lab/<jid>')
@login_required
def state(jid):
 b=next((b for b in bridges() if b['id']==jid),None)
 if not b:return jsonify(error='Jembatan tidak ditemukan'),404
 with closing(get_db()) as db:
  inspections=[dict(r) for r in db.execute("SELECT * FROM inspeksi WHERE id_jembatan=? AND status!='Draft' ORDER BY id DESC",(jid,))]
  latest={}
  for i in inspections:latest.setdefault(i['wbs_id'],i)
  elements=[]
  for e in b['elemen']:
   i=latest.get(e['wbs_id']);nk=i['nk'] if i else e['nk'];damage=i['jenis_kerusakan'] if i else None
   method,unit=METHODS.get(damage,('Inspeksi konfirmasi dan penetapan lingkup pekerjaan','paket'))
   priority,handling=PENANGANAN_MAP[nk]
   elements.append({**e,'nk':nk,'inspection_id':i['id'] if i else None,'damage':damage,'source':'Inspeksi tersimpan' if i else 'Data awal, belum ada inspeksi','priority':priority,'handling':handling,'method':method,'unit':unit,'risk_score':i['severity']*i['probability']*i['impact'] if i else None})
  plans=[serialize(r) for r in db.execute('SELECT * FROM maintenance_plans WHERE id_jembatan=? ORDER BY id DESC LIMIT 100',(jid,))]
 return jsonify(elements=elements,plans=plans)

@bp.route('/api/decision-lab/plans',methods=['POST'])
@role_required('admin','inspector')
def create():
 if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
 d=request.get_json(silent=True)
 if not isinstance(d,dict):return jsonify(error='Payload tidak valid'),400
 try:
  quantity=number(d,'quantity',0.0001,1000000);rate=number(d,'rate',0,1e12);productivity=number(d,'productivity',0.0001,1000000)
  contingency=number(d,'contingency',0,100);mobilization=number(d,'mobilization',0,1e12)
  start=date.fromisoformat(d.get('start',''));duration=math.ceil(quantity/productivity)
  if duration>3650:raise ValueError('Durasi melebihi 3650 hari')
  source=d.get('rate_source','')
  if not isinstance(source,str) or not source.strip() or len(source)>500:raise ValueError('Sumber/asumsi harga wajib diisi, maksimum 500 karakter')
  evidence=d.get('evidence')
  if evidence is not None:
   if not isinstance(evidence,dict):raise ValueError('Metadata bukti tidak valid')
   digest=evidence.get('sha256','')
   if not isinstance(digest,str) or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):raise ValueError('Hash bukti tidak valid')
   roi=evidence.get('roi')
   if not isinstance(roi,dict):raise ValueError('Anotasi area wajib dibuat untuk bukti foto')
   x=number(roi,'x',0,1);y=number(roi,'y',0,1);w=number(roi,'w',0.0001,1);h=number(roi,'h',0.0001,1)
   if x+w>1.00001 or y+h>1.00001:raise ValueError('Anotasi berada di luar foto')
   ratio=number(evidence,'dark_ratio',0,1)
   threshold=number(evidence,'threshold',10,180);width=number(evidence,'width',1,100000);height=number(evidence,'height',1,100000)
   evidence={'sha256':digest,'roi':{k:roi[k] for k in ('x','y','w','h')},'dark_ratio':ratio,'threshold':threshold,'width':width,'height':height,'preview_width':800,'preview_height':500,'method':'Eksperimental ambang luminans + anotasi manusia; bukan klasifikasi kerusakan'}
 except (ValueError,TypeError,OverflowError) as exc:return jsonify(error=str(exc)),400
 b=next((b for b in bridges() if b['id']==d.get('jid')),None)
 e=next((e for e in b['elemen'] if e['wbs_id']==d.get('wbs_id')),None) if b else None
 if not e:return jsonify(error='Jembatan/WBS tidak valid'),400
 with closing(get_db()) as db:
  i=db.execute("SELECT * FROM inspeksi WHERE id_jembatan=? AND wbs_id=? AND status!='Draft' ORDER BY id DESC LIMIT 1",(b['id'],e['wbs_id'])).fetchone()
  if not i:return jsonify(error='Catat/verifikasi inspeksi elemen terlebih dahulu melalui Agent Office atau form inspeksi'),400
  if d.get('inspection_id')!=i['id']:return jsonify(error='Inspeksi telah berubah. Segarkan data dan buat ulang rencana'),409
  method,unit=METHODS.get(i['jenis_kerusakan'],('Investigasi dan penetapan lingkup oleh ahli','paket'))
  estimate=estimate_packet(quantity,rate,productivity,mobilization,contingency,start,method)
  base,total,phases=estimate['base'],estimate['total'],estimate['schedule']
  p={'jid':b['id'],'wbs_id':e['wbs_id'],'element':e['nama'],'inspection_id':i['id'],'nk':i['nk'],'priority':PENANGANAN_MAP[i['nk']][0],'damage':i['jenis_kerusakan'],'method':method,'unit':unit,'quantity':quantity,'rate':rate,'rate_source':source.strip(),'mobilization':mobilization,'contingency':contingency,'base':base,'total':total,'productivity':productivity,'schedule':phases,'evidence':evidence,'rules_version':'IBME-Lab-0.2','basis':'Pemetaan jenis kerusakan aplikasi; kandidat tindakan memerlukan validasi pakar/SOP. Kalender hari berurutan; belum optimasi sumber daya, hari libur, cuaca atau penutupan lalu lintas.'}
  cur=db.execute('INSERT INTO maintenance_plans(id_jembatan,creator_id,payload,created_at) VALUES(?,?,?,?)',(b['id'],session['user_id'],json.dumps(p,ensure_ascii=False),now()))
  db.commit();row=db.execute('SELECT * FROM maintenance_plans WHERE id=?',(cur.lastrowid,)).fetchone()
  return jsonify(plan=serialize(row)),201

@bp.route('/api/decision-lab/plans/<int:pid>/decision',methods=['POST'])
@role_required('admin','inspector')
def decide(pid):
 if not authorized_post():return jsonify(error='Token sesi tidak valid'),403
 d=request.get_json(silent=True) or {}
 if not isinstance(d,dict):return jsonify(error='Payload tidak valid'),400
 note=d.get('note');decision=d.get('decision')
 if decision not in ('approve','reject') or not isinstance(note,str) or not note.strip() or len(note)>4000:return jsonify(error='Keputusan dan alasan wajib diisi'),400
 with closing(get_db()) as db:
  db.execute('BEGIN IMMEDIATE')
  row=db.execute('SELECT * FROM maintenance_plans WHERE id=?',(pid,)).fetchone()
  if not row:return jsonify(error='Rencana tidak ditemukan'),404
  if row['status']!='PendingReview':return jsonify(error='Rencana sudah diputuskan'),409
  p=json.loads(row['payload'])
  latest=db.execute("SELECT id FROM inspeksi WHERE id_jembatan=? AND wbs_id=? AND status!='Draft' ORDER BY id DESC LIMIT 1",(row['id_jembatan'],p['wbs_id'])).fetchone()
  if decision=='approve' and (not latest or latest['id']!=p['inspection_id']):return jsonify(error='Inspeksi berubah sejak rencana dibuat. Tolak rencana ini dan buat ulang'),409
  db.execute('UPDATE maintenance_plans SET status=?,reviewer=?,note=?,decided_at=? WHERE id=?',('Approved' if decision=='approve' else 'Rejected',session.get('nama','Pemeriksa'),note.strip(),now(),pid));db.commit()
 return jsonify(success=True)
