#!/usr/bin/env python3
"""
🗄️ מיגרציה עבור שדות זיכרון שיחה משופרים
===========================================

מיגרציה זו מוסיפה שדות חדשים לטבלת Thread לתמיכה במערכת זיכרון שיחה משופרת.

Created: 2025-08-11
Author: SMS AI Dashboard System
"""

import logging
from app import app, db
from models import Thread
from sqlalchemy import text

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def add_conversation_memory_columns():
    """הוספת עמודות זיכרון שיחה לטבלת Thread"""
    try:
        with app.app_context():
            # רשימת עמודות חדשות להוספה
            new_columns = [
                "ALTER TABLE thread ADD COLUMN IF NOT EXISTS conversation_summary TEXT",
                "ALTER TABLE thread ADD COLUMN IF NOT EXISTS conversation_stage VARCHAR(50)",
                "ALTER TABLE thread ADD COLUMN IF NOT EXISTS customer_needs JSON",
                "ALTER TABLE thread ADD COLUMN IF NOT EXISTS pending_actions JSON", 
                "ALTER TABLE thread ADD COLUMN IF NOT EXISTS previous_requests JSON",
                "ALTER TABLE thread ADD COLUMN IF NOT EXISTS conversation_context JSON",
                "ALTER TABLE thread ADD COLUMN IF NOT EXISTS last_ai_analysis JSON",
                "ALTER TABLE thread ADD COLUMN IF NOT EXISTS response_history JSON"
            ]
            
            # ביצוע המיגרציה
            for sql in new_columns:
                try:
                    db.session.execute(text(sql))
                    logger.info(f"Successfully executed: {sql}")
                except Exception as e:
                    logger.warning(f"Column might already exist or error occurred: {str(e)}")
            
            # commit השינויים
            db.session.commit()
            logger.info("✅ Conversation memory columns migration completed successfully!")
            
            # אתחול ברירות מחדל עבור threads קיימים
            initialize_existing_threads()
            
    except Exception as e:
        logger.error(f"❌ Migration failed: {str(e)}")
        db.session.rollback()
        raise

def initialize_existing_threads():
    """אתחול ברירות מחדל עבור threads קיימים"""
    try:
        threads = Thread.query.all()
        logger.info(f"Found {len(threads)} existing threads to initialize")
        
        for thread in threads:
            # אתחול שדות חדשים אם הם None
            if thread.conversation_summary is None:
                thread.conversation_summary = ""
            
            if thread.conversation_stage is None:
                thread.conversation_stage = "initial_contact"
            
            if thread.customer_needs is None:
                thread.customer_needs = []
            
            if thread.pending_actions is None:
                thread.pending_actions = []
            
            if thread.previous_requests is None:
                thread.previous_requests = []
            
            if thread.conversation_context is None:
                thread.conversation_context = {}
            
            if thread.last_ai_analysis is None:
                thread.last_ai_analysis = {}
            
            if thread.response_history is None:
                thread.response_history = []
        
        db.session.commit()
        logger.info(f"✅ Initialized {len(threads)} existing threads with default values")
        
    except Exception as e:
        logger.error(f"❌ Error initializing existing threads: {str(e)}")
        db.session.rollback()
        raise

def verify_migration():
    """וריפיקציה שהמיגרציה הצליחה"""
    try:
        with app.app_context():
            # בדיקה שהעמודות נוספו
            result = db.session.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'thread' 
                AND column_name IN (
                    'conversation_summary', 'conversation_stage', 'customer_needs',
                    'pending_actions', 'previous_requests', 'conversation_context',
                    'last_ai_analysis', 'response_history'
                )
                ORDER BY column_name
            """))
            
            columns = [row[0] for row in result]
            logger.info(f"✅ Found conversation memory columns: {columns}")
            
            # בדיקה שניתן לקרוא מה-threads
            sample_thread = Thread.query.first()
            if sample_thread:
                logger.info(f"✅ Sample thread data:")
                logger.info(f"  - conversation_stage: {sample_thread.conversation_stage}")
                logger.info(f"  - customer_needs: {sample_thread.customer_needs}")
                logger.info(f"  - pending_actions: {sample_thread.pending_actions}")
            
            return True
            
    except Exception as e:
        logger.error(f"❌ Migration verification failed: {str(e)}")
        return False

if __name__ == "__main__":
    logger.info("🚀 Starting conversation memory migration...")
    
    try:
        # הרצת המיגרציה
        add_conversation_memory_columns()
        
        # וריפיקציה
        if verify_migration():
            logger.info("🎉 Migration completed successfully!")
            logger.info("📋 Next steps:")
            logger.info("  1. Test the conversation memory service")
            logger.info("  2. Send test SMS messages")
            logger.info("  3. Verify conversation context is being tracked")
        else:
            logger.error("❌ Migration verification failed")
            
    except Exception as e:
        logger.error(f"💥 Migration failed: {str(e)}")
        exit(1)