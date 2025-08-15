"""
נתיבי מערכת המייל
דפים וAPI לניהול מיילים, תבניות וקמפיינים
"""

import logging
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime, timedelta

from models import Customer, Lead, Brand, db
from models_email import EmailTemplate, EmailCampaign, EmailMessage, EmailUnsubscribe, EmailSettings, EmailStatus
from services.email_service import email_service
from services.datetime_service import now as local_now

logger = logging.getLogger(__name__)

# יצירת Blueprint
email_bp = Blueprint('email', __name__)


@email_bp.route('/email')
@login_required
def email_dashboard():
    """לוח המחוונים של מערכת המייל"""
    try:
        # סטטיסטיקות אחרונות
        stats = email_service.get_email_statistics(7)  # שבוע אחרון
        
        # מיילים אחרונים
        recent_emails = EmailMessage.query.order_by(
            EmailMessage.created_at.desc()
        ).limit(10).all()
        
        # תבניות פעילות
        active_templates = EmailTemplate.query.filter_by(
            is_active=True
        ).order_by(EmailTemplate.created_at.desc()).limit(5).all()
        
        # קמפיינים פעילים
        active_campaigns = EmailCampaign.query.filter(
            EmailCampaign.status.in_([EmailStatus.PENDING, EmailStatus.SENT])
        ).order_by(EmailCampaign.created_at.desc()).limit(5).all()
        
        # בדיקת זמינות השירות
        service_available = email_service.is_available()
        
        return render_template('email/dashboard.html',
                             stats=stats,
                             recent_emails=recent_emails,
                             active_templates=active_templates,
                             active_campaigns=active_campaigns,
                             service_available=service_available)
    
    except Exception as e:
        logger.error(f"Error loading email dashboard: {str(e)}")
        flash(f'שגיאה בטעינת לוח המחוונים: {str(e)}', 'danger')
        return render_template('email/dashboard.html',
                             stats={},
                             recent_emails=[],
                             active_templates=[],
                             active_campaigns=[],
                             service_available=False)


@email_bp.route('/email/templates')
@login_required
def email_templates():
    """ניהול תבניות מייל"""
    try:
        templates = EmailTemplate.query.order_by(EmailTemplate.created_at.desc()).all()
        brands = Brand.query.all()
        
        return render_template('email/templates.html',
                             templates=templates,
                             brands=brands)
    
    except Exception as e:
        logger.error(f"Error loading email templates: {str(e)}")
        flash(f'שגיאה בטעינת תבניות: {str(e)}', 'danger')
        return render_template('email/templates.html',
                             templates=[],
                             brands=[])


@email_bp.route('/email/templates/create', methods=['GET', 'POST'])
@login_required
def create_email_template():
    """יצירת תבנית מייל חדשה"""
    if request.method == 'GET':
        brands = Brand.query.all()
        return render_template('email/create_template.html', brands=brands)
    
    try:
        # קבלת נתונים מהטופס
        name = request.form.get('name', '').strip()
        subject = request.form.get('subject', '').strip()
        html_content = request.form.get('html_content', '').strip()
        text_content = request.form.get('text_content', '').strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', '').strip()
        brand_id = request.form.get('brand_id')
        
        # בדיקות תקינות
        if not name:
            flash('שם התבנית הוא שדה חובה', 'danger')
            return redirect(url_for('email.create_email_template'))
        
        if not subject:
            flash('נושא המייל הוא שדה חובה', 'danger')
            return redirect(url_for('email.create_email_template'))
        
        if not html_content and not text_content:
            flash('יש להזין תוכן HTML או תוכן טקסט', 'danger')
            return redirect(url_for('email.create_email_template'))
        
        # יצירת התבנית
        template = EmailTemplate(
            name=name,
            subject=subject,
            html_content=html_content if html_content else None,
            text_content=text_content if text_content else None,
            description=description if description else None,
            category=category if category else None,
            brand_id=int(brand_id) if brand_id else None
        )
        
        db.session.add(template)
        db.session.commit()
        
        flash(f'תבנית "{name}" נוצרה בהצלחה!', 'success')
        return redirect(url_for('email.email_templates'))
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating email template: {str(e)}")
        flash(f'שגיאה ביצירת התבנית: {str(e)}', 'danger')
        return redirect(url_for('email.create_email_template'))


