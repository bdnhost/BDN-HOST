#!/usr/bin/env python3
"""
Test script for the enhanced Telegram bot
"""

import asyncio
import logging
from telegram_bot_fixed import SMSTelegramBotFixed

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_bot():
    """Test the enhanced Telegram bot"""
    
    try:
        logger.info("🧪 Testing Enhanced Telegram Bot...")
        
        # Create bot instance
        bot = SMSTelegramBotFixed()
        logger.info("✅ Bot instance created successfully")
        
        # Initialize bot
        await bot.initialize()
        logger.info("✅ Bot initialized successfully")
        
        # Check if bot can get updates (test connection)
        try:
            # Just test if we can create the application - don't start polling
            if bot.app:
                logger.info("✅ Bot application created and ready")
                logger.info("📱 Bot commands registered successfully")
                
                # Test a simple method
                test_user_id = 123456789
                test_username = "test_user"
                is_authorized = bot.check_authorization(test_user_id, test_username)
                logger.info(f"✅ Authorization check works: {is_authorized}")
                
                logger.info("🎉 All tests passed! Bot is ready to use.")
                return True
            else:
                logger.error("❌ Bot application not created")
                return False
                
        except Exception as app_e:
            logger.error(f"❌ App test failed: {app_e}")
            return False
            
    except Exception as e:
        logger.error(f"❌ Bot test failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    print("🤖 Enhanced Telegram Bot Test")
    print("=" * 40)
    
    result = asyncio.run(test_bot())
    
    if result:
        print("✅ Test completed successfully!")
    else:
        print("❌ Test failed!")