import logging
import json
import os
from flask import request, jsonify, Blueprint, current_app, render_template
from datetime import datetime

from models import db, Lead, PhoneNumber, Setting
from services.sms_service import send_sms
from config import Config

logger = logging.getLogger(__name__)

# יצירת Blueprint לנתיבי האינטגרציה עם דפי נחיתה
landing_bp = Blueprint('landing_pages', __name__, url_prefix='/api/landing-pages')


@landing_bp.route('/<int:page_id>/submit', methods=['POST'])
def submit_landing_page_form(page_id):
    """
    נתיב לשליחת טופס מדף נחיתה ספציפי
    
    מקבל את נתוני הטופס מדף נחיתה ומוסיף אותם כליד חדש במערכת
    """
    try:
        # קבלת הנתונים מהבקשה
        data = request.form if request.form else request.json
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'לא התקבלו נתונים'
            }), 400
        
        # בדיקת השדות הנדרשים
        if not data.get('name') or not data.get('phone'):
            return jsonify({
                'success': False,
                'message': 'שם ומספר טלפון הם שדות חובה'
            }), 400
        
        # הוספת תחילית מספר טלפון (כמו 0) אם צריך
        phone_number = data.get('phone')
        if phone_number.startswith('+'):
            phone_number = phone_number[1:]
        if not phone_number.startswith('0') and not phone_number.startswith('972'):
            phone_number = '0' + phone_number
        
        # בדיקה אם מספר הטלפון כבר קיים
        phone = PhoneNumber.query.filter_by(number=phone_number).first()
        
        # אם מספר הטלפון לא קיים, צור אחד חדש
        if not phone:
            phone = PhoneNumber(number=phone_number)
            db.session.add(phone)
            db.session.commit()
        
        # בדיקה אם הליד כבר קיים
        existing_lead = Lead.query.filter_by(phone_number_id=phone.id).first()
        
        if existing_lead:
            # עדכון ליד קיים
            existing_lead.name = data.get('name')
            existing_lead.email = data.get('email', existing_lead.email)
            existing_lead.business_category = data.get('business_category', existing_lead.business_category)
            existing_lead.updated_at = datetime.utcnow()
            existing_lead.status = 'new'  # לעדכן את הסטטוס ל'חדש' כי הליד יצר פנייה חדשה
            
            # הוספת מידע נוסף לשדה ההערות
            source_info = f"\n\n--- פנייה חדשה מדף נחיתה ({datetime.utcnow().strftime('%Y-%m-%d %H:%M')}) ---\n"
            if data.get('source'):
                source_info += f"\nמקור: {data.get('source')}"
            if data.get('message'):
                source_info += f"\nהודעה: {data.get('message')}"
            
            existing_lead.notes = (existing_lead.notes or '') + source_info
            
            db.session.commit()
            lead = existing_lead
        else:
            # יצירת ליד חדש
            lead = Lead(
                name=data.get('name'),
                email=data.get('email'),
                phone_number_id=phone.id,
                business_category=data.get('business_category', 'general'),
                status='new',
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            # הוספת מידע מהטופס להערות
            source_info = f"--- פנייה מדף נחיתה ({datetime.utcnow().strftime('%Y-%m-%d %H:%M')}) ---\n"
            if data.get('source'):
                source_info += f"\nמקור: {data.get('source')}"
            if data.get('message'):
                source_info += f"\nהודעה: {data.get('message')}"
            
            lead.notes = source_info
            
            db.session.add(lead)
            db.session.commit()
        
        # רשום הצלחה בלוג
        logger.info(f"Landing page form submitted successfully - Lead ID: {lead.id}, Phone: {phone_number}, Name: {data.get('name')}")
        
        return jsonify({
            'success': True,
            'message': 'הפנייה התקבלה בהצלחה! נחזור אליך בקרוב.',
            'lead_id': lead.id
        }), 200
        
    except Exception as e:
        logger.error(f"Error processing landing page form: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'שגיאה בעיבוד הטופס. נסו שוב מאוחר יותר.'
        }), 500


