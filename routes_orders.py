"""
Routes for Orders functionality including SMS, print, and approval features
"""
import logging
from datetime import datetime
from flask import Blueprint, request, jsonify, flash, redirect, url_for
from models import db, Order, Customer, PhoneNumber
# OrderService not available - using direct database operations
from services.sms_service import send_sms
from datetime import datetime
import pytz

def get_current_local_time():
    """Get current time in Israel timezone"""
    israel_tz = pytz.timezone('Asia/Jerusalem')
    return datetime.now(israel_tz)
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

orders_bp = Blueprint('orders', __name__)

@orders_bp.route('/orders/<int:order_id>/send-sms', methods=['POST'])
def send_order_sms(order_id):
    """Send order details to customer via SMS"""
    try:
        order = Order.query.get_or_404(order_id)
        
        # Get customer phone number
        if not order.customer:
            return jsonify({
                'success': False,
                'message': 'לא נמצא לקוח עבור הזמנה זו'
            }), 400
            
        # Get phone number from customer relationship
        customer = order.customer
        phone_number = None
        
        if hasattr(customer, 'phone_number_id') and customer.phone_number_id:
            phone_obj = PhoneNumber.query.get(customer.phone_number_id)
            if phone_obj:
                phone_number = phone_obj.number
        elif hasattr(customer, 'phone') and customer.phone:
            phone_number = customer.phone
            
        if not phone_number:
            return jsonify({
                'success': False,
                'message': 'לא נמצא מספר טלפון עבור הלקוח'
            }), 400
            
        # Prepare SMS message
        message = f"""שלום {customer.name}!

הזמנתך #{order.order_number} מוכנה 📋

💰 סה"כ: {order.total_amount:,.0f} ₪
📅 תאריך הזמנה: {order.created_at.strftime('%d/%m/%Y')}
📊 סטטוס: {"מאושרת" if order.status == 'approved' else order.status}

פרטי ההזמנה:"""
        
        # Add order items
        for item in order.items:
            message += f"\n• {item.product_name} - {item.quantity} יח' - {item.total_price:,.0f} ₪"
            
        message += f"""

👀 לצפיה מלאה בהזמנה:
{os.environ.get('APP_BASE_URL', 'https://sms4bizz.top')}/orders/{order.id}/view

תודה על הזמנתך! 😊

SMS4BIZZ"""
        
        # Send SMS
        result = send_sms(phone_number, message)
        
        if result.get('success'):
            # Log the SMS send
            logger.info(f"Order SMS sent successfully to {phone_number} for order {order.order_number}")
            
            # Update order with SMS sent timestamp
            order.last_sms_sent = get_current_local_time()
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': 'ההזמנה נשלחה בהצלחה ללקוח'
            })
        else:
            logger.error(f"Failed to send order SMS: {result.get('error', 'Unknown error')}")
            return jsonify({
                'success': False,
                'message': f'שגיאה בשליחת SMS: {result.get("error", "שגיאה לא ידועה")}'
            }), 500
            
    except Exception as e:
        logger.error(f"Error sending order SMS: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'message': f'שגיאה בשליחת ההזמנה: {str(e)}'
        }), 500

