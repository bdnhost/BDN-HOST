"""
Standalone webhook handler specifically for SMS4FREE.

This file creates a separate Flask application just for handling webhooks,
without any of the normal authentication or middleware. This is useful for
services that need to call a webhook without going through auth.
"""
import os
import logging
import sys
from datetime import datetime
from flask import Flask, request, jsonify

# Configure logging
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s',
                    handlers=[
                        logging.StreamHandler(sys.stdout),
                        logging.FileHandler('logs/webhook_only.log')
                    ])
logger = logging.getLogger(__name__)

# Create a dedicated webhook app
webhook_app = Flask("webhook_only")

# Make sure logs directory exists
os.makedirs('logs', exist_ok=True)

@webhook_app.route('/', methods=['GET', 'POST', 'OPTIONS'])
@webhook_app.route('/webhook', methods=['GET', 'POST', 'OPTIONS'])
@webhook_app.route('/sms4free', methods=['GET', 'POST', 'OPTIONS'])
@webhook_app.route('/sms', methods=['GET', 'POST', 'OPTIONS'])
def webhook_handler():
    """
    Dedicated webhook handler without any authentication requirements.
    Specifically optimized for SMS4FREE to avoid login redirects.
    """
    logger.info(f"WEBHOOK ONLY RECEIVED - Method: {request.method}, Path: {request.path}, Time: {datetime.now()}")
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
        logger.info(f"WEBHOOK ONLY RAW DATA: {raw_data[:1000]}")
        
        # Try to parse as form data
        form_data = {}
        if request.form:
            form_data = request.form.to_dict()
            logger.info(f"WEBHOOK ONLY FORM DATA: {form_data}")
        
        # Try to parse as JSON data
        json_data = {}
        if request.is_json:
            try:
                json_data = request.json
                logger.info(f"WEBHOOK ONLY JSON DATA: {json_data}")
            except Exception as e:
                logger.error(f"Error parsing JSON: {str(e)}")
        
        # Extract SMS parameters - first try form data, then JSON, then raw data
        sender = None
        message = None
        receiver = None
        
        # Try to get from form data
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
        logger.info(f"WEBHOOK ONLY EXTRACTED - Sender: {sender}, Message: {message}, Receiver: {receiver}")
        
        # Process the SMS if we have the basic info
        if sender and message:
            # Connect to the main application and process the SMS
            try:
                # Import from the main app context
                # We need to access the Flask application that has the database configured
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                from app import app
                from services.integration_service import receive_external_message
                
                # Use the main app's context to access the database
                with app.app_context():
                    # The phone_number parameter here should be the external sender's phone number (NOT our system number)
                    # This is the number that sent the message to us (the customer/lead phone number)
                    result = receive_external_message(
                        phone_number=sender,  # the external sender's phone number (e.g. 0544995151)
                        message_content=message,
                        source="webhook_only_handler",
                        metadata={
                            "webhook_time": datetime.now().isoformat(),
                            "receiver": receiver,  # our system number (e.g. 0532062346)
                            "path": request.path,
                            "raw_data_length": len(raw_data)
                        }
                    )
                logger.info(f"WEBHOOK ONLY PROCESSING RESULT: {result}")
                
                # Return success response
                return jsonify({
                    'status': 'success',
                    'message': 'Webhook processed successfully',
                    'timestamp': datetime.utcnow().isoformat(),
                    'result': result
                })
            except Exception as process_error:
                logger.error(f"WEBHOOK ONLY PROCESSING ERROR: {str(process_error)}")
                import traceback
                logger.error(traceback.format_exc())
                
                # Return error response
                return jsonify({
                    'status': 'error',
                    'message': f'Error processing webhook: {str(process_error)}',
                    'timestamp': datetime.utcnow().isoformat()
                }), 500
        
        # If missing required parameters
        return jsonify({
            'status': 'error',
            'message': 'Missing required parameters (sender, message)',
            'timestamp': datetime.utcnow().isoformat(),
            'received_data': {
                'sender': sender,
                'message': message,
                'receiver': receiver,
                'raw_data_length': len(raw_data)
            }
        }), 400
            
    except Exception as e:
        logger.error(f"WEBHOOK ONLY ERROR: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        
        # Return error response
        return jsonify({
            'status': 'error',
            'message': f'Error in webhook: {str(e)}',
            'timestamp': datetime.utcnow().isoformat()
        }), 500

if __name__ == "__main__":
    # This file is not meant to be run directly, it should be imported
    # But if run directly, we'll start a development server
    webhook_app.run(host="0.0.0.0", port=8080, debug=True)