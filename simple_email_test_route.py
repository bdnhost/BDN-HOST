#!/usr/bin/env python3
"""
נתיב פשוט לבדיקת מייל שעובד
Simple Email Test Route
"""

import sys
import os
sys.path.append('.')

from app import app, db
from flask import request, jsonify, render_template
from services.email_service import EmailService
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@app.route('/test-email-send', methods=['GET', 'POST'])
def test_email_send():
    """נתיב פשוט לבדיקת שליחת מייל"""
    
    if request.method == 'GET':
        # הצגת טופס פשוט
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>בדיקת מייל</title>
            <meta charset="utf-8">
            <style>
                body { font-family: Arial, sans-serif; margin: 50px; }
                .container { max-width: 500px; margin: 0 auto; }
                .form-group { margin-bottom: 15px; }
                label { display: block; margin-bottom: 5px; }
                input, textarea { width: 100%; padding: 8px; }
                button { background: #007bff; color: white; padding: 10px 20px; border: none; cursor: pointer; }
                .result { margin-top: 20px; padding: 15px; border-radius: 5px; }
                .success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
                .error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
            </style>
        </head>
        <body>
            <div class="container">
                <h2>🧪 בדיקת מערכת מייל</h2>
                <form method="POST">
                    <div class="form-group">
                        <label>כתובת מייל:</label>
                        <input type="email" name="email" value="yaaqovb@gmail.com" required>
                    </div>
                    <div class="form-group">
                        <label>נושא:</label>
                        <input type="text" name="subject" value="🧪 בדיקת מערכת מייל - SMS AI Dashboard">
                    </div>
                    <div class="form-group">
                        <label>תוכן המייל:</label>
                        <textarea name="content" rows="6">שלום,

זהו מייל בדיקה ממערכת ה-SMS AI Dashboard.

תאריך הבדיקה: """ + datetime.now().strftime("%d/%m/%Y %H:%M") + """

אם קיבלת מייל זה, המערכת עובדת בהצלחה! ✅

בברכה,
צוות BDNHOST</textarea>
                    </div>
                    <button type="submit">🚀 שלח מייל בדיקה</button>
                </form>
                
                <div style="margin-top: 30px; padding: 15px; background: #e9ecef; border-radius: 5px;">
                    <h4>📋 מידע מערכת:</h4>
                    <p><strong>זמן:</strong> """ + datetime.now().strftime("%d/%m/%Y %H:%M:%S") + """</p>
                    <p><strong>מערכת:</strong> SMS AI Dashboard</p>
                    <p><strong>בדיקה:</strong> מייל אוטומטי</p>
                </div>
            </div>
        </body>
        </html>
        """
    
    if request.method == 'POST':
        try:
            # קבלת נתונים מהטופס
            recipient_email = request.form.get('email')
            subject = request.form.get('subject')
            content = request.form.get('content')
            
            if not recipient_email or not subject or not content:
                return jsonify({
                    'success': False,
                    'error': 'חסרים פרטים בטופס'
                })
            
            # יצירת שירות מייל
            email_service = EmailService()
            
            if not email_service.smtp_settings:
                return """
                <div class="container">
                    <div class="result error">
                        <h3>❌ שירות האימייל לא זמין</h3>
                        <p>לא נמצאו הגדרות SMTP תקינות.</p>
                        <p><strong>פתרון:</strong> יש להגדיר שרת SMTP בהגדרות המערכת.</p>
                        <a href="/email/settings">עבור להגדרות SMTP</a>
                    </div>
                </div>
                """
            
            # שליחת המייל
            success, message = email_service.send_email(
                recipient_email=recipient_email,
                subject=subject,
                text_content=content,
                sender_name="BDNHOST",
                sender_email="info@bdnhost.net"
            )
            
            if success:
                return f"""
                <div class="container">
                    <div class="result success">
                        <h3>✅ מייל נשלח בהצלחה!</h3>
                        <p><strong>נמען:</strong> {recipient_email}</p>
                        <p><strong>נושא:</strong> {subject}</p>
                        <p><strong>הודעה:</strong> {message}</p>
                        <p><strong>זמן:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
                        <a href="/test-email-send">שלח מייל נוסף</a> | 
                        <a href="/email/dashboard">עבור לדשבורד מייל</a>
                    </div>
                </div>
                """
            else:
                return f"""
                <div class="container">
                    <div class="result error">
                        <h3>❌ שליחת המייל נכשלה</h3>
                        <p><strong>שגיאה:</strong> {message}</p>
                        <p><strong>זמן:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
                        <div style="margin-top: 15px; padding: 10px; background: #fff3cd; border: 1px solid #ffeaa7;">
                            <strong>💡 הצעות לפתרון:</strong>
                            <ul>
                                <li>בדוק את הגדרות השרת בהגדרות המייל</li>
                                <li>ודא שהסיסמה נכונה</li>
                                <li>נסה שרת SMTP אחר (Gmail, Outlook)</li>
                            </ul>
                        </div>
                        <a href="/test-email-send">נסה שוב</a> | 
                        <a href="/email/settings">עבור להגדרות</a>
                    </div>
                </div>
                """
                
        except Exception as e:
            logger.error(f"Error in test email route: {str(e)}")
            return f"""
            <div class="container">
                <div class="result error">
                    <h3>❌ שגיאה מערכתית</h3>
                    <p><strong>שגיאה:</strong> {str(e)}</p>
                    <p><strong>זמן:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
                    <a href="/test-email-send">נסה שוב</a>
                </div>
            </div>
            """

if __name__ == "__main__":
    print("נתיב בדיקת מייל זמין ב: http://localhost:5000/test-email-send")
    app.run(debug=True, port=5000)