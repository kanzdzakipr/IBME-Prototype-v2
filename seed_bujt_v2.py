"""
IBME 2.0 - Anonymized BUJT 75-Bridge Portfolio Dataset Generator & Seeder
Mengonversi 75 baris dataset inspeksi BUJT menjadi dataset demo teranonimisasi
(Koridor Tol Alpha / BUJT-01) lengkap dengan:
- data/bridge_elements.json (75 aset + profil elemen WBS)
- Tabel jembatan (metadata penuh BUJT + koordinat koridor sintetis)
- Tabel inspeksi (log inspeksi struktural multi-elemen 2025–2026)
- Tabel risk_register (skor risiko S×P×I, prioritas P1–P3, status)
- Tabel pemeliharaan (paket pekerjaan rutin, khusus, rehabilitasi, darurat)
"""
import json
import math
import os
import random
import sqlite3
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'data', 'bridge.db')
JSON_PATH = os.path.join(BASE_DIR, 'data', 'bridge_elements.json')

RUAS_ANON = 'KORIDOR TOL ALPHA (BUJT-01)'

# 75 baris dataset BUJT yang telah disamarkan nama entitas/lokasi spesifiknya,
# mempertahankan pola KM/STA, tipe struktur, tanggal inspeksi, 4 flag penanganan,
# Nilai Kondisi (NK), serta tanggal Created & Updated.
# Format tuple:
# (no, nama_anon, kategori, km_num, sta_str, tgl_insp,
#  pml_rutin, pml_khusus, rehabilitasi, darurat, nk, created, updated, status_bujt)
RAW_BUJT_75 = [
    (1,  'Jembatan Overpass Sektor Tengah KM 25+428',          'Overpass',         25.428, '25+400', '2025-07-09', True,  False, False, False, 2, '2025-11-03', '2026-09-16', 'Draft'),
    (2,  'Jembatan Jalan Lokal Sektor-C KM 35+300',            'Local Road',       35.300, '35+300', '2025-07-02', True,  False, False, False, 2, '2025-11-03', '2025-11-03', 'Draft'),
    (3,  'Jembatan Jalan Lokal Sektor Timur KM 63+781',        'Local Road',       63.781, '63+780', '2025-07-18', False, False, True,  False, 3, '2025-11-03', '2025-11-03', 'Draft'),
    (4,  'Jembatan Overpass Sektor Tengah KM 28+077',          'Overpass',         28.077, '28+000', '2025-07-01', True,  False, False, False, 2, '2025-11-03', '2026-09-16', 'Draft'),
    (5,  'JPO Koridor Tengah KM 26+121',                       'JPO',              26.121, '26+100', '2025-07-03', False, False, True,  True,  2, '2025-11-03', '2026-09-14', 'Draft'),
    (6,  'Jembatan Jalan Lokal Sektor-C KM 32+550',            'Local Road',       32.550, '32+550', '2025-06-30', True,  False, False, False, 2, '2025-11-03', '2026-09-15', 'Draft'),
    (7,  'Jembatan Jalan Lokal Sektor-D KM 55+215',            'Local Road',       55.215, '55+200', '2025-06-24', True,  False, False, False, 2, '2025-11-03', '2025-11-03', 'Draft'),
    (8,  'Jembatan Overpass Sektor Barat KM 17+020',           'Overpass',         17.020, '17+000', '2025-07-11', True,  False, False, False, 2, '2025-11-03', '2026-09-14', 'Draft'),
    (9,  'Jembatan Kawasan Industri-A KM 31+776',              'Overpass',         31.776, '31+780', '2025-07-21', True,  False, False, False, 2, '2025-11-03', '2026-09-15', 'Draft'),
    (10, 'Jembatan Sungai Sektor Tengah (Jalur A) KM 28+597',  'Sungai / Kanal',   28.597, '28+600', '2025-08-01', False, True,  False, False, 2, '2025-10-28', '2025-10-29', 'Draft'),
    (11, 'JPO Sektor Barat KM 17+630',                         'JPO',              17.630, '17+600', '2025-07-10', False, False, False, True,  2, '2025-10-28', '2026-09-14', 'Draft'),
    (12, 'Jembatan Overpass Sektor Tengah KM 21+578',          'Overpass',         21.578, '21+550', '2025-07-10', True,  False, False, False, 2, '2025-10-28', '2026-09-16', 'Draft'),
    (13, 'Jembatan Interchange Simpang-C KM 31+260',           'Interchange',      31.260, '31+260', '2025-07-02', True,  False, False, False, 2, '2025-10-28', '2025-10-28', 'Draft'),
    (14, 'Jembatan Jalan Desa Sektor-D KM 59+220',             'Local Road',       59.220, '59+220', '2025-07-18', False, False, False, False, 2, '2025-10-28', '2026-09-14', 'Draft'),
    (15, 'Jembatan Interchange Simpang-B KM 24+635',           'Interchange',      24.635, '24+650', '2025-07-16', True,  False, False, False, 2, '2025-10-28', '2026-09-16', 'Draft'),
    (16, 'Jembatan Jalan Lokal Sektor-D KM 58+357',            'Local Road',       58.357, '58+360', '2025-07-14', False, False, False, False, 2, '2025-10-28', '2026-09-14', 'Draft'),
    (17, 'Jembatan Kanal Bendung Timur KM 57+615',             'Sungai / Kanal',   57.615, '57+615', '2025-07-14', True,  False, False, False, 2, '2025-10-27', '2025-10-28', 'Draft'),
    (18, 'Jembatan Interchange Simpang-A2 KM 17+008',          'Interchange',      17.008, '17+000', '2025-07-11', True,  False, False, False, 2, '2025-10-27', '2026-09-16', 'Draft'),
    (19, 'Jembatan Jalan Lokal Sektor-D KM 56+195',            'Local Road',       56.195, '56+200', '2025-07-14', True,  False, False, False, 2, '2025-10-27', '2025-10-27', 'Draft'),
    (20, 'Jembatan Jalan Lokal Sektor-D KM 56+120',            'Local Road',       56.120, '56+120', '2025-07-18', False, False, True,  False, 3, '2025-10-27', '2026-09-14', 'Draft'),
    (21, 'Jembatan Overpass Permukiman Timur KM 20+335',       'Overpass',         20.335, '20+350', '2025-07-10', True,  False, False, False, 2, '2025-10-27', '2025-10-27', 'Draft'),
    (22, 'JPO Sektor Tengah KM 22+796',                        'JPO',              22.796, '22+800', '2025-07-09', True,  False, False, False, 2, '2025-10-27', '2026-09-14', 'Draft'),
    (23, 'Jembatan Overpass Akses Timur-A KM 16+351',          'Overpass',         16.351, '16+350', '2025-07-16', True,  False, False, False, 2, '2025-10-27', '2026-09-14', 'Draft'),
    (24, 'Jembatan Jalan Lokal Sektor Timur KM 61+760',        'Local Road',       61.760, '61+760', '2025-07-18', True,  False, False, False, 2, '2025-10-27', '2026-09-14', 'Draft'),
    (25, 'Jembatan Overpass Sektor Barat KM 18+367',           'Overpass',         18.367, '18+350', '2025-07-10', False, False, False, True,  2, '2025-10-27', '2026-09-14', 'Draft'),
    (26, 'JPO Koridor Tengah KM 27+200',                       'JPO',              27.200, '27+200', '2025-07-03', False, False, False, False, 2, '2025-10-27', '2026-09-14', 'Draft'),
    (27, 'Jembatan Overpass Sektor Barat KM 13+890',           'Overpass',         13.890, '13+890', '2025-07-15', True,  False, False, False, 2, '2025-10-27', '2026-09-14', 'Draft'),
    (28, 'Jembatan Kawasan Sentra Timur KM 37+450',            'Overpass',         37.450, '37+450', '2025-06-20', True,  False, False, False, 2, '2025-10-27', '2026-09-15', 'Draft'),
    (29, 'JPO Sektor Barat KM 12+645',                         'JPO',              12.645, '12+650', '2025-07-21', True,  False, False, False, 2, '2025-10-27', '2025-10-27', 'Draft'),
    (30, 'Jembatan Overpass Arteri Kota-B KM 14+600',          'Overpass',         14.600, '14+600', '2025-07-16', False, False, False, True,  2, '2025-10-27', '2026-09-16', 'Draft'),
    (31, 'Jembatan Interchange Simpang-A1 (Jalur A) KM 13+380','Interchange',      13.380, '13+380', '2025-07-17', False, False, False, True,  2, '2025-10-27', '2026-09-10', 'Draft'),
    (32, 'Jembatan Interchange Simpang Akhir KM 67+795',       'Interchange',      67.795, '68+000', '2025-07-28', True,  False, False, False, 2, '2025-10-27', '2026-09-14', 'Draft'),
    (33, 'Flyover Perlintasan Rel & Jalan Lokal KM 73+000',    'Railway / Flyover',73.000, '73+000', '2025-07-29', True,  False, False, False, 2, '2025-10-27', '2025-10-27', 'Draft'),
    (34, 'Jembatan Jalan Lokal Sektor Timur KM 60+300',        'Local Road',       60.300, '60+300', '2025-07-18', False, False, True,  False, 3, '2025-10-27', '2026-09-14', 'Draft'),
    (35, 'Box Culvert Ramp Timur Sektor-A KM 09+776',          'Box Culvert',       9.776, '09+780', '2025-07-29', False, False, False, True,  3, '2025-10-27', '2026-09-10', 'Draft'),
    (36, 'Jembatan Kanal Timur-2 KM 42+925',                   'Sungai / Kanal',   42.925, '42+925', '2025-08-05', True,  False, False, False, 2, '2025-10-27', '2026-09-15', 'Draft'),
    (37, 'Jembatan Jalan Lokal Sektor-C KM 37+900',            'Local Road',       37.900, '37+900', '2025-06-20', True,  False, False, False, 2, '2025-10-24', '2026-09-15', 'Draft'),
    (38, 'Jembatan Jalan Lokal Sektor-C KM 33+975',            'Local Road',       33.975, '33+975', '2025-06-30', False, False, False, False, 2, '2025-10-24', '2026-09-15', 'Draft'),
    (39, 'Jembatan IC Akses Tol Selatan KM 34+700',            'Interchange',      34.700, '34+700', '2025-06-25', True,  False, False, False, 2, '2025-10-24', '2026-09-15', 'Draft'),
    (40, 'Jembatan Interchange Simpang-D2 KM 54+358',          'Interchange',      54.358, '54+360', '2025-06-24', False, False, False, True,  2, '2025-10-24', '2025-10-24', 'Draft'),
    (41, 'Jembatan Sektor Industri Tengah (Jalur A) KM 36+737','Overpass',         36.737, '36+740', '2025-06-20', True,  False, False, False, 2, '2025-10-24', '2026-09-15', 'Draft'),
    (42, 'Jembatan Jalan Lokal Sektor-D KM 50+700',            'Local Road',       50.700, '50+700', '2025-06-23', False, False, False, False, 2, '2025-10-24', '2026-09-15', 'Draft'),
    (43, 'Box Underpass Sektor-D KM 49+844',                   'Box Culvert',      49.844, '49+850', '2025-06-23', False, False, False, True,  2, '2025-10-24', '2025-10-24', 'Draft'),
    (44, 'Jembatan Interchange Simpang-D1 KM 47+130',          'Interchange',      47.130, '47+130', '2025-06-23', False, False, False, True,  2, '2025-10-24', '2026-09-15', 'Draft'),
    (45, 'Jembatan Sektor Industri Tengah (Jalur B) KM 36+737','Overpass',         36.737, '36+740', '2025-06-19', False, False, False, False, 2, '2025-10-24', '2026-09-15', 'Draft'),
    (46, 'Jembatan Overpass Sektor Barat KM 15+410',           'Overpass',         15.410, '15+400', '2025-07-15', False, False, False, False, 2, '2025-10-24', '2025-10-24', 'Draft'),
    (47, 'Jembatan Overpass Sektor Tengah KM 23+482',          'Overpass',         23.482, '23+500', '2025-07-07', True,  False, False, False, 2, '2025-10-23', '2026-09-16', 'Draft'),
    (48, 'Jembatan Simpang Lintas Selatan KM 67+250',          'Interchange',      67.250, '67+250', '2025-07-25', False, False, False, False, 2, '2025-10-23', '2026-09-14', 'Draft'),
    (49, 'Jembatan Jalan Desa Sektor-D KM 55+829',             'Local Road',       55.829, '55+830', '2025-07-14', True,  False, False, False, 2, '2025-10-23', '2025-10-24', 'Draft'),
    (50, 'Jembatan Kanal Industri-B KM 51+000',                'Sungai / Kanal',   51.000, '51+000', '2025-06-24', True,  False, False, False, 2, '2025-10-23', '2026-09-15', 'Draft'),
    (51, 'Jembatan Kanal Irigasi Timur KM 62+720',             'Sungai / Kanal',   62.720, '62+720', '2025-07-31', False, False, False, True,  2, '2025-10-23', '2026-09-14', 'Draft'),
    (52, 'Jembatan Sungai Sektor Tengah (Jalur B) KM 28+597',  'Sungai / Kanal',   28.597, '28+600', '2025-08-01', False, False, False, False, 2, '2025-10-23', '2026-09-15', 'Draft'),
    (53, 'Jembatan Overpass Sektor Barat KM 09+140',           'Overpass',          9.140, '09+140', '2025-07-22', True,  False, False, False, 2, '2025-10-23', '2026-09-09', 'Draft'),
    (54, 'Jembatan Sungai Sektor Timur KM 41+000',             'Sungai / Kanal',   41.000, '41+000', '2025-06-20', True,  False, False, False, 2, '2025-10-23', '2026-09-15', 'Draft'),
    (55, 'Jembatan Sungai Utama Koridor KM 53+511',            'Sungai / Kanal',   53.511, '53+510', '2025-07-30', False, False, False, False, 2, '2025-10-23', '2025-10-23', 'Draft'),
    (56, 'Jembatan Overpass Sektor Barat KM 04+390',           'Overpass',          4.390, '04+390', '2025-07-24', False, False, False, False, 2, '2025-10-23', '2026-09-15', 'Draft'),
    (57, 'Jembatan Penghubung Timur KM 72+100',                'Local Road',       72.100, '72+100', '2025-07-25', True,  False, False, False, 2, '2025-10-23', '2025-10-23', 'Draft'),
    (58, 'Jembatan Interchange Sektor Barat-1 KM 09+880',      'Interchange',       9.880, '09+880', '2025-07-17', True,  False, False, False, 2, '2025-10-21', '2026-09-10', 'Draft'),
    (59, 'Jembatan Interchange Sektor Barat-2 KM 09+865',      'Interchange',       9.865, '09+865', '2025-07-17', True,  False, False, False, 2, '2025-10-21', '2025-10-21', 'Draft'),
    (60, 'Jembatan Interchange Simpang Susun Barat KM 09+931', 'Interchange',       9.931, '09+930', '2025-07-21', True,  False, False, False, 2, '2025-10-21', '2026-09-10', 'Draft'),
    (61, 'JPO Gerbang Tol Sektor-01 KM 04+180',                'JPO',               4.180, '04+180', '2025-07-25', True,  False, False, False, 2, '2025-10-21', '2026-09-09', 'Draft'),
    (62, 'Jembatan Overpass Akses Barat-01 KM 04+400',         'Overpass',          4.400, '04+400', '2025-07-24', False, False, False, False, 2, '2025-10-21', '2026-09-16', 'Draft'),
    (63, 'Jembatan Overpass Permukiman Barat KM 07+860',       'Overpass',          7.860, '07+860', '2025-07-23', True,  False, False, False, 2, '2025-10-21', '2026-09-09', 'Draft'),
    (64, 'Jembatan Overpass Arteri Barat KM 09+150',           'Overpass',          9.150, '09+150', '2025-07-22', True,  False, False, False, 2, '2025-10-21', '2026-09-09', 'Draft'),
    (65, 'Jembatan Overpass Sektor Barat KM 06+640',           'Overpass',          6.640, '06+640', '2025-07-03', True,  False, False, False, 2, '2025-10-21', '2025-10-29', 'Draft'),
    (66, 'Jembatan Overpass Sektor Barat KM 06+296',           'Overpass',          6.296, '06+300', '2025-07-23', True,  False, False, True,  2, '2025-10-20', '2025-10-21', 'Draft'),
    (67, 'Jembatan Overpass Akses Kota-A KM 15+399',           'Overpass',         15.399, '15+400', '2025-07-15', False, False, False, False, 2, '2025-10-20', '2026-09-14', 'Draft'),
    (68, 'Jembatan Overpass Sektor Tengah KM 25+440',          'Overpass',         25.440, '25+450', '2025-07-07', True,  False, False, False, 2, '2025-10-20', '2026-09-14', 'Draft'),
    (69, 'Jembatan Koridor Sektor-C KM 34+950',                'Overpass',         34.950, '34+950', '2025-06-25', False, False, False, False, 3, '2025-10-20', '2026-09-15', 'Draft'),
    (70, 'Jembatan Kawasan Manufaktur-B KM 47+275',            'Overpass',         47.275, '47+275', '2025-06-23', False, False, False, False, 2, '2025-10-20', '2026-09-15', 'Draft'),
    (71, 'Jembatan Interchange Simpang-A1 (Jalur B) KM 13+380','Interchange',      13.380, '13+380', '2025-07-17', False, False, False, True,  2, '2025-10-17', '2025-10-21', 'Draft'),
    (72, 'Jembatan Overpass Sektor Barat KM 06+150',           'Overpass',          6.150, '06+150', '2025-07-24', True,  False, False, False, 2, '2025-10-16', '2025-10-23', 'Draft'),
    (73, 'Jembatan Overpass Residensial Barat KM 11+252',      'Overpass',         11.252, '11+250', '2025-07-17', True,  False, False, False, 2, '2025-10-16', '2026-09-10', 'Draft'),
    (74, 'JPO Sektor Barat KM 05+450',                         'JPO',               5.450, '05+450', '2025-07-28', True,  False, False, False, 3, '2025-10-15', '2026-09-09', 'Draft'),
    (75, 'Jembatan Jalan Lokal Sektor Tengah KM 29+738',       'Local Road',       29.738, '29+740', '2025-07-01', True,  False, False, True,  2, '2025-10-15', '2026-09-16', 'Draft'),
]

