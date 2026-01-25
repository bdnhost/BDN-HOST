import os
from dotenv import load_dotenv

# Load environment variables from .env file if it exists
load_dotenv()

class Config:
    # Flask configuration
    SECRET_KEY = os.environ.get("SESSION_SECRET", "fallback-secret-key-for-development")
    DEBUG = os.environ.get("DEBUG", "True").lower() in ('true', '1', 't')

    # Production detection
    IS_PRODUCTION = os.environ.get("FLASK_ENV", "development") == "production"

    # Session security (stricter in production)
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", str(IS_PRODUCTION)).lower() in ('true', '1', 't')
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.environ.get("SESSION_COOKIE_SAMESITE", "Lax")
    
    # Database configuration
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///sms_dashboard.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # DeepSeek LLM API configuration
    DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
    DEEPSEEK_API_URL = os.environ.get("DEEPSEEK_API_URL", "https://api.deepseek.com/v1/chat/completions")
    DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-chat")
    
    # OpenRouter AI API configuration
    OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
    OPENROUTER_API_URL = os.environ.get("OPENROUTER_API_URL", "https://openrouter.ai/api/v1/chat/completions")
    OPENROUTER_DEFAULT_MODEL = os.environ.get("OPENROUTER_DEFAULT_MODEL", "anthropic/claude-3.5-sonnet")
    
    # AI Provider Settings - OpenRouter as default
    DEFAULT_AI_PROVIDER = os.environ.get("DEFAULT_AI_PROVIDER", "openrouter")  # openrouter as default
    AI_FALLBACK_ENABLED = os.environ.get("AI_FALLBACK_ENABLED", "true").lower() in ('true', '1', 't')
    AI_PERFORMANCE_TRACKING = os.environ.get("AI_PERFORMANCE_TRACKING", "true").lower() in ('true', '1', 't')
    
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
