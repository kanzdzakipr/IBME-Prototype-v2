"""Discrete research simulation, independent of legacy inspection/NK storage."""
import copy, hashlib, math
from datetime import date, timedelta

VERSION='IBME-Year-0.3'
OBS_MONTHS=(3,6,9,12)
POLICIES=('monitor','fixed','adaptive')

def draw(seed,domain,wbs,month):
 s=f'{seed}|{domain}|{wbs}|{month}'.encode()
 return int.from_bytes(hashlib.sha256(s).digest()[:8],'big')/2**64

def month_day(start,m):
 y=start.year+(start.month-1+m)//12;mo=(start.month-1+m)%12+1
 from calendar import monthrange
 return date(y,mo,min(start.day,monthrange(y,mo)[1]))

def day(s,offset):return (date.fromisoformat(s['config']['start'])+timedelta(days=offset)).isoformat()
def boundary(s,m):return (month_day(date.fromisoformat(s['config']['start']),m)-date.fromisoformat(s['config']['start'])).days

def event(s,text,kind='info'):
 s['events'].append({'month':s['month'],'text':text,'kind':kind})

def pending(s):return [t for t in s['tasks'] if t['status']=='PendingReview']
def used(s):return sum(t['cost'] for t in s['tasks'] if t['status'] in ('Scheduled','Completed'))
def spent(s):return sum(t['cost'] for t in s['tasks'] if t['status']=='Completed')

def proposal(s):
 policy=s['config']['policy'];m=s['month']
 if policy=='monitor':return
 for a in sorted(s['assets'],key=lambda a:(-a['observed'],a['wbs_id'])):
  if a['observed']<2:continue
  if policy=='fixed' and m!=6:continue
  if policy=='adaptive' and m not in (0,3,6,9,12):continue
  if m==12:continue
  if any(t['wbs_id']==a['wbs_id'] and t['status'] in ('PendingReview','Scheduled') for t in s['tasks']):continue
  if any(t['wbs_id']==a['wbs_id'] and t['proposed_month']==m for t in s['tasks']):continue
  t={'id':len(s['tasks'])+1,'wbs_id':a['wbs_id'],'name':a['name'],'proposed_month':m,'observed_at_proposal':a['observed'],'cost':a['cost'],'duration':a['duration'],'status':'PendingReview','technical_threshold':a.get('technical_threshold',4),'kind':'special' if a['observed']>=a.get('technical_threshold',4) else 'repair','target':max(0,a['observed']-1),'note':None,'reviewer':None,'decision_day':None,'start_day':None,'end_day':None,'team':None}
  s['tasks'].append(t);event(s,'Paket #'+str(t['id'])+' '+a['wbs_id']+' menunggu pemeriksa','review')

def new_run(config,assets):
 s={'version':VERSION,'config':config,'month':0,'assets':[], 'tasks':[], 'events':[], 'history':[], 'revision':0}
 for a in assets:s['assets'].append({**a,'initial':a['nk'],'true':a['nk'],'observed':a['nk'],'observed_month':0})
 event(s,'Baseline skenario ditetapkan oleh pengguna. Kondisi legacy tidak diubah.');proposal(s);record(s)
 return s

def approve(s,tid,decision,note,reviewer,target=None,technical=False):
 t=next((t for t in s['tasks'] if t['id']==tid),None)
 if not t:raise ValueError('Paket tidak ditemukan')
 if t['status'] not in ('PendingReview','Deferred'):raise ValueError('Paket sudah diputuskan')
 if not isinstance(note,str) or not note.strip() or len(note)>2000:raise ValueError('Alasan keputusan wajib diisi')
 if decision not in ('approve','reject'):raise ValueError('Keputusan tidak valid')
 if decision=='reject':
  t.update(status='Rejected',note=note.strip(),reviewer=reviewer,decision_day=boundary(s,s['month']));event(s,'Paket #'+str(tid)+' ditolak: '+note,'decision');return
 if t['observed_at_proposal']>=t.get('technical_threshold',4) and technical is not True:raise ValueError('Kondisi ini memerlukan konfirmasi evaluasi teknis khusus pada skenario')
 if type(target)!=int or not 0<=target<=t['observed_at_proposal']:raise ValueError('Target kondisi harus integer antara 0 dan kondisi saat diusulkan')
 if used(s)+t['cost']>s['config']['budget']:
  t.update(status='Deferred',note='Anggaran tidak cukup: '+note.strip(),reviewer=reviewer,decision_day=boundary(s,s['month']));event(s,'Paket #'+str(tid)+' ditunda karena batas anggaran','budget');return
 team_ends=[0]*s['config']['teams']
 for other in s['tasks']:
  if other['status'] in ('Scheduled','Completed'):team_ends[other['team']]=max(team_ends[other['team']],other['end_day']+1)
 team=min(range(len(team_ends)),key=lambda i:team_ends[i])
 start=max(boundary(s,s['month'])+s['config']['review_days'],team_ends[team]);end=start+t['duration']-1
 t.update(status='Scheduled',note=note.strip(),reviewer=reviewer,decision_day=boundary(s,s['month']),start_day=start,end_day=end,team=team,target=target,technical=technical)
 event(s,'Paket #'+str(tid)+' disetujui; tim '+str(team+1)+' mulai '+day(s,start),'decision')

