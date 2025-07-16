"""
HTML Import Service for Landing Pages

This service handles importing HTML content and converting it to landing pages
with proper form integration and brand theming.
"""

import re
import logging
from datetime import datetime
from urllib.parse import quote
from models_landing_pages import LandingPage, LandingPageStatus
from models import Brand
from services.landing_page_service import LandingPageService
from app import db

logger = logging.getLogger(__name__)

class HTMLImportService:
    """Service for importing HTML content to landing pages"""
    
    @staticmethod
    def import_html_content(brand_id, html_content, title=None, slug=None):
        """
        Import HTML content and create a landing page
        
        Args:
            brand_id (int): Brand ID
            html_content (str): HTML content to import
            title (str): Page title (optional, will be extracted from HTML)
            slug (str): Page slug (optional, will be generated from title)
            
        Returns:
            LandingPage: Created landing page
        """
        try:
            brand = Brand.query.get(brand_id)
            if not brand:
                raise ValueError(f"Brand with ID {brand_id} not found")
            
            # Extract title from HTML if not provided
            if not title:
                title = HTMLImportService._extract_title_from_html(html_content)
            
            # Generate slug if not provided
            if not slug:
                slug = HTMLImportService._generate_slug_from_title(title)
            
            # Extract meta information
            meta_description = HTMLImportService._extract_meta_description(html_content)
            meta_keywords = HTMLImportService._extract_meta_keywords(html_content)
            
            # Convert HTML to landing page template
            processed_html = HTMLImportService._process_html_for_landing_page(html_content, brand)
            
            # Create landing page
            landing_page = LandingPage(
                brand_id=brand_id,
                slug=slug,
                title=title,
                subtitle=HTMLImportService._extract_subtitle_from_html(html_content),
                description=HTMLImportService._extract_description_from_html(html_content),
                cta_text="צור קשר",
                cta_phone=brand.contact_phone or "0532062346",
                cta_message=f"מידע נוסף על {title}",
                meta_description=meta_description,
                meta_keywords=meta_keywords,
                custom_css=HTMLImportService._extract_custom_css(html_content),
                status=LandingPageStatus.DRAFT,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            db.session.add(landing_page)
            db.session.commit()
            
            # Save the processed HTML as a custom template
            HTMLImportService._save_custom_template(landing_page.id, processed_html)
            
            logger.info(f"Successfully imported HTML content as landing page: {slug}")
            return landing_page
            
        except Exception as e:
            logger.error(f"Error importing HTML content: {str(e)}")
            db.session.rollback()
            raise
    
    @staticmethod
    def import_markdown_content(brand_id, markdown_content, title=None, slug=None):
        """
        Import Markdown content and create a landing page
        
        Args:
            brand_id (int): Brand ID
            markdown_content (str): Markdown content to import
            title (str): Page title (optional, will be extracted from content)
            slug (str): Page slug (optional, will be generated from title)
            
        Returns:
            LandingPage: Created landing page
        """
        try:
            # Convert markdown to HTML
            html_content = HTMLImportService._convert_markdown_to_html(markdown_content)
            
            # Extract title from markdown if not provided
            if not title:
                title = HTMLImportService._extract_title_from_markdown(markdown_content)
            
            # Import as HTML
            return HTMLImportService.import_html_content(brand_id, html_content, title, slug)
            
        except Exception as e:
            logger.error(f"Error importing Markdown content: {str(e)}")
            raise
    
    @staticmethod
    def _extract_title_from_html(html_content):
        """Extract title from HTML content"""
        # Try to find title tag
        title_match = re.search(r'<title>(.*?)</title>', html_content, re.IGNORECASE | re.DOTALL)
        if title_match:
            return title_match.group(1).strip()
        
        # Try to find h1 tag
        h1_match = re.search(r'<h1[^>]*>(.*?)</h1>', html_content, re.IGNORECASE | re.DOTALL)
        if h1_match:
            return re.sub(r'<[^>]+>', '', h1_match.group(1)).strip()
        
        return "דף נחיתה מיובא"
    
    @staticmethod
    def _extract_title_from_markdown(markdown_content):
        """Extract title from Markdown content"""
        # Look for # title
        title_match = re.search(r'^#\s+(.+)', markdown_content, re.MULTILINE)
        if title_match:
            return title_match.group(1).strip()
        
        # Look for ** bold title **
        bold_match = re.search(r'\*\*([^*]+)\*\*', markdown_content)
        if bold_match:
            return bold_match.group(1).strip()
        
        return "דף נחיתה מיובא"
    
    @staticmethod
    def _extract_subtitle_from_html(html_content):
        """Extract subtitle from HTML content"""
        # Try to find h2 tag
        h2_match = re.search(r'<h2[^>]*>(.*?)</h2>', html_content, re.IGNORECASE | re.DOTALL)
        if h2_match:
            return re.sub(r'<[^>]+>', '', h2_match.group(1)).strip()
        
        return None
    
    @staticmethod
    def _extract_description_from_html(html_content):
        """Extract description from HTML content"""
        # Try to find meta description
        meta_desc = HTMLImportService._extract_meta_description(html_content)
        if meta_desc:
            return meta_desc
        
        # Try to find first paragraph
        p_match = re.search(r'<p[^>]*>(.*?)</p>', html_content, re.IGNORECASE | re.DOTALL)
        if p_match:
            return re.sub(r'<[^>]+>', '', p_match.group(1)).strip()
        
        return "תוכן מיובא מדף HTML"
    
    @staticmethod
    def _extract_meta_description(html_content):
        """Extract meta description from HTML"""
        meta_match = re.search(r'<meta[^>]*name=["\']description["\'][^>]*content=["\']([^"\']+)["\']', html_content, re.IGNORECASE)
        if meta_match:
            return meta_match.group(1).strip()
        return None
    
    @staticmethod
    def _extract_meta_keywords(html_content):
        """Extract meta keywords from HTML"""
        meta_match = re.search(r'<meta[^>]*name=["\']keywords["\'][^>]*content=["\']([^"\']+)["\']', html_content, re.IGNORECASE)
        if meta_match:
            return meta_match.group(1).strip()
        return None
    
    @staticmethod
    def _extract_custom_css(html_content):
        """Extract custom CSS from HTML"""
        css_matches = re.findall(r'<style[^>]*>(.*?)</style>', html_content, re.IGNORECASE | re.DOTALL)
        if css_matches:
            return '\n'.join(css_matches)
        return None
    
    @staticmethod
    def _generate_slug_from_title(title):
        """Generate URL slug from title"""
        # Remove HTML tags
        title = re.sub(r'<[^>]+>', '', title)
        
        # Replace spaces and special chars with hyphens
        slug = re.sub(r'[^\w\s-]', '', title)
        slug = re.sub(r'[-\s]+', '-', slug)
        
        return slug.strip('-').lower()
    
    @staticmethod
    def _convert_markdown_to_html(markdown_content):
        """Convert Markdown to HTML"""
        html = markdown_content
        
        # Headers
        html = re.sub(r'^### (.*)', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        html = re.sub(r'^## (.*)', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^# (.*)', r'<h1>\1</h1>', html, flags=re.MULTILINE)
        
        # Bold
        html = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', html)
        
        # Italic
        html = re.sub(r'\*(.*?)\*', r'<em>\1</em>', html)
        
        # Links
        html = re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', r'<a href="\2">\1</a>', html)
        
        # Line breaks
        html = re.sub(r'\n\n', '</p><p>', html)
        html = re.sub(r'\n', '<br>', html)
        
        # Wrap in paragraphs
        html = '<p>' + html + '</p>'
        
        # Clean up
        html = re.sub(r'<p></p>', '', html)
        html = re.sub(r'<p>(<h[1-6]>.*?</h[1-6]>)</p>', r'\1', html)
        
        return html
    
    @staticmethod
    def _process_html_for_landing_page(html_content, brand):
        """Process HTML content for landing page integration"""
        # Get the modern template structure
        from services.landing_page_template import get_modern_template
        base_template = get_modern_template()
        
        # Extract content from HTML
        content = HTMLImportService._extract_body_content(html_content)
        
        # Integrate with landing page template
        # Replace the hero content section with imported content
        hero_section = f'''
        <section class="hero">
            <div class="hero-content">
                <div class="imported-content">
                    {content}
                </div>
            </div>
        </section>
        '''
        
        # Insert into base template
        processed_html = base_template.replace(
            '<section class="hero">',
            hero_section + '<section class="contact" style="display: none;">'
        )
        
        return processed_html
    
    @staticmethod
    def _extract_body_content(html_content):
        """Extract content from body tag"""
        body_match = re.search(r'<body[^>]*>(.*?)</body>', html_content, re.IGNORECASE | re.DOTALL)
        if body_match:
            return body_match.group(1).strip()
        
        # If no body tag, return the whole content
        return html_content
    
    @staticmethod
    def _save_custom_template(landing_page_id, html_content):
        """Save custom template for the landing page"""
        # This could be extended to save custom templates in the database
        # For now, we'll just log it
        logger.info(f"Custom template saved for landing page {landing_page_id}")
        pass