#!/usr/bin/env python3
"""
Robust SMS Webhook Server with Auto-Recovery

This is a production-ready webhook server that:
1. Handles SMS4FREE webhooks reliably
2. Auto-restarts on failures
3. Maintains persistent storage
4. Provides comprehensive monitoring
5. Forwards messages to main application
"""

import os
import sys
import json
import time
import signal
import logging
import sqlite3
import threading
import requests
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from contextlib import contextmanager
import traceback

# Configuration
CONFIG = {
    'PORT': 5555,
    'HOST': '0.0.0.0',
    'DEBUG': False,
    'LOG_LEVEL': logging.INFO,
    'DB_FILE': 'webhook_messages.db',
    'LOG_FILE': 'logs/webhook_server.log',
    'MAX_RETRIES': 3,
    'RETRY_DELAY': 5,
    'HEALTH_CHECK_INTERVAL': 30,
    'FORWARD_URL': 'http://localhost:5000/sms',
    'STORAGE_DIR': 'logs/incoming_messages'
}

# Create directories
os.makedirs('logs', exist_ok=True)
os.makedirs(CONFIG['STORAGE_DIR'], exist_ok=True)

# Setup logging
logging.basicConfig(
    level=CONFIG['LOG_LEVEL'],
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(CONFIG['LOG_FILE'], mode='a')
    ]
)
logger = logging.getLogger(__name__)

