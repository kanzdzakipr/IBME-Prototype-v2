from flask import Blueprint, render_template, request, jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash
from database import get_db
from routes.dashboard import login_required, role_required
import os, sys, sqlite3

settings_bp = Blueprint('settings', __name__)

VALID_ROLES = {'admin', 'inspector', 'viewer'}


@settings_bp.route('/settings')
@role_required('admin')
def settings():
    db = get_db()
    user = db.execute("SELECT id, username, nama, role, created_at, password_hash FROM users WHERE id=?",
                      (session['user_id'],)).fetchone()
    users = db.execute("SELECT id, username, nama, role, created_at FROM users ORDER BY role DESC, nama").fetchall()
    db.close()

    # System info
    from database import DB_PATH
    db_size = os.path.getsize(DB_PATH) / 1024 if os.path.exists(DB_PATH) else 0
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'uploads')
    upload_count = len(os.listdir(upload_dir)) if os.path.exists(upload_dir) else 0

    sys_info = {
        'python_version': sys.version.split()[0],
        'db_size_kb': round(db_size, 1),
        'upload_count': upload_count,
        'secret_key_set': bool(os.environ.get('SECRET_KEY')),
        'debug_mode': os.environ.get('FLASK_DEBUG', '0') == '1',
        'forge_ready': bool(os.environ.get('FORGE_CLIENT_ID') and os.environ.get('FORGE_CLIENT_SECRET')),
        'default_pw': check_password_hash(user['password_hash'] if user else '', 'admin123') if user else False,
    }

    return render_template('settings.html',
                           user=dict(user) if user else {},
                           users=[dict(u) for u in users],
                           sys_info=sys_info)


# ── PROFILE ──────────────────────────────────────────────────────────────────

@settings_bp.route('/api/settings/change-password', methods=['POST'])
@login_required
def change_password():
    data = request.get_json() or {}
    current = data.get('current_password', '')
    new_pw  = data.get('new_password', '')
    confirm = data.get('confirm_password', '')

    if not current or not new_pw or not confirm:
        return jsonify({'error': 'Semua field wajib diisi'}), 400
    if new_pw != confirm:
        return jsonify({'error': 'Password baru dan konfirmasi tidak cocok'}), 400
    if len(new_pw) < 8:
        return jsonify({'error': 'Password minimal 8 karakter'}), 400

    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (session['user_id'],)).fetchone()
    if not user or not check_password_hash(user['password_hash'], current):
        db.close()
        return jsonify({'error': 'Password saat ini tidak benar'}), 400

    db.execute("UPDATE users SET password_hash=? WHERE id=?",
               (generate_password_hash(new_pw), session['user_id']))
    db.commit()
    db.close()
    return jsonify({'success': True, 'message': 'Password berhasil diubah'})


@settings_bp.route('/api/settings/update-profile', methods=['POST'])
@login_required
def update_profile():
    data = request.get_json() or {}
    nama = data.get('nama', '').strip()
    if not nama:
        return jsonify({'error': 'Nama tidak boleh kosong'}), 400
    if len(nama) > 100:
        return jsonify({'error': 'Nama terlalu panjang'}), 400

    db = get_db()
    db.execute("UPDATE users SET nama=? WHERE id=?", (nama, session['user_id']))
    db.commit()
    db.close()
    session['nama'] = nama
    return jsonify({'success': True, 'message': 'Profil berhasil diperbarui'})


# ── USER MANAGEMENT (admin only) ─────────────────────────────────────────────

@settings_bp.route('/api/settings/users', methods=['GET'])
@role_required('admin')
def list_users():
    db = get_db()
    users = db.execute(
        "SELECT id, username, nama, role, created_at FROM users ORDER BY role DESC, nama"
    ).fetchall()
    db.close()
    return jsonify([dict(u) for u in users])


@settings_bp.route('/api/settings/users', methods=['POST'])
@role_required('admin')
def create_user():
    data = request.get_json() or {}
    username = data.get('username', '').strip().lower()
    nama     = data.get('nama', '').strip()
    role     = data.get('role', 'viewer').strip()
    password = data.get('password', '')

    if not username or not nama or not password:
        return jsonify({'error': 'Username, nama, dan password wajib diisi'}), 400
    if role not in VALID_ROLES:
        return jsonify({'error': 'Role tidak valid'}), 400
    if len(password) < 8:
        return jsonify({'error': 'Password minimal 8 karakter'}), 400
    if not username.replace('_', '').replace('-', '').isalnum():
        return jsonify({'error': 'Username hanya boleh huruf, angka, underscore, dash'}), 400

    db = get_db()
    try:
        db.execute(
            "INSERT INTO users (username, password_hash, nama, role) VALUES (?,?,?,?)",
            (username, generate_password_hash(password), nama, role)
        )
        db.commit()
        user = db.execute("SELECT id, username, nama, role, created_at FROM users WHERE username=?",
                          (username,)).fetchone()
        db.close()
        return jsonify({'success': True, 'user': dict(user)})
    except sqlite3.IntegrityError:
        db.close()
        return jsonify({'error': f'Username "{username}" sudah dipakai'}), 409


@settings_bp.route('/api/settings/users/<int:uid>', methods=['PUT'])
@role_required('admin')
def update_user(uid):
    data = request.get_json() or {}
    nama = data.get('nama', '').strip()
    role = data.get('role', '').strip()

    if role and role not in VALID_ROLES:
        return jsonify({'error': 'Role tidak valid'}), 400
    if uid == session['user_id'] and role and role != 'admin':
        return jsonify({'error': 'Tidak bisa mengubah role akun sendiri'}), 400

    db = get_db()
    if nama:
        db.execute("UPDATE users SET nama=? WHERE id=?", (nama, uid))
    if role:
        db.execute("UPDATE users SET role=? WHERE id=?", (role, uid))
    db.commit()
    user = db.execute("SELECT id, username, nama, role, created_at FROM users WHERE id=?", (uid,)).fetchone()
    db.close()
    if not user:
        return jsonify({'error': 'User tidak ditemukan'}), 404
    return jsonify({'success': True, 'user': dict(user)})


@settings_bp.route('/api/settings/users/<int:uid>/reset-password', methods=['POST'])
@role_required('admin')
def reset_password(uid):
    data = request.get_json() or {}
    new_pw = data.get('password', '')
    if len(new_pw) < 8:
        return jsonify({'error': 'Password minimal 8 karakter'}), 400

    db = get_db()
    user = db.execute("SELECT id FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        db.close()
        return jsonify({'error': 'User tidak ditemukan'}), 404
    db.execute("UPDATE users SET password_hash=? WHERE id=?",
               (generate_password_hash(new_pw), uid))
    db.commit()
    db.close()
    return jsonify({'success': True, 'message': 'Password berhasil direset'})


@settings_bp.route('/api/settings/users/<int:uid>', methods=['DELETE'])
@role_required('admin')
def delete_user(uid):
    if uid == session['user_id']:
        return jsonify({'error': 'Tidak bisa menghapus akun sendiri'}), 400

    db = get_db()
    user = db.execute("SELECT id, username FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        db.close()
        return jsonify({'error': 'User tidak ditemukan'}), 404
    db.execute("DELETE FROM users WHERE id=?", (uid,))
    db.commit()
    db.close()
    return jsonify({'success': True, 'message': f'User "{user["username"]}" dihapus'})
