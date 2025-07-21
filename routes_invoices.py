"""
נתיבי ניהול חשבוניות - מתחבר לכל המודולים במערכת
"""

import logging
import os
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user

from app import db
from models import (
    Invoice, InvoiceItem, Payment, Customer, Order, Quote, PriceQuote,
    InvoiceStatus, PaymentStatus, PaymentMethod
)
from services.invoice_service import InvoiceService
from services.timezone_service import get_current_local_time
# from forms import InvoiceForm, PaymentForm  # נטען מאוחר יותר

logger = logging.getLogger(__name__)

# יצירת Blueprint
invoices_bp = Blueprint('invoices', __name__, url_prefix='/invoices')
invoice_service = InvoiceService()


@invoices_bp.route('/')
@login_required
def invoice_list():
    """רשימת חשבוניות"""
    try:
        # פילטרים
        status = request.args.get('status')
        business_category = request.args.get('business_category')
        customer_id = request.args.get('customer_id')
        date_from = request.args.get('date_from')
        date_to = request.args.get('date_to')
        
        # בנית שאילתה
        query = Invoice.query
        
        if status:
            query = query.filter_by(status=status)
        if business_category:
            query = query.filter_by(business_category=business_category)
        if customer_id:
            query = query.filter_by(customer_id=customer_id)
        if date_from:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(Invoice.created_at >= date_from_obj)
        if date_to:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d')
            query = query.filter(Invoice.created_at <= date_to_obj)
        
        # קבלת החשבוניות
        invoices = query.order_by(Invoice.created_at.desc()).all()
        
        # סטטיסטיקות
        stats = invoice_service.get_invoice_statistics(business_category)
        
        # חשבוניות באיחור
        overdue_invoices = invoice_service.get_overdue_invoices()
        
        # רשימת לקוחות לפילטר
        customers = Customer.query.order_by(Customer.name).all()
        
        return render_template('invoices/list.html',
                             invoices=invoices,
                             stats=stats,
                             overdue_invoices=overdue_invoices,
                             customers=customers,
                             current_filters={
                                 'status': status,
                                 'business_category': business_category,
                                 'customer_id': customer_id,
                                 'date_from': date_from,
                                 'date_to': date_to
                             })
                             
    except Exception as e:
        logger.error(f"שגיאה בטעינת רשימת חשבוניות: {str(e)}")
        flash(f"שגיאה בטעינת החשבוניות: {str(e)}", "error")
        return render_template('invoices/list.html', invoices=[], stats={})


@invoices_bp.route('/create')
@login_required
def create_invoice():
    """יצירת חשבונית חדשה"""
    try:
        # קבלת פרמטרים
        order_id = request.args.get('order_id')
        quote_id = request.args.get('quote_id')
        quote_type = request.args.get('quote_type', 'quote')
        customer_id = request.args.get('customer_id')
        
        # טיפול ביצירה מהזמנה
        if order_id:
            invoice, error = invoice_service.create_invoice_from_order(int(order_id))
            if error:
                flash(error, "error")
                return redirect(url_for('orders.order_detail', order_id=order_id))
            else:
                flash(f"נוצרה חשבונית {invoice.invoice_number} בהצלחה", "success")
                return redirect(url_for('invoices.invoice_detail', invoice_id=invoice.id))
        
        # טיפול ביצירה מהצעת מחיר
        if quote_id:
            invoice, error = invoice_service.create_invoice_from_quote(int(quote_id), quote_type)
            if error:
                flash(error, "error")
                return redirect(url_for('quotes.quote_detail', quote_id=quote_id))
            else:
                flash(f"נוצרה חשבונית {invoice.invoice_number} בהצלחה", "success")
                return redirect(url_for('invoices.invoice_detail', invoice_id=invoice.id))
        
        # טופס יצירה מותאמת
        customers = Customer.query.order_by(Customer.name).all()
        selected_customer = None
        
        if customer_id:
            selected_customer = Customer.query.get(customer_id)
        
        return render_template('invoices/create.html', 
                             customers=customers,
                             selected_customer=selected_customer)
                             
    except Exception as e:
        logger.error(f"שגיאה ביצירת חשבונית: {str(e)}")
        flash(f"שגיאה ביצירת החשבונית: {str(e)}", "error")
        return redirect(url_for('invoices.invoice_list'))


