"""
WSGI Application Entry Point

This file creates a combined WSGI application that routes webhook endpoints
to a webhook-only application that doesn't require authentication, and
routes everything else to the main application.
"""
import os
import sys
import logging
from flask import Flask, jsonify, request
from datetime import datetime
from werkzeug.middleware.dispatcher import DispatcherMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/wsgi.log')
    ]
)
logger = logging.getLogger(__name__)

# Make sure logs directory exists
os.makedirs('logs', exist_ok=True)

# Create a dedicated webhook app
webhook_app = Flask("webhook_app")

@webhook_app.route('/', methods=['GET', 'POST', 'OPTIONS'])
@webhook_app.route('/webhook', methods=['GET', 'POST', 'OPTIONS'])
@webhook_app.route('/sms4free', methods=['GET', 'POST', 'OPTIONS'])
@webhook_app.route('/sms', methods=['GET', 'POST', 'OPTIONS'])
def webhook_handler():
    """
    Dedicated webhook handler without any authentication requirements.
    Specifically optimized for SMS4FREE to avoid login redirects.
    """
    logger.info(f"WEBHOOK RECEIVED - Method: {request.method}, Path: {request.path}, Time: {datetime.now()}")
    logger.info(f"Headers: {dict(request.headers)}")
    
    # Handle OPTIONS requests for CORS preflight
    if request.method == 'OPTIONS':
        response = jsonify({
            'status': 'success',
            'message': 'CORS preflight request received',
            'timestamp': datetime.utcnow().isoformat()
        })
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
        return response
    
    # Handle GET requests for verification
    if request.method == 'GET':
        return jsonify({
            'status': 'success',
            'message': 'SMS webhook endpoint is accessible',
            'timestamp': datetime.utcnow().isoformat()
        })
    
    # Handle POST requests for incoming messages
    try:
        # Always log the raw data first
        raw_data = request.get_data(as_text=True)
        logger.info(f"WEBHOOK RAW DATA: {raw_data[:1000]}")
        
        # Try to parse as form data
        form_data = {}
        if request.form:
            form_data = request.form.to_dict()
            logger.info(f"WEBHOOK FORM DATA: {form_data}")
        
        # Try to parse as JSON data
        json_data = {}
        if request.is_json:
            try:
                json_data = request.json
                logger.info(f"WEBHOOK JSON DATA: {json_data}")
            except Exception as e:
                logger.error(f"Error parsing JSON: {str(e)}")
        
        # Extract SMS parameters
        sender = None
        message = None
        receiver = None
        
        # Try to get from form data first
        if form_data:
            sender = form_data.get('sender')
            message = form_data.get('msg') or form_data.get('message') or form_data.get('text')
            receiver = form_data.get('receiver') or form_data.get('to')
        
        # If not found, try JSON data
        if not sender and json_data:
            sender = json_data.get('sender')
            message = json_data.get('msg') or json_data.get('message') or json_data.get('text')
            receiver = json_data.get('receiver') or json_data.get('to')
        
        # If still not found, try parsing from raw data
        if not sender or not message:
            import re
            # Try to extract from URL-encoded format
            sender_match = re.search(r'sender=([^&]+)', raw_data)
            msg_match = re.search(r'msg=([^&]+)', raw_data)
            receiver_match = re.search(r'receiver=([^&]+)', raw_data)
            
            if sender_match:
                sender = sender_match.group(1)
            if msg_match:
                message = msg_match.group(1)
            if receiver_match:
                receiver = receiver_match.group(1)
                
            # URL decode if needed
            if sender or message or receiver:
                from urllib.parse import unquote
                sender = unquote(sender) if sender else None
                message = unquote(message) if message else None
                receiver = unquote(receiver) if receiver else None
        
        # Log extracted data
        logger.info(f"WEBHOOK EXTRACTED - Sender: {sender}, Message: {message}, Receiver: {receiver}")
        
        # Process the SMS if we have the basic info
        if sender and message:
            # Import the app and services we need
            from app import app
            from services.integration_service import receive_external_message
            
            # Use the main app's context to access the database
            with app.app_context():
                # The phone_number parameter should be the external sender's phone number
                # This is the number that sent the message to us
                result = receive_external_message(
                    phone_number=sender,  # external sender's phone number (e.g. 0544995151)
                    message_content=message,
                    source="webhook_handler",
                    metadata={
                        "webhook_time": datetime.now().isoformat(),
                        "receiver": receiver,  # our system number (e.g. 0532062346)
                        "path": request.path,
                        "raw_data_length": len(raw_data)
                    }
                )
                logger.info(f"WEBHOOK PROCESSING RESULT: {result}")
                
                # Return success response
                return jsonify({
                    'status': 'success',
                    'message': 'Webhook processed successfully',
                    'timestamp': datetime.utcnow().isoformat(),
                    'result': result
                })
        
        # If missing required parameters
        return jsonify({
            'status': 'error',
            'message': 'Missing required parameters (sender, message)',
            'timestamp': datetime.utcnow().isoformat(),
            'received_data': {
                'sender': sender,
                'message': message,
                'receiver': receiver,
                'raw_data_length': len(raw_data) if raw_data else 0
            }
        }), 400
            
    except Exception as e:
        logger.error(f"WEBHOOK ERROR: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        
        # Return error response
        return jsonify({
            'status': 'error',
            'message': f'Error in webhook: {str(e)}',
            'timestamp': datetime.utcnow().isoformat()
        }), 500

# Import the main app
from app import app as main_app

# Configure WSGI application
# For webhook paths, use the webhook app
# For all other paths, use the main app
dispatcher_app = DispatcherMiddleware(main_app, {
    '/webhook_only': webhook_app,
    '/api/sms4free': webhook_app,
    '/api/webhook': webhook_app,
    '/api/sms': webhook_app,
    '/api/incoming': webhook_app,
    '/sms4free': webhook_app,
    '/sms': webhook_app,
    '/webhooks': webhook_app,
    '/webhook': webhook_app
})

# Special ROOT handler
class RootDispatcher:
    def __init__(self, main_app, webhook_app):
        self.main_app = main_app
        self.webhook_app = webhook_app
        
    def __call__(self, environ, start_response):
        path_info = environ.get('PATH_INFO', '')
        request_method = environ.get('REQUEST_METHOD', 'GET')
        
        # For the root path, handle POST and OPTIONS with the webhook app
        # But handle GET with the main app
        if path_info == '/' or not path_info:
            if request_method in ('POST', 'OPTIONS'):
                logger.info(f"ROOT PATH: Routing to webhook app - Method: {request_method}")
                return self.webhook_app(environ, start_response)
            else:
                logger.info(f"ROOT PATH: Routing to main app - Method: {request_method}")
                return self.main_app(environ, start_response)
        
        # For all other paths, use the dispatcher middleware
        return dispatcher_app(environ, start_response)

# Create application that serves as the WSGI entry point
application = RootDispatcher(main_app, webhook_app)

# For debugging
if __name__ == "__main__":
    # This is not normally called, but for testing
    from werkzeug.serving import run_simple
    run_simple('0.0.0.0', 5000, application, use_debugger=True, use_reloader=True)