@landing_bp.route('/lead', methods=['POST'])
def receive_landing_lead():
    """
    נתיב לקבלת לידים מטפסים בדפי נחיתה
    
    מקבל את נתוני הטופס בפורמט JSON ומוסיף אותם כליד חדש במערכת
    """
    try:
        # קבלת הנתונים מהבקשה
        data = request.form if request.form else request.json
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'לא התקבלו נתונים'
            }), 400
        
        # בדיקת את השדות הנדרשים
        if not data.get('name') or not data.get('phone'):
            return jsonify({
                'success': False,
                'message': 'שם ומספר טלפון הם שדות חובה'
            }), 400
        
        # הוספת תחילית מספר טלפון (כמו 0) אם צריך
        phone_number = data.get('phone')
        if phone_number.startswith('+'):
            phone_number = phone_number[1:]
        if not phone_number.startswith('0') and not phone_number.startswith('972'):
            phone_number = '0' + phone_number
        
        # בדיקה אם מספר הטלפון כבר קיים
        phone = PhoneNumber.query.filter_by(number=phone_number).first()
        
        # אם מספר הטלפון לא קיים, צור אחד חדש
        if not phone:
            phone = PhoneNumber(number=phone_number)
            db.session.add(phone)
            db.session.commit()
        
        # בדיקה אם הליד כבר קיים
        existing_lead = Lead.query.filter_by(phone_number_id=phone.id).first()
        
        if existing_lead:
            # עדכון ליד קיים
            existing_lead.name = data.get('name')
            existing_lead.email = data.get('email', existing_lead.email)
            existing_lead.business_category = data.get('business_category', existing_lead.business_category)
            existing_lead.updated_at = datetime.utcnow()
            existing_lead.status = 'new'  # לעדכן את הסטטוס ל'חדש' כי הליד יצר פנייה חדשה
            
            # הוספת מידע נוסף לשדה ההערות
            source_info = f"\n\n--- פנייה חדשה מדף נחיתה ({datetime.utcnow().strftime('%Y-%m-%d %H:%M')}) ---\n"
            if data.get('source'):
                source_info += f"\nמקור: {data.get('source')}"
            if data.get('message'):
                source_info += f"\nהודעה: {data.get('message')}"
            if data.get('additional_fields'):
                source_info += f"\nנתונים נוספים: {data.get('additional_fields')}"
            
            existing_lead.notes = existing_lead.notes + source_info if existing_lead.notes else source_info
            
            db.session.commit()
            
            lead_id = existing_lead.id
            logger.info(f"Updated existing lead from landing page: ID {lead_id}, Name: {data.get('name')}, Phone: {phone}")
            
            # Send notification for updated lead
            try:
                from services.notification_service import notify_lead_update, get_lead_notification_data
                lead_notification_data = get_lead_notification_data(existing_lead)
                notify_lead_update(lead_notification_data)
                logger.info(f"Sent notification for updated lead #{lead_id} from landing page")
            except Exception as e:
                logger.error(f"Error sending notification for updated lead: {str(e)}")
                # Don't fail the whole request just because notifications failed
            
        else:
            # יצירת ליד חדש
            # הכנה של ההערות
            notes = ""
            if data.get('source'):
                notes += f"\nמקור: {data.get('source')}"
            if data.get('message'):
                notes += f"\nהודעה: {data.get('message')}"
            if data.get('additional_fields'):
                notes += f"\nנתונים נוספים: {data.get('additional_fields')}"
            
            # יצירת הליד החדש
            new_lead = Lead(
                name=data.get('name'),
                phone_number_id=phone.id,
                email=data.get('email', ''),
                business_category=data.get('business_category', 'real_estate'),  # קטגוריית ברירת מחדל
                source="landing_page",  # סימון שהליד הגיע מדף נחיתה
                status="new",
                notes=notes
            )
            
            db.session.add(new_lead)
            db.session.commit()
            
            lead_id = new_lead.id
            logger.info(f"Created new lead from landing page: ID {lead_id}, Name: {data.get('name')}, Phone: {phone_number}")
            
            # Send notification for new lead
            try:
                from services.notification_service import notify_new_lead, get_lead_notification_data
                lead_notification_data = get_lead_notification_data(new_lead)
                notify_new_lead(lead_notification_data)
                logger.info(f"Sent notification for new lead #{lead_id} from landing page")
            except Exception as e:
                logger.error(f"Error sending notification for new lead: {str(e)}")
                # Don't fail the whole request just because notifications failed
        
        # בדיקה אם צריך לשלוח SMS אוטומטי
        if data.get('send_sms', False):
            try:
                from services.sms_service import send_sms
                message = data.get('sms_template', 'תודה שפנית אלינו. ניצור עמך קשר בהקדם!')
                
                # להחליף תגיות בשם הלקוח
                message = message.replace('{{name}}', data.get('name'))
                
                # שליחת ההודעה
                sms_result = send_sms(phone_number, message)
                logger.info(f"Sent auto-confirmation SMS to lead: {phone_number}, Result: {sms_result}")
            except Exception as e:
                logger.error(f"Error sending confirmation SMS: {str(e)}")
        
        # החזרת תשובה חיובית
        response_data = {
            'success': True,
            'message': 'פנייתך התקבלה בהצלחה!',
            'lead_id': lead_id
        }
        
        # הוספת URL להפנייה אם קיים
        if data.get('redirect_url'):
            response_data['redirect_url'] = data.get('redirect_url')
        
        return jsonify(response_data), 201
        
    except Exception as e:
        logger.error(f"Error processing landing page lead: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'message': f'אירעה שגיאה בעיבוד הפנייה'
        }), 500


# יש להוסיף פונקציה זו ל-main.py
def register_landing_routes(app):
    app.register_blueprint(landing_bp)
