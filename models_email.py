"""
מודלים למערכת מייל מתקדמת
מודלים לניהול מיילים, תבניות והקמפיינים
"""

import json
from datetime import datetime
from enum import Enum
from app import db
from services.datetime_service import now as local_now


class EmailStatus(Enum):
    """סטטוסים עבור מיילים"""
    DRAFT = 'draft'
    PENDING = 'pending' 
    SENT = 'sent'
    DELIVERED = 'delivered'
    OPENED = 'opened'
    CLICKED = 'clicked'
    BOUNCED = 'bounced'
    FAILED = 'failed'
    UNSUBSCRIBED = 'unsubscribed'


class EmailTemplate(db.Model):
    """תבניות מייל עבור קמפיינים שונים"""
    __tablename__ = 'email_template'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    
    # תוכן המייל
    html_content = db.Column(db.Text, nullable=True)  # תוכן HTML
    text_content = db.Column(db.Text, nullable=True)  # תוכן טקסט רגיל
    
    # מטדטא
    description = db.Column(db.String(300), nullable=True)
    category = db.Column(db.String(50), nullable=True)  # welcome, follow_up, marketing, etc.
    business_category = db.Column(db.String(50), nullable=True)  # real_estate, web_development, etc.
    
    # מותג
    brand_id = db.Column(db.Integer, db.ForeignKey('brand.id'), nullable=True)
    brand = db.relationship('Brand', backref='email_templates')
    
    # משתנים זמינים בתבנית
    available_variables = db.Column(db.JSON, nullable=True)  # [{name, description, default_value}]
    
    # הגדרות תבנית
    is_active = db.Column(db.Boolean, default=True)
    is_default = db.Column(db.Boolean, default=False)
    
    # זמנים
    created_at = db.Column(db.DateTime, default=local_now)
    updated_at = db.Column(db.DateTime, default=local_now, onupdate=local_now)
    
    def render_subject(self, variables=None):
        """רינדור נושא המייל עם משתנים"""
        if not variables:
            variables = {}
            
        subject = self.subject
        for key, value in variables.items():
            placeholder = f"{{{key}}}"
            if placeholder in subject:
                subject = subject.replace(placeholder, str(value))
        
        return subject
    
    def render_content(self, variables=None, content_type='html'):
        """רינדור תוכן המייל עם משתנים"""
        if not variables:
            variables = {}
            
        content = self.html_content if content_type == 'html' else self.text_content
        if not content:
            return ""
            
        for key, value in variables.items():
            placeholder = f"{{{key}}}"
            if placeholder in content:
                content = content.replace(placeholder, str(value))
        
        return content
    
    def __repr__(self):
        return f'<EmailTemplate {self.name}>'


class EmailCampaign(db.Model):
    """קמפיין מייל"""
    __tablename__ = 'email_campaign'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    
    # תבנית המייל
    template_id = db.Column(db.Integer, db.ForeignKey('email_template.id'), nullable=False)
    template = db.relationship('EmailTemplate', backref='campaigns')
    
    # מותג
    brand_id = db.Column(db.Integer, db.ForeignKey('brand.id'), nullable=True)
    brand = db.relationship('Brand', backref='email_campaigns')
    
    # הגדרות קמפיין
    sender_name = db.Column(db.String(100), nullable=False, default='BDNHOST')
    sender_email = db.Column(db.String(100), nullable=False, default='info@bdnhost.net')
    reply_to_email = db.Column(db.String(100), nullable=True)
    
    # סטטוס וזמנים
    status = db.Column(db.Enum(EmailStatus), default=EmailStatus.DRAFT)
    scheduled_at = db.Column(db.DateTime, nullable=True)
    sent_at = db.Column(db.DateTime, nullable=True)
    
    # סטטיסטיקות
    total_recipients = db.Column(db.Integer, default=0)
    emails_sent = db.Column(db.Integer, default=0)
    emails_delivered = db.Column(db.Integer, default=0)
    emails_opened = db.Column(db.Integer, default=0)
    emails_clicked = db.Column(db.Integer, default=0)
    emails_bounced = db.Column(db.Integer, default=0)
    emails_failed = db.Column(db.Integer, default=0)
    
    # זמנים
    created_at = db.Column(db.DateTime, default=local_now)
    updated_at = db.Column(db.DateTime, default=local_now, onupdate=local_now)
    
    @property 
    def open_rate(self):
        """שיעור פתיחות"""
        if self.emails_delivered == 0:
            return 0
        return round((self.emails_opened / self.emails_delivered) * 100, 2)
    
    @property
    def click_rate(self):
        """שיעור קליקים"""
        if self.emails_delivered == 0:
            return 0
        return round((self.emails_clicked / self.emails_delivered) * 100, 2)
    
    @property
    def bounce_rate(self):
        """שיעור החזרות"""
        if self.total_recipients == 0:
            return 0
        return round((self.emails_bounced / self.total_recipients) * 100, 2)
    
    def __repr__(self):
        return f'<EmailCampaign {self.name}>'


