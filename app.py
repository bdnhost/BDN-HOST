import os
import logging
import threading
import time
import requests
from datetime import datetime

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
# הוסרנו את הייבוא הבעייתי של register_toggle_status_routes


# Configure logging - optimized for production
logging.basicConfig(
    level=logging.INFO,  # Reduced from DEBUG to INFO
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    pass


db = SQLAlchemy(model_class=Base)
# create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET")
if not app.secret_key:
    raise RuntimeError("SESSION_SECRET environment variable must be set for security")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)  # needed for url_for to generate with https

# CSRF protection configuration
app.config['SECRET_KEY'] = app.secret_key
app.config['WTF_CSRF_ENABLED'] = True  # Enable CSRF protection
app.config['WTF_CSRF_TIME_LIMIT'] = None  # No time limit for CSRF tokens

# Enable CORS for all routes - restrict origins for security
allowed_origins = os.environ.get("ALLOWED_ORIGINS", "http://localhost:5000,https://*.replit.dev").split(",")
CORS(app, resources={r"/*": {"origins": allowed_origins, "methods": ["GET", "POST", "DELETE", "OPTIONS"], 
                           "allow_headers": ["Content-Type", "Authorization", "X-Requested-With", "X-CSRFToken"]}},
    supports_credentials=True)

# configure the database - use PostgreSQL
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///sms_dashboard.db")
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
app.config['TEMPLATES_AUTO_RELOAD'] = True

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
        return text.replace('\n', '<br>\n')
    # אם זה לא string וגם לא dict, נהפוך אותו לstring
    return str(text)

app.jinja_env.filters['nl2br'] = nl2br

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
login_manager.login_view = 'login'  # The name of the login route
login_manager.login_message = 'יש להתחבר למערכת כדי לצפות בדף זה'
login_manager.login_message_category = 'warning'

# User loader function for Flask-Login
@login_manager.user_loader
def load_user(user_id):
    from models import User
    return User.query.get(int(user_id))

# נרשום את כל נתיבי ה-webhook יחד ב-integration_routes

# נשתמש בכל המימושים של webhook כדי להגדיל את הסיכוי שאחד מהם יעבוד
from direct_webhook_solution import register_direct_webhook  # Custom SMS4FREE webhook
from sms4free_webhook import register_sms4free_webhook  # Dedicated SMS4FREE webhook handler

