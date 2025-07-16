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
            template = Template(template_html)
            rendered_html = template.render(
                page=landing_page,
                brand=landing_page.brand,
                sms_link=LandingPageService._generate_sms_link(landing_page.cta_phone, landing_page.cta_message)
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
        # Default template similar to the user's example
        return '''<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{{ page.title }}</title>
  <meta name="description" content="{{ page.meta_description or page.description }}">
  <meta name="keywords" content="{{ page.meta_keywords }}">
  <style>
    body {
      margin: 0;
      font-family: 'Segoe UI', Tahoma, sans-serif;
      background: {{ page.theme_config.background_gradient }};
      color: {{ page.theme_config.text_color }};
      display: flex;
      flex-direction: column;
      align-items: center;
      min-height: 100vh;
      padding: 20px;
    }

    .container {
      width: 100%;
      max-width: 800px;
      text-align: center;
    }

    .logo {
      width: 140px;
      margin-bottom: 20px;
    }

    h1 {
      font-size: 2.5em;
      margin-bottom: 10px;
      color: {{ page.theme_config.primary_color }};
    }

    h2 {
      font-size: 1.8em;
      margin-bottom: 15px;
      color: {{ page.theme_config.secondary_color }};
    }

    p {
      font-size: 1.2em;
      line-height: 1.6;
      color: {{ page.theme_config.accent_color }};
      margin-bottom: 30px;
    }

    .sms-button {
      display: inline-block;
      background: linear-gradient(45deg, {{ page.theme_config.primary_color }}, {{ page.theme_config.secondary_color }});
      color: white;
      text-decoration: none;
      padding: 16px 32px;
      border-radius: 50px;
      font-size: 18px;
      font-weight: bold;
      transition: all 0.3s ease;
      box-shadow: 0 4px 15px rgba(37, 211, 102, 0.4);
      margin-bottom: 40px;
    }

    .sms-button:hover {
      transform: translateY(-2px);
    }

    .contact-info {
      background: rgba(255, 255, 255, 0.1);
      padding: 20px;
      border-radius: 12px;
      margin-bottom: 30px;
      text-align: right;
    }

    .contact-info p {
      margin: 10px 0;
      font-size: 16px;
    }

    .contact-info a {
      color: #fff;
      text-decoration: underline;
    }

    .slogan {
      font-size: 20px;
      font-style: italic;
      color: #f0f0f0;
      margin-bottom: 20px;
      text-align: center;
    }

    .features-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
      gap: 20px;
      margin-bottom: 40px;
    }

    .feature-card {
      background: rgba(255, 255, 255, 0.1);
      padding: 20px;
      border-radius: 12px;
      text-align: center;
    }

    .video-container {
      position: relative;
      padding-bottom: 56.25%;
      height: 0;
      margin-bottom: 40px;
    }

    .video-container iframe {
      position: absolute;
      top: 0;
      right: 0;
      width: 100%;
      height: 100%;
      border-radius: 12px;
    }

    form {
      background: rgba(255, 255, 255, 0.1);
      padding: 20px;
      border-radius: 12px;
      margin-bottom: 40px;
    }

    input, textarea {
      width: 100%;
      padding: 12px;
      margin: 10px 0;
      border: none;
      border-radius: 8px;
      font-size: 16px;
      direction: rtl;
      box-sizing: border-box;
    }

    button {
      background-color: {{ page.theme_config.primary_color }};
      color: white;
      padding: 12px 24px;
      font-size: 16px;
      border: none;
      border-radius: 25px;
      cursor: pointer;
      transition: background-color 0.3s ease;
    }

    button:hover {
      background-color: {{ page.theme_config.secondary_color }};
    }

    footer {
      margin-top: 40px;
      font-size: 14px;
      color: #aaa;
      text-align: center;
    }

    @media (max-width: 480px) {
      h1 {
        font-size: 2em;
      }

      .sms-button {
        font-size: 16px;
        padding: 14px 24px;
      }

      .features-grid {
        grid-template-columns: 1fr;
      }
    }
  </style>
</head>
<body>
  <div class="container">
    {% if brand.logo_url %}
    <img src="{{ brand.logo_url }}" alt="{{ brand.name }} Logo" class="logo" />
    {% elif page.hero_image_url %}
    <img src="{{ page.hero_image_url }}" alt="{{ brand.name }} Logo" class="logo" />
    {% else %}
    <img src="https://via.placeholder.com/140x140?text={{ brand.name }}" alt="{{ brand.name }} Logo" class="logo" />
    {% endif %}

    <h1>{{ page.title }}</h1>
    
    {% if page.subtitle %}
    <h2>{{ page.subtitle }}</h2>
    {% endif %}
    
    {% if brand.slogan %}
    <p class="slogan">{{ brand.slogan }}</p>
    {% endif %}
    
    <p>{{ page.description }}</p>

    {% if brand.contact_phone %}
    <div class="contact-info">
      <p><strong>📞 טלפון:</strong> {{ brand.contact_phone }}</p>
      {% if brand.contact_email %}
      <p><strong>✉️ אימייל:</strong> {{ brand.contact_email }}</p>
      {% endif %}
      {% if brand.website_url %}
      <p><strong>🌐 אתר:</strong> <a href="{{ brand.website_url }}" target="_blank">{{ brand.website_url }}</a></p>
      {% endif %}
      {% if brand.address_line1 %}
      <p><strong>📍 כתובת:</strong> {{ brand.address_line1 }}{% if brand.city %}, {{ brand.city }}{% endif %}</p>
      {% endif %}
    </div>
    {% endif %}

    <a href="{{ sms_link }}" class="sms-button">📩 {{ page.cta_text }}</a>

    {% if page.features %}
    <div class="features-grid">
      {% for feature in page.features %}
      <div class="feature-card">
        <h3>{{ feature }}</h3>
      </div>
      {% endfor %}
    </div>
    {% endif %}

    {% if page.video_url %}
    <div class="video-container">
      <iframe src="{{ page.video_url }}" title="סרטון תדמית של {{ brand.name }}" frameborder="0" allowfullscreen></iframe>
    </div>
    {% endif %}

    <form action="/api/landing-pages/{{ page.id }}/submit" method="post">
      <input type="text" name="name" placeholder="שם מלא" required />
      <input type="email" name="email" placeholder="דוא״ל ליצירת קשר" required />
      <input type="tel" name="phone" placeholder="מספר טלפון" />
      <textarea name="message" rows="4" placeholder="כיתוב חופשי / שאלה" required></textarea>
      <button type="submit">שלח פנייה</button>
    </form>

    <footer>
      © 2025 {{ brand.name }} | כל הזכויות שמורות
    </footer>
  </div>
</body>
</html>'''
    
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
            # Check if lead already exists
            lead = Lead.query.filter_by(email=submission.email).first()
            
            if lead:
                # Update existing lead
                lead.name = submission.name
                if submission.phone:
                    lead.phone_number = submission.phone
                lead.notes = f"Landing page submission: {submission.message}"
                lead.updated_at = datetime.utcnow()
            else:
                # Create new lead
                lead = Lead(
                    name=submission.name,
                    email=submission.email,
                    phone_number=submission.phone,
                    business_category=landing_page.brand.name,
                    notes=f"Landing page submission: {submission.message}",
                    status='new',
                    source='landing_page'
                )
                db.session.add(lead)
            
            return lead
            
        except Exception as e:
            logger.error(f"Error creating/updating lead: {str(e)}")
            return None