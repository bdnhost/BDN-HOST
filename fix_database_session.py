#!/usr/bin/env python3
"""
תיקון בעיות session במסד הנתונים

הסקריפט מתקן בעיות עם session rollback ומנקה רשומות בעייתיות
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from datetime import datetime

# הגדרות מסד הנתונים
DATABASE_URL = os.environ.get('DATABASE_URL')
if not DATABASE_URL:
    print("ERROR: DATABASE_URL environment variable not set")
    sys.exit(1)

def fix_database_session():
    """תיקון בעיות session במסד הנתונים"""
    
    print("🔧 מתחיל תיקון בעיות session במסד הנתונים...")
    
    # יצירת חיבור חדש
    engine = create_engine(DATABASE_URL)
    Session = sessionmaker(bind=engine)
    
    try:
        # יצירת session חדש
        session = Session()
        
        print("📊 בדיקת רשומות בעייתיות...")
        
        # בדיקת רשומות response עם message_id NULL
        result = session.execute(text("""
            SELECT COUNT(*) as count 
            FROM response 
            WHERE message_id IS NULL
        """)).fetchone()
        
        null_responses = result.count if result else 0
        print(f"נמצאו {null_responses} רשומות תשובה עם message_id NULL")
        
        if null_responses > 0:
            print("🧹 מנקה רשומות תשובה עם message_id NULL...")
            session.execute(text("""
                DELETE FROM response 
                WHERE message_id IS NULL
            """))
            session.commit()
            print("✅ רשומות תשובה נוקו בהצלחה")
        
        # בדיקת רשומות בעייתיות נוספות
        result = session.execute(text("""
            SELECT COUNT(*) as count 
            FROM response r
            LEFT JOIN message m ON r.message_id = m.id
            WHERE m.id IS NULL AND r.message_id IS NOT NULL
        """)).fetchone()
        
        orphaned_responses = result.count if result else 0
        print(f"נמצאו {orphaned_responses} רשומות תשובה יתומות")
        
        if orphaned_responses > 0:
            print("🧹 מנקה רשומות תשובה יתומות...")
            session.execute(text("""
                DELETE FROM response 
                WHERE message_id IS NOT NULL 
                AND message_id NOT IN (SELECT id FROM message)
            """))
            session.commit()
            print("✅ רשומות תשובה יתומות נוקו בהצלחה")
        
        # בדיקת תקינות כללית
        print("🔍 בדיקת תקינות כללית...")
        
        # ספירת הודעות
        result = session.execute(text("SELECT COUNT(*) as count FROM message")).fetchone()
        message_count = result.count if result else 0
        print(f"סך הכל הודעות: {message_count}")
        
        # ספירת תשובות
        result = session.execute(text("SELECT COUNT(*) as count FROM response")).fetchone()
        response_count = result.count if result else 0
        print(f"סך הכל תשובות: {response_count}")
        
        # ספירת לידים
        result = session.execute(text("SELECT COUNT(*) as count FROM lead")).fetchone()
        lead_count = result.count if result else 0
        print(f"סך הכל לידים: {lead_count}")
        
        session.close()
        
        print("✅ תיקון מסד הנתונים הושלם בהצלחה!")
        print(f"⏰ זמן סיום: {datetime.now()}")
        
    except Exception as e:
        print(f"❌ שגיאה בתיקון מסד הנתונים: {e}")
        if 'session' in locals():
            session.rollback()
            session.close()
        sys.exit(1)

def restart_application():
    """הפעלה מחדש של היישום"""
    print("🔄 מפעיל מחדש את היישום...")
    
    # יבוא המודלים להפעלה מחדש
    try:
        from app import db
        print("✅ מודלים נטענו בהצלחה")
        
        # יצירת טבלאות חדשות במידת הצורך
        with db.app.app_context():
            db.create_all()
            print("✅ טבלאות נוצרו/עודכנו בהצלחה")
            
    except Exception as e:
        print(f"⚠️ שגיאה בהפעלה מחדש: {e}")

if __name__ == "__main__":
    fix_database_session()
    restart_application()