TIPE_STRUKTUR = {
    'Overpass':          ('Beton Prategang (PC-I Girder)',  64, 14.5),
    'Local Road':        ('Beton Bertulang (T-Beam)',       48, 10.0),
    'JPO':               ('Rangka Baja & Beton Komposit',   52,  3.5),
    'Interchange':       ('Box Girder Prategang',          145, 18.0),
    'Sungai / Kanal':    ('Beton Prategang Bentang Sungai',110, 22.0),
    'Box Culvert':       ('Box Culvert Beton Bertulang',    28, 24.0),
    'Railway / Flyover': ('Flyover PC-U Girder Komposit',  165, 16.0),
}

NK_MAP = {0: 'Baik', 1: 'Rusak Ringan', 2: 'Rusak Sedang', 3: 'Rusak Berat', 4: 'Kritis'}
PENANGANAN_MAP = {
    0: ('P3', 'Pemeliharaan Rutin'),
    1: ('P3', 'Pemeliharaan Rutin/Berkala'),
    2: ('P3', 'Pemeliharaan Berkala'),
    3: ('P2', 'Pemeriksaan Khusus & Perawatan'),
    4: ('P1', 'Penanganan Darurat/Rehabilitasi'),
}

INSPECTORS = [
    ('Ir. Hendra Wijaya, M.T.',    'Lead Bridge Inspector'),
    ('Dr. Rina Permatasari, S.T.', 'Structural Assessment Engineer'),
    ('Ir. Agus Prasetyo',          'Asset Integrity Engineer'),
    ('Dian Kartika, S.T.',         'Bridge Inspection Specialist'),
    ('Bambang Suryanto, S.T.',     'Field Maintenance Engineer'),
]

