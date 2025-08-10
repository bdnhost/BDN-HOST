"""
Landing Pages Models

This module defines the database models for the landing pages system,
which allows automatic generation of customized landing pages for each brand.
"""

from app import db
from datetime import datetime
from sqlalchemy import Text, JSON
from enum import Enum


class LandingPageStatus(Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class LandingPage(db.Model):
    """
    Landing page model for brand-specific landing pages
    """
    __tablename__ = 'landing_page'
    
    id = db.Column(db.Integer, primary_key=True)
    brand_id = db.Column(db.Integer, db.ForeignKey('brand.id'), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)  # URL slug
    title = db.Column(db.String(200), nullable=False)
    subtitle = db.Column(db.String(500))
    description = db.Column(Text)
    
    # CTA Configuration
    cta_text = db.Column(db.String(100), default="שלח SMS וקבל מענה מיידי")
    cta_phone = db.Column(db.String(20), default="0532062346")
    cta_message = db.Column(db.String(200), default="מידע")
    
    # Content Configuration
    hero_image_url = db.Column(db.String(500))
    video_url = db.Column(db.String(500))
    features = db.Column(JSON)  # List of features to display
    services = db.Column(JSON)  # List of services to display
    
    # Design Configuration
    theme_config = db.Column(JSON)  # Colors, fonts, layout settings
    custom_css = db.Column(Text)
    custom_js = db.Column(Text)
    custom_html = db.Column(Text)  # Full HTML import capability
    
    # SEO Configuration
    meta_description = db.Column(db.String(160))
    meta_keywords = db.Column(db.String(200))
    og_image = db.Column(db.String(500))
    
    # Status and Tracking
    status = db.Column(db.Enum(LandingPageStatus), default=LandingPageStatus.DRAFT)
    views_count = db.Column(db.Integer, default=0)
    conversions_count = db.Column(db.Integer, default=0)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    published_at = db.Column(db.DateTime)
    
    # Relationships
    brand = db.relationship('Brand', backref='landing_pages')
    form_submissions = db.relationship('LandingPageSubmission', backref='landing_page', lazy='dynamic')
    
    def __repr__(self):
        return f'<LandingPage {self.slug}>'
    
    def to_dict(self):
        """Convert landing page to dictionary for API responses"""
        return {
            'id': self.id,
            'brand_id': self.brand_id,
            'slug': self.slug,
            'title': self.title,
            'subtitle': self.subtitle,
            'description': self.description,
            'cta_text': self.cta_text,
            'cta_phone': self.cta_phone,
            'cta_message': self.cta_message,
            'hero_image_url': self.hero_image_url,
            'video_url': self.video_url,
            'features': self.features,
            'services': self.services,
            'theme_config': self.theme_config,
            'meta_description': self.meta_description,
            'meta_keywords': self.meta_keywords,
            'og_image': self.og_image,
            'status': self.status.value,
            'views_count': self.views_count,
            'conversions_count': self.conversions_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'published_at': self.published_at.isoformat() if self.published_at else None,
        }


class LandingPageSubmission(db.Model):
    """
    Form submissions from landing pages
    """
    __tablename__ = 'landing_page_submission'
    
    id = db.Column(db.Integer, primary_key=True)
    landing_page_id = db.Column(db.Integer, db.ForeignKey('landing_page.id'), nullable=False)
    
    # Form Data
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20))
    message = db.Column(Text)
    
    # Tracking Data
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.String(500))
    referrer = db.Column(db.String(500))
    
    # Processing Status
    processed = db.Column(db.Boolean, default=False)
    lead_id = db.Column(db.Integer, db.ForeignKey('lead.id'))
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    processed_at = db.Column(db.DateTime)
    
    # Relationships
    lead = db.relationship('Lead', backref='landing_page_submissions')
    
    def __repr__(self):
        return f'<LandingPageSubmission {self.name} - {self.email}>'


class LandingPageTemplate(db.Model):
    """
    Templates for landing pages that can be used across different brands
    """
    __tablename__ = 'landing_page_templates'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(500))
    
    # Template Files
    html_template = db.Column(Text, nullable=False)
    css_template = db.Column(Text)
    js_template = db.Column(Text)
    
    # Template Configuration
    template_config = db.Column(JSON)  # Default configuration for this template
    required_fields = db.Column(JSON)  # Fields that must be provided when using template
    
    # Status
    is_active = db.Column(db.Boolean, default=True)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<LandingPageTemplate {self.name}>'


class LandingPageAnalytics(db.Model):
    """
    Analytics data for landing pages
    """
    __tablename__ = 'landing_page_analytics'
    
    id = db.Column(db.Integer, primary_key=True)
    landing_page_id = db.Column(db.Integer, db.ForeignKey('landing_page.id'), nullable=False)
    
    # Analytics Data
    date = db.Column(db.Date, nullable=False)
    views = db.Column(db.Integer, default=0)
    unique_visitors = db.Column(db.Integer, default=0)
    conversions = db.Column(db.Integer, default=0)
    bounce_rate = db.Column(db.Float, default=0.0)
    avg_time_on_page = db.Column(db.Float, default=0.0)
    
    # Traffic Sources
    organic_traffic = db.Column(db.Integer, default=0)
    direct_traffic = db.Column(db.Integer, default=0)
    social_traffic = db.Column(db.Integer, default=0)
    referral_traffic = db.Column(db.Integer, default=0)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    landing_page = db.relationship('LandingPage', backref='analytics')
    
    def __repr__(self):
        return f'<LandingPageAnalytics {self.landing_page_id} - {self.date}>'