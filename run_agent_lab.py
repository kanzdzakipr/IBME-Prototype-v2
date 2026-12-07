"""Persistent local launcher with a separate working database."""
import os
import secrets
import socket
import sqlite3
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = 'http://127.0.0.1:4532/agent-office'


def open_when_ready():
    for _ in range(40):
        try:
            with urllib.request.urlopen(URL, timeout=1):
                if os.environ.get('BRIMMS_OPEN_BROWSER', '1') != '0':
                    webbrowser.open(URL)
                return
        except OSError:
            time.sleep(.5)


if __name__ == '__main__':
    with socket.socket() as probe:
        occupied = probe.connect_ex(('127.0.0.1', 4532)) == 0
    if occupied:
        print('Port 4532 sedang digunakan. Buka '+URL+' atau tutup server lama sebelum menjalankan lagi.', flush=True)
        raise SystemExit(0)
    local = ROOT / 'data' / 'local'
    local.mkdir(parents=True, exist_ok=True)
    key = local / 'secret.key'
    if not key.exists():
        key.write_text(secrets.token_hex(32), encoding='ascii')
    os.environ.setdefault('SECRET_KEY', key.read_text(encoding='ascii').strip())
    target = local / 'bridge.db'
    if not target.exists():
        source = sqlite3.connect('file:'+ (ROOT / 'data' / 'bridge.db').as_posix()+'?mode=ro', uri=True)
        destination = sqlite3.connect(target)
        try:
            source.backup(destination)
        finally:
            destination.close()
            source.close()
    import database
    database.DB_PATH = str(target)
    from app import app
    print('\nBrIMMS Agent Lab: '+URL, flush=True)
    print('Biarkan jendela ini terbuka. Tutup dengan Ctrl+C.', flush=True)
    print('Data kerja: '+str(target)+'\n', flush=True)
    threading.Thread(target=open_when_ready, daemon=True).start()
    app.run(host='127.0.0.1', port=4532, debug=False, use_reloader=False)
