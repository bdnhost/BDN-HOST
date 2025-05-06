import os
import json
import logging
import requests
from datetime import datetime
from urllib.parse import urljoin

from config import Config
from services.log_service import log_sms_event

logger = logging.getLogger(__name__)

def forward_event_to_webhook(event_type, data):
    """
    Forward an event to external webhooks registered in the system with enhanced business category data
    
    Args:
        event_type (str): Type of event (message_received, message_sent, analysis_complete, etc.)
        data (dict): Event data payload
        
    Returns:
        dict: Dictionary containing success status and results from all webhooks
    """
    try:
        # Get configured webhooks from environment or settings
        webhooks = get_registered_webhooks()
        if not webhooks:
            logger.debug(f"No webhooks configured for event type: {event_type}")
            return {"success": True, "forwarded": False, "message": "No webhooks configured"}
        
        # Prepare the enhanced event payload with business category promotion
        enhanced_data = data.copy() if isinstance(data, dict) else {"original_data": data}
        
        # For message_analyzed events, make sure business_category is at the top level for easier integration
        if event_type == 'message_analyzed' and 'analysis' in enhanced_data and isinstance(enhanced_data['analysis'], dict):
            # Promote business_category to top level for easier access in N8N
            if 'business_category' in enhanced_data['analysis']:
                enhanced_data['business_category'] = enhanced_data['analysis']['business_category']
                
            # Add human-readable business category name in Hebrew
            business_category = enhanced_data['analysis'].get('business_category')
            if business_category == 'real_estate':
                enhanced_data['business_category_name'] = 'נדל"ן'
            elif business_category == 'web_development':
                enhanced_data['business_category_name'] = 'פיתוח אתרים'
            elif business_category == 'education':
                enhanced_data['business_category_name'] = 'הדרכות'
            else:
                enhanced_data['business_category_name'] = 'כללי'
        
        # For lead related events, include lead details
        if event_type == 'lead_created' or event_type == 'lead_updated' or event_type == 'customer_created':
            if 'lead' in enhanced_data and 'phone_number' in enhanced_data['lead']:
                enhanced_data['phone'] = enhanced_data['lead']['phone_number']
            if 'lead' in enhanced_data and 'business_category' in enhanced_data['lead']:
                enhanced_data['business_category'] = enhanced_data['lead']['business_category']
                
        # Final payload with enhanced data
        payload = {
            "event_type": event_type,
            "timestamp": datetime.utcnow().isoformat(),
            "data": enhanced_data
        }
        
        # Track results for each webhook
        results = {}
        any_success = False
        
        # Track any ticket_id we might get from webhooks
        payload_ticket_id = None
        
        # Forward to each configured webhook
        for webhook_id, webhook_config in webhooks.items():
            # Check if this webhook should receive this event type
            if not should_forward_event(webhook_config, event_type, data):
                logger.debug(f"Skipping webhook {webhook_id} for event {event_type} due to rules")
                continue
                
            # Send the webhook request
            try:
                webhook_url = webhook_config.get('url')
                if not webhook_url:
                    logger.warning(f"Missing URL for webhook {webhook_id}")
                    continue
                    
                headers = {
                    "Content-Type": "application/json"
                }
                
                # Add authentication if configured
                if webhook_config.get('auth_type') == 'bearer':
                    headers["Authorization"] = f"Bearer {webhook_config.get('auth_token', '')}"  
                elif webhook_config.get('auth_type') == 'api_key':
                    # Add as query param or header based on config
                    if webhook_config.get('auth_location') == 'query':
                        webhook_url = add_query_param(webhook_url, 
                                                      webhook_config.get('auth_param_name', 'api_key'), 
                                                      webhook_config.get('auth_token', ''))
                    else:  # header
                        headers[webhook_config.get('auth_param_name', 'X-API-Key')] = webhook_config.get('auth_token', '')
                
                # Initialize ticket_id to None before using it
                ticket_id = None
                
                response = requests.post(
                    webhook_url,
                    json=payload,
                    headers=headers,
                    timeout=10  # Set a reasonable timeout
                )
                
                success = 200 <= response.status_code < 300
                if success:
                    any_success = True
                    
                # Log the complete response from N8N for debugging
                logger.debug(f"Full N8N response from {webhook_id}: {response.status_code} - {response.text}")
                
                try:
                    # Try to parse the response as JSON
                    response_json = response.json()
                    logger.debug(f"Parsed JSON response from {webhook_id}: {response_json}")
                    
                    # Check for ticket_id in various fields - ticket_id is already initialized to None above
                    if isinstance(response_json, dict):
                        # Extract ticket_id from response - already initialized to None
                        if 'id' in response_json:
                            ticket_id = response_json['id']
                        elif 'ticket_id' in response_json:
                            ticket_id = response_json['ticket_id']
                        elif 'response' in response_json and isinstance(response_json['response'], dict) and 'id' in response_json['response']:
                            ticket_id = response_json['response']['id']
                            
                        logger.debug(f"Extracted ticket_id from webhook response: {ticket_id}")
                        
                        # Store the first valid ticket_id we find
                        if ticket_id and not payload_ticket_id:
                            payload_ticket_id = ticket_id
                except Exception as json_err:
                    logger.debug(f"Could not parse response as JSON: {str(json_err)}")
                
                results[webhook_id] = {
                    "success": success,
                    "status_code": response.status_code,
                    "response": response.text[:100],  # Truncate long responses
                    "ticket_id": ticket_id
                }
                
                # Log the webhook attempt
                log_webhook_attempt(webhook_id, event_type, success, response.status_code)
                
            except Exception as e:
                logger.error(f"Error forwarding to webhook {webhook_id}: {str(e)}")
                # Always initialize ticket_id to prevent variable access errors
                ticket_id = None
                results[webhook_id] = {
                    "success": False,
                    "error": str(e),
                    "ticket_id": None  # Explicitly set to None in error case
                }
                log_webhook_attempt(webhook_id, event_type, False, error=str(e))
        
        # Add the ticket_id to the response if we found one
        response_data = {
            "success": True,
            "forwarded": any_success,
            "results": results
        }
        
        if payload_ticket_id:
            response_data["ticket_id"] = payload_ticket_id
            
        return response_data
        
    except Exception as e:
        logger.error(f"Error in webhook forwarding service: {str(e)}")
        return {"success": False, "error": str(e)}