@invoices_bp.route('/create', methods=['POST'])
@login_required
def create_invoice_post():
    """עיבוד יצירת חשבונית מותאמת"""
    try:
        data = request.get_json()
        
        # בדיקת נתונים בסיסיים
        customer_id = data.get('customer_id')
        title = data.get('title')
        items = data.get('items', [])
        
        if not customer_id or not title or not items:
            return jsonify({'success': False, 'error': 'חסרים פרטים חובה'})
        
        # יצירת החשבונית
        invoice, error = invoice_service.create_custom_invoice(
            customer_id=int(customer_id),
            items=items,
            title=title,
            description=data.get('description', ''),
            due_days=data.get('due_days'),
            business_category=data.get('business_category')
        )
        
        if error:
            return jsonify({'success': False, 'error': error})
        
        return jsonify({
            'success': True,
            'invoice_id': invoice.id,
            'invoice_number': invoice.invoice_number,
            'redirect_url': url_for('invoices.invoice_detail', invoice_id=invoice.id)
        })
        
    except Exception as e:
        logger.error(f"שגיאה ביצירת חשבונית מותאמת: {str(e)}")
        return jsonify({'success': False, 'error': f'שגיאה ביצירת החשבונית: {str(e)}'})


@invoices_bp.route('/<int:invoice_id>')
@login_required
def invoice_detail(invoice_id):
    """פרטי חשבונית"""
    try:
        invoice = Invoice.query.get_or_404(invoice_id)
        
        # היסטוריית תשלומים
        payments = Payment.query.filter_by(invoice_id=invoice_id).order_by(Payment.payment_date.desc()).all()
        
        return render_template('invoices/detail.html', 
                             invoice=invoice,
                             payments=payments)
                             
    except Exception as e:
        logger.error(f"שגיאה בטעינת פרטי חשבונית {invoice_id}: {str(e)}")
        flash(f"שגיאה בטעינת החשבונית: {str(e)}", "error")
        return redirect(url_for('invoices.invoice_list'))


@invoices_bp.route('/<int:invoice_id>/view')
def invoice_view(invoice_id):
    """צפיה בחשבונית (ללא התחברות - ללקוחות)"""
    try:
        invoice = Invoice.query.get_or_404(invoice_id)
        
        # עדכון זמן צפיה
        if not invoice.viewed_at:
            invoice.viewed_at = get_current_local_time()
            if invoice.status == InvoiceStatus.SENT:
                invoice.status = InvoiceStatus.VIEWED
            db.session.commit()
        
        return render_template('invoices/view.html', invoice=invoice)
        
    except Exception as e:
        logger.error(f"שגיאה בצפיה בחשבונית {invoice_id}: {str(e)}")
        return render_template('error.html', error="חשבונית לא נמצאה"), 404


@invoices_bp.route('/<int:invoice_id>/send', methods=['POST'])
@login_required
def send_invoice(invoice_id):
    """שליחת חשבונית ב-SMS"""
    try:
        custom_message = request.form.get('custom_message')
        
        success = invoice_service.send_invoice_sms(invoice_id, custom_message)
        
        if success:
            flash("החשבונית נשלחה בהצלחה", "success")
        else:
            flash("שגיאה בשליחת החשבונית", "error")
            
        return redirect(url_for('invoices.invoice_detail', invoice_id=invoice_id))
        
    except Exception as e:
        logger.error(f"שגיאה בשליחת חשבונית {invoice_id}: {str(e)}")
        flash(f"שגיאה בשליחת החשבונית: {str(e)}", "error")
        return redirect(url_for('invoices.invoice_detail', invoice_id=invoice_id))


@invoices_bp.route('/<int:invoice_id>/pay')
def invoice_payment(invoice_id):
    """דף תשלום חשבונית (ללקוחות)"""
    try:
        invoice = Invoice.query.get_or_404(invoice_id)
        
        if invoice.payment_status == 'paid':
            return render_template('invoices/already_paid.html', invoice=invoice)
        
        # העברת מפתח PayPal לתבנית
        paypal_client_id = os.environ.get('PAYPAL_CLIENT_ID')
        
        return render_template('invoices/payment.html', 
                             invoice=invoice, 
                             paypal_client_id=paypal_client_id)
        
    except Exception as e:
        logger.error(f"שגיאה בטעינת דף תשלום לחשבונית {invoice_id}: {str(e)}")
        return render_template('error.html', error="חשבונית לא נמצאה"), 404


