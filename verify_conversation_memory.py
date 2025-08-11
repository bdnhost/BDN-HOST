#!/usr/bin/env python3
"""
✅ וריפיקציה פשוטה של מערכת זיכרון שיחה
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db
from models import Thread
from services.conversation_memory_service import conversation_memory_service

def quick_verify():
    """בדיקה מהירה של המערכת"""
    try:
        with app.app_context():
            # בדיקה 1: ספירת threads
            thread_count = Thread.query.count()
            print(f"✅ Found {thread_count} threads in database")
            
            # בדיקה 2: בדיקת שדות חדשים
            sample_thread = Thread.query.first()
            if sample_thread:
                print(f"✅ Sample thread has conversation_stage: {sample_thread.conversation_stage}")
                print(f"✅ Sample thread has customer_needs: {len(sample_thread.customer_needs or [])}")
                print(f"✅ Sample thread has pending_actions: {len(sample_thread.pending_actions or [])}")
            
            # בדיקה 3: שירות זיכרון שיחה
            print(f"✅ Conversation memory service initialized: {conversation_memory_service is not None}")
            
            print("🎉 Basic verification completed successfully!")
            return True
            
    except Exception as e:
        print(f"❌ Verification failed: {str(e)}")
        return False

if __name__ == "__main__":
    success = quick_verify()
    exit(0 if success else 1)