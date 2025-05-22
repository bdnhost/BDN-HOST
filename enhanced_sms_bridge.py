#!/usr/bin/env python
"""
מגשר הודעות SMS משופר

אחראי על:
1. הפעלת שרת SMS4FREE עצמאי לקבלת הודעות
2. העברת הודעות שהתקבלו למערכת העיקרית
3. רישום לוגים מפורטים בזמן אמת
4. ניטור רציף ושליחת התראות במקרה של כשל

הפתרון משפר את האמינות על ידי:
- מנגנון ניסיון חוזר אוטומטי
- דיווח במקרה של כשל
- ניהול תור של הודעות שמוכנות לעיבוד
- תמיכה בכל פורמטי הנתונים של SMS4FREE
"""

import os
import sys
import json
import time
import logging
import sqlite3
import requests
import threading
import argparse
from datetime import datetime, timedelta
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
from queue import Queue
from logging.handlers import RotatingFileHandler

# הגדרת יומן לוגים משופר
LOG_FORMATTER = logging.Formatter('%(asctime)s - %(levelname)s - [%(name)s] - %(message)s')
LOG_FILE = "sms_bridge.log"

def setup_logger():
    """הגדרת לוגר מרכזי עם רוטציה"""
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # מנגנון רוטציה לקבצי לוג
    file_handler = RotatingFileHandler(
        LOG_FILE, 
        maxBytes=5*1024*1024,  # 5MB
        backupCount=5
    )
    file_handler.setFormatter(LOG_FORMATTER)
    
    # הדפסה לקונסול
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(LOG_FORMATTER)
    
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    return root_logger

logger = setup_logger()

# הגדרות עבור מסד הנתונים
DB_PATH = "sms_messages.db"

# הגדרות עבור מערכת העיקרית
DEFAULT_MAIN_SYSTEM_URL = "http://localhost:5000/api/external/receive-message"
DEFAULT_MAIN_SYSTEM_API_KEY = ""  # יש למלא את ה-API key במשתנה סביבה
DEFAULT_PORT = 5555

# קביעת הערכים מהסביבה או שימוש בברירות מחדל
MAIN_SYSTEM_URL = os.environ.get("MAIN_SYSTEM_URL", DEFAULT_MAIN_SYSTEM_URL)
MAIN_SYSTEM_API_KEY = os.environ.get("MAIN_SYSTEM_API_KEY", DEFAULT_MAIN_SYSTEM_API_KEY)

# תור הודעות ממתינות
message_queue = Queue()

