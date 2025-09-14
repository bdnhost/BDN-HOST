"""
🤖🧠 Swarm Telegram Routes - נתיבים לניהול הנחיל החכם דרך טלגרם
איכתגרציה מלאה בין מערכת הנחיל החכם לבוט הטלגרם
"""

import logging
import asyncio
from datetime import datetime
from flask import Blueprint, request, jsonify
from typing import Dict, Any

from services.swarm_telegram_bridge import swarm_telegram_bridge
from services.swarm_orchestrator import SwarmOrchestrator, OperationMode, swarm_orchestrator
from services.swarm_event_publisher import SwarmEventPublisher
from models import SwarmEvent, SwarmAction, db

logger = logging.getLogger(__name__)

# יצירת Blueprint
swarm_telegram_bp = Blueprint('swarm_telegram', __name__, url_prefix='/api/swarm/telegram')

# קבלת instances - שימוש ב-singleton הגלובלי
orchestrator = swarm_orchestrator  # השתמש בsingleton במקום ליצור חדש
event_publisher = SwarmEventPublisher()


@swarm_telegram_bp.route('/status', methods=['GET'])
def get_swarm_telegram_status():
    """קבלת מצב הגשר בין הנחיל לטלגרם"""
    try:
        bridge_stats = swarm_telegram_bridge.get_bridge_stats()
        orchestrator_status = {
            "is_running": orchestrator.is_running,
            "operation_mode": orchestrator.operation_mode.value,
            "processing_interval": orchestrator.processing_interval
        }
        
        return jsonify({
            "success": True,
            "bridge": bridge_stats,
            "orchestrator": orchestrator_status,
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting swarm telegram status: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@swarm_telegram_bp.route('/start', methods=['POST'])
def start_swarm_telegram_bridge():
    """הפעלת הגשר בין הנחיל לטלגרם"""
    try:
        # הפעלת הגשר
        bridge_started = swarm_telegram_bridge.start_monitoring()
        
        # הפעלת הנחיל אם לא פעיל
        orchestrator_started = False
        if not orchestrator.is_running:
            orchestrator_started = orchestrator.start()
        
        return jsonify({
            "success": True,
            "bridge_started": bridge_started,
            "orchestrator_started": orchestrator_started,
            "message": "🚀 הגשר והנחיל הופעלו בהצלחה",
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error starting swarm telegram bridge: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@swarm_telegram_bp.route('/stop', methods=['POST'])
def stop_swarm_telegram_bridge():
    """עצירת הגשר בין הנחיל לטלגרם"""
    try:
        swarm_telegram_bridge.stop_monitoring()
        
        return jsonify({
            "success": True,
            "message": "⏹️ הגשר נעצר בהצלחה",
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error stopping swarm telegram bridge: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@swarm_telegram_bp.route('/mode', methods=['POST'])
def set_swarm_mode():
    """הגדרת מצב פעולה של הנחיל"""
    try:
        data = request.get_json()
        mode_name = data.get('mode')
        
        mode_map = {
            "observe": OperationMode.OBSERVE,
            "shadow": OperationMode.SHADOW,
            "approve": OperationMode.APPROVE,
            "autonomous": OperationMode.AUTONOMOUS
        }
        
        new_mode = mode_map.get(mode_name)
        if not new_mode:
            return jsonify({
                "success": False,
                "error": f"מצב לא תקין: {mode_name}",
                "valid_modes": list(mode_map.keys())
            }), 400
        
        old_mode = orchestrator.operation_mode
        orchestrator.set_operation_mode(new_mode)
        
        # פרסום אירוע החלפת מצב
        event_publisher.publish_event(
            event_type="mode_changed",
            entity_type="SwarmOrchestrator",
            entity_id=1,
            event_data={
                "old_mode": old_mode.value,
                "new_mode": new_mode.value,
                "changed_by": "telegram_api",
                "timestamp": datetime.utcnow().isoformat()
            },
            source_service="swarm_telegram_routes"
        )
        
        return jsonify({
            "success": True,
            "old_mode": old_mode.value,
            "new_mode": new_mode.value,
            "message": f"מצב הנחיל שונה מ-{old_mode.value} ל-{new_mode.value}",
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error setting swarm mode: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@swarm_telegram_bp.route('/notification-level', methods=['POST'])
def set_notification_level():
    """הגדרת רמת התראות"""
    try:
        data = request.get_json()
        level_name = data.get('level')
        
        from services.swarm_telegram_bridge import SwarmNotificationLevel
        
        level_map = {
            "minimal": SwarmNotificationLevel.MINIMAL,
            "moderate": SwarmNotificationLevel.MODERATE,
            "detailed": SwarmNotificationLevel.DETAILED,
            "debug": SwarmNotificationLevel.DEBUG
        }
        
        new_level = level_map.get(level_name)
        if not new_level:
            return jsonify({
                "success": False,
                "error": f"רמת התראות לא תקינה: {level_name}",
                "valid_levels": list(level_map.keys())
            }), 400
        
        old_level = swarm_telegram_bridge.notification_level
        swarm_telegram_bridge.set_notification_level(new_level)
        
        return jsonify({
            "success": True,
            "old_level": old_level.value,
            "new_level": new_level.value,
            "message": f"רמת התראות שונתה ל-{new_level.value}",
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error setting notification level: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@swarm_telegram_bp.route('/events/recent', methods=['GET'])
def get_recent_swarm_events():
    """קבלת אירועים אחרונים של הנחיל"""
    try:
        limit = request.args.get('limit', 20, type=int)
        
        events = SwarmEvent.query.order_by(
            SwarmEvent.timestamp.desc()
        ).limit(limit).all()
        
        events_data = []
        for event in events:
            events_data.append({
                "id": event.id,
                "event_type": event.event_type,
                "entity_type": event.entity_type,
                "entity_id": event.entity_id,
                "timestamp": event.timestamp.isoformat(),
                "ai_processed": event.ai_processed,
                "source_service": event.source_service,
                "correlation_id": event.correlation_id
            })
        
        return jsonify({
            "success": True,
            "events": events_data,
            "count": len(events_data),
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting recent events: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@swarm_telegram_bp.route('/actions/recent', methods=['GET'])
def get_recent_swarm_actions():
    """קבלת פעולות אחרונות של הנחיל"""
    try:
        limit = request.args.get('limit', 20, type=int)
        
        actions = SwarmAction.query.order_by(
            SwarmAction.created_at.desc()
        ).limit(limit).all()
        
        actions_data = []
        for action in actions:
            actions_data.append({
                "id": action.id,
                "action_type": action.action_type,
                "status": action.status,
                "target_entity_type": action.target_entity_type,
                "target_entity_id": action.target_entity_id,
                "created_at": action.created_at.isoformat(),
                "executed_at": action.executed_at.isoformat() if action.executed_at else None,
                "completed_at": action.completed_at.isoformat() if action.completed_at else None,
                "requires_approval": action.requires_approval,
                "correlation_id": action.correlation_id
            })
        
        return jsonify({
            "success": True,
            "actions": actions_data,
            "count": len(actions_data),
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting recent actions: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@swarm_telegram_bp.route('/insights', methods=['GET'])
def get_swarm_insights():
    """קבלת תובנות הנחיל"""
    try:
        # סטטיסטיקות בסיסיות
        events_today = SwarmEvent.query.filter(
            SwarmEvent.timestamp >= datetime.utcnow().replace(hour=0, minute=0, second=0)
        ).count()
        
        actions_today = SwarmAction.query.filter(
            SwarmAction.created_at >= datetime.utcnow().replace(hour=0, minute=0, second=0)
        ).count()
        
        # פעולות שדורשות אישור
        pending_approvals = SwarmAction.query.filter_by(
            requires_approval=True,
            status='pending'
        ).count()
        
        # אירועים לא מעובדים
        unprocessed_events = SwarmEvent.query.filter_by(ai_processed=False).count()
        
        insights = {
            "performance": {
                "events_today": events_today,
                "actions_today": actions_today,
                "processing_rate": f"{(actions_today / max(events_today, 1)) * 100:.1f}%"
            },
            "alerts": {
                "pending_approvals": pending_approvals,
                "unprocessed_events": unprocessed_events
            },
            "status": {
                "bridge_running": swarm_telegram_bridge.is_running,
                "orchestrator_running": orchestrator.is_running,
                "operation_mode": orchestrator.operation_mode.value,
                "notification_level": swarm_telegram_bridge.notification_level.value
            }
        }
        
        return jsonify({
            "success": True,
            "insights": insights,
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error getting swarm insights: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@swarm_telegram_bp.route('/simulate-event', methods=['POST'])
def simulate_swarm_event():
    """הדמיית אירוע לבדיקת המערכת"""
    try:
        data = request.get_json()
        
        event_type = data.get('event_type', 'test_event')
        entity_type = data.get('entity_type', 'TestEntity')
        entity_id = data.get('entity_id', 999)
        event_data = data.get('event_data', {
            "test": True,
            "message": "אירוע בדיקה",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        # פרסום האירוע
        event = event_publisher.publish_event(
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            event_data=event_data,
            source_service="swarm_telegram_test"
        )
        
        return jsonify({
            "success": True,
            "event_id": event.id,
            "message": "אירוע בדיקה נוצר בהצלחה",
            "event": {
                "id": event.id,
                "type": event.event_type,
                "entity": f"{event.entity_type}:{event.entity_id}",
                "correlation_id": event.correlation_id
            },
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error simulating swarm event: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@swarm_telegram_bp.route('/health', methods=['GET'])
def swarm_telegram_health_check():
    """בדיקת תקינות הגשר"""
    try:
        health_status = {
            "bridge": {
                "running": swarm_telegram_bridge.is_running,
                "notification_level": swarm_telegram_bridge.notification_level.value,
                "admin_count": len(swarm_telegram_bridge.admin_chat_ids),
                "listeners_count": len(swarm_telegram_bridge.event_listeners)
            },
            "orchestrator": {
                "running": orchestrator.is_running,
                "mode": orchestrator.operation_mode.value,
                "interval": orchestrator.processing_interval
            },
            "database": {
                "total_events": SwarmEvent.query.count(),
                "total_actions": SwarmAction.query.count(),
                "recent_events": SwarmEvent.query.filter(
                    SwarmEvent.timestamp >= datetime.utcnow().replace(hour=0, minute=0, second=0)
                ).count()
            }
        }
        
        # קביעת מצב כללי
        overall_status = "healthy"
        if not swarm_telegram_bridge.is_running:
            overall_status = "bridge_stopped"
        elif not orchestrator.is_running:
            overall_status = "orchestrator_stopped"
        
        return jsonify({
            "success": True,
            "status": overall_status,
            "health": health_status,
            "timestamp": datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ Error in health check: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e),
            "status": "error"
        }), 500


# רישום ה-Blueprint
def register_swarm_telegram_routes(app):
    """רישום נתיבי הגשר בין הנחיל לטלגרם"""
    try:
        app.register_blueprint(swarm_telegram_bp)
        logger.info("🤖🧠 Swarm Telegram routes registered successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Error registering swarm telegram routes: {str(e)}")
        return False


# Initialization function
def initialize_swarm_telegram_integration():
    """אתחול האינטגרציה בין הנחיל לטלגרם"""
    try:
        logger.info("🚀 Initializing Swarm Telegram integration...")
        
        # בדיקת הגדרות טלגרם
        import os
        bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
        if not bot_token:
            logger.warning("⚠️ TELEGRAM_BOT_TOKEN not found - Telegram features will be limited")
            return False
        
        # הפעלת הגשר אם יש טוקן
        bridge_started = swarm_telegram_bridge.start_monitoring()
        
        if bridge_started:
            logger.info("✅ Swarm Telegram bridge started successfully")
        else:
            logger.warning("⚠️ Swarm Telegram bridge failed to start")
        
        return bridge_started
        
    except Exception as e:
        logger.error(f"❌ Error initializing swarm telegram integration: {str(e)}")
        return False


if __name__ == "__main__":
    # בדיקה עצמאית
    print("🤖🧠 Swarm Telegram Routes - Testing...")
    
    # בדיקת imports
    try:
        from services.swarm_telegram_bridge import swarm_telegram_bridge
        print("✅ SwarmTelegramBridge imported successfully")
    except Exception as e:
        print(f"❌ Error importing SwarmTelegramBridge: {e}")
    
    print("🔧 Routes ready for registration!")