def get_registered_webhooks():
    """
    Get all registered webhooks from the configuration
    
    Returns:
        dict: Dictionary of webhook configurations
    """
    try:
        # First check environment variables
        webhook_config_var = os.environ.get("SMS_WEBHOOKS")
        if webhook_config_var:
            try:
                return json.loads(webhook_config_var)
            except json.JSONDecodeError:
                logger.error("Invalid JSON in SMS_WEBHOOKS environment variable")
        
        # Then check database settings
        from models import Setting
        webhook_setting = Setting.query.filter_by(key='sms_webhooks').first()
        if webhook_setting and webhook_setting.value:
            try:
                return json.loads(webhook_setting.value)
            except json.JSONDecodeError:
                logger.error("Invalid JSON in sms_webhooks setting value")
        
        # Return default configuration
        return get_default_webhooks()
        
    except Exception as e:
        logger.error(f"Error getting webhooks: {str(e)}")
        return {}


def get_default_webhooks():
    """
    Get default webhook configurations 
    
    Returns:
        dict: Dictionary of default webhook configurations
    """
    # Start with empty dict
    webhooks = {}
    
    # If N8N webhooks are configured, add them
    n8n_url = os.environ.get("N8N_WEBHOOK_URL")
    if n8n_url:
        webhooks["n8n_default"] = {
            "name": "N8N Integration",
            "url": n8n_url,
            "enabled": True,
            "events": ["message_received", "message_sent", "message_analyzed"],
            "auth_type": None
        }
        
        # Check for additional auth
        n8n_auth_type = os.environ.get("N8N_AUTH_TYPE") 
        if n8n_auth_type == "bearer":
            webhooks["n8n_default"]["auth_type"] = "bearer"
            webhooks["n8n_default"]["auth_token"] = os.environ.get("N8N_AUTH_TOKEN", "")
        elif n8n_auth_type == "api_key":
            webhooks["n8n_default"]["auth_type"] = "api_key"
            webhooks["n8n_default"]["auth_param_name"] = os.environ.get("N8N_AUTH_PARAM_NAME", "api_key")
            webhooks["n8n_default"]["auth_location"] = os.environ.get("N8N_AUTH_LOCATION", "header")
            webhooks["n8n_default"]["auth_token"] = os.environ.get("N8N_AUTH_TOKEN", "")
    
    return webhooks


