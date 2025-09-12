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
            from models_landing_pages import LandingPage, LandingPageSubmission
            from app import db
            
            # וידוא שדף הנחיתה קיים
            landing_page = LandingPage.query.get_or_404(landing_page_id)
            
            # חילוץ נתוני הטופס
            form_data = request.form.to_dict()
            
            logger.info(f"קבלת נתוני טופס מדף נחיתה #{landing_page_id}: {list(form_data.keys())}")
            
            # יצירת submission record תחילה (תמיד צריך להצליח)
            submission = LandingPageSubmission(
                landing_page_id=landing_page_id,
                name=form_data.get('name', '').strip(),
                email=form_data.get('email', '').strip(),
                phone=form_data.get('phone', '').strip(),
                message=form_data.get('message', '').strip(),
                ip_address=request.environ.get('REMOTE_ADDR'),
                user_agent=request.headers.get('User-Agent')
            )
            
            db.session.add(submission)
            db.session.commit()  # שמירה ראשונה - תמיד צריכה להצליח
            
            # ניסיון ליצור ליד
            lead_created = False
            try:
                # יצירת ליד מהנתונים
                new_lead = FormIntegrationService.create_lead_from_form_data(form_data, landing_page_id)
                
                if new_lead:
                    # קישור submission לליד
                    submission.lead_id = new_lead.id
                    submission.processed = True
                    db.session.commit()
                    lead_created = True
                    
                    logger.info(f"נוצר ליד #{new_lead.id} עבור submission #{submission.id}")
                else:
                    logger.warning(f"לא ניתן ליצור ליד עבור submission #{submission.id}")
                    
            except Exception as lead_error:
                logger.error(f"שגיאה ביצירת ליד מטופס: {str(lead_error)}")
                import traceback
                logger.error(traceback.format_exc())
                # לא עושים rollback כי ה-submission כבר נשמר
                try:
                    db.session.rollback()  # רק עבור ניסיון הליד
                except:
                    pass
            
            # הצלחה - תמיד מציגים תודה, גם אם הליד לא נוצר
            success_message = "תודה על פנייתך! נחזור אליך בהקדם."
            if lead_created:
                success_message += " הפנייה שלך נרשמה במערכת הלידים שלנו."
            
            # אם יש דף תודה - הכווה אליו
            if landing_page.thank_you_url:
                return redirect(landing_page.thank_you_url + f"?success=1&message={success_message}")
            
            # אחרת - חזרה לדף הנחיתה עם הודעת הצלחה
            lead_id = new_lead.id if 'new_lead' in locals() and new_lead else submission.id
            return render_template('landing_pages/thank_you.html', 
                                 landing_page=landing_page,
                                 message=success_message,
                                 lead_id=lead_id)
                
        except Exception as e:
            logger.error(f"שגיאה בטיפול בטופס דף נחיתה #{landing_page_id}: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            
            # ניסיון rollback בטוח
            try:
                db.session.rollback()
            except:
                pass
                
            # במקום 500, מציגים דף תודה כללי
            try:
                landing_page = LandingPage.query.get(landing_page_id)
                return render_template('landing_pages/thank_you.html', 
                                     landing_page=landing_page,
                                     message="תודה על פנייתך! אנו נבדוק את הפרטים ונחזור אליך.")
            except:
                # אם גם זה נכשל, דף תודה בסיסי
                return """
                <!DOCTYPE html>
                <html dir="rtl">
                <head>
                    <title>תודה</title>
                    <meta charset="utf-8">
                    <style>
                        body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
                        .success { color: #28a745; font-size: 24px; margin-bottom: 20px; }
                        .message { font-size: 18px; }
                    </style>
                </head>
                <body>
                    <div class="success">✓ תודה על פנייתך!</div>
                    <div class="message">קיבלנו את פנייתך ונחזור אליך בהקדם האפשרי.</div>
                </body>
                </html>
                """
    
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
            from models_landing_pages import LandingPage, LandingPageSubmission
            from app import db
            
            # וידוא שדף הנחיתה קיים
            landing_page = LandingPage.query.get_or_404(landing_page_id)
            
            # חילוץ נתוני הטופס
            form_data = request.get_json() or request.form.to_dict()
            
            logger.info(f"API קבלת נתוני טופס מדף נחיתה #{landing_page_id}: {list(form_data.keys())}")
            
            # יצירת submission record תחילה (תמיד צריך להצליח)
            submission = LandingPageSubmission(
                landing_page_id=landing_page_id,
                name=form_data.get('name', '').strip(),
                email=form_data.get('email', '').strip(),
                phone=form_data.get('phone', '').strip(),
                message=form_data.get('message', '').strip(),
                ip_address=request.environ.get('REMOTE_ADDR'),
                user_agent=request.headers.get('User-Agent')
            )
            
            db.session.add(submission)
            db.session.commit()  # שמירה ראשונה - תמיד צריכה להצליח
            
            # ניסיון ליצור ליד
            lead_created = False
            try:
                # יצירת ליד
                new_lead = FormIntegrationService.create_lead_from_form_data(form_data, landing_page_id)
                
                if new_lead:
                    # קישור submission לליד
                    submission.lead_id = new_lead.id
                    submission.processed = True
                    db.session.commit()
                    lead_created = True
                    
                    logger.info(f"API נוצר ליד #{new_lead.id} עבור submission #{submission.id}")
                else:
                    logger.warning(f"API לא ניתן ליצור ליד עבור submission #{submission.id}")
                    
            except Exception as lead_error:
                logger.error(f"API שגיאה ביצירת ליד מטופס: {str(lead_error)}")
                import traceback
                logger.error(traceback.format_exc())
                # לא עושים rollback כי ה-submission כבר נשמר
                try:
                    db.session.rollback()  # רק עבור ניסיון הליד
                except:
                    pass
            
            # הצלחה - תמיד מחזירים תודה, גם אם הליד לא נוצר
            message = 'תודה על פנייתך! נחזור אליך בהקדם.'
            if lead_created:
                message += ' הפנייה שלך נרשמה במערכת הלידים שלנו.'
                
            return jsonify({
                'success': True,
                'message': message,
                'lead_id': new_lead.id if lead_created and new_lead else submission.id
            })
                
        except Exception as e:
            logger.error(f"API שגיאה בטיפול בטופס: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            
            # ניסיון rollback בטוח
            try:
                db.session.rollback()
            except:
                pass
                
            # במקום 500, מחזירים הצלחה עם הודעה כללית
            return jsonify({
                'success': True,
                'message': 'תודה על פנייתך! אנו נבדוק את הפרטים ונחזור אליך.'
            })
    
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
            
            # יצירת submission record תחילה (תמיד צריך להצליח)
            from models_landing_pages import LandingPageSubmission
            from app import db
            submission = LandingPageSubmission(
                landing_page_id=landing_page_id,
                name=form_data.get('name', '').strip(),
                email=form_data.get('email', '').strip(),
                phone=form_data.get('phone', '').strip(),
                message=form_data.get('message', '').strip(),
                ip_address=request.environ.get('REMOTE_ADDR'),
                user_agent=request.headers.get('User-Agent')
            )
            
            db.session.add(submission)
            db.session.commit()  # שמירה ראשונה - תמיד צריכה להצליח
            
            # ניסיון ליצור ליד
            lead_created = False
            new_lead = None
            try:
                # יצירת ליד
                new_lead = FormIntegrationService.create_lead_from_form_data(form_data, landing_page_id)
                
                if new_lead:
                    # קישור submission לליד
                    submission.lead_id = new_lead.id
                    submission.processed = True
                    db.session.commit()
                    lead_created = True
                    
                    logger.info(f"API כללי נוצר ליד #{new_lead.id} עבור submission #{submission.id}")
                else:
                    logger.warning(f"API כללי לא ניתן ליצור ליד עבור submission #{submission.id}")
                    
            except Exception as lead_error:
                logger.error(f"API כללי שגיאה ביצירת ליד מטופס: {str(lead_error)}")
                import traceback
                logger.error(traceback.format_exc())
                # לא עושים rollback כי ה-submission כבר נשמר
                try:
                    db.session.rollback()  # רק עבור ניסיון הליד
                except:
                    pass
            
            # הכוון לדף תודה - תמיד מצליח
            message = 'תודה על פנייתך! נחזור אליך בהקדם.'
            if lead_created:
                message = 'תודה על פנייתך! הפנייה שלך נרשמה במערכת הלידים שלנו.'
                
            return redirect(url_for('landing_form_thank_you', 
                                  landing_page_id=landing_page_id,
                                  lead_id=new_lead.id if new_lead else submission.id,
                                  message=message))
                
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