"""
נקודות קצה משופרות לאינטגרציה עם שירותי SMS

קובץ זה מכיל את כל נקודות הקצה הנדרשות לקבלת וטיפול בהודעות SMS
המגיעות מכל מקור שהוא: SMS4FREE, שרת גישור משופר, וכד'
"""

import os
import json
import logging
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app
from werkzeug.security import check_password_hash
from functools import wraps

from models import ApiKey
from services.message_service import process_incoming_message

# הגדרת לוגר
logger = logging.getLogger(__name__)

# יצירת Blueprint
integration_endpoints = Blueprint('integration', __name__)

def require_api_key(permission=None):
    """
    Decorator to require API key authentication for routes
    
    Args:
        permission (str, optional): Required permission (e.g., 'receive_sms')
    """
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            auth_header = request.headers.get('Authorization', '')
            
            api_key = None
            if auth_header.startswith('Bearer '):
                api_key = auth_header.replace('Bearer ', '')
            
            # אימות מפתח ה-API
            if not api_key:
                logger.warning("ניסיון גישה ללא מפתח API - %s", request.path)
                return jsonify({
                    'status': 'error',
                    'message': 'API key required'
                }), 401
            
            # בדיקה אם המפתח קיים ותקף
            valid_key = ApiKey.query.filter_by(key=api_key, active=True).first()
            if not valid_key:
                logger.warning("ניסיון גישה עם מפתח API לא תקף - %s", request.path)
                return jsonify({
                    'status': 'error',
                    'message': 'Invalid or expired API key'
                }), 401
            
            # בדיקת הרשאות אם נדרש
            if permission and not getattr(valid_key, permission, False):
                logger.warning("ניסיון גישה ללא הרשאה מתאימה (%s) - %s", permission, request.path)
                return jsonify({
                    'status': 'error',
                    'message': f'Missing required permission: {permission}'
                }), 403
            
            # שמירת מפתח ה-API ברקע לשימוש בפונקציה
            request.api_key = valid_key
            return f(*args, **kwargs)
            
        return decorated_function
    
    return decorator

