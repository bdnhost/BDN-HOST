"""
HTML Import Service
יצירת דפי נחיתה יצירתיים עם יבוא HTML מלא
תוך שמירה על אלמנטים קריטיים לסנכרון עם המערכת
"""

import re
import json
from bs4 import BeautifulSoup
from typing import Dict, List, Optional, Any
from datetime import datetime
import pytz
import logging

logger = logging.getLogger(__name__)

class HTMLImportService:
    """שירות ליבוא HTML יצירתי לדפי נחיתה"""
    
    @staticmethod
    def parse_and_import_html(html_content: str, brand_id: int, page_data: Dict[str, Any]) -> Optional['LandingPage']:
        """
        מייבא HTML ומחלץ אלמנטים קריטיים לסנכרון עם המערכת
        
        Args:
            html_content: HTML מלא מהמשתמש
            brand_id: מזהה המותג
            page_data: נתונים נוספים (כותרת, slug וכו')
        
        Returns:
            LandingPage אובייקט או None במקרה של שגיאה
        """
        try:
            # Import here to avoid circular import
            from app import db
            from models_landing_pages import LandingPage, LandingPageStatus
            from models import Brand
            
            # ניתוח HTML עם BeautifulSoup
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # חילוץ metadata מה-HTML
            extracted_data = HTMLImportService._extract_metadata(soup)
            
            # הכנסת אלמנטים קריטיים לסנכרון
            enhanced_html = HTMLImportService._inject_system_elements(soup, brand_id)
            
            # אינטגרציה חכמה של טפסים למערכת הלידים
            enhanced_html_with_forms, form_integration_info = HTMLImportService._integrate_forms(str(enhanced_html), brand_id)
            
            # יצירת דף נחיתה חדש
            landing_page = LandingPage()
            landing_page.brand_id = brand_id
            landing_page.slug = page_data.get('slug')
            landing_page.title = page_data.get('title') or extracted_data.get('title', 'דף נחיתה חדש')
            landing_page.subtitle = page_data.get('subtitle') or extracted_data.get('subtitle')
            landing_page.description = page_data.get('description') or extracted_data.get('description')
            
            # שמירת HTML המלא עם שיפורים ונתוני מותג
            landing_page.custom_html = HTMLImportService._inject_brand_data(str(enhanced_html_with_forms), brand_id)
            
            # חילוץ אלמנטי CTA
            landing_page.cta_text = extracted_data.get('cta_text', 'שלח SMS וקבל מענה מיידי')
            landing_page.cta_phone = extracted_data.get('cta_phone', '0532062346')
            landing_page.cta_message = extracted_data.get('cta_message', 'מידע')
            
            # נתוני SEO
            landing_page.meta_description = extracted_data.get('meta_description')
            landing_page.meta_keywords = extracted_data.get('meta_keywords')
            landing_page.og_image = extracted_data.get('og_image')
            
            # הגדרות עיצוב
            landing_page.theme_config = extracted_data.get('theme_config', {})
            landing_page.custom_css = extracted_data.get('custom_css')
            landing_page.custom_js = extracted_data.get('custom_js')
            
            # סטטוס ותאריכים
            landing_page.status = LandingPageStatus.DRAFT
            landing_page.created_at = datetime.now(pytz.timezone('Asia/Jerusalem'))
            landing_page.updated_at = datetime.now(pytz.timezone('Asia/Jerusalem'))
            
            db.session.add(landing_page)
            db.session.commit()
            
            # לוג על אינטגרציה של טפסים אם יש
            if 'form_integration_info' in locals() and form_integration_info.get('forms_integrated', 0) > 0:
                logger.info(f"Successfully imported HTML landing page: {landing_page.slug} with {form_integration_info['forms_integrated']} integrated forms")
            else:
                logger.info(f"Successfully imported HTML landing page: {landing_page.slug}")
            
            return landing_page
            
        except Exception as e:
            logger.error(f"Error importing HTML: {str(e)}")
            db.session.rollback()
            return None
    
    @staticmethod
    def _extract_metadata(soup: BeautifulSoup) -> Dict[str, Any]:
        """מחלץ metadata מתוך HTML"""
        metadata = {}
        
        # חילוץ כותרת
        title_tag = soup.find('title')
        if title_tag:
            metadata['title'] = title_tag.get_text().strip()
        
        # חילוץ H1 ככותרת משנה
        h1_tag = soup.find('h1')
        if h1_tag:
            metadata['subtitle'] = h1_tag.get_text().strip()
        
        # חילוץ meta description
        meta_desc = soup.find('meta', attrs={'name': 'description'})
        if meta_desc:
            metadata['meta_description'] = meta_desc.get('content', '')
        
        # חילוץ meta keywords
        meta_keywords = soup.find('meta', attrs={'name': 'keywords'})
        if meta_keywords:
            metadata['meta_keywords'] = meta_keywords.get('content', '')
        
        # חילוץ Open Graph image
        og_image = soup.find('meta', attrs={'property': 'og:image'})
        if og_image:
            metadata['og_image'] = og_image.get('content', '')
        
        # חילוץ CSS מותאם
        style_tags = soup.find_all('style')
        if style_tags:
            metadata['custom_css'] = '\n'.join([tag.get_text() for tag in style_tags])
        
        # חילוץ JavaScript מותאם
        script_tags = soup.find_all('script', src=False)
        if script_tags:
            metadata['custom_js'] = '\n'.join([tag.get_text() for tag in script_tags if tag.get_text().strip()])
        
        # חילוץ אלמנטי CTA
        HTMLImportService._extract_cta_elements(soup, metadata)
        
        # חילוץ הגדרות צבעים
        HTMLImportService._extract_theme_config(soup, metadata)
        
        return metadata
    
    @staticmethod
    def _integrate_forms(html_content: str, brand_id: int) -> tuple[str, dict]:
        """אינטגרציה של טפסים לזהות ולהתאים למערכת הלידים"""
        try:
            # חישוב landing_page_id זמני (יהיה מעודכן אחר כך)
            temp_landing_page_id = 0
            
            from services.form_integration_service import FormIntegrationService
            return FormIntegrationService.detect_and_integrate_forms(html_content, temp_landing_page_id)
        except Exception as e:
            logger.error(f"שגיאה באינטגרציית טפסים: {str(e)}")
            return html_content, {'error': str(e)}
    
    @staticmethod
    def _extract_cta_elements(soup: BeautifulSoup, metadata: Dict[str, Any]):
        """מחלץ אלמנטי Call-to-Action מה-HTML"""
        
        # חיפוש כפתורי CTA
        cta_buttons = soup.find_all(['button', 'a'], class_=re.compile(r'cta|call-to-action|contact', re.I))
        for button in cta_buttons:
            text = button.get_text().strip()
            if text and 'cta_text' not in metadata:
                metadata['cta_text'] = text
                break
        
        # חיפוש מספרי טלפון
        phone_pattern = r'0\d{1,2}-?\d{7,8}|0\d{9,10}'
        all_text = soup.get_text()
        phone_matches = re.findall(phone_pattern, all_text)
        if phone_matches and 'cta_phone' not in metadata:
            metadata['cta_phone'] = phone_matches[0]
        
        # חיפוש הודעות CTA
        cta_texts = ['לפרטים', 'מידע נוסף', 'צור קשר', 'שלח הודעה']
        for element in soup.find_all(text=True):
            text = element.strip()
            for cta_text in cta_texts:
                if cta_text in text and 'cta_message' not in metadata:
                    metadata['cta_message'] = text
                    break
    
    @staticmethod
    def _extract_theme_config(soup: BeautifulSoup, metadata: Dict[str, Any]):
        """מחלץ הגדרות עיצוב וצבעים"""
        theme_config = {}
        
        # חילוץ צבעים מ-CSS variables
        style_tags = soup.find_all('style')
        for style in style_tags:
            css_content = style.get_text()
            color_matches = re.findall(r'--([^:]+):\s*(#[0-9a-fA-F]{6}|#[0-9a-fA-F]{3})', css_content)
            for var_name, color in color_matches:
                if 'primary' in var_name.lower():
                    theme_config['primary_color'] = color
                elif 'secondary' in var_name.lower():
                    theme_config['secondary_color'] = color
                elif 'accent' in var_name.lower():
                    theme_config['accent_color'] = color
        
        # חילוץ פונטים
        font_links = soup.find_all('link', href=re.compile(r'fonts\.googleapis\.com'))
        if font_links:
            theme_config['fonts'] = [link.get('href') for link in font_links]
        
        if theme_config:
            metadata['theme_config'] = theme_config
    
    @staticmethod
    def _inject_brand_data(html_content: str, brand_id: int) -> str:
        """מחדיר נתוני מותג ל-HTML"""
        try:
            from models import Brand
            brand = Brand.query.get(brand_id)
            if not brand:
                return html_content
            
            # החלפת מספרי טלפון דיפולטיביים במספר המותג
            processed_html = html_content
            brand_phone = getattr(brand, 'contact_phone', None) or getattr(brand, 'phone', None)
            if brand_phone:
                processed_html = processed_html.replace('0532062346', brand_phone)
                processed_html = processed_html.replace('0544995151', brand_phone)
            
            # החלפת שם החברה
            if brand.name:
                processed_html = processed_html.replace('BDNHOST', brand.name)
                processed_html = processed_html.replace('החברה שלנו', brand.name)
            
            return processed_html
            
        except Exception as e:
            logger.error(f"Error injecting brand data: {str(e)}")
            return html_content
    
    @staticmethod
    def _inject_system_elements(soup: BeautifulSoup, brand_id: int) -> BeautifulSoup:
        """מכניס אלמנטים קריטיים לסנכרון עם המערכת"""
        
        # הוספת meta tag לזיהוי מערכת
        if not soup.find('meta', attrs={'name': 'sms-dashboard-page'}):
            meta_tag = soup.new_tag('meta', attrs={'name': 'sms-dashboard-page', 'content': 'true'})
            if soup.head:
                soup.head.append(meta_tag)
        
        # הוספת CSS בסיסי למערכת (אם לא קיים)
        system_css = """
        <style id="sms-system-styles">
        /* SMS Dashboard System Styles */
        .sms-form-container { position: relative; }
        .sms-success-message { display: none; padding: 20px; background: #d4edda; border: 1px solid #c3e6cb; border-radius: 5px; color: #155724; text-align: center; }
        .sms-loading { opacity: 0.7; pointer-events: none; }
        .sms-notification { position: fixed; top: 20px; right: 20px; z-index: 9999; padding: 15px; border-radius: 5px; }
        .sms-notification.success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .sms-notification.error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        </style>
        """
        
        if not soup.find('style', id='sms-system-styles'):
            system_style = BeautifulSoup(system_css, 'html.parser')
            if soup.head:
                soup.head.append(system_style)
        
        # הוספת JavaScript בסיסי לטפסים (אם לא קיים)
        system_js = """
        <script id="sms-system-script">
        // SMS Dashboard System Integration
        (function() {
            // Auto-detect and enhance forms
            function enhanceForms() {
                const forms = document.querySelectorAll('form:not([data-sms-enhanced])');
                forms.forEach(form => {
                    form.setAttribute('data-sms-enhanced', 'true');
                    
                    // Add system fields
                    const brandInput = document.createElement('input');
                    brandInput.type = 'hidden';
                    brandInput.name = 'brand_id';
                    brandInput.value = '""" + str(brand_id) + """';
                    form.appendChild(brandInput);
                    
                    const sourceInput = document.createElement('input');
                    sourceInput.type = 'hidden';
                    sourceInput.name = 'source';
                    sourceInput.value = 'landing_page';
                    form.appendChild(sourceInput);
                    
                    // Add landing page ID if available in URL
                    const landingPageInput = document.createElement('input');
                    landingPageInput.type = 'hidden';
                    landingPageInput.name = 'landing_page_id';
                    
                    // Try to extract from URL
                    const url = window.location.href;
                    const match = url.match(/\/landing-pages\/(\d+)/);
                    if (match) {
                        landingPageInput.value = match[1];
                    } else {
                        landingPageInput.value = '1'; // Default fallback
                    }
                    form.appendChild(landingPageInput);
                    
                    // Enhance form submission
                    form.addEventListener('submit', function(e) {
                        e.preventDefault();
                        
                        // Remove any existing success messages
                        const existingSuccess = document.querySelectorAll('.sms-success-message');
                        existingSuccess.forEach(msg => msg.remove());
                        
                        // Remove any existing error notifications
                        const existingErrors = document.querySelectorAll('.sms-notification');
                        existingErrors.forEach(error => error.remove());
                        
                        submitFormToSMS(this);
                    });
                });
            }
            
            // Submit form via SMS system
            function submitFormToSMS(form) {
                const formData = new FormData(form);
                const submitBtn = form.querySelector('button[type="submit"], input[type="submit"]');
                const originalText = submitBtn ? submitBtn.textContent || submitBtn.value : '';
                
                // Show loading state
                if (submitBtn) {
                    submitBtn.textContent = 'שולח...';
                    submitBtn.disabled = true;
                }
                
                fetch('/api/landing-page/submit', {
                    method: 'POST',
                    body: formData
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        showSuccessMessage(form, data.message || 'תודה על פנייתך! נחזור אליך בהקדם.');
                    } else {
                        showError('שגיאה בשליחת הטופס: ' + (data.error || data.message || 'נסה שוב'));
                    }
                })
                .catch(error => {
                    showError('שגיאה בחיבור לשרת');
                })
                .finally(() => {
                    if (submitBtn) {
                        submitBtn.textContent = originalText;
                        submitBtn.disabled = false;
                    }
                });
            }
            
            // Show success message
            function showSuccessMessage(form, message) {
                const successDiv = document.createElement('div');
                successDiv.className = 'sms-success-message';
                successDiv.innerHTML = '<h3>✓ הפנייה נשלחה בהצלחה!</h3><p>' + (message || 'נצור עמך קשר בהקדם האפשרי') + '</p>';
                form.style.display = 'none';
                form.parentNode.insertBefore(successDiv, form.nextSibling);
                successDiv.style.display = 'block';
                
                // Remove any existing notifications
                const existingNotifications = document.querySelectorAll('.sms-notification');
                existingNotifications.forEach(notification => notification.remove());
            }
            
            // Show error notification
            function showError(message) {
                const notification = document.createElement('div');
                notification.className = 'sms-notification error';
                notification.textContent = message;
                document.body.appendChild(notification);
                
                setTimeout(() => {
                    notification.remove();
                }, 5000);
            }
            
            // Initialize when DOM is ready
            if (document.readyState === 'loading') {
                document.addEventListener('DOMContentLoaded', enhanceForms);
            } else {
                enhanceForms();
            }
        })();
        </script>
        """
        
        if not soup.find('script', id='sms-system-script'):
            system_script = BeautifulSoup(system_js, 'html.parser')
            if soup.body:
                soup.body.append(system_script)
            elif soup.html:
                soup.html.append(system_script)
        
        return soup
    
    @staticmethod
    def validate_html_import(html_content: str) -> Dict[str, Any]:
        """מאמת HTML לפני יבוא"""
        validation_result = {
            'valid': True,
            'warnings': [],
            'suggestions': []
        }
        
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # בדיקת מבנה HTML בסיסי
            if not soup.find('html'):
                validation_result['warnings'].append('לא נמצא תג <html> - יתווסף אוטומטית')
            
            if not soup.find('head'):
                validation_result['warnings'].append('לא נמצא תג <head> - יתווסף אוטומטית')
            
            if not soup.find('body'):
                validation_result['warnings'].append('לא נמצא תג <body> - יתווסף אוטומטית')
            
            # בדיקת טפסים
            forms = soup.find_all('form')
            if not forms:
                validation_result['suggestions'].append('מומלץ להוסיף טופס ליצירת קשר לשיפור ההמרות')
            
            # בדיקת אלמנטי CTA
            cta_elements = soup.find_all(['button', 'a'], class_=re.compile(r'cta|call|contact', re.I))
            if not cta_elements:
                validation_result['suggestions'].append('מומלץ להוסיף כפתורי Call-to-Action ברורים')
            
            # בדיקת responsive design
            viewport_meta = soup.find('meta', attrs={'name': 'viewport'})
            if not viewport_meta:
                validation_result['suggestions'].append('מומלץ להוסיף viewport meta tag לעיצוב רספונסיבי')
            
        except Exception as e:
            validation_result['valid'] = False
            validation_result['warnings'].append(f'שגיאה בניתוח HTML: {str(e)}')
        
        return validation_result
    
    @staticmethod
    def generate_template_suggestions(brand_id: int) -> List[Dict[str, str]]:
        """מציע תבניות HTML לפי המותג"""
        
        try:
            from models import Brand
            brand = Brand.query.get(brand_id)
            if not brand:
                return []
            
            suggestions = []
            
            # תבנית בסיסית
            suggestions.append({
                'name': 'תבנית מינימליסטית',
                'description': 'עיצוב נקי ופשוט עם פוקוס על התוכן',
                'preview_image': '/static/images/templates/minimal.jpg',
                'category': 'basic'
            })
            
            # תבניות לפי תחום עסקי
            if brand.industry == 'נדל"ן':
                suggestions.extend([
                    {
                        'name': 'תבנית נדל"ן מקצועית',
                        'description': 'עיצוב מתאים לחברות נדל"ן עם גלריית נכסים',
                        'preview_image': '/static/images/templates/real-estate.jpg',
                        'category': 'real_estate'
                    }
                ])
            
            elif brand.industry == 'טכנולוגיה':
                suggestions.extend([
                    {
                        'name': 'תבנית טכנולוגית מתקדמת',
                        'description': 'עיצוב מודרני עם אנימציות ואפקטים',
                        'preview_image': '/static/images/templates/tech.jpg',
                        'category': 'technology'
                    }
                ])
            
            return suggestions
            
        except Exception as e:
            logger.error(f"Error generating template suggestions: {str(e)}")
            return []

# Global service instance
html_import_service = HTMLImportService()