from flask import Blueprint, jsonify, request
from routes.dashboard import login_required
import os, time, threading

forge_bp = Blueprint('forge', __name__)

_token_lock = threading.Lock()
_token_store = {
    'access_token': None,
    'expires_at': None
}

FORGE_CLIENT_ID = os.environ.get('FORGE_CLIENT_ID')
FORGE_CLIENT_SECRET = os.environ.get('FORGE_CLIENT_SECRET')
APS_TOKEN_URL = 'https://developer.api.autodesk.com/authentication/v2/token'


def _fetch_server_token():
    """2-legged OAuth via server credentials (FORGE_CLIENT_ID + FORGE_CLIENT_SECRET)."""
    try:
        import requests as req
        resp = req.post(APS_TOKEN_URL, data={
            'client_id': FORGE_CLIENT_ID,
            'client_secret': FORGE_CLIENT_SECRET,
            'grant_type': 'client_credentials',
            'scope': 'viewables:read'
        }, timeout=10)
        if resp.ok:
            data = resp.json()
            with _token_lock:
                _token_store['access_token'] = data['access_token']
                _token_store['expires_at'] = time.time() + data.get('expires_in', 3600) - 300
            return True
        print(f'[Forge] OAuth failed {resp.status_code}: {resp.text[:200]}')
    except Exception as e:
        print(f'[Forge] OAuth error: {e}')
    return False


def _token_valid():
    with _token_lock:
        now = time.time()
        return bool(
            _token_store['access_token'] and
            (not _token_store['expires_at'] or now < _token_store['expires_at'])
        )


@forge_bp.route('/api/forge/status')
@login_required
def get_status():
    has_creds = bool(FORGE_CLIENT_ID and FORGE_CLIENT_SECRET)
    token_ok = _token_valid()
    with _token_lock:
        exp = _token_store['expires_at']
    return jsonify({
        'mode': 'server' if has_creds else 'client',
        'has_token': token_ok,
        'needs_token': not has_creds and not token_ok,
        'expires_at': exp
    })


@forge_bp.route('/api/forge/token', methods=['GET'])
@login_required
def get_token():
    now = time.time()

    if FORGE_CLIENT_ID and FORGE_CLIENT_SECRET:
        if not _token_valid():
            if not _fetch_server_token():
                return jsonify({
                    'error': 'server_auth_failed',
                    'message': 'OAuth gagal. Cek FORGE_CLIENT_ID / FORGE_CLIENT_SECRET.'
                }), 503
        with _token_lock:
            token = _token_store['access_token']
            exp = _token_store['expires_at']
        expires_in = max(0, int((exp or now + 3600) - now))
        return jsonify({
            'access_token': token,
            'expires_in': expires_in,
            'token_type': 'Bearer',
            'source': 'server'
        })

    with _token_lock:
        token = _token_store['access_token']
        exp = _token_store['expires_at']

    if not token:
        return jsonify({'error': 'no_token', 'message': 'Token belum diset.'}), 401

    if exp and now >= exp:
        with _token_lock:
            _token_store['access_token'] = None
        return jsonify({'error': 'token_expired', 'message': 'Token expired.'}), 401

    expires_in = max(0, int((exp or 0) - now)) if exp else 3600
    return jsonify({
        'access_token': token,
        'expires_in': expires_in,
        'token_type': 'Bearer',
        'source': 'client'
    })


@forge_bp.route('/api/forge/token', methods=['POST'])
@login_required
def set_token():
    data = request.get_json() or {}
    token = data.get('access_token', '').strip()
    if not token:
        return jsonify({'error': 'Token kosong'}), 400

    expires_in = int(data.get('expires_in', 3600))
    with _token_lock:
        _token_store['access_token'] = token
        _token_store['expires_at'] = time.time() + expires_in - 60

    return jsonify({
        'success': True,
        'expires_in': expires_in,
        'expires_at': _token_store['expires_at']
    })
