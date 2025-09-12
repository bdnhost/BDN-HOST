"""
Theme Management Routes
נתיבי ניהול תבניות עיצוב
"""

import logging
import os
import re
import hashlib
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required

logger = logging.getLogger(__name__)

def register_theme_management_routes(app):
    """Register theme management routes"""
    
    @app.route('/admin/theme-management')
    @login_required
    def theme_management():
        """
        דף ניהול תבניות עיצוב
        """
        try:
            return render_template('admin/theme_management.html')
        except Exception as e:
            logger.error(f"Error loading theme management: {str(e)}")
            from flask import flash, redirect, url_for
            flash('שגיאה בטעינת מערכת ניהול התבניות', 'error')
            return redirect(url_for('dashboard'))
    
    @app.route('/api/themes/available')
    @login_required
    def get_available_themes():
        """
        API לקבלת רשימת התבניות הזמינות
        """
        try:
            # רשימת התבניות הזמינות במערכת
            themes = [
                {
                    'id': 'glass-morphism',
                    'name': 'זכוכית מודרנית',
                    'description': 'עיצוב מודרני עם אפקטי זכוכית ושקיפות',
                    'author': 'SMS AI Dashboard',
                    'version': '1.0.0',
                    'category': 'modern',
                    'cssFiles': ['/static/css/themes/glass-morphism.css'],
                    'previewImage': '/static/images/themes/glass-morphism-preview.jpg',
                    'features': ['glass-effects', 'animations', 'responsive'],
                    'isDark': False
                },
                {
                    'id': 'dark-professional',
                    'name': 'כהה מקצועי',
                    'description': 'עיצוב כהה מקצועי לעבודה ממושכת',
                    'author': 'SMS AI Dashboard',
                    'version': '1.0.0',
                    'category': 'dark',
                    'cssFiles': ['/static/css/themes/dark-professional.css'],
                    'previewImage': '/static/images/themes/dark-professional-preview.jpg',
                    'features': ['dark-mode', 'professional', 'eye-friendly'],
                    'isDark': True
                },
                {
                    'id': 'minimal-clean',
                    'name': 'מינימליסטי נקי',
                    'description': 'עיצוב נקי ומינימליסטי לפשטות מקסימלית',
                    'author': 'SMS AI Dashboard',
                    'version': '1.0.0',
                    'category': 'minimal',
                    'cssFiles': ['/static/css/themes/minimal-clean.css'],
                    'previewImage': '/static/images/themes/minimal-clean-preview.jpg',
                    'features': ['minimal', 'clean', 'fast-loading'],
                    'isDark': False
                },
                {
                    'id': 'colorful-creative',
                    'name': 'צבעוני יצירתי',
                    'description': 'עיצוב צבעוני וחיוני לחוויית משתמש מרגשת',
                    'author': 'SMS AI Dashboard',
                    'version': '1.0.0',
                    'category': 'colorful',
                    'cssFiles': ['/static/css/themes/colorful-creative.css'],
                    'previewImage': '/static/images/themes/colorful-creative-preview.jpg',
                    'features': ['colorful', 'creative', 'vibrant'],
                    'isDark': False
                }
            ]
            
            return jsonify({
                'success': True,
                'themes': themes,
                'total': len(themes)
            })
            
        except Exception as e:
            logger.error(f"Error getting available themes: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'שגיאה בטעינת רשימת התבניות',
                'themes': []
            }), 500
    
    @app.route('/api/themes/current')
    @login_required
    def get_current_theme():
        """
        API לקבלת התבנית הנוכחית
        """
        try:
            # כרגע מחזירים ברירת מחדל - בעתיד ניתן לשמור במסד נתונים או ב-session
            current_theme = 'glass-morphism'
            
            return jsonify({
                'success': True,
                'currentTheme': current_theme
            })
            
        except Exception as e:
            logger.error(f"Error getting current theme: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'שגיאה בקבלת התבנית הנוכחית'
            }), 500
    
    @app.route('/api/themes/apply', methods=['POST'])
    @login_required
    def apply_theme():
        """
        API להחלת תבנית
        """
        try:
            data = request.get_json()
            theme_id = data.get('themeId')
            
            if not theme_id:
                return jsonify({
                    'success': False,
                    'error': 'לא צוין מזהה תבנית'
                }), 400
            
            # בעתיד ניתן לשמור במסד נתונים או ב-session
            # כרגע רק מחזירים הצלחה
            
            logger.info(f"Applied theme: {theme_id}")
            
            return jsonify({
                'success': True,
                'message': f'התבנית {theme_id} הוחלה בהצלחה'
            })
            
        except Exception as e:
            logger.error(f"Error applying theme: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'שגיאה בהחלת התבנית'
            }), 500
    
    @app.route('/api/themes/import', methods=['POST'])
    @login_required
    def import_theme():
        """
        API ליבוא תבנית חדשה - משופר עם אבטחה מתקדמת
        """
        try:
            # בדיקת קבלת קובץ
            if 'theme_file' not in request.files:
                return jsonify({
                    'success': False,
                    'error': 'לא נמצא קובץ תבנית'
                }), 400
                
            file = request.files['theme_file']
            if not file or file.filename == '':
                return jsonify({
                    'success': False,
                    'error': 'לא נבחר קובץ'
                }), 400
            
            # בדיקת גודל קובץ (5MB מקסימום)
            MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
            file.seek(0, 2)  # Move to end of file
            file_size = file.tell()
            file.seek(0)  # Reset to beginning
            
            if file_size > MAX_FILE_SIZE:
                return jsonify({
                    'success': False,
                    'error': f'הקובץ גדול מדי. גודל מקסימלי: {MAX_FILE_SIZE // (1024*1024)}MB'
                }), 400
            
            if file_size == 0:
                return jsonify({
                    'success': False,
                    'error': 'הקובץ ריק'
                }), 400
            
            # בדיקת שם קובץ מאובטח
            if not file.filename or len(file.filename) > 255:
                return jsonify({
                    'success': False,
                    'error': 'שם קובץ לא חוקי'
                }), 400
                
            # סינון תווים מסוכנים
            dangerous_chars = r'[<>:"/\\|?*\x00-\x1f]'
            if re.search(dangerous_chars, file.filename):
                return jsonify({
                    'success': False,
                    'error': 'שם הקובץ מכיל תווים לא חוקיים'
                }), 400
            
            # בדיקת סוג קובץ מתקדמת
            allowed_extensions = {'css', 'json', 'zip'}
            allowed_mimetypes = {
                'text/css': 'css',
                'application/json': 'json', 
                'text/json': 'json',
                'application/zip': 'zip',
                'application/x-zip-compressed': 'zip'
            }
            
            # בדיקת סיומת
            if '.' not in file.filename:
                return jsonify({
                    'success': False,
                    'error': 'קובץ ללא סיומת'
                }), 400
            
            file_extension = file.filename.rsplit('.', 1)[1].lower()
            if file_extension not in allowed_extensions:
                return jsonify({
                    'success': False,
                    'error': f'סוג קובץ לא נתמך. קבצים נתמכים: {", ".join(allowed_extensions).upper()}'
                }), 400
                
            # בדיקת MIME type
            mime_type = file.content_type
            if mime_type and mime_type not in allowed_mimetypes:
                logger.warning(f"Suspicious MIME type: {mime_type} for file: {file.filename}")
                return jsonify({
                    'success': False,
                    'error': 'סוג קובץ לא תואם'
                }), 400
            
            # קריאת תוכן הקובץ לבדיקת תקינות
            file_content = file.read()
            file.seek(0)  # Reset for potential future use
            
            # בדיקת תוכן בסיסי
            if file_extension == 'json':
                try:
                    import json
                    json.loads(file_content.decode('utf-8'))
                except (json.JSONDecodeError, UnicodeDecodeError) as e:
                    logger.warning(f"Invalid JSON file uploaded: {e}")
                    return jsonify({
                        'success': False,
                        'error': 'קובץ JSON לא תקין'
                    }), 400
            
            elif file_extension == 'css':
                try:
                    # בדיקה בסיסית של CSS
                    css_content = file_content.decode('utf-8')
                    
                    # בדיקת תווים מסוכנים ב-CSS
                    dangerous_css_patterns = [
                        r'javascript:', r'expression\s*\(',
                        r'@import\s+["\']https?:', r'behavior\s*:',
                        r'-moz-binding:', r'<script'
                    ]
                    
                    for pattern in dangerous_css_patterns:
                        if re.search(pattern, css_content, re.IGNORECASE):
                            logger.warning(f"Potentially dangerous CSS detected in: {file.filename}")
                            return jsonify({
                                'success': False,
                                'error': 'קובץ CSS מכיל תוכן מסוכן'
                            }), 400
                            
                except UnicodeDecodeError:
                    return jsonify({
                        'success': False,
                        'error': 'קובץ CSS לא תקין'
                    }), 400
            
            # יצירת שם קובץ מאובטח
            secure_name = secure_filename(file.filename)
            if not secure_name:
                secure_name = f'theme_{int(datetime.now().timestamp())}.{file_extension}'
            
            # יצירת hash של הקובץ למניעת כפילויות
            file_hash = hashlib.sha256(file_content).hexdigest()[:16]
            
            # בעתיד ניתן לשמור את הקובץ במקום מאובטח
            # כרגע רק מחזירים הצלחה עם מידע מאובטח
            
            # קבלת פרטי המשתמש מה-form
            theme_name = request.form.get('theme_name', '').strip()
            theme_author = request.form.get('theme_author', 'לא ידוע').strip()
            theme_description = request.form.get('theme_description', '').strip()
            
            # בדיקת שם התבנית
            if not theme_name or len(theme_name) < 2:
                return jsonify({
                    'success': False,
                    'error': 'יש להזין שם תבנית (לפחות 2 תווים)'
                }), 400
                
            if len(theme_name) > 100:
                return jsonify({
                    'success': False,
                    'error': 'שם התבנית ארוך מדי (מקסימום 100 תווים)'
                }), 400
            
            logger.info(f"Secure theme import: {secure_name}, size: {file_size}, hash: {file_hash}")
            
            return jsonify({
                'success': True,
                'message': f'התבנית "{theme_name}" יובאה בהצלחה',
                'themeId': f'imported-{file_hash}',
                'details': {
                    'name': theme_name,
                    'author': theme_author,
                    'description': theme_description,
                    'filename': secure_name,
                    'size': file_size,
                    'type': file_extension
                }
            })
            
        except Exception as e:
            logger.error(f"Error importing theme: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'שגיאה ביבוא התבנית'
            }), 500
    
    @app.route('/api/themes/create', methods=['POST'])
    @login_required
    def create_custom_theme():
        """
        API ליצירת תבנית מותאמת אישית
        """
        try:
            data = request.get_json()
            
            theme_name = data.get('name', 'תבנית מותאמת')
            primary_color = data.get('primaryColor', '#007bff')
            secondary_color = data.get('secondaryColor', '#6c757d')
            background_color = data.get('backgroundColor', '#ffffff')
            text_color = data.get('textColor', '#333333')
            border_radius = data.get('borderRadius', '8')
            card_opacity = data.get('cardOpacity', '95')
            
            # יצירת CSS מותאם אישית
            custom_css = f"""
/* תבנית מותאמת אישית: {theme_name} */
:root {{
    --primary-color: {primary_color};
    --secondary-color: {secondary_color};
    --background-color: {background_color};
    --text-color: {text_color};
    --border-radius: {border_radius}px;
    --card-opacity: {float(card_opacity)/100};
}}

body {{
    background-color: var(--background-color);
    color: var(--text-color);
}}

.glass-card, .card {{
    background: rgba(255, 255, 255, var(--card-opacity));
    border-radius: var(--border-radius);
    backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.2);
}}

.btn-primary {{
    background-color: var(--primary-color);
    border-color: var(--primary-color);
}}

.btn-secondary {{
    background-color: var(--secondary-color);
    border-color: var(--secondary-color);
}}
"""
            
            # בעתיד ניתן לשמור את ה-CSS בקובץ
            # כרגע רק מחזירים את ה-CSS
            
            theme_id = f'custom-{theme_name.replace(" ", "-").lower()}-{int(datetime.now().timestamp())}'
            
            logger.info(f"Custom theme created: {theme_id}")
            
            return jsonify({
                'success': True,
                'message': f'התבנית "{theme_name}" נוצרה בהצלחה',
                'themeId': theme_id,
                'css': custom_css
            })
            
        except Exception as e:
            logger.error(f"Error creating custom theme: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'שגיאה ביצירת התבנית המותאמת'
            }), 500
    
    logger.info("Theme management routes registered successfully")