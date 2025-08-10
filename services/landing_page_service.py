"""
Landing Page Service

This service handles the creation, management, and rendering of landing pages
for different brands with automatic customization capabilities.
"""

from app import db
from models_landing_pages import LandingPage, LandingPageSubmission, LandingPageTemplate, LandingPageAnalytics, LandingPageStatus
from models import Brand, Lead
from datetime import datetime, date
import json
import logging
from jinja2 import Template
from urllib.parse import quote
import re
from .landing_page_template import get_modern_template

logger = logging.getLogger(__name__)


class LandingPageService:
    """Service for managing landing pages"""
    
    @staticmethod
    def create_landing_page(brand_id, title, subtitle=None, description=None, template_id=None):
        """
        Create a new landing page for a brand
        
        Args:
            brand_id (int): ID of the brand
            title (str): Page title
            subtitle (str): Page subtitle
            description (str): Page description
            template_id (int): Optional template ID to use
            
        Returns:
            LandingPage: Created landing page
        """
        try:
            brand = Brand.query.get(brand_id)
            if not brand:
                raise ValueError(f"Brand with ID {brand_id} not found")
            
            # Generate slug from title
            slug = LandingPageService._generate_slug(title)
            
            # Get brand-specific configuration
            theme_config = LandingPageService._get_brand_theme_config(brand)
            
            # Create landing page
            landing_page = LandingPage(
                brand_id=brand_id,
                slug=slug,
                title=title,
                subtitle=subtitle or f"פתרונות חכמים מ{brand.name}",
                description=description or f"גלה את הפתרונות החדשניים שמציעה {brand.name}",
                theme_config=theme_config,
                cta_phone=brand.contact_phone or "0532062346",
                status=LandingPageStatus.DRAFT
            )
            
            # Apply template if provided
            if template_id:
                template = LandingPageTemplate.query.get(template_id)
                if template:
                    LandingPageService._apply_template(landing_page, template)
            
            db.session.add(landing_page)
            db.session.commit()
            
            logger.info(f"Created landing page {landing_page.slug} for brand {brand.name}")
            return landing_page
            
        except Exception as e:
            logger.error(f"Error creating landing page: {str(e)}")
            db.session.rollback()
            raise
    
    @staticmethod
    def auto_generate_landing_page(brand_id):
        """
        Automatically generate a landing page for a brand based on its profile
        
        Args:
            brand_id (int): ID of the brand
            
        Returns:
            LandingPage: Generated landing page
        """
        try:
            brand = Brand.query.get(brand_id)
            if not brand:
                raise ValueError(f"Brand with ID {brand_id} not found")
            
            # Check if landing page already exists
            existing_page = LandingPage.query.filter_by(brand_id=brand_id, status=LandingPageStatus.PUBLISHED).first()
            if existing_page:
                return existing_page
            
            # Generate content based on brand profile
            content = LandingPageService._generate_brand_content(brand)
            
            # Create landing page
            landing_page = LandingPage(
                brand_id=brand_id,
                slug=LandingPageService._generate_slug(brand.name),
                title=content['title'],
                subtitle=content['subtitle'],
                description=content['description'],
                features=content['features'],
                services=content['services'],
                theme_config=content['theme_config'],
                cta_text=content['cta_text'],
                cta_phone=brand.contact_phone or "0532062346",
                cta_message=content['cta_message'],
                hero_image_url=content['hero_image_url'],
                video_url=content['video_url'],
                meta_description=content['meta_description'],
                meta_keywords=content['meta_keywords'],
                status=LandingPageStatus.PUBLISHED,
                published_at=datetime.utcnow()
            )
            
            db.session.add(landing_page)
            db.session.commit()
            
            logger.info(f"Auto-generated landing page {landing_page.slug} for brand {brand.name}")
            return landing_page
            
        except Exception as e:
            logger.error(f"Error auto-generating landing page: {str(e)}")
            db.session.rollback()
            raise
    
    @staticmethod
    def render_landing_page(slug):
        """
        Render a landing page by slug
        
        Args:
            slug (str): Landing page slug
            
        Returns:
            str: Rendered HTML
        """
        try:
            landing_page = LandingPage.query.filter_by(slug=slug, status=LandingPageStatus.PUBLISHED).first()
            if not landing_page:
                return None
            
            # Debug logging
            logger.info(f"Landing page found: {landing_page.title}")
            logger.info(f"Brand: {landing_page.brand.name if landing_page.brand else 'None'}")
            logger.info(f"Brand phone: {landing_page.brand.contact_phone if landing_page.brand else 'None'}")
            
            # Increment views count
            landing_page.views_count += 1
            db.session.commit()
            
            # Get template content
            template_html = LandingPageService._get_template_html(landing_page)
            
            # Render template with landing page data
            from jinja2 import Template
            from flask import request
            template = Template(template_html)
            rendered_html = template.render(
                page=landing_page,
                brand=landing_page.brand,
                sms_link=LandingPageService._generate_sms_link(landing_page.cta_phone, landing_page.cta_message),
                request=request
            )
            
            return rendered_html
            
        except Exception as e:
            logger.error(f"Error rendering landing page {slug}: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    @staticmethod
    def submit_form(landing_page_id, name, email, phone=None, message=None, ip_address=None, user_agent=None, referrer=None):
        """
        Submit a form from a landing page
        
        Args:
            landing_page_id (int): Landing page ID
            name (str): Submitter name
            email (str): Submitter email
            phone (str): Submitter phone
            message (str): Message content
            ip_address (str): IP address
            user_agent (str): User agent
            referrer (str): Referrer URL
            
        Returns:
            LandingPageSubmission: Created submission
        """
        try:
            landing_page = LandingPage.query.get(landing_page_id)
            if not landing_page:
                raise ValueError(f"Landing page with ID {landing_page_id} not found")
            
            # Create submission
            submission = LandingPageSubmission(
                landing_page_id=landing_page_id,
                name=name,
                email=email,
                phone=phone,
                message=message,
                ip_address=ip_address,
                user_agent=user_agent,
                referrer=referrer
            )
            
            db.session.add(submission)
            
            # Increment conversions count
            landing_page.conversions_count += 1
            
            # Try to create or update lead
            lead = LandingPageService._create_or_update_lead(submission, landing_page)
            if lead:
                submission.lead_id = lead.id
                submission.processed = True
                submission.processed_at = datetime.utcnow()
            
            db.session.commit()
            
            logger.info(f"Form submitted for landing page {landing_page.slug}: {name} - {email}")
            return submission
            
        except Exception as e:
            logger.error(f"Error submitting form: {str(e)}")
            db.session.rollback()
            raise
    
    @staticmethod
    def get_landing_page_analytics(landing_page_id, start_date=None, end_date=None):
        """
        Get analytics for a landing page
        
        Args:
            landing_page_id (int): Landing page ID
            start_date (date): Start date for analytics
            end_date (date): End date for analytics
            
        Returns:
            dict: Analytics data
        """
        try:
            landing_page = LandingPage.query.get(landing_page_id)
            if not landing_page:
                raise ValueError(f"Landing page with ID {landing_page_id} not found")
            
            # Build query
            query = LandingPageAnalytics.query.filter_by(landing_page_id=landing_page_id)
            
            if start_date:
                query = query.filter(LandingPageAnalytics.date >= start_date)
            if end_date:
                query = query.filter(LandingPageAnalytics.date <= end_date)
            
            analytics = query.all()
            
            # Calculate totals
            total_views = sum(a.views for a in analytics)
            total_unique_visitors = sum(a.unique_visitors for a in analytics)
            total_conversions = sum(a.conversions for a in analytics)
            
            # Calculate rates
            conversion_rate = (total_conversions / total_views * 100) if total_views > 0 else 0
            avg_bounce_rate = sum(a.bounce_rate for a in analytics) / len(analytics) if analytics else 0
            
            return {
                'total_views': total_views,
                'total_unique_visitors': total_unique_visitors,
                'total_conversions': total_conversions,
                'conversion_rate': round(conversion_rate, 2),
                'avg_bounce_rate': round(avg_bounce_rate, 2),
                'daily_analytics': [
                    {
                        'date': a.date.isoformat(),
                        'views': a.views,
                        'unique_visitors': a.unique_visitors,
                        'conversions': a.conversions,
                        'bounce_rate': a.bounce_rate,
                        'avg_time_on_page': a.avg_time_on_page
                    }
                    for a in analytics
                ]
            }
            
        except Exception as e:
            logger.error(f"Error getting analytics for landing page {landing_page_id}: {str(e)}")
            raise
    
    # Private helper methods
    
    @staticmethod
    def _generate_slug(title):
        """Generate URL slug from title"""
        # Remove Hebrew characters and replace with English equivalent or remove
        slug = re.sub(r'[^\w\s-]', '', title.lower())
        slug = re.sub(r'[-\s]+', '-', slug)
        slug = slug.strip('-')
        
        # If slug is empty (all Hebrew), generate from timestamp
        if not slug:
            slug = f"page-{int(datetime.utcnow().timestamp())}"
        
        return slug
    
    @staticmethod
    def _get_brand_theme_config(brand):
        """Get theme configuration for a brand"""
        # Default theme configurations for different brands
        theme_configs = {
            'BDNHOST': {
                'primary_color': '#25D366',
                'secondary_color': '#128C7E',
                'background_gradient': 'linear-gradient(135deg, #0f2027, #203a43, #2c5364)',
                'text_color': '#ffffff',
                'accent_color': '#ddd'
            },
            'הדרכות': {
                'primary_color': '#4CAF50',
                'secondary_color': '#2E7D32',
                'background_gradient': 'linear-gradient(135deg, #1e3c72, #2a5298)',
                'text_color': '#ffffff',
                'accent_color': '#e8f5e8'
            },
            'נדל"ן בכפר': {
                'primary_color': '#FF9800',
                'secondary_color': '#F57C00',
                'background_gradient': 'linear-gradient(135deg, #8B4513, #CD853F, #DEB887)',
                'text_color': '#ffffff',
                'accent_color': '#fff3e0'
            }
        }
        
        return theme_configs.get(brand.name, theme_configs['BDNHOST'])
    
    @staticmethod
    def _generate_brand_content(brand):
        """Generate content for a brand automatically"""
        content_templates = {
            'BDNHOST': {
                'title': 'העתיד העסקי שלך מתחיל כאן',
                'subtitle': 'פתרונות AI וטכנולוגיה מתקדמת לעסקים',
                'description': 'אנו ב־BDNHOST מציעים פתרונות AI, אוטומציה, בניית אתרים חכמים, ואינטגרציות מתקדמות לעסקים מכל גודל.',
                'features': [
                    'מערכות AI חכמות',
                    'אוטומציה עסקית',
                    'בניית אתרים מתקדמים',
                    'אינטגרציות מותאמות אישית'
                ],
                'services': [
                    'פיתוח אפליקציות AI',
                    'בניית אתרים מותאמים אישית',
                    'מערכות ניהל לקוחות (CRM)',
                    'אוטומציה של תהליכים עסקיים'
                ],
                'cta_text': 'שלח SMS וקבל מענה מיידי',
                'cta_message': 'מידע על פתרונות AI',
                'hero_image_url': '/static/images/bdnhost-hero.jpg',
                'video_url': 'https://www.youtube.com/embed/dQw4w9WgXcQ',
                'meta_description': 'פתרונות AI מתקדמים לעסקים - BDNHOST',
                'meta_keywords': 'AI, אוטומציה, פיתוח אתרים, טכנולוגיה'
            },
            'הדרכות': {
                'title': 'למד מקצועות הטכנולוגיה של העתיד',
                'subtitle': 'קורסים מקצועיים בתכנות, AI וטכנולוגיה',
                'description': 'הדרכות מקצועיות ומעשיות בתחומי הטכנולוgiה החמים ביותר - תכנות, AI, פיתוח אתרים ועוד.',
                'features': [
                    'הדרכות אישיות ובקבוצות',
                    'למידה מעשית ויישומית',
                    'מדריכים מקצועיים ומנוסים',
                    'חומרי למידה מתקדמים'
                ],
                'services': [
                    'הדרכות פרטיות בתכנות',
                    'קורסי AI למתחילים',
                    'סדנאות פיתוח אתרים',
                    'הכנה לראיונות עבודה'
                ],
                'cta_text': 'הירשם עכשיו להדרכה',
                'cta_message': 'מידע על קורסים',
                'hero_image_url': '/static/images/training-hero.jpg',
                'video_url': 'https://www.youtube.com/embed/educational-video',
                'meta_description': 'קורסי טכנולוגיה מקצועיים - למד תכנות ו-AI',
                'meta_keywords': 'קורסים, תכנות, AI, הדרכות, טכנולוגיה'
            },
            'נדל"ן בכפר': {
                'title': 'הבית שלך מחכה לך בכפר',
                'subtitle': 'מומחים בנדל"ן כפרי ועירוני',
                'description': 'מוצאים עבורכם את הבית המושלם בכפר או בעיר. שירות מקצועי ומותאם אישית עם ניסיון של שנים.',
                'features': [
                    'ייעוץ נדל"ן מקצועי',
                    'הערכת שווי מדויקת',
                    'ליווי מלא בתהליך',
                    'מגוון רחב של נכסים'
                ],
                'services': [
                    'מכירת דירות ובתים',
                    'השכרת נכסים',
                    'ייעוץ השקעות נדל"ן',
                    'הערכת שווי נכסים'
                ],
                'cta_text': 'צור קשר למידע נוסף',
                'cta_message': 'מעוניין בנכס',
                'hero_image_url': '/static/images/realestate-hero.jpg',
                'video_url': 'https://www.youtube.com/embed/realestate-video',
                'meta_description': 'נדל"ן בכפר - מוצאים את הבית המושלם עבורכם',
                'meta_keywords': 'נדל"ן, בתים, דירות, השכרה, מכירה'
            }
        }
        
        template = content_templates.get(brand.name, content_templates['BDNHOST'])
        template['theme_config'] = LandingPageService._get_brand_theme_config(brand)
        
        return template
    
    @staticmethod
    def _get_template_html(landing_page):
        """Get HTML template for rendering"""
        # Use the modern professional template
        return get_modern_template()
    
    @staticmethod
    def _generate_sms_link(phone_number, message):
        """Generate SMS link"""
        return f"sms:{phone_number}?body={quote(message)}"
    
    @staticmethod
    def _apply_template(landing_page, template):
        """Apply template to landing page"""
        if template.template_config:
            # Apply template configuration
            for key, value in template.template_config.items():
                if hasattr(landing_page, key):
                    setattr(landing_page, key, value)
    
    @staticmethod
    def _create_or_update_lead(submission, landing_page):
        """Create or update lead from submission"""
        try:
            from models import PhoneNumber
            
            # Check if lead already exists
            lead = Lead.query.filter_by(email=submission.email).first()
            
            # Handle phone number
            phone_record = None
            if submission.phone:
                phone_record = PhoneNumber.query.filter_by(number=submission.phone).first()
                if not phone_record:
                    phone_record = PhoneNumber(number=submission.phone)
                    db.session.add(phone_record)
                    db.session.flush()
            
            if lead:
                # Update existing lead
                lead.name = submission.name
                if phone_record:
                    lead.phone_number_id = phone_record.id
                lead.notes = f"Landing page submission: {submission.message}"
                from services.timezone_service import get_current_local_time
                lead.updated_at = get_current_local_time()
            else:
                # Create new lead - only if we have a phone number
                if phone_record:
                    # Get business category as string
                    business_cat = 'general'
                    if landing_page.brand and hasattr(landing_page.brand, 'name'):
                        business_cat = str(landing_page.brand.name) if landing_page.brand.name else 'general'
                    
                    lead = Lead(
                        phone_number_id=phone_record.id,
                        name=submission.name,
                        email=submission.email,
                        business_category=business_cat,
                        notes=f"Landing page submission: {submission.message}",
                        status='new',
                        source='landing_page',
                        interest_level=1
                    )
                    db.session.add(lead)
                else:
                    logger.warning(f"No phone number provided for lead creation from submission: {submission.email}")
                    return None
            
            return lead
            
        except Exception as e:
            logger.error(f"Error creating/updating lead: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            return None