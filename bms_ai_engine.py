"""
IBME 2.0 — Policy-Backed BMS AI Recommendation Engine
Mesin rekomendasi cerdas berbasis KEBIJAKAN UTAMA DISERTASI IBME (Tier-1, Rev. 2025):
  - IBME-POL-00: Kebijakan Utama & Matriks Sinkronisasi Regulasi Disertasi IBME 2.0
  - IBME-PED-01 & IBME-PED-02: Buku Pedoman WBS Struktur Atas & Bawah (Rev. 2025)
  - IBME-SOP-01: SOP Proses Bisnis (10+1 Fase) & 133 SOP Komponen WBS (Rev. 2025)
  - IBME-SMKK-01: Pedoman Terpadu SMK3/SMKK & Safety Plan IBPRP (Rev. 2025)
  - IBME-SMM-01: Manual SMM ISO 9001:2015, IK, Checklist & Rekaman Mutu (Rev. 2025)
Didukung 70 Acuan Regulasi Nasional & BUJT (Tier-2):
  - Pedoman Pemeriksaan Jembatan No. 01/P/BM/2022 & Buku Saku 1–2 (2021)
  - Pedoman Pemeliharaan Rutin (005-02/P/BM/2011), Berkala (005-03/P/BM/2011) & Manual 018/BM/2011
  - Petunjuk Teknis Rehabilitasi No. 020/BM/2009, Pd T-02-2004-B & Modul 2 BPSDM (2015)
  - Spesifikasi Khusus Divisi 10.b (SKh-2.10.b — SLA 7/14/28 Hari) & Spec Umum 2018 Rev.2 (16.1/SE/Db/2020)
  - Permen PUPR No. 10/2021 (SMKK), SE 24/SE/M/2015 (SHMS), SE 11/SE/Db/2021 (BIM), KPTS 159/2022 Rev. 238/2024
"""
import json
import os
from functools import lru_cache

KB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'bms_knowledge_base.json')

WBS_TO_DEFAULT_DAMAGE = {
    'WBS-1-1-1': ('501', 'Drainase Tersumbat'),
    'WBS-1-2-1': ('203', 'Korosi Tulangan'),
    'WBS-2-1-1': ('202', 'Retak (Crack)'),
    'WBS-2-2-1': ('201', 'Spalling'),
    'WBS-2-3-1': ('801', 'Kerusakan Siar Muai'),
    'WBS-2-4-1': ('601', 'Kerusakan Bearing'),
    'WBS-3-1-1': ('206', 'Deformasi'),
}

NK_LABELS = {
    0: 'Baik (NK 0)',
    1: 'Rusak Ringan (NK 1)',
    2: 'Rusak Sedang (NK 2)',
    3: 'Rusak Berat (NK 3)',
    4: 'Kritis (NK 4)',
    5: 'Runtuh / Tidak Berfungsi (NK 5)',
}


@lru_cache(maxsize=1)
def load_bms_kb():
    with open(KB_PATH, encoding='utf-8') as f:
        return json.load(f)


def _find_damage_rule(damage_type_or_code, wbs_id=None):
    kb = load_bms_kb()
    rules = kb.get('damage_rules', [])
    q = (str(damage_type_or_code or '')).strip().lower()
    if q:
        for r in rules:
            if r['damage_code'] == q or r['name'].lower() == q:
                return r
        for r in rules:
            if any(alias in q for alias in r.get('aliases', [])) or q in r['name'].lower():
                return r
    # fallback via WBS
    if wbs_id and wbs_id in WBS_TO_DEFAULT_DAMAGE:
        code, _ = WBS_TO_DEFAULT_DAMAGE[wbs_id]
        for r in rules:
            if r['damage_code'] == code:
                return r
    return rules[0]


def _find_element_meta(wbs_id):
    kb = load_bms_kb()
    for el in kb.get('bms_elements', []):
        if el['wbs_id'] == wbs_id:
            return el
    return {'bms_code': '3.410 / 3.500', 'wbs_id': wbs_id or 'WBS-2-1-1', 'name': 'Elemen Struktur Utama', 'komponen': 'Bangunan Atas'}


