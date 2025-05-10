#!/usr/bin/env python
"""
Standalone SMS4FREE Webhook Receiver

שרת עצמאי פשוט המקבל וכותב הודעות מ-SMS4FREE לקובץ טקסט או לדאטה-בייס.
תוכנן להיות קל להגדרה, קל להבנה וללא תלויות מורכבות.

השרת מספק מספר נתיבים:
- / - בדיקת סטטוס בסיסית
- /sms4free - נתיב עיקרי לקבלת הודעות מ-SMS4FREE
- /view - צפייה בהודעות שהתקבלו

שימוש:
    python standalone_sms4free_receiver.py [--port PORT] [--host HOST]

אפשרויות:
    --port PORT   פורט להאזנה (ברירת מחדל: 5000)
    --host HOST   כתובת להאזנה (ברירת מחדל: 0.0.0.0)
"""

import os
import sys
import json
import time
import logging
import sqlite3
import argparse
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

# הגדרת לוגר
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("sms4free_webhook.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# נתיב לדאטה-בייס
DB_PATH = "sms_messages.db"

class SMS4FreeWebhookHandler(BaseHTTPRequestHandler):
    """מטפל בבקשות HTTP מ-SMS4FREE"""
    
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
    
    def _setup_db(self):
        """מגדיר את מסד הנתונים אם הוא לא קיים"""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # יצירת טבלה אם לא קיימת
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender TEXT,
            message TEXT,
            received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            raw_data TEXT,
            processed INTEGER DEFAULT 0
        )
        ''')
        
        conn.commit()
        conn.close()
    
    def _store_message(self, sender, message, raw_data):
        """שומר הודעה במסד הנתונים"""
        self._setup_db()
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            'INSERT INTO messages (sender, message, raw_data) VALUES (?, ?, ?)',
            (sender, message, json.dumps(raw_data, ensure_ascii=False))
        )
        
        message_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        return message_id
    
    def _get_messages(self, limit=50):
        """מחזיר את ההודעות האחרונות"""
        self._setup_db()
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute(
            'SELECT id, sender, message, received_at, processed FROM messages ORDER BY id DESC LIMIT ?',
            (limit,)
        )
        
        messages = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return messages
    
    def _extract_message_data(self):
        """מחלץ את נתוני ההודעה מבקשת ה-webhook"""
        content_type = self.headers.get('Content-Type', '')
        content_length = int(self.headers.get('Content-Length', 0))
        sender = None
        message = None
        raw_data = {}
        
        # קריאת תוכן הבקשה
        if content_length > 0:
            request_body = self.rfile.read(content_length).decode('utf-8')
            
            # הגדרת הפורמט הנכון לפי סוג התוכן
            if 'application/json' in content_type:
                try:
                    data = json.loads(request_body)
                    raw_data = data
                    
                    # בדיקת כל הפורמטים האפשריים לשולח ולהודעה
                    sender = data.get('from') or data.get('sender') or data.get('phoneNumber')
                    message = data.get('text') or data.get('message') or data.get('msg')
                except json.JSONDecodeError:
                    logger.error(f"פענוח JSON נכשל: {request_body}")
                    
            elif 'application/x-www-form-urlencoded' in content_type:
                # פענוח נתוני טופס
                form_data = parse_qs(request_body)
                raw_data = {k: v[0] if len(v) == 1 else v for k, v in form_data.items()}
                
                # בדיקת כל השדות האפשריים
                sender_keys = ['from', 'sender', 'phoneNumber']
                message_keys = ['text', 'message', 'msg']
                
                for key in sender_keys:
                    if key in form_data and form_data[key]:
                        sender = form_data[key][0]
                        break
                
                for key in message_keys:
                    if key in form_data and form_data[key]:
                        message = form_data[key][0]
                        break
            else:
                # אם אין זיהוי ברור, הנח שזה פורמט גולמי מדיד
                params = parse_qs(request_body)
                raw_data = {k: v[0] if len(v) == 1 else v for k, v in params.items()}
                
                # בדיקת כל השדות האפשריים
                sender_keys = ['from', 'sender', 'phoneNumber']
                message_keys = ['text', 'message', 'msg']
                
                for key in sender_keys:
                    if key in params and params[key]:
                        sender = params[key][0]
                        break
                
                for key in message_keys:
                    if key in params and params[key]:
                        message = params[key][0]
                        break
        
        # בדיקת פרמטרים בכתובת ה-URL
        query_components = parse_qs(urlparse(self.path).query)
        if not sender:
            sender_keys = ['from', 'sender', 'phoneNumber']
            for key in sender_keys:
                if key in query_components and query_components[key]:
                    sender = query_components[key][0]
                    break
        
        if not message:
            message_keys = ['text', 'message', 'msg']
            for key in message_keys:
                if key in query_components and query_components[key]:
                    message = query_components[key][0]
                    break
        
        # הוספת פרמטרים מה-URL לנתונים הגולמיים
        for key, values in query_components.items():
            raw_data[key] = values[0] if len(values) == 1 else values
        
        return sender, message, raw_data
    
    def _handle_webhook(self):
        """מטפל בבקשת webhook מ-SMS4FREE"""
        try:
            # רושם מידע מפורט על הבקשה
            logger.info(f"קיבלתי webhook - שיטה: {self.command}, סוג תוכן: {self.headers.get('Content-Type')}")
            logger.info(f"כותרות: {dict(self.headers)}")
            
            # חילוץ נתוני ההודעה
            sender, message, raw_data = self._extract_message_data()
            
            # שמירת ההודעה שהתקבלה
            if sender or message:
                message_id = self._store_message(sender, message, raw_data)
                logger.info(f"הודעה נשמרה בהצלחה (ID: {message_id}) משולח: {sender}, תוכן: {message}")
                
                response = {
                    "status": "success",
                    "message": "Webhook received and processed successfully",
                    "message_id": message_id,
                    "timestamp": datetime.now().isoformat()
                }
            else:
                logger.warning("לא הצלחתי לחלץ את השולח או את תוכן ההודעה")
                logger.warning(f"נתונים גולמיים: {raw_data}")
                
                response = {
                    "status": "warning",
                    "message": "Webhook received but couldn't identify sender or message",
                    "raw_data": raw_data,
                    "timestamp": datetime.now().isoformat()
                }
            
            self._send_response(200, 'application/json', response)
            
        except Exception as e:
            logger.error(f"שגיאה בטיפול בwebhook: {str(e)}")
            self._send_response(500, 'application/json', {
                "status": "error",
                "message": str(e),
                "timestamp": datetime.now().isoformat()
            })
    
    def do_POST(self):
        """מטפל בבקשות POST"""
        path = urlparse(self.path).path
        
        if path == '/sms4free' or path == '/sms' or path == '/webhook/sms4free':
            self._handle_webhook()
        else:
            self._send_response(404, 'application/json', {
                "status": "error",
                "message": f"Endpoint {path} not found",
                "valid_endpoints": ["/", "/sms4free", "/sms", "/webhook/sms4free", "/view"],
                "timestamp": datetime.now().isoformat()
            })
    
    def do_GET(self):
        """מטפל בבקשות GET"""
        path = urlparse(self.path).path
        
        if path == '/':
            # בדיקת סטטוס בסיסית
            self._send_response(200, 'application/json', {
                "status": "up",
                "service": "Standalone SMS4FREE Webhook Receiver",
                "endpoints": ["/", "/sms4free", "/sms", "/webhook/sms4free", "/view"],
                "timestamp": datetime.now().isoformat()
            })
        elif path == '/view':
            # צפייה בהודעות שהתקבלו
            messages = self._get_messages()
            
            # יצירת דף HTML עם טבלת הודעות
            html = f"""
            <!DOCTYPE html>
            <html dir="rtl">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>SMS4FREE הודעות שהתקבלו</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; }}
                    h1 {{ text-align: center; }}
                    table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                    th, td {{ padding: 8px; text-align: right; border-bottom: 1px solid #ddd; }}
                    th {{ background-color: #f2f2f2; }}
                    tr:hover {{ background-color: #f5f5f5; }}
                    .timestamp {{ font-size: 0.8em; color: #666; }}
                    .no-messages {{ text-align: center; margin-top: 30px; color: #666; }}
                </style>
            </head>
            <body>
                <h1>SMS4FREE הודעות שהתקבלו</h1>
                
                <div class="timestamp">עדכון אחרון: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
                
                {'<table><tr><th>מזהה</th><th>שולח</th><th>הודעה</th><th>זמן קבלה</th><th>סטטוס</th></tr>' if messages else '<div class="no-messages">לא נמצאו הודעות</div>'}
                
                {''.join([f"<tr><td>{msg['id']}</td><td dir='ltr'>{msg['sender'] or 'לא ידוע'}</td><td>{msg['message'] or 'אין תוכן'}</td><td>{msg['received_at']}</td><td>{'עובד' if msg['processed'] else 'ממתין'}</td></tr>" for msg in messages]) if messages else ''}
                
                {'</table>' if messages else ''}
                
                <script>
                    // רענון אוטומטי של הדף כל 30 שניות
                    setTimeout(() => location.reload(), 30000);
                </script>
            </body>
            </html>
            """
            
            self._send_response(200, 'text/html', html)
        elif path in ['/sms4free', '/sms', '/webhook/sms4free']:
            # גם בקשות GET מקובלות לנתיבים אלה (לבדיקת תקינות)
            self._send_response(200, 'application/json', {
                "status": "ready",
                "message": "SMS4FREE webhook endpoint is valid and accessible",
                "timestamp": datetime.now().isoformat()
            })
        else:
            self._send_response(404, 'application/json', {
                "status": "error",
                "message": f"Endpoint {path} not found",
                "valid_endpoints": ["/", "/sms4free", "/sms", "/webhook/sms4free", "/view"],
                "timestamp": datetime.now().isoformat()
            })

def run_server(host='0.0.0.0', port=5000):
    """מפעיל את השרת"""
    server_address = (host, port)
    httpd = HTTPServer(server_address, SMS4FreeWebhookHandler)
    
    logger.info(f"מפעיל שרת על {host}:{port}...")
    logger.info(f"נתיבים זמינים: /, /sms4free, /sms, /webhook/sms4free, /view")
    logger.info(f"הודעות נשמרות ב: {DB_PATH}")
    logger.info(f"לוגים נשמרים ב: sms4free_webhook.log")
    print(f"\nשרת פועל על http://{host}:{port}/")
    print("לחץ Ctrl+C לסיום")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("שרת הופסק")
        print("\nשרת הופסק")
    
    httpd.server_close()

if __name__ == "__main__":
    # פרסר ארגומנטים
    parser = argparse.ArgumentParser(description="Standalone SMS4FREE webhook receiver")
    parser.add_argument('--port', type=int, default=5000, help='Port to listen on')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to listen on')
    
    args = parser.parse_args()
    
    # הפעלת השרת
    run_server(args.host, args.port)