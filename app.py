from flask import Flask, render_template, send_from_directory
from flask_session import Session
from werkzeug.middleware.proxy_fix import ProxyFix
from extensions import limiter
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from database import init_db, get_db, IS_VERCEL, UPLOAD_DIR
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.portfolio import portfolio_bp
from routes.bms import bms_bp
from routes.database_module import db_module_bp
from routes.inspeksi import inspeksi_bp
from routes.bim import bim_bp
from routes.forge import forge_bp
from routes.pages import pages_bp
from routes.settings import settings_bp
from routes.pemeliharaan import pemeliharaan_bp
from routes.agent_office import agent_office_bp, init_agent_office
from routes.decision_lab import bp as decision_lab_bp, init_decision_lab
from routes.year_simulation import bp as year_simulation_bp, init_year_simulation
from routes.prototype_guide import bp as prototype_guide_bp
from routes.testing_guide import bp as testing_guide_bp
from routes.evidence_lab import bp as evidence_lab_bp, init_evidence_lab
from routes.innovation_eval import bp as innovation_eval_bp, init_innovation_eval

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, 'templates'),
    static_folder=os.path.join(BASE_DIR, 'static'),
)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_prefix=1)

_secret = os.environ.get('SECRET_KEY')
if not _secret:
    import warnings
    warnings.warn('SECRET_KEY env var not set - using insecure default. Set it for production.')
    _secret = 'dev-insecure-ibme-v2-2026'
app.secret_key = _secret

app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
if os.environ.get('HTTPS_ENABLED', '1' if IS_VERCEL else '0') == '1':
    app.config['SESSION_COOKIE_SECURE'] = True

if IS_VERCEL:
    os.makedirs(UPLOAD_DIR, exist_ok=True)
else:
    app.config['SESSION_TYPE'] = 'filesystem'
    app.config['SESSION_FILE_DIR'] = os.path.join(os.path.dirname(__file__), 'data', 'sessions')
    os.makedirs(app.config['SESSION_FILE_DIR'], exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    Session(app)

limiter.init_app(app)

app.register_blueprint(auth_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(portfolio_bp)
app.register_blueprint(bms_bp)
app.register_blueprint(db_module_bp)
app.register_blueprint(inspeksi_bp)
app.register_blueprint(bim_bp)
app.register_blueprint(forge_bp)
app.register_blueprint(pages_bp)
app.register_blueprint(settings_bp)
app.register_blueprint(pemeliharaan_bp)
app.register_blueprint(agent_office_bp)
app.register_blueprint(decision_lab_bp)
app.register_blueprint(year_simulation_bp)
app.register_blueprint(prototype_guide_bp)
app.register_blueprint(testing_guide_bp)
app.register_blueprint(evidence_lab_bp)
app.register_blueprint(innovation_eval_bp)


@app.route('/')
def root():
    stats = {'total_bridges': 75, 'darurat': 13, 'rehab': 4, 'inspeksi': 100}
    try:
        db = get_db()
        stats['total_bridges'] = db.execute("SELECT COUNT(*) FROM jembatan").fetchone()[0]
        stats['darurat'] = db.execute("SELECT COUNT(*) FROM jembatan WHERE penanganan_darurat=1").fetchone()[0]
        stats['rehab'] = db.execute("SELECT COUNT(*) FROM jembatan WHERE rehabilitasi=1").fetchone()[0]
        stats['inspeksi'] = db.execute("SELECT COUNT(*) FROM inspeksi WHERE status!='Draft'").fetchone()[0]
        db.close()
    except Exception:
        pass
    return render_template('homepage.html', stats=stats)


if IS_VERCEL:
    @app.route('/static/uploads/<path:filename>')
    def serve_vercel_upload(filename):
        return send_from_directory(UPLOAD_DIR, filename)


@app.errorhandler(403)
def forbidden(e):
    from flask import session, redirect, url_for
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    return render_template('403.html'), 403


@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('500.html'), 500


@app.errorhandler(429)
def too_many_requests(e):
    return render_template('429.html'), 429


# Init DB at import time - works with Gunicorn workers
with app.app_context():
    init_db()
    init_agent_office()
    init_decision_lab()
    init_year_simulation()
    init_evidence_lab()
    init_innovation_eval()

if __name__ == '__main__':
    debug = os.environ.get('FLASK_DEBUG', '0') == '1'
    port = int(os.environ.get('PORT', '5050'))
    app.run(debug=debug, host='0.0.0.0', port=port)
