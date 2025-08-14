#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script חד פעמי לעדכון טפסים בכל דפי הנחיתה הקיימים
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app, db
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    """עדכון טפסים בכל דפי הנחיתה הקיימים"""
    
    with app.app_context():
        try:
            from services.form_update_service import FormUpdateService
            
            logger.info("🚀 מתחיל עדכון טפסים בכל דפי הנחיתה הקיימים...")
            
            # עדכון כל הדפים
            result = FormUpdateService.update_all_landing_pages_forms()
            
            # הדפסת תוצאות
            print("\n" + "="*60)
            print("📊 דוח עדכון טפסים")
            print("="*60)
            print(f"📄 סך דפי נחיתה שנבדקו: {result['total_pages']}")
            print(f"✅ עדכונים מוצלחים: {result['successful_updates']}")
            print(f"❌ עדכונים שנכשלו: {result['failed_updates']}")
            print(f"📝 סך טפסים שנמצאו: {result['total_forms_found']}")
            print(f"🔗 סך טפסים שחוברו למערכת: {result['total_forms_integrated']}")
            print("="*60)
            
            # פירוט לכל דף
            if result.get('details'):
                print("\n📋 פירוט לכל דף נחיתה:")
                print("-" * 60)
                
                for detail in result['details']:
                    status_icon = "✅" if detail['result']['success'] else "❌"
                    print(f"{status_icon} דף #{detail['page_id']}: {detail['title']}")
                    
                    if detail['result']['success']:
                        forms_found = detail['result'].get('forms_found', 0)
                        forms_integrated = detail['result'].get('forms_integrated', 0)
                        if forms_found > 0:
                            print(f"   📝 {forms_found} טפסים נמצאו, {forms_integrated} חוברו למערכת")
                        else:
                            print("   🔍 לא נמצאו טפסים")
                    else:
                        print(f"   ❌ שגיאה: {detail['result']['error']}")
                    print()
            
            if result['total_forms_integrated'] > 0:
                print("🎉 המערכת מוכנה! כל הטפסים בדפי הנחיתה מחוברים למערכת הלידים.")
                print("💡 מעתה כל טופס שמשלחים ייצור ליד חדש במערכת.")
            else:
                print("ℹ️  לא נמצאו טפסים בדפי הנחיתה הקיימים.")
            
            logger.info("✅ הושלם עדכון טפסים בהצלחה")
            
        except Exception as e:
            logger.error(f"❌ שגיאה בעדכון טפסים: {str(e)}")
            print(f"\n❌ שגיאה: {str(e)}")
            return 1
    
    return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)