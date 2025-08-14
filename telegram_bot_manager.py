#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Telegram Bot Manager - Manages the lifecycle of the enhanced Telegram bot
"""

import logging
import threading
import time
import signal
import sys
from typing import Optional

logger = logging.getLogger(__name__)

# Global bot manager instance
_bot_manager = None
_bot_thread: Optional[threading.Thread] = None
_running = False

def stop_all_telegram_bots():
    """Stop all running Telegram bot instances"""
    global _running, _bot_thread, _bot_manager
    
    logger.info("🛑 Stopping all Telegram bot instances...")
    
    try:
        # Stop the enhanced bot
        if _bot_manager:
            from telegram_bot_fixed import stop_bot
            stop_bot()
            _bot_manager = None
            logger.info("✅ Enhanced bot stopped")
        
        # Stop thread
        _running = False
        if _bot_thread and _bot_thread.is_alive():
            logger.info("⏳ Waiting for bot thread to stop...")
            _bot_thread.join(timeout=5)
            if _bot_thread.is_alive():
                logger.warning("⚠️ Bot thread did not stop gracefully")
            else:
                logger.info("✅ Bot thread stopped")
        
        # Kill any other telegram processes
        import subprocess
        try:
            subprocess.run(["pkill", "-f", "telegram_bot"], check=False)
            subprocess.run(["pkill", "-f", "python.*telegram"], check=False)
            logger.info("✅ Killed any remaining telegram processes")
        except Exception as e:
            logger.debug(f"Process kill attempt: {e}")
        
        time.sleep(2)  # Give time for cleanup
        logger.info("🔄 All Telegram bots stopped successfully")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error stopping bots: {e}")
        return False

def start_enhanced_telegram_bot():
    """Start the enhanced Telegram bot in a managed thread"""
    global _bot_manager, _bot_thread, _running
    
    try:
        # Stop any existing bots first
        stop_all_telegram_bots()
        
        logger.info("🚀 Starting enhanced Telegram bot...")
        
        # Import and create the enhanced bot
        from telegram_bot_fixed import create_bot, run_bot_in_thread
        
        _bot_manager = create_bot()
        if not _bot_manager:
            logger.error("❌ Failed to create enhanced bot instance")
            return False
        
        # Start the bot in a managed thread
        if run_bot_in_thread():
            _running = True
            logger.info("✅ Enhanced Telegram bot started successfully")
            logger.info("📱 Bot is ready to receive commands!")
            return True
        else:
            logger.error("❌ Failed to start enhanced bot thread")
            return False
            
    except Exception as e:
        logger.error(f"❌ Failed to start enhanced Telegram bot: {e}")
        import traceback
        logger.debug(traceback.format_exc())
        return False

def get_bot_status():
    """Get current bot status"""
    global _running, _bot_thread, _bot_manager
    
    status = {
        'running': _running,
        'bot_instance': _bot_manager is not None,
        'thread_alive': _bot_thread.is_alive() if _bot_thread else False,
        'thread_name': _bot_thread.name if _bot_thread else None
    }
    
    return status

def restart_telegram_bot():
    """Restart the Telegram bot"""
    logger.info("🔄 Restarting Telegram bot...")
    
    if stop_all_telegram_bots():
        time.sleep(3)  # Wait for complete shutdown
        return start_enhanced_telegram_bot()
    else:
        logger.error("❌ Failed to stop existing bots for restart")
        return False

# Signal handlers for graceful shutdown
def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info(f"📡 Received signal {signum}, shutting down Telegram bot...")
    stop_all_telegram_bots()
    sys.exit(0)

# Register signal handlers
signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

if __name__ == "__main__":
    # Direct execution for testing
    print("🤖 Telegram Bot Manager")
    print("=" * 40)
    
    if start_enhanced_telegram_bot():
        print("✅ Bot started successfully!")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n🛑 Stopping bot...")
            stop_all_telegram_bots()
    else:
        print("❌ Failed to start bot!")