WBS_TEMPLATE = [
    ('WBS-1-1-1', 'Bangunan Bawah', 'Fondasi Tiang'),
    ('WBS-1-2-1', 'Bangunan Bawah', 'Dinding Pier + Abutment'),
    ('WBS-2-1-1', 'Bangunan Atas',  'Gelagar Utama'),
    ('WBS-2-2-1', 'Bangunan Atas',  'Struktur Lantai'),
    ('WBS-2-3-1', 'Bangunan Atas',  'Siar Muai'),
    ('WBS-2-4-1', 'Bangunan Atas',  'Elastomer/Bearing'),
    ('WBS-3-1-1', 'Perlengkapan',   'Railing'),
]

DAMAGE_BY_WBS = {
    'WBS-1-1-1': ('Drainase Tersumbat',  'Gerusan lokal & akumulasi sedimen di area kepala fondasi.'),
    'WBS-1-2-1': ('Korosi Tulangan',     'Pengelupasan selimut beton dan korosi permukaan pada dinding pier/abutment.'),
    'WBS-2-1-1': ('Retak (Crack)',       'Retak lentur/diagonal terdeteksi pada badan gelagar akibat beban lalu lintas berat.'),
    'WBS-2-2-1': ('Spalling',            'Spalling beton lantai kendaraan dengan ekspos sebagian tulangan atas.'),
    'WBS-2-3-1': ('Kerusakan Siar Muai', 'Seal siar muai robek/terlepas menyebabkan rembesan air hujan ke kepala pier.'),
    'WBS-2-4-1': ('Kerusakan Bearing',   'Deformasi lateral dan pengerasan elastomer bearing pad melebihi batas toleransi.'),
    'WBS-3-1-1': ('Deformasi',           'Deformasi guard rail / sandaran pengaman dan pudarnya proteksi anti-karat.'),
}


