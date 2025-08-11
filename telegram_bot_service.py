#!/usr/bin/env python3
"""
Telegram Bot Service with Auto-Restart
שירות בוט טלגרם עם הפעלה מחדש אוטומטית
"""

import os
import sys
import time
import subprocess
import signal
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('telegram_service.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class TelegramBotService:
    def __init__(self):
        self.bot_process = None
        self.running = True
        self.restart_delay = 5  # seconds
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self.stop_service)
        signal.signal(signal.SIGTERM, self.stop_service)
        
        logger.info("🚀 Telegram Bot Service initialized")
    
    def stop_service(self, signum=None, frame=None):
        logger.info("🛑 Stopping Telegram Bot Service...")
        self.running = False
        if self.bot_process:
            self.bot_process.terminate()
            self.bot_process.wait()
        logger.info("✅ Service stopped")
        sys.exit(0)
    
    def start_bot(self):
        """Start the telegram bot process"""
        try:
            # Use stable_telegram_bot.py as it's more robust
            self.bot_process = subprocess.Popen(
                [sys.executable, 'stable_telegram_bot.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=os.getcwd()
            )
            logger.info(f"✅ Started bot process with PID: {self.bot_process.pid}")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to start bot: {str(e)}")
            return False
    
    def is_bot_running(self):
        """Check if bot process is still running"""
        if not self.bot_process:
            return False
        
        poll_result = self.bot_process.poll()
        return poll_result is None
    
    def run(self):
        """Main service loop"""
        logger.info("🔄 Starting Telegram Bot Service...")
        
        while self.running:
            try:
                if not self.is_bot_running():
                    logger.info("📱 Bot not running, starting...")
                    if self.start_bot():
                        logger.info("✅ Bot started successfully")
                    else:
                        logger.error("❌ Failed to start bot, retrying...")
                        time.sleep(self.restart_delay)
                        continue
                
                # Wait a bit before checking again
                time.sleep(10)
                
                # Check if bot is still healthy
                if self.is_bot_running():
                    logger.debug("🟢 Bot process is healthy")
                else:
                    logger.warning("⚠️  Bot process died, will restart")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"❌ Service error: {str(e)}")
                time.sleep(self.restart_delay)
        
        logger.info("🛑 Service loop ended")

if __name__ == '__main__':
    try:
        service = TelegramBotService()
        service.run()
    except Exception as e:
        logger.error(f"💥 Fatal service error: {str(e)}")
        sys.exit(1)