@integration_endpoints.route('/receive-message', methods=['POST'])
@require_api_key(permission='receive_sms')
def receive_external_message():
    """
    נקודת קצה מאובטחת לקבלת הודעות SMS חיצוניות
    
    מקבלת הודעות מהשרת המשופר (או כל מקור אחר) ומוסיפה אותן למערכת
    
    צפוי לקבל JSON עם המבנה:
    {
        "phone_number": "05xxxxxxxx",
        "message_content": "תוכן ההודעה",
        "source": "מקור ההודעה (למשל: sms4free_bridge)",
        "metadata": {
            "webhook_timestamp": "2025-05-22T14:30:00",
            "message_id": 123,
            ... מידע נוסף ...
        }
    }
    """
    try:
        data = request.get_json()
        if not data:
            logger.warning("התקבלה בקשה ללא תוכן JSON")
            return jsonify({
                'status': 'error',
                'message': 'JSON data required'
            }), 400
        
        # בדיקת שדות חובה
        phone_number = data.get('phone_number')
        message_content = data.get('message_content')
        source = data.get('source', 'external-api')
        metadata = data.get('metadata', {})
        
        if not phone_number or not message_content:
            logger.warning("חסרים שדות חובה בבקשת קבלת הודעה")
            return jsonify({
                'status': 'error',
                'message': 'Missing required fields: phone_number, message_content'
            }), 400
        
        # לוג וטיפול בהודעה
        logger.info(f"התקבלה הודעה חיצונית ממקור: {source}, מספר: {phone_number}")
        
        # טיפול בהודעה באמצעות שירות ההודעות
        message = process_incoming_message(
            sender=phone_number,
            content=message_content,
            source=source,
            metadata=metadata
        )
        
        return jsonify({
            'status': 'success',
            'message': 'Message received and processed successfully',
            'message_id': message.id if message else None,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"שגיאה בטיפול בהודעה חיצונית: {str(e)}", exc_info=True)
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@integration_endpoints.route('/webhooks/sms4free/direct', methods=['GET', 'POST'])
def sms4free_direct_webhook():
    """
    נקודת קצה ישירה עבור webhook של SMS4FREE
    
    מיועדת לקבל הודעות ישירות מ-SMS4FREE ללא צורך באימות API key
    עובדת גם בבקשות GET לבדיקת נגישות הנקודה
    """
    if request.method == 'GET':
        # מענה לבקשות GET (בדיקת זמינות)
        return jsonify({
            "status": "ok",
            "message": "SMS4FREE direct webhook endpoint is accessible",
            "timestamp": datetime.now().isoformat()
        })
    
    elif request.method == 'POST':
        # תיעוד מלא של הבקשה הנכנסת
        content_type = request.headers.get('Content-Type', '')
        request_data = None
        
        try:
            if 'application/json' in content_type:
                request_data = request.get_json(silent=True) or {}
            else:
                # ניסיון לפרש נתוני טופס או נתונים אחרים
                request_data = request.form.to_dict() or {}
                if not request_data and request.data:
                    try:
                        # ניסיון לפרש כ-JSON
                        request_data = json.loads(request.data.decode('utf-8'))
                    except:
                        # אם לא JSON, ניסיון לפרש כפרמטרים
                        request_data = {}
                        for key, value in request.args.items():
                            request_data[key] = value
                        
                        if request.data:
                            try:
                                from urllib.parse import parse_qs
                                form_data = parse_qs(request.data.decode('utf-8'))
                                for key, values in form_data.items():
                                    request_data[key] = values[0] if len(values) == 1 else values
                            except:
                                # שמירת הנתונים הגולמיים אם לא מצליחים לפרש בצורה אחרת
                                request_data['raw_data'] = request.data.decode('utf-8', errors='ignore')
            
            # לוג של כל הבקשה
            logger.info(f"התקבלה בקשת webhook מ-SMS4FREE - סוג תוכן: {content_type}")
            logger.debug(f"תוכן הבקשה: {request_data}")
            
            # חילוץ המידע הרלוונטי (סבלני לכל הפורמטים האפשריים)
            sender = request_data.get('sender') or request_data.get('from') or request_data.get('phoneNumber')
            message = request_data.get('msg') or request_data.get('message') or request_data.get('text')
            
            if not sender or not message:
                logger.warning(f"לא נמצאו שדות חובה בבקשת webhook: {request_data}")
                return jsonify({
                    "status": "error",
                    "message": "Missing required fields: sender/from and msg/message/text",
                    "received_data": request_data
                }), 400
            
            # טיפול בהודעה
            logger.info(f"מטפל בהודעת SMS4FREE מאת {sender}: {message[:50]}...")
            process_result = process_incoming_message(
                sender=sender,
                content=message,
                source="sms4free_webhook",
                metadata={
                    'webhook_timestamp': datetime.now().isoformat(),
                    'raw_data': request_data
                }
            )
            
            # מענה מוצלח
            return jsonify({
                "status": "success",
                "message": "Webhook received and processed successfully",
                "timestamp": datetime.now().isoformat()
            })
            
        except Exception as e:
            logger.error(f"שגיאה בטיפול בבקשת webhook מ-SMS4FREE: {str(e)}", exc_info=True)
            return jsonify({
                "status": "error",
                "message": f"Error processing webhook: {str(e)}",
                "timestamp": datetime.now().isoformat()
            }), 500

def register_integration_endpoints(app):
    """
    רישום נקודות הקצה של האינטגרציה לאפליקציה
    """
    app.register_blueprint(integration_endpoints, url_prefix='/api/external')
    
    # רישום ישיר של webhook - ללא תחילית נתיב
    app.add_url_rule('/webhooks/sms4free/direct', 
                    view_func=sms4free_direct_webhook,
                    methods=['GET', 'POST'])
    app.add_url_rule('/sms4free', 
                    view_func=sms4free_direct_webhook,
                    methods=['GET', 'POST'])
    app.add_url_rule('/sms', 
                    view_func=sms4free_direct_webhook,
                    methods=['GET', 'POST'])