def corridor_coords(km, idx):
    """Koordinat sintetis mulus sepanjang koridor tol virtual (teranonimisasi)."""
    t = max(0.0, min(1.0, (km - 4.0) / 70.0))
    # Kurva jalan tol sintetis di wilayah barat-timur Jawa Barat (bukan koordinat eksak aset nyata)
    lat = -6.268 - 0.145 * t + 0.022 * math.sin(t * math.pi * 1.65) + ((idx % 3) - 1) * 0.0012
    lng = 106.945 + 0.515 * t + 0.014 * math.cos(t * math.pi * 1.2) + ((idx % 2) * 0.0009)
    return round(lat, 5), round(lng, 5)


def sektor_label(km):
    if km < 20:
        return 'Sektor Barat (KM 04–20)'
    elif km < 45:
        return 'Sektor Tengah (KM 20–45)'
    return 'Sektor Timur (KM 45–73)'


def kondisi_global_from_row(nk, rehab, darurat):
    if darurat or nk >= 3 or rehab:
        return 'Buruk'
    if nk == 2:
        return 'Sedang'
    return 'Baik'


def calc_risk(s, p, i):
    score = s * p * i
    if score >= 48:
        return score, 'Tinggi'
    if score >= 18:
        return score, 'Sedang'
    return score, 'Rendah'