@invoices_bp.route('/<int:invoice_id>/process-payment', methods=['POST'])
def process_payment(invoice_id):
    """עיבוד תשלום חשבונית"""
    try:
        invoice = Invoice.query.get_or_404(invoice_id)
        payment_data = request.get_json()
        
        if not payment_data:
            return jsonify({'success': False, 'message': 'נתונים חסרים'}), 400
        
        payment_method = payment_data.get('payment_method')
        amount = float(payment_data.get('amount', 0))
        status = payment_data.get('status', 'pending')
        
        if amount <= 0:
            return jsonify({'success': False, 'message': 'סכום לא תקין'}), 400
        
        # יצירת רישום תשלום
        payment = Payment(
            invoice_id=invoice.id,
            customer_id=invoice.customer_id,
            amount=amount,
            payment_method=payment_method,
            payment_date=get_current_local_time(),
            status=status,
            external_transaction_id=payment_data.get('transaction_id'),
            notes=payment_data.get('notes', ''),
            reference_number=payment_data.get('reference_number', '')
        )
        
        db.session.add(payment)
        
        # עדכון סטטוס החשבונית
        if payment_method == 'paypal' and status == 'completed':
            invoice.payment_status = 'paid'
            invoice.amount_paid = invoice.amount_paid + amount
            invoice.payment_date = get_current_local_time()
        elif payment_method == 'bank_transfer':
            invoice.payment_status = 'pending_verification'
            invoice.notes = (invoice.notes or '') + f"\nהעברה בנקאית דווחה ב-{get_current_local_time().strftime('%d/%m/%Y %H:%M')}"
        
        db.session.commit()
        
        logger.info(f"תשלום נרשם לחשבונית {invoice_id}: {payment_method}, סכום: {amount}")
        
        return jsonify({
            'success': True, 
            'message': 'התשלום נרשם בהצלחה',
            'payment_id': payment.id
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"שגיאה בעיבוד תשלום לחשבונית {invoice_id}: {str(e)}")
        return jsonify({'success': False, 'message': 'שגיאה בעיבוד התשלום'}), 500


@invoices_bp.route('/<int:invoice_id>/payment-success')
def payment_success(invoice_id):
    """דף אישור תשלום"""
    try:
        invoice = Invoice.query.get_or_404(invoice_id)
        return render_template('invoices/payment_success.html', invoice=invoice)
    except Exception as e:
        logger.error(f"שגיאה בטעינת דף אישור תשלום לחשבונית {invoice_id}: {str(e)}")
        return render_template('error.html', error="חשבונית לא נמצאה"), 404


@invoices_bp.route('/<int:invoice_id>/payment-pending')
def payment_pending(invoice_id):
    """דף המתנה לאישור תשלום"""
    try:
        invoice = Invoice.query.get_or_404(invoice_id)
        return render_template('invoices/payment_pending.html', invoice=invoice)
    except Exception as e:
        logger.error(f"שגיאה בטעינת דף המתנה לתשלום לחשבונית {invoice_id}: {str(e)}")
        return render_template('error.html', error="חשבונית לא נמצאה"), 404


# רישום Blueprint בבסיס הנתונים
def register_invoice_routes(app):
    """רישום נתיבי חשבוניות באפליקציה"""
    app.register_blueprint(invoices_bp)


@invoices_bp.route('/<int:invoice_id>/record_payment', methods=['POST'])
@login_required
def record_payment(invoice_id):
    """רישום תשלום עבור חשבונית"""
    try:
        data = request.get_json()
        
        amount = float(data.get('amount', 0))
        payment_method = data.get('payment_method', PaymentMethod.BANK_TRANSFER)
        reference_number = data.get('reference_number')
        notes = data.get('notes')
        
        if amount <= 0:
            return jsonify({'success': False, 'error': 'סכום התשלום חייב להיות חיובי'})
        
        payment, error = invoice_service.record_payment(
            invoice_id=invoice_id,
            amount=amount,
            payment_method=payment_method,
            reference_number=reference_number,
            notes=notes
        )
        
        if error:
            return jsonify({'success': False, 'error': error})
        
        return jsonify({
            'success': True,
            'payment_id': payment.id,
            'payment_number': payment.payment_number,
            'message': 'התשלום נרשם בהצלחה'
        })
        
    except Exception as e:
        logger.error(f"שגיאה ברישום תשלום לחשבונית {invoice_id}: {str(e)}")
        return jsonify({'success': False, 'error': f'שגיאה ברישום התשלום: {str(e)}'})


@invoices_bp.route('/<int:invoice_id>/reminder', methods=['POST'])
@login_required
def send_reminder(invoice_id):
    """שליחת תזכורת תשלום"""
    try:
        success = invoice_service.send_payment_reminder(invoice_id)
        
        if success:
            flash("התזכורת נשלחה בהצלחה", "success")
        else:
            flash("שגיאה בשליחת התזכורת", "error")
            
        return redirect(url_for('invoices.invoice_detail', invoice_id=invoice_id))
        
    except Exception as e:
        logger.error(f"שגיאה בשליחת תזכורת לחשבונית {invoice_id}: {str(e)}")
        flash(f"שגיאה בשליחת התזכורת: {str(e)}", "error")
        return redirect(url_for('invoices.invoice_detail', invoice_id=invoice_id))


@invoices_bp.route('/<int:invoice_id>/edit')
@login_required
def edit_invoice(invoice_id):
    """עריכת חשבונית"""
    try:
        invoice = Invoice.query.get_or_404(invoice_id)
        
        # בדיקה שהחשבונית ניתנת לעריכה
        if invoice.status not in [InvoiceStatus.DRAFT]:
            flash("לא ניתן לערוך חשבונית שכבר נשלחה", "error")
            return redirect(url_for('invoices.invoice_detail', invoice_id=invoice_id))
        
        customers = Customer.query.order_by(Customer.name).all()
        
        return render_template('invoices/edit.html', 
                             invoice=invoice,
                             customers=customers)
                             
    except Exception as e:
        logger.error(f"שגיאה בטעינת עריכת חשבונית {invoice_id}: {str(e)}")
        flash(f"שגיאה בטעינת החשבונית: {str(e)}", "error")
        return redirect(url_for('invoices.invoice_list'))


@invoices_bp.route('/<int:invoice_id>/delete', methods=['POST'])
@login_required
def delete_invoice(invoice_id):
    """מחיקת חשבונית"""
    try:
        invoice = Invoice.query.get_or_404(invoice_id)
        
        # בדיקה שהחשבונית ניתנת למחיקה
        if invoice.status not in [InvoiceStatus.DRAFT]:
            return jsonify({'success': False, 'error': 'לא ניתן למחוק חשבונית שכבר נשלחה'})
        
        invoice_number = invoice.invoice_number
        db.session.delete(invoice)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'חשבונית {invoice_number} נמחקה בהצלחה'
        })
        
    except Exception as e:
        logger.error(f"שגיאה במחיקת חשבונית {invoice_id}: {str(e)}")
        return jsonify({'success': False, 'error': f'שגיאה במחיקת החשבונית: {str(e)}'})


