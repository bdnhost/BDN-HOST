# -*- coding: utf-8 -*-
"""
Telegram Admin Routes
נתיבי מנהל בוט טלגרם
"""

import logging
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required
import os
import requests
import time

logger = logging.getLogger(__name__)

def register_telegram_admin_routes(app):
    telegram_bp = Blueprint('telegram_admin', __name__, url_prefix='/admin')

    @telegram_bp.route('/telegram-bot-settings')
    @login_required
    def telegram_bot_settings():
        """Display Telegram bot settings and status"""
        # Check if bot token is configured
        bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        bot_configured = bool(bot_token)
        
        # Check bot status using the thread module
        bot_active = False
        bot_uptime = "לא פעיל"
        try:
            from telegram_bot_thread import is_telegram_bot_running
            bot_active = is_telegram_bot_running()
            if bot_active:
                bot_uptime = "פעיל"
        except Exception as e:
            logger.error(f"Error checking bot status: {e}")
        
        # Get recent activity from log file
        recent_activity = []
        try:
            with open('bot_activity.log', 'r', encoding='utf-8') as f:
                lines = f.readlines()
                recent_activity = [line.strip() for line in lines[-20:] if line.strip()]  # Last 20 entries
        except FileNotFoundError:
            recent_activity = ["קובץ פעילות לא נמצא"]
        except Exception as e:
            recent_activity = [f"שגיאה בקריאת הלוג: {str(e)}"]
        
        # Test bot API connection
        api_status = "לא נבדק"
        bot_info = None
        if bot_configured:
            try:
                response = requests.get(f"https://api.telegram.org/bot{bot_token}/getMe", timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    if data.get('ok'):
                        api_status = "חיבור תקין"
                        bot_info = data['result']
                    else:
                        api_status = f"שגיאת API: {data.get('description', 'לא ידוע')}"
                else:
                    api_status = f"שגיאת HTTP: {response.status_code}"
            except Exception as e:
                api_status = f"שגיאת חיבור: {str(e)}"
        
        return render_template('admin/telegram_bot_settings.html',
                             bot_configured=bot_configured,
                             bot_active=bot_active,
                             bot_uptime=bot_uptime,
                             api_status=api_status,
                             recent_activity=recent_activity,
                             bot_info=bot_info,
                             bot_username="@SMSKOBIBOT" if bot_configured else None)

    @telegram_bp.route('/telegram-bot-settings/toggle-bot', methods=['POST'])
    @login_required
    def toggle_bot():
        """Toggle bot on/off"""
        try:
            action = request.json.get('action')
            
            if action == 'start':
                # Start bot using the thread module
                try:
                    from telegram_bot_thread import start_telegram_bot_thread
                    success = start_telegram_bot_thread()
                    if success:
                        return jsonify({
                            'success': True,
                            'message': 'בוט הופעל בהצלחה',
                            'status': 'active'
                        })
                    else:
                        return jsonify({
                            'success': False,
                            'message': 'שגיאה בהפעלת הבוט - בדוק את ה-Token',
                            'status': 'inactive'
                        }), 500
                except Exception as e:
                    return jsonify({
                        'success': False,
                        'message': f'שגיאה בהפעלת הבוט: {str(e)}',
                        'status': 'inactive'
                    }), 500
                    
            elif action == 'stop':
                # Stop bot using the thread module
                try:
                    from telegram_bot_thread import stop_telegram_bot_thread
                    success = stop_telegram_bot_thread()
                    return jsonify({
                        'success': True,
                        'message': 'בוט הופסק בהצלחה',
                        'status': 'inactive'
                    })
                except Exception as e:
                    return jsonify({
                        'success': False,
                        'message': f'שגיאה בהפסקת הבוט: {str(e)}',
                        'status': 'unknown'
                    }), 500
            else:
                return jsonify({
                    'success': False,
                    'message': 'פעולה לא חוקית'
                }), 400
                
        except Exception as e:
            logger.error(f"Error toggling bot: {str(e)}")
            return jsonify({
                'success': False,
                'message': f'שגיאה: {str(e)}'
            }), 500

    @telegram_bp.route('/telegram-bot-settings/bot-status', methods=['GET'])
    @login_required
    def bot_status():
        """Get current bot status"""
        try:
            # Check bot status using the thread module
            bot_active = False
            last_activity = "אין פעילות אחרונה"
            
            try:
                from telegram_bot_thread import is_telegram_bot_running
                bot_active = is_telegram_bot_running()
                
                # Get last activity from log
                try:
                    with open('bot_activity.log', 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        if lines:
                            last_line = lines[-1].strip()
                            if last_line:
                                last_activity = last_line
                except:
                    pass
                    
            except Exception as e:
                logger.error(f"Error checking bot thread status: {e}")
            
            uptime_text = "פעיל" if bot_active else "לא פעיל"
            
            return jsonify({
                'success': True,
                'status': 'active' if bot_active else 'inactive',
                'uptime': uptime_text,
                'last_message': last_activity,
                'timestamp': datetime.now().strftime('%H:%M:%S')
            })
        except Exception as e:
            logger.error(f"Error getting bot status: {str(e)}")
            return jsonify({
                'success': False,
                'message': f'שגיאה: {str(e)}'
            }), 500

    @telegram_bp.route('/telegram-bot-settings/test-api', methods=['POST'])
    @login_required
    def test_api():
        """Test Telegram API connection"""
        try:
            bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
            if not bot_token:
                return jsonify({
                    'success': False,
                    'message': 'אין Telegram Bot Token מוגדר'
                }), 400
            
            # Test API connection
            response = requests.get(f"https://api.telegram.org/bot{bot_token}/getMe", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get('ok'):
                    bot_info = data['result']
                    return jsonify({
                        'success': True,
                        'message': 'חיבור API תקין',
                        'bot_info': {
                            'username': f"@{bot_info.get('username')}",
                            'first_name': bot_info.get('first_name'),
                            'id': bot_info.get('id')
                        }
                    })
                else:
                    return jsonify({
                        'success': False,
                        'message': f"שגיאת API: {data.get('description', 'לא ידוע')}"
                    }), 400
            else:
                return jsonify({
                    'success': False,
                    'message': f"שגיאת HTTP: {response.status_code}"
                }), 400
                
        except requests.exceptions.RequestException as e:
            return jsonify({
                'success': False,
                'message': f"שגיאת רשת: {str(e)}"
            }), 500
        except Exception as e:
            logger.error(f"Error testing API: {str(e)}")
            return jsonify({
                'success': False,
                'message': f"שגיאה: {str(e)}"
            }), 500

    @telegram_bp.route('/telegram-bot-settings/refresh-activity', methods=['GET'])
    @login_required
    def refresh_activity():
        """Get recent bot activity"""
        try:
            recent_activity = []
            try:
                with open('bot_activity.log', 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    recent_activity = [line.strip() for line in lines[-15:] if line.strip()]
            except FileNotFoundError:
                recent_activity = ["קובץ פעילות לא נמצא"]
            except Exception as e:
                recent_activity = [f"שגיאה בקריאת הלוג: {str(e)}"]
            
            return jsonify({
                'success': True,
                'activity': recent_activity,
                'timestamp': datetime.now().strftime('%H:%M:%S')
            })
            
        except Exception as e:
            logger.error(f"Error refreshing activity: {str(e)}")
            return jsonify({
                'success': False,
                'message': f'שגיאה: {str(e)}'
            }), 500

    app.register_blueprint(telegram_bp)
    logger.info("Telegram admin routes registered")
    return telegram_bp