def advance(s):
 if s['month']>=12:raise ValueError('Simulasi sudah mencapai 12 bulan')
 if pending(s):raise ValueError('Putuskan paket menunggu sebelum maju; boleh ditolak atau ditunda karena anggaran')
 m=s['month']+1;s['month']=m;p=1-(1-s['config']['p_annual'])**(1/12)
 # Model update precedes end-of-period observation and completion accounting.
 for a in s['assets']:
  if a['true']<5 and draw(s['config']['seed'],'deterioration',a['wbs_id'],m)<p:a['true']+=1
 for t in s['tasks']:
  if t['status']=='Scheduled' and t['end_day']<boundary(s,m):
   a=next(a for a in s['assets'] if a['wbs_id']==t['wbs_id'])
   success=draw(s['config']['seed'],'treatment',a['wbs_id'],m)<s['config']['effectiveness']
   if success:a['true']=min(a['true'],t['target'])
   a['observed']=a['true'];a['observed_month']=m
   t.update(status='Completed',success=success,completed_month=m)
   event(s,'Paket #'+str(t['id'])+' selesai; QA virtual: '+('target tercapai' if success else 'target belum tercapai'),'completion')
 if m in OBS_MONTHS:
  for a in s['assets']:a['observed']=a['true'];a['observed_month']=m
  event(s,'Akuisisi virtual bulan '+str(m)+': pengamatan WBS diperbarui','observation')
 else:event(s,'Bulan '+str(m)+': model lingkungan berjalan; tanpa pengamatan terjadwal baru')
 proposal(s);record(s)

def record(s):
 h={'month':s['month'],'spent':spent(s),'committed':used(s),'pending':len(pending(s)),'observed':{a['wbs_id']:a['observed'] for a in s['assets']}}
 if s['history'] and s['history'][-1]['month']==s['month']:s['history'][-1]=h
 else:s['history'].append(h)

def quantile(vals,q):return sorted(vals)[int((len(vals)-1)*q)]

def forecast(s,runs=200):
 out=[];p=1-(1-s['config']['p_annual'])**(1/12)
 for a in s['assets']:
  vals=[]
  for sample in range(runs):
   k=a['observed'];seed=s['config']['seed']+10000+sample
   for m in range(a['observed_month']+1,13):
    if k<5 and draw(seed,'forecast-deterioration',a['wbs_id'],m)<p:k+=1
    for t in s['tasks']:
     if t['wbs_id']==a['wbs_id'] and t['status']=='Scheduled' and boundary(s,m-1)<=t['end_day']<boundary(s,m):
      if draw(seed,'forecast-treatment',a['wbs_id'],m)<s['config']['effectiveness']:k=min(k,t['target'])
   vals.append(k)
  out.append({'wbs_id':a['wbs_id'],'p10':quantile(vals,.1),'median':quantile(vals,.5),'p90':quantile(vals,.9),'p_critical':sum(v>=4 for v in vals)/runs,'distribution':[vals.count(i)/runs for i in range(6)]})
 return out

def public(s):
 result=copy.deepcopy(s)
 for a in result['assets']:
  true=a.pop('true');a.pop('nk',None)
  if s['month']==12:a['endline_virtual']=true
 for t in result['tasks']:
  if t['start_day'] is not None:t['start_date']=day(s,t['start_day']);t['end_date']=day(s,t['end_day'])
 result['pending_count']=len(pending(s));result['spent']=spent(s);result['committed']=used(s);result['date']=month_day(date.fromisoformat(s['config']['start']),s['month']).isoformat();result['forecast']=forecast(s)
 return result

def compare(s,runs=100):
 results=[]
 # Full-horizon counterfactuals use the same baseline and exogenous seeds.
 for policy in POLICIES:
  costs=[];worsts=[];monthly=[];backlogs=[]
  for sample in range(runs):
   cfg={**s['config'],'policy':policy,'seed':s['config']['seed']+sample}
   assets=[{k:a[k] for k in ('wbs_id','name','cost','duration')}|{'nk':a['initial']} for a in s['assets']]
   for source,dest in zip(s['assets'],assets):
    if 'technical_threshold' in source:dest['technical_threshold']=source['technical_threshold']
   virtual=new_run(cfg,assets)
   for m in range(12):
    for t in list(pending(virtual)):
     approve(virtual,t['id'],'approve','Pemeriksa virtual untuk perbandingan strategi','Pemeriksa virtual',t['target'],True)
    advance(virtual)
   followup={a['wbs_id'] for a in virtual['assets'] if a['true']>=2}
   followup.update(t['wbs_id'] for t in virtual['tasks'] if t['status'] in ('Scheduled','PendingReview'))
   costs.append(spent(virtual));worsts.append(max(a['true'] for a in virtual['assets']));monthly.append(virtual['history']);backlogs.append(len(followup))
  results.append({'policy':policy,'runs':runs,'cost_median':quantile(costs,.5),'cost_p90':quantile(costs,.9),'worst_nk_median':quantile(worsts,.5),'worst_nk_p90':quantile(worsts,.9),'p_any_critical':sum(v>=4 for v in worsts)/runs,'backlog_median':quantile(backlogs,.5)})
 return {'basis':'Perbandingan dari baseline awal dengan pemeriksa virtual yang menyetujui usulan layak anggaran; bukan keputusan manusia pada run interaktif. Pengamatan dan kejadian eksternal dipasangkan.','results':results}
