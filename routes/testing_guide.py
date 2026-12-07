"""Executable demonstration of pure engine functions, isolated from working records."""
from copy import deepcopy
from datetime import date, datetime, timezone
from hashlib import sha256
from pathlib import Path
from flask import Blueprint, jsonify, render_template, current_app
from routes.dashboard import login_required
from routes.innovation_eval import pilot_cases
from evidence_engine import assessment, package, schedule_activities
from simulation_engine import new_run, advance, approve, spent, used

bp = Blueprint('testing_guide', __name__)
CASES = [
    ('k-below', 'Batas kuantitas struktural: di bawah 30%', 'Area rusak 29,999 dari total 100; S=0, R=1, F=0, P=1.', 'K=0 dan NK=2.', 'Periksa hasil penjumlahan faktor. Ini menguji aturan elemen, bukan ketepatan diagnosis dari foto.'),
    ('k-at', 'Batas kuantitas struktural: tepat 30%', 'Area rusak 30 dari total 100; faktor lain tetap.', 'K=1, NK=3, serta review teknis khusus diperlukan.', 'Bandingkan dengan kasus pertama: perubahan hanya pada batas kuantitas.'),
    ('invalid', 'Penolakan kuantitas tidak valid', 'Area rusak 101 sementara total elemen 100.', 'Masukan ditolak dengan pesan kuantitas rusak melebihi total.', 'Tunjukkan bahwa sistem menolak input di luar domain, bukan menghasilkan NK.'),
    ('cost', 'Perhitungan biaya paket', '12 × Rp1.200.000; mobilisasi Rp2.000.000; cadangan 10%.', 'Total Rp18.040.000; paket investigasi dengan seluruh checklist siap.', 'Jelaskan rumus (volume × harga + mobilisasi) × (1 + cadangan). Harga merupakan parameter contoh.'),
    ('cycle', 'Penolakan dependensi jadwal melingkar', 'Aktivitas A menunggu B dan aktivitas B menunggu A.', 'Jadwal ditolak karena dependensi membentuk siklus.', 'Kasus negatif penting untuk menunjukkan bahwa rencana yang tidak layak terdeteksi.'),
    ('resource', 'Pencegahan benturan satu tim', 'Dua aktivitas masing-masing dua hari; sumber daya sama dan tanpa pendahulu.', 'Durasi empat hari; aktivitas kedua dimulai setelah aktivitas pertama.', 'Penjadwalan mengikuti ketersediaan sumber daya. Ini belum optimasi jadwal.'),
    ('review', 'Human-in-the-loop menahan waktu', 'Skenario adaptif memiliki paket PendingReview; coba maju satu bulan.', 'Kemajuan ditolak dan bulan tetap 0.', 'Tunjukkan bahwa usulan agen memerlukan keputusan manusia sebelum simulasi dilanjutkan.'),
    ('budget', 'Batas anggaran menunda pekerjaan', 'Anggaran Rp10 juta; paket Rp20 juta dicoba disetujui.', 'Paket Deferred; biaya dialokasikan dan biaya selesai tetap 0.', 'Persetujuan tidak boleh melewati anggaran. Penundaan perlu dibahas sebagai backlog.'),
    ('effect', 'Persetujuan berbeda dari hasil pekerjaan', 'NK awal 2, target 1, peluang degradasi 0, efektivitas 100%; paket enam hari.', 'Saat disetujui: NK tetap 2 dan biaya selesai 0. Setelah maju: NK 1, paket Completed, biaya selesai Rp20 juta.', 'Efek baru muncul setelah pekerjaan dan QA virtual. Angka ini menguji skenario deterministik, bukan manfaat lapangan.')
]

def config(budget=40000000):
    return dict(start='2026-01-01', policy='adaptive', p_annual=0, effectiveness=1,
                budget=budget, teams=1, review_days=1, seed=2026,
                baseline_source='Kasus uji terisolasi', cost_source='Parameter demonstrasi')

def scenario(budget=40000000):
    return new_run(config(budget), [dict(wbs_id='TEST-GELAGAR', name='Gelagar uji', nk=2, cost=20000000, duration=6)])

def rejected(fn, message):
    try:
        fn()
    except ValueError as exc:
        return message in str(exc), {'ditolak': True, 'pesan': str(exc)}
    return False, {'ditolak': False}