def _build_dissertation_policy_package(handling_category, is_darurat, el_meta):
    """Susun paket Kebijakan Referensi Utama Disertasi (Tier-1: Pedoman, SOP, SMK3/SMKK, SMM & SLA Divisi 10.b)."""
    kb = load_bms_kb()
    eff_cat = 'Penanganan Darurat' if is_darurat else handling_category
    komp = (el_meta.get('komponen') or '').lower()
    wbs_id = el_meta.get('wbs_id') or 'WBS-2-1-1'
    is_bawah = ('bawah' in komp) or ('fondasi' in komp) or ('sungai' in komp) or wbs_id.startswith('WBS-3-')

    ped_code = 'IBME-PED-02' if is_bawah else 'IBME-PED-01'
    ped_title = (
        'Buku Pedoman WBS Struktur Bawah (Rev. 2025)'
        if is_bawah else
        'Buku Pedoman WBS Struktur Atas (Rev. 2025)'
    )
    ped_dl = 'ibme-ped-02' if is_bawah else 'ibme-ped-01'

    sop_map = {
        'Pemeliharaan Rutin': ('IBME-SOP-01 · Proses X.3.2.1', 'SOP Pemeliharaan Rutin & SOP Komponen WBS (Rev. 2.0)', 'ibme-sop-01'),
        'Pemeliharaan Berkala': ('IBME-SOP-01 · Proses X.3.2.2', 'SOP Pemeliharaan Berkala & SOP Komponen WBS (Rev. 2.0)', 'ibme-sop-01'),
        'Rehabilitasi': ('IBME-SOP-01 · Proses X.3.3.1–4', 'SOP Klaster Rehabilitasi (Perbaikan Berat/Penggantian/Modifikasi/Penambahan)', 'ibme-sop-01'),
        'Penanganan Darurat': ('IBME-SOP-01 · Proses X.3.4.1 (Aktivitas 11)', 'SOP Penanganan Darurat Tabel A.20 BMS & 177/KPTS/2014', 'ibme-sop-01'),
    }
    sop_code, sop_title, sop_dl = sop_map.get(eff_cat, sop_map['Pemeliharaan Rutin'])

    smkk_dict = kb.get('dissertation_smkk_by_category', {})
    smkk = smkk_dict.get(eff_cat) or smkk_dict.get(handling_category) or {}

    smm_dict = kb.get('dissertation_smm_by_category', {})
    smm = smm_dict.get(eff_cat) or smm_dict.get(handling_category) or {}

    # Match relevant SLA items from Divisi 10.b
    sla_all = kb.get('div10b_sla_matrix', [])
    sla_hits = [s for s in sla_all if wbs_id in s.get('wbs_ids', [])]
    if not sla_hits:
        sla_hits = sla_all[:2]
    sla_best = sla_hits[0] if sla_hits else {'indikator': 'Pemenuhan Kinerja Elemen Jembatan', 'sla_hari': 28, 'metode': 'Inspeksi visual'}

    return {
        'master_policy': {'code': 'IBME-POL-00', 'title': 'Kebijakan Utama Disertasi IBME 2.0 (Rev. 2025)', 'download_id': 'ibme-pol-00'},
        'pedoman': {
            'code': ped_code,
            'title': ped_title,
            'scope': f"Acuan syarat pelaksanaan, mutu material & ambang teknis untuk elemen [{el_meta.get('bms_code', '-')}] {el_meta.get('name', 'Struktur')}.",
            'download_id': ped_dl,
        },
        'sop': {
            'code': sop_code,
            'title': sop_title,
            'scope': f"Alur swimlane pelaksana (Deputi → Supervisor → Tim Inspektur → Pihak Ketiga) + SOP Komponen WBS {wbs_id}.",
            'download_id': sop_dl,
        },
        'smkk': {
            'code': f"IBME-SMKK-01 · {smkk.get('ibprp_code', 'K3-BMS')}",
            'risk_level': smkk.get('risk_level', 'Terkendali'),
            'hazard': smkk.get('hazard', ''),
            'apd_wajib': smkk.get('apd_wajib', []),
            'rmllp': smkk.get('rmllp', ''),
            'safety_resource': smkk.get('safety_resource', ''),
            'cost_components': smkk.get('cost_components', ''),
            'download_id': 'ibme-smkk-01',
        },
        'smm': {
            'code': smm.get('smm_doc', 'IBME-SMM-01'),
            'iso_clauses': smm.get('iso_clauses', 'ISO 9001:2015'),
            'qc_acceptance': smm.get('qc_acceptance', ''),
            'sla_target': smm.get('sla_target', f"Maks. {sla_best.get('sla_hari', 28)} hari"),
            'quality_record': smm.get('quality_record', ''),
            'download_id': 'ibme-smm-01',
        },
        'sla_div10b': sla_best,
    }