def build_dataset():
    rng = random.Random(202602)
    bridges_json = []
    bridge_rows = []
    inspeksi_rows = []
    risk_rows = []
    pemeliharaan_rows = []

    for row in RAW_BUJT_75:
        (no, nama, kategori, km, sta, tgl_insp,
         pml_rutin, pml_khusus, rehab, darurat, nk, created, updated, status_bujt) = row

        jid = f'BUJT-A{no:02d}'
        nomor_aset = f'AST-ALP-{no:03d}'
        lat, lng = corridor_coords(km, no)
        tipe_str, base_p, base_l = TIPE_STRUKTUR[kategori]
        panjang = round(base_p + rng.uniform(-8, 18), 1)
        lebar = round(base_l + rng.uniform(-1.0, 2.5), 1)
        tahun_bangun = rng.choice([1992, 1996, 2001, 2005, 2008, 2012, 2016, 2019])
        kondisi_global = kondisi_global_from_row(nk, rehab, darurat)
        lokasi = f'{sektor_label(km)} · STA {sta}'

        # Profil elemen WBS selaras dengan NK dan flag penanganan BUJT
        elem_profiles = []
        critical_wbs = (
            'WBS-2-3-1' if darurat else
            'WBS-2-1-1' if rehab else
            'WBS-1-2-1' if pml_khusus else
            'WBS-2-2-1'
        )
        for wbs_id, komp, el_name in WBS_TEMPLATE:
            if wbs_id == critical_wbs:
                el_nk = 4 if (darurat and nk >= 3) else 3 if (darurat or rehab or pml_khusus or nk >= 3) else 2
            elif wbs_id in ('WBS-2-4-1', 'WBS-2-2-1') and (darurat or rehab):
                el_nk = 3 if nk >= 3 else 2
            else:
                el_nk = max(0, min(nk, rng.choices([0, 1, 2], weights=[25, 45, 30])[0]))
            elem_profiles.append({
                'wbs_id': wbs_id,
                'nama': el_name,
                'nk': el_nk,
                'kondisi': NK_MAP[el_nk]
            })

        bridges_json.append({
            'id': jid,
            'nomor_aset': nomor_aset,
            'nama': nama,
            'ruas': RUAS_ANON,
            'kategori_aset': kategori,
            'sta_km': f'KM {sta}',
            'lokasi': lokasi,
            'lat': lat,
            'lng': lng,
            'panjang': panjang,
            'lebar': lebar,
            'tahun_bangun': tahun_bangun,
            'tipe': tipe_str,
            'kondisi_global': kondisi_global,
            'nilai_kondisi': nk,
            'tanggal_inspeksi': tgl_insp,
            'pml_rutin': pml_rutin,
            'pml_khusus': pml_khusus,
            'rehabilitasi': rehab,
            'penanganan_darurat': darurat,
            'status_bujt': status_bujt,
            'elemen': elem_profiles
        })

        bridge_rows.append((
            jid, nama, lokasi, lat, lng, panjang, lebar, tahun_bangun, tipe_str, kondisi_global,
            nomor_aset, RUAS_ANON, f'KM {sta}', kategori, tgl_insp,
            1 if pml_rutin else 0, 1 if pml_khusus else 0, 1 if rehab else 0, 1 if darurat else 0,
            nk, status_bujt, created, updated
        ))

        # Buat inspeksi utama untuk setiap jembatan + inspeksi tambahan untuk jembatan prioritas
        insp_name, insp_role = INSPECTORS[no % len(INSPECTORS)]
        primary_el = next(e for e in elem_profiles if e['wbs_id'] == critical_wbs)
        primary_komp = next(k for w, k, _ in WBS_TEMPLATE if w == critical_wbs)
        dmg_type, dmg_desc = DAMAGE_BY_WBS[critical_wbs]

        if darurat:
            sev, prob, imp = (5, 4, 4) if nk >= 3 else (4, 4, 4)
            tipe_i = 'Darurat'
            tingkat = 'Berat'
            catatan = 'Flag BUJT: Penanganan Darurat aktif — diperlukan pengamanan segera & verifikasi teknis.'
        elif rehab:
            sev, prob, imp = 4, 4, 4
            tipe_i = 'Khusus'
            tingkat = 'Berat'
            catatan = 'Flag BUJT: Direkomendasikan paket Rehabilitasi / Penggantian komponen struktural.'
        elif pml_khusus:
            sev, prob, imp = 4, 3, 4
            tipe_i = 'Khusus'
            tingkat = 'Berat'
            catatan = 'Flag BUJT: Pemeliharaan Khusus diperlukan untuk investigasi gerusan & proteksi struktur bawah.'
        elif nk >= 3:
            sev, prob, imp = 4, 3, 3
            tipe_i = 'Detail'
            tingkat = 'Berat'
            catatan = 'Nilai Kondisi 3 teridentifikasi pada inspeksi koridor; dijadwalkan pemeriksaan detail.'
        elif pml_rutin:
            sev, prob, imp = 3, 2, 3
            tipe_i = 'Rutin'
            tingkat = 'Sedang'
            catatan = 'Flag BUJT: Masuk program Pemeliharaan Rutin / Periodik tahun berjalan.'
        else:
            sev, prob, imp = 2, 2, 2
            tipe_i = 'Rutin'
            tingkat = 'Ringan'
            catatan = 'Kondisi terpantau stabil; lanjutkan monitoring berkala sesuai jadwal BUJT.'

        eff_nk = primary_el['nk']
        # Sebarkan sebagian tanggal update 2026 ke inspeksi follow-up agar trend 6 bulan terakhir hidup
        inspeksi_rows.append((
            jid, nama, tgl_insp, tipe_i, insp_name, insp_role,
            primary_komp, primary_el['nama'], critical_wbs, dmg_type, tingkat,
            f'KM {sta}', dmg_desc, sev, prob, imp, eff_nk, NK_MAP[eff_nk], catatan, 'Submitted',
            'Open' if (darurat or rehab or nk >= 3) else rng.choice(['Open', 'In Progress', 'Resolved'])
        ))

        # Inspeksi tindak lanjut / verifikasi 2026 untuk aset yang diupdate Sept 2026 atau berstatus darurat/rehab
        if darurat or rehab or pml_khusus or (no % 3 == 0):
            # Sebarkan di 6 bulan terakhir (Juli - Desember 2026) agar grafik trend realistis
            month_offset_days = rng.randint(5, 165)
            fu_date = (datetime(2026, 12, 1) - timedelta(days=month_offset_days)).strftime('%Y-%m-%d')
            sec_wbs = 'WBS-2-4-1' if critical_wbs != 'WBS-2-4-1' else 'WBS-2-2-1'
            sec_el = next(e for e in elem_profiles if e['wbs_id'] == sec_wbs)
            sec_komp = next(k for w, k, _ in WBS_TEMPLATE if w == sec_wbs)
            sec_dmg, sec_desc = DAMAGE_BY_WBS[sec_wbs]
            s2 = 4 if (darurat or nk >= 3) else 3
            p2 = 3 if (darurat or rehab) else 2
            i2 = 4 if darurat else 3
            insp2_name, insp2_role = INSPECTORS[(no + 2) % len(INSPECTORS)]
            inspeksi_rows.append((
                jid, nama, fu_date, 'Detail' if (darurat or rehab) else 'Rutin',
                insp2_name, insp2_role, sec_komp, sec_el['nama'], sec_wbs, sec_dmg,
                'Berat' if sec_el['nk'] >= 3 else 'Sedang', f'KM {sta}',
                f'Verifikasi tindak lanjut 2026: {sec_desc}',
                s2, p2, i2, sec_el['nk'], NK_MAP[sec_el['nk']],
                'Hasil verifikasi lapangan & sinkronisasi data BUJT.',
                'Submitted',
                'Open' if (darurat or rehab) else rng.choice(['In Progress', 'Resolved'])
            ))

        # Paket pemeliharaan & rehabilitasi mengikuti taksonomi resmi BMS:
        # Pemeliharaan Rutin | Pemeliharaan Berkala | Rehabilitasi (dipisah)
        from bms_ai_engine import classify_bridge_bms
        bms_cls = classify_bridge_bms({
            'nilai_kondisi': nk, 'rehabilitasi': rehab, 'penanganan_darurat': darurat,
            'pml_khusus': pml_khusus, 'pml_rutin': pml_rutin,
            'tahun_bangun': tahun_bangun, 'kategori_aset': kategori,
        })
        bms_cat = bms_cls['primary_category']
        should_seed_pkg = (
            bms_cat == 'Rehabilitasi'
            or (bms_cat == 'Pemeliharaan Berkala' and (pml_khusus or no % 2 == 0))
            or (bms_cat == 'Pemeliharaan Rutin' and no % 2 == 1)
        )
        if should_seed_pkg:
            p_tipe = bms_cat  # 'Pemeliharaan Rutin' | 'Pemeliharaan Berkala' | 'Rehabilitasi'
            if darurat:
                jenis_pkj = f'[DARURAT + REHAB] Penanganan {dmg_type}'
                metode = 'Tindakan Darurat Tabel A.20 (Pembatasan Beban/Shoring), Penggantian Siar Muai Modular & Perbaikan Beton ≥30 MPa (020/BM/2009)'
                material = 'Beton Non-Shrink ≥30 MPa / Siar Muai Modular / Epoxy Injection'
                biaya = rng.randint(420, 950) * 1_000_000
                status_p = 'In Progress'
            elif p_tipe == 'Rehabilitasi':
                jenis_pkj = f'Rehabilitasi Struktural — {dmg_type}'
                metode = 'Injeksi Epoksi (Spasi Packer 30 cm), Perkuatan CFRP / Prategang Eksternal (Pd T-02-2004-B) & Perbaikan Selimut Beton 15 mm Belakang Tulangan (020/BM/2009)'
                material = 'CFRP Sheet / Epoxy Resin / Beton Non-Shrink ≥30 MPa'
                biaya = rng.randint(750, 1850) * 1_000_000
                status_p = 'Planned'
            elif p_tipe == 'Pemeliharaan Berkala':
                jenis_pkj = f'Pemeliharaan Berkala — {dmg_type}'
                metode = (
                    'Grouting Pier, Proteksi Scour & Inspeksi Batimetri 200 m (020/BM/2009 & 018/BM/2011)'
                    if pml_khusus else
                    'Pelapisan Aspal ≤50 mm, Pengecatan Anti-Karat ≥150 µm, Pelumasan Bearing & Ganti Seal Siar Muai (018/BM/2011 Subbab 8.3)'
                )
                material = 'Polymer Mortar / Strip Seal Neoprene / Cat Anti-Karat 150 µm'
                biaya = rng.randint(180, 520) * 1_000_000
                status_p = rng.choice(['Planned', 'In Progress', 'Selesai'])
            else:
                jenis_pkj = f'Pemeliharaan Rutin — {dmg_type}'
                metode = 'Pembersihan Drainase & Pipa Cucuran (Siklus 4 Bulanan), Babat Vegetasi Radius 3 m, Sealant Retak Rambut & Minor Patching (UPR.03.1 & UPR.03.3)'
                material = 'Sealant Poliuretan / Mortar Patching Polimer / Cat Marka'
                biaya = rng.randint(40, 145) * 1_000_000
                status_p = rng.choice(['Selesai', 'In Progress', 'Planned'])

            pemeliharaan_rows.append((
                jid, nama, updated, p_tipe, insp_name, insp_role,
                critical_wbs, primary_el['nama'], jenis_pkj, metode,
                material,
                round(rng.uniform(12, 85), 1), 'm²', biaya,
                rng.choice(['PT Karya Struktur Nusantara', 'PT Infrastruktur Koridor Mandiri', 'PT Jasa Preservasi Jembatan']),
                status_p, f'Klasifikasi AI BMS: {bms_cls["reason"]}'
            ))

    return bridges_json, bridge_rows, inspeksi_rows, pemeliharaan_rows


