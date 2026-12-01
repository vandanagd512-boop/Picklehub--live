import os
import sys
import traceback

# Ensure project root is on sys.path for Vercel Python serverless runtime
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

try:
    from app import app as _flask_app
    from app.models.db import db

    with _flask_app.app_context():
        try:
            db.create_all()
            from app.services.seed_service import seed_products_if_empty
            seed_products_if_empty()
        except Exception as init_err:
            print(f"Vercel startup init notice: {init_err}")

    class _VercelRootFixMiddleware:
        """Normalize Vercel rewrite path /api/index to / so Flask home route matches."""
        def __init__(self, wsgi_app):
            self.wsgi_app = wsgi_app

        def __call__(self, environ, start_response):
            path = (environ.get('PATH_INFO') or '').rstrip('/')
            if path in ('/api/index', '/api/index.py', '/index.py', '/api', ''):
                environ['PATH_INFO'] = '/'
            return self.wsgi_app(environ, start_response)

    _flask_app.wsgi_app = _VercelRootFixMiddleware(_flask_app.wsgi_app)
    app = _flask_app
except Exception:
    _startup_tb = traceback.format_exc()
    from flask import Flask
    app = Flask(__name__)

    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def _startup_error(path):
        return f"<pre>Startup Error:\n{_startup_tb}</pre>", 500
