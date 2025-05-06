import os
import json
import logging
import requests
import re
from datetime import datetime
from sqlalchemy import text

from app import db
from config import Config
from services.webhook_service import forward_webhook
from services.log_service import log_sms_event

logger = logging.getLogger(__name__)

def get_webhooks(event_type=None):
    """
    Get all webhooks configured in the system
    
    Args:
        event_type (str, optional): Filter webhooks that handle this event type
        
    Returns:
        dict: Dictionary of webhook configurations
    """
    try:
        # Get from database
        result = db.session.execute(text("SELECT value FROM setting WHERE key = 'sms_webhooks'"))
        row = result.fetchone()
        
        if row:
            try:
                webhooks = json.loads(row[0])
                
                # Filter by event type if specified
                if event_type and isinstance(webhooks, dict):
                    filtered_webhooks = {}
                    for webhook_id, webhook in webhooks.items():
                        if webhook.get('enabled', True) and event_type in webhook.get('events', []):
                            filtered_webhooks[webhook_id] = webhook
                    return filtered_webhooks
                    
                return webhooks
            except json.JSONDecodeError:
                logger.error(f"Failed to parse webhooks config as JSON")
                return {}
                
        # Check for older webhook config
        n8n_webhook_url = None
        result = db.session.execute(text("SELECT value FROM setting WHERE key = 'n8n_webhook_url'"))
        row = result.fetchone()
        
        if row and row[0]:
            n8n_webhook_url = row[0]
            return {
                "n8n_integration": {
                    "name": "N8N Integration",
                    "url": n8n_webhook_url,
                    "enabled": True,
                    "events": ["message_received", "message_sent", "message_analyzed"],
                    "auth_type": None
                }
            }
            
        # Otherwise, try environment default
        env_n8n = os.environ.get("N8N_WEBHOOK_URL")
        if env_n8n:
            return {
                "n8n_env": {
                    "name": "N8N Integration (Env)",
                    "url": env_n8n,
                    "enabled": True,
                    "events": ["message_received", "message_sent", "message_analyzed"],
                    "auth_type": None
                }
            }
            
        # Return empty dict if no webhooks found
        return {}
        
    except Exception as e:
        logger.error(f"Error getting webhooks: {str(e)}")
        return {}

def get_registered_webhooks():
    """
    Get all registered webhooks for the admin panel
    
    Returns:
        dict: All webhook configurations
    """
    return get_webhooks()

def receive_external_message(phone_number, message_content, source=None, metadata=None):
    """
    Process an externally received message
    
    Args:
        phone_number (str): The sender's phone number
        message_content (str): The content of the message
        source (str, optional): Source of the message
        metadata (dict, optional): Additional metadata
        
    Returns:
        dict: Result with success status and message details
    """
    try:
        # Normalize phone number
        phone_number = normalize_phone_number(phone_number)
        
        # Create message data
        message_data = {
            'phone_number': phone_number,
            'message': message_content,
            'source': source or 'external_api',
            'timestamp': datetime.utcnow().isoformat(),
            'metadata': metadata or {}
        }
        
        # Log the external message
        log_sms_event('external_message_received', message_data, f"External message received from {phone_number}")
        
        # Return success response
        return {
            'success': True,
            'message_id': str(datetime.now().timestamp()),  # Temporary ID
            'message': "External message processed successfully"
        }
        
    except Exception as e:
        logger.error(f"Error processing external message: {str(e)}")
        return {'success': False, 'error': str(e)}

def normalize_phone_number(phone_number):
    """
    Normalize a phone number to a standard format
    
    Args:
        phone_number (str): Phone number to normalize
        
    Returns:
        str: Normalized phone number
    """
    if not phone_number:
        return None
        
    # Remove non-digit characters
    digits_only = re.sub(r'\D', '', phone_number)
    
    # Handle Israeli numbers
    if len(digits_only) >= 9 and len(digits_only) <= 12:
        if digits_only.startswith('972'):
            return '0' + digits_only[3:]
        elif digits_only.startswith('0'):
            return digits_only
        else:
            return '0' + digits_only
    
    return phone_number

def forward_event_to_webhook(event_type, data):
    """
    Forward an event to all configured webhooks that handle this event type
    
    Args:
        event_type (str): Type of event (message_received, message_sent, etc.)
        data (dict): Event data
        
    Returns:
        dict: Result with success status and details
    """
    try:
        # Get webhook configurations
        webhooks = get_webhooks(event_type)
        if not webhooks:
            logger.debug(f"No webhooks configured for event type: {event_type}")
            return {"success": True, "forwarded": False, "message": "No webhooks configured"}
        
        results = {}
        any_success = False
        
        # Forward to each matching webhook
        for webhook_id, webhook in webhooks.items():
            if webhook.get('enabled', True) and event_type in webhook.get('events', []):
                webhook_url = webhook.get('url')
                logger.debug(f"Forwarding {event_type} to webhook {webhook_id} at {webhook_url}")
                
                result = forward_webhook(webhook_id, webhook_url, event_type, data)
                results[webhook_id] = result
                
                if result.get('success'):
                    any_success = True
                    
                    # Check if we have a ticket ID
                    if result.get('ticket_id'):
                        return {
                            "success": True, 
                            "forwarded": True, 
                            "ticket_id": result.get('ticket_id'),
                            "message": f"Successfully forwarded to {len(results)} webhooks with ticket_id"
                        }
        
        if results:
            return {
                "success": any_success, 
                "forwarded": True, 
                "message": f"Forwarded to {len(results)} webhooks", 
                "results": results
            }
        else:
            return {"success": True, "forwarded": False, "message": "No matching webhooks for event type"}
        
    except Exception as e:
        logger.error(f"Error forwarding event to webhooks: {str(e)}")
        return {"success": False, "error": str(e)}
