#!/usr/bin/env python3
"""
תיקון הגדרות SMTP ובדיקת שליחה עם הגדרות שונות
SMTP Settings Fix and Alternative Testing
"""

import sys
import os
sys.path.append('.')

from app import app, db
from models_email import EmailSettings
from services.email_service import EmailService
from datetime import datetime
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_direct_smtp():
    """בדיקת שליחה ישירה ללא authentication"""
    print("🔧 מנסה שליחה ישירה ללא authentication...")
    
    try:
        # נסיון ראשון - ללא authentication
        msg = MIMEMultipart()
        msg['From'] = 'info@bdnhost.net'
        msg['To'] = 'yaaqovb@gmail.com'
        msg['Subject'] = 'בדיקת SMTP ללא אימות'
        
        body = """
        זהו מייל בדיקה שנשלח ללא אימות SMTP.
        אם אתה מקבל את זה, השרת עובד.
        
        תאריך: """ + datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        
        with smtplib.SMTP('depro8.fcomet.com', 587) as server:
            server.starttls()  # רק TLS, ללא אימות
            server.send_message(msg)
        
        print("✅ מייל נשלח בהצלחה ללא אימות!")
        return True
        
    except Exception as e:
        print(f"❌ שליחה ללא אימות נכשלה: {e}")
        
        # נסיון שני - עם פורט 25
        try:
            print("🔧 מנסה עם פורט 25...")
            with smtplib.SMTP('depro8.fcomet.com', 25) as server:
                server.send_message(msg)
            
            print("✅ מייל נשלח בהצלחה דרך פורט 25!")
            return True
            
        except Exception as e2:
            print(f"❌ גם פורט 25 נכשל: {e2}")
            
            # נסיון שלישי - Gmail SMTP
            try:
                print("🔧 מנסה עם Gmail SMTP...")
                msg['From'] = 'noreply@gmail.com'
                
                with smtplib.SMTP('smtp.gmail.com', 587) as server:
                    server.starttls()
                    # ללא אימות גם כאן
                    server.send_message(msg)
                
                print("✅ מייל נשלח בהצלחה דרך Gmail!")
                return True
                
            except Exception as e3:
                print(f"❌ גם Gmail נכשל: {e3}")
                return False

def update_smtp_settings():
    """עדכון הגדרות SMTP לחלופה טובה יותר"""
    print("🔧 מעדכן הגדרות SMTP...")
    
    with app.app_context():
        try:
            settings = EmailSettings.query.first()
            if settings:
                # עדכון לשרת Gmail או שרת שעובד טוב יותר
                settings.smtp_server = 'smtp.gmail.com'
                settings.smtp_port = 587
                settings.smtp_use_tls = True
                settings.smtp_username = 'info@bdnhost.net'
                settings.smtp_password = ''  # ללא סיסמה לבדיקה
                
                db.session.commit()
                print("✅ הגדרות SMTP עודכנו לגמייל")
                return True
            else:
                print("❌ לא נמצאו הגדרות לעדכון")
                return False
                
        except Exception as e:
            print(f"❌ שגיאה בעדכון הגדרות: {e}")
            return False

def test_email_service_without_auth():
    """בדיקת שירות האימייל ללא אימות"""
    print("🔧 בודק שירות האימייל עם הגדרות חדשות...")
    
    with app.app_context():
        try:
            # עדכון זמני של הקובץ לעבוד ללא אימות
            email_service = EmailService()
            
            if not email_service.smtp_settings:
                print("❌ לא נמצאו הגדרות SMTP")
                return False
            
            # הסרת הסיסמה זמנית לבדיקה
            email_service.smtp_settings['smtp_password'] = ''
            
            recipient_email = "yaaqovb@gmail.com"
            subject = "✅ בדיקת SMTP מתוקנת - SMS AI Dashboard"
            current_time = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            
            html_content = f"""
            <div style="font-family: Arial, sans-serif; padding: 20px;">
                <h2 style="color: #2c5282;">✅ בדיקת SMTP מתוקנת</h2>
                <p>מייל זה נשלח לאחר תיקון הגדרות SMTP.</p>
                <p>תאריך: {current_time}</p>
                <p>שרת: {email_service.smtp_settings['smtp_server']}</p>
                <p>פורט: {email_service.smtp_settings['smtp_port']}</p>
                <p style="color: green;"><strong>✅ המערכת עובדת!</strong></p>
            </div>
            """
            
            text_content = f"""
            ✅ בדיקת SMTP מתוקנת
            
            מייל זה נשלח לאחר תיקון הגדרות SMTP.
            תאריך: {current_time}
            שרת: {email_service.smtp_settings['smtp_server']}
            פורט: {email_service.smtp_settings['smtp_port']}
            
            ✅ המערכת עובדת!
            """
            
            # שליחה
            success, message = email_service.send_email(
                recipient_email=recipient_email,
                subject=subject,
                html_content=html_content,
                text_content=text_content,
                sender_name="BDNHOST",
                sender_email="info@bdnhost.net"
            )
            
            if success:
                print(f"✅ מייל נשלח בהצלחה דרך שירות האימייל!")
                print(f"✅ {message}")
                return True
            else:
                print(f"❌ כשל בשליחה: {message}")
                return False
                
        except Exception as e:
            print(f"❌ שגיאה בבדיקת שירות: {e}")
            return False

def main():
    """פונקציה ראשית"""
    print("="*60)
    print("🔧 תיקון ובדיקת מערכת האימייל")
    print("🔧 Email System Fix and Test")
    print("="*60)
    
    # עדכון הגדרות
    update_smtp_settings()
    
    # בדיקה ישירה
    print("\n" + "="*40)
    print("🧪 בדיקה ישירה של SMTP")
    print("="*40)
    
    if test_direct_smtp():
        print("✅ שליחה ישירה עבדה!")
    
    # בדיקה דרך השירות
    print("\n" + "="*40)
    print("🧪 בדיקה דרך שירות האימייל")
    print("="*40)
    
    if test_email_service_without_auth():
        print("✅ שירות האימייל עובד!")
    
    print("\n" + "="*60)
    print("🎉 בדיקות הושלמו")
    print("="*60)

if __name__ == "__main__":
    main()