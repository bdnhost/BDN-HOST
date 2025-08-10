#!/usr/bin/env python3
"""
Test script to verify Telegram bot functionality
"""
import os
import requests
import json

def test_bot():
    token = os.getenv('TELEGRAM_BOT_TOKEN')
    if not token:
        print("❌ No bot token found")
        return
    
    print("🤖 Testing Telegram Bot...")
    
    # Test bot info
    try:
        url = f"https://api.telegram.org/bot{token}/getMe"
        response = requests.get(url)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('ok'):
                bot_info = data['result']
                print(f"✅ Bot active: @{bot_info['username']}")
                print(f"   Name: {bot_info['first_name']}")
                print(f"   ID: {bot_info['id']}")
                
                # Test webhook status
                webhook_url = f"https://api.telegram.org/bot{token}/getWebhookInfo"
                webhook_response = requests.get(webhook_url)
                
                if webhook_response.status_code == 200:
                    webhook_data = webhook_response.json()
                    if webhook_data.get('ok'):
                        webhook_info = webhook_data['result']
                        if webhook_info.get('url'):
                            print(f"🌐 Webhook: {webhook_info['url']}")
                        else:
                            print("🤖 Polling mode (no webhook)")
                
                print("\n📋 Bot ready to receive messages!")
                print("   Send /start to your bot to test it")
                
            else:
                print(f"❌ Bot API error: {data.get('description', 'Unknown error')}")
        else:
            print(f"❌ HTTP error: {response.status_code}")
    
    except Exception as e:
        print(f"❌ Error testing bot: {e}")

if __name__ == "__main__":
    test_bot()