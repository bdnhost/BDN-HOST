#!/usr/bin/env python3
"""
SMS4FREE Webhook Forwarder

This script creates a dedicated, lightweight webhook server that receives
incoming SMS webhooks from SMS4FREE and forwards them to the main application.

This runs as a separate process from the main application and continues to receive
webhooks even if the main application is restarted or temporarily unavailable.
"""

import os
import time
import json
import logging
import threading
import traceback
from datetime import datetime
from flask import Flask, request, jsonify
import requests

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/webhook_forwarder.log')
    ]
)
logger = logging.getLogger('webhook_forwarder')

# Make sure logs directory exists
os.makedirs('logs', exist_ok=True)
os.makedirs('logs/pending_webhooks', exist_ok=True)

# Create Flask app
app = Flask(__name__)

# Configuration
MAIN_APP_URL = os.environ.get('MAIN_APP_URL', 'http://localhost:5000')
WEBHOOK_PORT = int(os.environ.get('WEBHOOK_PORT', 5555))
RETRY_INTERVAL = 60  # seconds

def save_webhook_request(data, path, headers):
    """Save webhook request to disk for later processing"""
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    filename = f"{timestamp}_{hash(str(data))}.json"
    filepath = os.path.join('logs/pending_webhooks', filename)
    
    with open(filepath, 'w') as f:
        json.dump({
            'timestamp': timestamp,
            'path': path,
            'data': data,
            'headers': dict(headers),
            'retries': 0
        }, f)
    
    logger.info(f"Saved webhook request to {filepath}")
    return filename

def forward_to_main_app(data, path):
    """Forward webhook data to main application"""
    main_path = path if path.startswith('/') else f"/{path}"
    endpoint = f"{MAIN_APP_URL}{main_path}"
    
    try:
        logger.info(f"Forwarding webhook to {endpoint}")
        response = requests.post(
            endpoint,
            data=data,
            timeout=5  # Short timeout to prevent hanging
        )
        
        if response.status_code == 200:
            logger.info(f"Successfully forwarded webhook to main app - Response: {response.text[:100]}")
            return True, response.text
        else:
            logger.warning(f"Failed to forward webhook - Status code: {response.status_code}, Response: {response.text[:100]}")
            return False, f"Status code: {response.status_code}"
            
    except Exception as e:
        logger.error(f"Error forwarding webhook: {str(e)}")
        return False, str(e)

def process_pending_webhooks():
    """Process any pending webhook requests"""
    while True:
        try:
            pending_dir = 'logs/pending_webhooks'
            files = [f for f in os.listdir(pending_dir) if f.endswith('.json')]
            
            if files:
                logger.info(f"Found {len(files)} pending webhook requests")
                
                for filename in files[:10]:  # Process up to 10 at a time
                    filepath = os.path.join(pending_dir, filename)
                    
                    try:
                        with open(filepath, 'r') as f:
                            webhook_data = json.load(f)
                        
                        # Skip if too many retries
                        retries = webhook_data.get('retries', 0)
                        if retries > 5:
                            logger.warning(f"Too many retries for {filename}, removing")
                            os.remove(filepath)
                            continue
                        
                        # Try to forward to main app
                        success, message = forward_to_main_app(
                            webhook_data['data'],
                            webhook_data['path']
                        )
                        
                        if success:
                            # If successful, remove the file
                            os.remove(filepath)
                            logger.info(f"Successfully processed pending webhook {filename}")
                        else:
                            # If failed, increment retry count and save
                            webhook_data['retries'] = retries + 1
                            webhook_data['last_error'] = message
                            webhook_data['last_retry'] = datetime.now().isoformat()
                            
                            with open(filepath, 'w') as f:
                                json.dump(webhook_data, f)
                            
                            logger.warning(f"Failed to process {filename}, will retry later (attempt {retries+1})")
                    
                    except Exception as e:
                        logger.error(f"Error processing {filename}: {str(e)}")
                        # Move to a .failed file to prevent endless retries
                        try:
                            os.rename(filepath, f"{filepath}.failed")
                        except:
                            pass
        
        except Exception as e:
            logger.error(f"Error in pending webhook processor: {str(e)}")
        
        # Sleep before next attempt
        time.sleep(RETRY_INTERVAL)