@orders_bp.route('/orders/<int:order_id>/approve', methods=['POST'])
def approve_order(order_id):
    """Approve an order"""
    try:
        order = Order.query.get_or_404(order_id)
        
        # Update order status
        order.status = 'approved'
        order.approved_at = get_current_local_time()
        order.updated_at = get_current_local_time()
        
        # Add approval note
        if order.notes:
            order.notes += f"\n\nאושר ב-{get_current_local_time().strftime('%d/%m/%Y %H:%M')}"
        else:
            order.notes = f"אושר ב-{get_current_local_time().strftime('%d/%m/%Y %H:%M')}"
            
        db.session.commit()
        
        logger.info(f"Order {order.order_number} approved successfully")
        
        # Send approval SMS to customer
        try:
            customer = order.customer
            phone_number = None
            
            if hasattr(customer, 'phone_number_id') and customer.phone_number_id:
                phone_obj = PhoneNumber.query.get(customer.phone_number_id)
                if phone_obj:
                    phone_number = phone_obj.number
            elif hasattr(customer, 'phone') and customer.phone:
                phone_number = customer.phone
                
            if phone_number:
                approval_message = f"""שלום {customer.name}!

הזמנתך #{order.order_number} אושרה בהצלחה! ✅

💰 סה"כ: {order.total_amount:,.0f} ₪
📅 תאריך אישור: {order.approved_at.strftime('%d/%m/%Y %H:%M')}

ההזמנה תועבר לטיפול והכנה.
תקבל עדכון נוסף בהקדם.

תודה על אמונך! 😊

SMS4BIZZ"""
                
                send_sms(phone_number, approval_message)
                logger.info(f"Approval SMS sent to {phone_number} for order {order.order_number}")
        except Exception as sms_error:
            logger.error(f"Error sending approval SMS: {str(sms_error)}")
            # Don't fail the approval if SMS fails
            
        return jsonify({
            'success': True,
            'message': 'ההזמנה אושרה בהצלחה'
        })
        
    except Exception as e:
        logger.error(f"Error approving order: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'message': f'שגיאה באישור ההזמנה: {str(e)}'
        }), 500

@orders_bp.route('/orders/<int:order_id>/reject', methods=['POST'])
def reject_order(order_id):
    """Reject an order"""
    try:
        order = Order.query.get_or_404(order_id)
        data = request.get_json() or {}
        rejection_reason = data.get('reason', '')
        
        # Update order status
        order.status = 'rejected'
        order.rejected_at = get_current_local_time()
        order.updated_at = get_current_local_time()
        
        # Add rejection note
        rejection_note = f"נדחה ב-{get_current_local_time().strftime('%d/%m/%Y %H:%M')}"
        if rejection_reason:
            rejection_note += f"\nסיבה: {rejection_reason}"
            
        if order.notes:
            order.notes += f"\n\n{rejection_note}"
        else:
            order.notes = rejection_note
            
        db.session.commit()
        
        logger.info(f"Order {order.order_number} rejected successfully. Reason: {rejection_reason}")
        
        # Send rejection SMS to customer
        try:
            customer = order.customer
            phone_number = None
            
            if hasattr(customer, 'phone_number_id') and customer.phone_number_id:
                phone_obj = PhoneNumber.query.get(customer.phone_number_id)
                if phone_obj:
                    phone_number = phone_obj.number
            elif hasattr(customer, 'phone') and customer.phone:
                phone_number = customer.phone
                
            if phone_number:
                rejection_message = f"""שלום {customer.name},

לצערנו, הזמנתך #{order.order_number} לא יכולה להתקבל כרגע. ❌

📅 תאריך: {order.rejected_at.strftime('%d/%m/%Y %H:%M')}"""
                
                if rejection_reason:
                    rejection_message += f"\n💬 סיבה: {rejection_reason}"
                    
                rejection_message += f"""

אנו מצטערים על אי הנוחות.
צור קשר איתנו לפרטים נוספים או הזמנה חלופית.

תודה על הפנייה! 🙏

SMS4BIZZ"""
                
                send_sms(phone_number, rejection_message)
                logger.info(f"Rejection SMS sent to {phone_number} for order {order.order_number}")
        except Exception as sms_error:
            logger.error(f"Error sending rejection SMS: {str(sms_error)}")
            # Don't fail the rejection if SMS fails
            
        return jsonify({
            'success': True,
            'message': 'ההזמנה נדחתה בהצלחה'
        })
        
    except Exception as e:
        logger.error(f"Error rejecting order: {str(e)}", exc_info=True)
        return jsonify({
            'success': False,
            'message': f'שגיאה בדחיית ההזמנה: {str(e)}'
        }), 500

@orders_bp.route('/orders/<int:order_id>/view')
def view_order_public(order_id):
    """Public view for order (for customer access via SMS link)"""
    try:
        order = Order.query.get_or_404(order_id)
        
        # Return a clean, customer-friendly view without admin navigation
        from flask import render_template
        return render_template('orders/customer_view.html', order=order)
        
    except Exception as e:
        logger.error(f"Error viewing order publicly: {str(e)}", exc_info=True)
        return f"שגיאה בצפיה בהזמנה: {str(e)}", 500