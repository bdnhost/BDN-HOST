#!/usr/bin/env python3
"""
תיקון מקיף לבעיות constraints בטבלת response

הסקריפט מתקן:
1. רשומות response עם message_id NULL
2. constraint violations בטבלת response
3. session rollback issues
4. יחסי foreign key בעייתיים
"""

import os
import sys
import logging
from datetime import datetime
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# הגדרת logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/response_fix.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def get_database_url():
    """קבלת URL של מסד הנתונים"""
    return os.environ.get('DATABASE_URL', 'sqlite:///sms_dashboard.db')

def fix_response_constraints():
    """תיקון constraint violations בטבלת response"""
    try:
        # יצירת חיבור למסד הנתונים
        engine = create_engine(get_database_url())
        Session = sessionmaker(bind=engine)
        
        with Session() as session:
            logger.info("מתחיל תיקון constraint violations בטבלת response")
            
            # בדיקת רשומות response עם message_id NULL
            null_message_responses = session.execute(
                text("SELECT id, content, generated_at FROM response WHERE message_id IS NULL")
            ).fetchall()
            
            logger.info(f"נמצאו {len(null_message_responses)} רשומות response עם message_id NULL")
            
            if null_message_responses:
                logger.info("מוחק רשומות response עם message_id NULL...")
                
                # מחיקת הרשומות הבעייתיות
                session.execute(
                    text("DELETE FROM response WHERE message_id IS NULL")
                )
                
                logger.info(f"נמחקו {len(null_message_responses)} רשומות response בעייתיות")
            
            # בדיקת foreign key constraints
            orphaned_responses = session.execute(
                text("""
                SELECT r.id, r.message_id, r.content 
                FROM response r 
                LEFT JOIN message m ON r.message_id = m.id 
                WHERE r.message_id IS NOT NULL AND m.id IS NULL
                """)
            ).fetchall()
            
            logger.info(f"נמצאו {len(orphaned_responses)} רשומות response עם message_id לא תקין")
            
            if orphaned_responses:
                logger.info("מוחק רשומות response עם message_id לא תקין...")
                
                # מחיקת רשומות עם foreign key לא תקין
                session.execute(
                    text("""
                    DELETE FROM response 
                    WHERE message_id NOT IN (SELECT id FROM message)
                    AND message_id IS NOT NULL
                    """)
                )
                
                logger.info(f"נמחקו {len(orphaned_responses)} רשומות response עם foreign key לא תקין")
            
            # שמירת השינויים
            session.commit()
            logger.info("תיקון constraint violations הושלם בהצלחה")
            
            # בדיקת תוצאות
            remaining_count = session.execute(
                text("SELECT COUNT(*) FROM response")
            ).scalar()
            
            logger.info(f"נשארו {remaining_count} רשומות response תקינות")
            
    except Exception as e:
        logger.error(f"שגיאה בתיקון constraint violations: {e}")
        raise

def reset_database_sessions():
    """איפוס כל ה-sessions הפעילים במסד הנתונים"""
    try:
        engine = create_engine(get_database_url())
        
        with engine.connect() as connection:
            logger.info("מבצע איפוס database sessions...")
            
            # בדיקה אם זה PostgreSQL
            if 'postgresql' in get_database_url():
                # סיום כל הconnections הפעילים (למעט הנוכחי)
                connection.execute(text("""
                    SELECT pg_terminate_backend(pg_stat_activity.pid)
                    FROM pg_stat_activity
                    WHERE pg_stat_activity.datname = current_database()
                    AND pid <> pg_backend_pid()
                """))
                
            connection.commit()
            logger.info("איפוס database sessions הושלם")
            
    except Exception as e:
        logger.error(f"שגיאה באיפוס database sessions: {e}")
        # לא נזרוק exception כי זה לא קריטי

def vacuum_database():
    """ביצוע vacuum על מסד הנתונים לניקוי"""
    try:
        engine = create_engine(get_database_url())
        
        with engine.connect() as connection:
            logger.info("מבצע vacuum על מסד הנתונים...")
            
            if 'postgresql' in get_database_url():
                connection.execute(text("VACUUM ANALYZE response"))
                connection.execute(text("VACUUM ANALYZE message"))
            elif 'sqlite' in get_database_url():
                connection.execute(text("VACUUM"))
                
            connection.commit()
            logger.info("Vacuum הושלם בהצלחה")
            
    except Exception as e:
        logger.error(f"שגיאה בביצוע vacuum: {e}")
        # לא נזרוק exception כי זה לא קריטי

def main():
    """הפונקציה הראשית"""
    try:
        logger.info("מתחיל תיקון מקיף לבעיות response constraints")
        
        # שלב 1: איפוס database sessions
        reset_database_sessions()
        
        # שלב 2: תיקון constraint violations
        fix_response_constraints()
        
        # שלב 3: ניקוי מסד הנתונים
        vacuum_database()
        
        logger.info("תיקון מקיף הושלם בהצלחה!")
        logger.info("ניתן כעת להפעיל מחדש את היישום")
        
    except Exception as e:
        logger.error(f"שגיאה בתיקון מקיף: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()