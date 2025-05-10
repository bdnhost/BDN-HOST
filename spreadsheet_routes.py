"""
Spreadsheet Integration Routes

This module provides API endpoints for integrating with spreadsheets
via N8N or other services to import messages into the system.
"""

import logging
import json
import time
from datetime import datetime
from flask import Blueprint, request, jsonify

from services.spreadsheet_integration import process_spreadsheet_message
from services.api_key_service import validate_api_key
from services.log_service import log_sms_event

# Configure logging
logger = logging.getLogger(__name__)

# Create blueprint
spreadsheet_bp = Blueprint('spreadsheet', __name__)

# Decorator for API key authentication
def require_api_key(permission=None):
    """
    Decorator to require API key authentication for routes
    
    Args:
        permission (str, optional): Required permission (e.g., 'receive_sms')
    """
    def decorator(f):
        from functools import wraps
        
        @wraps(f)
        def decorated_function(*args, **kwargs):
            # Get API key from header
            api_key = request.headers.get('X-API-Key')
            if not api_key:
                # Try to get it from query parameters
                api_key = request.args.get('api_key')
            
            if not api_key:
                logger.warning('API request denied: No API key provided')
                return jsonify({
                    'status': 'error',
                    'message': 'API key required'
                }), 401
            
            # Validate the API key
            api_key_obj = validate_api_key(api_key)
            if not api_key_obj:
                logger.warning(f'API request denied: Invalid API key: {api_key[:8]}...')
                return jsonify({
                    'status': 'error',
                    'message': 'Invalid API key'
                }), 401
            
            # Check permission if required
            if permission:
                permissions = api_key_obj.permissions
                if not permissions or permission not in permissions:
                    logger.warning(f'API request denied: Insufficient permissions for {permission}')
                    return jsonify({
                        'status': 'error',
                        'message': f'API key lacks the required permission: {permission}'
                    }), 403
            
            # All checks passed, proceed with the route
            return f(*args, **kwargs)
        
        return decorated_function
    
    return decorator

@spreadsheet_bp.route('/import', methods=['POST'])
@require_api_key('receive_sms')
def import_message():
    """
    API endpoint for importing messages from a spreadsheet via N8N integration
    """
    try:
        data = request.json
        if not data:
            return jsonify({'status': 'error', 'message': 'Missing data'}), 400
            
        # Check required fields
        if 'sender' not in data or 'message' not in data:
            return jsonify({
                'status': 'error', 
                'message': 'Missing required fields: sender and message are required'
            }), 400
        
        # Process the received message
        start_time = time.time()
        result = process_spreadsheet_message(
            sender=data['sender'],
            message=data['message'],
            metadata={
                'row_id': data.get('row_id'),
                'sheet_id': data.get('sheet_id'),
                'sheet_name': data.get('sheet_name'),
                'imported_at': datetime.utcnow().isoformat(),
                'raw_data': json.dumps(data)
            }
        )
        
        # Log the event
        log_sms_event('spreadsheet_message_imported', {
            'from': data['sender'],
            'message_length': len(data['message']),
            'sheet_id': data.get('sheet_id'),
            'message_id': result.get('message_id')
        })
        
        # Log successful import
        processing_time = time.time() - start_time
        logger.info(f"Spreadsheet message import completed in {processing_time:.2f} seconds")
        
        return jsonify({
            'status': 'success',
            'message': 'Spreadsheet message imported successfully',
            'message_id': result.get('message_id'),
            'ticket_id': result.get('ticket_id'),
            'processing_time': f"{processing_time:.2f}s"
        })
        
    except Exception as e:
        logger.error(f"Error importing spreadsheet message: {str(e)}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@spreadsheet_bp.route('/status', methods=['GET'])
def get_status():
    """Get the status of the spreadsheet integration API"""
    return jsonify({
        'status': 'online',
        'version': '1.0',
        'endpoints': {
            'import': '/api/spreadsheet/import'
        },
        'message': 'Spreadsheet integration API is working correctly'
    })

def register_spreadsheet_routes(app):
    """Register spreadsheet blueprint with the app"""
    app.register_blueprint(spreadsheet_bp, url_prefix='/api/spreadsheet')
    logger.info("Spreadsheet integration routes registered")
    return spreadsheet_bp