class EmailMessage(db.Model):
    """מייל בודד ששלח כחלק מקמפיין או באופן עצמאי"""
    __tablename__ = 'email_message'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # קמפיין (אם רלוונטי)
    campaign_id = db.Column(db.Integer, db.ForeignKey('email_campaign.id'), nullable=True)
    campaign = db.relationship('EmailCampaign', backref='email_messages')
    
    # מותג
    brand_id = db.Column(db.Integer, db.ForeignKey('brand.id'), nullable=True)
    brand = db.relationship('Brand', backref='email_messages')
    
    # נמען
    recipient_email = db.Column(db.String(100), nullable=False)
    recipient_name = db.Column(db.String(100), nullable=True)
    
    # קשר ללקוח או ליד
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=True)
    customer = db.relationship('Customer', backref='email_messages')
    lead_id = db.Column(db.Integer, db.ForeignKey('lead.id'), nullable=True)
    lead = db.relationship('Lead', backref='email_messages')
    
    # שולח
    sender_name = db.Column(db.String(100), nullable=False)
    sender_email = db.Column(db.String(100), nullable=False)
    reply_to_email = db.Column(db.String(100), nullable=True)
    
    # תוכן המייל
    subject = db.Column(db.String(200), nullable=False)
    html_content = db.Column(db.Text, nullable=True)
    text_content = db.Column(db.Text, nullable=True)
    
    # מזהים חיצוניים
    sendgrid_message_id = db.Column(db.String(100), nullable=True)  # Message ID מ-SendGrid
    tracking_id = db.Column(db.String(50), nullable=True)  # מזהה מעקב פנימי
    
    # סטטוס ואירועים
    status = db.Column(db.Enum(EmailStatus), default=EmailStatus.PENDING)
    sent_at = db.Column(db.DateTime, nullable=True)
    delivered_at = db.Column(db.DateTime, nullable=True)
    opened_at = db.Column(db.DateTime, nullable=True)
    first_clicked_at = db.Column(db.DateTime, nullable=True)
    bounced_at = db.Column(db.DateTime, nullable=True)
    failed_at = db.Column(db.DateTime, nullable=True)
    
    # מידע נוסף
    bounce_reason = db.Column(db.String(255), nullable=True)
    failure_reason = db.Column(db.String(255), nullable=True)
    user_agent = db.Column(db.String(300), nullable=True)  # מפתיחת המייל
    click_count = db.Column(db.Integer, default=0)  # מספר קליקים
    
    # זמנים
    created_at = db.Column(db.DateTime, default=local_now)
    updated_at = db.Column(db.DateTime, default=local_now, onupdate=local_now)
    
    def mark_as_sent(self, sendgrid_message_id=None):
        """סימון המייל כנשלח"""
        self.status = EmailStatus.SENT
        self.sent_at = local_now()
        if sendgrid_message_id:
            self.sendgrid_message_id = sendgrid_message_id
        self.updated_at = local_now()
    
    def mark_as_delivered(self):
        """סימון המייל כנמסר"""
        self.status = EmailStatus.DELIVERED
        self.delivered_at = local_now()
        self.updated_at = local_now()
    
    def mark_as_opened(self, user_agent=None):
        """סימון המייל כנפתח"""
        if self.status != EmailStatus.OPENED:
            self.status = EmailStatus.OPENED
            self.opened_at = local_now()
            if user_agent:
                self.user_agent = user_agent
            self.updated_at = local_now()
    
    def mark_as_clicked(self):
        """סימון קליק במייל"""
        if not self.first_clicked_at:
            self.first_clicked_at = local_now()
        self.click_count += 1
        self.status = EmailStatus.CLICKED
        self.updated_at = local_now()
    
    def mark_as_bounced(self, reason=None):
        """סימון המייל כחזר"""
        self.status = EmailStatus.BOUNCED
        self.bounced_at = local_now()
        if reason:
            self.bounce_reason = reason
        self.updated_at = local_now()
    
    def mark_as_failed(self, reason=None):
        """סימון המייל כנכשל"""
        self.status = EmailStatus.FAILED
        self.failed_at = local_now()
        if reason:
            self.failure_reason = reason
        self.updated_at = local_now()
    
    def __repr__(self):
        return f'<EmailMessage to {self.recipient_email}>'


