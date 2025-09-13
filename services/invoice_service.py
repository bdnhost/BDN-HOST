"""
שירות ניהול חשבוניות מקיף
מתחבר למודולי הצעות מחיר, הזמנות, לקוחות ו-SMS
"""

import logging
import secrets
import string
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple

from app import db
from models import (
    Invoice, InvoiceItem, Payment, Customer, Order, OrderItem,
    Quote, QuoteItem, PriceQuote, SMSQuoteItem, Product,
    InvoiceStatus, PaymentStatus, PaymentMethod
)
from services.timezone_service import get_current_local_time
from services.sms_service import send_sms

logger = logging.getLogger(__name__)


class InvoiceService:
    """שירות ניהול חשבוניות מקיף"""
    
    def __init__(self):
        self.default_payment_terms_days = 30
        self.default_tax_rate = 17.0  # Israel VAT
        
    def generate_invoice_number(self) -> str:
        """יצירת מספר חשבונית ייחודי"""
        max_attempts = 10
        for attempt in range(max_attempts):
            # יצירת מספר רנדומלי בן 6 תווים
            random_chars = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
            
            # פורמט: INV-YYYYMMDD-RANDOM
            date_str = get_current_local_time().strftime('%Y%m%d')
            invoice_number = f"INV-{date_str}-{random_chars}"
            
            # בדיקה שהמספר לא קיים
            existing_invoice = Invoice.query.filter_by(invoice_number=invoice_number).first()
            if not existing_invoice:
                return invoice_number
        
        # אם לא הצלחנו ליצור מספר ייחודי, נוסיף חותמת זמן
        timestamp = get_current_local_time().strftime('%H%M%S')
        return f"INV-{date_str}-{timestamp}"
    
    def create_invoice_from_order(self, order_id: int, due_days: int = None) -> Tuple[Optional[Invoice], Optional[str]]:
        """יצירת חשבונית מהזמנה"""
        try:
            order = Order.query.get(order_id)
            if not order:
                return None, "הזמנה לא נמצאה"
            
            # יצירת החשבונית
            current_time = get_current_local_time()
            due_days = due_days or self.default_payment_terms_days
            
            invoice = Invoice(
                invoice_number=self.generate_invoice_number(),
                customer_id=order.customer_id,
                order_id=order.id,
                title=f"חשבונית עבור הזמנה {order.order_number}",
                description=f"שירותים שהוזמנו בהזמנה {order.order_number}",
                business_category=order.business_category,
                invoice_date=current_time.date(),
                due_date=current_time.date() + timedelta(days=due_days),
                subtotal=order.subtotal,
                discount_amount=order.discount_amount,
                tax_rate=self.default_tax_rate,
                tax_amount=order.tax_amount,
                total=order.total,
                status=InvoiceStatus.DRAFT,
                payment_status='unpaid',
                notes=order.notes
            )
            
            db.session.add(invoice)
            db.session.flush()  # קבלת ID ללא commit
            
            # העתקת פריטי ההזמנה לחשבונית
            for order_item in order.items:
                invoice_item = InvoiceItem(
                    invoice_id=invoice.id,
                    product_id=order_item.product_id,
                    order_item_id=order_item.id,
                    description=order_item.description,
                    quantity=order_item.quantity,
                    unit_price=order_item.unit_price,
                    discount_percentage=order_item.discount_percentage,
                    item_total=order_item.item_total,
                    notes=order_item.notes
                )
                db.session.add(invoice_item)
            
            db.session.commit()
            logger.info(f"נוצרה חשבונית {invoice.invoice_number} מהזמנה {order.order_number}")
            
            # 🤖 SWARM: Publish invoice_issued event
            try:
                from services.swarm_event_publisher import swarm_event_publisher
                swarm_event_publisher.publish_invoice_issued(
                    invoice_id=invoice.invoice_number,
                    invoice_data={
                        "order_id": order.order_number,
                        "customer_phone": order.customer.phone_number.number if order.customer and order.customer.phone_number else "לא זמין",
                        "total_amount": invoice.total,
                        "business_category": invoice.business_category
                    }
                )
            except Exception as e:
                logger.warning(f"Failed to publish swarm event for invoice issuance: {str(e)}")
            
            return invoice, None
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"שגיאה ביצירת חשבונית מהזמנה {order_id}: {str(e)}")
            return None, f"שגיאה ביצירת החשבונית: {str(e)}"
    
    def create_invoice_from_quote(self, quote_id: int, quote_type: str = 'quote', due_days: int = None) -> Tuple[Optional[Invoice], Optional[str]]:
        """יצירת חשבונית מהצעת מחיר"""
        try:
            quote = None
            quote_items = []
            
            if quote_type == 'quote':
                quote = Quote.query.get(quote_id)
                if quote:
                    quote_items = quote.items
            elif quote_type == 'price_quote':
                quote = PriceQuote.query.get(quote_id)
                if quote:
                    quote_items = quote.sms_quote_items
            
            if not quote:
                return None, "הצעת מחיר לא נמצאה"
            
            # יצירת החשבונית
            current_time = get_current_local_time()
            due_days = due_days or self.default_payment_terms_days
            
            invoice = Invoice(
                invoice_number=self.generate_invoice_number(),
                customer_id=quote.customer_id,
                title=f"חשבונית עבור הצעת מחיר {getattr(quote, 'quote_number', quote.quote_id)}",
                business_category=quote.business_category,
                invoice_date=current_time.date(),
                due_date=current_time.date() + timedelta(days=due_days),
                subtotal=quote.subtotal,
                discount_amount=getattr(quote, 'discount_amount', 0.0),
                tax_rate=getattr(quote, 'tax_rate', self.default_tax_rate),
                tax_amount=quote.tax_amount,
                total=quote.total,
                status=InvoiceStatus.DRAFT,
                payment_status='unpaid'
            )
            
            # קביעת הקשר לסוג ההצעה המתאים
            if quote_type == 'quote':
                invoice.quote_id = quote.id
            else:
                invoice.price_quote_id = quote.id
            
            db.session.add(invoice)
            db.session.flush()
            
            # העתקת פריטי ההצעה לחשבונית
            for quote_item in quote_items:
                invoice_item = InvoiceItem(
                    invoice_id=invoice.id,
                    product_id=getattr(quote_item, 'product_id', None),
                    description=quote_item.description,
                    quantity=quote_item.quantity,
                    unit_price=quote_item.unit_price,
                    discount_percentage=getattr(quote_item, 'discount_percentage', 0.0),
                    item_total=quote_item.item_total
                )
                
                if quote_type == 'quote':
                    invoice_item.quote_item_id = quote_item.id
                
                db.session.add(invoice_item)
            
            db.session.commit()
            logger.info(f"נוצרה חשבונית {invoice.invoice_number} מהצעת מחיר {getattr(quote, 'quote_number', quote.quote_id)}")
            
            return invoice, None
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"שגיאה ביצירת חשבונית מהצעת מחיר {quote_id}: {str(e)}")
            return None, f"שגיאה ביצירת החשבונית: {str(e)}"
    
    def create_custom_invoice(self, customer_id: int, items: List[Dict], 
                            title: str, description: str = "", 
                            due_days: int = None, business_category: str = None) -> Tuple[Optional[Invoice], Optional[str]]:
        """יצירת חשבונית מותאמת אישית"""
        try:
            customer = Customer.query.get(customer_id)
            if not customer:
                return None, "לקוח לא נמצא"
            
            # יצירת החשבונית
            current_time = get_current_local_time()
            due_days = due_days or self.default_payment_terms_days
            
            invoice = Invoice(
                invoice_number=self.generate_invoice_number(),
                customer_id=customer_id,
                title=title,
                description=description,
                business_category=business_category or customer.business_category,
                invoice_date=current_time.date(),
                due_date=current_time.date() + timedelta(days=due_days),
                tax_rate=self.default_tax_rate,
                status=InvoiceStatus.DRAFT,
                payment_status='unpaid'
            )
            
            db.session.add(invoice)
            db.session.flush()
            
            # חישוב סכומים
            subtotal = 0.0
            
            # הוספת פריטים
            for item_data in items:
                quantity = float(item_data.get('quantity', 1.0))
                unit_price = float(item_data.get('unit_price', 0.0))
                discount_percentage = float(item_data.get('discount_percentage', 0.0))
                
                item_total = quantity * unit_price
                if discount_percentage > 0:
                    item_total *= (1 - discount_percentage / 100)
                
                invoice_item = InvoiceItem(
                    invoice_id=invoice.id,
                    product_id=item_data.get('product_id'),
                    description=item_data['description'],
                    quantity=quantity,
                    unit_price=unit_price,
                    discount_percentage=discount_percentage,
                    item_total=item_total,
                    notes=item_data.get('notes', '')
                )
                
                db.session.add(invoice_item)
                subtotal += item_total
            
            # עדכון סכומים בחשבונית
            tax_amount = subtotal * (invoice.tax_rate / 100)
            total = subtotal + tax_amount
            
            invoice.subtotal = subtotal
            invoice.tax_amount = tax_amount
            invoice.total = total
            
            db.session.commit()
            logger.info(f"נוצרה חשבונית מותאמת {invoice.invoice_number} ללקוח {customer.name}")
            
            return invoice, None
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"שגיאה ביצירת חשבונית מותאמת: {str(e)}")
            return None, f"שגיאה ביצירת החשבונית: {str(e)}"
    
    def send_invoice_sms(self, invoice_id: int, custom_message: str = None) -> bool:
        """שליחת הודעת SMS עם חשבונית"""
        try:
            invoice = Invoice.query.get(invoice_id)
            if not invoice:
                logger.error(f"חשבונית {invoice_id} לא נמצאה")
                return False
            
            customer = invoice.customer
            if not customer or not customer.phone_number:
                logger.error(f"לקוח או מספר טלפון לא נמצא עבור חשבונית {invoice.invoice_number}")
                return False
            
            # יצירת הודעה
            if custom_message:
                message = custom_message
            else:
                message = self._generate_invoice_sms_message(invoice)
            
            # שליחת SMS
            success = send_sms(customer.phone_number, message)
            
            if success:
                # עדכון פרטי השליחה
                invoice.sms_sent = True
                invoice.sms_sent_at = get_current_local_time()
                if invoice.status == InvoiceStatus.DRAFT:
                    invoice.status = InvoiceStatus.SENT
                    invoice.sent_at = get_current_local_time()
                
                db.session.commit()
                logger.info(f"נשלחה הודעת SMS לחשבונית {invoice.invoice_number} אל {customer.phone_number}")
                return True
            else:
                logger.error(f"כשל בשליחת SMS לחשבונית {invoice.invoice_number}")
                return False
                
        except Exception as e:
            logger.error(f"שגיאה בשליחת SMS לחשבונית {invoice_id}: {str(e)}")
            return False
    
    def _generate_invoice_sms_message(self, invoice: Invoice) -> str:
        """יצירת הודעת SMS לחשבונית"""
        from config import get_base_url
        base_url = get_base_url()
        
        invoice_link = f"{base_url}/invoice/{invoice.id}/view"
        payment_link = f"{base_url}/invoice/{invoice.id}/pay"
        
        message = f"""שלום {invoice.customer.name}!

📧 קיבלת חשבונית חדשה
מספר חשבונית: {invoice.invoice_number}

💰 סכום לתשלום: {invoice.total:,.0f} ₪
📅 תאריך תשלום: {invoice.due_date.strftime('%d/%m/%Y')}

👀 לצפיה בחשבונית:
{invoice_link}

💳 לביצוע תשלום:
{payment_link}

תודה על הבחירה בשירותינו! 🙏"""
        
        return message
    
    def record_payment(self, invoice_id: int, amount: float, payment_method: str,
                      reference_number: str = None, notes: str = None) -> Tuple[Optional[Payment], Optional[str]]:
        """רישום תשלום עבור חשבונית"""
        try:
            invoice = Invoice.query.get(invoice_id)
            if not invoice:
                return None, "חשבונית לא נמצאה"
            
            # יצירת מספר תשלום
            current_time = get_current_local_time()
            date_str = current_time.strftime('%Y%m%d')
            random_chars = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(4))
            payment_number = f"PAY-{date_str}-{random_chars}"
            
            # יצירת רשומת התשלום
            payment = Payment(
                invoice_id=invoice_id,
                customer_id=invoice.customer_id,
                payment_number=payment_number,
                amount=amount,
                payment_method=payment_method,
                reference_number=reference_number,
                notes=notes,
                status=PaymentStatus.COMPLETED,
                payment_date=current_time
            )
            
            db.session.add(payment)
            
            # עדכון סטטוס החשבונית
            total_paid = invoice.amount_paid + amount
            
            if total_paid >= invoice.total:
                invoice.payment_status = 'paid'
                invoice.status = InvoiceStatus.PAID
                invoice.paid_at = current_time
            elif total_paid > 0:
                invoice.payment_status = 'partially_paid'
                invoice.status = InvoiceStatus.PARTIALLY_PAID
            
            db.session.commit()
            
            # שליחת הודעת אישור
            self._send_payment_confirmation_sms(payment)
            
            logger.info(f"נרשם תשלום {payment_number} עבור חשבונית {invoice.invoice_number}")
            return payment, None
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"שגיאה ברישום תשלום עבור חשבונית {invoice_id}: {str(e)}")
            return None, f"שגיאה ברישום התשלום: {str(e)}"
    
    def _send_payment_confirmation_sms(self, payment: Payment) -> bool:
        """שליחת הודעת אישור תשלום"""
        try:
            customer = payment.customer
            if not customer or not customer.phone_number:
                return False
            
            message = f"""שלום {customer.name}!

✅ התשלום התקבל בהצלחה

💰 סכום: {payment.amount:,.0f} ₪
📋 חשבונית: {payment.invoice.invoice_number}
🏦 אסמכתא: {payment.reference_number or payment.payment_number}
📅 תאריך: {payment.payment_date.strftime('%d/%m/%Y %H:%M')}

תודה על התשלום! 🙏"""
            
            success = send_sms(customer.phone_number, message)
            
            if success:
                payment.confirmation_sms_sent = True
                payment.confirmation_sms_sent_at = get_current_local_time()
                db.session.commit()
                
            return success
            
        except Exception as e:
            logger.error(f"שגיאה בשליחת אישור תשלום: {str(e)}")
            return False
    
    def send_payment_reminder(self, invoice_id: int) -> bool:
        """שליחת תזכורת תשלום"""
        try:
            invoice = Invoice.query.get(invoice_id)
            if not invoice:
                return False
            
            customer = invoice.customer
            if not customer or not customer.phone_number:
                return False
            
            # בדיקה אם החשבונית דורשת תזכורת
            if invoice.payment_status == 'paid':
                return False
            
            days_overdue = invoice.days_overdue
            reminder_type = "תזכורת תשלום"
            
            if days_overdue > 0:
                reminder_type = f"תזכורת איחור ({days_overdue} ימים)"
            
            message = f"""שלום {customer.name},

⏰ {reminder_type}

📋 חשבונית: {invoice.invoice_number}
💰 סכום: {invoice.amount_outstanding:,.0f} ₪
📅 תאריך תשלום: {invoice.due_date.strftime('%d/%m/%Y')}

👀 לצפיה בחשבונית ותשלום:
{get_base_url()}/invoice/{invoice.id}/view

נשמח להמשיך לשרת אותך 🙏"""
            
            success = send_sms(customer.phone_number, message)
            
            if success:
                invoice.reminder_count += 1
                invoice.last_reminder_sent = get_current_local_time()
                db.session.commit()
                logger.info(f"נשלחה תזכורת תשלום לחשבונית {invoice.invoice_number}")
                
            return success
            
        except Exception as e:
            logger.error(f"שגיאה בשליחת תזכורת תשלום: {str(e)}")
            return False
    
    def get_overdue_invoices(self, days_overdue: int = None) -> List[Invoice]:
        """קבלת חשבוניות באיחור"""
        try:
            current_date = get_current_local_time().date()
            
            query = Invoice.query.filter(
                Invoice.due_date < current_date,
                Invoice.payment_status.in_(['unpaid', 'partially_paid']),
                Invoice.status.in_([InvoiceStatus.SENT, InvoiceStatus.VIEWED, InvoiceStatus.PARTIALLY_PAID])
            )
            
            if days_overdue is not None:
                target_date = current_date - timedelta(days=days_overdue)
                query = query.filter(Invoice.due_date <= target_date)
            
            return query.order_by(Invoice.due_date.asc()).all()
            
        except Exception as e:
            logger.error(f"שגיאה בחיפוש חשבוניות באיחור: {str(e)}")
            return []
    
    def get_customer_invoices(self, customer_id: int, status: str = None) -> List[Invoice]:
        """קבלת חשבוניות של לקוח"""
        try:
            query = Invoice.query.filter_by(customer_id=customer_id)
            
            if status:
                query = query.filter_by(status=status)
                
            return query.order_by(Invoice.created_at.desc()).all()
            
        except Exception as e:
            logger.error(f"שגיאה בחיפוש חשבוניות ללקוח {customer_id}: {str(e)}")
            return []
    
    def get_business_category_invoices(self, business_category: str, 
                                     date_from: datetime = None, 
                                     date_to: datetime = None) -> List[Invoice]:
        """קבלת חשבוניות לפי קטגוריית עסק"""
        try:
            query = Invoice.query.filter_by(business_category=business_category)
            
            if date_from:
                query = query.filter(Invoice.created_at >= date_from)
            if date_to:
                query = query.filter(Invoice.created_at <= date_to)
                
            return query.order_by(Invoice.created_at.desc()).all()
            
        except Exception as e:
            logger.error(f"שגיאה בחיפוש חשבוניות לעסק {business_category}: {str(e)}")
            return []
    
    def get_invoice_statistics(self, business_category: str = None) -> Dict:
        """קבלת סטטיסטיקות חשבוניות"""
        try:
            query = Invoice.query
            
            if business_category:
                query = query.filter_by(business_category=business_category)
            
            invoices = query.all()
            
            stats = {
                'total_invoices': len(invoices),
                'total_amount': sum(inv.total for inv in invoices),
                'paid_amount': sum(inv.amount_paid for inv in invoices),
                'outstanding_amount': sum(inv.amount_outstanding for inv in invoices),
                'overdue_count': len([inv for inv in invoices if inv.is_overdue]),
                'draft_count': len([inv for inv in invoices if inv.status == InvoiceStatus.DRAFT]),
                'sent_count': len([inv for inv in invoices if inv.status == InvoiceStatus.SENT]),
                'paid_count': len([inv for inv in invoices if inv.status == InvoiceStatus.PAID])
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"שגיאה בחישוב סטטיסטיקות חשבוניות: {str(e)}")
            return {}


def get_base_url():
    """קבלת כתובת הבסיס של האתר"""
    import os
    return os.environ.get('APP_BASE_URL', 'https://3a34dfb4-303b-416e-974e-c7b867296333-00-328f3yh68mqi4.spock.replit.dev')