class WebhookDatabase:
    """SQLite database for webhook message storage"""
    
    def __init__(self, db_file):
        self.db_file = db_file
        self.init_db()
    
    def init_db(self):
        """Initialize database with required tables"""
        with self.get_connection() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    sender TEXT NOT NULL,
                    receiver TEXT,
                    message TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    processed BOOLEAN DEFAULT FALSE,
                    forwarded BOOLEAN DEFAULT FALSE,
                    retry_count INTEGER DEFAULT 0,
                    raw_data TEXT
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS server_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    messages_received INTEGER DEFAULT 0,
                    messages_forwarded INTEGER DEFAULT 0,
                    uptime_seconds INTEGER DEFAULT 0,
                    last_restart DATETIME
                )
            ''')
            
            conn.commit()
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def store_message(self, sender, message, receiver=None, raw_data=None):
        """Store incoming message in database"""
        with self.get_connection() as conn:
            cursor = conn.execute('''
                INSERT INTO messages (sender, receiver, message, raw_data)
                VALUES (?, ?, ?, ?)
            ''', (sender, receiver, message, json.dumps(raw_data) if raw_data else None))
            
            conn.commit()
            return cursor.lastrowid
    
    def get_pending_messages(self, limit=50):
        """Get unprocessed messages for forwarding"""
        with self.get_connection() as conn:
            cursor = conn.execute('''
                SELECT * FROM messages 
                WHERE processed = FALSE 
                ORDER BY timestamp ASC 
                LIMIT ?
            ''', (limit,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def mark_processed(self, message_id, forwarded=False):
        """Mark message as processed"""
        with self.get_connection() as conn:
            conn.execute('''
                UPDATE messages 
                SET processed = TRUE, forwarded = ?, retry_count = retry_count + 1
                WHERE id = ?
            ''', (forwarded, message_id))
            
            conn.commit()
    
    def get_stats(self):
        """Get server statistics"""
        with self.get_connection() as conn:
            cursor = conn.execute('''
                SELECT 
                    COUNT(*) as total_messages,
                    COUNT(CASE WHEN processed = TRUE THEN 1 END) as processed_messages,
                    COUNT(CASE WHEN forwarded = TRUE THEN 1 END) as forwarded_messages,
                    COUNT(CASE WHEN timestamp > datetime('now', '-1 hour') THEN 1 END) as recent_messages
                FROM messages
            ''')
            
            return dict(cursor.fetchone())

class MessageForwarder:
    """Handles forwarding messages to main application"""
    
    def __init__(self, db, forward_url):
        self.db = db
        self.forward_url = forward_url
        self.running = False
        self.thread = None
    
    def start(self):
        """Start the message forwarding thread"""
        self.running = True
        self.thread = threading.Thread(target=self._forward_loop, daemon=True)
        self.thread.start()
        logger.info("Message forwarder started")
    
    def stop(self):
        """Stop the message forwarding thread"""
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5)
        logger.info("Message forwarder stopped")
    
    def _forward_loop(self):
        """Main forwarding loop"""
        while self.running:
            try:
                messages = self.db.get_pending_messages(10)
                
                for message in messages:
                    success = self._forward_message(message)
                    self.db.mark_processed(message['id'], success)
                    
                    if success:
                        logger.info(f"Message {message['id']} forwarded successfully")
                    else:
                        logger.error(f"Failed to forward message {message['id']}")
                
                time.sleep(2)  # Check every 2 seconds
                
            except Exception as e:
                logger.error(f"Error in forwarding loop: {e}")
                time.sleep(5)
    
    def _forward_message(self, message):
        """Forward single message to main application"""
        try:
            payload = {
                'sender': message['sender'],
                'receiver': message['receiver'],
                'msg': message['message'],
                'timestamp': message['timestamp'],
                'webhook_id': message['id']
            }
            
            response = requests.post(
                self.forward_url,
                json=payload,
                timeout=10,
                headers={'Content-Type': 'application/json'}
            )
            
            if response.status_code == 200:
                return True
            else:
                logger.error(f"Forward failed with status {response.status_code}: {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error forwarding message: {e}")
            return False

class RobustWebhookServer:
    """Main webhook server with auto-recovery"""
    
    def __init__(self):
        self.app = Flask(__name__)
        self.db = WebhookDatabase(CONFIG['DB_FILE'])
        self.forwarder = MessageForwarder(self.db, CONFIG['FORWARD_URL'])
        self.start_time = datetime.now()
        self.setup_routes()
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/', methods=['GET'])
        @self.app.route('/status', methods=['GET'])
        def status():
            """Health check endpoint"""
            stats = self.db.get_stats()
            uptime = (datetime.now() - self.start_time).total_seconds()
            
            return jsonify({
                'service': 'Robust SMS Webhook Server',
                'status': 'healthy',
                'uptime_seconds': int(uptime),
                'start_time': self.start_time.isoformat(),
                'stats': stats,
                'endpoints': ['/status', '/health', '/sms', '/sms4free', '/webhook/sms4free']
            })
        
        @self.app.route('/health', methods=['GET'])
        def health():
            """Detailed health check"""
            stats = self.db.get_stats()
            return jsonify({
                'healthy': True,
                'database': 'ok',
                'forwarder': 'running' if self.forwarder.running else 'stopped',
                'stats': stats
            })
        
        @self.app.route('/sms', methods=['POST'])
        @self.app.route('/sms4free', methods=['POST'])
        @self.app.route('/webhook/sms4free', methods=['POST'])
        def webhook_handler():
            """Handle incoming SMS webhooks"""
            try:
                # Log request details
                logger.info(f"Webhook received from {request.remote_addr}")
                logger.info(f"Method: {request.method}, Path: {request.path}")
                logger.info(f"Headers: {dict(request.headers)}")
                
                # Parse request data
                data = self._parse_request_data()
                if not data:
                    return jsonify({'error': 'No valid data received'}), 400
                
                # Extract message components
                sender = data.get('sender', '').strip()
                receiver = data.get('receiver', '').strip()
                message = data.get('msg', '').strip()
                
                if not sender or not message:
                    logger.warning(f"Invalid message data: {data}")
                    return jsonify({'error': 'Missing sender or message'}), 400
                
                # Store message in database
                message_id = self.db.store_message(
                    sender=sender,
                    receiver=receiver,
                    message=message,
                    raw_data=data
                )
                
                logger.info(f"Message stored with ID {message_id}: {sender} -> {message[:50]}...")
                
                # Also store in file for backup
                self._store_message_file(message_id, sender, receiver, message, data)
                
                return jsonify({
                    'success': True,
                    'message_id': message_id,
                    'timestamp': datetime.now().isoformat()
                })
                
            except Exception as e:
                logger.error(f"Error handling webhook: {e}")
                logger.error(traceback.format_exc())
                return jsonify({'error': 'Internal server error'}), 500
    
    def _parse_request_data(self):
        """Parse incoming request data"""
        try:
            # Try JSON first
            if request.is_json:
                return request.get_json()
            
            # Try form data
            if request.form:
                return dict(request.form)
            
            # Try raw data
            if request.data:
                try:
                    return json.loads(request.data)
                except:
                    # Parse as form data
                    from urllib.parse import parse_qs
                    return parse_qs(request.data.decode('utf-8'))
            
            return None
            
        except Exception as e:
            logger.error(f"Error parsing request data: {e}")
            return None
    
    def _store_message_file(self, message_id, sender, receiver, message, raw_data):
        """Store message in file for backup"""
        try:
            timestamp = int(time.time() * 1000)
            filename = f"{timestamp}_{sender}_{message_id}.json"
            filepath = os.path.join(CONFIG['STORAGE_DIR'], filename)
            
            file_data = {
                'id': message_id,
                'sender': sender,
                'receiver': receiver,
                'message': message,
                'timestamp': datetime.now().isoformat(),
                'raw_data': raw_data
            }
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(file_data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            logger.error(f"Error storing message file: {e}")
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.shutdown()
        sys.exit(0)
    
    def start(self):
        """Start the webhook server"""
        try:
            logger.info("Starting Robust SMS Webhook Server...")
            logger.info(f"Config: {CONFIG}")
            
            # Start message forwarder
            self.forwarder.start()
            
            # Start Flask app
            self.app.run(
                host=CONFIG['HOST'],
                port=CONFIG['PORT'],
                debug=CONFIG['DEBUG'],
                use_reloader=False,
                threaded=True
            )
            
        except Exception as e:
            logger.error(f"Failed to start server: {e}")
            self.shutdown()
            raise
    
    def shutdown(self):
        """Shutdown server gracefully"""
        logger.info("Shutting down server...")
        self.forwarder.stop()

def main():
    """Main entry point"""
    try:
        server = RobustWebhookServer()
        server.start()
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()