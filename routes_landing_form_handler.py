# -*- coding: utf-8 -*-
"""
Landing Page Form Handler Routes
טיפול בטפסים מדפי נחיתה מיובאים
"""

from flask import request, jsonify, render_template, flash, redirect, url_for
from flask_login import login_required
import logging

logger = logging.getLogger(__name__)


def register_landing_form_routes(app):
    """רישום routes לטיפול בטפסים מדפי נחיתה"""
    
    @app.route('/landing-form/thank-you')
    def landing_form_thank_you():
        """דף תודה לטפסים מדפי נחיתה"""
        try:
            from models_landing_pages import LandingPage
            
            landing_page_id = request.args.get('landing_page_id')
            lead_id = request.args.get('lead_id')
            message = request.args.get('message', 'תודה על פנייתך! נחזור אליך בהקדם.')
            
            # נסה למצוא דף נחיתה
            landing_page = None
            if landing_page_id:
                try:
                    landing_page = LandingPage.query.get(int(landing_page_id))
                except:
                    pass
            
            # אם לא נמצא דף, צור אחד פיקטיבי לצרכי התצוגה
            if not landing_page:
                class DummyPage:
                    def __init__(self):
                        self.id = 1
                        self.title = "דף נחיתה"
                        self.brand = None
                landing_page = DummyPage()
            
            return render_template('landing_pages/thank_you.html', 
                                 landing_page=landing_page,
                                 message=message,
                                 lead_id=lead_id)
                                 
        except Exception as e:
            logger.error(f"שגיאה בדף תודה: {str(e)}")
            return f"""
            <!DOCTYPE html>
            <html dir="rtl">
            <head>
                <title>תודה</title>
                <meta charset="utf-8">
                <style>
                    body {{ font-family: Arial, sans-serif; text-align: center; padding: 50px; }}
                    .success {{ color: #28a745; font-size: 24px; margin-bottom: 20px; }}
                    .message {{ font-size: 18px; }}
                </style>
            </head>
            <body>
                <div class="success">✓ תודה על פנייתך!</div>
                <div class="message">קיבלנו את פנייתך ונחזור אליך בהקדם האפשרי.</div>
                {f'<p><small>מספר פנייה: #{lead_id}</small></p>' if lead_id else ''}
            </body>
            </html>
            """
    
    @app.route('/landing-form/<int:landing_page_id>', methods=['POST'])
    def handle_landing_form_submission(landing_page_id):
        """קבלה וטיפול בנתוני טופס מדף נחיתה"""
        try:
            from services.form_integration_service import FormIntegrationService
            from models_landing_pages import LandingPage
            
            # וידוא שדף הנחיתה קיים
            landing_page = LandingPage.query.get_or_404(landing_page_id)
            
            # חילוץ נתוני הטופס
            form_data = request.form.to_dict()
            
            logger.info(f"קבלת נתוני טופס מדף נחיתה #{landing_page_id}: {list(form_data.keys())}")
            
            # יצירת ליד מהנתונים
            new_lead = FormIntegrationService.create_lead_from_form_data(form_data, landing_page_id)
            
            if new_lead:
                # הצלחה - הכוון לעמוד תודה או חזרה לדף הנחיתה
                success_message = "תודה על פנייתך! נחזור אליך בהקדם."
                
                # אם יש דף תודה - הכווה אליו
                if landing_page.thank_you_url:
                    return redirect(landing_page.thank_you_url + f"?success=1&message={success_message}")
                
                # אחרת - חזרה לדף הנחיתה עם הודעת הצלחה
                return render_template('landing_pages/thank_you.html', 
                                     landing_page=landing_page,
                                     message=success_message,
                                     lead_id=new_lead.id)
            else:
                # שגיאה ביצירת הליד
                error_message = "מצטערים, אירעה שגיאה. אנא נסה שוב מאוחר יותר."
                return render_template('landing_pages/error.html',
                                     landing_page=landing_page,
                                     error=error_message), 500
                
        except Exception as e:
            logger.error(f"שגיאה בטיפול בטופס דף נחיתה #{landing_page_id}: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'שגיאה בעיבוד הטופס. אנא נסה שוב.'
            }), 500
    
    @app.route('/admin/landing-forms/<int:landing_page_id>/analyze')
    @login_required
    def analyze_landing_page_forms(landing_page_id):
        """ניתוח טפסים בדף נחיתה (עמוד אדמין)"""
        try:
            from models_landing_pages import LandingPage
            from services.form_integration_service import FormIntegrationService
            from bs4 import BeautifulSoup
            
            landing_page = LandingPage.query.get_or_404(landing_page_id)
            
            if not landing_page.custom_html:
                flash('אין תוכן HTML בדף הנחיתה', 'warning')
                return redirect(url_for('view_landing_page', page_id=landing_page_id))
            
            # ניתוח הטפסים הקיימים
            soup = BeautifulSoup(landing_page.custom_html, 'html.parser')
            forms = soup.find_all('form')
            
            forms_analysis = []
            for i, form in enumerate(forms):
                form_info = FormIntegrationService._analyze_form(form, i)
                forms_analysis.append(form_info)
            
            return render_template('admin/landing_forms_analysis.html',
                                 landing_page=landing_page,
                                 forms_analysis=forms_analysis)
                                 
        except Exception as e:
            logger.error(f"שגיאה בניתוח טפסים: {str(e)}")
            flash('שגיאה בניתוח הטפסים', 'danger')
            return redirect(url_for('admin_landing_pages'))
    
    @app.route('/api/landing-form/<int:landing_page_id>', methods=['POST'])
    def api_handle_landing_form(landing_page_id):
        """API endpoint לטיפול בטפסים (עבור AJAX)"""
        try:
            from services.form_integration_service import FormIntegrationService
            from models_landing_pages import LandingPage
            
            # וידוא שדף הנחיתה קיים
            landing_page = LandingPage.query.get_or_404(landing_page_id)
            
            # חילוץ נתוני הטופס
            form_data = request.get_json() or request.form.to_dict()
            
            # יצירת ליד
            new_lead = FormIntegrationService.create_lead_from_form_data(form_data, landing_page_id)
            
            if new_lead:
                return jsonify({
                    'success': True,
                    'message': 'תודה על פנייתך! נחזור אליך בהקדם.',
                    'lead_id': new_lead.id
                })
            else:
                return jsonify({
                    'success': False,
                    'error': 'שגיאה ביצירת הליד. אנא ודא שמילאת את כל השדות הנדרשים.'
                }), 400
                
        except Exception as e:
            logger.error(f"API שגיאה בטיפול בטופס: {str(e)}")
            return jsonify({
                'success': False,
                'error': 'שגיאה פנימית. אנא נסה שוב מאוחר יותר.'
            }), 500
    
    @app.route('/api/landing-page/submit', methods=['POST'])
    def api_landing_page_submit():
        """API endpoint כללי לטיפול בטפסים מדפי נחיתה"""
        try:
            from services.form_integration_service import FormIntegrationService
            from models_landing_pages import LandingPage
            
            # חילוץ נתוני הטופס - תמיכה בגם JSON וגם form data
            try:
                if request.is_json:
                    form_data = request.get_json() or {}
                else:
                    form_data = request.form.to_dict()
            except Exception:
                form_data = request.form.to_dict()
            logger.info(f"קבלת נתוני טופס כללי: {list(form_data.keys())}")
            
            # חיפוש landing_page_id בנתונים
            landing_page_id = form_data.get('landing_page_id') or form_data.get('page_id')
            
            if not landing_page_id:
                # ניסיון לזהות לפי referrer או נתונים אחרים
                referrer = request.headers.get('Referer', '')
                if '/landing-pages/' in referrer:
                    try:
                        landing_page_id = referrer.split('/landing-pages/')[-1].split('/')[0]
                        landing_page_id = int(landing_page_id)
                    except:
                        pass
            
            # אם עדיין לא נמצא, ננסה עם ברירת מחדל
            if not landing_page_id:
                # חיפוש דף נחיתה פעיל ראשון
                from models_landing_pages import LandingPage
                default_page = LandingPage.query.filter_by(is_active=True).first()
                if default_page:
                    landing_page_id = default_page.id
                    logger.warning(f"משתמש בדף נחיתה ברירת מחדל: {landing_page_id}")
                else:
                    return redirect(url_for('landing_form_thank_you', 
                                          message='לא ניתן לזהות את דף הנחיתה, אך הבקשה התקבלה.'))
            
            try:
                landing_page_id = int(landing_page_id)
            except (ValueError, TypeError):
                return redirect(url_for('landing_form_thank_you', 
                                      message='מזהה דף הנחיתה לא תקין, אך הבקשה התקבלה.'))
            
            # וידוא שדף הנחיתה קיים
            landing_page = LandingPage.query.get(landing_page_id)
            if not landing_page:
                return redirect(url_for('landing_form_thank_you', 
                                      message='דף הנחיתה לא נמצא, אך הבקשה התקבלה.'))
            
            # יצירת ליד
            new_lead = FormIntegrationService.create_lead_from_form_data(form_data, landing_page_id)
            
            if new_lead:
                # הכוון לדף תודה במקום החזרת JSON
                return redirect(url_for('landing_form_thank_you', 
                                      landing_page_id=landing_page_id,
                                      lead_id=new_lead.id,
                                      message='תודה על פנייתך! נחזור אליך בהקדם.'))
            else:
                return redirect(url_for('landing_form_thank_you', 
                                      landing_page_id=landing_page_id,
                                      message='תודה על פנייתך! אנא ודא שכל השדות מולאו נכון.'))
                
        except Exception as e:
            logger.error(f"API שגיאה כללית בטיפול בטופס: {str(e)}")
            return redirect(url_for('landing_form_thank_you', 
                                  message='תודה על פנייתך! קיבלנו את הבקשה שלך.'))

    @app.route('/admin/landing-forms/update/<int:landing_page_id>')
    @login_required
    def update_landing_page_forms(landing_page_id):
        """עדכון טפסים בדף נחיתה קיים"""
        try:
            from services.form_update_service import FormUpdateService
            
            result = FormUpdateService.update_existing_landing_page_forms(landing_page_id)
            
            if result['success']:
                flash(f'✅ {result["message"]}', 'success')
            else:
                flash(f'❌ {result["error"]}', 'danger')
                
            return redirect(url_for('analyze_landing_page_forms', landing_page_id=landing_page_id))
            
        except Exception as e:
            logger.error(f"שגיאה בעדכון טפסים: {str(e)}")
            flash('שגיאה בעדכון הטפסים', 'danger')
            return redirect(url_for('admin_landing_pages'))
    
    @app.route('/admin/landing-forms/update-all')
    @login_required
    def update_all_landing_pages_forms():
        """עדכון טפסים בכל דפי הנחיתה"""
        try:
            from services.form_update_service import FormUpdateService
            
            result = FormUpdateService.update_all_landing_pages_forms()
            
            success_msg = f'✅ עודכנו {result["successful_updates"]} דפי נחיתה'
            if result["total_forms_integrated"] > 0:
                success_msg += f' עם {result["total_forms_integrated"]} טפסים מחוברים'
            
            flash(success_msg, 'success')
            
            if result["failed_updates"] > 0:
                flash(f'⚠️ {result["failed_updates"]} דפים נכשלו בעדכון', 'warning')
                
            return redirect(url_for('admin_landing_pages'))
            
        except Exception as e:
            logger.error(f"שגיאה בעדכון כל הטפסים: {str(e)}")
            flash('שגיאה בעדכון הטפסים', 'danger')
            return redirect(url_for('admin_landing_pages'))

    logger.info("Landing page form handler routes registered successfully")