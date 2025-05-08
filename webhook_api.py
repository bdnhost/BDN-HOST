#!/usr/bin/env python
"""
Standalone API for webhook handling

This script provides a simple API server for handling incoming webhooks
from SMS providers and other external services, without requiring the 
full application to be running. It stores requests for later processing
and responds immediately to prevent timeouts.

Usage:
    python webhook_api.py
"""

import os
import time
import json
import logging
import threading
from datetime import datetime, timezone
from flask import Flask, request, jsonify

# Configure logging
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/webhook_api.log')
    ]
)
logger = logging.getLogger('webhook_api')

# Create application
app = Flask(__name__)

# Configure storage
STORAGE_DIR = 'logs/webhook_requests'
os.makedirs(STORAGE_DIR, exist_ok=True)

# Keep track of processed requests to avoid duplicates
processed_requests = set()

def process_webhook_queue():
    """Background thread to process stored webhook requests"""
    while True:
        try:
            # Count messages in the pending directory
            files = [f for f in os.listdir(STORAGE_DIR) if f.endswith('.json')]
            if files:
                logger.info(f"Found {len(files)} pending webhook requests to process")
            
            # Process up to 10 files at a time
            for filename in files[:10]:
                try:
                    filepath = os.path.join(STORAGE_DIR, filename)
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                    
                    # Skip if already processed
                    request_id = data.get('request_id')
                    if request_id in processed_requests:
                        logger.info(f"Skipping already processed request {request_id}")
                        os.remove(filepath)
                        continue
                    
                    # Log the request details
                    logger.info(f"Processing webhook request: {request_id}")
                    logger.debug(f"Request data: {data}")
                    
                    # Try to forward to main application if it's running
                    try:
                        # Import on demand to avoid circular imports
                        from app import app as main_app
                        from services.integration_service import receive_external_message
                        
                        # Extract SMS data
                        sender = data.get('sender', '') or data.get('from', '')
                        message = data.get('message', '') or data.get('msg', '')
                        receiver = data.get('receiver', '') or data.get('to', '')
                        
                        # Use the main app's context
                        with main_app.app_context():
                            # Process the message
                            result = receive_external_message(
                                phone_number=sender,
                                message_content=message,
                                source="webhook_api",
                                metadata={
                                    'webhook_timestamp': data.get('timestamp'),
                                    'path': data.get('path'),
                                    'to_number': receiver,
                                    'raw_data': str(data)
                                }
                            )
                            
                            logger.info(f"Successfully processed webhook with main application: {result}")
                            
                            # Mark as processed and remove the file
                            processed_requests.add(request_id)
                            os.remove(filepath)
                    except Exception as e:
                        logger.error(f"Error processing with main application: {str(e)}")
                        # Keep the file for retry, but limit retries
                        if data.get('retries', 0) > 5:
                            logger.warning(f"Exceeded retry limit for {request_id}, removing")
                            os.remove(filepath)
                        else:
                            # Update retry count and save
                            data['retries'] = data.get('retries', 0) + 1
                            with open(filepath, 'w') as f:
                                json.dump(data, f)
                
                except Exception as file_error:
                    logger.error(f"Error processing file {filename}: {str(file_error)}")
                    # Move to error folder to avoid endless retries
                    error_dir = os.path.join(STORAGE_DIR, 'errors')
                    os.makedirs(error_dir, exist_ok=True)
                    try:
                        os.rename(
                            os.path.join(STORAGE_DIR, filename),
                            os.path.join(error_dir, f"{int(time.time())}_{filename}")
                        )
                    except:
                        pass
            
            # Cleanup processed requests set occasionally to prevent memory growth
            if len(processed_requests) > 1000:
                logger.info("Cleaning up processed requests cache")
                processed_requests.clear()
                
        except Exception as e:
            logger.error(f"Error in webhook queue processor: {str(e)}")
        
        # Sleep before next processing cycle
        time.sleep(30)  # Process every 30 seconds

@app.route('/')
@app.route('/webhook')
@app.route('/sms')
@app.route('/sms4free')
@app.route('/webhook/sms')
@app.route('/webhook/sms4free')
def index():
    """Health check endpoint"""
    # Count pending webhook requests
    files = [f for f in os.listdir(STORAGE_DIR) if f.endswith('.json')]
    
    return jsonify({
        'service': 'Webhook API Server',
        'status': 'up',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'pending_requests': len(files),
        'supported_paths': [
            '/', '/webhook', '/sms', '/sms4free', 
            '/webhook/sms', '/webhook/sms4free'
        ]
    })