@email_bp.route('/email/send-single', methods=['POST'])
@login_required
def send_single_email():
    """שליחת מייל בודד"""
    try:
        data = request.get_json()
        
        recipient_email = data.get('recipient_email', '').strip()
        subject = data.get('subject', '').strip()
        html_content = data.get('html_content', '').strip()
        text_content = data.get('text_content', '').strip()
        recipient_name = data.get('recipient_name', '').strip()
        
        # בדיקות תקינות
        if not recipient_email or '@' not in recipient_email:
            return jsonify({
                'success': False,
                'error': 'כתובת מייל לא תקינה'
            }), 400
        
        if not subject:
            return jsonify({
                'success': False,
                'error': 'נושא המייל הוא שדה חובה'
            }), 400
        
        if not html_content and not text_content:
            return jsonify({
                'success': False,
                'error': 'יש להזין תוכן למייל'
            }), 400
        
        # שליחת המייל
        success, message = email_service.send_email(
            recipient_email=recipient_email,
            subject=subject,
            html_content=html_content or '',
            text_content=text_content or '',
            recipient_name=recipient_name or ''
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'error': message
            }), 500
    
    except Exception as e:
        logger.error(f"Error sending single email: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה בשליחת המייל: {str(e)}'
        }), 500


@email_bp.route('/email/send-to-customer', methods=['POST'])
@login_required
def send_email_to_customer():
    """שליחת מייל ללקוח"""
    try:
        data = request.get_json()
        
        customer_id = data.get('customer_id')
        template_id = data.get('template_id')
        variables = data.get('variables', {})
        
        if not customer_id:
            return jsonify({
                'success': False,
                'error': 'מזהה לקוח נדרש'
            }), 400
        
        if not template_id:
            return jsonify({
                'success': False,
                'error': 'מזהה תבנית נדרש'
            }), 400
        
        # שליחת המייל
        success, message = email_service.send_to_customer(
            customer_id=int(customer_id),
            template_id=int(template_id),
            variables=variables
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'error': message
            }), 500
    
    except Exception as e:
        logger.error(f"Error sending email to customer: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה בשליחת המייל: {str(e)}'
        }), 500


@email_bp.route('/email/send-to-lead', methods=['POST'])
@login_required
def send_email_to_lead():
    """שליחת מייל לליד"""
    try:
        data = request.get_json()
        
        lead_id = data.get('lead_id')
        template_id = data.get('template_id')
        variables = data.get('variables', {})
        
        if not lead_id:
            return jsonify({
                'success': False,
                'error': 'מזהה ליד נדרש'
            }), 400
        
        if not template_id:
            return jsonify({
                'success': False,
                'error': 'מזהה תבנית נדרש'
            }), 400
        
        # שליחת המייל
        success, message = email_service.send_to_lead(
            lead_id=int(lead_id),
            template_id=int(template_id),
            variables=variables
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': message
            })
        else:
            return jsonify({
                'success': False,
                'error': message
            }), 500
    
    except Exception as e:
        logger.error(f"Error sending email to lead: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה בשליחת המייל: {str(e)}'
        }), 500


