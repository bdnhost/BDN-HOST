#!/usr/bin/env python
"""
SMS4FREE Webhook Forwarder

שרת פשוט המקבל את הודעות ה-SMS מ-SMS4FREE ומעביר אותן לשרת היעד,
תוך שמירת לוג והטיפול בכל הפורמטים האפשריים שבהם SMS4FREE יכול לשלוח
את ההודעות.

שימוש:
    python sms4free_webhook_forwarder.py [--port PORT] [--target TARGET_URL]

אפשרויות:
    --port PORT           פורט להאזנה (ברירת מחדל: 5000)
    --target TARGET_URL   כתובת היעד אליה להעביר את ההודעות
                          (ברירת מחדל: https://ai-message-analytics-yaaqovb.replit.app/sms4free)
"""

import os
import sys
import json
import time
import logging
import argparse
import requests
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

# הגדרת לוגר
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("sms4free_forwarder.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ברירת המחדל לכתובת היעד (ניתן לשנות דרך ארגומנטים)
DEFAULT_TARGET_URL = "https://ai-message-analytics-yaaqovb.replit.app/sms4free"

class WebhookForwarder(BaseHTTPRequestHandler):
    """מקבל בקשות webhook ומעביר אותן לשרת היעד"""
    
    def _send_response(self, status_code, content_type, content):
        """שולח תגובה ללקוח"""
        self.send_response(status_code)
        self.send_header('Content-Type', content_type)
        self.end_headers()
        
        if isinstance(content, str):
            self.wfile.write(content.encode('utf-8'))
        elif isinstance(content, dict):
            self.wfile.write(json.dumps(content, ensure_ascii=False).encode('utf-8'))
        else:
            self.wfile.write(content)
    
    def _forward_webhook(self, target_url):
        """מעביר את בקשת ה-webhook לשרת היעד"""
        try:
            # רושם מידע מפורט על הבקשה
            content_type = self.headers.get('Content-Type', '')
            content_length = int(self.headers.get('Content-Length', 0))
            url_path = urlparse(self.path).path
            
            logger.info(f"קיבלתי בקשה - כתובת: {url_path}, שיטה: {self.command}, סוג תוכן: {content_type}")
            
            # הכנת הבקשה להעברה
            headers = {
                'Content-Type': content_type
            }
            
            # העתקת שדות כותרת רלוונטיים
            for header in ['User-Agent', 'Accept', 'Accept-Encoding', 'Accept-Language']:
                if header in self.headers:
                    headers[header] = self.headers[header]
            
            # קריאת תוכן הבקשה
            body = None
            if content_length > 0:
                body = self.rfile.read(content_length)
            
            # ביצוע הבקשה לשרת היעד
            if self.command == 'POST':
                if body:
                    logger.info(f"מעביר בקשת POST עם {content_length} בייטים לכתובת {target_url}")
                    response = requests.post(target_url, headers=headers, data=body)
                else:
                    logger.info(f"מעביר בקשת POST ריקה לכתובת {target_url}")
                    response = requests.post(target_url, headers=headers)
            else:  # GET או אחר
                logger.info(f"מעביר בקשת {self.command} לכתובת {target_url}")
                response = requests.request(self.command, target_url, headers=headers)
            
            # רישום תגובת השרת
            logger.info(f"קיבלתי תגובה מהשרת: קוד {response.status_code}")
            
            # החזרת התגובה ללקוח המקורי
            self._send_response(
                response.status_code,
                response.headers.get('Content-Type', 'application/json'),
                response.content
            )
            
            # רישום פרטי ההודעה שהתקבלה (אם אפשר לחלץ)
            if body:
                try:
                    # ניסיון לחלץ פרטי הודעה
                    if 'application/json' in content_type:
                        data = json.loads(body)
                    elif 'application/x-www-form-urlencoded' in content_type:
                        data = {k: v[0] if len(v) == 1 else v for k, v in parse_qs(body.decode('utf-8')).items()}
                    else:
                        data = {"raw": body.decode('utf-8')}
                    
                    # חיפוש מספר הטלפון והתוכן בכל המקומות האפשריים
                    sender = data.get('from') or data.get('sender') or data.get('phoneNumber')
                    message = data.get('text') or data.get('message') or data.get('msg')
                    
                    if sender or message:
                        logger.info(f"הודעה התקבלה משולח: {sender}, תוכן: {message}")
                except:
                    logger.warning(f"לא ניתן לחלץ פרטי הודעה מהבקשה שהתקבלה")
            
        except Exception as e:
            logger.error(f"שגיאה בהעברת הבקשה: {str(e)}")
            self._send_response(500, 'application/json', {
                "status": "error",
                "message": f"Error forwarding request: {str(e)}",
                "timestamp": datetime.now().isoformat()
            })
    
    def do_POST(self):
        """מטפל בבקשות POST"""
        self._forward_webhook(DEFAULT_TARGET_URL)
    
    def do_GET(self):
        """מטפל בבקשות GET"""
        path = urlparse(self.path).path
        
        if path == '/':
            # בדיקת סטטוס בסיסית
            self._send_response(200, 'application/json', {
                "status": "up",
                "service": "SMS4FREE Webhook Forwarder",
                "target_url": DEFAULT_TARGET_URL,
                "timestamp": datetime.now().isoformat()
            })
        else:
            # כל נתיב אחר - העברה לשרת היעד
            self._forward_webhook(DEFAULT_TARGET_URL)

def run_server(host='0.0.0.0', port=5000, target_url=DEFAULT_TARGET_URL):
    """מפעיל את השרת"""
    global DEFAULT_TARGET_URL
    DEFAULT_TARGET_URL = target_url
    
    server_address = (host, port)
    httpd = HTTPServer(server_address, WebhookForwarder)
    
    logger.info(f"מפעיל שרת העברה על {host}:{port}...")
    logger.info(f"כל הבקשות יועברו אל: {target_url}")
    logger.info(f"לוגים נשמרים ב: sms4free_forwarder.log")
    print(f"\nשרת פועל על http://{host}:{port}/")
    print(f"כל הבקשות מועברות אל: {target_url}")
    print("לחץ Ctrl+C לסיום")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("שרת הופסק")
        print("\nשרת הופסק")
    
    httpd.server_close()

if __name__ == "__main__":
    # פרסר ארגומנטים
    parser = argparse.ArgumentParser(description="SMS4FREE webhook forwarder")
    parser.add_argument('--port', type=int, default=5000, help='Port to listen on')
    parser.add_argument('--target', type=str, default=DEFAULT_TARGET_URL, help='Target URL to forward to')
    
    args = parser.parse_args()
    
    # הפעלת השרת
    run_server(port=args.port, target_url=args.target)