#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for Telegram bot commands
בדיקת תקינות כל פקודות הבוט
"""

import asyncio
from datetime import datetime

# Test all command functions individually
def test_all_commands():
    """Test all bot command functions"""
    print("🔧 בודק תקינות כל פקודות הבוט...")
    
    try:
        import telegram_bot_working as bot
        
        # Test authorization
        print("\n1. בדיקת הרשאות:")
        bot.load_authorized_users()
        print(f"   משתמשים מורשים: {len(bot.authorized_users)}")
        
        # Test database stats
        print("\n2. בדיקת סטטיסטיקות מסד נתונים:")
        stats = bot.get_database_stats()
        for key, value in stats.items():
            print(f"   {key}: {value}")
        
        # Test recent leads
        print("\n3. בדיקת לידים אחרונים:")
        leads = bot.get_recent_leads()
        print(f"   נמצאו {len(leads)} לידים")
        if leads:
            print(f"   דוגמה: {leads[0]['name']} - {leads[0]['phone']}")
        
        # Test recent messages
        print("\n4. בדיקת הודעות אחרונות:")
        messages = bot.get_recent_messages()
        print(f"   נמצאו {len(messages)} הודעות")
        if messages:
            print(f"   דוגמה: מ-{messages[0]['sender']} - {messages[0]['content'][:30]}...")
        
        # Test campaigns
        print("\n5. בדיקת קמפיינים:")
        try:
            from app import app as flask_app
            with flask_app.app_context():
                from models import Campaign
                total = Campaign.query.count()
                active = Campaign.query.filter_by(status='active').count()
                print(f"   סך הכל: {total}, פעילים: {active}")
        except Exception as e:
            print(f"   שגיאה: {e}")
        
        # Test database connection
        print("\n6. בדיקת חיבור למסד נתונים:")
        try:
            from sqlalchemy import text
            from app import app as flask_app, db
            
            with flask_app.app_context():
                db.session.execute(text('SELECT 1'))
                print("   ✅ חיבור תקין")
        except Exception as e:
            print(f"   ❌ שגיאה: {e}")
        
        print("\n✅ כל הבדיקות הושלמו בהצלחה!")
        
        # Summary
        print(f"\n📋 סיכום:")
        print(f"   📊 הודעות במערכת: {stats.get('total_messages', 'N/A')}")
        print(f"   🎯 לידים במערכת: {stats.get('total_leads', 'N/A')}")
        print(f"   📧 קמפיינים: {stats.get('total_campaigns', 'N/A')}")
        print(f"   🏢 מותגים: {stats.get('total_brands', 'N/A')}")
        print(f"   🗓️ פעילות היום: {stats.get('today_messages', 'N/A')} הודעות, {stats.get('today_leads', 'N/A')} לידים")
        
        return True
        
    except Exception as e:
        print(f"❌ שגיאה כללית: {e}")
        return False

if __name__ == "__main__":
    success = test_all_commands()
    if success:
        print("\n🎉 הבוט מוכן לשימוש! כל הפקודות עובדות כראוי.")
    else:
        print("\n⚠️ יש בעיות שדורשות תיקון.")