def execute(key):
    facts = deepcopy(pilot_cases()[0]['facts'])
    if key in ('k-below', 'k-at'):
        facts['damaged'] = 29.999 if key == 'k-below' else 30
        result = assessment(facts)
        expected = (0, 2) if key == 'k-below' else (1, 3)
        ok = (result['criteria']['K'], result['nk']) == expected
        if key == 'k-at': ok = ok and result['special_review']
        return ok, {k: result[k] for k in ('ratio', 'threshold', 'criteria', 'nk', 'special_review')}
    if key == 'invalid':
        facts['damaged'] = 101
        return rejected(lambda: assessment(facts), 'melebihi total')
    if key == 'cost':
        data = dict(method='investigate', quantity=12, rate=1200000, mobilization=2000000,
            contingency=10, start='2026-01-02', unit='m²', rate_source='Harga contoh uji',
            sop_source='Lingkup investigasi contoh', mapping_note='WBS kasus uji', acceptance='Bukti investigasi diperiksa',
            gates={k: True for k in ('method','safety','access','resources','qa')},
            activities=[dict(id='A', name='Investigasi', days=2, predecessors=[], resource='Tim')])
        result = package(data, assessment(facts))
        return result['total'] == 18040000 and result['ready'], {k: result[k] for k in ('total','ready','duration','method')}
    if key == 'cycle':
        items = [dict(id='A',name='A',days=1,predecessors=['B']),dict(id='B',name='B',days=1,predecessors=['A'])]
        return rejected(lambda: schedule_activities(items,date(2026,1,1)), 'siklus')
    if key == 'resource':
        nodes, days = schedule_activities([dict(id=k,name=k,days=2,predecessors=[],resource='Tim 1') for k in ('A','B')],date(2026,1,1))
        return days == 4 and nodes[1]['start_offset'] > nodes[0]['end_offset'], {'durasi_hari': days, 'aktivitas': nodes}
    state = scenario(10000000 if key == 'budget' else 40000000)
    if key == 'review':
        ok, result = rejected(lambda: advance(state), 'Putuskan paket')
        result.update(bulan=state['month'], status=state['tasks'][0]['status'])
        return ok and state['month'] == 0, result
    approve(state,1,'approve','Review pada demonstrasi pengujian','Pemeriksa skenario',1,True)
    if key == 'budget':
        actual = dict(status=state['tasks'][0]['status'], dialokasikan=used(state), biaya_selesai=spent(state))
        return actual == dict(status='Deferred',dialokasikan=0,biaya_selesai=0), actual
    if key == 'effect':
        before = dict(nk=state['assets'][0]['true'], biaya_selesai=spent(state),status=state['tasks'][0]['status'])
        advance(state)
        after = dict(nk=state['assets'][0]['true'], biaya_selesai=spent(state),status=state['tasks'][0]['status'])
        return before == dict(nk=2,biaya_selesai=0,status='Scheduled') and after == dict(nk=1,biaya_selesai=20000000,status='Completed'), {'setelah_persetujuan':before,'setelah_pekerjaan_QA_virtual':after}
    raise ValueError('Kasus tidak ditemukan')

@bp.route('/testing-guide')
@login_required
def index():
    return render_template('testing_guide.html')

@bp.route('/api/testing-guide/cases')
@login_required
def cases():
    return jsonify(cases=[dict(id=k,title=t,input=i,expected=e,guide=g) for k,t,i,e,g in CASES])

@bp.route('/api/testing-guide/cases/<key>')
@login_required
def run_case(key):
    meta = next((c for c in CASES if c[0] == key),None)
    if not meta:return jsonify(error='Kasus tidak ditemukan'),404
    try:
        passed, actual = execute(key)
    except Exception:
        current_app.logger.exception('Isolated testing demo failed: %s',key)
        passed, actual = False, {'error':'Eksekusi uji gagal; periksa log server.'}
    root=Path(current_app.root_path)
    sources={name:sha256((root/name).read_bytes()).hexdigest() for name in ('evidence_engine.py','simulation_engine.py','routes/testing_guide.py')}
    return jsonify(id=key,title=meta[1],input=meta[2],expected=meta[3],guide=meta[4],passed=bool(passed),actual=actual,
        executed_at=datetime.now(timezone.utc).isoformat(),sources_sha256=sources,
        scope='Uji fungsi mesin pada kasus sintetis di memori; bukan uji UI end-to-end, keamanan menyeluruh, atau data peserta.')
