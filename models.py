from datetime import datetime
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
