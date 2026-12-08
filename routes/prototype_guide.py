"""Read-only narrated demo. Reuses calculations without writing operational tables."""
import copy
from datetime import date
from flask import Blueprint, render_template, jsonify, send_from_directory, current_app
from pathlib import Path
from routes.dashboard import login_required
from routes.agent_office import bridges
from routes.inspeksi import calc_nk, calc_risk, NK_MAP, PENANGANAN_MAP
from routes.decision_lab import METHODS, estimate_packet
from simulation_engine import new_run, approve, advance, public, compare

bp=Blueprint('prototype_guide',__name__)

def build_demo():
    all_bridges=bridges()
    b=next((b for b in all_bridges if any(e['wbs_id']=='WBS-2-1-1' for e in b['elemen'])),None)
    if not b:raise ValueError('Demo memerlukan elemen Gelagar Utama WBS-2-1-1')
    e=next(e for e in b['elemen'] if e['wbs_id']=='WBS-2-1-1')
    severity,probability,impact=3,3,3
    nk=calc_nk(severity,probability,impact)
    risk,level=calc_risk(severity,probability,impact)
    method,unit=METHODS['Retak (Crack)']
    packet=estimate_packet(12,1200000,3,2000000,10,date(2026,1,5),method)
    frames=[]
    def add(lane,node,title,narration,facts,phase='running',focus='coord',state=None,review=None,comparison=None):
        frames.append(dict(lane=lane,node=node,title=title,narration=narration,facts=facts,phase=phase,focus=focus,state=copy.deepcopy(state),review=review,comparison=comparison))
    add('operational','asset','Aset yang sama, dua jalur keputusan','Pilih jembatan dan elemen. Identitas BIM/WBS menjadi pengikat bukti, penilaian, paket pekerjaan dan skenario.',[b['nama'],e['nama'],e['wbs_id']],focus='bim')
    add('operational','evidence','Akuisisi dan bukti inspeksi','Rute UAV dan tampilan TLS mewakili akuisisi. Foto contoh dianotasi pada area temuan. Perangkat dan citra pada demonstrasi merupakan ilustrasi.', ['Rute UAV: rencana misi','TLS: geometri ilustratif','Foto sintetis + contoh ROI'],phase='mission',focus='uav')
    add('operational','assessment','Draft penilaian kondisi','Sistem menggunakan fungsi NK dan risiko aplikasi. Draft masih memerlukan verifikasi dan belum menjadi inspeksi terverifikasi.',[f'S/P/I = {severity}/{probability}/{impact}',f'NK legacy {nk} · {NK_MAP[nk]}',f'Risiko {risk} · {level}'],focus='assess')
    add('operational','inspection-review','Pemeriksa meminta bukti tambahan','Contoh koreksi manusia: pemeriksa meminta anotasi area dan penjelasan lokasi sebelum menyetujui temuan. Alur kembali ke pengumpulan bukti.', ['Keputusan skenario: NeedsEvidence','Alasan: lokasi dan cakupan retak perlu diperjelas'],phase='review',review='Minta bukti tambahan',focus='assess')
    add('operational','evidence','Bukti dilengkapi dan draft direvisi','Dalam modul kerja, revisi membentuk draft baru yang terkait dengan draft sebelumnya. Pada demo, contoh ROI dan identitas WBS diperlihatkan tanpa menyimpan inspeksi.', ['Contoh anotasi area temuan','Lokasi: Gelagar Utama / WBS-2-1-1'],focus='uav')
    add('operational','inspection-review','Temuan diterima oleh pemeriksa skenario','Dalam penggunaan modul kerja, persetujuan menyimpan inspeksi serta risiko dan memperbarui sumber data dashboard/BIM. Pada demo, status ini hanya cuplikan presentasi.', [f'NK legacy {nk}',f'Prioritas: {PENANGANAN_MAP[nk][0]}','Jejak keputusan + identitas reviewer'],phase='review',review='Setujui temuan',focus='bim')
    add('operational','plan','Rekomendasi, biaya dan jadwal WBS','Kandidat tindakan mengikuti jenis kerusakan. Pemeriksa menentukan volume, harga, produktivitas dan asumsi. Perhitungan menggunakan fungsi yang sama dengan workbench biaya.',[method,f'Volume 12 {unit} × Rp1.200.000/{unit}','Mobilisasi Rp2.000.000 · cadangan 10%'],focus='maint')
    add('operational','plan-review','Review kedua: rencana pekerjaan','Pemeriksa meninjau lingkup, harga, jadwal dan dasar metode. Rencana yang disetujui masih berupa rencana; bukan bukti pekerjaan telah dilaksanakan.',[f"Total Rp{packet['total']:,.0f}".replace(',','.'),'4 hari pekerjaan + 1 verifikasi + 1 QA','Keputusan skenario: rencana diterima'],phase='review',review='Setujui rencana',focus='maint')
    add('operational','handoff','Hubungkan bukti operasional dengan eksperimen','WBS yang sama digunakan pada simulator. Baseline NK 0–5 ditetapkan tersendiri; nilai NK legacy tidak otomatis dikonversi. Foto, sensor dan realisasi lapangan kelak menjadi umpan balik.', ['Identitas WBS sama','Baseline virtual ditetapkan pengguna','Transfer baseline tersedia untuk assessment baru yang disetujui'],focus='bim')
    add('operational','official','Penilaian elemen tertaut pedoman','Modul Bukti & Penilaian menghitung S/R/K/F/P, merekam bukti dan memerlukan review manusia. Profil Jasa Marga menggunakan NK 0–5 pada elemen Level 4/5; terpisah dari skor legacy.', ['K ≥30% struktural / ≥50% nonstruktural','NK3–4: evaluasi teknis khusus','Baseline disetujui dapat dipakai simulator'],focus='assess')
    add('operational','closed-loop','Kesiapan pekerjaan dan inspeksi ulang','Paket mencatat sumber metode, harga, pendahulu aktivitas dan kesiapan. Hasil pekerjaan harus dihubungkan dengan penilaian ulang elemen yang sama; investigasi bukan bukti kondisi membaik.', ['Review metode, akses, keselamatan, sumber daya dan QA','Biaya/tanggal realisasi + bukti QA','Catatan pembelajaran tetap tersimpan'],focus='maint')
    add('operational','evaluation','Pembuktian manual–IBME','Dua kasus yang dibekukan dikerjakan dengan workflow manual dan IBME. Urutan diseimbangkan; waktu dan keputusan dicatat. Penilai melihat keluaran tanpa label mode. Demo tidak menjadi data peserta.', ['Kasus dan harga yang sama pada kedua mode','Acuan pakar dan rubrik keputusan','Hasil peserta kosong sampai data dikumpulkan'],focus='coord')
    cfg=dict(start='2026-01-01',policy='adaptive',p_annual=.30,effectiveness=1.,budget=40000000,teams=1,review_days=3,seed=2026,baseline_source='Baseline contoh demo; NK skenario 2 ditetapkan tersendiri',cost_source='Paket contoh demo Rp20 juta termasuk QA')
    s=new_run(cfg,[dict(wbs_id=e['wbs_id'],name=e['nama'],nk=2,cost=20000000,duration=6)])
    add('virtual','baseline','Tetapkan tahun virtual','Demo menggunakan satu gelagar, anggaran Rp40 juta, satu tim dan pengamatan triwulanan. Peluang keberhasilan 100% dipilih untuk memperlihatkan perubahan kondisi dengan jelas.', ['Horizon Januari–Desember 2026','Deteriorasi/tahun 30% · seed 2026','Target tindakan 100% · parameter demonstrasi'],state=public(s),focus='coord')
    add('virtual','forecast','Forecast dari pengamatan yang diketahui','200 lintasan memproyeksikan kelas kondisi akhir tahun. Agen memakai pengamatan terakhir, bukan keadaan lingkungan yang belum diamati.', ['Distribusi NK 0–5','Median dan rentang P10–P90','Hanya tindakan disetujui masuk forecast'],state=public(s),focus='assess')
    for m in range(12):
        for t in list(s['tasks']):
            if t['status']!='PendingReview':continue
            add('virtual','human','Waktu berhenti: usulan memerlukan keputusan','Mesin simulasi tidak maju saat ada paket PendingReview. Untuk presentasi otomatis, pemeriksa skenario memberi keputusan terprogram; pengguna tetap memutuskan sendiri pada modul kerja.',[f"Paket #{t['id']} · {t['wbs_id']}",f"NK diketahui {t['observed_at_proposal']} · target {t['target']}",'Keputusan otomatis khusus demo'],phase='review',state=public(s),review='Tinjau paket sebelum alokasi',focus='maint')
            approve(s,t['id'],'approve','Keputusan skenario demonstrasi otomatis','Pemeriksa demo',t['target'],True)
            from simulation_engine import record
            record(s)
            add('virtual','allocate','Anggaran dan tim dialokasikan','Persetujuan mengalokasikan dana dan tanggal kerja. Kondisi belum langsung berubah. Jika dana tidak cukup, paket ditunda dan tidak menambah biaya dialokasikan.',[f"Paket #{t['id']} · {t['status']}",'Satu tim: paket tidak tumpang tindih','Biaya selesai berbeda dari biaya dialokasikan'],state=public(s),focus='maint')
        advance(s)
        completed=[t for t in s['tasks'] if t.get('completed_month')==s['month']]
        observed=s['month'] in (3,6,9,12) or bool(completed)
        node='observe' if observed else 'advance'
        add('virtual',node,f"Bulan {s['month']} / 12 · "+('pengamatan dan QA' if observed else 'lingkungan virtual berjalan'),
            'Pekerjaan selesai dan QA mencatat hasil target serta biaya. Akuisisi triwulanan memperbarui kondisi diketahui; forecast dihitung ulang.' if observed else 'Keadaan lingkungan dapat memburuk. Tanpa akuisisi atau QA baru, kondisi yang diketahui agen tetap berasal dari pengamatan terakhir.',
            [f"Tanggal virtual {public(s)['date']}",f"Kondisi diketahui NK {s['assets'][0]['observed']} dari bulan {s['assets'][0]['observed_month']}",f"Paket selesai pada langkah ini: {len(completed)}"],state=public(s),focus='uav' if observed else 'tls')
    results=compare(s,runs=100)
    add('virtual','results','Evaluasi akhir dan bandingkan strategi','Tiga strategi menggunakan baseline serta kejadian eksternal yang dipasangkan. Hasil perbandingan memakai pemeriksa virtual, bukan keputusan pengguna dalam run kerja.', ['Monitoring saja','Program tetap bulan 6','Kondisi & review · 100 run tiap strategi'],state=public(s),comparison=results,phase='complete',focus='coord')
    return dict(version='IBME-Guide-0.5',bridge=dict(id=b['id'],name=b['nama']),wbs=e['wbs_id'],packet=packet,frames=frames,notice='Demo baca saja: keputusan pemeriksa adalah skrip skenario; tidak menyimpan inspeksi, rencana, atau run kerja. Semua kondisi dan harga merupakan contoh.')

@bp.route('/prototype-guide')
@login_required
def index():
    return render_template('prototype_guide.html')

@bp.route('/api/prototype-guide/demo')
@login_required
def demo():
    try:return jsonify(build_demo())
    except ValueError as exc:return jsonify(error=str(exc)),400

@bp.route('/docs/demo-crack.png')
@login_required
def demo_image():
    return send_from_directory(Path(current_app.root_path)/'docs','CONTOH-SINTETIS-BUKAN-FOTO-LAPANGAN.png')