@invoices_bp.route('/overdue')
@login_required
def overdue_invoices():
    """חשבוניות באיחור"""
    try:
        # פילטר ימי איחור
        days_overdue = request.args.get('days_overdue', type=int)
        
        overdue_invoices = invoice_service.get_overdue_invoices(days_overdue)
        
        return render_template('invoices/overdue.html', 
                             overdue_invoices=overdue_invoices,
                             days_filter=days_overdue)
                             
    except Exception as e:
        logger.error(f"שגיאה בטעינת חשבוניות באיחור: {str(e)}")
        flash(f"שגיאה בטעינת החשבוניות: {str(e)}", "error")
        return render_template('invoices/overdue.html', overdue_invoices=[])


@invoices_bp.route('/bulk_reminders', methods=['POST'])
@login_required
def send_bulk_reminders():
    """שליחת תזכורות מרובות"""
    try:
        data = request.get_json()
        invoice_ids = data.get('invoice_ids', [])
        
        success_count = 0
        error_count = 0
        
        for invoice_id in invoice_ids:
            success = invoice_service.send_payment_reminder(invoice_id)
            if success:
                success_count += 1
            else:
                error_count += 1
        
        return jsonify({
            'success': True,
            'success_count': success_count,
            'error_count': error_count,
            'message': f'נשלחו {success_count} תזכורות בהצלחה'
        })
        
    except Exception as e:
        logger.error(f"שגיאה בשליחת תזכורות מרובות: {str(e)}")
        return jsonify({'success': False, 'error': f'שגיאה בשליחת התזכורות: {str(e)}'})


# API endpoints for integration

@invoices_bp.route('/api/customer/<int:customer_id>/invoices')
@login_required
def api_customer_invoices(customer_id):
    """API - חשבוניות של לקוח"""
    try:
        status = request.args.get('status')
        invoices = invoice_service.get_customer_invoices(customer_id, status)
        
        invoices_data = []
        for invoice in invoices:
            invoices_data.append({
                'id': invoice.id,
                'invoice_number': invoice.invoice_number,
                'title': invoice.title,
                'total': invoice.total,
                'status': invoice.status,
                'payment_status': invoice.payment_status,
                'due_date': invoice.due_date.isoformat() if invoice.due_date else None,
                'created_at': invoice.created_at.isoformat() if invoice.created_at else None,
                'is_overdue': invoice.is_overdue,
                'amount_outstanding': invoice.amount_outstanding
            })
        
        return jsonify({
            'success': True,
            'invoices': invoices_data
        })
        
    except Exception as e:
        logger.error(f"שגיאה בקבלת חשבוניות ללקוח {customer_id}: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})


@invoices_bp.route('/api/stats')
@login_required
def api_invoice_stats():
    """API - סטטיסטיקות חשבוניות"""
    try:
        business_category = request.args.get('business_category')
        stats = invoice_service.get_invoice_statistics(business_category)
        
        return jsonify({
            'success': True,
            'stats': stats
        })
        
    except Exception as e:
        logger.error(f"שגיאה בקבלת סטטיסטיקות חשבוניות: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})


def register_invoice_routes(app):
    """רישום נתיבי החשבוניות באפליקציה"""
    app.register_blueprint(invoices_bp)
    logger.info("נרשמו נתיבי ניהול החשבוניות בהצלחה")