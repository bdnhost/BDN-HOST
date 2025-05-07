#!/usr/bin/env python
"""
בדיקה פשוטה של חיבור לספק SMS4FREE והגדרות Webhook.

קובץ זה מבצע:
1. בדיקת שליחת הודעה דרך ה-API של SMS4FREE
2. בדיקת קבלת הודעות דרך ה-Webhook
"""

import os
import requests
import logging
import json
from urllib.parse import parse_qs

# הגדר לוגר
logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# הגדרות הספק
SMS_PROVIDER = "SMS4FREE"
SMS_API_URL = "https://api.sms4free.co.il/ApiSMS/v2/SendSMS"
SMS_USERNAME = os.environ.get("SMS4FREE_USERNAME")
SMS_PASSWORD = os.environ.get("SMS4FREE_PASSWORD")
SMS_API_KEY = os.environ.get("SMS4FREE_API_KEY")
WEBHOOK_URL = "https://ai-message-analytics-yaaqovb.replit.app/webhooks/sms4free/direct"

def check_env_vars():
    """בדיקה שכל משתני הסביבה הדרושים קיימים"""
    missing = []
    if not SMS_USERNAME:
        missing.append("SMS4FREE_USERNAME")
    if not SMS_PASSWORD:
        missing.append("SMS4FREE_PASSWORD")
    if not SMS_API_KEY:
        missing.append("SMS4FREE_API_KEY")
    
    if missing:
        logger.error(f"Missing environment variables: {', '.join(missing)}")
        return False
    
    logger.info("All required environment variables are set")
    return True

def send_test_sms(phone_number, message):
    """שליחת הודעת SMS לבדיקה"""
    if not check_env_vars():
        return False
    
    try:
        # הכן את הנתונים לבקשה
        payload = {
            "key": SMS_API_KEY,
            "user": SMS_USERNAME,
            "pass": SMS_PASSWORD,
            "sender": "test-ai",
            "recipient": phone_number,
            "msg": message
        }
        
        logger.info(f"Sending SMS to {phone_number}: {message}")
        
        # שלח את הבקשה
        response = requests.post(SMS_API_URL, json=payload)
        
        # בדוק את התגובה
        if response.status_code == 200:
            result = response.json()
            if result.get("status") == 1:
                logger.info(f"SMS sent successfully! Response: {result}")
                return True
            else:
                logger.error(f"SMS4FREE API returned error: {result}")
                return False
        else:
            logger.error(f"HTTP Error {response.status_code}: {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"Error sending SMS: {str(e)}")
        return False

def test_webhook_url():
    """בדיקה שה-webhook URL מגיב כמצופה"""
    try:
        logger.info(f"Testing webhook URL: {WEBHOOK_URL}")
        
        # שלח בקשת GET לבדיקת נגישות
        response = requests.get(WEBHOOK_URL)
        
        if response.status_code == 200:
            logger.info(f"Webhook URL is accessible. Response: {response.text[:100]}...")
            
            # שלח בקשת POST לסימולציית webhook
            test_data = {
                "sender": "0501234567",
                "receiver": "0532062346",
                "msg": "זוהי הודעת בדיקה מה-webhook"
            }
            
            logger.info(f"Sending test webhook data: {test_data}")
            post_response = requests.post(WEBHOOK_URL, json=test_data)
            
            if post_response.status_code == 200:
                logger.info(f"Webhook POST test successful! Response: {post_response.text[:100]}...")
                return True
            else:
                logger.error(f"Webhook POST test failed. Status: {post_response.status_code}, Response: {post_response.text}")
                return False
        else:
            logger.error(f"Webhook URL check failed. Status: {response.status_code}, Response: {response.text}")
            return False
            
    except Exception as e:
        logger.error(f"Error testing webhook URL: {str(e)}")
        return False

def main():
    """תוכנית ראשית לבדיקה"""
    logger.info("=" * 50)
    logger.info(f"Starting {SMS_PROVIDER} connection test")
    logger.info("=" * 50)
    
    # בדוק את משתני הסביבה
    if not check_env_vars():
        return
    
    # בדוק את URL ה-webhook
    webhook_ok = test_webhook_url()
    logger.info(f"Webhook test {'PASSED' if webhook_ok else 'FAILED'}")
    
    # בדוק שליחת SMS
    print("Do you want to send a test SMS? (y/n): ", end="")
    response = input().strip().lower()
    if response == 'y':
        phone = input("Enter recipient phone number (e.g. 0501234567): ").strip()
        message = input("Enter test message: ").strip()
        
        sms_ok = send_test_sms(phone, message)
        logger.info(f"SMS sending test {'PASSED' if sms_ok else 'FAILED'}")
    
    logger.info("=" * 50)
    logger.info("Test completed")
    logger.info("=" * 50)

if __name__ == "__main__":
    main()