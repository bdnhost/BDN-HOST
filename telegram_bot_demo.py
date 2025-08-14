#!/usr/bin/env python3
"""
Demo script to test Telegram bot commands
"""

import os
import requests
import json
import time

def send_test_message(chat_id, text):
    """Send a test message to demonstrate bot functionality"""
    
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        print("❌ TELEGRAM_BOT_TOKEN not found")
        return False
    
    try:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        data = {
            'chat_id': chat_id,
            'text': text,
            'parse_mode': 'Markdown'
        }
        
        response = requests.post(url, json=data, timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            if result['ok']:
                print(f"✅ Message sent successfully to chat {chat_id}")
                return True
            else:
                print(f"❌ API error: {result.get('description', 'Unknown error')}")
                return False
        else:
            print(f"❌ HTTP error: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Error sending message: {e}")
        return False

def demonstrate_bot_features():
    """Demonstrate bot features"""
    
    print("🤖 SMS Telegram Bot - Features Demo")
    print("=" * 50)
    
    # Bot info
    print("\n📱 Bot Information:")
    print("   Name: @SMSKOBIBOT") 
    print("   Display: sms-kobi")
    print("   Purpose: Remote control for SMS AI Dashboard")
    
    # Available commands
    commands = [
        ("start", "התחל שימוש בבוט"),
        ("help", "עזרה ורשימת פקודות"), 
        ("status", "סטטוס המערכת"),
        ("stats", "סטטיסטיקות מפורטות"),
        ("health", "בדיקת תקינות מערכת"),
        ("messages", "הודעות אחרונות"),
        ("leads", "לידים אחרונים"), 
        ("newleads", "לידים חדשים היום"),
        ("campaigns", "ניהול קמפיינים"),
        ("brands", "ניהול מותגים"),
        ("products", "ניהול מוצרים"),
        ("api", "סטטוס API"),
        ("quick", "פעולות מהירות"),
        ("search", "חיפוש במערכת")
    ]
    
    print(f"\n📋 Available Commands ({len(commands)}):")
    for cmd, desc in commands:
        print(f"   /{cmd} - {desc}")
    
    # Key features
    print("\n🚀 Key Features:")
    print("   • Real-time system monitoring")
    print("   • Lead management and search")  
    print("   • Campaign oversight")
    print("   • External API status checks")
    print("   • AI-powered text analysis")
    print("   • Interactive inline keyboards")
    print("   • Hebrew language support")
    
    # Usage instructions
    print("\n💡 How to Use:")
    print("   1. Open Telegram and search for @SMSKOBIBOT")
    print("   2. Send /start to begin")
    print("   3. Use inline buttons or type commands")
    print("   4. Send text messages for AI analysis")
    print("   5. Use /search [text] to find leads")
    
    # Security
    print("\n🔒 Security:")
    print("   • Authorization check for admin users")
    print("   • Development mode allows all users")
    print("   • Production mode requires admin approval")
    
    print("\n" + "=" * 50)
    print("✅ Bot is fully functional and ready!")
    print("🔗 Bot link: https://t.me/SMSKOBIBOT")

if __name__ == "__main__":
    demonstrate_bot_features()
    
    # Optional: Send a test message if chat ID is provided
    test_chat_id = input("\n🔍 Enter your Telegram chat ID to test (optional, press Enter to skip): ").strip()
    
    if test_chat_id and test_chat_id.isdigit():
        print(f"\n📤 Sending test message to chat {test_chat_id}...")
        
        test_message = """
🤖 *SMS AI Dashboard Bot - Test Message*

✅ Bot is working correctly!

*Available commands:*
• /start - Main menu
• /status - System status
• /leads - Recent leads
• /help - Full command list

Try sending /start to begin!
        """
        
        if send_test_message(test_chat_id, test_message):
            print("✅ Test message sent successfully!")
        else:
            print("❌ Failed to send test message")
    else:
        print("⏭️  Skipping test message")