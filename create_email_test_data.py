#!/usr/bin/env python3
"""
יצירת נתוני בדיקה למערכת המייל
יוצר תבניות מייל ומאתחל את המערכת
"""

import os
import sys
import logging
from datetime import datetime

# Add the current directory to the path to import our modules
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailTemplate, EmailSettings
from services.email_service import email_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_email_test_data():
    """יצירת נתוני בדיקה למערכת המייל"""
    
    with app.app_context():
        try:
            # יצירת הגדרות מייל בסיסיות
            settings = EmailSettings.get_settings()
            settings.smtp_server = 'localhost'
            settings.smtp_port = 587
            settings.smtp_username = 'info@bdnhost.net'
            settings.smtp_from_email = 'info@bdnhost.net'
            settings.smtp_from_name = 'BDNHOST'
            settings.daily_send_limit = 100
            settings.hourly_send_limit = 10
            db.session.commit()
            logger.info("✅ Email settings created/updated")
            
            # בדיקה אם כבר יש תבניות
            existing_templates = EmailTemplate.query.count()
            if existing_templates > 0:
                logger.info(f"📧 Found {existing_templates} existing email templates")
                return
            
            # יצירת תבנית ברוכים הבאים
            welcome_template = EmailTemplate(
                name="ברוכים הבאים - BDNHOST",
                subject="ברוכים הבאים ל-BDNHOST! 🎉",
                html_content="""
                <!DOCTYPE html>
                <html dir="rtl" lang="he">
                <head>
                    <meta charset="UTF-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1.0">
                    <title>ברוכים הבאים</title>
                    <style>
                        body { font-family: Arial, sans-serif; margin: 0; padding: 0; background-color: #f4f4f4; }
                        .container { max-width: 600px; margin: 0 auto; background-color: white; }
                        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; text-align: center; padding: 40px 20px; }
                        .content { padding: 40px 30px; }
                        .footer { background-color: #f8f9fa; padding: 20px; text-align: center; font-size: 12px; color: #666; }
                        .btn { display: inline-block; padding: 15px 30px; background-color: #007bff; color: white; text-decoration: none; border-radius: 5px; margin: 20px 0; }
                        .highlight { background-color: #e3f2fd; padding: 20px; border-radius: 8px; margin: 20px 0; border-left: 4px solid #2196f3; }
                    </style>
                </head>
                <body>
                    <div class="container">
                        <div class="header">
                            <h1>ברוכים הבאים ל-BDNHOST!</h1>
                            <p>הפתרונות הטכנולוגיים שלך</p>
                        </div>
                        
                        <div class="content">
                            <p>שלום {recipient_name},</p>
                            
                            <p>תודה רבה שבחרת להתחבר אלינו! אנחנו שמחים שאתה מצטרף למשפחת BDNHOST.</p>
                            
                            <div class="highlight">
                                <h3>השירותים שלנו כוללים:</h3>
                                <ul>
                                    <li>🌐 פיתוח אתרים מקצועיים</li>
                                    <li>📱 יישומי מובייל</li>
                                    <li>🚀 שיווק דיגיטלי</li>
                                    <li>🎓 הדרכות טכנולוגיות</li>
                                    <li>💼 ייעוץ עסקי</li>
                                </ul>
                            </div>
                            
                            <p>נשמח לעמוד לשירותך בכל נושא טכנולוגי. צוות המומחים שלנו כאן לעזור לך להצליח!</p>
                            
                            <div style="text-align: center;">
                                <a href="tel:+972544995151" class="btn">📞 צור קשר עכשיו</a>
                            </div>
                            
                            <p><strong>פרטי יצירת קשר:</strong><br>
                            📧 <a href="mailto:info@bdnhost.net">info@bdnhost.net</a><br>
                            📱 <a href="tel:+972544995151">054-499-5151</a><br>
                            🌐 <a href="https://sms4bizz.top">אתר האינטרנט שלנו</a></p>
                            
                            <p>בהמתנה לעבוד איתך,<br>
                            <strong>צוות BDNHOST</strong></p>
                        </div>
                        
                        <div class="footer">
                            <p>BDNHOST - הפתרונות הטכנולוגיים שלך | {current_date}</p>
                            <p><small>לא רוצה לקבל מיילים אלו? <a href="#">הסר הרשמה</a></small></p>
                        </div>
                    </div>
                </body>
                </html>
                """,
                text_content="""
ברוכים הבאים ל-BDNHOST!

שלום {recipient_name},

תודה רבה שבחרת להתחבר אלינו! אנחנו שמחים שאתה מצטרף למשפחת BDNHOST.

השירותים שלנו כוללים:
• פיתוח אתרים מקצועיים  
• יישומי מובייל
• שיווק דיגיטלי
• הדרכות טכנולוגיות
• ייעוץ עסקי

נשמח לעמוד לשירותך בכל נושא טכנולוגי. צוות המומחים שלנו כאן לעזור לך להצליח!

פרטי יצירת קשר:
מייל: info@bdnhost.net
טלפון: 054-499-5151
אתר: https://sms4bizz.top

בהמתנה לעבוד איתך,
צוות BDNHOST

BDNHOST - הפתרונות הטכנולוגיים שלך | {current_date}
                """,
                category="welcome",
                description="מייל ברוכים הבאים ללקוחות חדשים",
                available_variables=[
                    {"name": "recipient_name", "description": "שם הנמען", "default_value": "לקוח יקר"},
                    {"name": "current_date", "description": "תאריך נוכחי", "default_value": ""}
                ]
            )
            
            # יצירת תבנית מעקב אחרי ליד
            followup_template = EmailTemplate(
                name="מעקב לליד חדש",
                subject="המשך השיחה שלנו - הצעה מיוחדת מ-BDNHOST",
                html_content="""
                <!DOCTYPE html>
                <html dir="rtl" lang="he">
                <head>
                    <meta charset="UTF-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1.0">
                    <title>המשך השיחה</title>
                    <style>
                        body { font-family: Arial, sans-serif; margin: 0; padding: 0; background-color: #f4f4f4; }
                        .container { max-width: 600px; margin: 0 auto; background-color: white; }
                        .header { background: linear-gradient(135deg, #28a745 0%, #20c997 100%); color: white; text-align: center; padding: 30px 20px; }
                        .content { padding: 30px; }
                        .footer { background-color: #f8f9fa; padding: 20px; text-align: center; font-size: 12px; color: #666; }
                        .btn { display: inline-block; padding: 15px 30px; background-color: #28a745; color: white; text-decoration: none; border-radius: 5px; margin: 10px 0; }
                        .offer-box { background: linear-gradient(135deg, #ffeaa7 0%, #fab1a0 100%); padding: 25px; border-radius: 10px; margin: 20px 0; text-align: center; }
                        .services { background-color: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0; }
                    </style>
                </head>
                <body>
                    <div class="container">
                        <div class="header">
                            <h2>המשך השיחה שלנו</h2>
                            <p>מ-BDNHOST</p>
                        </div>
                        
                        <div class="content">
                            <p>שלום {recipient_name},</p>
                            
                            <p>רציתי להמשיך את השיחה שלנו ולוודא שאני יכול לעזור לך עם הצרכים שלך.</p>
                            
                            <div class="offer-box">
                                <h3>🎯 הצעה מיוחדת רק עבורך!</h3>
                                <p><strong>ייעוץ ראשוני חינם + הנחה של 15%</strong></p>
                                <p>על הפרויקט הראשון</p>
                            </div>
                            
                            <div class="services">
                                <h4>מה נוכל לעשות בשבילך:</h4>
                                <ul>
                                    <li>✅ ניתוח מעמיק של הצרכים שלך</li>
                                    <li>✅ הצעת פתרון מותאם אישית</li>
                                    <li>✅ הסבר מפורט על התהליך</li>
                                    <li>✅ הצעת מחיר שקופה וללא הפתעות</li>
                                </ul>
                            </div>
                            
                            <div style="text-align: center; margin: 30px 0;">
                                <a href="tel:+972544995151" class="btn">📞 בוא נדבר עכשיו</a>
                                <br>
                                <a href="mailto:info@bdnhost.net" class="btn" style="background-color: #007bff;">📧 שלח מייל</a>
                            </div>
                            
                            <p>האם יש לך שאלות ספציפיות? פשוט תכתב לי חזרה למייל הזה עם הפרטים.</p>
                            
                            <p>מחכה לשמוע ממך בקרוב,<br>
                            <strong>צוות BDNHOST</strong></p>
                        </div>
                        
                        <div class="footer">
                            <p>BDNHOST - הפתרונות הטכנולוגיים שלך</p>
                            <p><small>לא רוצה לקבל מיילים אלו? <a href="#">הסר הרשמה</a></small></p>
                        </div>
                    </div>
                </body>
                </html>
                """,
                text_content="""
המשך השיחה שלנו - BDNHOST

שלום {recipient_name},

רציתי להמשיך את השיחה שלנו ולוודא שאני יכול לעזור לך עם הצרכים שלך.

🎯 הצעה מיוחדת רק עבורך!
ייעוץ ראשוני חינם + הנחה של 15% על הפרויקט הראשון

מה נוכל לעשות בשבילך:
• ניתוח מעמיק של הצרכים שלך
• הצעת פתרון מותאם אישית  
• הסבר מפורט על התהליך
• הצעת מחיר שקופה וללא הפתעות

בוא נדבר:
טלפון: 054-499-5151
מייל: info@bdnhost.net

האם יש לך שאלות ספציפיות? פשוט תכתב לי חזרה למייל הזה עם הפרטים.

מחכה לשמוע ממך בקרוב,
צוות BDNHOST

BDNHOST - הפתרונות הטכנולוגיים שלך
                """,
                category="follow_up",
                description="מייל מעקב אחרי יצירת ליד חדש",
                available_variables=[
                    {"name": "recipient_name", "description": "שם הנמען", "default_value": "לקוח פוטנציאלי"}
                ]
            )
            
            # הוספה לבסיס הנתונים
            db.session.add(welcome_template)
            db.session.add(followup_template)
            db.session.commit()
            
            logger.info("✅ Created 2 email templates successfully")
            logger.info("📧 Email system is ready!")
            
        except Exception as e:
            logger.error(f"❌ Error creating email test data: {str(e)}")
            db.session.rollback()
            raise

if __name__ == "__main__":
    create_email_test_data()
    print("✅ Email system initialization completed!")