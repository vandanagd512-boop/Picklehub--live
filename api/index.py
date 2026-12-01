import os
import sys

# Ensure project root is on sys.path for Vercel Python serverless runtime
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app import app
from app.models.db import db

with app.app_context():
    try:
        db.create_all()
        from app.services.seed_service import seed_products_if_empty
        seed_products_if_empty()
    except Exception as e:
        print(f"Vercel startup init notice: {e}")
