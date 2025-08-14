#!/usr/bin/env python3
"""
Check Telegram Bot Status and Commands
"""

import os
import requests
import json

def check_bot_status():
    """Check if the Telegram bot is working"""
    
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        print("❌ TELEGRAM_BOT_TOKEN not found")
        return False
    
    print(f"🤖 Checking bot status...")
    print(f"🔑 Token: {token[:10]}...{token[-10:]}")
    
    try:
        # Check bot info
        response = requests.get(f"https://api.telegram.org/bot{token}/getMe", timeout=10)
        
        if response.status_code == 200:
            bot_info = response.json()
            if bot_info['ok']:
                bot_data = bot_info['result']
                print(f"✅ Bot is active!")
                print(f"📱 Bot name: @{bot_data['username']}")
                print(f"🏷️  Bot display name: {bot_data['first_name']}")
                print(f"🆔 Bot ID: {bot_data['id']}")
                
                # Check bot commands
                cmd_response = requests.get(f"https://api.telegram.org/bot{token}/getMyCommands", timeout=10)
                if cmd_response.status_code == 200:
                    cmd_data = cmd_response.json()
                    if cmd_data['ok'] and cmd_data['result']:
                        print(f"\n📋 Bot Commands ({len(cmd_data['result'])}):")
                        for cmd in cmd_data['result']:
                            print(f"   /{cmd['command']} - {cmd['description']}")
                    else:
                        print("⚠️  No commands set")
                
                return True
            else:
                print(f"❌ Bot API error: {bot_info.get('description', 'Unknown error')}")
                return False
        else:
            print(f"❌ HTTP error: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Connection error: {e}")
        return False

def test_bot_webhook():
    """Test if bot receives webhook updates"""
    
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        return False
    
    try:
        # Get webhook info
        response = requests.get(f"https://api.telegram.org/bot{token}/getWebhookInfo", timeout=10)
        
        if response.status_code == 200:
            webhook_info = response.json()
            if webhook_info['ok']:
                webhook_data = webhook_info['result']
                print(f"\n🔗 Webhook Status:")
                print(f"   URL: {webhook_data.get('url', 'Not set (using polling)')}")
                print(f"   Pending updates: {webhook_data.get('pending_update_count', 0)}")
                print(f"   Last error: {webhook_data.get('last_error_message', 'None')}")
                return True
        
        return False
        
    except Exception as e:
        print(f"❌ Webhook check error: {e}")
        return False

if __name__ == "__main__":
    print("🤖 SMS Telegram Bot Status Check")
    print("=" * 40)
    
    bot_ok = check_bot_status()
    webhook_ok = test_bot_webhook()
    
    print("\n" + "=" * 40)
    if bot_ok:
        print("✅ Bot is ready to receive commands!")
        print("\n💡 Try sending /start to the bot in Telegram:")
        print("   https://t.me/SMSKOBIBOT")
    else:
        print("❌ Bot has issues - check token and network")