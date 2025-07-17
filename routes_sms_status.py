"""
SMS Status Webhook Routes
הרוטים לקבלת סטטוסים של הודעות יוצאות מ-SMS4FREE
"""
from flask import Blueprint, request, jsonify
from models import db, Message, Response
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

sms_status_bp = Blueprint('sms_status', __name__)

@sms_status_bp.route('/sms/status', methods=['GET', 'POST'])
def sms_status_webhook():
    """
    Webhook לקבלת סטטוסים של הודעות יוצאות מ-SMS4FREE
    
    Parameters:
    - to: הנמען
    - status: הסטטוס של ההודעה
    
    Status codes:
    1 - הגיע ליעד
    5 - לא הגיע ליעד  
    6 - מספר כשר
    """
    try:
        # Get parameters from URL or form data
        recipient = request.args.get('to') or request.form.get('to')
        status = request.args.get('status') or request.form.get('status')
        
        logger.info(f"SMS Status Webhook - Recipient: {recipient}, Status: {status}")
        
        if not recipient or not status:
            logger.warning("Missing required parameters: to or status")
            return jsonify({'error': 'Missing required parameters'}), 400
        
        # Convert status to integer
        try:
            status_code = int(status)
        except ValueError:
            logger.warning(f"Invalid status code: {status}")
            return jsonify({'error': 'Invalid status code'}), 400
        
        # Status descriptions
        status_descriptions = {
            1: 'הגיע ליעד',
            5: 'לא הגיע ליעד',
            6: 'מספר כשר'
        }
        
        status_description = status_descriptions.get(status_code, f'Unknown status: {status_code}')
        
        # Format phone number for search
        search_number = recipient
        if search_number.startswith('972'):
            search_number = '0' + search_number[3:]
        
        # Find the most recent outbound message to this recipient
        from models import PhoneNumber
        phone_number = PhoneNumber.query.filter_by(number=search_number).first()
        
        if phone_number:
            # Find the most recent outbound message
            recent_message = Message.query.filter_by(
                sender_id=phone_number.id,
                direction='outbound'
            ).order_by(Message.sent_at.desc()).first()
            
            if recent_message:
                # Update message status
                recent_message.delivery_status = status_description
                recent_message.delivery_confirmed_at = datetime.utcnow()
                
                # Also update the response record if exists
                response = Response.query.filter_by(message_id=recent_message.id).first()
                if response:
                    if status_code == 1:
                        response.status = 'delivered'
                    elif status_code == 5:
                        response.status = 'failed'
                    elif status_code == 6:
                        response.status = 'valid_number'
                    
                    response.delivery_confirmed_at = datetime.utcnow()
                
                db.session.commit()
                
                logger.info(f"Updated message {recent_message.id} status to: {status_description}")
            else:
                logger.warning(f"No recent outbound message found for {search_number}")
        else:
            logger.warning(f"Phone number {search_number} not found in database")
        
        # Log the status update
        logger.info(f"SMS Status Update - Recipient: {recipient}, Status: {status_code} ({status_description})")
        
        return jsonify({
            'status': 'success',
            'message': 'Status updated successfully',
            'recipient': recipient,
            'status_code': status_code,
            'status_description': status_description
        })
        
    except Exception as e:
        logger.error(f"Error processing SMS status webhook: {str(e)}", exc_info=True)
        return jsonify({'error': 'Internal server error'}), 500

@sms_status_bp.route('/sms/status/test', methods=['GET'])
def test_sms_status():
    """Test endpoint for SMS status webhook"""
    return jsonify({
        'message': 'SMS Status Webhook is working',
        'endpoint': '/sms/status',
        'supported_methods': ['GET', 'POST'],
        'parameters': {
            'to': 'recipient phone number',
            'status': 'status code (1=delivered, 5=failed, 6=valid_number)'
        }
    })

def register_sms_status_routes(app):
    """Register SMS status routes with the Flask app"""
    app.register_blueprint(sms_status_bp)
    logger.info("SMS status routes registered successfully")