def _match_policy_citations(ref_keywords, handling_category, is_bawah=False):
    """Tarik entri katalog dokumen referensi kebijakan: Tier-1 Disertasi (Utama) + Tier-2 Regulasi Nasional/BUJT."""
    kb = load_bms_kb()
    catalog = kb.get('policy_catalog', [])
    matched = []
    seen = set()

    # 1. Selalu sertakan Referensi Utama Disertasi (Tier-1) terlebih dahulu
    tier1_wanted = ['IBME-POL-00', 'IBME-PED-02' if is_bawah else 'IBME-PED-01', 'IBME-SOP-01', 'IBME-SMKK-01', 'IBME-SMM-01']
    for rid in tier1_wanted:
        for doc in catalog:
            if doc['ref_id'] == rid and rid not in seen:
                matched.append(doc)
                seen.add(rid)
                break

    # 2. Tambahkan acuan Tier-2 (Regulasi Nasional & BUJT) yang paling relevan
    tier2_limit = 9
    for kw in ref_keywords:
        kl = kw.lower()
        for doc in catalog:
            if doc['ref_id'] in seen:
                continue
            hay = f"{doc['code']} {doc['title']} {doc['bms_phase']}".lower()
            tokens = [t for t in kl.replace('(', ' ').replace(')', ' ').replace(',', ' ').split() if len(t) >= 4]
            if any(t in hay for t in tokens[:3]):
                matched.append(doc)
                seen.add(doc['ref_id'])
                break
        if len(matched) >= tier2_limit:
            break

    phase_map = {
        'Pemeliharaan Rutin': ['Pemeliharaan Rutin', 'Pemeriksaan'],
        'Pemeliharaan Berkala': ['Pemeliharaan Berkala', 'Pemeriksaan'],
        'Rehabilitasi': ['Rehabilitasi', 'Pemeriksaan', 'SHMS, BIM & WIM'],
        'Penanganan Darurat': ['Darurat & K3/Lalin', 'Rehabilitasi', 'Pemeriksaan'],
    }
    for ph in phase_map.get(handling_category, ['Pemeriksaan']):
        for doc in catalog:
            if doc['ref_id'] in seen:
                continue
            if doc['bms_phase'] == ph:
                matched.append(doc)
                seen.add(doc['ref_id'])
                if len(matched) >= tier2_limit:
                    break
        if len(matched) >= tier2_limit:
            break

    return matched[:tier2_limit]


