#!/usr/bin/env python3
"""
בדיקת מערכת הצעות המחיר

סקריפט לבדיקה ידנית של מערכת הצעות המחיר
"""
import sys
sys.path.append('.')

from app import app, db
from models import Message, PriceQuote, PhoneNumber
from services.price_quote_service import PriceQuoteService
from services.sms_auto_response import get_auto_response
import logging

# הגדרת לוגים
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_quote_detection():
    """בדיקת זיהוי בקשות הצעת מחיר"""
    
    test_messages = [
        "מה המחיר לבניית אתר חדש?",
        "אשמח להצעת מחיר לאפליקציה",
        "כמה עולה פיתוח אתר וורדפרס?",
        "אני צריך הצעת מחיר עבור בניית אתר חדש",
        "מה המחיר לאפליקציה חדשה?",
        "שלום, אני רוצה להזמין פיצה"  # לא צריך הצעת מחיר
    ]
    
    quote_service = PriceQuoteService()
    
    for msg_content in test_messages:
        # יצירת הודעה זמנית
        temp_message = Message()
        temp_message.content = msg_content
        temp_message.business_category = 'web_development'
        temp_message.intent = 'request'
        
        should_quote = quote_service.should_create_quote(temp_message)
        print(f"הודעה: '{msg_content}' -> צריך הצעת מחיר: {should_quote}")

def test_full_quote_creation():
    """בדיקת יצירת הצעת מחיר מלאה"""
    
    with app.app_context():
        try:
            # חיפוש הודעה אמיתית
            message = Message.query.filter(Message.content.like('%מחיר%')).first()
            
            if not message:
                print("לא נמצאה הודעה עם בקשת מחיר")
                return
            
            print(f"נמצאה הודעה: {message.id} - {message.content}")
            
            # יצירת הצעת מחיר
            quote_service = PriceQuoteService()
            quote_id = quote_service.create_quote(message)
            
            if quote_id:
                print(f"הצעת מחיר נוצרה בהצלחה: {quote_id}")
                
                # בדיקת הצעת המחיר
                quote = quote_service.get_quote_by_id(quote_id)
                if quote:
                    print(f"פרטי הצעת המחיר:")
                    print(f"  מזהה: {quote.quote_id}")
                    print(f"  סטטוס: {quote.status}")
                    print(f"  סכום: {quote.total_amount} {quote.currency}")
                    print(f"  תוקף: {quote.valid_until}")
                    
                    # בדיקת שליחת הודעה
                    sent = quote_service.send_quote_notification(quote_id)
                    print(f"הודעה נשלחה: {sent}")
                else:
                    print("שגיאה באיתור הצעת המחיר")
            else:
                print("שגיאה ביצירת הצעת מחיר")
                
        except Exception as e:
            print(f"שגיאה: {str(e)}")
            import traceback
            traceback.print_exc()

def test_auto_response():
    """בדיקת תגובה אוטומטית"""
    
    test_msg = "מה המחיר לבניית אתר חדש?"
    analysis = {
        'business_category': 'web_development',
        'intent': 'request'
    }
    
    with app.app_context():
        response = get_auto_response(test_msg, analysis)
        print(f"תגובה אוטומטית: {response}")

if __name__ == "__main__":
    print("=== בדיקת מערכת הצעות המחיר ===")
    
    print("\n1. בדיקת זיהוי בקשות הצעת מחיר:")
    test_quote_detection()
    
    print("\n2. בדיקת תגובה אוטומטית:")
    test_auto_response()
    
    print("\n3. בדיקת יצירת הצעת מחיר מלאה:")
    test_full_quote_creation()
    
    print("\n=== סיום בדיקות ===")