#!/usr/bin/env python3
"""
מערכת טיפול עצמאי בהודעות SMS ברקע
Background SMS Message Handler System

מערכת זו פועלת באופן עצמאי ורציף, מעבדת הודעות SMS נכנסות ומגיבה
אוטומטית גם כאשר האפליקציה הראשית לא פועלת בדפדפן.

The system runs continuously and independently, processing incoming SMS messages
and responding automatically even when the main application is not running in browser.
"""

import os
import sys
import time
import logging
import threading
from datetime import datetime, timezone
from typing import Dict, Any, Optional
import asyncio
import signal
import json
from pathlib import Path

# Import Flask app components
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from app import app, db
    from models import Message, PhoneNumber, Thread, Lead, Customer
    print("✅ Flask components imported successfully")
    
    try:
        from services.enhanced_llm_service import EnhancedLLMService
        print("✅ LLM service imported")
    except ImportError:
        print("⚠️ LLM service not available, will use basic response")
        EnhancedLLMService = None
    
    try:
        from services.sms_service import send_sms
        print("✅ SMS service imported")
    except ImportError:
        print("⚠️ SMS service not available")
        def send_sms(*args, **kwargs):
            return {'success': False, 'error': 'SMS service not available'}
    
    try:
        from services.notification_service import notify_sms_received, notify_auto_response_sent
        print("✅ Notification service imported")
    except ImportError:
        print("⚠️ Notification service not available")
        def notify_sms_received(*args, **kwargs): pass
        def notify_auto_response_sent(*args, **kwargs): pass
    
    try:
        from services.ai_provider_manager import AIProviderManager
        print("✅ AI provider manager imported")
    except ImportError:
        print("⚠️ AI provider manager not available")
        AIProviderManager = None
        
except ImportError as e:
    print(f"❌ Critical import error: {e}")
    sys.exit(1)

# Configure logging for background service
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/background_handler.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger('background_handler')

