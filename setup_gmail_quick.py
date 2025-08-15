#!/usr/bin/env python3
"""
הגדרה מהירה של Gmail עבור SMS4BIZZ
פתרון זמני עד שהדומיין SMS4BIZZ.TOP יהיה מוכן
"""

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models_email import EmailSettings

def setup_gmail_for_sms4bizz():
    """הגדרת Gmail עבור SMS4BIZZ"""
    
    print("📧 הגדרת Gmail עבור SMS4BIZZ")
    print("=" * 40)
    print()
    print("⚠️  הדומיין SMS4BIZZ.TOP עדיין לא מגדיר שרתי מייל.")
    print("נגדיר Gmail בינתיים כפתרון זמני שיעבוד מיד.")
    print()
    print("📋 מה שאתה צריך:")
    print("1. חשבון Gmail (יכול להיות אישי)")
    print("2. להפעיל אימות דו-שלבי")
    print("3. ליצור App Password")
    print()
    print("🔧 הוראות מהירות:")
    print("• עבור ל-myaccount.google.com")
    print("• Security → 2-Step Verification (הפעל)")
    print("• Security → App passwords → Create new")
    print("• בחר 'Mail' כקטגוריה")
    print()
    
    # קבלת פרטים
    gmail_address = input("כתובת Gmail שלך: ").strip()
    if not gmail_address:
        print("❌ חסרה כתובת Gmail")
        return
    
    app_password = input("App Password מ-Google (16 תווים): ").strip()
    if not app_password:
        print("❌ חסר App Password")
        return
    
    # בחירת שם המותג
    from_name_options = [
        "SMS4BIZZ",
        "SMS4BIZZ.TOP", 
        "BDNHOST SMS4BIZZ",
        "מותאם אישית"
    ]
    
    print(f"\nשם השולח בתיבת המייל:")
    for i, name in enumerate(from_name_options, 1):
        print(f"{i}. {name}")
    
    name_choice = input("בחר אפשרות (1-4): ").strip()
    
    if name_choice == "4":
        from_name = input("הכנס שם מותאם: ").strip() or "SMS4BIZZ"
    elif name_choice in ['1', '2', '3']:
        from_name = from_name_options[int(name_choice) - 1]
    else:
        from_name = "SMS4BIZZ"
    
    # שמירה במסד הנתונים
    with app.app_context():
        try:
            settings = EmailSettings.get_settings()
            
            # עדכון הגדרות Gmail
            settings.smtp_server = 'smtp.gmail.com'
            settings.smtp_port = 587
            settings.smtp_use_tls = True
            settings.smtp_username = gmail_address
            settings.smtp_password = app_password
            settings.smtp_from_email = gmail_address
            settings.smtp_from_name = from_name
            settings.daily_send_limit = 500  # Gmail מאפשר עד 500 ביום
            settings.hourly_send_limit = 50
            
            db.session.commit()
            
            print(f"\n✅ Gmail הוגדר בהצלחה עבור SMS4BIZZ!")
            print(f"📧 שרת: smtp.gmail.com:587")
            print(f"👤 שולח: {from_name} <{gmail_address}>")
            print(f"🔒 הגנה: TLS")
            print(f"📊 מגבלות: {settings.daily_send_limit} ביום, {settings.hourly_send_limit} בשעה")
            print("\n🔄 אתחל את השרת כדי שההגדרות ייכנסו לתוקף")
            
            # בדיקה מיידית
            print("\n🧪 בודק חיבור...")
            from services.email_service import EmailService
            email_service = EmailService()
            
            if email_service.is_available():
                print("✅ החיבור לGmail הצליח!")
                
                # שליחת מייל בדיקה (אופציונלי)
                test_send = input("\nלשלוח מייל בדיקה ל-yaaqovb@gmail.com? (y/n): ").strip().lower()
                
                if test_send == 'y':
                    print("📤 שולח מייל בדיקה...")
                    
                    success, message = email_service.send_email(
                        recipient_email='yaaqovb@gmail.com',
                        subject="🎉 מערכת המייל של SMS4BIZZ פועלת!",
                        html_content=f"""
                        <div dir="rtl" style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 30px; border-radius: 10px; color: white; text-align: center;">
                            <h1>🎉 מערכת המייל פועלת!</h1>
                            <h2>SMS4BIZZ.TOP</h2>
                        </div>
                        
                        <div style="padding: 30px; background: #f8f9fa; border-radius: 10px; margin-top: 20px;">
                            <p><strong>שלום!</strong></p>
                            <p>מערכת המייל של SMS AI Dashboard כעת פועלת בהצלחה!</p>
                            
                            <h3>✅ מה עובד:</h3>
                            <ul>
                                <li>חיבור דרך Gmail SMTP</li>
                                <li>שליחת מיילים אוטומטיים</li>
                                <li>תבניות מייל מותאמות</li>
                                <li>מעקב אחר סטטוס שליחה</li>
                            </ul>
                            
                            <div style="background: #e3f2fd; padding: 20px; border-radius: 5px; margin: 20px 0;">
                                <h4>📊 פרטים טכניים:</h4>
                                <p><strong>שולח:</strong> {from_name} &lt;{gmail_address}&gt;</p>
                                <p><strong>שרת:</strong> smtp.gmail.com:587 (TLS)</p>
                                <p><strong>מגבלות:</strong> 500 מיילים ביום</p>
                            </div>
                            
                            <p><strong>הערה:</strong> כאשר הדומיין SMS4BIZZ.TOP יהיה מוכן עם שרתי מייל, נוכל לעבור אליו.</p>
                            
                            <hr style="margin: 30px 0;">
                            <p>בהצלחה!<br>
                            <strong>מערכת SMS AI Dashboard</strong></p>
                        </div>
                        </div>
                        """,
                        text_content=f"""
מערכת המייל של SMS4BIZZ פועלת!

שלום!

מערכת המייל של SMS AI Dashboard כעת פועלת בהצלחה!

מה עובד:
✅ חיבור דרך Gmail SMTP  
✅ שליחת מיילים אוטומטיים
✅ תבניות מייל מותאמות
✅ מעקב אחר סטטוס שליחה

פרטים טכניים:
שולח: {from_name} <{gmail_address}>
שרת: smtp.gmail.com:587 (TLS)
מגבלות: 500 מיילים ביום

הערה: כאשר הדומיין SMS4BIZZ.TOP יהיה מוכן עם שרתי מייל, נוכל לעבור אליו.

בהצלחה!
מערכת SMS AI Dashboard
                        """
                    )
                    
                    if success:
                        print("✅ מייל בדיקה נשלח בהצלחה!")
                        print("🎉 המערכת מוכנה לשימוש!")
                    else:
                        print(f"❌ שליחה נכשלה: {message}")
                        
            else:
                print("❌ החיבור לGmail נכשל - יתכן שהפרטים שגויים")
            
        except Exception as e:
            print(f"❌ שגיאה בשמירת ההגדרות: {e}")

