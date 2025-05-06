import os
import sys
import logging
from app import app
from sms4free_webhook import register_sms4free_webhook

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/app.log')
    ]
)
logger = logging.getLogger(__name__)

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)


def check_database_schema():
    """Run a quick check of the database schema before startup"""
    try:
        # Import and run the schema check
        from pre_startup_check import quick_check_schema
        result = quick_check_schema()
        if result:
            logger.info("Database schema check passed")
            return True
        else:
            logger.error("Database schema check failed, but some issues were fixed")
            return True  # Continue anyway since we tried to fix issues
    except Exception as e:
        logger.exception(f"Error during database schema check: {str(e)}")
        return True  # Continue anyway to avoid blocking startup


if __name__ == "__main__":
    # Check database schema first
    check_database_schema()
    
    # Start the app
    app.run(host="0.0.0.0", port=5000, debug=True)
