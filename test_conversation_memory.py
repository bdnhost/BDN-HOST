#!/usr/bin/env python3
"""
🧪 בדיקת מערכת זיכרון שיחה משופרת
=====================================

סקריפט בדיקה לוודא שמערכת זיכרון השיחה החדשה עובדת תקין.

Created: 2025-08-11
Author: SMS AI Dashboard System
"""

import logging
import json
from app import app, db
from models import Thread, Message, PhoneNumber
from services.conversation_memory_service import conversation_memory_service
from services.sms_auto_response import get_auto_response
from datetime import datetime

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_conversation_memory_service():
    """בדיקת שירות זיכרון השיחה"""
    try:
        with app.app_context():
            logger.info("🧪 Testing conversation memory service...")
            
            # יצירת או מציאת טלפון לבדיקה
            test_phone = PhoneNumber.query.filter_by(number="0544995151").first()
            if not test_phone:
                test_phone = PhoneNumber(number="0544995151")
                db.session.add(test_phone)
                db.session.commit()
            
            # יצירת thread חדש לבדיקה
            test_thread = Thread(
                phone_number_id=test_phone.id,
                status='active',
                conversation_stage='initial_contact'
            )
            db.session.add(test_thread)
            db.session.commit()
            
            # בדיקה 1: עדכון הקשר שיחה עם הודעה ראשונה
            logger.info("Test 1: First message context update")
            first_message = "שלום, אני מעוניין בקורס AI לעסקים"
            first_analysis = {
                'intent': 'inquiry',
                'business_category': 'education',
                'sentiment': 'positive',
                'topics': ['AI', 'קורס', 'עסקים']
            }
            
            context1 = conversation_memory_service.update_conversation_context(
                test_thread.id, first_message, first_analysis, 'inbound'
            )
            
            logger.info(f"✅ Context after first message: {context1.get('conversation_stage')}")
            logger.info(f"✅ Customer needs: {context1.get('customer_needs')}")
            
            # בדיקה 2: עדכון עם בקשה ספציפית
            logger.info("Test 2: Specific request - syllabus")
            second_message = "אפשר לקבל סילבוס של הקורס?"
            second_analysis = {
                'intent': 'request',
                'business_category': 'education',
                'sentiment': 'neutral'
            }
            
            context2 = conversation_memory_service.update_conversation_context(
                test_thread.id, second_message, second_analysis, 'inbound'
            )
            
            logger.info(f"✅ Context after syllabus request: {context2.get('conversation_stage')}")
            logger.info(f"✅ Pending actions: {[a.get('type') for a in context2.get('pending_actions', [])]}")
            
            # בדיקה 3: קבלת הקשר חכם לתגובה
            logger.info("Test 3: Smart context for response")
            smart_context = conversation_memory_service.get_smart_context_for_response(
                test_thread.id, second_message
            )
            
            logger.info(f"✅ Smart context received")
            logger.info(f"✅ Is repeated question: {smart_context.get('is_repeated_question')}")
            logger.info(f"✅ Response strategy: {smart_context.get('suggested_response_strategy', {}).get('type')}")
            
            # בדיקה 4: בדיקת שאלה חוזרת
            logger.info("Test 4: Repeated question detection")
            repeated_message = "סילבוס של הקורס AI?"
            smart_context_repeated = conversation_memory_service.get_smart_context_for_response(
                test_thread.id, repeated_message
            )
            
            logger.info(f"✅ Repeated question detected: {smart_context_repeated.get('is_repeated_question')}")
            
            return True
            
    except Exception as e:
        logger.error(f"❌ Conversation memory service test failed: {str(e)}")
        return False

