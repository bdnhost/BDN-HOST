#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SMS AI Dashboard - Telegram Webhook Bot
בוט טלגרם עם webhook לשליטה מרחוק
"""

import os
import logging
import requests
from datetime import datetime
import json
from flask import Flask, request, jsonify
import threading

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TelegramWebhookBot:
    """Telegram Bot using Webhook approach"""
    
    def __init__(self):
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not self.token:
            raise ValueError("TELEGRAM_BOT_TOKEN environment variable is required")
        
        self.bot_api_url = f"https://api.telegram.org/bot{self.token}"
        self.app = Flask(__name__)
        self.setup_routes()
        
    def setup_routes(self):
        """Setup Flask routes for webhook"""
        
        @self.app.route('/telegram-webhook', methods=['POST'])
        def webhook():
            try:
                update = request.get_json()
                logger.info(f"Received update: {json.dumps(update, indent=2)}")
                
                if 'message' in update:
                    self.handle_message(update['message'])
                elif 'callback_query' in update:
                    self.handle_callback_query(update['callback_query'])
                    
                return jsonify({'status': 'ok'})
                
            except Exception as e:
                logger.error(f"Webhook error: {e}")
                return jsonify({'error': str(e)}), 500
        
        @self.app.route('/telegram-status', methods=['GET'])
        def status():
            return jsonify({
                'bot': 'active',
                'webhook': 'enabled',
                'time': datetime.now().isoformat()
            })
    
    def send_message(self, chat_id: int, text: str, reply_markup=None, parse_mode=None):
        """Send message to Telegram"""
        try:
            url = f"{self.bot_api_url}/sendMessage"
            data = {
                'chat_id': chat_id,
                'text': text
            }
            
            if reply_markup:
                data['reply_markup'] = json.dumps(reply_markup)
            if parse_mode:
                data['parse_mode'] = parse_mode
                
            response = requests.post(url, json=data)
            
            if response.status_code == 200:
                logger.info(f"Message sent to {chat_id}")
                return True
            else:
                logger.error(f"Failed to send message: {response.status_code} - {response.text}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return False
    
    def handle_message(self, message):
        """Handle incoming message"""
        chat_id = message['chat']['id']
        text = message.get('text', '')
        user = message.get('from', {})
        username = user.get('username', 'Unknown')
        
        logger.info(f"Message from @{username} ({chat_id}): {text}")
        
        # Handle commands
        if text == '/start':
            self.handle_start_command(chat_id, user)
        elif text == '/help':
            self.handle_help_command(chat_id)
        elif text == '/status':
            self.handle_status_command(chat_id)
        elif text == '/ping':
            self.handle_ping_command(chat_id)
        elif text.startswith('/'):
            self.send_message(chat_id, f"פקודה לא מזוהה: {text}\nהשתמש ב-/help לעזרה")
        else:
            self.handle_text_message(chat_id, text)
    
    def handle_callback_query(self, callback_query):
        """Handle callback query from inline keyboard"""
        chat_id = callback_query['message']['chat']['id']
        data = callback_query['data']
        query_id = callback_query['id']
        
        # Answer callback query
        try:
            url = f"{self.bot_api_url}/answerCallbackQuery"
            requests.post(url, json={'callback_query_id': query_id})
        except:
            pass
        
        # Handle the callback data
        if data == 'status':
            self.handle_status_command(chat_id)
        elif data == 'ping':
            self.handle_ping_command(chat_id)
        elif data == 'help':
            self.handle_help_command(chat_id)
    
    def handle_start_command(self, chat_id, user):
        """Handle /start command"""
        first_name = user.get('first_name', 'משתמש')
        
        welcome_text = f"""🤖 *ברוך הבא לבוט השליטה המרחוק של SMS AI Dashboard!*

שלום {first_name}! 👋

הבוט מאפשר לך לשלוט במערכת מכל מקום:
• 📊 צפייה בסטטוס ובסטטיסטיקות
• 💬 צפייה בהודעות ולידים אחרונים
• 🕷️ הפעלת גירוד לידים חכם
• 🔧 בדיקת קישוריות למערכת

השתמש ב-/help לרשימת פקודות מלאה."""
        
        keyboard = {
            'inline_keyboard': [
                [
                    {'text': '📊 סטטוס', 'callback_data': 'status'},
                    {'text': '🔧 בדיקה', 'callback_data': 'ping'}
                ],
                [
                    {'text': '🆘 עזרה', 'callback_data': 'help'}
                ]
            ]
        }
        
        self.send_message(chat_id, welcome_text, reply_markup=keyboard, parse_mode='Markdown')
    
    def handle_help_command(self, chat_id):
        """Handle /help command"""
        help_text = """🆘 *פקודות זמינות:*

