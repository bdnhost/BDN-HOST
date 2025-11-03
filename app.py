import os
import logging
import threading
import time
import requests
from datetime import datetime


# Load environment variables from .env file FIRST, before any Flask initialization
def load_env_file():
    """Load environment variables from .env file with proper error handling"""
    env_file_path = ".env"

    if os.path.exists(env_file_path):
        print(f"Loading environment variables from {env_file_path}...")
        try:
            with open(env_file_path, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()

                    # Skip empty lines and comments
                    if not line or line.startswith("#"):
                        continue

                    # Parse key=value pairs
                    if "=" in line:
                        try:
                            key, value = line.split("=", 1)
                            key = key.strip()
                            value = value.strip().strip("\"'")

                            # Skip empty keys
                            if not key:
                                continue

                            os.environ[key] = value
                            print(f"  Set {key}")

                        except Exception as e:
                            print(
                                f"Warning: Error parsing line {line_num} in {env_file_path}: {line}"
                            )
                    else:
                        print(
                            f"Warning: Invalid format on line {line_num} in {env_file_path}: {line}"
                        )

            print("Environment variables loaded successfully!")

        except Exception as e:
            print(f"Error loading {env_file_path}: {e}")
    else:
        print(f"Warning: {env_file_path} file not found")


# Load environment variables BEFORE importing Flask
load_env_file()

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_cors import CORS
from flask_wtf.csrf import CSRFProtect
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event
from sqlalchemy.orm import Session
from sqlalchemy.sql import Select
from werkzeug.middleware.proxy_fix import ProxyFix

# Configure logging - optimized for production
logging.basicConfig(
    level=logging.INFO,  # Reduced from DEBUG to INFO
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


from database import db, Base

# create the app
app = Flask(__name__)

# AFTER loading .env, now we can safely check SESSION_SECRET
app.secret_key = os.environ.get("SESSION_SECRET")
if not app.secret_key:
    raise RuntimeError("SESSION_SECRET environment variable must be set for security")
app.wsgi_app = ProxyFix(
    app.wsgi_app, x_proto=1, x_host=1
)  # needed for url_for to generate with https

# CSRF protection configuration
app.config["SECRET_KEY"] = app.secret_key
app.config["WTF_CSRF_ENABLED"] = True  # Enable CSRF protection
app.config["WTF_CSRF_TIME_LIMIT"] = None  # No time limit for CSRF tokens

# Enable CORS for all routes - restrict origins for security
allowed_origins = os.environ.get(
    "ALLOWED_ORIGINS",
    "http://localhost:5000,http://localhost:6000,http://localhost:8000,https://*.replit.dev",
).split(",")
CORS(
    app,
    resources={
        r"/*": {
            "origins": allowed_origins,
            "methods": ["GET", "POST", "DELETE", "OPTIONS"],
            "allow_headers": [
                "Content-Type",
                "Authorization",
                "X-Requested-With",
                "X-CSRFToken",
            ],
        }
    },
    supports_credentials=True,
)


# Database configuration with robust fallback mechanism
def configure_database():
    """Configure database with multiple fallback options"""
    # Get database URL from environment
    database_url = os.environ.get("DATABASE_URL")

    if not database_url:
        # Try multiple database path formats
        current_dir = os.getcwd()
        possible_paths = [
            f"sqlite:///{os.path.join(current_dir, 'instance', 'sms_dashboard.db')}",
            f"sqlite:///{os.path.join(current_dir, 'sms_dashboard.db')}",
            "sqlite:///sms_dashboard.db",
            "sqlite:///instance/sms_dashboard.db",
        ]

        for path in possible_paths:
            db_path = path.replace("sqlite:///", "")
            if os.path.exists(os.path.dirname(db_path)):
                database_url = path
                logger.info(f"Using database path: {database_url}")
                break

        if not database_url:
            # Fallback to simplest path
            database_url = "sqlite:///instance/sms_dashboard.db"
            logger.info(f"Using default database path: {database_url}")

    # Test database connection and create if needed
    try:
        import sqlite3

        db_path = database_url.replace("sqlite:///", "")
        db_dir = os.path.dirname(db_path)

        # Ensure directory exists
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
            logger.info(f"Created database directory: {db_dir}")

        # Test connection
        if os.path.exists(db_path):
            conn = sqlite3.connect(db_path)
            conn.close()
            logger.info(f"Existing database connection successful: {database_url}")
        else:
            logger.info(f"Database will be created: {database_url}")

    except Exception as e:
        logger.warning(f"Database path test failed: {e}")
        # Use fallback database in current directory
        database_url = "sqlite:///sms_dashboard.db"
        logger.info(f"Using fallback database: {database_url}")

    return database_url


# Configure database
app.config["SQLALCHEMY_DATABASE_URI"] = configure_database()
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
    "pool_size": 10,  # Increase connection pool size
    "max_overflow": 20,  # Allow temporary connections
    "pool_timeout": 30,  # Connection timeout
    "echo": False,  # Disable SQL query logging in production
}
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Disable template caching for development - force reload of templates
app.config["TEMPLATES_AUTO_RELOAD"] = True

# initialize the app with the extension
db.init_app(app)


# Add custom Jinja2 filters
def nl2br(text):
    """Convert newlines to HTML line breaks"""
    if not text:
        return ""
    # אם הטקסט הוא dict, נכרה לו הטכלה למספר
    if isinstance(text, dict):
        return str(text)
    # אם הטקסט הוא string, נבצע החלפת שורות
    if isinstance(text, str):
        return text.replace("\n", "<br>\n")
    # אם זה לא string וגם לא dict, נהפוך אותו לstring
    return str(text)


app.jinja_env.filters["nl2br"] = nl2br

# Initialize CSRF protection
csrf = CSRFProtect(app)


# Make CSRF token function available to all templates
@app.context_processor
def inject_csrf_token():
    from flask_wtf.csrf import generate_csrf

    return dict(csrf_token=generate_csrf)


# Initialize login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"  # The name of the login route
login_manager.login_message = "יש להתחבר למערכת כדי לצפות בדף זה"
login_manager.login_message_category = "warning"


# User loader function for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    from models import User

    return User.query.get(int(user_id))


# נרשום את כל נתיבי ה-webhook יחד ב-integration_routes

# נשתמש בכל המימושים של webhook כדי להגדיל את הסיכוי שאחד מהם יעבוד
try:
    from direct_webhook_solution import (
        register_direct_webhook,
    )  # Custom SMS4FREE webhook
    from sms4free_webhook import (
        register_sms4free_webhook,
    )  # Dedicated SMS4FREE webhook handler

    webhook_imports_successful = True
except ImportError as e:
    logger.warning(f"Could not import webhook modules: {e}")
    webhook_imports_successful = False


with app.app_context():
    # Import models to ensure tables are created
    try:
        import models  # noqa: F401
        import models_landing_pages  # noqa: F401
        import models_email  # noqa: F401

        # Import landing pages routes
        from routes_landing_pages import landing_pages_bp

        app.register_blueprint(landing_pages_bp, url_prefix="/admin")

        # Add public landing page route (without admin prefix)
        from flask import render_template, jsonify, redirect, url_for, flash
        from models_landing_pages import LandingPage, LandingPageStatus
        from app import db

        @app.route("/lp/<slug>")
        def public_landing_page(slug):
            """Public landing page view"""
            try:
                page = LandingPage.query.filter_by(
                    slug=slug, status=LandingPageStatus.PUBLISHED
                ).first()
                if not page:
                    return render_template("errors/404.html"), 404

                # Increment view count
                page.views_count += 1
                db.session.commit()

                # If page has custom HTML, use it directly with real-time brand data injection
                if page.custom_html and page.custom_html.strip():
                    custom_html = page.custom_html

                    # Replace dynamic page ID placeholder with actual page ID
                    custom_html = custom_html.replace("DYNAMIC_PAGE_ID", str(page.id))

                    # Real-time brand data injection
                    if page.brand:
                        brand_phone = getattr(
                            page.brand, "contact_phone", None
                        ) or getattr(page.brand, "phone", None)
                        if brand_phone:
                            # Replace all phone number instances
                            custom_html = custom_html.replace("0532062346", brand_phone)
                            custom_html = custom_html.replace("0544995151", brand_phone)
                            if page.cta_phone and page.cta_phone != brand_phone:
                                custom_html = custom_html.replace(
                                    page.cta_phone, brand_phone
                                )

                        if page.brand.name:
                            # Replace company name instances
                            custom_html = custom_html.replace(
                                "BDNHOST", page.brand.name
                            )
                            custom_html = custom_html.replace(
                                "החברה שלנו", page.brand.name
                            )

                    return custom_html

                # Otherwise use basic template
                return render_template("landing_pages/public_template.html", page=page)

            except Exception as e:
                logger.error(f"Error rendering public landing page {slug}: {str(e)}")
                return render_template("errors/500.html"), 500

        logger.info("Models imported successfully")
    except ImportError as e:
        logger.warning(f"Could not import some models: {e}")

    # Setup centralized soft-delete filtering for CampaignRecipient
    @event.listens_for(Session, "do_orm_execute")
    def add_soft_delete_filter(orm_execute_state):
        """Automatically filter out soft-deleted CampaignRecipient records unless explicitly requested"""
        # Only apply to SELECT statements
        if not orm_execute_state.is_select:
            return

        # Skip if explicitly requesting deleted records
        if orm_execute_state.execution_options.get("include_deleted", False):
            return

        # Apply soft-delete filter using with_loader_criteria for reliable filtering
        try:
            from sqlalchemy.orm import with_loader_criteria
            from models import CampaignRecipient

            orm_execute_state.statement = orm_execute_state.statement.options(
                with_loader_criteria(
                    CampaignRecipient,
                    lambda cls: cls.deleted_at.is_(None),
                    include_aliases=True,
                )
            )
            logger.debug("Soft-delete filter applied")
        except ImportError:
            # Models not available yet
            pass

    logger.info(
        "Centralized soft-delete filtering setup attempted for CampaignRecipient"
    )

    # Create database tables with error handling
    try:
        db.create_all()
        logger.info("Database tables created/verified successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        # Try to create tables one by one for better error identification
        try:
            from models import User

            db.create_all()
            logger.info("Basic database tables created successfully")
        except Exception as e2:
            logger.error(f"Failed to create basic tables: {e2}")

    # Try to register routes with error handling
    try:
        import routes  # noqa: F401

        routes.register_routes(app)
        logger.info("Main routes registered successfully")
    except Exception as e:
        logger.error(f"Error registering main routes: {e}")

    # Register price quote routes
    try:
        from routes_price_quotes import register_price_quote_routes

        register_price_quote_routes(app)
        logger.info("Price quote routes registered successfully")
    except Exception as e:
        logger.warning(f"Could not register price quote routes: {e}")

    # Register webhook routes if imports were successful
    if webhook_imports_successful:
        try:
            register_direct_webhook(app)
            register_sms4free_webhook(app)
            logger.info("Webhook routes registered successfully")
        except Exception as e:
            logger.warning(f"Could not register some webhook routes: {e}")

    # Register email routes
    try:
        from routes_email import register_email_routes

        register_email_routes(app)
        logger.info("Email routes registered successfully")
    except Exception as e:
        logger.error(f"Could not register email routes: {e}")

    # Register email incoming routes
    try:
        from routes_email_incoming import register_email_incoming_routes

        register_email_incoming_routes(app)
        logger.info("Email incoming routes registered successfully")
    except Exception as e:
        logger.error(f"Could not register email incoming routes: {e}")

    # Basic webhook routes for SMS
    @app.route("/sms", methods=["GET", "POST"])
    @app.route("/webhooks/sms4free/direct", methods=["GET", "POST"])
    def basic_webhook():
        """Basic webhook endpoint for SMS"""
        from flask import request, jsonify

        logger.info(f"Webhook received: {request.method} {request.path}")

        if request.method == "GET":
            return jsonify(
                {
                    "status": "success",
                    "message": "Webhook endpoint is active",
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )

        # For POST requests, log the data
        try:
            data = request.get_data(as_text=True)
            logger.info(f"Webhook data received: {data[:200]}...")
            return jsonify(
                {
                    "status": "success",
                    "message": "Data received and logged",
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )
        except Exception as e:
            logger.error(f"Error processing webhook: {e}")
            return jsonify({"status": "error", "message": str(e)}), 500

    logger.info("✨ Flask application initialized successfully")
    logger.info("📱 System ready to serve requests on port 5000")


# Create app instance at the module level
app = create_app() if "create_app" in locals() else app