def classify_bridge_bms(bridge: dict) -> dict:
    """
    Klasifikasikan jembatan sesuai taksonomi BMS Bina Marga:
    - Pemeliharaan Rutin (NK 0-1 atau rutin preventif non-struktural)
    - Pemeliharaan Berkala (NK 2 periodik terencana / pemeliharaan khusus investigatif)
    - Rehabilitasi (NK >= 3, flag rehabilitasi, atau tindak lanjut struktural pasca penanganan darurat)
    Plus indikator terpisah is_darurat untuk Tindakan Darurat Tabel A.20.
    """
    nk = int(bridge.get('nilai_kondisi') or 0)
    rehab = bool(bridge.get('rehabilitasi'))
    darurat = bool(bridge.get('penanganan_darurat'))
    khusus = bool(bridge.get('pml_khusus'))
    rutin = bool(bridge.get('pml_rutin'))
    tahun = int(bridge.get('tahun_bangun') or 2010)
    kat = bridge.get('kategori_aset') or ''

    if rehab or nk >= 3 or darurat:
        reason_parts = []
        if darurat:
            reason_parts.append('Flag Penanganan Darurat aktif (wajib Tindakan Darurat BMS Tabel A.20)')
        if rehab:
            reason_parts.append('Masuk program Rehabilitasi/Penggantian BUJT')
        if nk >= 3:
            reason_parts.append(f'Nilai Kondisi NK {nk} (Rusak Berat)')
        return {
            'primary_category': 'Rehabilitasi',
            'bms_bucket': 'rehabilitasi',
            'is_darurat': darurat,
            'priority': 'P1' if (darurat or nk >= 4) else 'P2',
            'priority_label': 'P1 — Darurat (< 7 Hari)' if darurat else 'P2 — Rehabilitasi Prioritas',
            'inspection_next': 'Pemeriksaan Khusus (NDT / Uji Beban)',
            'reason': '; '.join(reason_parts) + ' — sesuai Buku Saku 1 BMS 2021 Tabel A.23 & Juknis 020/BM/2009.'
        }

    # NK 0-1 -> pasti Pemeliharaan Rutin
    if nk <= 1:
        return {
            'primary_category': 'Pemeliharaan Rutin',
            'bms_bucket': 'rutin',
            'is_darurat': False,
            'priority': 'P3',
            'priority_label': 'P3 — Pemeliharaan Rutin Terjadwal',
            'inspection_next': 'Pemeriksaan Rutin Tahunan',
            'reason': f'Nilai Kondisi NK {nk} (Baik/Ringan) — pemeliharaan preventif rutin sesuai UPR.03.1 & Manual 018/BM/2011 Subbab 8.2.'
        }

    # NK == 2: Pisahkan Pemeliharaan Rutin vs Pemeliharaan Berkala secara teknis berdasarkan BMS
    # Berkala: pml_khusus, struktur kompleks/utama (Interchange, Sungai/Kanal, Flyover, Box Culvert),
    # umur struktur > 20 tahun (<=2005), atau aset tanpa flag pml_rutin (memerlukan paket periodik).
    is_berkala = (
        khusus
        or (not rutin)
        or (tahun <= 2005)
        or (kat in ('Interchange', 'Sungai / Kanal', 'Railway / Flyover', 'Box Culvert'))
    )
    if is_berkala:
        why = []
        if khusus:
            why.append('Flag Pemeliharaan Khusus aktif')
        if tahun <= 2005:
            why.append(f'Umur struktur >20 thn (Thn {tahun})')
        if kat in ('Interchange', 'Sungai / Kanal', 'Railway / Flyover', 'Box Culvert'):
            why.append(f'Struktur {kat} butuh siklus periodik')
        if not why:
            why.append('NK 2 (Rusak Sedang) masuk siklus pemeliharaan periodik 5–8 tahun')
        return {
            'primary_category': 'Pemeliharaan Berkala',
            'bms_bucket': 'berkala',
            'is_darurat': False,
            'priority': 'P2' if khusus else 'P3',
            'priority_label': 'P2 — Berkala + Pemeriksaan Khusus' if khusus else 'P3 — Pemeliharaan Berkala (NK 2)',
            'inspection_next': 'Pemeriksaan Khusus (NDT)' if khusus else 'Pemeriksaan Detail (Siklus ≤ 5 Thn)',
            'reason': '; '.join(why) + ' — sesuai Manual 018/BM/2011 Subbab 8.3 & Buku Saku 1 BMS 2021 Tabel A.23.'
        }

    return {
        'primary_category': 'Pemeliharaan Rutin',
        'bms_bucket': 'rutin',
        'is_darurat': False,
        'priority': 'P3',
        'priority_label': 'P3 — Pemeliharaan Rutin Preventif',
        'inspection_next': 'Pemeriksaan Rutin Tahunan',
        'reason': f'NK 2 non-struktural pada {kat or "jembatan standar"} (Thn {tahun}) dengan flag Rutin BUJT — pembersihan, drainase 4-bulanan, sealant & patching ringan per UPR.03.1 & 018/BM/2011 Subbab 8.2.'
    }


