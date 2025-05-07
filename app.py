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
    
    # Register webhook routes directly at the root level for maximum compatibility
    @app.route('/sms4free', methods=['GET', 'POST'])
    @app.route('/webhooks/sms4free/direct', methods=['GET', 'POST'])
    @app.route('/webhook/sms4free/direct', methods=['GET', 'POST'])
    @app.route('/sms', methods=['GET', 'POST'])  # Added for sms4bizz.top/sms
    @app.route('/webhook/sms', methods=['GET', 'POST'])
    @app.route('/webhook/sms4free', methods=['GET', 'POST'])
    @app.route('/api/sms/webhook', methods=['GET', 'POST'])
    @app.route('/api/sms4free/webhook', methods=['GET', 'POST'])
    @app.route('/api/sms4free/incoming', methods=['GET', 'POST'])
    @app.route('/webhooks/sms', methods=['GET', 'POST'])
    @app.route('/webhooks/sms4free', methods=['GET', 'POST'])
    def emergency_direct_webhook():
        """Super emergency webhook handler - bypasses all security and error handling"""
        # Immediately create a log file entry with the raw request details
        with open('logs/webhook_emergency.log', 'a') as f:
            from datetime import datetime
            import sys
            
            # Log basic request info
            from flask import request
            path = request.path
            method = request.method
            timestamp = datetime.now().isoformat()
            f.write(f"\n\n{'='*50}\n")
            f.write(f"EMERGENCY WEBHOOK RECEIVED - Path: {path}\n")
            f.write(f"Time: {timestamp}\n")
            f.write(f"Method: {method}\n")
            
            # Log request data
            try:
                raw_data = request.get_data(as_text=True)
                f.write(f"Raw data: {raw_data[:1000]}\n")
                
                # Try parsing form data
                if request.form:
                    f.write(f"Form data: {request.form.to_dict()}\n")
                
                # Try parsing JSON data
                if request.is_json:
                    f.write(f"JSON data: {request.json}\n")
                    
            except Exception as e:
                f.write(f"Error logging request data: {str(e)}\n")
                
            # Always flush to ensure data is written
            f.flush()
        """Direct webhook endpoint registered at the root level"""
        from flask import request, jsonify
        import logging
        import json
        from datetime import datetime
        
        logger = logging.getLogger(__name__)
        path = request.path
        logger.info(f"EMERGENCY DIRECT WEBHOOK - Path: {path}, Method: {request.method}, IP: {request.remote_addr}")
        # More visible logging for the specific SMS path
        if path == '/sms':
            print(f"******************************************")
            print(f"** SMS WEBHOOK RECEIVED at /sms - {datetime.now()}")
            print(f"** Method: {request.method}, IP: {request.remote_addr}")
            print(f"******************************************")
        
        # Handle GET requests for verification
        if request.method == 'GET':
            return jsonify({
                'status': 'success',
                'message': 'Emergency webhook endpoint is accessible',
                'timestamp': datetime.utcnow().isoformat()
            })
        
        # Handle POST requests for incoming messages
        try:
            # Get raw data
            raw_data = request.get_data(as_text=True)
            logger.info(f"EMERGENCY WEBHOOK RAW DATA: {raw_data[:500]}")
            
            # Try to parse data in various formats
            parsed_data = {}
            if request.is_json:
                parsed_data = request.json
            elif request.form:
                parsed_data = request.form.to_dict()
            else:
                try:
                    # Try as JSON
                    parsed_data = json.loads(raw_data)
                except:
                    # Try as query string
                    if '=' in raw_data and '&' in raw_data:
                        try:
                            params = {}
                            for param in raw_data.split('&'):
                                if '=' in param:
                                    key, value = param.split('=', 1)
                                    params[key] = value
                            parsed_data = params
                        except Exception as e:
                            logger.error(f"Error parsing query string: {str(e)}")
            
            logger.info(f"EMERGENCY WEBHOOK PARSED DATA: {parsed_data}")
            
            # Extract message parameters
            sender = parsed_data.get('sender', '') or parsed_data.get('from', '')
            message = parsed_data.get('msg', '') or parsed_data.get('message', '')
            receiver = parsed_data.get('receiver', '') or parsed_data.get('to', '')
            
            if sender and message:
                # Process the message with our service
                from services.integration_service import receive_external_message
                result = receive_external_message(
                    phone_number=sender,
                    message_content=message,
                    source="emergency_webhook_direct",
                    metadata={
                        'webhook_timestamp': datetime.now().isoformat(),
                        'to_number': receiver,
                        'raw_data': str(parsed_data)
                    }
                )
                logger.info(f"Message processed: {result}")
                return jsonify(result)
            else:
                logger.error(f"Missing sender or message in webhook data: {parsed_data}")
                return jsonify({
                    'status': 'error',
                    'message': 'Missing sender or message parameter',
                    'received_data': parsed_data
                }), 400
                
        except Exception as e:
            logger.error(f"Error in emergency webhook: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return jsonify({
                'status': 'error',
                'message': f'Error processing webhook: {str(e)}'
            }), 500
    
    logger.info("Application initialized and database tables created")
    
    # Create a self-ping mechanism to keep the application alive
    def self_ping_task():
        """
        Periodically ping our own application to keep it alive on Replit
        This prevents the app from hibernating and missing webhook calls
        """
        base_url = os.environ.get("APP_BASE_URL", "https://ai-message-analytics-yaaqovb.replit.app")
        ping_interval = int(os.environ.get("PING_INTERVAL_SECONDS", 120))  # 2 minutes by default
        
        while True:
            try:
                # Sleep first, to allow the app to fully initialize
                time.sleep(ping_interval)
                
                # Ping the root URL
                response = requests.get(f"{base_url}/")
                logger.info(f"Self-ping performed with status: {response.status_code}")
                
                # Also ping the webhook URLs to keep them active
                webhook_response = requests.get(f"{base_url}/webhooks/sms4free/direct")
                logger.info(f"Webhook sms4free ping performed with status: {webhook_response.status_code}")
                
                # Ping the new SMS webhook URL as well
                new_webhook_response = requests.get(f"{base_url}/sms")
                logger.info(f"Webhook sms ping performed with status: {new_webhook_response.status_code}")
            
            except Exception as e:
                logger.error(f"Error in self-ping: {str(e)}")
    
    # Start self-ping in a separate thread
    self_ping_thread = threading.Thread(target=self_ping_task, daemon=True)
    self_ping_thread.name = "SelfPingTask"
    self_ping_thread.start()
    logger.info("Started self-ping mechanism to keep application alive")