class EmailUnsubscribe(db.Model):
    """רשימת הסרות מהרשמה למיילים"""
    __tablename__ = 'email_unsubscribe'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), nullable=False, unique=True)
    
    # קשר ללקוח
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=True)
    customer = db.relationship('Customer', backref='email_unsubscribes')
    
    # סיבת הסרה
    reason = db.Column(db.String(100), nullable=True)  # user_request, bounce, complaint, etc.
    notes = db.Column(db.Text, nullable=True)
    
    # זמנים
    unsubscribed_at = db.Column(db.DateTime, default=local_now)
    created_at = db.Column(db.DateTime, default=local_now)
    
    @classmethod
    def is_unsubscribed(cls, email):
        """בדיקה אם מייל מסוים מבוטל מהרשמה"""
        return cls.query.filter_by(email=email.lower()).first() is not None
    
    @classmethod
    def add_unsubscribe(cls, email, reason=None, notes=None, customer_id=None):
        """הוספת מייל לרשימת ביטול הרשמה"""
        existing = cls.query.filter_by(email=email.lower()).first()
        if not existing:
            unsubscribe = cls(
                email=email.lower(),
                reason=reason,
                notes=notes,
                customer_id=customer_id
            )
            db.session.add(unsubscribe)
            db.session.commit()
            return unsubscribe
        return existing
    
    def __repr__(self):
        return f'<EmailUnsubscribe {self.email}>'


class EmailSettings(db.Model):
    """הגדרות מערכת המייל"""
    __tablename__ = 'email_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # הגדרות SMTP
    smtp_server = db.Column(db.String(200), default='localhost')
    smtp_port = db.Column(db.Integer, default=587)
    smtp_username = db.Column(db.String(100), default='info@bdnhost.net')
    smtp_password = db.Column(db.String(200), nullable=True)
    smtp_use_tls = db.Column(db.Boolean, default=True)
    smtp_from_email = db.Column(db.String(100), default='info@bdnhost.net')
    smtp_from_name = db.Column(db.String(100), default='BDNHOST')
    
    # הגדרות כלליות
    daily_send_limit = db.Column(db.Integer, default=100)  # מגבלת שליחה יומית
    hourly_send_limit = db.Column(db.Integer, default=10)   # מגבלת שליחה שעתית
    
    # הגדרות מעקב
    enable_open_tracking = db.Column(db.Boolean, default=True)
    enable_click_tracking = db.Column(db.Boolean, default=True)
    
    # זמנים
    created_at = db.Column(db.DateTime, default=local_now)
    updated_at = db.Column(db.DateTime, default=local_now, onupdate=local_now)
    
    @classmethod
    def get_settings(cls):
        """קבלת הגדרות המערכת או יצירת ברירת מחדל"""
        settings = cls.query.first()
        if not settings:
            settings = cls()
            db.session.add(settings)
            db.session.commit()
        return settings
    
    def __repr__(self):
        return f'<EmailSettings>'