def show_gmail_setup_guide():
    """מדריך מפורט להגדרת Gmail"""
    
    print("📖 מדריך הגדרת App Password ב-Gmail")
    print("=" * 50)
    print()
    print("1️⃣  עבור לחשבון Google שלך:")
    print("   https://myaccount.google.com")
    print()
    print("2️⃣  לחץ על 'Security' בתפריט השמאלי")
    print()
    print("3️⃣  וודא שאימות דו-שלבי מופעל:")
    print("   • אם לא - לחץ על '2-Step Verification' והפעל")
    print("   • תצטרך להוסיף מספר טלפון")
    print()
    print("4️⃣  חזור ל-Security ולחץ על 'App passwords'")
    print()
    print("5️⃣  בחר 'Select app' → 'Mail'")
    print("   בחר 'Select device' → 'Other (Custom name)'")
    print("   כתוב: SMS4BIZZ Dashboard")
    print()
    print("6️⃣  לחץ 'Generate'")
    print("   תקבל סיסמה של 16 תווים כמו: abcd efgh ijkl mnop")
    print()
    print("7️⃣  העתק את הסיסמה (עם או בלי הרווחים)")
    print()
    print("⚠️  חשוב: זה לא הסיסמה הרגילה שלך ל-Gmail!")
    print("    זו סיסמת אפליקציה מיוחדת.")

if __name__ == "__main__":
    print("🔧 הגדרת מייל מהירה לSMS4BIZZ")
    print("=" * 40)
    print("1. הגדר Gmail עכשיו")
    print("2. הצג מדריך הגדרת App Password")
    print("3. יציאה")
    
    choice = input("\nבחר פעולה (1-3): ").strip()
    
    if choice == "1":
        setup_gmail_for_sms4bizz()
    elif choice == "2":
        show_gmail_setup_guide()
    elif choice == "3":
        print("👋 להתראות!")
    else:
        print("❌ בחירה לא תקינה")