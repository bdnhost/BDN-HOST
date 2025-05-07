import os
import logging
import threading
import time
import requests

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_cors import CORS
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix


# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
# create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)  # needed for url_for to generate with https

# Enable CORS for all routes
CORS(app, resources={r"/*": {"origins": "*"}}, supports_credentials=True)

# configure the database - use SQLite by default
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///sms_dashboard.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# initialize the app with the extension
db.init_app(app)

# Initialize login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'  # The name of the login route
login_manager.login_message = 'יש להתחבר למערכת כדי לצפות בדף זה'
login_manager.login_message_category = 'warning'

# User loader function for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    from models import User
    return User.query.get(int(user_id))

# נרשום את כל נתיבי ה-webhook יחד ב-integration_routes

# נשתמש רק במימוש אחד של webhook להימנע מהתנגשויות
from direct_webhook_solution import register_direct_webhook  # Custom SMS4FREE webhook

with app.app_context():
    # Import models to ensure tables are created
    import models  # noqa: F401
    from routes import register_routes  # noqa: F401
    from integration_routes_landing import register_landing_routes  # נתיבים לטפסים מדפי נחיתה
    from routes_notifications import register_notification_routes  # נתיבים להתראות
    
    # Start notification processor in a separate thread
    from threading import Thread
    from services.notification_service import process_global_notifications
    notification_thread = Thread(target=process_global_notifications, daemon=True)
    notification_thread.name = "NotificationProcessor"
    notification_thread.start()
    logger.info("Started notification processor thread")
    
    db.create_all()
    register_routes(app)
    register_direct_webhook(app)  # רישום נתיב ה-webhook עבור SMS4FREE
    register_landing_routes(app)  # רישום נתיבי API לטפסים מדפי נחיתה
    register_notification_routes(app)  # רישום נתיבי API להתראות
    
    logger.info("Application initialized and database tables created")
    
    # Create a self-ping mechanism to keep the application alive
    def self_ping_task():
        """
        Periodically ping our own application to keep it alive on Replit
        This prevents the app from hibernating and missing webhook calls
        """
        base_url = os.environ.get("APP_BASE_URL", "https://ai-message-analytics-yaaqovb.replit.app")
        ping_interval = int(os.environ.get("PING_INTERVAL_SECONDS", 240))  # 4 minutes by default
        
        while True:
            try:
                # Sleep first, to allow the app to fully initialize
                time.sleep(ping_interval)
                
                # Ping the root URL
                response = requests.get(f"{base_url}/")
                logger.info(f"Self-ping performed with status: {response.status_code}")
                
                # Also ping the webhook URL to keep it active
                webhook_response = requests.get(f"{base_url}/webhooks/sms4free/direct")
                logger.info(f"Webhook ping performed with status: {webhook_response.status_code}")
            
            except Exception as e:
                logger.error(f"Error in self-ping: {str(e)}")
    
    # Start self-ping in a separate thread
    self_ping_thread = threading.Thread(target=self_ping_task, daemon=True)
    self_ping_thread.name = "SelfPingTask"
    self_ping_thread.start()
    logger.info("Started self-ping mechanism to keep application alive")

