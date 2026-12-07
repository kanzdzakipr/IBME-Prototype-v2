import sqlite3
import os
import json
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(__file__), 'data', 'bridge.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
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
            kondisi_global TEXT DEFAULT 'Baik'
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

    # Tambah kolom role jika DB lama belum punya
    try:
        c.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'admin'")
    except Exception:
        pass

    # Seed default users
    default_users = [
        ('admin',     'admin123',    'Administrator',    'admin'),
        ('pemeriksa', 'periksa123',  'Pemeriksa Jembatan', 'inspector'),
        ('viewer',    'viewer123',   'Pengguna Viewer',  'viewer'),
    ]
    for uname, pw, nama, role in default_users:
        c.execute("SELECT id FROM users WHERE username=?", (uname,))
        if not c.fetchone():
            c.execute(
                "INSERT INTO users (username, password_hash, nama, role) VALUES (?, ?, ?, ?)",
                (uname, generate_password_hash(pw), nama, role)
            )

    # Seed jembatan dari JSON
    data_path = os.path.join(os.path.dirname(__file__), 'data', 'bridge_elements.json')
    with open(data_path, encoding='utf-8') as f:
        bridges = json.load(f)
    for b in bridges:
        c.execute("SELECT id FROM jembatan WHERE id=?", (b['id'],))
        if not c.fetchone():
            c.execute(
                "INSERT INTO jembatan (id, nama, lokasi, lat, lng, panjang, lebar, tahun_bangun, tipe, kondisi_global) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (b['id'], b['nama'], b['lokasi'], b['lat'], b['lng'], b['panjang'], b['lebar'], b['tahun_bangun'], b['tipe'], b['kondisi_global'])
            )

    # Seed documents dari JSON
    doc_path = os.path.join(os.path.dirname(__file__), 'data', 'documents.json')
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
    conn.close()
    print("[DB] Initialized successfully.")