def should_forward_event(webhook_config, event_type, data):
    """
    Determine if an event should be forwarded based on webhook configuration rules
    
    Args:
        webhook_config (dict): The webhook configuration
        event_type (str): The event type
        data (dict): The event data
        
    Returns:
        bool: True if event should be forwarded, False otherwise
    """
    # Check if webhook is enabled
    if not webhook_config.get('enabled', True):
        return False
        
    # Check if this event type is in the allowed list
    allowed_events = webhook_config.get('events', [])
    if allowed_events and event_type not in allowed_events:
        return False
        
    # Check for additional filtering rules
    filter_rules = webhook_config.get('filter_rules', {})
    if filter_rules:
        # Simple implementation of rules engine
        # For example: filter by phone number, message content, etc.
        if 'phone_numbers' in filter_rules and data.get('phone_number'):
            if data['phone_number'] not in filter_rules['phone_numbers']:
                return False
                
        if 'contains_keywords' in filter_rules and data.get('message'):
            keywords = filter_rules['contains_keywords']
            message = data['message'].lower()
            if not any(keyword.lower() in message for keyword in keywords):
                return False
                
    # If passes all checks, allow forwarding
    return True


def add_query_param(url, param_name, param_value):
    """
    Add a query parameter to a URL
    
    Args:
        url (str): The base URL
        param_name (str): The parameter name
        param_value (str): The parameter value
        
    Returns:
        str: URL with added query parameter
    """
    separator = '&' if '?' in url else '?'
    return f"{url}{separator}{param_name}={param_value}"


def log_webhook_attempt(webhook_id, event_type, success, status_code=None, error=None):
    """
    Log a webhook forwarding attempt
    
    Args:
        webhook_id (str): The webhook identifier
        event_type (str): The event type
        success (bool): Whether the webhook call succeeded
        status_code (int, optional): HTTP status code if available
        error (str, optional): Error message if failed
    """
    event_data = {
        "webhook_id": webhook_id,
        "event_type": event_type,
        "success": success
    }
    
    if status_code:
        event_data["status_code"] = status_code
        
    if error:
        event_data["error"] = error
        
    log_sms_event('webhook_forwarded', event_data)
    

