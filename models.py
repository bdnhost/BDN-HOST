from datetime import datetime
from enum import Enum
from app import db


class PhoneNumber(db.Model):
    """Phone numbers that interact with the system"""
    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100))
    country_code = db.Column(db.String(5))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_blocked = db.Column(db.Boolean, default=False)
    
    # Relationships
    messages_sent = db.relationship('Message', backref='sender', foreign_keys='Message.sender_id')
    threads = db.relationship('Thread', backref='phone_number')
    
    def __repr__(self):
        return f'<PhoneNumber {self.number}>'


class Thread(db.Model):
    """Conversation threads between the system and a phone number"""
    id = db.Column(db.Integer, primary_key=True)
    phone_number_id = db.Column(db.Integer, db.ForeignKey('phone_number.id'), nullable=False)
    subject = db.Column(db.String(200))
    status = db.Column(db.String(20), default='active')  # active, closed, archived
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    messages = db.relationship('Message', backref='thread', lazy='dynamic')
    
    def __repr__(self):
        return f'<Thread {self.id} with {self.phone_number.number}>'


class Message(db.Model):
    """Individual SMS messages"""
    id = db.Column(db.Integer, primary_key=True)
    thread_id = db.Column(db.Integer, db.ForeignKey('thread.id'), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('phone_number.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    direction = db.Column(db.String(10), nullable=False)  # 'inbound' or 'outbound'
    status = db.Column(db.String(20), default='received')  # received, sent, delivered, failed
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    external_id = db.Column(db.String(100))  # ID from external SMS service
    ticket_id = db.Column(db.String(100))  # Ticket ID from external systems like N8N
    
    # AI analysis fields
    sentiment = db.Column(db.String(20))  # positive, negative, neutral, mixed
    intent = db.Column(db.String(50))  # question, complaint, inquiry, etc.
    secondary_intent = db.Column(db.String(50))  # additional intent
    category = db.Column(db.String(50))  # support, sales, etc.
    business_category = db.Column(db.String(50))  # real_estate, web_development, education, general
    topics = db.Column(db.JSON)  # array of topics mentioned
    entities = db.Column(db.JSON)  # array of entities mentioned
    is_urgent = db.Column(db.Boolean, default=False)
    priority_level = db.Column(db.Integer, default=3)  # 1-5 scale
    tone = db.Column(db.String(30))  # formal, casual, angry, etc.
    language = db.Column(db.String(20))  # detected language
    response_type = db.Column(db.String(30))  # automated, template, personal_follow_up
    
    # Relationships
    responses = db.relationship('Response', backref='original_message', lazy='dynamic')
    
    def __repr__(self):
        return f'<Message {self.id} in Thread {self.thread_id}>'


class Response(db.Model):
    """AI-generated or template responses to messages"""
    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.Integer, db.ForeignKey('message.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)
    sent_at = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='generated')  # generated, sent, delivered, failed
    method = db.Column(db.String(20), default='ai')  # ai, template, manual
    template_id = db.Column(db.Integer, db.ForeignKey('template.id'), nullable=True)
    external_id = db.Column(db.String(100))  # ID from external SMS service
    
    def __repr__(self):
        return f'<Response {self.id} to Message {self.message_id}>'


class Template(db.Model):
    """SMS templates for quick responses"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    variables = db.Column(db.JSON)  # Store variable definitions for template
    
    # Relationships
    responses = db.relationship('Response', backref='template')
    
    def render(self, context=None):
        """
        Render the template with the provided context variables
        
        Args:
            context (dict): Variable replacements for the template
            
        Returns:
            str: The rendered template with variables replaced
        """
        if not context:
            return self.content
            
        result = self.content
        
        # Replace each variable in the template
        for var_name, var_value in context.items():
            placeholder = '{{' + var_name + '}}'
            result = result.replace(placeholder, str(var_value))
            
        return result
    
    def __repr__(self):
        return f'<Template {self.name}>'


class Setting(db.Model):
    """System settings and configuration"""
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)
    description = db.Column(db.String(255))
    
    def __repr__(self):
        return f'<Setting {self.key}>'


class Analytics(db.Model):
    """Analytics data for reporting"""
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    messages_received = db.Column(db.Integer, default=0)
    messages_sent = db.Column(db.Integer, default=0)
    ai_responses = db.Column(db.Integer, default=0)
    template_responses = db.Column(db.Integer, default=0)
    manual_responses = db.Column(db.Integer, default=0)
    average_response_time = db.Column(db.Float)  # in seconds
    
    def __repr__(self):
        return f'<Analytics {self.date}>'


class LeadStatus(str, Enum):
    """Enumeration for lead status"""
    NEW = 'new'
    CONTACTED = 'contacted'
    QUALIFIED = 'qualified'
    CONVERTED = 'converted'
    UNQUALIFIED = 'unqualified'


class Lead(db.Model):
    """Leads generated from incoming messages"""
    id = db.Column(db.Integer, primary_key=True)
    phone_number_id = db.Column(db.Integer, db.ForeignKey('phone_number.id'), nullable=False)
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    business_category = db.Column(db.String(50))  # real_estate, web_development, education, general
    status = db.Column(db.String(20), default=LeadStatus.NEW)
    source = db.Column(db.String(50))  # sms, website, referral, etc.
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    converted_to_customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=True)
    assigned_to = db.Column(db.String(100))  # Person responsible for this lead
    interest_level = db.Column(db.Integer, default=3)  # 1-5 scale
    follow_up_date = db.Column(db.DateTime, nullable=True)
    custom_fields = db.Column(db.JSON)  # For any additional data
    
    # Relationships
    phone_number = db.relationship('PhoneNumber', backref='leads')
    customer = db.relationship('Customer', backref='original_lead', uselist=False, foreign_keys=[converted_to_customer_id])
    campaign_interactions = db.relationship('CampaignRecipient', backref='lead', foreign_keys='CampaignRecipient.lead_id')
    
    def __repr__(self):
        return f'<Lead {self.id} - {self.name or self.phone_number.number}>'


class CustomerType(str, Enum):
    """Enumeration for customer types"""
    INDIVIDUAL = 'individual'
    BUSINESS = 'business'
    GOVERNMENT = 'government'
    EDUCATIONAL = 'educational'


class Customer(db.Model):
    """Customers converted from leads"""
    id = db.Column(db.Integer, primary_key=True)
    phone_number_id = db.Column(db.Integer, db.ForeignKey('phone_number.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100))
    business_category = db.Column(db.String(50))  # The primary business category they belong to
    customer_type = db.Column(db.String(20), default=CustomerType.INDIVIDUAL)
    company_name = db.Column(db.String(100))
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_contact = db.Column(db.DateTime)
    lifetime_value = db.Column(db.Float, default=0.0)  # Monetary value of customer
    custom_fields = db.Column(db.JSON)  # For any additional data
    notes = db.Column(db.Text)
    status = db.Column(db.String(20), default='active')  # active, inactive, former
    
    # Relationships
    phone_number = db.relationship('PhoneNumber', backref='customers', foreign_keys=[phone_number_id])
    campaign_interactions = db.relationship('CampaignRecipient', backref='customer', foreign_keys='CampaignRecipient.customer_id')
    
    def __repr__(self):
        return f'<Customer {self.id} - {self.name}>'


class CampaignStatus(str, Enum):
    """Enumeration for campaign status"""
    DRAFT = 'draft'
    SCHEDULED = 'scheduled'
    ACTIVE = 'active'
    PAUSED = 'paused'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'


class CampaignType(str, Enum):
    """Enumeration for campaign types"""
    REAL_ESTATE = 'real_estate'
    WEB_DEVELOPMENT = 'web_development'
    EDUCATION = 'education'
    GENERAL = 'general'


class Campaign(db.Model):
    """SMS marketing campaigns"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    campaign_type = db.Column(db.String(50), nullable=False)  # Uses CampaignType enum
    status = db.Column(db.String(20), default=CampaignStatus.DRAFT)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    scheduled_start = db.Column(db.DateTime)
    scheduled_end = db.Column(db.DateTime)
    template_id = db.Column(db.Integer, db.ForeignKey('template.id'))
    sender_number = db.Column(db.String(20), nullable=False)  # The number to send from
    audience_filter = db.Column(db.JSON)  # Rules for selecting recipients
    tracking_data = db.Column(db.JSON)  # Campaign performance metrics
    
    # Relationships
    template = db.relationship('Template', backref='campaigns')
    messages = db.relationship('CampaignMessage', backref='campaign', cascade='all, delete-orphan')
    recipients = db.relationship('CampaignRecipient', backref='campaign', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Campaign {self.name} ({self.status})>'


class CampaignMessageType(str, Enum):
    """Enumeration for campaign message types"""
    INITIAL = 'initial'
    FOLLOW_UP = 'follow_up'
    REMINDER = 'reminder'
    FINAL = 'final'


class CampaignMessage(db.Model):
    """Messages within a campaign sequence"""
    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaign.id'), nullable=False)
    template_id = db.Column(db.Integer, db.ForeignKey('template.id'), nullable=False)
    message_type = db.Column(db.String(20), default=CampaignMessageType.INITIAL)
    sequence_order = db.Column(db.Integer, default=0)  # Order in the sequence
    delay_hours = db.Column(db.Integer, default=0)  # Hours to wait after previous message
    condition = db.Column(db.JSON)  # Conditions for sending this message
    
    # Relationships
    template = db.relationship('Template', backref='campaign_messages')
    sent_messages = db.relationship('SentCampaignMessage', backref='campaign_message', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<CampaignMessage {self.id} for Campaign {self.campaign_id}>'


class CampaignRecipient(db.Model):
    """Recipients of a campaign"""
    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaign.id'), nullable=False)
    phone_number_id = db.Column(db.Integer, db.ForeignKey('phone_number.id'), nullable=False)
    lead_id = db.Column(db.Integer, db.ForeignKey('lead.id'), nullable=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customer.id'), nullable=True)
    status = db.Column(db.String(20), default='pending')  # pending, active, completed, opted_out
    custom_fields = db.Column(db.JSON)  # For personalized message variables
    current_sequence = db.Column(db.Integer, default=0)  # Current position in message sequence
    last_message_sent = db.Column(db.DateTime)
    next_message_scheduled = db.Column(db.DateTime)
    
    # Relationships
    phone_number = db.relationship('PhoneNumber', backref='campaign_recipients')
    received_messages = db.relationship('SentCampaignMessage', backref='recipient', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<CampaignRecipient {self.id} for Campaign {self.campaign_id}>'


class SentCampaignMessage(db.Model):
    """Records of messages sent as part of campaigns"""
    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey('campaign.id'), nullable=False)
    campaign_message_id = db.Column(db.Integer, db.ForeignKey('campaign_message.id'), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey('campaign_recipient.id'), nullable=False)
    message_id = db.Column(db.Integer, db.ForeignKey('message.id'), nullable=True)  # Link to the actual SMS message
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20))  # sent, delivered, failed
    response_received = db.Column(db.Boolean, default=False)
    response_message_id = db.Column(db.Integer, db.ForeignKey('message.id'), nullable=True)  # Link to response
    
    # Relationships
    message = db.relationship('Message', foreign_keys=[message_id])
    response = db.relationship('Message', foreign_keys=[response_message_id])
    
    def __repr__(self):
        return f'<SentCampaignMessage {self.id} for Campaign {self.campaign_id}>'
