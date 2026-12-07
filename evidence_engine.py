"""Versioned element assessment and auditable package scheduling for a research pilot."""
import math
from datetime import date,timedelta
VERSION='IBME-Evidence-0.5'
CONDITION=['Baik','Rusak Ringan','Rusak Sedang','Rusak Berat','Rusak Berat (Kritis)','Rusak Total']

def number(v,name,lo,hi,integer=False):
    if isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or not lo<=v<=hi or (integer and type(v)!=int):raise ValueError(name+' tidak valid')
    return v

def text(v,name,limit=2000):
    if not isinstance(v,str) or not v.strip() or len(v)>limit:raise ValueError(name+' wajib diisi, maksimum '+str(limit)+' karakter')
    return v.strip()

def assessment(d):
    if d.get('asset_type')!='bridge':raise ValueError('Assessment ini khusus jembatan. Lereng menggunakan metode berbeda.')
    if d.get('structural') not in (True,False) or type(d.get('structural'))!=bool:raise ValueError('Jenis elemen wajib dipilih')
    criteria=d.get('criteria')
    if not isinstance(criteria,dict):raise ValueError('Faktor assessment wajib diisi')
    c={k:number(criteria.get(k),k,0,1,True) for k in ('S','R','F','P')}
    damaged=number(d.get('damaged'),'Kuantitas rusak',0,1e9);total=number(d.get('total'),'Kuantitas total',.000001,1e9)
    if damaged>total:raise ValueError('Kuantitas rusak tidak boleh melebihi total elemen')
    threshold=30 if d['structural'] else 50
    ratio=damaged/total*100
    c['K']=int(damaged*100>=total*threshold)
    reasons=d.get('reasons')
    if not isinstance(reasons,dict):raise ValueError('Dasar setiap faktor wajib diisi')
    reasons={k:text(reasons.get(k),'Dasar faktor '+k) for k in ('S','R','K','F','P')}
    nk=sum(c.values());special=nk>=3 or c['S']==1 or d.get('evidence_sufficient') is not True
    recommendation='Evaluasi rehabilitasi/penggantian oleh ahli' if nk==5 else 'Pemeriksaan khusus / evaluasi teknis' if special else 'Evaluasi pemeliharaan rutin/periodik'
    return dict(method=VERSION,source='JM-159-2022',source_pages=[53,54,55,57],scope='NK elemen Level 4/5; tidak diagregasi menjadi NK seluruh jembatan',criteria=c,reasons=reasons,ratio=ratio,threshold=threshold,nk=nk,condition=CONDITION[nk],special_review=special,recommendation=recommendation,source_discrepancy='Batas rekomendasi memakai uraian utama 8.3.5.3; contoh form PDF241 berbeda',evidence_sufficient=d.get('evidence_sufficient') is True)

def schedule_activities(items,start):
    if not isinstance(items,list) or not 1<=len(items)<=30:raise ValueError('Isi 1–30 aktivitas')
    parsed=[];ids=set()
    for a in items:
        if not isinstance(a,dict):raise ValueError('Aktivitas tidak valid')
        key=text(a.get('id'),'ID aktivitas',50)
        if key in ids:raise ValueError('ID aktivitas duplikat')
        ids.add(key)
        preds=a.get('predecessors',[])
        if not isinstance(preds,list) or any(not isinstance(k,str) for k in preds) or len(set(preds))!=len(preds):raise ValueError('Daftar pendahulu tidak valid')
        parsed.append(dict(id=key,name=text(a.get('name'),'Nama aktivitas',200),days=number(a.get('days'),'Durasi aktivitas',1,365,True),predecessors=preds,resource=text(a.get('resource','Tim lapangan'),'Sumber daya',100)))
    if any(k not in ids or k==a['id'] for a in parsed for k in a['predecessors']):raise ValueError('Pendahulu tidak ditemukan atau menunjuk dirinya sendiri')
    done={};resource_end={};todo=list(parsed)
    while todo:
        ready=next((a for a in todo if all(p in done for p in a['predecessors'])),None)
        if not ready:raise ValueError('Dependensi aktivitas membentuk siklus')
        begin=max([resource_end.get(ready['resource'],0)]+[done[p]['end_offset']+1 for p in ready['predecessors']]);end=begin+ready['days']-1
        done[ready['id']]={**ready,'start_offset':begin,'end_offset':end,'start':(start+timedelta(days=begin)).isoformat(),'end':(start+timedelta(days=end)).isoformat()}
        resource_end[ready['resource']]=end+1;todo.remove(ready)
    duration=max(a['end_offset'] for a in done.values())+1
    if duration>365:raise ValueError('Kalender pilot melebihi 365 hari')
    return list(done.values()),duration

def package(d,assessed):
    method=d.get('method')
    if method not in ('monitor','investigate','repair_scope'):raise ValueError('Lingkup tindakan tidak valid')
    if assessed['special_review'] and method!='investigate':raise ValueError('Kondisi/bukti memerlukan evaluasi teknis khusus sebelum paket perbaikan')
    quantity=number(d.get('quantity'),'Volume',.000001,1e9);rate=number(d.get('rate'),'Harga satuan',0,1e12);mob=number(d.get('mobilization'),'Mobilisasi',0,1e12);reserve=number(d.get('contingency'),'Cadangan',0,100)
    start=date.fromisoformat(d.get('start',''))
    if not 2000<=start.year<=2090:raise ValueError('Tanggal rencana tidak valid')
    activities,duration=schedule_activities(d.get('activities'),start)
    gates=d.get('gates')
    if not isinstance(gates,dict) or any(type(gates.get(k))!=bool for k in ('method','safety','access','resources','qa')):raise ValueError('Checklist kesiapan wajib lengkap')
    total=round((quantity*rate+mob)*(1+reserve/100),2)
    return dict(method=method,quantity=quantity,rate=rate,mobilization=mob,contingency=reserve,total=total,unit=text(d.get('unit'),'Satuan',50),rate_source=text(d.get('rate_source'),'Dasar harga',500),sop_source=text(d.get('sop_source'),'Dasar metode/SOP',1000),mapping_note=text(d.get('mapping_note'),'Konfirmasi lingkup WBS/SOP',1000),acceptance=text(d.get('acceptance'),'Kriteria penerimaan QA',1500),start=start.isoformat(),activities=activities,duration=duration,gates=gates,ready=all(gates.values()),basis='Jadwal kalender berdasarkan pendahulu dan satu aktivitas per sumber daya; urutan layak awal, belum optimasi. Harga/durasi input pengguna.',version=VERSION)