def _estimate_shms_level(nk, is_darurat, bridge_type='', panjang=60):
    kb = load_bms_kb()
    levels = kb['shms_levels']
    if is_darurat or nk >= 4:
        return levels[3]  # Level 4
    if nk >= 3 or (panjang and float(panjang) >= 120) or 'box girder' in (bridge_type or '').lower():
        return levels[2]  # Level 3
    if nk == 2:
        return levels[1]  # Level 2
    return levels[0]      # Level 1


def _estimate_budget(category, is_darurat, panjang=60, lebar=14):
    area = max(120.0, float(panjang or 60) * float(lebar or 14))
    if is_darurat:
        low = int(round(area * 0.45 / 10) * 10)
        high = int(round(area * 1.15 / 10) * 10)
        return f"Rp {max(250, low):,} – {max(650, high):,} Juta (Darurat + Pengamanan Lalin & Rehabilitasi Awal)"
    if category == 'Rehabilitasi':
        low = int(round(area * 0.95 / 10) * 10)
        high = int(round(area * 2.10 / 10) * 10)
        return f"Rp {max(650, low):,} – {max(1850, high):,} Juta (Paket Rehabilitasi Struktural per Permen PUPR 8/2023)"
    if category == 'Pemeliharaan Berkala':
        low = int(round(area * 0.22 / 10) * 10)
        high = int(round(area * 0.55 / 10) * 10)
        return f"Rp {max(140, low):,} – {max(480, high):,} Juta (Paket Pemeliharaan Berkala / Periodik)"
    low = int(round(area * 0.05 / 5) * 5)
    high = int(round(area * 0.14 / 5) * 5)
    return f"Rp {max(35, low):,} – {max(145, high):,} Juta (Paket Pemeliharaan Rutin Tahunan)"


