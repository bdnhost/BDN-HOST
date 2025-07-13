#!/usr/bin/env python3
"""
תיקון מקיף לטיפול בבעיות session במסד הנתונים

הסקריפט מוסיף error handling משופר לכל הפונקציות שמבצעות
database operations וכן מנקה בעיות session קיימות.
"""

import os
import sys
import re
import logging
from datetime import datetime

# הגדרת logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/session_fix.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def add_session_error_handling():
    """הוספת error handling לכל הפונקציות שמבצעות database operations"""
    
    files_to_fix = [
        'routes.py',
        'models.py',
        'app.py',
        'integration_routes.py',
        'services/sms_service.py'
    ]
    
    session_error_handler = '''
    except Exception as e:
        logger.error(f"Database error in {function_name}: {e}")
        try:
            db.session.rollback()
            logger.info("Database session rollback completed")
        except Exception as rollback_error:
            logger.error(f"Rollback error: {rollback_error}")
            # יצירת session חדש במקרה של כשל
            try:
                db.session.remove()
                logger.info("Database session removed and recreated")
            except Exception as remove_error:
                logger.error(f"Session remove error: {remove_error}")
        raise
    '''
    
    for file_path in files_to_fix:
        if os.path.exists(file_path):
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # בדיקה אם הקובץ כבר מכיל error handling
                if 'db.session.rollback()' in content:
                    logger.info(f"File {file_path} already contains session error handling")
                    continue
                
                logger.info(f"Adding session error handling to {file_path}")
                
                # TODO: יישום תיקון אוטומטי לפונקציות ספציפיות
                # זה יצריך parsing מתקדם של הקוד
                
            except Exception as e:
                logger.error(f"Error processing {file_path}: {e}")

def create_session_middleware():
    """יצירת middleware לטיפול בsession errors"""
    
    middleware_code = '''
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
'''
    
    with open('services/session_middleware.py', 'w', encoding='utf-8') as f:
        f.write(middleware_code)
    
    logger.info("Session middleware created successfully")

def fix_routes_with_session_handling():
    """תיקון routes.py עם session handling משופר"""
    
    if not os.path.exists('routes.py'):
        logger.warning("routes.py not found")
        return
    
    with open('routes.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # הוספת import לmiddleware
    if 'from services.session_middleware import handle_db_session_errors' not in content:
        content = content.replace(
            'from flask import',
            'from services.session_middleware import handle_db_session_errors\nfrom flask import'
        )
    
    # תיקון פונקציות ספציפיות
    functions_to_fix = [
        'delete_lead',
        'delete_message',
        'delete_campaign',
        'add_lead',
        'send_message',
        'update_lead'
    ]
    
    for func_name in functions_to_fix:
        # חיפוש הפונקציה
        pattern = rf'@app\.route.*\ndef {func_name}\([^)]*\):'
        match = re.search(pattern, content, re.MULTILINE)
        
        if match:
            # הוספת decorator
            if f'@handle_db_session_errors' not in content[max(0, match.start()-100):match.start()]:
                content = content.replace(
                    match.group(0),
                    f'@handle_db_session_errors\n{match.group(0)}'
                )
                logger.info(f"Added session error handling to {func_name}")
    
    with open('routes.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    logger.info("Routes fixed with session handling")

def main():
    """הפונקציה הראשית"""
    try:
        logger.info("מתחיל תיקון session handling")
        
        # יצירת תיקיית logs
        os.makedirs('logs', exist_ok=True)
        
        # יצירת תיקיית services
        os.makedirs('services', exist_ok=True)
        
        # יצירת middleware
        create_session_middleware()
        
        # תיקון routes
        fix_routes_with_session_handling()
        
        logger.info("תיקון session handling הושלם בהצלחה")
        
    except Exception as e:
        logger.error(f"שגיאה בתיקון session handling: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()