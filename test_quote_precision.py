#!/usr/bin/env python3
"""
בדיקת דיוק מערכת הצעות מחיר
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.price_quote_service import PriceQuoteService
from models import Message
from trigger_mapping_system import get_enhanced_analysis

def test_quote_precision():
    """
    בדיקת דיוק מערכת הצעות מחיר
    """
    print("=== בדיקת דיוק מערכת הצעות מחיר ===\n")
    
    quote_service = PriceQuoteService()
    
    # תרחישי בדיקה
    test_cases = [
        {
            "message": "אני מחפש נכס להשכרה בנהריה 3 חדרים ליד הים",
            "expected_quote": False,
            "description": "בקשת מידע על השכרת דירה - לא דורש הצעת מחיר"
        },
        {
            "message": "רוצה לקנות דירה בתל אביב",
            "expected_quote": False,
            "description": "בקשת מידע על קניית דירה - לא דורש הצעת מחיר"
        },
        {
            "message": "כמה עולה הערכת שווי דירה?",
            "expected_quote": True,
            "description": "בקשת מחיר מפורשת לשירות - דורש הצעת מחיר"
        },
        {
            "message": "אני רוצה הצעת מחיר להדרכה פרטית",
            "expected_quote": True,
            "description": "בקשת הצעת מחיר מפורשת - דורש הצעת מחיר"
        },
        {
            "message": "כמה יעלה לי בניית אתר?",
            "expected_quote": True,
            "description": "בקשת מחיר מפורשת - דורש הצעת מחיר"
        },
        {
            "message": "אני מעוניין בקורס תכנות",
            "expected_quote": False,
            "description": "עניין בשירות ללא בקשת מחיר - לא דורש הצעת מחיר"
        },
        {
            "message": "יש לכם דירות פנויות?",
            "expected_quote": False,
            "description": "בקשת מידע כללי - לא דורש הצעת מחיר"
        },
        {
            "message": "מה המחיר של שיעור פרטי?",
            "expected_quote": True,
            "description": "בקשת מחיר מפורשת - דורש הצעת מחיר"
        }
    ]
    
    results = []
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"--- בדיקה {i}: {test_case['description']} ---")
        print(f"הודעה: '{test_case['message']}'")
        
        # יצירת הודעה זמנית
        temp_message = Message()
        temp_message.content = test_case['message']
        
        # ניתוח הודעה
        analysis = get_enhanced_analysis(test_case['message'])
        temp_message.business_category = analysis.get('business_category')
        temp_message.intent = analysis.get('intent')
        
        # בדיקה אם צריך ליצור הצעת מחיר
        should_create = quote_service.should_create_quote(temp_message)
        
        print(f"קטגוריה: {temp_message.business_category}")
        print(f"כוונה: {temp_message.intent}")
        print(f"צריך הצעת מחיר: {should_create}")
        print(f"צפוי: {test_case['expected_quote']}")
        
        # בדיקת תוצאה
        is_correct = should_create == test_case['expected_quote']
        status = "✅ נכון" if is_correct else "❌ שגוי"
        print(f"סטטוס: {status}")
        
        results.append({
            "test": test_case['description'],
            "message": test_case['message'],
            "expected": test_case['expected_quote'],
            "actual": should_create,
            "correct": is_correct
        })
        
        print()
    
    # סיכום תוצאות
    print("=== סיכום תוצאות ===")
    total_tests = len(results)
    passed_tests = sum(1 for r in results if r['correct'])
    
    print(f"סך הכל בדיקות: {total_tests}")
    print(f"בדיקות שעברו: {passed_tests}")
    print(f"אחוז הצלחה: {(passed_tests/total_tests)*100:.1f}%")
    
    # פירוט כישלונות
    failures = [r for r in results if not r['correct']]
    if failures:
        print("\n❌ בדיקות שכשלו:")
        for f in failures:
            print(f"  - {f['test']}: צפוי {f['expected']}, קיבל {f['actual']}")
    else:
        print("\n🎉 כל הבדיקות עברו בהצלחה!")
    
    print("\n" + "="*50)
    
    return results

if __name__ == "__main__":
    print("🎯 בדיקת דיוק מערכת הצעות מחיר 🎯\n")
    
    test_results = test_quote_precision()
    
    print("הבדיקה הושלמה! 🎉")