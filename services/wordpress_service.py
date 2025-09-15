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
from models import WordPressSite, WordPressPost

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
            
            # אם אין תוכן, ניצור תוכן בסיסי
            if not content:
                content = self._generate_basic_content(title)
            
            # נתוני הפוסט
            post_data = {
                'title': title,
                'content': content,
                'status': status
            }
            
            # שליחה ל-WordPress
            response = requests.post(
                f"{site.url}/wp-json/wp/v2/posts",
                headers=headers,
                json=post_data,
                timeout=30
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
    
    def _generate_basic_content(self, title: str) -> str:
        """יצירת תוכן בסיסי לפוסט"""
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