class SMS4FreeWebhookHandler(BaseHTTPRequestHandler):
    """מטפל בבקשות HTTP מ-SMS4FREE ושומר אותן בדאטה-בייס"""
    
    def version_string(self):
        """דורס את הגרסה המוצגת בכותרת התגובה"""
        return "EnhancedSMSBridge/1.0"
    
    def log_message(self, format, *args):
        """מוסיף לוגים לכל בקשה"""
        logger.info(f"[{self.client_address[0]}] {format % args}")
    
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
            receiver TEXT,
            received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            raw_data TEXT,
            processed INTEGER DEFAULT 0,
            process_attempts INTEGER DEFAULT 0,
            last_attempt TIMESTAMP,
            error_message TEXT
        )
        ''')
        
        conn.commit()
        conn.close()
    
    def _store_message(self, sender, message, receiver=None, raw_data=None):
        """שומר הודעה במסד הנתונים"""
        self._setup_db()
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute(
            'INSERT INTO messages (sender, message, receiver, raw_data) VALUES (?, ?, ?, ?)',
            (sender, message, receiver, json.dumps(raw_data, ensure_ascii=False) if raw_data else None)
        )
        
        message_id = cursor.lastrowid
        conn.commit()
        conn.close()
        
        # הוספת הודעה לתור לעיבוד
        message_queue.put(message_id)
        
        return message_id
    
    def _get_messages(self, limit=50, processed=None):
        """מחזיר את ההודעות האחרונות"""
        self._setup_db()
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = 'SELECT * FROM messages ORDER BY id DESC LIMIT ?'
        params = (limit,)
        
        if processed is not None:
            query = 'SELECT * FROM messages WHERE processed = ? ORDER BY id DESC LIMIT ?'
            params = (1 if processed else 0, limit)
        
        cursor.execute(query, params)
        
        messages = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return messages
    
    def _extract_message_data(self):
        """מחלץ את נתוני ההודעה מבקשת ה-webhook"""
        content_type = self.headers.get('Content-Type', '')
        content_length = int(self.headers.get('Content-Length', 0))
        sender = None
        message = None
        receiver = None
        raw_data = {}
        
        # קריאת תוכן הבקשה
        if content_length > 0:
            request_body = self.rfile.read(content_length).decode('utf-8')
            logger.debug(f"Raw request body: {request_body}")
            
            # הגדרת הפורמט הנכון לפי סוג התוכן
            if 'application/json' in content_type:
                try:
                    data = json.loads(request_body)
                    raw_data = data
                    
                    # בדיקת כל הפורמטים האפשריים
                    sender = data.get('from') or data.get('sender') or data.get('phoneNumber')
                    message = data.get('text') or data.get('message') or data.get('msg')
                    receiver = data.get('to') or data.get('receiver') or data.get('recipient')
                except json.JSONDecodeError:
                    logger.error(f"פענוח JSON נכשל: {request_body}")
                    
            elif 'application/x-www-form-urlencoded' in content_type:
                # פענוח נתוני טופס
                try:
                    form_data = parse_qs(request_body)
                    raw_data = {k: v[0] if len(v) == 1 else v for k, v in form_data.items()}
                    
                    # בדיקת כל השדות האפשריים
                    sender_keys = ['from', 'sender', 'phoneNumber']
                    message_keys = ['text', 'message', 'msg']
                    receiver_keys = ['to', 'receiver', 'recipient']
                    
                    for key in sender_keys:
                        if key in form_data and form_data[key]:
                            sender = form_data[key][0]
                            break
                    
                    for key in message_keys:
                        if key in form_data and form_data[key]:
                            message = form_data[key][0]
                            break
                            
                    for key in receiver_keys:
                        if key in form_data and form_data[key]:
                            receiver = form_data[key][0]
                            break
                except Exception as e:
                    logger.error(f"שגיאה בפענוח נתוני טופס: {str(e)}")
            else:
                # אם אין זיהוי ברור, הנח שזה פורמט גולמי
                try:
                    # מנסה לפרש כנתוני טופס
                    params = parse_qs(request_body)
                    if params:
                        raw_data = {k: v[0] if len(v) == 1 else v for k, v in params.items()}
                    else:
                        # אם אין פרמטרים, זה כנראה JSON או פורמט אחר
                        try:
                            data = json.loads(request_body)
                            raw_data = data
                        except:
                            # אם זה לא JSON, שמור את הבקשה כמו שהיא
                            raw_data = {'raw': request_body}
                    
                    # בדיקת כל השדות האפשריים
                    sender_keys = ['from', 'sender', 'phoneNumber']
                    message_keys = ['text', 'message', 'msg']
                    receiver_keys = ['to', 'receiver', 'recipient']
                    
                    if params:
                        for key in sender_keys:
                            if key in params and params[key]:
                                sender = params[key][0]
                                break
                        
                        for key in message_keys:
                            if key in params and params[key]:
                                message = params[key][0]
                                break
                                
                        for key in receiver_keys:
                            if key in params and params[key]:
                                receiver = params[key][0]
                                break
                except Exception as e:
                    logger.error(f"שגיאה בפענוח נתונים: {str(e)}")
        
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
                    
        if not receiver:
            receiver_keys = ['to', 'receiver', 'recipient']
            for key in receiver_keys:
                if key in query_components and query_components[key]:
                    receiver = query_components[key][0]
                    break
        
        # הוספת פרמטרים מה-URL לנתונים הגולמיים
        for key, values in query_components.items():
            raw_data[key] = values[0] if len(values) == 1 else values
        
        return sender, message, receiver, raw_data
    
    def _handle_webhook(self):
        """מטפל בבקשת webhook מ-SMS4FREE"""
        try:
            # רישום נתוני הבקשה
            logger.info(f"התקבלה בקשת webhook - שיטה: {self.command}, כתובות: {self.path}, סוג תוכן: {self.headers.get('Content-Type')}")
            
            # חילוץ נתוני ההודעה
            sender, message, receiver, raw_data = self._extract_message_data()
            
            # שמירת ההודעה שהתקבלה
            if sender or message:
                message_id = self._store_message(sender, message, receiver, raw_data)
                logger.info(f"הודעה נשמרה בהצלחה (ID: {message_id}) מאת: {sender}, תוכן: {message[:50]}...")
                
                response = {
                    "status": "success",
                    "message": "Webhook received and processed successfully",
                    "message_id": message_id,
                    "timestamp": datetime.now().isoformat()
                }
            else:
                logger.warning("לא הצלחתי לחלץ את השולח או את תוכן ההודעה")
                logger.warning(f"נתונים גולמיים: {raw_data}")
                
                # למרות הכל ננסה לשמור את הנתונים הגולמיים
                message_id = self._store_message(
                    sender or "UNKNOWN", 
                    message or json.dumps(raw_data, ensure_ascii=False),
                    receiver,
                    raw_data
                )
                
                response = {
                    "status": "warning",
                    "message": "Webhook received but couldn't fully identify all fields",
                    "message_id": message_id,
                    "raw_data": raw_data,
                    "timestamp": datetime.now().isoformat()
                }
            
            self._send_response(200, 'application/json', response)
            
        except Exception as e:
            logger.error(f"שגיאה בטיפול בwebhook: {str(e)}", exc_info=True)
            self._send_response(500, 'application/json', {
                "status": "error",
                "message": str(e),
                "timestamp": datetime.now().isoformat()
            })
    
    def do_POST(self):
        """מטפל בבקשות POST"""
        path = urlparse(self.path).path.lower()  # המרה לאותיות קטנות לשיפור ההתאמה
        
        webhook_paths = ['/sms4free', '/sms', '/webhook', '/webhook/sms', '/webhook/sms4free', '/', '/api/sms', '/api/webhook']
        
        if path in webhook_paths:
            self._handle_webhook()
        else:
            logger.warning(f"בקשה לנתיב לא מוכר: {path}")
            self._send_response(404, 'application/json', {
                "status": "error",
                "message": f"Endpoint {path} not found",
                "valid_endpoints": webhook_paths,
                "timestamp": datetime.now().isoformat()
            })
    
    def do_GET(self):
        """מטפל בבקשות GET"""
        path = urlparse(self.path).path.lower()  # המרה לאותיות קטנות
        
        if path == '/' or path == '/status':
            # בדיקת סטטוס
            total_messages = len(self._get_messages(1000))
            unprocessed = len(self._get_messages(1000, processed=False))
            processed = len(self._get_messages(1000, processed=True))
            
            self._send_response(200, 'application/json', {
                "status": "up",
                "service": "Enhanced SMS4FREE Bridge Server",
                "messages": {
                    "total": total_messages,
                    "processed": processed,
                    "unprocessed": unprocessed,
                    "queue_size": message_queue.qsize()
                },
                "endpoints": ["/", "/status", "/view", "/sms4free", "/sms", "/webhook/sms4free"],
                "config": {
                    "main_system_url": MAIN_SYSTEM_URL,
                    "has_api_key": bool(MAIN_SYSTEM_API_KEY)
                },
                "timestamp": datetime.now().isoformat()
            })
        elif path == '/view':
            # צפייה בהודעות שהתקבלו
            messages = self._get_messages(100)
            
            # יצירת דף HTML עם טבלת הודעות
            html = f"""
            <!DOCTYPE html>
            <html dir="rtl">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>הודעות שהתקבלו - מערכת גישור SMS</title>
                <style>
                    body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; }}
                    h1, h2 {{ text-align: center; }}
                    table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
                    th, td {{ padding: 8px; text-align: right; border-bottom: 1px solid #ddd; }}
                    th {{ background-color: #f2f2f2; }}
                    tr:hover {{ background-color: #f5f5f5; }}
                    tr.success {{ background-color: #d4edda; }}
                    tr.warning {{ background-color: #fff3cd; }}
                    tr.error {{ background-color: #f8d7da; }}
                    .timestamp {{ font-size: 0.8em; color: #666; text-align: center; margin-bottom: 20px; }}
                    .no-messages {{ text-align: center; margin-top: 30px; color: #666; }}
                    .header {{ display: flex; justify-content: space-between; align-items: center; }}
                    .stats {{ background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin-top: 20px; }}
                    .status-badge {{ display: inline-block; padding: 3px 6px; border-radius: 3px; font-size: 0.8em; }}
                    .status-success {{ background-color: #d4edda; color: #155724; }}
                    .status-warning {{ background-color: #fff3cd; color: #856404; }}
                    .status-error {{ background-color: #f8d7da; color: #721c24; }}
                </style>
            </head>
            <body>
                <div class="header">
                    <h1>מערכת גישור SMS - הודעות שהתקבלו</h1>
                </div>
                
                <div class="stats">
                    <h2>סטטיסטיקה</h2>
                    <p>סך הכל הודעות: <strong>{len(messages)}</strong></p>
                    <p>הודעות שטופלו: <strong>{len([m for m in messages if m['processed']])}</strong></p>
                    <p>הודעות בהמתנה: <strong>{len([m for m in messages if not m['processed']])}</strong></p>
                    <p>הודעות בתור: <strong>{message_queue.qsize()}</strong></p>
                </div>
                
                <div class="timestamp">עדכון אחרון: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</div>
                
                {'<table><tr><th>מזהה</th><th>שולח</th><th>נמען</th><th>הודעה</th><th>זמן קבלה</th><th>סטטוס</th><th>פרטים</th></tr>' if messages else '<div class="no-messages">לא נמצאו הודעות</div>'}
                
                {''.join([
                f"<tr class=\"{'success' if msg['processed'] else 'warning' if msg['process_attempts'] == 0 else 'error'}\"><td>{msg['id']}</td><td dir='ltr'>{msg['sender'] or 'לא ידוע'}</td><td dir='ltr'>{msg['receiver'] or 'לא ידוע'}</td><td>{msg['message'] or 'אין תוכן'}</td><td>{msg['received_at']}</td><td><span class=\"status-badge status-{'success' if msg['processed'] else 'warning' if msg['process_attempts'] == 0 else 'error'}\">{msg['processed'] and 'הושלם' or msg['process_attempts'] == 0 and 'בהמתנה' or 'נכשל'}</span></td><td>{f'ניסיונות: {msg[\"process_attempts\"]}<br>שגיאה: {msg[\"error_message\"]}' if msg['process_attempts'] > 0 and not msg['processed'] else ''}</td></tr>" 
                for msg in messages]) if messages else ''}
                
                {'</table>' if messages else ''}
                
                <script>
                    // רענון אוטומטי של הדף כל 30 שניות
                    setTimeout(() => location.reload(), 30000);
                </script>
            </body>
            </html>
            """
            
            self._send_response(200, 'text/html', html)
        elif path in ['/sms4free', '/sms', '/webhook', '/webhook/sms', '/webhook/sms4free']:
            # גם בקשות GET מקובלות לנתיבים אלה (לבדיקת תקינות)
            self._send_response(200, 'application/json', {
                "status": "ready",
                "message": "SMS webhook endpoint is valid and accessible",
                "timestamp": datetime.now().isoformat()
            })
        else:
            self._send_response(404, 'application/json', {
                "status": "error",
                "message": f"Endpoint {path} not found",
                "valid_endpoints": ["/", "/status", "/view", "/sms4free", "/sms", "/webhook/sms4free"],
                "timestamp": datetime.now().isoformat()
            })


def mark_message_processed(message_id, success=True, error_message=None):
    """מסמן הודעה כמעובדת"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    if success:
        cursor.execute(
            'UPDATE messages SET processed = 1, process_attempts = process_attempts + 1, last_attempt = ? WHERE id = ?',
            (datetime.now().isoformat(), message_id)
        )
    else:
        cursor.execute(
            'UPDATE messages SET process_attempts = process_attempts + 1, last_attempt = ?, error_message = ? WHERE id = ?',
            (datetime.now().isoformat(), error_message, message_id)
        )
    
    conn.commit()
    conn.close()


def forward_message_to_main_system(message_id):
    """מעביר הודעה למערכת העיקרית"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM messages WHERE id = ?', (message_id,))
    message = cursor.fetchone()
    conn.close()
    
    if not message:
        logger.error(f"לא נמצאה הודעה עם מזהה {message_id}")
        return False
    
    try:
        # הכנת הנתונים לשליחה למערכת העיקרית
        payload = {
            "phone_number": message['sender'],
            "message_content": message['message'],
            "source": "sms4free_bridge",
            "metadata": {
                "webhook_timestamp": message['received_at'],
                "message_id": message['id'],
                "raw_data": message['raw_data'],
                "receiver": message['receiver']
            }
        }
        
        headers = {}
        if MAIN_SYSTEM_API_KEY:
            headers['Authorization'] = f'Bearer {MAIN_SYSTEM_API_KEY}'
        
        logger.info(f"מעביר הודעה {message_id} למערכת העיקרית בכתובת {MAIN_SYSTEM_URL}")
        
        # שליחת הנתונים למערכת העיקרית
        response = requests.post(
            MAIN_SYSTEM_URL,
            json=payload,
            headers=headers,
            timeout=10  # שניות
        )
        
        if response.status_code == 200:
            logger.info(f"הודעה {message_id} הועברה בהצלחה, תגובה: {response.text[:100]}")
            mark_message_processed(message_id, True)
            return True
        else:
            error_msg = f"שגיאה בהעברת הודעה: קוד {response.status_code}, תגובה: {response.text[:100]}"
            logger.error(error_msg)
            mark_message_processed(message_id, False, error_msg)
            return False
            
    except Exception as e:
        error_msg = f"שגיאה בהעברת הודעה: {str(e)}"
        logger.error(error_msg, exc_info=True)
        mark_message_processed(message_id, False, error_msg)
        return False


def get_unprocessed_messages():
    """מחזיר הודעות שטרם עובדו או שהעיבוד שלהן נכשל"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # להוציא הודעות שעדיין לא עובדו או הודעות שהניסיון הקודם נכשל, ואין יותר מדי ניסיונות
    cursor.execute('''
        SELECT id FROM messages 
        WHERE (processed = 0 AND process_attempts < 5)
        ORDER BY id
    ''')
    
    messages = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return messages


def message_processor():
    """תהליך רקע שאחראי לעיבוד הודעות בתור"""
    logger.info("מעבד הודעות התחיל לפעול")
    
    while True:
        try:
            # ניסיון להוציא הודעה מהתור (חסימה עם timeout)
            try:
                message_id = message_queue.get(timeout=5)
                logger.debug(f"מעבד הודעה {message_id} מהתור")
                forward_message_to_main_system(message_id)
                message_queue.task_done()
            except:
                # אם התור ריק, יש לחפש הודעות לא מעובדות במסד הנתונים
                unprocessed = get_unprocessed_messages()
                if unprocessed:
                    for msg in unprocessed:
                        message_queue.put(msg['id'])
                        logger.debug(f"הוסיף הודעה {msg['id']} לתור מהמאגר")
        
        except Exception as e:
            logger.error(f"שגיאה במעבד ההודעות: {str(e)}", exc_info=True)
        
        # שהייה קצרה להקטנת העומס על המעבד
        time.sleep(0.1)


def run_server(host='0.0.0.0', port=DEFAULT_PORT):
    """מפעיל את השרת"""
    server_address = (host, port)
    httpd = HTTPServer(server_address, SMS4FreeWebhookHandler)
    
    logger.info(f"מפעיל שרת גישור SMS על {host}:{port}...")
    logger.info(f"נתיבים זמינים: /, /status, /view, /sms4free, /sms, /webhook/sms4free")
    logger.info(f"הודעות נשמרות ב: {DB_PATH}")
    logger.info(f"כתובת המערכת הראשית: {MAIN_SYSTEM_URL}")
    logger.info(f"יש API key למערכת הראשית: {bool(MAIN_SYSTEM_API_KEY)}")
    
    # הפעלת מעבד ההודעות ברקע
    processor_thread = threading.Thread(target=message_processor, daemon=True)
    processor_thread.start()
    logger.info("מעבד הודעות הופעל ברקע")
    
    print(f"\nשרת גישור SMS פועל על http://{host}:{port}/")
    print("לחץ Ctrl+C לסיום")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("השרת הופסק")
        print("\nשרת גישור SMS הופסק")
    
    httpd.server_close()


if __name__ == "__main__":
    # פרסר ארגומנטים
    parser = argparse.ArgumentParser(description="Enhanced SMS4FREE bridge server")
    parser.add_argument('--port', type=int, default=DEFAULT_PORT, help='Port to listen on')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to listen on')
    parser.add_argument('--url', type=str, default=None, help='URL of the main system')
    parser.add_argument('--api-key', type=str, default=None, help='API key for the main system')
    
    args = parser.parse_args()
    
    # הגדרת המשתנים מהארגומנטים
    if args.url:
        MAIN_SYSTEM_URL = args.url
    if args.api_key:
        MAIN_SYSTEM_API_KEY = args.api_key
    
    # הפעלת השרת
    run_server(args.host, args.port)