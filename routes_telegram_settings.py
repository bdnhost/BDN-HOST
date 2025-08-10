# -*- coding: utf-8 -*-
"""
Telegram Bot Settings Routes
נתיבים להגדרות בוט טלגרם
"""

from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
import os
import requests
import json

telegram_settings_bp = Blueprint('telegram_settings', __name__)

@telegram_settings_bp.route('/admin/telegram-settings')
@login_required
def telegram_settings():
    """Telegram bot settings page"""
    
    # Get current bot token (masked)
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN', '')
    masked_token = bot_token[:10] + '...' + bot_token[-10:] if len(bot_token) > 20 else ''
    
    # Check bot status
    bot_status = check_bot_status(bot_token)
    
    return render_template('admin/telegram_settings.html',
                         masked_token=masked_token,
                         bot_status=bot_status,
                         full_token=bot_token)

@telegram_settings_bp.route('/admin/telegram-settings/test-bot', methods=['POST'])
@login_required
def test_bot():
    """Test bot connectivity"""
    
    token = request.form.get('token')
    if not token:
        return jsonify({'error': 'Token is required'}), 400
    
    try:
        # Test bot connection
        url = f"https://api.telegram.org/bot{token}/getMe"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('ok'):
                bot_info = data['result']
                return jsonify({
                    'success': True,
                    'bot_info': {
                        'username': bot_info.get('username'),
                        'first_name': bot_info.get('first_name'),
                        'id': bot_info.get('id'),
                        'can_join_groups': bot_info.get('can_join_groups'),
                        'can_read_all_group_messages': bot_info.get('can_read_all_group_messages'),
                        'supports_inline_queries': bot_info.get('supports_inline_queries')
                    }
                })
            else:
                return jsonify({'error': f'Bot API error: {data.get("description", "Unknown error")}'}), 400
        else:
            return jsonify({'error': f'HTTP error: {response.status_code}'}), 400
            
    except requests.exceptions.Timeout:
        return jsonify({'error': 'Request timeout - check network connection'}), 500
    except requests.exceptions.ConnectionError:
        return jsonify({'error': 'Connection error - check internet connection'}), 500
    except Exception as e:
        return jsonify({'error': f'Unexpected error: {str(e)}'}), 500

@telegram_settings_bp.route('/admin/telegram-settings/save', methods=['POST'])
@login_required
def save_settings():
    """Save telegram settings"""
    
    token = request.form.get('token', '').strip()
    webhook_url = request.form.get('webhook_url', '').strip()
    notifications_enabled = request.form.get('notifications_enabled') == 'on'
    
    if not token:
        flash('מפתח הבוט הוא שדה חובה', 'error')
        return redirect(url_for('telegram_settings.telegram_settings'))
    
    # Validate token format
    if not token.startswith('bot') and ':' not in token:
        if not token.count(':') == 1:
            flash('פורמט מפתח הבוט לא תקין', 'error')
            return redirect(url_for('telegram_settings.telegram_settings'))
    
    # Test the token
    try:
        url = f"https://api.telegram.org/bot{token}/getMe"
        response = requests.get(url, timeout=10)
        
        if response.status_code != 200:
            flash('מפתח הבוט לא תקין או לא זמין', 'error')
            return redirect(url_for('telegram_settings.telegram_settings'))
            
        data = response.json()
        if not data.get('ok'):
            flash(f'שגיאה במפתח הבוט: {data.get("description", "Unknown")}', 'error')
            return redirect(url_for('telegram_settings.telegram_settings'))
            
    except Exception as e:
        flash(f'שגיאה בבדיקת המפתח: {str(e)}', 'error')
        return redirect(url_for('telegram_settings.telegram_settings'))
    
    # Here you would typically save to database or environment
    # For now, we'll save to a config file
    try:
        config = {
            'TELEGRAM_BOT_TOKEN': token,
            'WEBHOOK_URL': webhook_url,
            'NOTIFICATIONS_ENABLED': notifications_enabled,
            'UPDATED_BY': current_user.username if hasattr(current_user, 'username') else 'admin',
            'UPDATED_AT': str(os.popen('date').read().strip())
        }
        
        with open('telegram_config.json', 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
            
        flash('הגדרות הבוט נשמרו בהצלחה', 'success')
        
    except Exception as e:
        flash(f'שגיאה בשמירת ההגדרות: {str(e)}', 'error')
    
    return redirect(url_for('telegram_settings.telegram_settings'))

@telegram_settings_bp.route('/admin/telegram-settings/status')
@login_required
def bot_status_api():
    """Get bot status via API"""
    
    token = os.getenv('TELEGRAM_BOT_TOKEN', '')
    status = check_bot_status(token)
    return jsonify(status)

def check_bot_status(token):
    """Check bot status and return details"""
    
    if not token:
        return {
            'active': False,
            'error': 'No token configured',
            'bot_info': None
        }
    
    try:
        # Check bot info
        url = f"https://api.telegram.org/bot{token}/getMe"
        response = requests.get(url, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('ok'):
                bot_info = data['result']
                
                # Check webhook status
                webhook_url = f"https://api.telegram.org/bot{token}/getWebhookInfo"
                webhook_response = requests.get(webhook_url, timeout=10)
                webhook_info = {}
                
                if webhook_response.status_code == 200:
                    webhook_data = webhook_response.json()
                    if webhook_data.get('ok'):
                        webhook_info = webhook_data['result']
                
                return {
                    'active': True,
                    'error': None,
                    'bot_info': bot_info,
                    'webhook_info': webhook_info,
                    'mode': 'webhook' if webhook_info.get('url') else 'polling'
                }
            else:
                return {
                    'active': False,
                    'error': data.get('description', 'Unknown API error'),
                    'bot_info': None
                }
        else:
            return {
                'active': False,
                'error': f'HTTP {response.status_code}',
                'bot_info': None
            }
            
    except requests.exceptions.Timeout:
        return {
            'active': False,
            'error': 'Request timeout',
            'bot_info': None
        }
    except requests.exceptions.ConnectionError:
        return {
            'active': False,
            'error': 'Connection error',
            'bot_info': None
        }
    except Exception as e:
        return {
            'active': False,
            'error': str(e),
            'bot_info': None
        }