import sqlite3
import os
import json
import shutil
import tempfile
from werkzeug.security import generate_password_hash

IS_VERCEL = bool(os.environ.get('VERCEL'))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
BUNDLED_DB_PATH = os.path.join(BASE_DIR, 'data', 'bridge.db')
DB_PATH = os.environ.get('DB_PATH') or (
    os.path.join(tempfile.gettempdir(), 'ibme_bridge.db') if IS_VERCEL else BUNDLED_DB_PATH
)
UPLOAD_DIR = os.environ.get('UPLOAD_DIR') or (
    os.path.join(tempfile.gettempdir(), 'ibme_uploads')
    if IS_VERCEL
    else os.path.join(BASE_DIR, 'static', 'uploads')
)


def get_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    if IS_VERCEL and not os.path.exists(DB_PATH) and os.path.exists(BUNDLED_DB_PATH):
        shutil.copy2(BUNDLED_DB_PATH, DB_PATH)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(auto_seed=True):
    conn = get_db()
    c = conn.cursor()

    c.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            nama TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'admin',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS jembatan (
            id TEXT PRIMARY KEY,
            nama TEXT NOT NULL,
            lokasi TEXT,
            lat REAL,
            lng REAL,
            panjang REAL,
            lebar REAL,
            tahun_bangun INTEGER,
            tipe TEXT,
            kondisi_global TEXT DEFAULT 'Baik',
            nomor_aset TEXT,
            ruas TEXT,
            sta_km TEXT,
            kategori_aset TEXT,
            tanggal_inspeksi TEXT,
            pml_rutin INTEGER DEFAULT 0,
            pml_khusus INTEGER DEFAULT 0,
            rehabilitasi INTEGER DEFAULT 0,
            penanganan_darurat INTEGER DEFAULT 0,
            nilai_kondisi INTEGER DEFAULT 0,
            status_bujt TEXT DEFAULT 'Draft',
            bujt_created TEXT,
            bujt_updated TEXT
        );

        CREATE TABLE IF NOT EXISTS inspeksi (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_jembatan TEXT NOT NULL,
            nama_jembatan TEXT,
            tanggal TEXT NOT NULL,
            tipe_inspeksi TEXT NOT NULL,
            inspector TEXT NOT NULL,
            jabatan TEXT,
            email_telp TEXT,
            komponen TEXT,
            elemen TEXT,
            wbs_id TEXT,
            jenis_kerusakan TEXT,
            tingkat_kerusakan TEXT,
            lokasi_chainase TEXT,
            deskripsi TEXT,
            severity INTEGER DEFAULT 1,
            searability INTEGER DEFAULT 1,
            probability INTEGER DEFAULT 1,
            impact INTEGER DEFAULT 1,
            nk INTEGER DEFAULT 0,
            kondisi TEXT DEFAULT 'Baik',
            catatan TEXT,
            foto_path TEXT,
            status TEXT DEFAULT 'Draft',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (id_jembatan) REFERENCES jembatan(id)
        );

        CREATE TABLE IF NOT EXISTS risk_register (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_inspeksi INTEGER,
            id_jembatan TEXT,
            wbs_id TEXT,
            elemen TEXT,
            jenis_kerusakan TEXT,
            probability INTEGER,
            impact INTEGER,
            severity INTEGER,
            risk_score REAL,
            risk_level TEXT,
            penanganan TEXT,
            prioritas TEXT,
            status TEXT DEFAULT 'Open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            judul TEXT NOT NULL,
            kategori TEXT,
            sumber TEXT,
            tahun INTEGER,
            deskripsi TEXT,
            url TEXT,
            tags TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS pemeliharaan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            id_jembatan TEXT NOT NULL,
            nama_jembatan TEXT,
            tanggal TEXT NOT NULL,
            tipe TEXT NOT NULL,
            penanggung_jawab TEXT NOT NULL,
            jabatan TEXT,
            wbs_id TEXT,
            elemen TEXT,
            jenis_pekerjaan TEXT,
            metode TEXT,
            material TEXT,
            volume REAL,
            satuan TEXT DEFAULT 'ls',
            biaya REAL,
            kontraktor TEXT,
            status_pekerjaan TEXT DEFAULT 'Planned',
            foto_path TEXT,
            catatan TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (id_jembatan) REFERENCES jembatan(id)
        );
    ''')

    # Migrasi aman untuk kolom tambahan v2.0 jika DB lama ditemukan
    extra_cols = [
        ("users", "role TEXT NOT NULL DEFAULT 'admin'"),
        ("jembatan", "nomor_aset TEXT"),
        ("jembatan", "ruas TEXT"),
        ("jembatan", "sta_km TEXT"),
        ("jembatan", "kategori_aset TEXT"),
        ("jembatan", "tanggal_inspeksi TEXT"),
        ("jembatan", "pml_rutin INTEGER DEFAULT 0"),
        ("jembatan", "pml_khusus INTEGER DEFAULT 0"),
        ("jembatan", "rehabilitasi INTEGER DEFAULT 0"),
        ("jembatan", "penanganan_darurat INTEGER DEFAULT 0"),
        ("jembatan", "nilai_kondisi INTEGER DEFAULT 0"),
        ("jembatan", "status_bujt TEXT DEFAULT 'Draft'"),
        ("jembatan", "bujt_created TEXT"),
        ("jembatan", "bujt_updated TEXT"),
    ]
    for tbl, coldef in extra_cols:
        try:
            c.execute(f"ALTER TABLE {tbl} ADD COLUMN {coldef}")
        except Exception:
            pass

    # Seed default users
    default_users = [
        ('admin',     'admin123',   'Administrator IBME',  'admin'),
        ('pemeriksa', 'periksa123', 'Pemeriksa Jembatan',  'inspector'),
        ('viewer',    'viewer123',  'Pengguna Viewer',     'viewer'),
    ]
    for uname, pw, nama, role in default_users:
        c.execute("SELECT id FROM users WHERE username=?", (uname,))
        if not c.fetchone():
            c.execute(
                "INSERT INTO users (username, password_hash, nama, role) VALUES (?, ?, ?, ?)",
                (uname, generate_password_hash(pw), nama, role)
            )

    # Seed documents dari JSON
    doc_path = os.path.join(os.path.dirname(__file__), 'data', 'documents.json')
    if os.path.exists(doc_path):
        with open(doc_path, encoding='utf-8') as f:
            docs = json.load(f)
        c.execute("SELECT COUNT(*) FROM documents")
        if c.fetchone()[0] == 0:
            for d in docs:
                c.execute(
                    "INSERT INTO documents (judul, kategori, sumber, tahun, deskripsi, url, tags) VALUES (?,?,?,?,?,?,?)",
                    (d['judul'], d['kategori'], d['sumber'], d['tahun'], d['deskripsi'], d['url'], json.dumps(d['tags']))
                )

    conn.commit()
    has_bridges = c.execute("SELECT COUNT(*) FROM jembatan").fetchone()[0] > 0
    conn.close()

    # Jika DB masih kosong, otomatis isi dataset demo BUJT 75 jembatan
    if auto_seed and not has_bridges:
        try:
            from seed_bujt_v2 import seed_all
            seed_all(call_init=False)
        except Exception as exc:
            print(f"[DB v2] Auto-seed skipped: {exc}")

    print("[DB v2] Initialized successfully.")
