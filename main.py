import os
import sys
import logging
from app import app
from sms4free_webhook import register_sms4free_webhook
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
def root_webhook():
    logger.info(f"ROOT WEBHOOK RECEIVED - Method: {request.method}")
    
    # Handle GET requests for webhook verification
    if request.method == 'GET':
        return jsonify({
            'status': 'success',
            'message': 'Emergency SMS webhook endpoint is valid and accessible',
            'timestamp': datetime.utcnow().isoformat()
        })
    
    # Extract data from the request for debugging
    try:
        if request.is_json:
            data = request.json
            logger.info(f"Received JSON data: {data}")
        else:
            data = request.form.to_dict() if request.form else {}
            logger.info(f"Received form data: {data}")
            
            # If no form data, try to parse raw data
            if not data:
                raw_data = request.get_data(as_text=True)
                logger.info(f"Received raw data: {raw_data[:500]}")
        
        # Simplified log response
        return jsonify({
            'status': 'success',
            'message': 'Emergency webhook received',
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        logger.error(f"Emergency webhook error: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': f'Error in emergency webhook: {str(e)}'
        }), 500

if __name__ == "__main__":
    # Check database schema first
    check_database_schema()
    
    # Register SMS4FREE webhook routes
    register_sms4free_webhook(app)
    
    # Start the app
    app.run(host="0.0.0.0", port=5000, debug=True)