def receive_external_message(data):
    """
    Process an incoming message from an external system with enhanced business category support
    
    Args:
        data (dict): The message data containing at minimum 'from' and 'message'
            Optional: 'to', 'business_category', 'ticket_id', and other metadata
        
    Returns:
        dict: Result of message processing
    """
    try:
        # Validate required fields
        required_fields = ['from', 'message']
        for field in required_fields:
            if field not in data:
                return {"success": False, "error": f"Missing required field: {field}"}
        
        # Log the complete data received from N8N for debugging
        logger.debug(f"Complete data received from external system: {data}")
        
        # Try to find ticket_id in various possible fields
        ticket_id = data.get('ticket_id') or data.get('id') or data.get('reference_id') or None
        logger.debug(f"Extracted ticket_id: {ticket_id}")
        
        # Extract business category if provided
        business_category = data.get('business_category')
        if not business_category and 'business_data' in data and isinstance(data['business_data'], dict):
            business_category = data['business_data'].get('category')
        
        logger.debug(f"Extracted business_category: {business_category}")
        
        # Format into expected webhook format for incoming SMS
        webhook_data = {
            'sender': data.get('from'),
            'receiver': data.get('to', '0532062346'),  # Default to system number if not specified
            'msg': data.get('message'),
            'external_ticket_id': ticket_id,  # Capture ticket_id from N8N if available
            'business_category': business_category  # Include business category if provided
        }
        
        # Add optional SMS provider specific fields if provided
        for key in ['message_id', 'timestamp', 'status', 'id', 'priority', 'source']:
            if key in data:
                webhook_data[key] = data[key]
                
        # Log the incoming external message
        log_sms_event('external_message_received', {
            "source": data.get('source', 'external_api'),
            "phone": data.get('from'),
            "message_length": len(data.get('message', ''))
        })
        
        # The standard flow is to use the incoming webhook, but there's no way for us to call it directly
        # because it's registered by register_routes. Let's use a more direct approach.
        
        # Process the message more directly
        from services.sms_service import parse_incoming_sms
        from services.lead_service import process_incoming_message as process_lead
        from models import PhoneNumber, Thread, Message
        from app import db
        from datetime import datetime
        
        # Format the data as expected by parse_incoming_sms
        sms_data = {
            'from': data.get('from'),
            'message': data.get('message'),
            'id': datetime.now().timestamp()
        }
        
        # Parse and save incoming message directly without using parse_incoming_sms
        # This is a more direct approach to avoid compatibility issues
        from models import PhoneNumber, Thread, Message
        from app import db
        from datetime import datetime
        
        try:
            # Get or create the phone number
            phone_number = data.get('from')
            phone = PhoneNumber.query.filter_by(number=phone_number).first()
            if not phone:
                phone = PhoneNumber(number=phone_number)
                db.session.add(phone)
                db.session.commit()
                
            # Get or create thread
            thread = Thread.query.filter_by(phone_number_id=phone.id).first()
            if not thread:
                thread = Thread(
                    phone_number_id=phone.id,
                    subject="SMS Thread",
                    status="active",
                    ticket_id=ticket_id  # Add ticket_id if provided from external systems
                )
                db.session.add(thread)
                db.session.commit()
                
            # Create the message
            message = Message(
                thread_id=thread.id,
                sender_id=phone.id,
                content=data.get('message'),
                direction='inbound',
                status='received',
                external_id=str(datetime.now().timestamp())
            )
            db.session.add(message)
            db.session.commit()
            
            # Add thread info to response for reference
            result_details = {
                'message_id': message.id,
                'thread_id': thread.id
            }
        except Exception as e:
            logger.error(f"Error processing SMS data directly: {str(e)}")
            return {
                "success": False,
                "error": f"Failed to process SMS: {str(e)}"
            }
        
        # Set business category if provided
        if business_category:
            message.business_category = business_category
            db.session.commit()
        
        # Process for lead generation
        lead = process_lead(message, phone_number=phone.number)
        
        # Send notification for new message
        try:
            from services.notification_service import notify_new_message, get_message_notification_data
            notification_data = get_message_notification_data(message)
            notify_new_message(notification_data)
            logger.info(f"Sent notification for new message #{message.id}")
            
            # Also send notification for lead if one was created or updated
            if lead:
                from services.notification_service import notify_new_lead, get_lead_notification_data
                lead_notification_data = get_lead_notification_data(lead)
                notify_new_lead(lead_notification_data)
                logger.info(f"Sent notification for lead #{lead.id}")
        except Exception as e:
            logger.error(f"Error sending notification: {str(e)}")
            # Don't fail the whole request just because notifications failed
        
        # Create a result that matches the expected format
        result = {
            'status': 'success', 
            'message_id': message.id,
            'thread_id': thread.id
        }
        status_code = 200
        
        # Return the result
        return {
            "success": status_code == 200,
            "message": "Message processed successfully" if status_code == 200 else "Error processing message",
            "details": result
        }
        
    except Exception as e:
        logger.error(f"Error processing external message: {str(e)}")
        return {"success": False, "error": str(e)}
