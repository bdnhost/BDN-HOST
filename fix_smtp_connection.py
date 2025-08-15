#!/usr/bin/env python3
"""
תיקון בעיית חיבור SMTP
מעבר לפורט 587 עם TLS במקום 465
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailSettings

def fix_smtp_settings():
    """עדכון הגדרות SMTP לפורט 587"""
    
    with app.app_context():
        try:
            settings = EmailSettings.get_settings()
            
            print("הגדרות נוכחיות:")
            print(f"שרת: {settings.smtp_server}")
            print(f"פורט: {settings.smtp_port}")
            print(f"TLS: {settings.smtp_use_tls}")
            
            # עדכון לפורט 587 עם TLS
            settings.smtp_server = 'mail.bdnhost.net'
            settings.smtp_port = 587
            settings.smtp_use_tls = True
            settings.smtp_username = 'info@bdnhost.net'
            
            db.session.commit()
            
            print("\n✅ הגדרות עודכנו בהצלחה:")
            print(f"שרת: {settings.smtp_server}")
            print(f"פורט: {settings.smtp_port}")
            print(f"TLS: {settings.smtp_use_tls}")
            print("\n🔄 יש לאתחל את השרת כדי שההגדרות ייכנסו לתוקף")
            
        except Exception as e:
            print(f"❌ שגיאה: {e}")

if __name__ == "__main__":
    fix_smtp_settings()