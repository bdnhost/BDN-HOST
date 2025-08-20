#!/usr/bin/env python3
"""
שליחת מייל בדיקה מיידית ללא אינטראקציה
Automated Test Email Sending
"""

import sys
import os
sys.path.append('.')

from app import app, db
from services.email_service import EmailService
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def send_automated_test_email():
    """שליחת מייל בדיקה אוטומטית"""
    print("📧 שולח מייל בדיקה אוטומטי ל-yaaqovb@gmail.com...")
    
    with app.app_context():
        try:
            email_service = EmailService()
            
            if not email_service.smtp_settings:
                print("❌ שירות האימייל לא זמין")
                return False
            
            # פרטי המייל
            recipient_email = "yaaqovb@gmail.com"
            subject = "✅ בדיקת מערכת האימייל - SMS AI Dashboard"
            current_time = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
            
            html_content = f"""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white;">
                <div style="background: rgba(255,255,255,0.1); padding: 30px; border-radius: 15px; backdrop-filter: blur(10px);">
                    <div style="text-align: center; margin-bottom: 30px;">
                        <h1 style="color: #ffffff; margin: 0; font-size: 28px;">✅ בדיקת מערכת האימייל</h1>
                        <p style="color: #e0e7ff; margin: 10px 0 0 0;">SMS AI Dashboard</p>
                    </div>
                    
                    <div style="background: rgba(255,255,255,0.2); padding: 20px; border-radius: 10px; margin: 20px 0;">
                        <h3 style="color: #ffffff; margin-top: 0;">🎉 המערכת פועלת בהצלחה!</h3>
                        <ul style="color: #e0e7ff; line-height: 1.6;">
                            <li>⏰ תאריך שליחה: {current_time}</li>
                            <li>🚀 מערכת: SMS AI Dashboard</li>
                            <li>📧 שרת SMTP: depro8.fcomet.com</li>
                            <li>✨ סטטוס: הכל תקין ופועל!</li>
                        </ul>
                    </div>
                    
                    <div style="background: rgba(34, 197, 94, 0.2); padding: 15px; border-radius: 10px; margin: 20px 0; border-left: 4px solid #22c55e;">
                        <p style="margin: 0; color: #dcfce7;">
                            <strong>✅ בדיקה עברה בהצלחה!</strong><br>
                            מערכת האימייל מוכנה לשימוש מלא.
                        </p>
                    </div>
                    
                    <hr style="margin: 30px 0; border: none; border-top: 1px solid rgba(255,255,255,0.2);">
                    
                    <div style="text-align: center;">
                        <p style="font-size: 14px; color: #cbd5e1; margin: 0;">
                            📧 info@bdnhost.net | 📱 054-499-5151<br>
                            <strong>BDNHOST</strong> - SMS AI Dashboard
                        </p>
                    </div>
                </div>
            </div>
            """
            
            text_content = f"""
            ✅ בדיקת מערכת האימייל - SMS AI Dashboard
            ==========================================
            
            🎉 המערכת פועלת בהצלחה!
            
            פרטי הבדיקה:
            ⏰ תאריך שליחה: {current_time}
            🚀 מערכת: SMS AI Dashboard
            📧 שרת SMTP: depro8.fcomet.com
            ✨ סטטוס: הכל תקין ופועל!
            
            ✅ בדיקה עברה בהצלחה!
            מערכת האימייל מוכנה לשימוש מלא.
            
            ---
            📧 info@bdnhost.net | 📱 054-499-5151
            BDNHOST - SMS AI Dashboard
            """
            
            # שליחת המייל
            success, message = email_service.send_email(
                recipient_email=recipient_email,
                subject=subject,
                html_content=html_content,
                text_content=text_content,
                sender_name="BDNHOST",
                sender_email="info@bdnhost.net"
            )
            
            if success:
                print(f"✅ מייל בדיקה נשלח בהצלחה ל-{recipient_email}!")
                print(f"✅ {message}")
                print("🎉 מערכת האימייל פועלת כראוי!")
                return True
            else:
                print(f"❌ כשל בשליחת מייל: {message}")
                return False
                
        except Exception as e:
            print(f"❌ שגיאה בשליחת מייל בדיקה: {e}")
            return False

def main():
    """פונקציה ראשית"""
    print("="*60)
    print("🚀 בדיקה אוטומטית של מערכת האימייל")
    print("🚀 Automated Email System Test")
    print("="*60)
    
    if send_automated_test_email():
        print("\n" + "="*60)
        print("🎉 בדיקת האימייל הושלמה בהצלחה!")
        print("✅ המערכת מוכנה לשימוש")
        print("="*60)
    else:
        print("\n" + "="*60)
        print("❌ בדיקת האימייל נכשלה")
        print("💡 יש לבדוק את הגדרות ה-SMTP")
        print("="*60)

if __name__ == "__main__":
    main()