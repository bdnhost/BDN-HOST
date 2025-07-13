
"""
Middleware לטיפול בבעיות database session
"""

import logging
from functools import wraps
from flask import jsonify
from app import db

logger = logging.getLogger(__name__)

def handle_db_session_errors(func):
    """
    Decorator לטיפול בבעיות database session
    
    משתמש בו כך:
    @handle_db_session_errors
    def your_function():
        # database operations
        pass
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Database error in {func.__name__}: {e}")
            
            # ניסיון rollback
            try:
                db.session.rollback()
                logger.info(f"Database session rollback completed for {func.__name__}")
            except Exception as rollback_error:
                logger.error(f"Rollback error in {func.__name__}: {rollback_error}")
                
                # במקרה של כשל - יצירת session חדש
                try:
                    db.session.remove()
                    logger.info(f"Database session removed and recreated for {func.__name__}")
                except Exception as remove_error:
                    logger.error(f"Session remove error in {func.__name__}: {remove_error}")
            
            # החזרת שגיאה למשתמש
            if "PendingRollbackError" in str(e):
                return jsonify({
                    "success": False,
                    "message": "שגיאה במסד הנתונים. אנא נסה שוב.",
                    "error": "database_session_error"
                }), 500
            
            raise
    
    return wrapper

def safe_db_operation(operation):
    """
    ביצוע פעולת database בצורה בטוחה
    
    Args:
        operation: פונקציה לביצוע
        
    Returns:
        התוצאה של הפעולה או None במקרה של שגיאה
    """
    try:
        return operation()
    except Exception as e:
        logger.error(f"Safe DB operation failed: {e}")
        
        try:
            db.session.rollback()
            logger.info("Safe DB operation - rollback completed")
        except Exception as rollback_error:
            logger.error(f"Safe DB operation - rollback error: {rollback_error}")
            
            try:
                db.session.remove()
                logger.info("Safe DB operation - session removed")
            except Exception as remove_error:
                logger.error(f"Safe DB operation - remove error: {remove_error}")
        
        return None

def ensure_clean_session():
    """
    וידוא שהsession נקי ומוכן לעבודה
    """
    try:
        # בדיקת מצב הsession
        if db.session.is_active:
            logger.info("Session is active, checking for pending changes...")
            
            # אם יש pending changes, ננסה לשמור אותן
            if db.session.dirty or db.session.new or db.session.deleted:
                logger.warning("Session has pending changes, attempting rollback...")
                db.session.rollback()
        
        # וידוא שהsession נקי
        logger.info("Ensuring clean session state")
        
    except Exception as e:
        logger.error(f"Error ensuring clean session: {e}")
        
        try:
            db.session.remove()
            logger.info("Session removed due to error")
        except Exception as remove_error:
            logger.error(f"Error removing session: {remove_error}")
