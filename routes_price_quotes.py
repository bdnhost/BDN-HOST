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
from services.datetime_service import now as israel_now
import logging

from models import PriceQuote, SMSQuoteItem, db
from services.price_quote_service import PriceQuoteService
from services.sms_service import send_sms

logger = logging.getLogger(__name__)


def register_price_quote_routes(app):
    """Register all price quote related routes"""
    
    quote_service = PriceQuoteService()
    
    @app.route('/quote/<quote_id>')
    @app.route('/quotes/quote/<quote_id>')
    def view_price_quote(quote_id):
        """
        צפיה בהצעת מחיר
        
        Args:
            quote_id: מזהה הצעת המחיר
        """
        try:
            # איתור הצעת המחיר - נסה גם ב-Quote וגם ב-PriceQuote
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                # נסה לחפש ב-Quote table
                from models import Quote
                manual_quote = Quote.query.filter_by(quote_number=quote_id).first()
                if manual_quote:
                    # הכנת נתונים לצפיה בהצעה - CRM experience
                    customer_info = None
                    if manual_quote.customer:
                        customer_info = {
                            'name': manual_quote.customer.name,
                            'email': manual_quote.customer.email or '',
                            'phone': getattr(manual_quote.customer, 'phone_number', '') or '',
                            'business_category': manual_quote.customer.business_category or ''
                        }
                    
                    # טעינת פרטי מותג
                    brand_info = None
                    if manual_quote.customer and manual_quote.customer.business_category:
                        from models import Brand
                        # מיפוי קטגוריות לקודי מותג
                        category_to_brand = {
                            'web_development': 'bdnhost',
                            'real_estate': 'real_estate',
                            'education': 'education',
                            'digital_marketing': 'digital_marketing'
                        }
                        brand_code = category_to_brand.get(manual_quote.customer.business_category, 'bdnhost')
                        brand = Brand.query.filter_by(code=brand_code).first()
                        if brand:
                            brand_info = {
                                'logo_url': brand.logo_url,
                                'company_name': brand.company_name,
                                'slogan': brand.slogan,
                                'about_text': brand.about_text,
                                'primary_color': brand.primary_color,
                                'secondary_color': brand.secondary_color,
                                'contact_email': brand.contact_email,
                                'contact_phone': brand.contact_phone,
                                'website_url': brand.website_url
                            }
                    
                    # איתור פריטי הצעה
                    quote_items = []
                    if hasattr(manual_quote, 'quote_items'):
                        for item in manual_quote.quote_items:
                            quote_items.append({
                                'product_name': item.product.name if item.product else item.description,
                                'description': item.description,
                                'quantity': item.quantity,
                                'unit_price': item.unit_price,
                                'total': item.total
                            })
                    
                    # בדיקת תוקף
                    is_expired = False
                    if hasattr(manual_quote, 'valid_until') and manual_quote.valid_until:
                        from datetime import date
                        current_date = israel_now().date()
                        valid_until = manual_quote.valid_until
                        if isinstance(valid_until, date):
                            is_expired = current_date > valid_until
                        else:
                            is_expired = israel_now() > valid_until
                    
                    return render_template('quote_view.html', 
                                         quote=manual_quote, 
                                         quote_items=quote_items, 
                                         customer=customer_info, 
                                         brand=brand_info, 
                                         is_expired=is_expired)
                
                # אם לא נמצא שום דבר
                logger.error(f"Quote not found: {quote_id}")
                return jsonify({
                    'status': 'not_found',
                    'message': f'Path quote/{quote_id} not found',
                    'timestamp': israel_now().isoformat()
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
            
            # מידע על המותג
            brand_info = {'name': 'מותג', 'description': None, 'logo': None}
            try:
                if quote.brand:
                    brand_info = {
                        'name': quote.brand.name,
                        'description': quote.brand.description,
                        'logo_url': quote.brand.logo_url,
                        'company_name': quote.brand.company_name,
                        'slogan': quote.brand.slogan,
                        'about_text': quote.brand.about_text,
                        'primary_color': quote.brand.primary_color,
                        'secondary_color': quote.brand.secondary_color,
                        'contact_email': quote.brand.contact_email,
                        'contact_phone': quote.brand.contact_phone,
                        'website_url': quote.brand.website_url
                    }
            except Exception as e:
                logger.error(f"Error loading brand info: {str(e)}")
            
            return render_template('quote_view.html', quote=quote, quote_items=quote_items, customer=customer_info, brand=brand_info, is_expired=is_expired)
            
        except Exception as e:
            logger.error(f"שגיאה בטעינת הצעת מחיר {quote_id}: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return jsonify({
                'status': 'error',
                'message': f'Error loading quote: {str(e)}',
                'timestamp': israel_now().isoformat()
            }), 500
    
    @app.route('/quote/<quote_id>/accept', methods=['GET', 'POST'])
    def accept_quote(quote_id):
        """
        אישור הצעת מחיר
        
        Args:
            quote_id: מזהה הצעת המחיר
        """
        try:
            # איתור הצעת המחיר - נסה גם ב-Quote וגם ב-PriceQuote
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                # נסה לחפש ב-Quote table
                from models import Quote
                manual_quote = Quote.query.filter_by(quote_number=quote_id).first()
                if manual_quote:
                    # עדכון סטטוס להצעה מאושרת
                    manual_quote.status = 'accepted'
                    db.session.commit()
                    
                    # הכנת נתונים לדף התגובה - CRM experience
                    customer_name = "לקוח יקר"
                    if manual_quote.customer:
                        customer_name = manual_quote.customer.name
                    
                    # טעינת פרטי מותג
                    brand_info = None
                    if manual_quote.customer and manual_quote.customer.business_category:
                        from models import Brand
                        # מיפוי קטגוריות לקודי מותג
                        category_to_brand = {
                            'web_development': 'bdnhost',
                            'real_estate': 'real_estate',
                            'education': 'education',
                            'digital_marketing': 'digital_marketing'
                        }
                        brand_code = category_to_brand.get(manual_quote.customer.business_category, 'bdnhost')
                        brand = Brand.query.filter_by(code=brand_code).first()
                        if brand:
                            brand_info = {
                                'name': brand.name,
                                'tagline': brand.slogan,
                                'primary_color': brand.primary_color,
                                'secondary_color': brand.secondary_color,
                                'contact_email': brand.contact_email,
                                'contact_phone': brand.contact_phone,
                                'website_url': brand.website_url
                            }
                    
                    return render_template('quote_response.html', 
                                         response_type='success_approve',
                                         title='הצעת המחיר אושרה',
                                         quote=manual_quote,
                                         customer_name=customer_name,
                                         brand=brand_info)
                return render_template('quote_response.html', 
                                     response_type='error',
                                     title='שגיאה',
                                     message='הצעת המחיר לא נמצאה',
                                     brand=None)
            
            # בדיקת תוקף
            if hasattr(quote, 'is_expired') and quote.is_expired():
                return render_template('quote_response.html', 
                                     response_type='error',
                                     title='הצעת מחיר פגה תוקף',
                                     message='הצעת המחיר פגה תוקף ולא ניתן לאשר אותה',
                                     brand=None)
            
            # עדכון סטטוס להצעה מאושרת
            quote.status = 'accepted'
            try:
                db.session.commit()
            except Exception as e:
                logger.error(f"Error updating quote status: {str(e)}")
                db.session.rollback()
                return render_template('quote_response.html', 
                                     response_type='error',
                                     title='שגיאה בעדכון',
                                     message='אירעה שגיאה בעדכון הצעת המחיר',
                                     brand=None)
            
            # שליחת הודעת אישור ללקוח
            customer_name = ""
            if quote.customer:
                customer_name = quote.customer.name
            elif quote.lead:
                customer_name = quote.lead.name
            
            confirmation_message = f"""🎉 תודה {customer_name}!

הצעת המחיר שלך אושרה בהצלחה!

📋 מספר הצעה: {quote.quote_id}
💰 סכום: {quote.total_amount:,.0f} ILS

נתחיל בעבודה בהקדם! 
נעדכן אותך על התקדמות הפרויקט.

יש שאלות? אנחנו כאן בשבילך! 😊"""

            # שליחת SMS
            sms_sent_successfully = False
            if quote.phone_number:
                try:
                    result = send_sms(quote.phone_number.number, confirmation_message)
                    if result and result.get('success'):
                        sms_sent_successfully = True
                        logger.info(f"הודעת אישור נשלחה בהצלחה ל-{quote.phone_number.number}")
                    else:
                        error_msg = result.get('error', 'שגיאה לא ידועה') if result else 'לא התקבלה תשובה'
                        logger.error(f"שגיאה בשליחת הודעת אישור: {error_msg}")
                except Exception as e:
                    logger.error(f"Exception בשליחת הודעת אישור: {str(e)}")
            
            logger.info(f"הצעת מחיר {quote_id} אושרה על ידי הלקוח")
            
            # 🤖 SWARM: Publish quote_approved event
            try:
                from services.swarm_event_publisher import swarm_event_publisher
                swarm_event_publisher.publish_quote_approved(
                    quote_id=quote_id,
                    approval_data={
                        "customer_phone": phone_number.number if phone_number else "לא זמין",
                        "total_amount": quote.total_amount,
                        "business_category": quote.business_category
                    }
                )
            except Exception as e:
                logger.warning(f"Failed to publish swarm event for quote approval: {str(e)}")
            
            # הכנת נתונים לדף התגובה - CRM experience
            brand_info = None
            if quote.customer and quote.customer.business_category:
                from models import Brand
                # מיפוי קטגוריות לקודי מותג
                category_to_brand = {
                    'web_development': 'bdnhost',
                    'real_estate': 'real_estate',
                    'education': 'education',
                    'digital_marketing': 'digital_marketing'
                }
                brand_code = category_to_brand.get(quote.customer.business_category, 'bdnhost')
                brand = Brand.query.filter_by(code=brand_code).first()
                if brand:
                    brand_info = {
                        'name': brand.name,
                        'tagline': brand.slogan,  # תיקון שדה
                        'primary_color': brand.primary_color,
                        'secondary_color': brand.secondary_color,
                        'contact_email': brand.contact_email,
                        'contact_phone': brand.contact_phone,
                        'website_url': brand.website_url
                    }
            
            return render_template('quote_response.html', 
                                 response_type='success_approve',
                                 title='הצעת המחיר אושרה',
                                 quote=quote,
                                 customer_name=customer_name,
                                 brand=brand_info)
            
        except Exception as e:
            logger.error(f"Error approving quote {quote_id}: {str(e)}")
            return render_template('quote_response.html', 
                                 response_type='error',
                                 title='שגיאה',
                                 message='אירעה שגיאה בעיבוד הבקשה',
                                 brand=None)

    @app.route('/quote/<quote_id>/reject', methods=['GET', 'POST'])
    def reject_quote(quote_id):
        """
        דחיית הצעת מחיר
        
        Args:
            quote_id: מזהה הצעת המחיר
        """
        try:
            # איתור הצעת המחיר - נסה גם ב-Quote וגם ב-PriceQuote
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                # נסה לחפש ב-Quote table
                from models import Quote
                manual_quote = Quote.query.filter_by(quote_number=quote_id).first()
                if manual_quote:
                    # עדכון סטטוס להצעה שנדחתה
                    manual_quote.status = 'rejected'
                    db.session.commit()
                    
                    # הכנת נתונים לדף התגובה - CRM experience
                    customer_name = "לקוח יקר"
                    if manual_quote.customer:
                        customer_name = manual_quote.customer.name
                    
                    # טעינת פרטי מותג
                    brand_info = None
                    if manual_quote.customer and manual_quote.customer.business_category:
                        from models import Brand
                        # מיפוי קטגוריות לקודי מותג
                        category_to_brand = {
                            'web_development': 'bdnhost',
                            'real_estate': 'real_estate',
                            'education': 'education',
                            'digital_marketing': 'digital_marketing'
                        }
                        brand_code = category_to_brand.get(manual_quote.customer.business_category, 'bdnhost')
                        brand = Brand.query.filter_by(code=brand_code).first()
                        if brand:
                            brand_info = {
                                'name': brand.name,
                                'tagline': brand.slogan,
                                'primary_color': brand.primary_color,
                                'secondary_color': brand.secondary_color,
                                'contact_email': brand.contact_email,
                                'contact_phone': brand.contact_phone,
                                'website_url': brand.website_url
                            }
                    
                    return render_template('quote_response.html', 
                                         response_type='success_reject',
                                         title='הצעת המחיר נדחתה',
                                         quote=manual_quote,
                                         customer_name=customer_name,
                                         brand=brand_info)
                return render_template('quote_response.html', 
                                     response_type='error',
                                     title='שגיאה',
                                     message='הצעת המחיר לא נמצאה',
                                     brand=None)
            
            # עדכון סטטוס להצעה שנדחתה
            quote.status = 'rejected'
            try:
                db.session.commit()
            except Exception as e:
                logger.error(f"Error updating quote status: {str(e)}")
                db.session.rollback()
                return render_template('quote_response.html', 
                                     response_type='error',
                                     title='שגיאה בעדכון',
                                     message='אירעה שגיאה בעדכון הצעת המחיר',
                                     brand=None)
            
            # שליחת הודעה ללקוח
            customer_name = "לקוח יקר"
            try:
                if quote.customer:
                    customer_name = quote.customer.name
                elif quote.lead:
                    customer_name = quote.lead.name
                    
                message = f"""תודה {customer_name} על הבדיקה!

הצעת המחיר נדחתה - אין בעיה כלל! 

📋 מספר הצעה: {quote.quote_id}

נשמח לשמוע משוב ולהתאים הצעה חדשה שתענה על הצרכים שלך.
תוכל לחזור אלינו בכל עת!

יש לך הצעות לשיפור? אנחנו כאן בשבילך! 😊"""
                
                if quote.phone_number:
                    result = send_sms(quote.phone_number.number, message)
                    if result and result.get('success'):
                        logger.info(f"הודעת דחייה נשלחה בהצלחה ל-{quote.phone_number.number}")
                    else:
                        error_msg = result.get('error', 'שגיאה לא ידועה') if result else 'לא התקבלה תשובה'
                        logger.error(f"שגיאה בשליחת הודעת דחייה: {error_msg}")
                    
            except Exception as e:
                logger.error(f"Exception בשליחת הודעת דחייה: {str(e)}")
            
            logger.info(f"הצעת מחיר {quote_id} נדחתה על ידי הלקוח")
            
            # הכנת נתונים לדף התגובה - CRM experience
            brand_info = None
            if quote.customer and quote.customer.business_category:
                from models import Brand
                # מיפוי קטגוריות לקודי מותג
                category_to_brand = {
                    'web_development': 'bdnhost',
                    'real_estate': 'real_estate',
                    'education': 'education',
                    'digital_marketing': 'digital_marketing'
                }
                brand_code = category_to_brand.get(quote.customer.business_category, 'bdnhost')
                brand = Brand.query.filter_by(code=brand_code).first()
                if brand:
                    brand_info = {
                        'name': brand.name,
                        'tagline': brand.slogan,  # תיקון שדה
                        'primary_color': brand.primary_color,
                        'secondary_color': brand.secondary_color,
                        'contact_email': brand.contact_email,
                        'contact_phone': brand.contact_phone,
                        'website_url': brand.website_url
                    }
            
            return render_template('quote_response.html', 
                                 response_type='success_reject',
                                 title='הצעת המחיר נדחתה',
                                 quote=quote,
                                 customer_name=customer_name,
                                 brand=brand_info)
            
        except Exception as e:
            logger.error(f"Error rejecting quote {quote_id}: {str(e)}")
            return render_template('quote_response.html', 
                                 response_type='error',
                                 title='שגיאה',
                                 message='אירעה שגיאה בעיבוד הבקשה',
                                 brand=None)
    
    @app.route('/admin/quotes')
    def admin_quotes():
        """
        דף ניהול הצעות מחיר לאדמין
        """
        try:
            quotes = PriceQuote.query.order_by(PriceQuote.created_at.desc()).all()
            return render_template('admin_quotes.html', quotes=quotes)
        except Exception as e:
            logger.error(f"Error loading quotes: {str(e)}")
            flash('שגיאה בטעינת הצעות המחיר', 'error')
            return redirect(url_for('dashboard'))

    @app.route('/admin/quote/<quote_id>')
    def admin_quote_details(quote_id):
        """
        פרטים מלאים על הצעת מחיר לאדמין
        
        Args:
            quote_id: מזהה הצעת המחיר
        """
        try:
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                flash('הצעת המחיר לא נמצאה', 'error')
                return redirect(url_for('admin_quotes'))
            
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
            
            return render_template('admin_quote_details.html', quote=quote, quote_items=quote_items, customer=customer_info)
            
        except Exception as e:
            logger.error(f"Error loading quote details: {str(e)}")
            flash('שגיאה בטעינת פרטי הצעת המחיר', 'error')
            return redirect(url_for('admin_quotes'))

    @app.route('/quote/<quote_id>/convert_to_order', methods=['POST'])
    @app.route('/quote/<quote_id>/create-order', methods=['POST'])  # תמיכה גם בנתיב הישן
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
                logger.error(f"Quote not found for conversion: {quote_id}")
                return jsonify({
                    'status': 'error',
                    'message': f'הצעת מחיר {quote_id} לא נמצאה'
                }), 404
            
            # יצירת הזמנה מהצעת המחיר
            from services.order_service import create_order_from_quote
            order, error = create_order_from_quote(quote.id)
            
            if order:
                logger.info(f"Successfully converted quote {quote_id} to order {order.order_number}")
                return jsonify({
                    'status': 'success',
                    'message': 'הצעת המחיר הומרה בהצלחה להזמנה',
                    'order_number': order.order_number,
                    'order_id': order.id,
                    'redirect_url': url_for('view_order', order_id=order.id)
                }), 200
            else:
                logger.error(f"Failed to convert quote {quote_id} to order: {error}")
                return jsonify({
                    'status': 'error',
                    'message': f'שגיאה בהמרת הצעת המחיר: {error}'
                }), 500
                
        except Exception as e:
            logger.error(f"Error converting quote {quote_id} to order: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': f'שגיאה פנימית בהמרת הצעת המחיר: {str(e)}'
            }), 500

    logger.info("Price quote routes registered successfully")