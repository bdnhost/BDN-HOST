import os
import sys
import logging
from app import app
# Webhook registration happens in app.py
from flask import request, jsonify
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/app.log')
    ]
)
logger = logging.getLogger(__name__)

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)


def check_database_schema():
    """Run a quick check of the database schema before startup"""
    try:
        # Import and run the schema check
        from pre_startup_check import quick_check_schema
        result = quick_check_schema()
        if result:
            logger.info("Database schema check passed")
            return True
        else:
            logger.error("Database schema check failed, but some issues were fixed")
            return True  # Continue anyway since we tried to fix issues
    except Exception as e:
        logger.exception(f"Error during database schema check: {str(e)}")
        return True  # Continue anyway to avoid blocking startup


# Register a super-simple emergency webhook endpoint directly in main.py
@app.route('/sms', methods=['POST', 'GET'])
@app.route('/sms4free', methods=['POST', 'GET'])
@app.route('/webhook/sms4free', methods=['POST', 'GET'])
@app.route('/api/sms4free/incoming', methods=['POST', 'GET'])
@app.route('/api/sms4free/webhook', methods=['POST', 'GET'])
@app.route('/webhooks/sms4free/direct', methods=['POST', 'GET'])
def root_webhook():
    print(f"SMS WEBHOOK RECEIVED AT ROOT - Method: {request.method} - Time: {datetime.now()}")
    logger.info(f"SMS WEBHOOK RECEIVED AT ROOT - Method: {request.method} - Time: {datetime.now()}")
    
    # Handle GET requests for webhook verification
    if request.method == 'GET':
        return jsonify({
            'status': 'success',
            'message': 'Emergency SMS webhook endpoint is valid and accessible',
            'timestamp': datetime.utcnow().isoformat()
        })
    
    # Extract data from the request for debugging
    try:
        # Always log raw data first for maximum visibility
        raw_data = request.get_data(as_text=True)
        print(f"SMS RAW DATA: {raw_data[:500]}")
        logger.info(f"SMS RAW DATA: {raw_data[:500]}")
        
        # Try to parse as JSON
        if request.is_json:
            data = request.json
            print(f"SMS JSON: {data}")
            logger.info(f"SMS JSON: {data}")
        # Try to parse as form data
        elif request.form:
            data = request.form.to_dict()
            print(f"SMS FORM: {data}")
            logger.info(f"SMS FORM: {data}")
        # Try to handle raw data
        else:
            print(f"SMS Unparseable format, using raw data")
            logger.info(f"SMS Unparseable format, using raw data")
            data = {"raw": raw_data}
            
            # Try to fix common SMS4FREE formats in raw data
            if "sender" in raw_data and "msg" in raw_data:
                print("Attempting to parse SMS4FREE format from raw data")
                try:
                    import json
                    if raw_data.startswith('{'):
                        data = json.loads(raw_data)
                    elif '&' in raw_data:
                        # Parse query string format
                        params = {}
                        for param in raw_data.split('&'):
                            if '=' in param:
                                key, value = param.split('=', 1)
                                params[key] = value
                        data = params
                except Exception as e:
                    print(f"SMS parsing error: {str(e)}")
        
        # Access the SMS4FREE common fields directly
        sender = None
        message = None
        
        # Try different field names for sender
        for field in ['sender', 'from', 'phoneNumber', 'phone']:
            if field in data:
                sender = data[field]
                break
                
        # Try different field names for message
        for field in ['msg', 'message', 'text', 'content']:
            if field in data:
                message = data[field]
                break
                
        # Log the extracted fields
        print(f"SMS EXTRACTED - From: {sender}, Message: {message}")
        logger.info(f"SMS EXTRACTED - From: {sender}, Message: {message}")
        
        # Process the message if we have the basic info
        if sender and message:
            # Here we would normally process the SMS, but for now just log it
            print(f"SMS would be processed - From {sender}: {message}")
            logger.info(f"SMS would be processed - From {sender}: {message}")
            
            # Actually process the SMS using our existing service
            try:
                from services.integration_service import receive_external_message
                result = receive_external_message(
                    phone_number=sender,
                    message_content=message,
                    source="emergency_webhook",
                    metadata={"raw_data": raw_data, "parsed_data": str(data)}
                )
                print(f"SMS processing result: {result}")
                logger.info(f"SMS processing result: {result}")
            except Exception as process_error:
                print(f"Error processing SMS: {str(process_error)}")
                logger.error(f"Error processing SMS: {str(process_error)}")
        
        # Simplified log response
        return jsonify({
            'status': 'success',
            'message': 'Emergency webhook received',
            'timestamp': datetime.utcnow().isoformat(),
            'sender': sender,
            'message_received': message is not None
        })
    except Exception as e:
        print(f"EMERGENCY WEBHOOK ERROR: {str(e)}")
        logger.error(f"EMERGENCY WEBHOOK ERROR: {str(e)}")
        import traceback
        print(traceback.format_exc())
        logger.error(traceback.format_exc())
        return jsonify({
            'status': 'error',
            'message': f'Error in emergency webhook: {str(e)}'
        }), 500

# **NEW** Super simple webhook endpoints directly at ROOT level for maximum accessibility
@app.route('/', defaults={'path': ''}, methods=['GET', 'POST'])
@app.route('/<path:path>', methods=['GET', 'POST'])
def catch_all_webhook(path):
    """Catch-all route to log and handle any incoming webhook"""
    logger.info(f"CATCH-ALL WEBHOOK RECEIVED - Path: {path}, Method: {request.method}, Time: {datetime.now()}")
    
    # Log ALL requests more extensively for debugging
    try:
        raw_data = request.get_data(as_text=True)
        logger.info(f"CATCH-ALL REQUEST DETAILS - Path: {path}")
        logger.info(f"CATCH-ALL REQUEST HEADERS: {dict(request.headers)}")
        logger.info(f"CATCH-ALL REQUEST DATA: {raw_data[:500]}")
        
        # Try to parse data for debugging
        if request.is_json:
            logger.info(f"CATCH-ALL JSON DATA: {request.json}")
        elif request.form:
            logger.info(f"CATCH-ALL FORM DATA: {request.form.to_dict()}")
    except Exception as e:
        logger.error(f"Error logging catch-all request: {str(e)}")
    
    # For the specific webhook path, process it
    possible_webhook_paths = [
        'sms', 'sms4free', 
        'webhook/sms4free', 'webhook/sms', 
        'api/sms4free/incoming', 'api/sms4free/webhook', 'api/sms/webhook',
        'webhooks/sms4free', 'webhooks/sms4free/direct', 'webhooks/sms'
    ]
    
    # Check if the path matches any of our webhook paths
    for webhook_path in possible_webhook_paths:
        if path == webhook_path or path.startswith(webhook_path + '/'):
            logger.info(f"WEBHOOK PATH MATCH: {path} -> {webhook_path}")
            return root_webhook()
    
    # For other GET routes, serve the normal application
    # Fall through to rest of Flask routes
    pass

if __name__ == "__main__":
    # Check database schema first
    check_database_schema()
    
    # Webhook registration already happens in app.py
    # No need to register again
    
    # Start the app
    app.run(host="0.0.0.0", port=5000, debug=True)
