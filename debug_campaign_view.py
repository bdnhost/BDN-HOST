#!/usr/bin/env python3
"""
Debug Campaign View Issue
בדיקת בעיית תצוגת קמפיין
"""

import sys
import os
sys.path.append('.')

from app import app, db
from models import Campaign, CampaignRecipient, CampaignMessage, SentCampaignMessage
import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def debug_campaign_32():
    """בדיקת הקמפיין מספר 32"""
    with app.app_context():
        try:
            print("="*70)
            print("🔍 בדיקת קמפיין 32")
            print("="*70)
            
            # קמפיין
            campaign = Campaign.query.get(32)
            if not campaign:
                print("❌ קמפיין 32 לא נמצא!")
                return
            
            print(f"✅ קמפיין נמצא: {campaign.name}")
            print(f"📊 סטטוס: {campaign.status}")
            print(f"📝 תיאור: {campaign.description}")
            print(f"🎯 סוג: {campaign.campaign_type}")
            
            # נמענים
            recipients = CampaignRecipient.query.filter_by(campaign_id=32).all()
            print(f"👥 נמענים: {len(recipients)}")
            
            if recipients:
                print("\n📋 דוגמאות נמענים:")
                for i, recipient in enumerate(recipients[:5]):
                    print(f"  {i+1}. ID: {recipient.id}, Phone: {recipient.phone_number_id}")
                    if recipient.lead_id:
                        print(f"     - ליד: {recipient.lead_id}")
                    if recipient.customer_id:
                        print(f"     - לקוח: {recipient.customer_id}")
                    print(f"     - סטטוס: {recipient.status}")
            
            # הודעות קמפיין
            campaign_messages = CampaignMessage.query.filter_by(campaign_id=32).all()
            print(f"📬 הודעות קמפיין: {len(campaign_messages)}")
            
            # הודעות שנשלחו
            sent_messages = SentCampaignMessage.query.filter_by(campaign_id=32).all()
            print(f"📤 הודעות שנשלחו: {len(sent_messages)}")
            
            # תבנית
            if campaign.template:
                print(f"📄 תבנית: {campaign.template.name}")
            else:
                print("⚠️ אין תבנית מקושרת")
            
            print("\n" + "="*70)
            print("✅ בדיקת הקמפיין הושלמה בהצלחה")
            print("="*70)
            
        except Exception as e:
            print(f"❌ שגיאה בבדיקת הקמפיין: {e}")
            logger.error(f"Error in debug_campaign_32: {str(e)}", exc_info=True)

def test_campaign_view_route():
    """בדיקת נתיב תצוגת הקמפיין"""
    with app.app_context():
        try:
            print("\n" + "="*70)
            print("🌐 בדיקת נתיב תצוגת קמפיין")
            print("="*70)
            
            # בדיקת view_campaign route
            from routes import view_campaign
            
            # סימולציה של קריאה לנתיב
            print("📡 מנסה לגשת לנתיב view_campaign...")
            
            # בדיקה ישירה של הפונקציה
            with app.test_request_context():
                try:
                    result = view_campaign(32)
                    print("✅ הפונקציה פועלת בהצלחה")
                    print(f"📊 תוצאה: {type(result)}")
                except Exception as route_error:
                    print(f"❌ שגיאה בנתיב: {route_error}")
                    logger.error(f"Route error: {str(route_error)}", exc_info=True)
            
        except Exception as e:
            print(f"❌ שגיאה בבדיקת הנתיב: {e}")
            logger.error(f"Error in test_campaign_view_route: {str(e)}", exc_info=True)

def test_template_access():
    """בדיקת גישה לתבנית"""
    with app.app_context():
        try:
            print("\n" + "="*70)
            print("📄 בדיקת תבניות")
            print("="*70)
            
            from flask import render_template
            
            campaign = Campaign.query.get(32)
            if not campaign:
                print("❌ קמפיין לא נמצא")
                return
            
            print("🔧 מנסה לרנדר את התבנית...")
            
            # בדיקה פשוטה של רינדור התבנית
            recipients = CampaignRecipient.query.filter_by(campaign_id=32).limit(10).all()
            sent_messages = []
            stats = {
                'total_recipients': len(recipients),
                'messages_sent': 0,
                'total_responses': 0,
                'response_rate': 0,
                'completion_rate': 0
            }
            
            with app.test_request_context():
                try:
                    rendered = render_template('campaign_detail.html',
                                             campaign=campaign,
                                             campaign_messages=[],
                                             recipients=recipients,
                                             sent_messages=sent_messages,
                                             stats=stats,
                                             today=None)
                    print("✅ התבנית רונדרה בהצלחה!")
                    print(f"📊 אורך HTML: {len(rendered)} תווים")
                    
                    # בדיקה אם יש שגיאות בHTML
                    if "500" in rendered or "Error" in rendered:
                        print("⚠️ נמצאו שגיאות בHTML")
                    else:
                        print("✅ HTML נראה תקין")
                        
                except Exception as template_error:
                    print(f"❌ שגיאה ברינדור התבנית: {template_error}")
                    logger.error(f"Template error: {str(template_error)}", exc_info=True)
            
        except Exception as e:
            print(f"❌ שגיאה בבדיקת התבנית: {e}")
            logger.error(f"Error in test_template_access: {str(e)}", exc_info=True)

def main():
    """פונקציה ראשית"""
    print("🚀 התחלת אבחון בעיית תצוגת קמפיין")
    debug_campaign_32()
    test_campaign_view_route()
    test_template_access()
    print("\n🏁 אבחון הושלם")

if __name__ == "__main__":
    main()