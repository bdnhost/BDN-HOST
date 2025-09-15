# -*- coding: utf-8 -*-
"""
WordPress Service - שירות בסיסי לניהול אתרי WordPress
מספק פונקציונליות יצירת פוסטים ובדיקת חיבור לאתרי WordPress
"""

import base64
import logging
import requests
from datetime import datetime
from typing import Dict, Any, Optional
import os

from app import db
from models import WordPressSite, WordPressPost, Brand
from services.enhanced_llm_service import enhanced_llm_service
from services.ai_provider_manager import TaskType

logger = logging.getLogger(__name__)


class WordPressService:
    """שירות בסיסי לניהול אתרי WordPress"""
    
    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.WordPressService")
    
    def _encrypt_password(self, password: str) -> str:
        """הצפנת סיסמה בסיסית עם base64"""
        try:
            # הצפנה פשוטה עם base64 (לא בטוחה מאוד אבל מספיקה למודול ראשוני)
            encrypted = base64.b64encode(password.encode()).decode()
            return encrypted
        except Exception as e:
            self.logger.error(f"Password encryption failed: {e}")
            return password  # fallback
    
    def _decrypt_password(self, encrypted_password: str) -> str:
        """פענוח סיסמה"""
        try:
            decrypted = base64.b64decode(encrypted_password.encode()).decode()
            return decrypted
        except Exception as e:
            self.logger.error(f"Password decryption failed: {e}")
            return encrypted_password  # fallback
    
    def test_connection(self, site_url: str, username: str, app_password: str) -> Dict[str, Any]:
        """בדיקת חיבור בסיסית לאתר WordPress"""
        try:
            # ניקוי URL
            if not site_url or not isinstance(site_url, str):
                return {
                    'success': False,
                    'error': 'כתובת אתר לא תקינה'
                }
                
            if not site_url.startswith(('http://', 'https://')):
                site_url = f"https://{site_url}"
            
            if site_url.endswith('/'):
                site_url = site_url[:-1]
            
            # יצירת credentials
            credentials = base64.b64encode(f"{username}:{app_password}".encode()).decode()
            headers = {
                'Authorization': f'Basic {credentials}',
                'Content-Type': 'application/json'
            }
            
            # בדיקת חיבור
            response = requests.get(f"{site_url}/wp-json/wp/v2/posts", 
                                   headers=headers, timeout=10)
            
            if response.status_code == 200:
                self.logger.info(f"WordPress connection successful: {site_url}")
                return {
                    'success': True,
                    'message': 'חיבור מוצלח לאתר WordPress',
                    'site_info': {
                        'posts_count': len(response.json()) if response.json() else 0
                    }
                }
            elif response.status_code == 401:
                return {
                    'success': False,
                    'error': 'שגיאת אימות - בדוק שם משתמש וסיסמת יישום'
                }
            else:
                return {
                    'success': False,
                    'error': f'שגיאת חיבור: {response.status_code}'
                }
                
        except requests.exceptions.Timeout:
            return {
                'success': False,
                'error': 'פסק זמן בחיבור לאתר - בדוק שהאתר זמין'
            }
        except requests.exceptions.ConnectionError:
            return {
                'success': False,
                'error': 'לא ניתן להתחבר לאתר - בדוק את כתובת האתר'
            }
        except Exception as e:
            self.logger.error(f"WordPress connection test failed: {e}")
            return {
                'success': False,
                'error': f'שגיאה: {str(e)}'
            }
    
    def create_site(self, brand_id: int, name: str, url: str, username: str, app_password: str) -> Dict[str, Any]:
        """יצירת אתר WordPress חדש"""
        try:
            # בדיקת חיבור לפני השמירה
            test_result = self.test_connection(url, username, app_password)
            if not test_result['success']:
                return test_result
            
            # הצפנת סיסמה
            encrypted_password = self._encrypt_password(app_password)
            
            # יצירת אתר חדש
            site = WordPressSite()
            site.brand_id = brand_id
            site.name = name
            site.url = url if url.startswith(('http://', 'https://')) else f"https://{url}"
            site.username = username
            site.app_password_encrypted = encrypted_password
            site.last_tested = datetime.utcnow()
            
            db.session.add(site)
            db.session.commit()
            
            self.logger.info(f"WordPress site created: {name} for brand {brand_id}")
            return {
                'success': True,
                'message': f'אתר {name} נוסף בהצלחה',
                'site_id': site.id
            }
            
        except Exception as e:
            db.session.rollback()
            self.logger.error(f"WordPress site creation failed: {e}")
            return {
                'success': False,
                'error': f'שגיאה ביצירת אתר: {str(e)}'
            }
    
    def create_post(self, site_id: int, title: str, content: str = None, status: str = 'draft') -> Dict[str, Any]:
        """יצירת פוסט WordPress"""
        try:
            # קבלת פרטי האתר
            site = WordPressSite.query.get(site_id)
            if not site or not site.is_active:
                return {
                    'success': False,
                    'error': 'אתר לא נמצא או לא פעיל'
                }
            
            # פענוח סיסמה
            app_password = self._decrypt_password(site.app_password_encrypted)
            
            # הכנת credentials
            credentials = base64.b64encode(f"{site.username}:{app_password}".encode()).decode()
            headers = {
                'Authorization': f'Basic {credentials}',
                'Content-Type': 'application/json'
            }
            
            # אם אין תוכן, ניצור תוכן מתקדם עם AI
            if not content:
                content = self._generate_ai_enhanced_content(title, site_id)
            
            # נתוני הפוסט
            post_data = {
                'title': title,
                'content': content,
                'status': status
            }
            
            # שליחה ל-WordPress עם timeout קצר
            response = requests.post(
                f"{site.url}/wp-json/wp/v2/posts",
                headers=headers,
                json=post_data,
                timeout=15  # קיצור ל-15 שניות למניעת WORKER TIMEOUT
            )
            
            if response.status_code == 201:
                wp_data = response.json()
                
                # שמירה במסד הנתונים שלנו
                post = WordPressPost()
                post.site_id = site_id
                post.wp_post_id = wp_data.get('id')
                post.title = title
                post.content = content
                post.status = status
                post.published_at = datetime.utcnow() if status == 'publish' else None
                
                db.session.add(post)
                db.session.commit()
                
                self.logger.info(f"WordPress post created: {title} on site {site.name}")
                return {
                    'success': True,
                    'message': f'פוסט "{title}" נוצר בהצלחה',
                    'post_id': wp_data.get('id'),
                    'post_url': wp_data.get('link', ''),
                    'status': status
                }
            
            elif response.status_code == 401:
                return {
                    'success': False,
                    'error': 'שגיאת אימות - בדוק הרשאות המשתמש'
                }
            else:
                error_data = response.json() if response.content else {}
                return {
                    'success': False,
                    'error': f'שגיאת WordPress: {error_data.get("message", response.status_code)}'
                }
                
        except Exception as e:
            db.session.rollback()
            self.logger.error(f"WordPress post creation failed: {e}")
            return {
                'success': False,
                'error': f'שגיאה ביצירת פוסט: {str(e)}'
            }
    
    def _generate_ai_enhanced_content(self, title: str, site_id: int) -> str:
        """🚀 יצירת תוכן מתקדם עם AI לפי מותג ונושא"""
        try:
            # שלב 1: קבלת מידע המותג מהאתר
            site = WordPressSite.query.get(site_id)
            if not site or not site.brand:
                self.logger.warning(f"Site {site_id} not found or no brand, using fallback content")
                return self._generate_fallback_content(title)
            
            brand = site.brand
            business_category = getattr(brand, 'business_category', 'general')
            
            # שלב 2: הכנת הקשר עסקי מפורט
            brand_context = {
                'name': brand.name,
                'business_category': business_category,
                'description': getattr(brand, 'description', ''),
                'primary_color': getattr(brand, 'primary_color', '#007cba'),
                'secondary_color': getattr(brand, 'secondary_color', '#ef4444'),
                'contact_phone': getattr(brand, 'contact_phone', ''),
                'contact_email': getattr(brand, 'contact_email', ''),
                'website_url': getattr(brand, 'website_url', '')
            }
            
            # שלב 3: יצירת תוכן מתקדם עם Enhanced LLM Service
            self.logger.info(f"Generating AI content for '{title}' in {business_category} category")
            
            # הכנת prompt מתקדם ליצירת תוכן WordPress
            content_prompt = self._create_wordpress_content_prompt(title, brand_context)
            
            # קריאה ל-Enhanced LLM Service עם timeout בטוח וfallback מיידי
            ai_response = None
            try:
                from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
                
                def ai_call():
                    return enhanced_llm_service.generate_response(
                        message=content_prompt,
                        analysis=None,
                        context={'brand': brand_context, 'content_type': 'wordpress_post'},
                        brand_context=brand_context,
                        model_preferences={
                            "hebrew_support": True,
                            "quality": True,
                            "business_aware": True,
                            "html_output": True
                        }
                    )
                
                # הרצה בטוחה עם timeout של 8 שניות
                with ThreadPoolExecutor(max_workers=1) as executor:
                    future = executor.submit(ai_call)
                    ai_response = future.result(timeout=8)
                
            except (Exception, FutureTimeoutError) as ai_error:
                self.logger.warning(f"AI service failed for '{title}' (fallback to enhanced content): {ai_error}")
                return self._generate_enhanced_fallback_content(title, brand_context)
            
            if ai_response and ai_response.get('response_text') and len(ai_response['response_text'].strip()) > 50:
                self.logger.info(f"AI content generated successfully for '{title}'")
                return ai_response['response_text']
            else:
                self.logger.warning(f"AI content generation failed or too short for '{title}', using enhanced fallback")
                return self._generate_enhanced_fallback_content(title, brand_context)
                
        except Exception as e:
            self.logger.error(f"Error in AI content generation: {e}")
            return self._generate_fallback_content(title)
    
    def _create_wordpress_content_prompt(self, title: str, brand_context: Dict) -> str:
        """יצירת prompt מתקדם ליצירת תוכן WordPress"""
        
        business_category = brand_context.get('business_category', 'general')
        brand_name = brand_context.get('name', 'החברה')
        
        # התאמת הוראות לפי תחום עסקי
        category_instructions = {
            'real_estate': {
                'focus': 'נדלן, השקעות, מגורים, קרקעות, שוק הנדלן הישראלי',
                'tone': 'מקצועי, אמין, עם דגש על השקעה חכמה',
                'cta': 'לייעוץ נדלן מקצועי ואישי'
            },
            'web_development': {
                'focus': 'פיתוח אתרים, טכנולוגיה, פתרונות דיגיטליים, אפליקציות',
                'tone': 'חדשני, טכני אבל נגיש, עם דגש על תוצאות',
                'cta': 'לפיתוח הפתרון הטכנולוגי שלכם'
            },
            'education': {
                'focus': 'הדרכות, קורסים, פיתוח מקצועי, למידה',
                'tone': 'מעשי, מעורר השראה, עם דגש על צמיחה',
                'cta': 'להרשמה לקורסים ותוכניות ההדרכה'
            },
            'general': {
                'focus': 'שירות מקצועי, ערך ללקוח, פתרונות איכותיים',
                'tone': 'ידידותי, מקצועי, עם דגש על שירות',
                'cta': 'לשירות מקצועי ואישי'
            }
        }
        
        category_info = category_instructions.get(business_category, category_instructions['general'])
        
        return f"""
יצור תוכן WordPress מקצועי ומעניין בעברית עבור:

**כותרת הפוסט**: {title}
**מותג**: {brand_name}
**תחום עסקי**: {business_category}
**מיקוד תוכן**: {category_info['focus']}
**טון**: {category_info['tone']}

דרישות תוכן:
1. **מבנה HTML מתקדם** - השתמש בתגיות HTML5 מתאימות
2. **תוכן איכותי** - מידע שימושי ומעניין הקשור לנושא
3. **התאמה לתחום** - תוכן ספציפי ל{business_category}
4. **SEO ידידותי** - כותרות H2, H3, פסקאות מובנות
5. **קריאה לפעולה** - עידוד ליצירת קשר בסוף
6. **אורך מתאים** - 300-500 מילים
7. **עברית תקינה** - שפה מקצועية וברורה

מבנה מומלץ:
- פתיחה מעניינת שמסבירה למה הנושא חשוב
- 2-3 נקודות מרכזיות עם פירוט
- דוגמאות מעשיות אם רלוונטי
- סיכום וקריאה לפעולה

חשוב: אל תכלול את הכותרת הראשית (H1) - רק תוכן לתוך הפוסט.
החזר רק HTML ללא הסברים נוספים.
"""
    
    def _generate_enhanced_fallback_content(self, title: str, brand_context: Dict) -> str:
        """יצירת תוכן fallback משופר עם הקשר מותג"""
        business_category = brand_context.get('business_category', 'general')
        brand_name = brand_context.get('name', 'החברה')
        contact_phone = brand_context.get('contact_phone', '')
        
        category_content = {
            'real_estate': {
                'intro': f'בעולם הנדלן המשתנה, הנושא של {title} הופך להיות יותר ויותר חשוב למשקיעים ולמחפשים דיור.',
                'points': [
                    'השוק הנדלן בישראל מציג הזדמנות ייחודיות',
                    'השקעה נכונה דורשת ידע וליווי מקצועי',
                    'המומחיות שלנו עוזרת לכם לקבל החלטות נכונות'
                ]
            },
            'web_development': {
                'intro': f'בעידן הדיגיטלי, {title} הם מרכיב חיוני בהצלחת כל עסק מודרני.',
                'points': [
                    'פתרונות טכנולוגיים מתקדמים מביאים תוצאות מדידות',
                    'השקעה בטכנולוגיה נכונה חוסכת זמן וכסף',
                    'הצוות שלנו מביא ניסיון רב בפיתוח פתרונות מותאמים'
                ]
            },
            'education': {
                'intro': f'למידה וצמיחה מקצועית בנושא {title} יכולים לשנות את הקריירה שלכם.',
                'points': [
                    'השקעה בלמידה היא ההשקעה הטובה ביותר שתוכלו לעשות',
                    'הידע המעשי שאתם רוכשים נשאר אתכם לכל החיים',
                    'הקורסים שלנו מותאמים לשוק הישראלי והצרכים המקומיים'
                ]
            }
        }
        
        content_info = category_content.get(business_category, {
            'intro': f'נושא "{title}" הוא רלוונטי ביותר בתחום שלנו ויכול להביא ערך משמעותי.',
            'points': [
                'הניסיון שלנו בתחום מאפשר לנו לספק שירות מקצועי',
                'כל פרויקט מטופל באופן אישי ומותאם',
                'אנו מחויבים למצוינות ושירות ברמה הגבוהה ביותר'
            ]
        })
        
        contact_info = f"📞 {contact_phone}" if contact_phone else "צרו קשר עמנו"
        
        return f"""
<p><strong>{content_info['intro']}</strong></p>

<h2>🔍 מה חשוב לדעת על "{title}"</h2>
<p>בתחום {business_category}, הנושא הזה מהווה חלק משמעותי מהפעילות העסקית. בואו נעמוק בפרטים:</p>

<h3>💡 נקודות מרכזיות לידיעתכם</h3>
<ul>
    <li>✅ {content_info['points'][0]}</li>
    <li>✅ {content_info['points'][1]}</li>
    <li>✅ {content_info['points'][2]}</li>
</ul>

<h3>🎯 מה אנחנו מציעים ב{brand_name}</h3>
<p>הצוות המקצועי שלנו מתמחה בכל היבטי <strong>{title}</strong> ומספק:</p>
<ul>
    <li>🔧 פתרונות מותאמים אישית לכל לקוח</li>
    <li>⚡ יישום מהיר ויעיל</li>
    <li>🏆 תמיכה מתמשכת לאורך כל הפרויקט</li>
    <li>📊 מעקב ודיווח מפורט על התקדמות</li>
</ul>

<h3>📞 בואו נתחיל לעבוד יחד</h3>
<p><strong>מעוניינים לקבל יעוץ מקצועי בנושא "{title}"?</strong></p>
<p>🎯 {contact_info} ובואו נתכנן יחד את הצעדים הבאים</p>
<p>💪 אנו כאן כדי להצליח את הפרויקט שלכם!</p>
"""
    
    def _generate_fallback_content(self, title: str) -> str:
        """תוכן fallback בסיסי למקרה של כשל מוחלט"""
        return f"""
<h2>{title}</h2>

<p>אנו שמחים לשתף אתכם מידע חשוב בנושא <strong>{title}</strong>.</p>

<h3>מה חשוב לדעת</h3>
<p>הנושא הזה רלוונטי ביותר לעסק שלכם ויכול להביא ערך משמעותי.</p>

<h3>המלצות שלנו</h3>
<p>אנו ממליצים לשקול את הנושא בזהירות ולפנות אלינו לייעוץ מקצועי.</p>

<h3>צרו קשר</h3>
<p>לפרטים נוספים ויעוץ מקצועי, צרו קשר עמנו.</p>
"""
    
    def get_site_posts(self, site_id: int, limit: int = 10) -> Dict[str, Any]:
        """קבלת פוסטים אחרונים של אתר"""
        try:
            posts = WordPressPost.query.filter_by(site_id=site_id)\
                                     .order_by(WordPressPost.created_at.desc())\
                                     .limit(limit).all()
            
            return {
                'success': True,
                'posts': [post.to_dict() for post in posts]
            }
            
        except Exception as e:
            self.logger.error(f"Getting site posts failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def update_site_status(self, site_id: int, is_active: bool) -> Dict[str, Any]:
        """עדכון סטטוס אתר"""
        try:
            site = WordPressSite.query.get(site_id)
            if not site:
                return {
                    'success': False,
                    'error': 'אתר לא נמצא'
                }
            
            site.is_active = is_active
            site.updated_at = datetime.utcnow()
            db.session.commit()
            
            return {
                'success': True,
                'message': f'סטטוס האתר עודכן ל{"פעיל" if is_active else "לא פעיל"}'
            }
            
        except Exception as e:
            db.session.rollback()
            self.logger.error(f"Site status update failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }


# יצירת instance גלובלי
wordpress_service = WordPressService()