@email_bp.route('/email/statistics')
@login_required
def email_statistics():
    """דף סטטיסטיקות מייל"""
    try:
        # סטטיסטיקות לתקופות שונות
        stats_7d = email_service.get_email_statistics(7)
        stats_30d = email_service.get_email_statistics(30)
        stats_90d = email_service.get_email_statistics(90)
        
        # מיילים לפי סטטוס
        status_breakdown = {}
        for status in EmailStatus:
            count = EmailMessage.query.filter_by(status=status).count()
            status_breakdown[status.value] = count
        
        # טופ דומיינים
        top_domains_query = db.session.query(
            db.func.substr(EmailMessage.recipient_email, 
                         db.func.instr(EmailMessage.recipient_email, '@') + 1).label('domain'),
            db.func.count().label('count')
        ).group_by('domain').order_by(db.func.count().desc()).limit(10).all()
        
        top_domains = [{'domain': domain, 'count': count} for domain, count in top_domains_query]
        
        return render_template('email/statistics.html',
                             stats_7d=stats_7d,
                             stats_30d=stats_30d,
                             stats_90d=stats_90d,
                             status_breakdown=status_breakdown,
                             top_domains=top_domains)
    
    except Exception as e:
        logger.error(f"Error loading email statistics: {str(e)}")
        flash(f'שגיאה בטעינת הסטטיסטיקות: {str(e)}', 'danger')
        return render_template('email/statistics.html',
                             stats_7d={},
                             stats_30d={},
                             stats_90d={},
                             status_breakdown={},
                             top_domains=[])


@email_bp.route('/email/messages')
@login_required
def email_messages():
    """רשימת כל המיילים"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = 50
        
        messages = EmailMessage.query.order_by(
            EmailMessage.created_at.desc()
        ).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return render_template('email/messages.html', messages=messages)
    
    except Exception as e:
        logger.error(f"Error loading email messages: {str(e)}")
        flash(f'שגיאה בטעינת המיילים: {str(e)}', 'danger')
        return render_template('email/messages.html', messages=None)


@email_bp.route('/email/unsubscribe/<email>')
def unsubscribe_email(email):
    """הסרת הרשמה ממיילים"""
    try:
        # הוספה לרשימת ביטול הרשמה
        EmailUnsubscribe.add_unsubscribe(
            email=email,
            reason='user_request',
            notes='הוסר דרך קישור במייל'
        )
        
        return render_template('email/unsubscribed.html', email=email)
    
    except Exception as e:
        logger.error(f"Error unsubscribing email {email}: {str(e)}")
        return render_template('email/unsubscribe_error.html', error=str(e))


@email_bp.route('/email/settings', methods=['GET', 'POST'])
@login_required
def email_settings():
    """הגדרות מערכת המייל"""
    if request.method == 'GET':
        settings = EmailSettings.get_settings()
        return render_template('email/settings.html', settings=settings)
    
    try:
        # עדכון הגדרות
        settings = EmailSettings.get_settings()
        
        settings.smtp_from_email = request.form.get('from_email', '').strip()
        settings.smtp_from_name = request.form.get('from_name', '').strip()
        settings.smtp_server = request.form.get('smtp_server', 'localhost').strip()
        settings.smtp_port = int(request.form.get('smtp_port', 587))
        settings.smtp_username = request.form.get('smtp_username', '').strip()
        settings.smtp_password = request.form.get('smtp_password', '').strip()
        settings.smtp_use_tls = 'use_tls' in request.form
        settings.daily_send_limit = int(request.form.get('daily_limit', 100))
        settings.hourly_send_limit = int(request.form.get('hourly_limit', 10))
        settings.enable_open_tracking = 'open_tracking' in request.form
        settings.enable_click_tracking = 'click_tracking' in request.form
        
        db.session.commit()
        
        flash('הגדרות המייל עודכנו בהצלחה!', 'success')
        return redirect(url_for('email.email_settings'))
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error updating email settings: {str(e)}")
        flash(f'שגיאה בעדכון ההגדרות: {str(e)}', 'danger')
        return redirect(url_for('email.email_settings'))


def register_email_routes(app):
    """רישום נתיבי מערכת המייל"""
    try:
        app.register_blueprint(email_bp)
        logger.info("Email routes registered successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to register email routes: {str(e)}")
        return False