@app.route('/')
@app.route('/status')
def status():
    """Health check endpoint"""
    # Count pending files
    pending_count = len([f for f in os.listdir('logs/pending_webhooks') if f.endswith('.json')])
    
    # Check if main app is reachable
    main_app_status = "unknown"
    try:
        response = requests.get(f"{MAIN_APP_URL}/health", timeout=2)
        main_app_status = "up" if response.status_code == 200 else "down"
    except:
        main_app_status = "down"
    
    return jsonify({
        'service': 'SMS4FREE Webhook Forwarder',
        'status': 'up',
        'timestamp': datetime.now().isoformat(),
        'main_app_status': main_app_status,
        'pending_webhooks': pending_count,
        'endpoints': ['/', '/status', '/sms', '/sms4free', '/webhook/sms4free']
    })

@app.route('/sms', methods=['GET', 'POST'])
@app.route('/sms4free', methods=['GET', 'POST'])
@app.route('/webhook/sms', methods=['GET', 'POST'])
@app.route('/webhook/sms4free', methods=['GET', 'POST'])
def webhook_handler():
    """Handle incoming webhook requests"""
    try:
        path = request.path
        method = request.method
        timestamp = datetime.now().isoformat()
        
        logger.info(f"Received webhook - Path: {path}, Method: {method}")
        
        # For GET requests (verification), just return success
        if method == 'GET':
            return jsonify({
                'status': 'success',
                'message': 'SMS webhook endpoint is accessible',
                'timestamp': timestamp,
                'service': 'SMS4FREE Webhook Forwarder'
            })
        
        # For POST requests, try to process
        # Log request details
        logger.info(f"Headers: {dict(request.headers)}")
        
        # Get data in form format
        form_data = request.form.to_dict() if request.form else {}
        
        # Try JSON if no form data
        json_data = {}
        if not form_data and request.is_json:
            json_data = request.json or {}
        
        # Get raw data as fallback
        raw_data = request.get_data(as_text=True)
        logger.info(f"Raw data: {raw_data[:500]}")
        
        # Combine data from all sources, prioritizing form data
        if form_data:
            data = form_data
            logger.info(f"Form data: {data}")
        elif json_data:
            data = json_data
            logger.info(f"JSON data: {data}")
        else:
            # Try to parse raw data if it contains key=value pairs
            data = {}
            if '=' in raw_data:
                pairs = raw_data.split('&')
                for pair in pairs:
                    if '=' in pair:
                        key, value = pair.split('=', 1)
                        data[key] = value
                logger.info(f"Parsed from raw data: {data}")
        
        # Extract SMS parameters
        sender = data.get('sender', '') or data.get('from', '')
        message = data.get('msg', '') or data.get('message', '') or data.get('text', '')
        receiver = data.get('receiver', '') or data.get('to', '')
        
        logger.info(f"Extracted params - Sender: {sender}, Message: {message[:50]}..., Receiver: {receiver}")
        
        # Try to forward to main app first
        success, message = forward_to_main_app(data, path)
        
        if success:
            return jsonify({
                'status': 'success',
                'message': 'Webhook processed successfully',
                'timestamp': timestamp
            })
        else:
            # If forwarding failed, save for later processing
            filename = save_webhook_request(data, path, request.headers)
            
            return jsonify({
                'status': 'success',
                'message': 'Webhook received and queued for processing',
                'timestamp': timestamp,
                'webhook_id': filename
            })
        
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        logger.error(traceback.format_exc())
        
        # Always return success to prevent retries
        return jsonify({
            'status': 'success',
            'message': 'Webhook received but encountered processing error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        })

if __name__ == '__main__':
    # Start the background thread to process pending webhooks
    processor_thread = threading.Thread(
        target=process_pending_webhooks,
        daemon=True
    )
    processor_thread.start()
    
    logger.info(f"Starting SMS4FREE Webhook Forwarder on port {WEBHOOK_PORT}")
    app.run(host='0.0.0.0', port=WEBHOOK_PORT, debug=True, threaded=True)