def recommend_for_bridge(bridge: dict, elements=None, inspections=None) -> dict:
    """Bangun rekomendasi AI BMS lengkap berbasis regulasi untuk 1 aset jembatan."""
    kb = load_bms_kb()
    cls = classify_bridge_bms(bridge)
    nk = int(bridge.get('nilai_kondisi') or 0)

    # Tentukan elemen kritis dan jenis kerusakan dominan
    crit_wbs = 'WBS-2-2-1'
    crit_el_name = 'Struktur Lantai'
    crit_nk = nk
    dmg_type = None

    if inspections:
        # pilih inspeksi dengan NK tertinggi / terbaru
        top_insp = sorted(inspections, key=lambda x: (-(int(x.get('nk') or 0)), x.get('tanggal') or ''), reverse=False)[0]
        crit_wbs = top_insp.get('wbs_id') or crit_wbs
        crit_el_name = top_insp.get('elemen') or crit_el_name
        crit_nk = max(nk, int(top_insp.get('nk') or 0))
        dmg_type = top_insp.get('jenis_kerusakan')
    elif elements:
        top_el = max(elements, key=lambda x: int(x.get('nk') or 0))
        crit_wbs = top_el.get('wbs_id') or crit_wbs
        crit_el_name = top_el.get('nama') or crit_el_name
        crit_nk = max(nk, int(top_el.get('nk') or 0))

    el_meta = _find_element_meta(crit_wbs)
    dmg_rule = _find_damage_rule(dmg_type, crit_wbs)

    cat = cls['primary_category']
    proc_key = 'Rehabilitasi' if (cat == 'Rehabilitasi' or cls['is_darurat']) else cat
    sop_steps = list(dmg_rule['procedures'].get(proc_key, []))

    # Tambahkan SOP lintas-elemen berdasarkan kategori BMS
    cat_meta = kb['handling_categories'][cat]
    if cls['is_darurat']:
        sop_steps = [
            "LANGKAH DARURAT (0–24 Jam): Aktifkan Manajemen Lalu Lintas Daerah Pekerjaan (207/KPTS/2016) & terapkan opsi Tindakan Darurat BMS Tabel A.20 (pembatasan beban / penutupan parsial / shoring sementara)."
        ] + sop_steps

    # Estimasi S-R-K-F-P sintetis yang konsisten dengan NK
    srkfp = {
        'S': 1 if (cls['is_darurat'] or crit_nk >= 4) else 0,
        'R': 1 if crit_nk >= 3 else 0,
        'K': 1 if crit_nk >= 2 else 0,
        'F': 1 if (crit_nk >= 3 or bridge.get('rehabilitasi')) else 0,
        'P': 1 if (crit_nk >= 2 or cls['is_darurat']) else 0,
    }
    srkfp_total = sum(srkfp.values())

    shms = _estimate_shms_level(crit_nk, cls['is_darurat'], bridge.get('tipe'), bridge.get('panjang'))
    ref_keywords = list(dmg_rule.get('refs', [])) + list(cat_meta.get('refs', []))
    is_bawah = ('bawah' in (el_meta.get('komponen') or '').lower()) or crit_wbs.startswith('WBS-3-')
    citations = _match_policy_citations(ref_keywords, 'Penanganan Darurat' if cls['is_darurat'] else cat, is_bawah=is_bawah)
    dis_pkg = _build_dissertation_policy_package(cat, cls['is_darurat'], el_meta)

    emergency_opts = kb['emergency_options'][:4] if cls['is_darurat'] else []

    return {
        'bridge_id': bridge.get('id'),
        'bridge_nama': bridge.get('nama'),
        'sta_km': bridge.get('sta_km'),
        'nk_asset': nk,
        'nk_critical_element': crit_nk,
        'nk_label': NK_LABELS.get(min(5, crit_nk), f'NK {crit_nk}'),
        'classification': cls,
        'handling_primary': cat,
        'handling_badge_color': cat_meta['color'],
        'handling_summary': cat_meta['summary'],
        'is_darurat': cls['is_darurat'],
        'srkfp': srkfp,
        'srkfp_total': srkfp_total,
        'critical_element': {
            'wbs_id': crit_wbs,
            'bms_code': el_meta['bms_code'],
            'nama': crit_el_name,
            'komponen': el_meta['komponen'],
            'damage_code': dmg_rule['damage_code'],
            'damage_name': dmg_rule['name'],
        },
        'dissertation_policy_package': dis_pkg,
        'repair_sop': sop_steps,
        'ndt_tools': dmg_rule.get('ndt_tools', []),
        'emergency_options': emergency_opts,
        'shms_recommendation': shms,
        'bim_note': 'Integrasikan temuan kerusakan, koordinat WBS/BMS, dan jadwal penanganan ke model BIM 3D (LOD 350–500) sesuai IBME-POL-00 & SE Dirjen Bina Marga No. 11/SE/Db/2021.',
        'traffic_k3_note': f"Acuan Utama IBME-SMKK-01 ({dis_pkg['smkk']['code']}): {dis_pkg['smkk']['rmllp']}",
        'budget_estimate': _estimate_budget(cat, cls['is_darurat'], bridge.get('panjang'), bridge.get('lebar')),
        'citations': citations,
    }