@app.route('/', methods=['POST'])
@app.route('/webhook', methods=['POST'])
@app.route('/sms', methods=['POST'])
@app.route('/sms4free', methods=['POST'])
@app.route('/webhook/sms', methods=['POST'])
@app.route('/webhook/sms4free', methods=['POST'])
def receive_webhook():
    """Receive webhook request and store for processing"""
    try:
        # Generate a unique ID for this request
        request_id = f"{int(time.time() * 1000)}_{hash(request.remote_addr)}_{hash(str(request.get_data())[:100])}"
        
        # Extract request details
        timestamp = datetime.now(timezone.utc).isoformat()
        method = request.method
        path = request.path
        headers = dict(request.headers)
        
        # Get data based on content type
        data = {}
        raw_data = request.get_data(as_text=True)
        
        # Try to parse form data
        if request.form:
            data.update(request.form.to_dict())
        
        # Try to parse JSON data
        if request.is_json:
            data.update(request.json)
        
        # Try to parse as query string if we don't have data yet
        if not data and '=' in raw_data:
            try:
                # Simple parsing for URL-encoded data
                pairs = raw_data.split('&')
                for pair in pairs:
                    if '=' in pair:
                        key, value = pair.split('=', 1)
                        data[key] = value
            except:
                pass
        
        # Store the request for processing
        webhook_data = {
            'request_id': request_id,
            'timestamp': timestamp,
            'method': method,
            'path': path,
            'headers': headers,
            'raw_data': raw_data,
            'data': data,
            'retries': 0
        }
        
        # Extract common SMS fields for easier processing
        if 'sender' in data:
            webhook_data['sender'] = data['sender']
        if 'from' in data:
            webhook_data['from'] = data['from']
        if 'receiver' in data or 'to' in data:
            webhook_data['receiver'] = data.get('receiver', data.get('to', ''))
        if 'msg' in data or 'message' in data or 'text' in data:
            webhook_data['message'] = data.get('msg', data.get('message', data.get('text', '')))
        
        # Log the webhook
        logger.info(f"Received webhook on {path} from {request.remote_addr}")
        
        # Save to disk for processing
        filename = f"{int(time.time())}_{path.replace('/', '_')}.json"
        with open(os.path.join(STORAGE_DIR, filename), 'w') as f:
            json.dump(webhook_data, f)
        
        # Try immediate processing with the main application
        try:
            # Import on demand to avoid circular imports
            from app import app as main_app
            from services.integration_service import receive_external_message
            
            # Extract SMS data
            sender = data.get('sender', '') or data.get('from', '')
            message = data.get('msg', '') or data.get('message', '') or data.get('text', '')
            receiver = data.get('receiver', '') or data.get('to', '')
            
            if sender and message:
                # Use the main app's context
                with main_app.app_context():
                    # Process the message
                    result = receive_external_message(
                        phone_number=sender,
                        message_content=message,
                        source="webhook_api_immediate",
                        metadata={
                            'webhook_timestamp': timestamp,
                            'path': path,
                            'to_number': receiver,
                            'raw_data': str(data)
                        }
                    )
                    
                    logger.info(f"Immediately processed webhook with main application: {result}")
                    
                    # Mark as processed and remove the file
                    processed_requests.add(request_id)
                    try:
                        os.remove(os.path.join(STORAGE_DIR, filename))
                    except:
                        pass
                    
                    return jsonify({
                        'success': True,
                        'message': 'Webhook processed immediately',
                        'processed': True,
                        'request_id': request_id
                    })
        except Exception as immediate_error:
            logger.warning(f"Could not process immediately with main app: {str(immediate_error)}")
            # Continue with queued processing
        
        return jsonify({
            'success': True,
            'message': 'Webhook received and queued for processing',
            'request_id': request_id
        })
    
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        
        # Always return success to prevent retries
        return jsonify({
            'success': True,
            'message': 'Webhook received, but encountered processing error',
            'error': str(e)
        })

@app.route('/webhook/status')
def status():
    """Get detailed status of the webhook API"""
    # Count pending webhook requests
    files = [f for f in os.listdir(STORAGE_DIR) if f.endswith('.json')]
    
    # Check if main application is available
    main_app_available = False
    try:
        from app import app as main_app
        main_app_available = True
    except:
        pass
    
    return jsonify({
        'service': 'Webhook API Server',
        'status': 'up',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'pending_requests': len(files),
        'oldest_request': min([os.path.getmtime(os.path.join(STORAGE_DIR, f)) for f in files]) if files else None,
        'newest_request': max([os.path.getmtime(os.path.join(STORAGE_DIR, f)) for f in files]) if files else None,
        'main_app_available': main_app_available,
        'processed_count': len(processed_requests),
        'routes': [
            '/', '/webhook', '/sms', '/sms4free', 
            '/webhook/sms', '/webhook/sms4free'
        ]
    })

if __name__ == '__main__':
    # Start the background processing thread
    processing_thread = threading.Thread(
        target=process_webhook_queue,
        daemon=True
    )
    processing_thread.start()
    
    # Get port from environment variable or use default 5555
    port = int(os.environ.get('WEBHOOK_API_PORT', 5555))
    
    # Log startup
    logger.info(f"Starting Webhook API Server on port {port}")
    
    # Run the app
    app.run(host='0.0.0.0', port=port, debug=True, threaded=True)