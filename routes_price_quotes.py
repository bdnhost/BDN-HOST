"""
Routes for Price Quote Management - נתיבי ניהול הצעות מחיר

קובץ זה מכיל את כל הנתיבים הקשורים לניהול הצעות מחיר:
1. צפיה בהצעת מחיר
2. אישור הצעת מחיר  
3. דחיית הצעת מחיר
4. ניהול הצעות מחיר במערכת
"""

from flask import render_template, request, redirect, url_for, flash, jsonify, abort
from datetime import datetime
import logging

from models import PriceQuote, SMSQuoteItem, db
from services.price_quote_service import PriceQuoteService
from services.sms_service import send_sms

logger = logging.getLogger(__name__)


def register_price_quote_routes(app):
    """Register all price quote related routes"""
    
    quote_service = PriceQuoteService()
    
    @app.route('/quote/<quote_id>')
    def view_price_quote(quote_id):
        """
        צפיה בהצעת מחיר
        
        Args:
            quote_id: מזהה הצעת המחיר
        """
        try:
            # איתור הצעת המחיר
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                logger.error(f"Quote not found: {quote_id}")
                return jsonify({
                    'status': 'not_found',
                    'message': f'Path quote/{quote_id} not found',
                    'timestamp': datetime.utcnow().isoformat()
                }), 404
            
            # סימון הצעת המחיר כנצפתה
            try:
                quote_service.mark_quote_viewed(quote_id)
            except Exception as e:
                logger.error(f"Error marking quote as viewed: {str(e)}")
            
            # בדיקת תוקף
            is_expired = False
            try:
                is_expired = quote.is_expired()
                if is_expired:
                    quote.status = 'expired'
                    db.session.commit()
            except Exception as e:
                logger.error(f"Error checking expiration: {str(e)}")
                db.session.rollback()
            
            # פריטי הצעת המחיר
            quote_items = []
            try:
                for item in quote.sms_quote_items:
                    quote_items.append({
                        'name': item.name,
                        'description': item.description,
                        'quantity': item.quantity,
                        'unit_price': item.unit_price,
                        'total_price': item.total_price
                    })
            except Exception as e:
                logger.error(f"Error loading quote items: {str(e)}")
                # אם אין פריטים, נוסיף פריט בסיסי
                quote_items = [{
                    'name': 'שירותים מקצועיים',
                    'description': 'שירותים מקצועיים מותאמים אישית',
                    'quantity': 1,
                    'unit_price': quote.total_amount,
                    'total_price': quote.total_amount
                }]
            
            # מידע על הלקוח
            customer_info = {'name': 'לקוח', 'company': None, 'phone': None}
            try:
                if quote.customer:
                    customer_info = {
                        'name': quote.customer.name,
                        'company': quote.customer.company_name,
                        'phone': quote.phone_number.number if quote.phone_number else None
                    }
                elif quote.lead:
                    customer_info = {
                        'name': quote.lead.name,
                        'company': None,
                        'phone': quote.phone_number.number if quote.phone_number else None
                    }
            except Exception as e:
                logger.error(f"Error loading customer info: {str(e)}")
            
            return render_template('view_quote.html', quote=quote, quote_items=quote_items, customer_info=customer_info, is_expired=is_expired)
            
        except Exception as e:
            logger.error(f"שגיאה בטעינת הצעת מחיר {quote_id}: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return jsonify({
                'status': 'error',
                'message': f'Error loading quote: {str(e)}',
                'timestamp': datetime.utcnow().isoformat()
            }), 500
    
    @app.route('/quote/<quote_id>/approve', methods=['POST'])
    def approve_quote(quote_id):
        """
        אישור הצעת מחיר
        
        Args:
            quote_id: מזהה הצעת המחיר
        """
        try:
            # איתור הצעת המחיר
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                return jsonify({'success': False, 'message': 'הצעת המחיר לא נמצאה'})
            
            # בדיקת תוקף
            if hasattr(quote, 'is_expired') and quote.is_expired():
                return jsonify({'success': False, 'message': 'הצעת המחיר פגה תוקף'})
            
            # עדכון סטטוס להצעה מאושרת
            quote.status = 'approved'
            try:
                db.session.commit()
            except Exception as e:
                logger.error(f"Error updating quote status: {str(e)}")
                db.session.rollback()
                return jsonify({'success': False, 'message': 'שגיאה בעדכון הצעת המחיר'})
            
            return jsonify({'success': True, 'message': 'הצעת המחיר אושרה בהצלחה!'})
            
        except Exception as e:
            logger.error(f"Error approving quote {quote_id}: {str(e)}")
            return jsonify({'success': False, 'message': f'שגיאה באישור הצעת המחיר: {str(e)}'})
    
    @app.route('/quote/<quote_id>/decline', methods=['POST'])
    def decline_quote(quote_id):
        """
        דחיית הצעת מחיר
        
        Args:
            quote_id: מזהה הצעת המחיר
        """
        try:
            # איתור הצעת המחיר
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                return jsonify({'success': False, 'message': 'הצעת המחיר לא נמצאה'})
            
            # עדכון סטטוס להצעה נדחתה
            quote.status = 'declined'
            try:
                db.session.commit()
            except Exception as e:
                logger.error(f"Error updating quote status: {str(e)}")
                db.session.rollback()
                return jsonify({'success': False, 'message': 'שגיאה בעדכון הצעת המחיר'})
            
            return jsonify({'success': True, 'message': 'הצעת המחיר נדחתה.'})
            
        except Exception as e:
            logger.error(f"Error declining quote {quote_id}: {str(e)}")
            return jsonify({'success': False, 'message': f'שגיאה בדחיית הצעת המחיר: {str(e)}'})
    
    @app.route('/quote/<quote_id>/accept', methods=['GET', 'POST'])
    def accept_quote(quote_id):
        """
        אישור הצעת מחיר
        
        Args:
            quote_id: מזהה הצעת המחיר
        """
        try:
            # איתור הצעת המחיר
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                return jsonify({'success': False, 'message': 'הצעת המחיר לא נמצאה'})
            
            # בדיקת תוקף
            if quote.is_expired():
                return jsonify({'success': False, 'message': 'הצעת המחיר פגה תוקף'})
            
            # בדיקת סטטוס
            if quote.status in ['accepted', 'rejected']:
                # עבור בקשת GET, הפנה לדף הצעת המחיר עם הודעה
                if request.method == 'GET':
                    return redirect(url_for('view_price_quote', quote_id=quote_id))
                return jsonify({'success': False, 'message': 'הצעת המחיר כבר טופלה'})
            
            # קבלת הערות מהלקוח
            notes = request.form.get('notes', '').strip() if request.method == 'POST' else ''
            
            # עדכון סטטוס להצעה מאושרת
            quote.status = 'accepted'
            quote.accepted_at = datetime.utcnow()
            quote.acceptance_notes = notes
            db.session.commit()
            
            # שליחת הודעת אישור ללקוח
            customer_name = ""
            if quote.customer:
                customer_name = quote.customer.name
            elif quote.lead:
                customer_name = quote.lead.name
            
            confirmation_message = f"""
🎉 תודה {customer_name}!

הצעת המחיר שלך אושרה בהצלחה!

📋 מספר הצעה: {quote.quote_id}
💰 סכום: {quote.total_amount:,.0f} {quote.currency}

נתחיל בעבודה בהקדם! 
נעדכן אותך על התקדמות הפרויקט.

יש שאלות? אנחנו כאן בשבילך! 😊
            """.strip()
            
            # שליחת הודעת אישור
            send_sms(
                phone_number=quote.phone_number.number,
                message=confirmation_message
            )
            
            logger.info(f"הצעת מחיר {quote_id} אושרה על ידי הלקוח")
            
            # עבור בקשת GET, הפנה לדף הצעת המחיר עם הודעת הצלחה
            if request.method == 'GET':
                return redirect(url_for('view_price_quote', quote_id=quote_id))
            
            return jsonify({
                'success': True, 
                'message': 'הצעת המחיר אושרה בהצלחה!',
                'redirect': url_for('view_price_quote', quote_id=quote_id)
            })
            
        except Exception as e:
            logger.error(f"שגיאה באישור הצעת מחיר {quote_id}: {str(e)}")
            return jsonify({'success': False, 'message': 'שגיאה באישור הצעת המחיר'})
    
    @app.route('/quote/<quote_id>/convert_to_order', methods=['POST'])
    def convert_quote_to_order(quote_id):
        """
        המרת הצעת מחיר להזמנה
        
        Args:
            quote_id: מזהה הצעת המחיר
        """
        try:
            # איתור הצעת המחיר
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                return jsonify({'success': False, 'message': 'הצעת המחיר לא נמצאה'})
            
            # בדיקת סטטוס - רק הצעות מאושרות יכולות להיות מומרות
            if quote.status != 'accepted':
                return jsonify({'success': False, 'message': 'ניתן להמיר רק הצעות מחיר מאושרות'})
            
            # בדיקה אם כבר קיימת הזמנה עבור הצעת מחיר זו
            from models import Order
            existing_order = Order.query.filter_by(quote_id=quote.id).first()
            if existing_order:
                return jsonify({
                    'success': False, 
                    'message': 'הצעת המחיר כבר הומרה להזמנה',
                    'order_id': existing_order.id
                })
            
            # יצירת הזמנה חדשה
            order = Order()
            order.quote_id = quote.id
            order.customer_id = quote.customer_id
            order.lead_id = quote.lead_id
            order.phone_number_id = quote.phone_number_id
            order.total_amount = quote.total_amount
            order.currency = quote.currency
            order.status = 'pending'
            order.payment_status = 'pending'
            order.created_at = datetime.utcnow()
            order.updated_at = datetime.utcnow()
            
            # יצירת מזהה הזמנה
            order.order_id = f"ORD-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
            
            db.session.add(order)
            
            # יצירת פריטי הזמנה מפריטי הצעת המחיר
            from models import OrderItem
            for quote_item in quote.sms_quote_items:
                order_item = OrderItem()
                order_item.order_id = order.id
                order_item.name = quote_item.name
                order_item.description = quote_item.description
                order_item.quantity = quote_item.quantity
                order_item.unit_price = quote_item.unit_price
                order_item.total_price = quote_item.total_price
                db.session.add(order_item)
            
            # עדכון סטטוס הצעת המחיר
            quote.status = 'converted_to_order'
            quote.converted_at = datetime.utcnow()
            
            db.session.commit()
            
            # שליחת הודעת אישור ללקוח
            customer_name = ""
            if quote.customer:
                customer_name = quote.customer.name
            elif quote.lead:
                customer_name = quote.lead.name
            
            order_message = f"""
🎉 מעולה {customer_name}!

ההזמנה שלך נוצרה בהצלחה! 

📋 מספר הזמנה: {order.order_id}
💰 סכום: {order.total_amount:,.0f} {order.currency}
📅 תאריך הזמנה: {order.created_at.strftime('%d/%m/%Y')}

📦 סטטוס הזמנה: בהכנה
💳 סטטוס תשלום: ממתין

נתחיל בעבודה בהקדם! נעדכן אותך על התקדמות ההזמנה.

יש שאלות? אנחנו כאן בשבילך! 😊
            """.strip()
            
            # שליחת הודעת אישור
            send_sms(
                phone_number=quote.phone_number.number,
                message=order_message
            )
            
            logger.info(f"הצעת מחיר {quote_id} הומרה להזמנה {order.order_id}")
            
            return jsonify({
                'success': True, 
                'message': 'הצעת המחיר הומרה להזמנה בהצלחה!',
                'order_id': order.order_id,
                'redirect': url_for('view_order', order_id=order.id)
            })
            
        except Exception as e:
            logger.error(f"שגיאה בהמרת הצעת מחיר {quote_id} להזמנה: {str(e)}")
            db.session.rollback()
            return jsonify({'success': False, 'message': 'שגיאה בהמרת הצעת המחיר להזמנה'})
    
    @app.route('/quote/<quote_id>/reject', methods=['GET', 'POST'])
    def reject_quote(quote_id):
        """
        דחיית הצעת מחיר
        
        Args:
            quote_id: מזהה הצעת המחיר
        """
        try:
            # איתור הצעת המחיר
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                return jsonify({'success': False, 'message': 'הצעת המחיר לא נמצאה'})
            
            # בדיקת תוקף
            if quote.is_expired():
                return jsonify({'success': False, 'message': 'הצעת המחיר פגה תוקף'})
            
            # בדיקת סטטוס
            if quote.status in ['accepted', 'rejected']:
                # עבור בקשת GET, הפנה לדף הצעת המחיר עם הודעה
                if request.method == 'GET':
                    return redirect(url_for('view_price_quote', quote_id=quote_id))
                return jsonify({'success': False, 'message': 'הצעת המחיר כבר טופלה'})
            
            # קבלת הערות מהלקוח
            notes = request.form.get('notes', '').strip() if request.method == 'POST' else ''
            
            # עדכון סטטוס להצעה נדחתה
            quote.status = 'rejected'
            quote.rejected_at = datetime.utcnow()
            quote.acceptance_notes = notes
            db.session.commit()
            
            # שליחת הודעת דחיה ללקוח
            customer_name = ""
            if quote.customer:
                customer_name = quote.customer.name
            elif quote.lead:
                customer_name = quote.lead.name
            
            rejection_message = f"""
שלום {customer_name},

קיבלנו את החלטתך לגבי הצעת המחיר.

📋 מספר הצעה: {quote.quote_id}

אם תרצה לדבר על שינויים או התאמות, אנחנו זמינים!

אשמח לעזור לך למצוא פתרון מתאים יותר 🙂
            """.strip()
            
            # שליחת הודעת דחיה
            send_sms(
                phone_number=quote.phone_number.number,
                message=rejection_message
            )
            
            logger.info(f"הצעת מחיר {quote_id} נדחתה על ידי הלקוח")
            
            # עבור בקשת GET, הפנה לדף הצעת המחיר עם הודעת הצלחה
            if request.method == 'GET':
                return redirect(url_for('view_price_quote', quote_id=quote_id))
            
            return jsonify({
                'success': True, 
                'message': 'הצעת המחיר נדחתה',
                'redirect': url_for('view_price_quote', quote_id=quote_id)
            })
            
        except Exception as e:
            logger.error(f"שגיאה בדחיית הצעת מחיר {quote_id}: {str(e)}")
            return jsonify({'success': False, 'message': 'שגיאה בדחיית הצעת המחיר'})
    
    @app.route('/admin/quotes')
    def admin_quotes():
        """
        דף ניהול הצעות מחיר לאדמין
        """
        try:
            # קבלת כל הצעות המחיר
            quotes = PriceQuote.query.order_by(PriceQuote.created_at.desc()).all()
            
            # הכנת הנתונים לתצוגה
            quote_list = []
            for quote in quotes:
                customer_name = ""
                if quote.customer:
                    customer_name = quote.customer.name
                elif quote.lead:
                    customer_name = quote.lead.name
                
                quote_list.append({
                    'quote_id': quote.quote_id,
                    'customer_name': customer_name,
                    'phone_number': quote.phone_number.number if quote.phone_number else '',
                    'business_category': quote.business_category,
                    'status': quote.status,
                    'status_display': quote.get_status_display(),
                    'total_amount': quote.total_amount,
                    'currency': quote.currency,
                    'created_at': quote.created_at,
                    'valid_until': quote.valid_until,
                    'is_expired': quote.is_expired()
                })
            
            return render_template('admin_quotes.html', quotes=quote_list)
            
        except Exception as e:
            logger.error(f"שגיאה בטעינת דף ניהול הצעות מחיר: {str(e)}")
            flash('שגיאה בטעינת הצעות המחיר', 'error')
            return redirect(url_for('dashboard'))
    
    @app.route('/admin/quotes/<quote_id>/details')
    def admin_quote_details(quote_id):
        """
        פרטים מלאים על הצעת מחיר לאדמין
        
        Args:
            quote_id: מזהה הצעת המחיר
        """
        try:
            # איתור הצעת המחיר
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                flash('הצעת המחיר לא נמצאה', 'error')
                return redirect(url_for('admin_quotes'))
            
            # מידע על הלקוח
            customer_info = {}
            if quote.customer:
                customer_info = {
                    'name': quote.customer.name,
                    'company': quote.customer.company_name,
                    'phone': quote.phone_number.number if quote.phone_number else None,
                    'email': quote.customer.email,
                    'type': 'customer'
                }
            elif quote.lead:
                customer_info = {
                    'name': quote.lead.name,
                    'company': None,
                    'phone': quote.phone_number.number if quote.phone_number else None,
                    'email': quote.lead.email,
                    'type': 'lead'
                }
            
            # פריטי הצעת המחיר
            quote_items = []
            for item in quote.sms_quote_items:
                quote_items.append({
                    'name': item.name,
                    'description': item.description,
                    'quantity': item.quantity,
                    'unit_price': item.unit_price,
                    'total_price': item.total_price
                })
            
            return render_template('admin_quote_details.html', 
                                 quote=quote,
                                 customer=customer_info,
                                 items=quote_items)
            
        except Exception as e:
            logger.error(f"שגיאה בטעינת פרטי הצעת מחיר {quote_id}: {str(e)}")
            flash('שגיאה בטעינת פרטי הצעת המחיר', 'error')
            return redirect(url_for('admin_quotes'))

    logger.info("Price quote routes registered successfully")