class BackgroundMessageHandler:
    """מחלקה לטיפול עצמאי בהודעות SMS ברקע"""
    
    def __init__(self):
        self.running = False
        self.llm_service = None
        self.ai_provider = None
        self.last_check = datetime.now(timezone.utc)
        logger.info("🚀 Background Message Handler initialized")
        
    def initialize_services(self):
        """אתחול שירותי AI ו-LLM"""
        try:
            with app.app_context():
                self.llm_service = EnhancedLLMService()
                self.ai_provider = AIProviderManager()
                logger.info("✅ AI services initialized successfully")
                return True
        except Exception as e:
            logger.error(f"❌ Failed to initialize AI services: {e}")
            return False
    
    def check_unprocessed_messages(self) -> int:
        """בדיקה והחזרת מספר ההודעות שלא טופלו"""
        try:
            with app.app_context():
                # חיפוש הודעות שלא טופלו (ללא תגובה אוטומטית)
                unprocessed = db.session.query(Message).filter(
                    Message.created_at > self.last_check,
                    Message.direction == 'inbound',
                    Message.auto_reply_sent == False
                ).count()
                
                return unprocessed
        except Exception as e:
            logger.error(f"❌ Error checking unprocessed messages: {e}")
            return 0
    
    def process_unprocessed_messages(self):
        """עיבוד הודעות שלא טופלו"""
        try:
            with app.app_context():
                # קבלת הודעות שלא טופלו
                messages = db.session.query(Message).filter(
                    Message.created_at > self.last_check,
                    Message.direction == 'inbound',
                    Message.auto_reply_sent == False
                ).order_by(Message.created_at.asc()).limit(10).all()
                
                if not messages:
                    return 0
                
                processed_count = 0
                for message in messages:
                    if self.process_single_message(message):
                        processed_count += 1
                
                # עדכון זמן הבדיקה האחרונה
                self.last_check = datetime.now(timezone.utc)
                
                logger.info(f"✅ Processed {processed_count} unprocessed messages")
                return processed_count
                
        except Exception as e:
            logger.error(f"❌ Error processing unprocessed messages: {e}")
            return 0
    
    def process_single_message(self, message: Message) -> bool:
        """עיבוד הודעה בודדת"""
        try:
            with app.app_context():
                # קבלת מידע על השולח
                phone_number = db.session.get(PhoneNumber, message.phone_number_id)
                if not phone_number:
                    logger.warning(f"⚠️ Phone number not found for message {message.id}")
                    return False
                
                # יצירת תגובה אוטומטית באמצעות AI
                ai_response = self.generate_ai_response(message, phone_number)
                
                if ai_response:
                    # שליחת התגובה
                    success = self.send_auto_response(phone_number.number, ai_response, message)
                    
                    if success:
                        # סימון ההודעה כטופלה
                        message.auto_reply_sent = True
                        message.updated_at = datetime.now(timezone.utc)
                        db.session.commit()
                        
                        logger.info(f"✅ Auto-response sent for message {message.id}")
                        return True
                
                return False
                
        except Exception as e:
            logger.error(f"❌ Error processing message {message.id}: {e}")
            return False
    
    def generate_ai_response(self, message: Message, phone_number: PhoneNumber) -> Optional[str]:
        """יצירת תגובה אוטומטית באמצעות AI"""
        try:
            if not self.llm_service:
                return None
                
            # יצירת הקשר להודעה
            context = {
                'message_content': message.content,
                'phone_number': phone_number.number,
                'timestamp': message.created_at.isoformat(),
                'is_background_processing': True
            }
            
            # קבלת תגובה מ-AI
            response = self.llm_service.analyze_and_respond(
                message_content=message.content,
                phone_number=phone_number.number,
                context=context
            )
            
            if response and response.get('auto_response'):
                return response['auto_response']
            
            return None
            
        except Exception as e:
            logger.error(f"❌ Error generating AI response: {e}")
            return None
    
    def send_auto_response(self, phone_number: str, response_text: str, original_message: Message) -> bool:
        """שליחת תגובה אוטומטית"""
        try:
            # שליחת ההודעה
            sms_result = send_sms(phone_number, response_text, source="background_auto")
            
            if sms_result.get('success'):
                # שמירת התגובה במסד הנתונים
                with app.app_context():
                    response_message = Message(
                        phone_number_id=original_message.phone_number_id,
                        thread_id=original_message.thread_id,
                        content=response_text,
                        direction='outbound',
                        status='sent',
                        created_at=datetime.now(timezone.utc),
                        auto_reply_sent=True
                    )
                    
                    db.session.add(response_message)
                    db.session.commit()
                    
                    # שליחת התראה
                    try:
                        notify_auto_response_sent(phone_number, response_text)
                    except Exception as e:
                        logger.warning(f"⚠️ Failed to send notification: {e}")
                
                logger.info(f"✅ Auto-response sent to {phone_number}")
                return True
            else:
                logger.error(f"❌ Failed to send SMS to {phone_number}: {sms_result}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error sending auto-response: {e}")
            return False
    
    def health_check(self):
        """בדיקת תקינות המערכת"""
        try:
            with app.app_context():
                # בדיקת חיבור למסד נתונים
                db.session.execute("SELECT 1")
                
                # בדיקת שירותי AI
                if not self.llm_service or not self.ai_provider:
                    self.initialize_services()
                
                logger.info("✅ Background handler health check passed")
                return True
                
        except Exception as e:
            logger.error(f"❌ Health check failed: {e}")
            return False
    
    def start_monitoring(self):
        """התחלת מעקב רציף אחר הודעות"""
        self.running = True
        logger.info("🚀 Starting background message monitoring...")
        
        # אתחול שירותים
        if not self.initialize_services():
            logger.error("❌ Failed to initialize services, exiting")
            return
        
        # מעקב רציף ללא תלות בחבילות חיצוניות
        last_health_check = time.time()
        
        try:
            while self.running:
                current_time = time.time()
                
                # עיבוד הודעות כל 30 שניות
                self.process_unprocessed_messages()
                
                # בדיקת תקינות כל 5 דקות
                if current_time - last_health_check > 300:  # 5 minutes
                    self.health_check()
                    last_health_check = current_time
                
                time.sleep(30)  # המתנה של 30 שניות בין בדיקות
                
        except KeyboardInterrupt:
            logger.info("🛑 Received interrupt signal")
        except Exception as e:
            logger.error(f"❌ Monitoring error: {e}")
        finally:
            self.stop_monitoring()
    
    def stop_monitoring(self):
        """עצירת המעקב"""
        self.running = False
        logger.info("🛑 Background message monitoring stopped")

def signal_handler(signum, frame):
    """טיפול בסיגנלי עצירה"""
    logger.info(f"🛑 Received signal {signum}, shutting down gracefully...")
    global handler
    if handler:
        handler.stop_monitoring()
    sys.exit(0)

def main():
    """פונקציה ראשית"""
    global handler
    
    # רישום מטפלי סיגנלים
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    logger.info("🚀 Starting Background Message Handler...")
    
    # יצירת תיקיית לוגים
    Path("logs").mkdir(exist_ok=True)
    
    # התחלת המטפל
    handler = BackgroundMessageHandler()
    handler.start_monitoring()

if __name__ == "__main__":
    handler = None
    main()