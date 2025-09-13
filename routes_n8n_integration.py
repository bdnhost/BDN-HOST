"""
נקודות קצה לאינטגרציה עם N8N
מספק API מלא לאוטומציה של N8N עם המערכת
"""

import json
import logging
from datetime import datetime
from flask import Blueprint, request, jsonify
from models import Message, PhoneNumber, Thread, Lead, Response, db
from services.integration_service import forward_event_to_webhook
# from services.ai_service import analyze_message_with_ai
from services.sms_service import send_sms
# from services.lead_service import create_or_update_lead
from services.log_service import log_sms_event

logger = logging.getLogger(__name__)
n8n_bp = Blueprint('n8n_integration', __name__, url_prefix='/api/n8n')

@n8n_bp.route('/messages/update-analysis', methods=['POST'])
def update_message_analysis():
    """
    עדכון תוצאות ניתוח הודעה מ-N8N
    """
    try:
        data = request.get_json()
        
        # וידוא שדות חובה
        required_fields = ['message_id', 'message_code', 'analysis']
        if not all(field in data for field in required_fields):
            return jsonify({
                'success': False,
                'error': 'Missing required fields',
                'required': required_fields
            }), 400
        
        # חיפוש ההודעה
        message = Message.query.filter_by(id=data['message_id']).first()
        if not message:
            return jsonify({
                'success': False,
                'error': 'Message not found'
            }), 404
        
        # עדכון נתוני הניתוח
        analysis = data['analysis']
        message.sentiment = analysis.get('sentiment')
        message.intent = analysis.get('intent')
        message.secondary_intent = analysis.get('secondary_intent')
        message.business_category = analysis.get('business_category')
        message.urgency = analysis.get('urgency')
        message.confidence = analysis.get('confidence')
        
        # שמירת נתונים נוספים ב-JSON
        if 'topics' in analysis:
            message.topics = analysis['topics']
        if 'entities' in analysis:
            message.entities = analysis['entities']
        
        # עדכון קוד הודעה
        if 'message_code' in data:
            message.ticket_id = data['message_code']
        
        # שמירת מידע על עיבוד N8N
        message.message_metadata = message.message_metadata or {}
        message.message_metadata.update({
            'n8n_processed': data.get('n8n_processed', True),
            'n8n_timestamp': data.get('processing_timestamp', datetime.utcnow().isoformat()),
            'n8n_evaluation': data.get('evaluation', {}),
            'message_code': data.get('message_code')
        })
        
        # שמירה למסד הנתונים
        db.session.commit()
        
        # רישום אירוע
        log_sms_event('n8n_analysis_updated', {
            'message_id': message.id,
            'message_code': data.get('message_code'),
            'business_category': analysis.get('business_category'),
            'urgency': analysis.get('urgency')
        })
        
        return jsonify({
            'success': True,
            'message': 'Analysis updated successfully',
            'message_id': message.id,
            'message_code': data.get('message_code')
        })
        
    except Exception as e:
        logger.error(f"Error updating message analysis: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@n8n_bp.route('/leads/create-or-update', methods=['POST'])
def create_or_update_lead_endpoint():
    """
    יצירת או עדכון Lead מ-N8N
    """
    try:
        data = request.get_json()
        
        # וידוא שדות חובה
        required_fields = ['phone_number', 'business_category']
        if not all(field in data for field in required_fields):
            return jsonify({
                'success': False,
                'error': 'Missing required fields',
                'required': required_fields
            }), 400
        
        # חיפוש או יצירת מספר טלפון
        phone_number = data['phone_number']
        phone_obj = PhoneNumber.query.filter_by(number=phone_number).first()
        if not phone_obj:
            phone_obj = PhoneNumber(number=phone_number)
            db.session.add(phone_obj)
            db.session.flush()
        
        # יצירת או עדכון Lead
        lead = Lead.query.filter_by(phone_number_id=phone_obj.id).first()
        if lead:
            # עדכון Lead קיים
            lead.business_category = data.get('business_category', 'general')
            lead.source = data.get('lead_source', 'n8n_automation')
            lead.interest_level = data.get('lead_quality', 3)  # מיפוי לinterest_level
            lead.updated_at = datetime.utcnow()
            
            # עדכון metadata
            lead.custom_fields = lead.custom_fields or {}
            lead.custom_fields.update({
                'n8n_updated': datetime.utcnow().isoformat(),
                'message_code': data.get('message_code'),
                'analysis_data': data.get('analysis_data', {}),
                'urgency': data.get('urgency', 'medium'),
                'follow_up_priority': data.get('follow_up_priority', 3)
            })
            
            action = 'updated'
        else:
            # יצירת Lead חדש
            lead = Lead(
                phone_number_id=phone_obj.id,
                business_category=data.get('business_category', 'general'),
                source=data.get('lead_source', 'n8n_automation'),
                interest_level=data.get('lead_quality', 3),  # מיפוי לinterest_level
                status='new',
                custom_fields={
                    'n8n_created': datetime.utcnow().isoformat(),
                    'message_code': data.get('message_code'),
                    'analysis_data': data.get('analysis_data', {}),
                    'urgency': data.get('urgency', 'medium'),
                    'follow_up_priority': data.get('follow_up_priority', 3)
                }
            )
            db.session.add(lead)
            action = 'created'
        
        # שמירה למסד הנתונים
        db.session.commit()
        
        # רישום אירוע
        log_sms_event('n8n_lead_processed', {
            'lead_id': lead.id,
            'phone_number': phone_number,
            'action': action,
            'business_category': data['business_category'],
            'message_code': data.get('message_code')
        })
        
        return jsonify({
            'success': True,
            'message': f'Lead {action} successfully',
            'lead_id': lead.id,
            'action': action,
            'phone_number': phone_number
        })
        
    except Exception as e:
        logger.error(f"Error creating/updating lead: {str(e)}")
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@n8n_bp.route('/messages/send-response', methods=['POST'])
def send_automated_response():
    """
    שליחת תגובה אוטומטית מ-N8N
    """
    try:
        data = request.get_json()
        
        # וידוא שדות חובה
        required_fields = ['phone_number', 'message_content']
        if not all(field in data for field in required_fields):
            return jsonify({
                'success': False,
                'error': 'Missing required fields',
                'required': required_fields
            }), 400
        
        phone_number = data['phone_number']
        message_content = data['message_content']
        
        # שליחת ההודעה
        result = send_sms(
            phone_number=phone_number,
            message=message_content,
            sender=None  # Use default sender
        )
        
        if result.get('success'):
            # רישום התגובה במסד הנתונים
            try:
                phone_obj = PhoneNumber.query.filter_by(number=phone_number).first()
                if phone_obj:
                    thread = Thread.query.filter_by(phone_number_id=phone_obj.id).first()
                    if thread:
                        # יצירת הודעה יוצאת
                        outbound_message = Message(
                            thread_id=thread.id,
                            sender_id=phone_obj.id,
                            content=message_content,
                            direction='outbound',
                            status='sent',
                            sent_at=datetime.utcnow(),
                            message_metadata={
                                'n8n_generated': True,
                                'response_type': data.get('response_type', 'automated'),
                                'original_message_code': data.get('original_message_code'),
                                'business_category': data.get('business_category', 'general')
                            }
                        )
                        db.session.add(outbound_message)
                        db.session.commit()
                        
                        # רישום אירוע
                        log_sms_event('n8n_response_sent', {
                            'phone_number': phone_number,
                            'message_id': outbound_message.id,
                            'original_message_code': data.get('original_message_code'),
                            'response_type': data.get('response_type', 'automated')
                        })
                        
                        # 🤖 SWARM: Publish n8n_response_sent event
                        try:
                            from services.swarm_event_publisher import swarm_event_publisher
                            swarm_event_publisher.publish_auto_response_sent(
                                message_id=outbound_message.id,
                                response_data={
                                    "content": message_content,
                                    "direction": "outbound",
                                    "recipient_phone": phone_number,
                                    "source": "n8n",
                                    "response_type": data.get('response_type', 'automated'),
                                    "business_category": data.get('business_category', 'general')
                                }
                            )
                        except Exception as e:
                            logger.warning(f"Failed to publish swarm event for N8N response: {str(e)}")
                        
            except Exception as db_error:
                logger.warning(f"Error saving response to database: {str(db_error)}")
                # ממשיכים גם אם נכשל השמירה למסד הנתונים
        
        return jsonify({
            'success': result.get('success', False),
            'message': result.get('message', 'Response sent'),
            'phone_number': phone_number,
            'sms_result': result
        })
        
    except Exception as e:
        logger.error(f"Error sending automated response: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@n8n_bp.route('/webhook/test', methods=['POST'])
def test_webhook_endpoint():
    """
    נקודת קצה לבדיקת הWebhook של N8N
    """
    try:
        data = request.get_json()
        
        # רישום הבדיקה
        log_sms_event('n8n_webhook_test', {
            'data': data,
            'timestamp': datetime.utcnow().isoformat(),
            'source': 'n8n_test'
        })
        
        return jsonify({
            'success': True,
            'message': 'Webhook test successful',
            'received_data': data,
            'timestamp': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error in webhook test: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@n8n_bp.route('/messages/trigger-analysis', methods=['POST'])
def trigger_message_analysis():
    """
    טריגר לשליחת הודעה ל-N8N לניתוח
    """
    try:
        data = request.get_json()
        
        # וידוא שדות חובה
        required_fields = ['message_id']
        if not all(field in data for field in required_fields):
            return jsonify({
                'success': False,
                'error': 'Missing required fields',
                'required': required_fields
            }), 400
        
        # חיפוש ההודעה
        message = Message.query.filter_by(id=data['message_id']).first()
        if not message:
            return jsonify({
                'success': False,
                'error': 'Message not found'
            }), 404
        
        # הכנת נתונים לשליחה ל-N8N
        webhook_data = {
            'message_id': message.id,
            'phone_number': message.sender.number,
            'message_content': message.content,
            'direction': message.direction,
            'timestamp': message.sent_at.isoformat(),
            'thread_id': message.thread_id,
            'sender_id': message.sender_id,
            'existing_analysis': {
                'sentiment': message.sentiment,
                'intent': message.intent,
                'secondary_intent': message.secondary_intent,
                'business_category': message.business_category,
                'urgency': message.urgency,
                'confidence': message.confidence,
                'topics': message.topics,
                'entities': message.entities
            }
        }
        
        # שליחה ל-N8N
        result = forward_event_to_webhook('message_analysis_request', webhook_data)
        
        return jsonify({
            'success': result.get('success', False),
            'message': 'Analysis request sent to N8N',
            'webhook_result': result
        })
        
    except Exception as e:
        logger.error(f"Error triggering analysis: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@n8n_bp.route('/status', methods=['GET'])
def get_n8n_status():
    """
    בדיקת סטטוס האינטגרציה עם N8N
    """
    try:
        # בדיקת הגדרות webhook
        from services.integration_service import get_webhooks
        webhooks = get_webhooks()
        
        n8n_webhooks = {k: v for k, v in webhooks.items() if 'n8n' in k.lower()}
        
        return jsonify({
            'success': True,
            'n8n_webhooks': n8n_webhooks,
            'webhook_count': len(n8n_webhooks),
            'system_time': datetime.utcnow().isoformat(),
            'endpoints': {
                'update_analysis': '/api/n8n/messages/update-analysis',
                'create_lead': '/api/n8n/leads/create-or-update',
                'send_response': '/api/n8n/messages/send-response',
                'trigger_analysis': '/api/n8n/messages/trigger-analysis',
                'test_webhook': '/api/n8n/webhook/test'
            }
        })
        
    except Exception as e:
        logger.error(f"Error getting N8N status: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def register_n8n_routes(app):
    """
    רישום routes של N8N באפליקציה
    """
    app.register_blueprint(n8n_bp)
    logger.info("N8N integration routes registered")