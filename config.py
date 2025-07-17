import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

class Config:
    # Flask configuration
    SECRET_KEY = os.environ.get("SESSION_SECRET", "fallback-secret-key-for-development")
    DEBUG = True
    
    # Database configuration
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///sms_dashboard.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # DeepSeek LLM API configuration
    DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
    DEEPSEEK_API_URL = os.environ.get("DEEPSEEK_API_URL", "https://api.deepseek.com/v1/chat/completions")
    DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
    
    # Twilio configuration
    TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
    TWILIO_PHONE_NUMBER = os.environ.get("TWILIO_PHONE_NUMBER")
    
    # SMS4Free API configuration
    SMS4FREE_API_KEY = os.environ.get("SMS4FREE_API_KEY")
    SMS4FREE_USERNAME = os.environ.get("SMS4FREE_USERNAME")
    SMS4FREE_PASSWORD = os.environ.get("SMS4FREE_PASSWORD")
    SMS4FREE_API_URL = os.environ.get("SMS4FREE_API_URL", "https://api.sms4free.co.il/ApiSMS/v2/SendSMS")
    
    # Application settings
    DEFAULT_COUNTRY_CODE = os.environ.get("DEFAULT_COUNTRY_CODE", "972")  # Israel country code
    AUTO_RESPONSE_ENABLED = os.environ.get("AUTO_RESPONSE_ENABLED", "true").lower() in ('true', '1', 't')
    MAX_SMS_LENGTH = 160
    # קבוע המוגדר כמספר הטלפון של השולח - רק 0532062346 כפי שנדרש
    DEFAULT_SENDER_NUMBER = "0532062346"
    
    # Timezone settings - Jerusalem timezone (UTC+3)
    TIMEZONE = os.environ.get("TIMEZONE", "Asia/Jerusalem")
    TIMEZONE_OFFSET = 3  # Hours ahead of UTC for Israel
    
    # Logging configuration
    LOG_LEVEL = os.environ.get("LOG_LEVEL", "DEBUG")