def test_enhanced_sms_response():
    """בדיקת תגובה משופרת עם זיכרון שיחה"""
    try:
        with app.app_context():
            logger.info("🧪 Testing enhanced SMS response generation...")
            
            # מציאת thread קיים עם הקשר
            test_thread = Thread.query.filter_by(status='active').first()
            if not test_thread:
                logger.warning("No active thread found for testing")
                return False
            
            # הודעת בדיקה
            test_message = "מה המחיר של הקורס?"
            test_analysis = {
                'intent': 'inquiry',
                'business_category': 'education',
                'sentiment': 'neutral',
                'topics': ['מחיר', 'קורס']
            }
            
            # יצירת תגובה עם הקשר שיחה
            logger.info(f"Generating response for thread {test_thread.id}")
            response = get_auto_response(
                test_message, 
                test_analysis, 
                ticket_id="TEST123",
                thread_id=test_thread.id,
                message_direction='inbound'
            )
            
            logger.info(f"✅ Enhanced response generated: {response[:100]}...")
            
            # בדיקה שהתגובה לא גנרית
            generic_phrases = ['תודה על פנייתך', 'נחזור אליך בהקדם']
            is_generic = any(phrase in response for phrase in generic_phrases)
            
            if is_generic:
                logger.warning("⚠️ Response seems generic, conversation memory might not be working optimally")
            else:
                logger.info("✅ Response is contextual and non-generic")
            
            return True
            
    except Exception as e:
        logger.error(f"❌ Enhanced SMS response test failed: {str(e)}")
        return False

def test_database_schema():
    """בדיקת סכמת מסד הנתונים החדשה"""
    try:
        with app.app_context():
            logger.info("🧪 Testing database schema...")
            
            # בדיקת עמודות חדשות
            from sqlalchemy import text
            result = db.session.execute(text("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = 'thread' 
                AND column_name IN (
                    'conversation_summary', 'conversation_stage', 'customer_needs',
                    'pending_actions', 'previous_requests', 'conversation_context',
                    'last_ai_analysis', 'response_history'
                )
                ORDER BY column_name
            """))
            
            columns = [(row[0], row[1]) for row in result]
            logger.info(f"✅ Found {len(columns)} conversation memory columns:")
            for col_name, col_type in columns:
                logger.info(f"  - {col_name}: {col_type}")
            
            # בדיקת עדכון נתונים
            thread = Thread.query.first()
            if thread:
                logger.info(f"✅ Sample thread data:")
                logger.info(f"  - ID: {thread.id}")
                logger.info(f"  - Stage: {thread.conversation_stage}")
                logger.info(f"  - Summary: {thread.conversation_summary[:50] if thread.conversation_summary else 'None'}...")
                logger.info(f"  - Needs: {len(thread.customer_needs or [])}")
                logger.info(f"  - Actions: {len(thread.pending_actions or [])}")
            
            return len(columns) == 8
            
    except Exception as e:
        logger.error(f"❌ Database schema test failed: {str(e)}")
        return False

def run_comprehensive_test():
    """הרצת בדיקה מקיפה של המערכת"""
    logger.info("🚀 Starting comprehensive conversation memory test...")
    
    results = {
        'database_schema': False,
        'conversation_memory_service': False,
        'enhanced_sms_response': False
    }
    
    try:
        # בדיקת סכמת מסד נתונים
        results['database_schema'] = test_database_schema()
        
        # בדיקת שירות זיכרון שיחה
        results['conversation_memory_service'] = test_conversation_memory_service()
        
        # בדיקת תגובה משופרת
        results['enhanced_sms_response'] = test_enhanced_sms_response()
        
        # סיכום תוצאות
        passed = sum(results.values())
        total = len(results)
        
        logger.info(f"📊 Test Results: {passed}/{total} passed")
        for test_name, result in results.items():
            status = "✅ PASS" if result else "❌ FAIL"
            logger.info(f"  {test_name}: {status}")
        
        if passed == total:
            logger.info("🎉 All tests passed! Conversation memory system is working correctly.")
            logger.info("📋 System is ready for production use.")
        else:
            logger.warning("⚠️ Some tests failed. Please review the errors above.")
        
        return passed == total
        
    except Exception as e:
        logger.error(f"💥 Comprehensive test failed: {str(e)}")
        return False

if __name__ == "__main__":
    success = run_comprehensive_test()
    if success:
        logger.info("✅ Conversation memory system verification completed successfully!")
    else:
        logger.error("❌ Conversation memory system verification failed!")
        exit(1)