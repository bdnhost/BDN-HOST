import os
import json
import logging
import requests
from datetime import datetime
from urllib.parse import urljoin

from config import Config
from services.log_service import log_sms_event

logger = logging.getLogger(__name__)

def forward_webhook(webhook_id, webhook_url, event_type, data, headers=None):
    """
    Forward an event to a specific webhook URL
    
    Args:
        webhook_id (str): Identifier for the webhook
        webhook_url (str): URL to forward the event to
        event_type (str): Type of event (message_received, message_sent, etc.)
        data (dict): Event data
        headers (dict, optional): Additional headers to include
        
    Returns:
        dict: Result with success status and details
    """
    try:
        if not webhook_url:
            logger.warning(f"Missing URL for webhook {webhook_id}")
            return {"success": False, "error": "Missing webhook URL"}
            
        # Prepare headers
        if headers is None:
            headers = {"Content-Type": "application/json"}
        else:
            headers.setdefault("Content-Type", "application/json")
        
        # Always initialize ticket_id here to prevent variable scope issues
        ticket_id = None
            
        # Create the payload
        payload = {
            "event_type": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "data": data
        }
        
        # Make the request
        response = requests.post(
            webhook_url,
            json=payload,
            headers=headers,
            timeout=10  # Set a reasonable timeout
        )
        
        success = 200 <= response.status_code < 300
        
        # Log the complete response from webhook for debugging
        logger.debug(f"Full webhook response from {webhook_id}: {response.status_code} - {response.text}")
        
        try:
            # Try to parse the response as JSON
            response_json = response.json()
            
            # Check for ticket_id in various fields
            if isinstance(response_json, dict):
                # Extract ticket_id from response
                if 'id' in response_json:
                    ticket_id = response_json['id']
                elif 'ticket_id' in response_json:
                    ticket_id = response_json['ticket_id']
                elif 'response' in response_json and isinstance(response_json['response'], dict) and 'id' in response_json['response']:
                    ticket_id = response_json['response']['id']
                    
                logger.debug(f"Extracted ticket_id from webhook response: {ticket_id}")
        except Exception as json_err:
            logger.debug(f"Could not parse response as JSON: {str(json_err)}")
        
        # Log the webhook attempt
        log_sms_event('webhook_forwarded', {
            'webhook_id': webhook_id,
            'event_type': event_type,
            'success': success,
            'status_code': response.status_code
        })
        
        return {
            "success": success,
            "status_code": response.status_code,
            "response": response.text[:100],  # Truncate long responses
            "ticket_id": ticket_id
        }
        
    except Exception as e:
        logger.error(f"Error forwarding to webhook {webhook_id}: {str(e)}")
        log_sms_event('webhook_forwarded', {
            'webhook_id': webhook_id,
            'event_type': event_type,
            'success': False,
            'error': str(e)
        })
        return {
            "success": False,
            "error": str(e),
            "ticket_id": None  # Explicitly set to None in error case
        }

def get_default_n8n_webhook():
    """
    Get N8N webhook URL from environment or return None
    
    Returns:
        dict or None: Webhook configuration if available
    """
    n8n_url = os.environ.get("N8N_WEBHOOK_URL")
    if n8n_url:
        return {
            "n8n_default": {
                "name": "N8N Integration",
                "url": n8n_url,
                "enabled": True,
                "events": ["message_received", "message_sent", "message_analyzed"],
                "auth_type": None
            }
        }
    return {}

def direct_n8n_webhook(event_type, data):
    """
    Send a direct webhook call to N8N without using the database settings
    This avoids circular imports while still making the webhook call
    
    Args:
        event_type (str): Event type such as message_sent or message_received
        data (dict): Event data payload
        
    Returns:
        dict: Result with success status and details
    """
    # Get webhook URL from environment
    n8n_url = os.environ.get("N8N_WEBHOOK_URL")
    if not n8n_url:
        # Try to get from database directly with raw SQL to avoid circular import
        try:
            from app import db
            from sqlalchemy import text
            result = db.session.execute(text("SELECT value FROM setting WHERE key = 'n8n_webhook_url'"))
            row = result.fetchone()
            if row:
                n8n_url = row[0]
        except Exception as e:
            logger.error(f"Error getting N8N webhook URL from database: {str(e)}")
        
    # Also try the newer webhooks configurationc with raw SQL
    if not n8n_url:
        try:
            from app import db
            from sqlalchemy import text
            result = db.session.execute(text("SELECT value FROM setting WHERE key = 'sms_webhooks'"))
            row = result.fetchone()
            if row:
                webhooks_config = json.loads(row[0])
                if 'n8n_integration' in webhooks_config and webhooks_config['n8n_integration'].get('enabled', True):
                    n8n_url = webhooks_config['n8n_integration'].get('url')
        except Exception as e:
            logger.error(f"Error getting webhooks config from database: {str(e)}")
    
    # If still no URL, check hardcoded one - temporary solution
    if not n8n_url:
        # נתיב ה-webhook ה-N8N לפי הקוד שהתקבל
        n8n_url = "https://0001-46-210-169-240.ngrok-free.app/webhook/sms-test"
        logger.warning(f"Using hardcoded N8N webhook URL: {n8n_url}")
    
    # Forward the event
    if n8n_url:
        return forward_webhook("n8n_direct", n8n_url, event_type, data)
    else:
        logger.error("No N8N webhook URL found")
        return {"success": False, "error": "No N8N webhook URL found"}
