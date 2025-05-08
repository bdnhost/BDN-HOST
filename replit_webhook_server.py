#!/usr/bin/env python
"""
Replit-optimized webhook server for SMS4FREE

This standalone webhook handler is designed specifically for the Replit environment
to receive webhook calls from SMS4FREE and other providers. It provides a separate
HTTP server that handles incoming webhooks without authentication requirements.

This version is specifically optimized to run as a standalone server in the Replit
environment and stay active.
"""

import os
import sys
import json
import logging
import requests
import traceback
from datetime import datetime
from flask import Flask, request, jsonify

# Configure logging
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/replit_webhook_server.log')
    ]
)
logger = logging.getLogger("replit_webhook")

# Create a dedicated webhook app
app = Flask("replit_webhook_server")

# Configuration
WEBHOOK_PORT = int(os.environ.get('WEBHOOK_PORT', 5555))
MAIN_APP_URL = os.environ.get('MAIN_APP_URL', 'http://localhost:5000')

@app.route('/', methods=['GET', 'POST', 'OPTIONS'])
@app.route('/status', methods=['GET'])
@app.route('/sms', methods=['GET', 'POST', 'OPTIONS'])
@app.route('/sms4free', methods=['GET', 'POST', 'OPTIONS'])
@app.route('/webhook/sms4free', methods=['GET', 'POST', 'OPTIONS'])
def webhook_handler():
    """
    Dedicated webhook handler optimized for Replit environment.
    This handler processes incoming webhooks from SMS providers.
    """
    client_ip = request.remote_addr
    path = request.path
    
    logger.info(f"WEBHOOK REQUEST - Method: {request.method}, Path: {path}, IP: {client_ip}")
    
    # Log headers for debugging
    logger.debug(f"Headers: {dict(request.headers)}")
    
    # Handle OPTIONS requests for CORS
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
    
    # Handle status check requests
    if request.method == 'GET' or path == '/status':
        # Try to check if main app is accessible
        main_app_status = "unknown"
        try:
            response = requests.get(f"{MAIN_APP_URL}/", timeout=2)
            main_app_status = "up" if response.status_code == 200 else "down"
        except:
            main_app_status = "down"
            
        return jsonify({
            'service': 'SMS4FREE Webhook Server',
            'status': 'up',
            'timestamp': datetime.utcnow().isoformat(),
            'main_app_status': main_app_status,
            'endpoints': ['/', '/status', '/sms', '/sms4free', '/webhook/sms4free']
        })
    
    # Process incoming webhook (POST)
    try:
        # Always log the raw data first
        raw_data = request.get_data(as_text=True)
        logger.info(f"RAW DATA: {raw_data[:1000]}")
        
        # Parse the incoming data
        parsed_data = {}
        
        # Check if it's form data
        if request.form:
            parsed_data = request.form.to_dict()
            logger.info(f"Parsed as form data: {parsed_data}")
        
        # Check if it's JSON
        elif request.is_json:
            try:
                parsed_data = request.json
                logger.info(f"Parsed as JSON: {parsed_data}")
            except Exception as e:
                logger.error(f"Error parsing JSON: {str(e)}")
        
        # Try parsing as query string
        elif '=' in raw_data:
            try:
                from urllib.parse import parse_qs, unquote
                
                # Check if it's URL-encoded
                pairs = raw_data.split('&')
                for pair in pairs:
                    if '=' in pair:
                        key, value = pair.split('=', 1)
                        parsed_data[key] = unquote(value)
                
                logger.info(f"Parsed as query string: {parsed_data}")
            except Exception as e:
                logger.error(f"Error parsing query string: {str(e)}")
        
        # Extract message parameters
        sender = (parsed_data.get('sender', '') or 
                 parsed_data.get('from', '') or 
                 parsed_data.get('phone', ''))
        
        message = (parsed_data.get('msg', '') or 
                  parsed_data.get('message', '') or 
                  parsed_data.get('text', '') or 
                  parsed_data.get('content', ''))
        
        receiver = (parsed_data.get('receiver', '') or 
                   parsed_data.get('to', '') or 
                   parsed_data.get('recipient', ''))
        
        # Log extracted data
        logger.info(f"EXTRACTED - Sender: {sender}, Message: {message[:50]}..., Receiver: {receiver}")
        
        # Process the SMS if we have the basic info
        if sender and message:
            try:
                # Import from the main app context
                logger.info("Importing app context for message processing")
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                
                from app import app as main_app
                from services.integration_service import receive_external_message
                
                # Use the main app's context to process the message
                with main_app.app_context():
                    # Process the message
                    result = receive_external_message(
                        phone_number=sender,
                        message_content=message,
                        source="replit_webhook_server",
                        metadata={
                            "webhook_time": datetime.now().isoformat(),
                            "receiver": receiver,
                            "path": request.path,
                            "raw_data": str(parsed_data)
                        }
                    )
                logger.info(f"MESSAGE PROCESSED: {result}")
                
                # Try to send notification through main app
                try:
                    from services.notification_service import notify_system_event
                    notify_system_event(f"התקבלה הודעה חדשה מ{sender}")
                except Exception as notify_error:
                    logger.warning(f"Failed to send notification: {str(notify_error)}")
                
                # Return success response
                return jsonify({
                    'status': 'success',
                    'message': 'Webhook processed successfully',
                    'timestamp': datetime.utcnow().isoformat(),
                    'result': result
                })
                
            except Exception as process_error:
                logger.error(f"PROCESSING ERROR: {str(process_error)}")
                logger.error(traceback.format_exc())
                
                # Try local storage as fallback
                try:
                    # Store message in local file system as fallback
                    storage_dir = 'logs/pending_messages'
                    os.makedirs(storage_dir, exist_ok=True)
                    
                    message_data = {
                        'sender': sender,
                        'message': message,
                        'receiver': receiver,
                        'timestamp': datetime.utcnow().isoformat(),
                        'path': request.path,
                        'parsed_data': parsed_data
                    }
                    
                    filename = f"{int(datetime.now().timestamp())}_{sender}.json"
                    with open(os.path.join(storage_dir, filename), 'w') as f:
                        json.dump(message_data, f)
                    
                    logger.info(f"Stored message as fallback: {filename}")
                except Exception as storage_error:
                    logger.error(f"Failed to store message locally: {str(storage_error)}")
                
                # Return partial success to prevent retries
                return jsonify({
                    'status': 'partial_success',
                    'message': 'Webhook received but processing failed, message stored for later processing',
                    'timestamp': datetime.utcnow().isoformat(),
                    'error': str(process_error)
                }), 202  # Accepted but processing incomplete
        
        # If missing required parameters
        logger.warning(f"Missing required parameters: sender={sender}, message={message}")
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
        logger.error(f"WEBHOOK ERROR: {str(e)}")
        logger.error(traceback.format_exc())
        
        # Return error response
        return jsonify({
            'status': 'error',
            'message': f'Error in webhook: {str(e)}',
            'timestamp': datetime.utcnow().isoformat()
        }), 500

def start_server():
    """Start the webhook server"""
    logger.info(f"Starting Replit Webhook Server on port {WEBHOOK_PORT}")
    logger.info(f"Main app URL: {MAIN_APP_URL}")
    
    # Write PID file for monitoring
    with open('logs/replit_webhook.pid', 'w') as f:
        f.write(str(os.getpid()))
    
    # Start the server
    app.run(host='0.0.0.0', port=WEBHOOK_PORT, debug=False, threaded=True)

if __name__ == "__main__":
    start_server()