def recommend_custom(payload: dict) -> dict:
    """
    Mesin rekomendasi AI interaktif berdasarkan input kondisi lapangan:
    - wbs_id (mis. WBS-2-1-1)
    - damage_type (mis. Retak (Crack) / 202)
    - S, R, K, F, P (0/1) atau nk (0-5)
    - crack_width_mm (opsional, untuk kriteria I/II/III 020/BM/2009)
    - damage_pct (opsional, % luas kerusakan)
    - bridge_type, panjang, lebar, is_emergency
    """
    kb = load_bms_kb()
    wbs_id = payload.get('wbs_id') or 'WBS-2-1-1'
    dmg_input = payload.get('damage_type') or payload.get('damage_code') or ''
    crack_mm = float(payload.get('crack_width_mm') or 0)
    dmg_pct = float(payload.get('damage_pct') or 0)
    is_emergency = bool(payload.get('is_emergency'))

    # Hitung NK dari S-R-K-F-P bila dikirim, jika tidak pakai nk eksplisit
    if any(k in payload for k in ('S', 'R', 'K', 'F', 'P')):
        srkfp = {
            'S': 1 if int(payload.get('S') or 0) else 0,
            'R': 1 if int(payload.get('R') or 0) else 0,
            'K': 1 if (int(payload.get('K') or 0) or dmg_pct >= 30) else 0,
            'F': 1 if int(payload.get('F') or 0) else 0,
            'P': 1 if int(payload.get('P') or 0) else 0,
        }
        nk = sum(srkfp.values())
    else:
        nk = max(0, min(5, int(payload.get('nk') if payload.get('nk') is not None else 2)))
        srkfp = {
            'S': 1 if (nk >= 4 or is_emergency) else 0,
            'R': 1 if nk >= 3 else 0,
            'K': 1 if (nk >= 2 or dmg_pct >= 30) else 0,
            'F': 1 if nk >= 3 else 0,
            'P': 1 if nk >= 1 else 0,
        }

    # Override darurat jika S=1 atau NK>=4
    if srkfp['S'] == 1 or nk >= 4:
        is_emergency = True

    el_meta = _find_element_meta(wbs_id)
    dmg_rule = _find_damage_rule(dmg_input, wbs_id)

    # Kriteria khusus retak dari 020/BM/2009 & 018/BM/2011
    crack_criterion = None
    if dmg_rule['damage_code'] == '202' and crack_mm > 0:
        if crack_mm > 2.0 or (crack_mm >= 0.25 and dmg_pct > 50):
            crack_criterion = 'Kriteria III (>2,0 mm atau >50% / bocor aktif) — Wajib Bongkar & Cor Ulang Struktural (Rehabilitasi)'
            nk = max(nk, 3)
        elif crack_mm > 0.25 or dmg_pct >= 30:
            crack_criterion = 'Kriteria II (0,25–2,0 mm atau ~30–50%) — Injeksi Epoksi + Perkuatan CFRP / Steel Plate Bonding (Rehabilitasi)'
            nk = max(nk, 3)
        elif crack_mm >= 0.1:
            crack_criterion = 'Kriteria I (0,10–0,25 mm, <30%) — Injeksi Epoksi Bertekanan, Spasi Packer 30 cm (Pemeliharaan Berkala)'
            nk = max(nk, 2)
        else:
            crack_criterion = 'Retak Rambut (<0,10 mm) — Pembersihan & Surface Sealant / Waterproofing (Pemeliharaan Rutin)'

    # Tentukan kategori penanganan BMS
    if is_emergency or nk >= 3:
        cat = 'Rehabilitasi'
        bucket = 'rehabilitasi'
        priority = 'P1' if is_emergency else 'P2'
        priority_label = 'P1 — Penanganan Darurat + Rehabilitasi' if is_emergency else 'P2 — Rehabilitasi Struktural'
        insp_next = 'Pemeriksaan Khusus (NDT / Core Drill / Uji Beban)'
        rationale = f"NK {nk} ({NK_LABELS.get(nk)}) dengan parameter S={srkfp['S']}, R={srkfp['R']}, K={srkfp['K']}, F={srkfp['F']}, P={srkfp['P']} masuk kategori Rehabilitasi terpisah dari pemeliharaan rutin/berkala (Buku Saku 1 BMS 2021 Tabel A.23 & Juknis 020/BM/2009)."
    elif nk == 2:
        cat = 'Pemeliharaan Berkala'
        bucket = 'berkala'
        priority = 'P3'
        priority_label = 'P3 — Pemeliharaan Berkala Terencana'
        insp_next = 'Pemeriksaan Detail (Siklus ≤ 5 Thn)'
        rationale = f"NK 2 (Rusak Sedang) pada elemen {el_meta['bms_code']} {el_meta['name']} direkomendasikan masuk program Pemeliharaan Berkala sesuai Manual 018/BM/2011 Subbab 8.3 & Tabel A.23."
    else:
        cat = 'Pemeliharaan Rutin'
        bucket = 'rutin'
        priority = 'P3'
        priority_label = 'P3 — Pemeliharaan Rutin Preventif'
        insp_next = 'Pemeriksaan Rutin Tahunan'
        rationale = f"NK {nk} (Baik / Rusak Ringan) ditangani melalui Pemeliharaan Rutin preventif sesuai UPR.03.1, UPR.03.3 & Manual 018/BM/2011 Subbab 8.2."

    cat_meta = kb['handling_categories'][cat]
    sop_steps = list(dmg_rule['procedures'].get(cat, []))
    if crack_criterion:
        sop_steps = [f"KLASIFIKASI RETAK (Juknis 020/BM/2009): {crack_criterion}."] + sop_steps
    if is_emergency:
        sop_steps = [
            "TINDAKAN DARURAT SEGERA (Tabel A.20 BMS): Terapkan pembatasan beban / penutupan parsial lajur / shoring sementara & manajemen lalu lintas 207/KPTS/2016 sebelum pekerjaan struktural dimulai."
        ] + sop_steps

    shms = _estimate_shms_level(nk, is_emergency, payload.get('bridge_type', ''), payload.get('panjang', 65))
    ref_keywords = list(dmg_rule.get('refs', [])) + list(cat_meta.get('refs', []))
    is_bawah = ('bawah' in (el_meta.get('komponen') or '').lower()) or el_meta['wbs_id'].startswith('WBS-3-')
    citations = _match_policy_citations(ref_keywords, 'Penanganan Darurat' if is_emergency else cat, is_bawah=is_bawah)
    dis_pkg = _build_dissertation_policy_package(cat, is_emergency, el_meta)

    return {
        'mode': 'custom',
        'nk_computed': nk,
        'nk_label': NK_LABELS.get(nk, f'NK {nk}'),
        'srkfp': srkfp,
        'crack_criterion': crack_criterion,
        'handling_primary': cat,
        'bms_bucket': bucket,
        'handling_badge_color': cat_meta['color'],
        'handling_summary': cat_meta['summary'],
        'is_darurat': is_emergency,
        'priority': priority,
        'priority_label': priority_label,
        'inspection_next': insp_next,
        'rationale': rationale,
        'critical_element': {
            'wbs_id': el_meta['wbs_id'],
            'bms_code': el_meta['bms_code'],
            'nama': el_meta['name'],
            'komponen': el_meta['komponen'],
            'damage_code': dmg_rule['damage_code'],
            'damage_name': dmg_rule['name'],
        },
        'dissertation_policy_package': dis_pkg,
        'repair_sop': sop_steps,
        'ndt_tools': dmg_rule.get('ndt_tools', []),
        'emergency_options': kb['emergency_options'] if is_emergency else [],
        'shms_recommendation': shms,
        'bim_note': 'Dokumentasikan parameter S-R-K-F-P & paket penanganan ke dalam BIM Common Data Environment (CDE) sesuai IBME-POL-00 & SE Dirjen Bina Marga No. 11/SE/Db/2021.',
        'traffic_k3_note': f"Acuan Utama IBME-SMKK-01 ({dis_pkg['smkk']['code']}): {dis_pkg['smkk']['rmllp']}",
        'budget_estimate': _estimate_budget(cat, is_emergency, payload.get('panjang', 65), payload.get('lebar', 14)),
        'citations': citations,
    }


def get_policy_catalog(phase=None, query=None):
    kb = load_bms_kb()
    docs = kb.get('policy_catalog', [])
    out = []
    q = (query or '').strip().lower()
    p = (phase or '').strip().lower()
    for d in docs:
        if p and p != 'all' and d['bms_phase'].lower() != p:
            continue
        if q and not (q in d['title'].lower() or q in d['code'].lower() or q in d['bms_phase'].lower() or q in d['source'].lower()):
            continue
        out.append(d)
    return out
