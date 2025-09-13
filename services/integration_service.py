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
from services.timezone_service import get_current_local_time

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
        
        # Save the message to the database
        try:
            from models import PhoneNumber, Thread, Message
            
            # Find or create phone number
            phone_obj = PhoneNumber.query.filter_by(number=phone_number).first()
            if not phone_obj:
                logger.info(f"Creating new phone number record for {phone_number}")
                phone_obj = PhoneNumber(number=phone_number, created_at=datetime.utcnow())
                db.session.add(phone_obj)
                db.session.flush()  # Get the ID without committing
                
            # Find or create thread
            thread = Thread.query.filter_by(phone_number_id=phone_obj.id).first()
            if not thread:
                logger.info(f"Creating new thread for {phone_number}")
                thread = Thread(phone_number_id=phone_obj.id, created_at=datetime.utcnow())
                db.session.add(thread)
                db.session.flush()  # Get the ID without committing
                
            # Create the message
            message = Message(
                thread_id=thread.id,
                sender_id=phone_obj.id,  # From the customer
                content=message_content,
                direction='inbound',
                sent_at=datetime.utcnow(),
                status='received'
            )
            db.session.add(message)
            db.session.commit()
            
            # 🤖 SWARM: Publish message_received event
            try:
                from services.swarm_event_publisher import swarm_event_publisher
                swarm_event_publisher.publish_message_received(
                    message_id=message.id,
                    message_data={
                        "content": message_content,
                        "direction": "inbound",
                        "sender_id": phone_obj.id,
                        "thread_id": thread.id,
                        "business_category": getattr(message, 'business_category', None),
                        "phone_number": phone_number
                    }
                )
            except Exception as e:
                logger.warning(f"Failed to publish swarm event for message: {str(e)}")
            
            # Process the message through the lead service
            from services.lead_service import process_incoming_message
            process_incoming_message(message, phone_obj)
            
            # Forward to any external integrations
            try:
                # Prepare data for webhooks
                webhook_data = {
                    'message_id': message.id,
                    'thread_id': thread.id,
                    'phone_number': phone_number,
                    'content': message_content,
                    'timestamp': datetime.utcnow().isoformat(),
                    'direction': 'inbound',
                    'source': source,
                    'metadata': metadata
                }
                
                # Forward to webhooks
                forward_result = forward_event_to_webhook('message_received', webhook_data)
                logger.info(f"Webhook forwarding result: {forward_result}")
                
                # Update the message with ticket_id if one was returned
                if forward_result.get('ticket_id'):
                    try:
                        message.ticket_id = forward_result.get('ticket_id')
                        db.session.commit()
                        logger.info(f"Updated message #{message.id} with ticket ID: {message.ticket_id}")
                    except Exception as ticket_error:
                        logger.error(f"Error updating message with ticket ID: {str(ticket_error)}")
                
            except Exception as forward_error:
                logger.warning(f"Error forwarding to webhooks: {str(forward_error)}")
            
            # Process auto-response if enabled
            try:
                from models import Setting
                from services.llm_service import analyze_message
                from services.sms_auto_response import get_auto_response
                from services.sms_service import send_sms
                from models import Response
                
                # Check if auto-response is enabled
                auto_response_setting = Setting.query.filter_by(key='auto_response_enabled').first()
                llm_auto_response_setting = Setting.query.filter_by(key='llm_auto_response_enabled').first()
                
                auto_response_enabled = (
                    (auto_response_setting and auto_response_setting.value.lower() in ('true', '1', 't')) or
                    (llm_auto_response_setting and llm_auto_response_setting.value.lower() in ('true', '1', 't')) or
                    Config.AUTO_RESPONSE_ENABLED
                )
                
                logger.info(f"Auto-response check: setting={auto_response_setting.value if auto_response_setting else 'None'}, "
                           f"llm_setting={llm_auto_response_setting.value if llm_auto_response_setting else 'None'}, "
                           f"config={Config.AUTO_RESPONSE_ENABLED}, enabled={auto_response_enabled}")
                
                if auto_response_enabled:
                    # Get recent messages for context
                    recent_messages = Message.query.filter_by(thread_id=thread.id).order_by(Message.sent_at.desc()).limit(5).all()
                    message_context = {
                        'previous_messages': [
                            {
                                'content': msg.content,
                                'direction': msg.direction,
                                'sent_at': msg.sent_at.isoformat()
                            } for msg in recent_messages if msg.id != message.id
                        ]
                    }
                    
                    # Analyze the message with context
                    analysis = analyze_message(message_content, context=message_context)
                    
                    # Update message with analysis data
                    message.sentiment = analysis.get('sentiment')
                    message.intent = analysis.get('intent')
                    message.secondary_intent = analysis.get('secondary_intent')
                    message.category = analysis.get('category')
                    message.business_category = analysis.get('business_category', 'general')
                    message.topics = analysis.get('topics', [])
                    message.entities = analysis.get('entities', [])
                    message.is_urgent = analysis.get('is_urgent', False)
                    message.priority_level = analysis.get('priority_level', 3)
                    message.tone = analysis.get('tone')
                    message.language = analysis.get('language')
                    message.response_type = analysis.get('response_type')
                    db.session.commit()
                    
                    # Generate auto-response
                    ai_response_text = get_auto_response(message_content, analysis, message.ticket_id)
                    
                    # Save the response
                    response = Response(
                        message_id=message.id,
                        content=ai_response_text,
                        method='ai'
                    )
                    db.session.add(response)
                    db.session.commit()
                    
                    # Send the response via SMS
                    sms_result = send_sms(phone_obj.number, ai_response_text)
                    
                    if sms_result and sms_result.get('success'):
                        response.status = 'sent'
                        response.sent_at = datetime.utcnow()
                        response.external_id = sms_result.get('id')
                        db.session.commit()
                        
                        # Create outbound message record
                        outbound_message = Message(
                            thread_id=thread.id,
                            sender_id=phone_obj.id,
                            content=ai_response_text,
                            direction='outbound',
                            status='sent',
                            external_id=sms_result.get('id'),
                            ticket_id=message.ticket_id
                        )
                        db.session.add(outbound_message)
                        db.session.commit()
                        
                        # 🤖 SWARM: Publish auto_response_sent event
                        try:
                            from services.swarm_event_publisher import swarm_event_publisher
                            swarm_event_publisher.publish_auto_response_sent(
                                message_id=outbound_message.id,
                                response_data={
                                    "content": ai_response_text,
                                    "direction": "outbound",
                                    "recipient_phone": phone_obj.number,
                                    "trigger_message_id": message.id,
                                    "business_category": message.business_category,
                                    "ticket_id": message.ticket_id
                                }
                            )
                        except Exception as e:
                            logger.warning(f"Failed to publish swarm event for auto-response: {str(e)}")
                        
                        logger.info(f"Auto-response sent successfully to {phone_obj.number}: {ai_response_text[:50]}...")
                    else:
                        logger.error(f"Failed to send auto-response SMS: {sms_result}")
                        
            except Exception as auto_response_error:
                logger.error(f"Error processing auto-response: {str(auto_response_error)}", exc_info=True)
            
            # Send notifications for incoming message
            try:
                # Send web notification
                from services.notification_service import notify_new_message
                notification_data = {
                    'id': message.id,
                    'sender_number': phone_obj.number,
                    'content': message_content[:100] + '...' if len(message_content) > 100 else message_content,
                    'timestamp': get_current_local_time().isoformat(),
                    'type': 'new_message'
                }
                notify_new_message(notification_data)
                logger.info(f"Sent web notification for incoming message #{message.id}")
                
                # Send Telegram notification  
                from services.telegram_notification_service import notify_sms_received
                notify_sms_received(phone_obj.number, message_content)
                logger.info(f"Sent Telegram notification for incoming SMS from {phone_obj.number}")
                
            except Exception as e:
                logger.error(f"Error sending notifications for incoming message: {str(e)}")
                # Don't fail the whole request just because notifications failed
            
            # Return success with the real message ID
            return {
                'success': True,
                'message_id': str(message.id),
                'message': "External message processed successfully"
            }
            
        except Exception as db_error:
            logger.error(f"Database error processing message: {str(db_error)}")
            # Continue and still return success to avoid duplicate webhook calls
            return {
                'success': True,
                'message_id': str(get_current_local_time().timestamp()),  # Temporary ID
                'message': "External message logged but database error occurred",
                'error': str(db_error)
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
