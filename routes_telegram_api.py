# -*- coding: utf-8 -*-
"""
Telegram API Routes
נתיבי API לבוט טלגרם
"""

import logging
from datetime import datetime, timedelta
from flask import Blueprint, jsonify
from flask_login import login_required
from sqlalchemy import func, desc
from app import db
from models import Message, Lead, Campaign, PhoneNumber

logger = logging.getLogger(__name__)

def register_telegram_api_routes(app):
    telegram_api_bp = Blueprint('telegram_api', __name__, url_prefix='/api/telegram')

    @telegram_api_bp.route('/stats')
    def get_telegram_stats():
        """נתוני סטטיסטיקות לבוט טלגרם"""
        try:
            # חישוב תאריכים
            today = datetime.now().date()
            week_ago = today - timedelta(days=7)

            # ספירת הודעות
            messages_today = Message.query.filter(
                func.date(Message.sent_at) == today
            ).count()
            
            messages_week = Message.query.filter(
                Message.sent_at >= week_ago
            ).count()

            # ספירת לידים
            leads_today = Lead.query.filter(
                func.date(Lead.created_at) == today
            ).count()
            
            leads_week = Lead.query.filter(
                Lead.created_at >= week_ago
            ).count()

            # ספירת קמפיינים פעילים
            active_campaigns = Campaign.query.filter(
                Campaign.status == 'active'
            ).count()

            # נתונים נוספים
            total_phone_numbers = PhoneNumber.query.count()
            
            # הודעות אחרונות
            recent_messages = Message.query.order_by(
                desc(Message.sent_at)
            ).limit(5).all()

            return jsonify({
                'messages_today': messages_today,
                'messages_week': messages_week,
                'leads_today': leads_today,
                'leads_week': leads_week,
                'active_campaigns': active_campaigns,
                'total_phone_numbers': total_phone_numbers,
                'recent_messages': [{
                    'id': msg.id,
                    'sender': msg.sender.number if msg.sender else 'Unknown',
                    'content': msg.content[:50] + '...' if len(msg.content) > 50 else msg.content,
                    'sent_at': msg.sent_at.isoformat() if msg.sent_at else None
                } for msg in recent_messages],
                'timestamp': datetime.now().isoformat()
            })

        except Exception as e:
            logger.error(f"Error getting telegram stats: {e}")
            return jsonify({
                'error': str(e),
                'messages_today': 0,
                'messages_week': 0,
                'leads_today': 0,
                'leads_week': 0,
                'active_campaigns': 0,
                'total_phone_numbers': 0,
                'recent_messages': [],
                'timestamp': datetime.now().isoformat()
            }), 500

    @telegram_api_bp.route('/health')
    def health_check():
        """בדיקת בריאות המערכת"""
        try:
            # בדיקת חיבור למסד נתונים
            from sqlalchemy import text
            db.session.execute(text('SELECT 1'))
            db_status = 'healthy'
        except Exception as e:
            db_status = f'error: {str(e)}'

        return jsonify({
            'status': 'ok',
            'database': db_status,
            'timestamp': datetime.now().isoformat()
        })

    @telegram_api_bp.route('/recent-activity')
    def get_recent_activity():
        """פעילות אחרונה למען הבוט"""
        try:
            # הודעות אחרונות
            recent_messages = Message.query.order_by(
                desc(Message.sent_at)
            ).limit(10).all()

            # לידים אחרונים
            recent_leads = Lead.query.order_by(
                desc(Lead.created_at)
            ).limit(5).all()

            return jsonify({
                'recent_messages': [{
                    'id': msg.id,
                    'sender': msg.sender.number if msg.sender else 'Unknown',
                    'content': msg.content[:100],
                    'sent_at': msg.sent_at.isoformat() if msg.sent_at else None
                } for msg in recent_messages],
                'recent_leads': [{
                    'id': lead.id,
                    'name': lead.name or 'לא ידוע',
                    'phone': lead.phone_number,
                    'business_category': lead.business_category,
                    'created_at': lead.created_at.isoformat() if lead.created_at else None
                } for lead in recent_leads],
                'timestamp': datetime.now().isoformat()
            })

        except Exception as e:
            logger.error(f"Error getting recent activity: {e}")
            return jsonify({
                'error': str(e),
                'recent_messages': [],
                'recent_leads': [],
                'timestamp': datetime.now().isoformat()
            }), 500

    # רישום הנתיבים
    app.register_blueprint(telegram_api_bp)
    logger.info("Telegram API routes registered successfully")