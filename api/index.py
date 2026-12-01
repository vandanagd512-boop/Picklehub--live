import os
import sys
import traceback

# Ensure project root is on sys.path for Vercel Python serverless runtime
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

try:
    from app import app
    from app.models.db import db

    with app.app_context():
        try:
            db.create_all()
            from app.services.seed_service import seed_products_if_empty
            seed_products_if_empty()
        except Exception as init_err:
            print(f"Vercel startup init notice: {init_err}")
except Exception:
    _startup_tb = traceback.format_exc()
    from flask import Flask
    app = Flask(__name__)

    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def _startup_error(path):
        return f"<pre>Startup Error:\n{_startup_tb}</pre>", 500
