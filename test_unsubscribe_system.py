#!/usr/bin/env python3
"""
בדיקת מערכת הסרה מהרשימה
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from trigger_mapping_system import get_enhanced_analysis

def test_unsubscribe_detection():
    """
    בדיקת זיהוי בקשות הסרה מהרשימה
    """
    print("=== בדיקת זיהוי בקשות הסרה מהרשימה ===\n")
    
    # תרחישי בדיקה
    test_cases = [
        {
            "message": "STOP",
            "expected_category": "unsubscribe",
            "description": "הודעת STOP באנגלית"
        },
        {
            "message": "הסר אותי מהרשימה",
            "expected_category": "unsubscribe", 
            "description": "בקשה מנומסת בעברית"
        },
        {
            "message": "די כבר להציק לי עם ההודעות",
            "expected_category": "unsubscribe",
            "description": "בקשה כועסת"
        },
        {
            "message": "אל תשלח לי יותר הודעות",
            "expected_category": "unsubscribe",
            "description": "בקשה ישירה"
        },
        {
            "message": "יותר מדי הודעות",
            "expected_category": "unsubscribe",
            "description": "תלונה על תדירות"
        },
        {
            "message": "רוצה לקנות דירה",
            "expected_category": "real_estate",
            "description": "הודעה רגילה - לא הסרה"
        }
    ]
    
    results = []
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"--- בדיקה {i}: {test_case['description']} ---")
        print(f"הודעה: '{test_case['message']}'")
        
        # ביצוע ניתוח
        analysis = get_enhanced_analysis(test_case['message'])
        
        # הדפסת תוצאות
        print(f"קטגוריה: {analysis['business_category']}")
        print(f"רמת כוונה: {analysis['intent_level']}")
        print(f"ביטחון: {analysis['confidence_score']:.1f}")
        
        # בדיקת תוצאה
        is_correct = analysis['business_category'] == test_case['expected_category']
        status = "✅ הצלחה" if is_correct else "❌ כישלון"
        print(f"סטטוס: {status}")
        
        results.append({
            "test": test_case['description'],
            "message": test_case['message'],
            "expected": test_case['expected_category'],
            "actual": analysis['business_category'],
            "correct": is_correct,
            "confidence": analysis['confidence_score']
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
            print(f"  - {f['test']}: צופה {f['expected']}, קיבל {f['actual']}")
    
    print("\n" + "="*50)
    
    return results

def demonstrate_unsubscribe_responses():
    """
    הדגמת תגובות למספר סוגי בקשות הסרה
    """
    print("=== דוגמאות תגובות להסרה מהרשימה ===\n")
    
    from trigger_mapping_system import get_suggested_response
    
    unsubscribe_messages = [
        "STOP",
        "הסר אותי מהרשימה", 
        "די כבר להציק לי",
        "יותר מדי הודעות"
    ]
    
    for msg in unsubscribe_messages:
        print(f"--- הודעה: '{msg}' ---")
        
        # ניתוח הודעה
        analysis = get_enhanced_analysis(msg)
        
        if analysis['business_category'] == 'unsubscribe':
            # קבלת תגובה מוצעת
            suggested_response = get_suggested_response(analysis['trigger_analysis'])
            if suggested_response:
                print("תגובה מוצעת:")
                print(suggested_response.strip())
            else:
                print("לא נמצאה תגובה מוצעת")
        else:
            print("לא זוהה כבקשת הסרה")
        
        print("\n" + "-"*40 + "\n")

if __name__ == "__main__":
    print("🛑 בדיקת מערכת הסרה מהרשימה 🛑\n")
    
    # בדיקת זיהוי
    test_results = test_unsubscribe_detection()
    
    # הדגמת תגובות
    demonstrate_unsubscribe_responses()
    
    print("הבדיקה הושלמה! 🎉")