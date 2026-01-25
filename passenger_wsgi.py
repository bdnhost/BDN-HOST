"""
Passenger WSGI Entry Point for cPanel Shared Hosting
=====================================================
This file is the entry point for Phusion Passenger on cPanel shared hosting servers.
Passenger expects this file to be named 'passenger_wsgi.py' and located in the application root.
"""
import os
import sys

# Add the application directory to the Python path
INTERP = os.path.expanduser("~/virtualenv/bdn-host/3.11/bin/python")
if sys.executable != INTERP:
    try:
        os.execl(INTERP, INTERP, *sys.argv)
    except FileNotFoundError:
        pass  # Virtual environment not set up yet, continue with system Python

# Set the application directory
APP_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, APP_DIR)

# Change to app directory
os.chdir(APP_DIR)

# Set environment variables for production
os.environ.setdefault('FLASK_ENV', 'production')
os.environ.setdefault('FLASK_DEBUG', '0')

# Load environment variables from .env file if it exists
from dotenv import load_dotenv
env_path = os.path.join(APP_DIR, '.env')
if os.path.exists(env_path):
    load_dotenv(env_path)

# Create logs directory
logs_dir = os.path.join(APP_DIR, 'logs')
os.makedirs(logs_dir, exist_ok=True)

# Create instance directory for database
instance_dir = os.path.join(APP_DIR, 'instance')
os.makedirs(instance_dir, exist_ok=True)

# Configure logging to file
import logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(os.path.join(logs_dir, 'passenger.log')),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)
logger.info("Starting BDN-HOST via Passenger WSGI")

# Import the Flask application
try:
    from app import app as application
    logger.info("Application loaded successfully")
except Exception as e:
    logger.error(f"Failed to load application: {e}")
    import traceback
    logger.error(traceback.format_exc())

    # Create a minimal error application
    from flask import Flask
    application = Flask(__name__)

    @application.route('/')
    def error_page():
        return f"""
        <html dir="rtl">
        <head><title>BDN-HOST - Error</title></head>
        <body>
        <h1>שגיאה בטעינת האפליקציה</h1>
        <p>אירעה שגיאה בטעינת האפליקציה. אנא בדוק את קבצי הלוג.</p>
        <pre>{str(e)}</pre>
        </body>
        </html>
        """, 500

# For debugging - can be removed in production
if __name__ == "__main__":
    application.run(debug=False)