with app.app_context():
    # Import models to ensure tables are created
    import models  # noqa: F401
    import models_landing_pages  # noqa: F401
    import models_email  # noqa: F401
    
    # Setup centralized soft-delete filtering for CampaignRecipient
    @event.listens_for(Session, "do_orm_execute")
    def add_soft_delete_filter(orm_execute_state):
        """Automatically filter out soft-deleted CampaignRecipient records unless explicitly requested"""
        # Only apply to SELECT statements
        if not orm_execute_state.is_select:
            return
            
        # Skip if explicitly requesting deleted records
        if orm_execute_state.execution_options.get('include_deleted', False):
            return
            
        # Apply soft-delete filter using with_loader_criteria for reliable filtering
        from sqlalchemy.orm import with_loader_criteria
        from models import CampaignRecipient
        
        orm_execute_state.statement = orm_execute_state.statement.options(
            with_loader_criteria(CampaignRecipient, lambda cls: cls.deleted_at.is_(None), include_aliases=True)
        )
    
    logger.info("Centralized soft-delete filtering enabled for CampaignRecipient")
    
    # Helper functions for soft-delete queries
    def get_active_recipients(campaign_id=None, **filters):
        """Get only active (non-deleted) recipients - explicitly filters deleted_at as safety net"""
        from models import CampaignRecipient
        query = CampaignRecipient.query.filter(CampaignRecipient.deleted_at.is_(None))
        if campaign_id:
            query = query.filter_by(campaign_id=campaign_id)
        for key, value in filters.items():
            query = query.filter(getattr(CampaignRecipient, key) == value)
        return query
    
    def get_all_recipients(campaign_id=None, **filters):
        """Get all recipients including soft-deleted ones"""
        from models import CampaignRecipient
        query = CampaignRecipient.query.execution_options(include_deleted=True)
        if campaign_id:
            query = query.filter_by(campaign_id=campaign_id)
        for key, value in filters.items():
            query = query.filter(getattr(CampaignRecipient, key) == value)
        return query
    
    # Make helper functions available globally
    app.get_active_recipients = get_active_recipients
    app.get_all_recipients = get_all_recipients
    # Import routes function to avoid circular import
    import routes  # noqa: F401
    from integration_routes_landing import register_landing_routes  # נתיבים לטפסים מדפי נחיתה
    from routes_notifications import register_notification_routes  # נתיבים להתראות
    from sms_receiver import register_sms_receiver  # SMS receiver endpoints
    
    # Register N8N integration routes
    from routes_n8n_integration import register_n8n_routes
    register_n8n_routes(app)
    
    # Start notification processor in a separate thread
    from threading import Thread
    from services.notification_service import process_global_notifications
    notification_thread = Thread(target=process_global_notifications, daemon=True)
    notification_thread.name = "NotificationProcessor"
    notification_thread.start()
    logger.info("Started notification processor thread")
    
    db.create_all()
    routes.register_routes(app)
    
    # Register price quote routes
    from routes_price_quotes import register_price_quote_routes
    register_price_quote_routes(app)
    
    # Register landing page routes
    from routes_landing_pages import landing_pages_bp
    app.register_blueprint(landing_pages_bp, url_prefix='/admin')
    
    # רישום נתיבי חשבוניות
    from routes_invoices import invoices_bp
    app.register_blueprint(invoices_bp)
    
    # רישום נתיבי הזמנות
    from routes_orders import orders_bp
    app.register_blueprint(orders_bp)
    
    # רישום נתיבי בדיקת מערכת
    from routes_system_test import system_test_bp
    app.register_blueprint(system_test_bp)
    logging.info("System test routes registered successfully")
    
    # רישום נתיבי מסלול משתמש
    from routes_user_journey import user_journey_bp
    app.register_blueprint(user_journey_bp)
    logging.info("User journey routes registered successfully")
    
    # Register public landing page form submission route
    @app.route('/api/landing-pages/<int:page_id>/submit', methods=['POST'])
    def submit_landing_page_form(page_id):
        """Submit landing page form (public endpoint)"""
        try:
            from services.landing_page_service import LandingPageService
            
            name = request.form.get('name')
            email = request.form.get('email')
            phone = request.form.get('phone')
            message = request.form.get('message')
            
            if not name or not email:
                # If it's an AJAX request, return JSON error
                if request.headers.get('Content-Type') == 'application/json' or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'error': 'נדרש שם ודוא"ל'}), 400
                # Otherwise redirect to error page
                return render_template('landing_pages/error.html', 
                                     error_message='נדרש שם ודוא"ל'), 400
            
            # Create submission
            submission = LandingPageService.submit_form(
                landing_page_id=page_id,
                name=name,
                email=email,
                phone=phone,
                message=message,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                referrer=request.headers.get('Referer')
            )
            
            logger.info(f"Landing page form submitted: {name} - {email} - {phone}")
            
            # Check if it's an AJAX request
            if request.headers.get('Content-Type') == 'application/json' or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({
                    'success': True,
                    'message': 'תודה! הפנייה שלך נשלחה בהצלחה',
                    'submission_id': submission.id
                })
            
            # For regular form submissions, redirect to thank you page
            submission_details = {
                'name': name,
                'email': email,
                'phone': phone,
                'submission_id': submission.id
            }
            return render_template('landing_pages/thank_you.html', 
                                 submission_details=submission_details)
            
        except Exception as e:
            logger.error(f"Error submitting landing page form: {str(e)}", exc_info=True)
            
            # Check if it's an AJAX request
            if request.headers.get('Content-Type') == 'application/json' or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'error': 'שגיאה בשליחת הפנייה'}), 500
            
            # For regular form submissions, show error page
            return render_template('landing_pages/error.html', 
                                 error_message='שגיאה בשליחת הפנייה. אנא נסה שוב מאוחר יותר.'), 500
    
    logger.info("Landing page routes registered")
    register_direct_webhook(app)  # רישום נתיב ה-webhook עבור SMS4FREE
    register_sms4free_webhook(app)  # רישום נתיב מיוחד עבור SMS4FREE
    register_landing_routes(app)  # רישום נתיבי API לטפסים מדפי נחיתה
    
    # Add direct route for /landing-pages
    from flask_login import login_required
    from flask import redirect, url_for
    
    @app.route('/landing-pages')
    @login_required
    def landing_pages_direct():
        """Direct access to landing pages list"""
        return redirect(url_for('landing_pages_admin.landing_pages_list'))
    register_notification_routes(app)  # רישום נתיבי API להתראות
    register_sms_receiver(app)  # Register integrated SMS receiver endpoints
    
    # Register AI management routes
    try:
        from routes_ai_management import register_ai_management_routes
        register_ai_management_routes(app)
        logger.info("AI management routes registered successfully")
    except Exception as e:
        logger.warning(f"Could not register AI management routes: {str(e)}")
    
    # נטפל בבעיות שירותי ניהול לקוחות בהמשך
    # בינתיים נרשום נתיב ישירות כאן
    
    # Add public order view route (without login requirement)
    from flask import jsonify, request, render_template
    from datetime import datetime
    
    @app.route('/orders/<int:order_id>/view', methods=['GET'])
    def public_order_view(order_id):
        """Public order view for customers (no login required)"""
        from models import Order
        try:
            order = Order.query.get_or_404(order_id)
            return render_template('orders/customer_view.html', order=order)
        except Exception as e:
            logger.error(f"Error viewing order {order_id}: {str(e)}")
            return jsonify({
                'status': 'error', 
                'message': f'Order {order_id} not found',
                'timestamp': datetime.utcnow().isoformat()
            }), 404
    from models import Customer
    
    @app.route('/api/customers/<int:customer_id>/toggle_status', methods=['POST'])
    def toggle_customer_status(customer_id):
        """שינוי סטטוס לקוח בין פעיל / לא פעיל / לשעבר"""
        try:
            customer = Customer.query.get_or_404(customer_id)
            
            # מעבר בין סטטוסים במחזוריות: פעיל -> לא פעיל -> לשעבר -> פעיל
            if customer.status == 'active':
                customer.status = 'inactive'
                status_message = 'הלקוח סומן כלא פעיל'
            elif customer.status == 'inactive':
                customer.status = 'former'
                status_message = 'הלקוח סומן כלקוח לשעבר'
            else:
                customer.status = 'active'
                status_message = 'הלקוח סומן כפעיל'
            
            # עדכון זמן השינוי
            customer.updated_at = datetime.utcnow()
            
            db.session.commit()
            return jsonify({'status': 'success', 'message': status_message, 'new_status': customer.status})
        except Exception as e:
            logger.error(f"שגיאה בשינוי סטטוס לקוח: {str(e)}", exc_info=True)
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    # Register telegram settings routes
    try:
        from routes_telegram_settings import telegram_settings_bp
        app.register_blueprint(telegram_settings_bp)
        logger.info("Telegram settings routes registered")
    except Exception as e:
        logger.warning(f"Could not register telegram settings routes: {e}")
    
    # Register telegram admin routes
    try:
        from routes_telegram_admin import register_telegram_admin_routes
        register_telegram_admin_routes(app)
        logger.info("Telegram admin routes registered")
    except Exception as e:
        logger.warning(f"Could not register telegram admin routes: {e}")
    
    # Register telegram API routes
    try:
        from routes_telegram_api import register_telegram_api_routes
        register_telegram_api_routes(app)
        logger.info("Telegram API routes registered")
    except Exception as e:
        logger.warning(f"Could not register telegram API routes: {e}")
    
    # Register spreadsheet integration routes
    from spreadsheet_routes import register_spreadsheet_routes
    register_spreadsheet_routes(app)  # רישום נתיבי API לקליטת הודעות מגיליונות
    
    # Register SMS status routes
    from routes_sms_status import register_sms_status_routes
    register_sms_status_routes(app)
    logger.info("SMS status routes registered successfully")
    
    # Register brand management routes
    try:
        from routes_brand_management import register_brand_management_routes
        register_brand_management_routes(app)
        logger.info("Brand management routes registered successfully")
    except Exception as e:
        logger.error(f"Error registering brand management routes: {str(e)}")
    
    # Register WordPress management routes
    try:
        from routes_wordpress import register_wordpress_routes
        register_wordpress_routes(app)
        logger.info("WordPress management routes registered successfully")
    except Exception as e:
        logger.error(f"Error registering WordPress routes: {str(e)}")
    
    # Register product catalog routes
    try:
        from routes_product_catalog import register_product_catalog_routes
        register_product_catalog_routes(app)
        logger.info("Product catalog routes registered successfully")
    except Exception as e:
        logger.error(f"Error registering product catalog routes: {str(e)}")

    # Register external leads API routes
    try:
        from routes_external_leads_api import register_external_leads_api
        if register_external_leads_api(app):
            logger.info("External leads API routes registered successfully")
    except Exception as e:
        logger.error(f"Failed to register external leads API routes: {str(e)}")
    
    # Register email system routes
    try:
        from routes_email import register_email_routes
        if register_email_routes(app):
            logger.info("Email system routes registered successfully")
    except Exception as e:
        logger.error(f"Failed to register email routes: {str(e)}")
    
    # Register Swarm Telegram Bridge routes
    try:
        from routes_swarm_telegram import register_swarm_telegram_routes, initialize_swarm_telegram_integration
        if register_swarm_telegram_routes(app):
            logger.info("🤖🧠 Swarm Telegram routes registered successfully")
            # Initialize the integration
            if initialize_swarm_telegram_integration():
                logger.info("🚀 Swarm Telegram integration initialized successfully")
            else:
                logger.warning("⚠️ Swarm Telegram integration initialization failed")
        else:
            logger.warning("⚠️ Swarm Telegram routes registration failed")
    except Exception as e:
        logger.error(f"Failed to register Swarm Telegram routes: {str(e)}")
    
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
            from services.timezone_service import get_current_local_time
            timestamp = get_current_local_time().isoformat()
            f.write(f"\n\n{'='*50}\n")
            f.write(f"EMERGENCY WEBHOOK RECEIVED - Path: {path}\n")
            f.write(f"Time: {timestamp}\n")
            f.write(f"Method: {method}\n")
            
            # Log request data with extensive details
            try:
                # Log headers
                f.write(f"Request Headers:\n")
                for header, value in request.headers.items():
                    f.write(f"  {header}: {value}\n")
                
                # Get and log raw data
                raw_data = request.get_data(as_text=True)
                f.write(f"\nRaw data (first 2000 chars):\n{raw_data[:2000]}\n")
                
                # Log data in all possible formats
                f.write(f"\nData by format:\n")
                
                # Try parsing form data
                if request.form:
                    f.write(f"Form data: {request.form.to_dict()}\n")
                else:
                    f.write(f"No form data available\n")
                
                # Try parsing JSON data
                if request.is_json:
                    f.write(f"JSON data: {request.json}\n")
                else:
                    f.write(f"No JSON data available\n")
                    
                # Try parsing URL params
                if request.args:
                    f.write(f"URL parameters: {request.args.to_dict()}\n")
                else:
                    f.write(f"No URL parameters available\n")
                
                # Try extracting common parameters directly
                f.write(f"\nCommon parameter extraction attempts:\n")
                common_params = ['sender', 'from', 'phone', 'message', 'msg', 'text', 'content', 'receiver', 'to']
                for param in common_params:
                    # Check form data
                    if request.form and param in request.form:
                        f.write(f"  Found in form: {param}={request.form.get(param)}\n")
                    
                    # Check URL parameters
                    if request.args and param in request.args:
                        f.write(f"  Found in URL: {param}={request.args.get(param)}\n")
                    
                    # Check JSON data
                    if request.is_json and param in request.json:
                        f.write(f"  Found in JSON: {param}={request.json.get(param)}\n")
                
                # Try to extract phone numbers from raw data
                import re
                phone_patterns = re.findall(r'(\+?972|0)([234578]\d{7}|\d{8,10})', raw_data)
                if phone_patterns:
                    f.write(f"\nExtracted possible phone numbers:\n")
                    for pattern in phone_patterns:
                        f.write(f"  {''.join(pattern)}\n")
                    
            except Exception as e:
                f.write(f"Error logging request data: {str(e)}\n")
                import traceback
                f.write(traceback.format_exc() + "\n")
                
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
            from services.timezone_service import get_current_local_time
            print(f"** SMS WEBHOOK RECEIVED at /sms - {get_current_local_time()}")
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
            
            # Try to parse data in various formats with enhanced support
            parsed_data = {}
            
            # First check if it's JSON in request
            if request.is_json:
                parsed_data = request.json
            # Then check if it's form data
            elif request.form:
                parsed_data = request.form.to_dict()
            # For all other cases, try various formats
            else:
                # Store the original data for reference
                original_data = raw_data
                
                # Try to parse as JSON first
                try:
                    parsed_data = json.loads(raw_data)
                    logger.info("Successfully parsed data as JSON")
                except Exception as json_err:
                    logger.info(f"Not JSON data: {str(json_err)}")
                    
                    # Try as query string (param1=value1&param2=value2)
                    if '=' in raw_data and ('&' in raw_data or len(raw_data.split('=')) == 2):
                        try:
                            params = {}
                            # Handle both multiple parameters and single parameter
                            if '&' in raw_data:
                                param_pairs = raw_data.split('&')
                            else:
                                param_pairs = [raw_data]
                                
                            for param in param_pairs:
                                if '=' in param:
                                    key, value = param.split('=', 1)
                                    # URL decode the values
                                    try:
                                        from urllib.parse import unquote
                                        value = unquote(value)
                                    except:
                                        pass
                                    params[key] = value
                            parsed_data = params
                            logger.info("Successfully parsed data as query string")
                        except Exception as qs_err:
                            logger.error(f"Error parsing query string: {str(qs_err)}")
                    
                    # Try special SMS4FREE format (might be in a specific format)
                    if not parsed_data:
                        try:
                            # Some providers send data in custom formats like:
                            # <phone>0544995151</phone><message>Hello</message>
                            import re
                            
                            # Check for XML-like format
                            phone_match = re.search(r'<phone>(.*?)</phone>', raw_data)
                            message_match = re.search(r'<message>(.*?)</message>', raw_data)
                            
                            if phone_match and message_match:
                                parsed_data = {
                                    'sender': phone_match.group(1),
                                    'msg': message_match.group(1)
                                }
                                logger.info("Successfully parsed data as XML-like format")
                        except Exception as xml_err:
                            logger.error(f"Error parsing XML-like format: {str(xml_err)}")
                
                # Special case: try to extract JSON embedded in other formats
                if not parsed_data and '{' in raw_data and '}' in raw_data:
                    try:
                        # Extract JSON-like substring
                        json_start = raw_data.find('{')
                        json_end = raw_data.rfind('}') + 1
                        json_str = raw_data[json_start:json_end]
                        
                        embedded_data = json.loads(json_str)
                        if embedded_data and isinstance(embedded_data, dict):
                            parsed_data = embedded_data
                            logger.info("Successfully extracted embedded JSON")
                    except Exception as embed_err:
                        logger.error(f"Error extracting embedded JSON: {str(embed_err)}")
                
                # If all parsing attempts failed, try direct key extraction
                if not parsed_data:
                    # Last resort: check if we can find key patterns in the raw data
                    lower_data = raw_data.lower()
                    
                    for phone_key in ['phone', 'sender', 'from', 'mobile']:
                        if phone_key in lower_data:
                            try:
                                # Try to extract a phone number pattern
                                phone_pattern = re.search(r'(\+?972|0)([234578]\d{7}|\d{8,10})', raw_data)
                                if phone_pattern:
                                    parsed_data['sender'] = phone_pattern.group(0)
                            except:
                                pass
                            
                    # If we found a phone but no message, use everything else as the message
                    if 'sender' in parsed_data and not 'msg' in parsed_data:
                        parsed_data['msg'] = "Unknown message content from webhook"
            
            logger.info(f"EMERGENCY WEBHOOK PARSED DATA: {parsed_data}")
            
            # Extract message parameters with broader support for different parameter names
            sender = (parsed_data.get('sender', '') or 
                     parsed_data.get('from', '') or 
                     parsed_data.get('יוצר', '') or 
                     parsed_data.get('phone', '') or 
                     parsed_data.get('mobile', '') or 
                     parsed_data.get('mobilephone', '') or
                     parsed_data.get('מספר', ''))
            
            message = (parsed_data.get('msg', '') or 
                      parsed_data.get('message', '') or 
                      parsed_data.get('text', '') or 
                      parsed_data.get('content', '') or 
                      parsed_data.get('sms', '') or 
                      parsed_data.get('body', '') or
                      parsed_data.get('תוכן', '') or
                      parsed_data.get('הודעה', ''))
            
            receiver = (parsed_data.get('receiver', '') or 
                       parsed_data.get('to', '') or 
                       parsed_data.get('target', '') or 
                       parsed_data.get('destination', '') or
                       parsed_data.get('יעד', '') or
                       parsed_data.get('מקבל', ''))
            
            if sender and message:
                # Process the message with our service
                from services.integration_service import receive_external_message
                result = receive_external_message(
                    phone_number=sender,
                    message_content=message,
                    source="emergency_webhook_direct",
                    metadata={
                        'webhook_timestamp': get_current_local_time().isoformat(),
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
        base_url = os.environ.get("APP_BASE_URL", "https://3a34dfb4-303b-416e-974e-c7b867296333-00-328f3yh68mqi4.spock.replit.dev")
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
    
    # Telegram Bot startup disabled to prevent conflicts
    # Multiple bot instances were causing polling conflicts
    logger.info("📱 Telegram Bot startup disabled to prevent conflicts")
    # # Start Enhanced Telegram Bot with better management
    # try:
    #     from telegram_bot_manager import start_enhanced_telegram_bot
    #     
    #     if start_enhanced_telegram_bot():
    #         logger.info("🚀 Enhanced Telegram Bot started successfully")
    #     else:
    #         logger.warning("⚠️ Failed to start enhanced Telegram bot - check token")
    # except Exception as e:
    #     logger.error(f"❌ Enhanced Telegram bot initialization error: {str(e)}")
    #     # Fallback to original bot thread
    #     try:
    #         from telegram_bot_thread import start_telegram_bot_thread
    #         if start_telegram_bot_thread():
    #             logger.info("🔄 Fallback: Started original Telegram bot")
    #     except Exception as fallback_e:
    #         logger.error(f"❌ Fallback bot also failed: {str(fallback_e)}")
    
    # Start the webhook server and message processor in separate processes for better reliability
    try:
        import subprocess
        import os
        
        # Kill any existing webhook servers and message processors to avoid conflicts
        try:
            subprocess.run(["pkill", "-f", "standalone_webhook.py"], check=False)
            subprocess.run(["pkill", "-f", "process_incoming_messages.py"], check=False)
        except Exception as e:
            logger.error(f"Failed to kill existing processes: {str(e)}")
        
        # Start the standalone webhook server
        webhook_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "start_standalone_webhook.sh")
        if os.path.exists(webhook_script):
            logger.info(f"Starting standalone webhook server using {webhook_script}")
            subprocess.Popen([webhook_script], shell=True)
            logger.info("Webhook server startup initiated")
        else:
            logger.error(f"Webhook script not found at: {webhook_script}")
        
        # Wait a moment before starting the message processor
        time.sleep(3)
        
        # Start the message processor
        processor_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "start_message_processor.sh")
        if os.path.exists(processor_script):
            logger.info(f"Starting message processor using {processor_script}")
            subprocess.Popen([processor_script], shell=True)
            logger.info("Message processor startup initiated")
        else:
            logger.error(f"Message processor script not found at: {processor_script}")
    except Exception as e:
        logger.error(f"Failed to start webhook components: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())

    # Register autonomous content generation routes
    try:
        from routes_autonomous_content import register_autonomous_content_routes
        register_autonomous_content_routes(app)
        logger.info("Autonomous content routes registered successfully")
    except Exception as e:
        logger.error(f"Could not register autonomous content routes: {str(e)}")

    # Register swarm control routes (AI Swarm Management)
    try:
        from routes_swarm_control import register_swarm_control_routes
        register_swarm_control_routes(app)
        logger.info("🤖 Swarm control routes registered successfully")
    except Exception as e:
        logger.error(f"Could not register swarm control routes: {str(e)}")
    
    # Register analytics dashboard routes
    try:
        from routes_analytics_dashboard import register_analytics_routes
        register_analytics_routes(app)
        logger.info("📊 Advanced analytics dashboard routes registered successfully")
    except Exception as e:
        logger.error(f"Could not register analytics dashboard routes: {str(e)}")

    # התחלת מערכת טיפול עצמאי בהודעות ברקע
    try:
        import subprocess
        import os
        
        # בדיקה אם מערכת הרקע כבר פועלת
        pid_file = "logs/background_handler.pid"
        if os.path.exists(pid_file):
            with open(pid_file, 'r') as f:
                try:
                    pid = int(f.read().strip())
                    # בדיקה אם התהליך עדיין פועל
                    os.kill(pid, 0)
                    logger.info(f"✅ Background message handler already running (PID: {pid})")
                except (ProcessLookupError, ValueError):
                    # התהליך לא פועל, נמחק את קובץ ה-PID
                    os.remove(pid_file)
                    logger.info("🧹 Cleaned up stale PID file")
        
        # התחלת מערכת הרקע אם היא לא פועלת
        if not os.path.exists(pid_file):
            logger.info("🚀 Starting background message handler...")
            result = subprocess.run(["./start_background_service.sh"], 
                                  capture_output=True, text=True)
            if result.returncode == 0:
                logger.info("✅ Background message handler started successfully")
            else:
                logger.warning(f"⚠️ Failed to start background handler: {result.stderr}")
    
    except Exception as e:
        logger.warning(f"⚠️ Could not start background message handler: {e}")
        logger.info("ℹ️ Messages will still be processed when app is running")

    logger.info("✨ Flask application fully initialized and ready to serve requests")
    logger.info("📱 System can now receive and respond to messages even when not running in browser")
    
# Create app instance at the module level
app = create_app() if 'create_app' in locals() else app