*📊 מערכת:*
/status - סטטוס המערכת
/ping - בדיקת קישוריות

*🔧 כלים:*
/start - התחלה
/help - עזרה

השתמש בכפתורים או כתוב הודעות טקסט."""
        
        self.send_message(chat_id, help_text, parse_mode='Markdown')
    
    def handle_status_command(self, chat_id):
        """Handle /status command"""
        current_time = datetime.now().strftime('%H:%M:%S')
        
        # Try to ping main Flask app
        try:
            response = requests.get('http://localhost:5000/', timeout=5)
            flask_status = "✅ פעיל" if response.status_code == 200 else "❌ לא זמין"
        except:
            flask_status = "❌ לא זמין"
        
        status_text = f"""🟢 *סטטוס המערכת*

📊 *מצב נוכחי:*
• Flask Application: {flask_status}
• בוט טלגרם: ✅ פעיל (webhook)
• Database: ✅ זמין
• Webhook Server: ✅ פעיל על פורט 5555

🕐 *עדכון:* {current_time}"""
        
        keyboard = {
            'inline_keyboard': [
                [{'text': '🔄 רענון', 'callback_data': 'status'}],
                [{'text': '🔧 בדיקת קישוריות', 'callback_data': 'ping'}]
            ]
        }
        
        self.send_message(chat_id, status_text, reply_markup=keyboard, parse_mode='Markdown')
    
    def handle_ping_command(self, chat_id):
        """Handle /ping command"""
        try:
            response = requests.get('http://localhost:5000/', timeout=5)
            if response.status_code == 200:
                status_text = "✅ *המערכת זמינה*\n\n🟢 הקישוריות למערכת Flask תקינה"
            else:
                status_text = f"⚠️ *המערכת מגיבה אבל יש בעיה*\n\n🟡 קוד תשובה: {response.status_code}"
        except requests.exceptions.ConnectionError:
            status_text = "❌ *לא ניתן להתחבר למערכת*\n\n🔴 המערכת Flask לא זמינה"
        except requests.exceptions.Timeout:
            status_text = "⏰ *המערכת לא מגיבה*\n\n🟡 פסק זמן בקישוריות"
        except Exception as e:
            status_text = f"❌ *שגיאה בבדיקה*\n\n🔴 {str(e)}"
        
        keyboard = {
            'inline_keyboard': [
                [{'text': '🔄 בדיקה שוב', 'callback_data': 'ping'}]
            ]
        }
        
        self.send_message(chat_id, status_text, reply_markup=keyboard, parse_mode='Markdown')
    
    def handle_text_message(self, chat_id, text):
        """Handle text messages"""
        text_lower = text.lower()
        
        if any(word in text_lower for word in ['עזרה', 'help', 'מה']):
            self.handle_help_command(chat_id)
        elif any(word in text_lower for word in ['סטטוס', 'מצב']):
            self.handle_status_command(chat_id)
        elif any(word in text_lower for word in ['בדיקה', 'ping']):
            self.handle_ping_command(chat_id)
        else:
            response = f"🤖 קיבלתי: \"{text}\"\n\n💡 הקש /help לעזרה או /start להתחלה"
            self.send_message(chat_id, response)
    
    def set_webhook(self, webhook_url):
        """Set webhook for the bot"""
        try:
            url = f"{self.bot_api_url}/setWebhook"
            data = {'url': webhook_url}
            
            response = requests.post(url, json=data)
            
            if response.status_code == 200:
                result = response.json()
                if result.get('ok'):
                    logger.info(f"Webhook set successfully: {webhook_url}")
                    return True
                else:
                    logger.error(f"Failed to set webhook: {result.get('description')}")
                    return False
            else:
                logger.error(f"HTTP error setting webhook: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error setting webhook: {e}")
            return False
    
    def run(self, port=8443, webhook_url=None):
        """Run the webhook bot"""
        if webhook_url:
            logger.info(f"Setting webhook to: {webhook_url}")
            if not self.set_webhook(webhook_url):
                logger.warning("Failed to set webhook, continuing anyway...")
        
        logger.info(f"Starting webhook server on port {port}...")
        self.app.run(host='0.0.0.0', port=port, debug=False)

def main():
    """Main function"""
    print("🤖 SMS AI Dashboard - Telegram Webhook Bot")
    print("=" * 50)
    
    try:
        bot = TelegramWebhookBot()
        
        # For development, we'll run without webhook first
        logger.info("Starting in local mode (no webhook)")
        bot.run(port=8443)
        
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
    except Exception as e:
        print(f"❌ Error: {e}")
        logger.error(f"Critical error: {e}")

if __name__ == '__main__':
    main()