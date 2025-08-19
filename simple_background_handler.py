#!/usr/bin/env python3
"""
מערכת טיפול פשוטה בהודעות ברקע
Simple Background Message Handler

גרסה פשוטה לבדיקת הפעולות הבסיסיות
"""

import os
import sys
import time
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/simple_background.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('simple_background')

def main():
    """פונקציה ראשית פשוטה"""
    logger.info("🚀 Starting Simple Background Handler...")
    
    counter = 0
    try:
        while True:
            counter += 1
            current_time = datetime.now()
            logger.info(f"⏰ Background handler is alive - iteration {counter} at {current_time}")
            
            # בדיקה פשוטה של מסד הנתונים
            try:
                # Import Flask components
                sys.path.append('.')
                from app import app, db
                
                with app.app_context():
                    result = db.session.execute("SELECT 1").fetchone()
                    if result:
                        logger.info("✅ Database connection successful")
                    else:
                        logger.warning("⚠️ Database query returned no result")
            
            except Exception as e:
                logger.error(f"❌ Database connection failed: {e}")
            
            # המתנה של דקה
            time.sleep(60)
            
    except KeyboardInterrupt:
        logger.info("🛑 Received interrupt signal, shutting down...")
    except Exception as e:
        logger.error(f"❌ Error in main loop: {e}")
    finally:
        logger.info("🛑 Simple Background Handler stopped")

if __name__ == "__main__":
    main()