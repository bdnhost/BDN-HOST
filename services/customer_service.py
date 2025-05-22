from flask import jsonify, request
from datetime import datetime
import logging

from models import Customer, PhoneNumber
from app import db

logger = logging.getLogger(__name__)

def get_customer_by_id(customer_id):
    """מחזיר לקוח לפי מזהה"""
    return Customer.query.get_or_404(customer_id)

def update_customer(customer_id, data):
    """עדכון פרטי לקוח"""
    customer = get_customer_by_id(customer_id)
    # עדכון שדות בסיסיים
    customer.name = data.get('name', customer.name)
    customer.email = data.get('email', customer.email)
    customer.business_category = data.get('business_category', customer.business_category)
    customer.customer_type = data.get('customer_type', customer.customer_type)
    customer.company_name = data.get('company_name', customer.company_name)
    customer.address = data.get('address', customer.address)
    customer.notes = data.get('notes', customer.notes)
    customer.updated_at = datetime.utcnow()
    db.session.commit()
    return customer

def update_customer_preferences(customer_id, preferences):
    """עדכון העדפות לקוח"""
    customer = get_customer_by_id(customer_id)
    if 'language_preference' in preferences:
        customer.language_preference = preferences['language_preference']
    if 'notification_preferences' in preferences:
        customer.notification_preferences = preferences['notification_preferences']
    customer.updated_at = datetime.utcnow()
    db.session.commit()
    return customer

def add_customer_tag(customer_id, tag):
    """הוספת תגית ללקוח"""
    customer = get_customer_by_id(customer_id)
    if not customer.tags:
        customer.tags = []
    if tag not in customer.tags:
        customer.tags.append(tag)
        customer.updated_at = datetime.utcnow()
        db.session.commit()
    return customer

def remove_customer_tag(customer_id, tag):
    """הסרת תגית מלקוח"""
    customer = get_customer_by_id(customer_id)
    if customer.tags and tag in customer.tags:
        customer.tags.remove(tag)
        customer.updated_at = datetime.utcnow()
        db.session.commit()
    return customer

def delete_customer(customer_id):
    """מחיקת לקוח"""
    customer = get_customer_by_id(customer_id)
    db.session.delete(customer)
    db.session.commit()
    return True

def register_customer_apis(app):
    """רישום נתיבי API עבור ניהול לקוחות"""
    
    @app.route('/api/customers/<int:customer_id>/toggle_status', methods=['POST'])
    def toggle_customer_status(customer_id):
        """שינוי סטטוס לקוח בין פעיל / לא פעיל / לשעבר"""
        try:
            customer = Customer.query.get_or_404(customer_id)
            
            # מעבר בין סטטוסים במחזוריות: פעיל -> לא פעיל -> לשעבר -> פעיל
            if customer.status == 'active':
                customer.status = 'inactive'
                status_message = 'הלקוח סומן כלא פעיל'
            elif customer.status == 'inactive':
                customer.status = 'former'
                status_message = 'הלקוח סומן כלקוח לשעבר'
            else:
                customer.status = 'active'
                status_message = 'הלקוח סומן כפעיל'
            
            # עדכון זמן השינוי
            customer.updated_at = datetime.utcnow()
            
            db.session.commit()
            return jsonify({'status': 'success', 'message': status_message, 'new_status': customer.status})
        except Exception as e:
            logger.error(f"שגיאה בשינוי סטטוס לקוח: {str(e)}", exc_info=True)
            return jsonify({'status': 'error', 'message': str(e)}), 500