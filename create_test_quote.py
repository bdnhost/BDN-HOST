#!/usr/bin/env python3
"""
יצירת הצעת מחיר ידנית לבדיקה
"""
import sys
sys.path.append('.')

from app import app, db
from models import Message, PriceQuote, PhoneNumber
from services.price_quote_service import PriceQuoteService
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_test_quote():
    """יצירת הצעת מחיר לבדיקה"""
    with app.app_context():
        try:
            # חיפוש הודעה עם בקשת מחיר
            message = Message.query.filter(
                Message.content.like('%מחיר%') |
                Message.content.like('%הצעת%')
            ).order_by(Message.id.desc()).first()
            
            if not message:
                print("לא נמצאה הודעה עם בקשת מחיר")
                return
            
            print(f"נמצאה הודעה: {message.id} - {message.content}")
            
            # יצירת הצעת מחיר
            quote_service = PriceQuoteService()
            quote_id = quote_service.create_quote(message)
            
            if quote_id:
                print(f"הצעת מחיר נוצרה בהצלחה: {quote_id}")
                
                # בדיקת שמירה בדאטה-בייס
                quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
                if quote:
                    print(f"הצעת מחיר נשמרה בדאטה-בייס:")
                    print(f"  מזהה: {quote.quote_id}")
                    print(f"  סטטוס: {quote.status}")  
                    print(f"  סכום: {quote.total_amount} {quote.currency}")
                    print(f"  תוקף: {quote.valid_until}")
                    
                    # ניסיון שליחת הודעה
                    print("\nמנסה לשלוח הודעה...")
                    sent = quote_service.send_quote_notification(quote_id)
                    print(f"הודעה נשלחה: {sent}")
                    
                    # יצירת לינק
                    link = quote_service.generate_quote_link(quote_id)
                    print(f"לינק להצעה: {link}")
                    
                else:
                    print("שגיאה: הצעת מחיר לא נשמרה בדאטה-בייס")
            else:
                print("שגיאה ביצירת הצעת מחיר")
                
        except Exception as e:
            print(f"שגיאה: {str(e)}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    create_test_quote()