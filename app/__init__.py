from flask import Flask
from flask_cors import CORS
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from app.config import Config
from app.models.db import db, migrate
import os
from datetime import datetime, timedelta

login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'
csrf = CSRFProtect()

def create_app(config_class=Config):
    static_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static'))
    app = Flask(__name__, static_folder=static_dir, static_url_path='/static')
    app.config.from_object(config_class)
    
    # Initialize extensions
    CORS(app)
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    
    # Register Jinja globals
    app.jinja_env.globals.update(max=max, min=min, timedelta=timedelta, datetime=datetime)
    
    # Create upload directories safely (serverless environments may be read-only)
    try:
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'products'), exist_ok=True)
        os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'profiles'), exist_ok=True)
    except OSError:
        pass
    
    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp
    from app.routes.products import products_bp
    from app.routes.cart import cart_bp
    from app.routes.orders import orders_bp
    from app.routes.seller import seller_bp
    from app.routes.admin import admin_bp
    from app.routes.api import api_bp
    from app.routes.uploads import uploads_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(main_bp)
    app.register_blueprint(products_bp, url_prefix='/products')
    app.register_blueprint(cart_bp, url_prefix='/cart')
    app.register_blueprint(orders_bp, url_prefix='/orders')
    app.register_blueprint(seller_bp, url_prefix='/seller')
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(uploads_bp)
    
    # User loader for Flask-Login
    from app.models.user import User
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(user_id)
    
    # Error handlers
    from app.utils.error_handlers import register_error_handlers
    register_error_handlers(app)

    # Normalize Vercel rewrite paths (__vpath or /api/index) regardless of entrypoint
    from urllib.parse import parse_qsl, urlencode

    class _VercelPathFixMiddleware:
        def __init__(self, wsgi_app):
            self.wsgi_app = wsgi_app

        def __call__(self, environ, start_response):
            qs = environ.get('QUERY_STRING', '')
            if '__vpath=' in qs:
                params = parse_qsl(qs, keep_blank_values=True)
                vpath = None
                remaining = []
                for k, v in params:
                    if k == '__vpath' and vpath is None:
                        vpath = v
                    else:
                        remaining.append((k, v))
                if vpath is not None:
                    if not vpath.startswith('/'):
                        vpath = '/' + vpath
                    environ['PATH_INFO'] = vpath
                    environ['QUERY_STRING'] = urlencode(remaining)
            else:
                path = (environ.get('PATH_INFO') or '').rstrip('/')
                if path in ('/api/index', '/api/index.py', '/index.py', '/api', ''):
                    environ['PATH_INFO'] = '/'
            return self.wsgi_app(environ, start_response)

    app.wsgi_app = _VercelPathFixMiddleware(app.wsgi_app)

    if os.environ.get('VERCEL') or os.environ.get('VERCEL_ENV'):
        with app.app_context():
            try:
                db.create_all()
                from app.services.seed_service import seed_products_if_empty
                seed_products_if_empty()
            except Exception:
                pass
    
    return app

# WSGI application instance for gunicorn / deployment platforms
app = create_app()