def seed_all(call_init=True):
    from database import init_db, get_db, IS_VERCEL
    bridges_json, bridge_rows, inspeksi_rows, pemeliharaan_rows = build_dataset()
    if not IS_VERCEL:
        os.makedirs(os.path.dirname(JSON_PATH), exist_ok=True)
        with open(JSON_PATH, 'w', encoding='utf-8') as f:
            json.dump(bridges_json, f, ensure_ascii=False, indent=2)
        print(f'[SEED v2] Wrote {len(bridges_json)} anonymized BUJT bridges -> {JSON_PATH}')

    if call_init:
        init_db(auto_seed=False)

    conn = get_db()
    c = conn.cursor()

    # Bersihkan data lama agar bersih untuk IBME 2.0
    c.execute('DELETE FROM risk_register')
    c.execute('DELETE FROM inspeksi')
    c.execute('DELETE FROM pemeliharaan')
    c.execute('DELETE FROM jembatan')

    c.executemany('''
        INSERT INTO jembatan (
            id, nama, lokasi, lat, lng, panjang, lebar, tahun_bangun, tipe, kondisi_global,
            nomor_aset, ruas, sta_km, kategori_aset, tanggal_inspeksi,
            pml_rutin, pml_khusus, rehabilitasi, penanganan_darurat,
            nilai_kondisi, status_bujt, bujt_created, bujt_updated
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    ''', bridge_rows)

    for r in inspeksi_rows:
        (jid, nama, tgl, tipe_i, inspector, jabatan, komp, el, wbs_id, dmg, tingkat,
         sta, desc, sev, prob, imp, nk, kondisi, catatan, status, risk_status) = r
        cur = c.execute('''
            INSERT INTO inspeksi (
                id_jembatan, nama_jembatan, tanggal, tipe_inspeksi, inspector, jabatan,
                komponen, elemen, wbs_id, jenis_kerusakan, tingkat_kerusakan,
                lokasi_chainase, deskripsi, severity, probability, impact, nk,
                kondisi, catatan, status, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ''', (jid, nama, tgl, tipe_i, inspector, jabatan, komp, el, wbs_id, dmg, tingkat,
              sta, desc, sev, prob, imp, nk, kondisi, catatan, status, f'{tgl} 09:00:00'))
        insp_id = cur.lastrowid

        score, lvl = calc_risk(sev, prob, imp)
        prio, pen = PENANGANAN_MAP.get(nk, ('P3', 'Pemeliharaan Rutin'))
        if tipe_i == 'Darurat':
            prio = 'P1'
            pen = 'Penanganan Darurat & Pengamanan Struktural Segera'
            lvl = 'Tinggi'
            score = max(score, 64)
        c.execute('''
            INSERT INTO risk_register (
                id_inspeksi, id_jembatan, wbs_id, elemen, jenis_kerusakan,
                probability, impact, severity, risk_score, risk_level,
                penanganan, prioritas, status, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        ''', (insp_id, jid, wbs_id, el, dmg, prob, imp, sev, score, lvl, pen, prio, risk_status, f'{tgl} 09:05:00'))

    c.executemany('''
        INSERT INTO pemeliharaan (
            id_jembatan, nama_jembatan, tanggal, tipe, penanggung_jawab, jabatan,
            wbs_id, elemen, jenis_pekerjaan, metode, material, volume, satuan,
            biaya, kontraktor, status_pekerjaan, catatan
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    ''', pemeliharaan_rows)

    # Sinkronkan tabel documents dengan katalog regulasi BMS terekstrak (data/documents.json)
    docs_path = os.path.join(BASE_DIR, 'data', 'documents.json')
    if os.path.exists(docs_path):
        with open(docs_path, encoding='utf-8') as f:
            docs_list = json.load(f)
        c.execute('DELETE FROM documents')
        for doc in docs_list:
            c.execute('''
                INSERT INTO documents (judul, kategori, sumber, tahun, deskripsi, url, tags)
                VALUES (?,?,?,?,?,?,?)
            ''', (
                doc.get('judul'), doc.get('kategori'), doc.get('sumber'),
                doc.get('tahun'), doc.get('deskripsi'), doc.get('url', '#'),
                json.dumps(doc.get('tags', []), ensure_ascii=False)
            ))

    conn.commit()
    conn.close()

    print(f'[SEED v2] Inserted {len(bridge_rows)} bridges, {len(inspeksi_rows)} inspections, {len(pemeliharaan_rows)} maintenance plans.')


if __name__ == '__main__':
    seed_all()
