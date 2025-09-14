"""
🎛️ Swarm Control Routes - נתיבי בקרת הנחיל החכם
דשבורד מתקדם לניטור וניהול מערכת הנחיל האוטונומי
"""

import logging
from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required
from sqlalchemy import func, desc

from app import db
from models import SwarmEvent, SwarmAction, UserJourney, Message, Lead, Campaign
from services.swarm_orchestrator import swarm_orchestrator, OperationMode

logger = logging.getLogger(__name__)

def register_swarm_control_routes(app):
    """רישום נתיבי בקרת הנחיל"""
    
    @app.route('/admin/swarm-control')
    @login_required
    def swarm_control_dashboard():
        """דשבורד ראשי לבקרת הנחיל החכם"""
        try:
            # נתוני סטטוס כלליים
            status = swarm_orchestrator.get_status()
            
            # סטטיסטיקות אירועים
            total_events = SwarmEvent.query.count()
            pending_events = SwarmEvent.query.filter_by(ai_processed=False).count()
            recent_events = SwarmEvent.query.filter(
                SwarmEvent.timestamp >= datetime.utcnow() - timedelta(hours=24)
            ).count()
            
            # סטטיסטיקות פעולות
            total_actions = SwarmAction.query.count()
            pending_actions = SwarmAction.query.filter_by(status='pending').count()
            completed_actions = SwarmAction.query.filter_by(status='completed').count()
            
            # מסלולי משתמשים פעילים
            active_journeys = UserJourney.query.filter(
                UserJourney.last_interaction_at >= datetime.utcnow() - timedelta(days=7)
            ).count()
            
            # אירועים אחרונים (10 האחרונים)
            recent_swarm_events = SwarmEvent.query.order_by(
                desc(SwarmEvent.timestamp)
            ).limit(10).all()
            
            # פעולות אחרונות
            recent_swarm_actions = SwarmAction.query.order_by(
                desc(SwarmAction.created_at)
            ).limit(10).all()
            
            # התפלגות סוגי אירועים
            event_types_query = db.session.query(
                SwarmEvent.event_type,
                func.count(SwarmEvent.id).label('count')
            ).group_by(SwarmEvent.event_type).all()
            
            # המרת הנתונים לפורמט JSON-serializable
            event_types_stats = [(row[0], row[1]) for row in event_types_query]
            
            return render_template('admin/swarm_control.html',
                status=status,
                total_events=total_events,
                pending_events=pending_events,
                recent_events=recent_events,
                total_actions=total_actions,
                pending_actions=pending_actions,
                completed_actions=completed_actions,
                active_journeys=active_journeys,
                recent_swarm_events=recent_swarm_events,
                recent_swarm_actions=recent_swarm_actions,
                event_types_stats=event_types_stats,
                operation_modes=list(OperationMode)
            )
            
        except Exception as e:
            logger.error(f"Error in swarm control dashboard: {str(e)}")
            flash('שגיאה בטעינת דשבורד בקרת הנחיל', 'error')
            return redirect(url_for('show_dashboard'))
    
    @app.route('/api/swarm/status')
    @login_required
    def swarm_status_api():
        """API לקבלת סטטוס הנחיל"""
        try:
            status = swarm_orchestrator.get_status()
            return jsonify(status)
        except Exception as e:
            logger.error(f"Error getting swarm status: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/swarm/start', methods=['POST'])
    @login_required
    def start_swarm():
        """הפעלת הנחיל החכם"""
        try:
            if swarm_orchestrator.start():
                logger.info("🚀 Swarm Orchestrator started by user")
                return jsonify({"success": True, "message": "הנחיל החכם הופעל בהצלחה"})
            else:
                return jsonify({"success": False, "message": "הנחיל כבר פועל"}), 400
                
        except Exception as e:
            logger.error(f"Error starting swarm: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/swarm/stop', methods=['POST'])
    @login_required
    def stop_swarm():
        """עצירת הנחיל החכם"""
        try:
            swarm_orchestrator.stop()
            logger.info("⏹️ Swarm Orchestrator stopped by user")
            return jsonify({"success": True, "message": "הנחיל החכם הופסק בהצלחה"})
            
        except Exception as e:
            logger.error(f"Error stopping swarm: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/swarm/mode', methods=['POST'])
    @login_required
    def set_swarm_mode():
        """הגדרת מצב פעולה של הנחיל"""
        try:
            json_data = request.get_json()
            if not json_data:
                return jsonify({"error": "JSON data is required"}), 400
                
            mode_str = json_data.get('mode')
            if not mode_str:
                return jsonify({"error": "Mode is required"}), 400
                
            try:
                mode = OperationMode(mode_str)
                swarm_orchestrator.set_operation_mode(mode)
                
                logger.info(f"🔄 Swarm mode changed to: {mode.value}")
                return jsonify({
                    "success": True, 
                    "message": f"מצב הנחיל שונה ל: {mode.value}",
                    "new_mode": mode.value
                })
                
            except ValueError:
                return jsonify({"error": "Invalid mode"}), 400
                
        except Exception as e:
            logger.error(f"Error setting swarm mode: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/swarm/events')
    @login_required
    def swarm_events_api():
        """API לקבלת אירועי הנחיל"""
        try:
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 20, type=int)
            
            events_query = SwarmEvent.query.order_by(desc(SwarmEvent.timestamp))
            events_paginated = events_query.paginate(
                page=page, per_page=per_page, error_out=False
            )
            
            events_data = []
            for event in events_paginated.items:
                events_data.append({
                    "id": event.id,
                    "event_type": event.event_type,
                    "entity_type": event.entity_type,
                    "entity_id": event.entity_id,
                    "correlation_id": event.correlation_id,
                    "source_service": event.source_service,
                    "timestamp": event.timestamp.isoformat(),
                    "ai_processed": event.ai_processed,
                    "actions_triggered": event.actions_triggered or []
                })
            
            return jsonify({
                "events": events_data,
                "pagination": {
                    "page": page,
                    "pages": events_paginated.pages,
                    "per_page": per_page,
                    "total": events_paginated.total
                }
            })
            
        except Exception as e:
            logger.error(f"Error getting swarm events: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/swarm/actions')
    @login_required
    def swarm_actions_api():
        """API לקבלת פעולות הנחיל"""
        try:
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 20, type=int)
            
            actions_query = SwarmAction.query.order_by(desc(SwarmAction.created_at))
            actions_paginated = actions_query.paginate(
                page=page, per_page=per_page, error_out=False
            )
            
            actions_data = []
            for action in actions_paginated.items:
                actions_data.append({
                    "id": action.id,
                    "action_type": action.action_type,
                    "correlation_id": action.correlation_id,
                    "target_entity_type": action.target_entity_type,
                    "target_entity_id": action.target_entity_id,
                    "status": action.status,
                    "created_at": action.created_at.isoformat(),
                    "executed_at": action.executed_at.isoformat() if action.executed_at else None,
                    "requires_approval": action.requires_approval,
                    "approved_by": action.approved_by
                })
            
            return jsonify({
                "actions": actions_data,
                "pagination": {
                    "page": page,
                    "pages": actions_paginated.pages,
                    "per_page": per_page,
                    "total": actions_paginated.total
                }
            })
            
        except Exception as e:
            logger.error(f"Error getting swarm actions: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/swarm/actions/<int:action_id>/approve', methods=['POST'])
    @login_required
    def approve_swarm_action(action_id):
        """אישור פעולת נחיל"""
        try:
            action = SwarmAction.query.get_or_404(action_id)
            
            if action.status != "pending_approval":
                return jsonify({"error": "Action is not pending approval"}), 400
            
            action.status = "approved"
            action.approved_by = "admin"  # כאן נוכל להוסיף את שם המשתמש האמיתי
            action.approval_timestamp = datetime.utcnow()
            
            db.session.commit()
            
            logger.info(f"✅ Swarm action {action_id} approved")
            return jsonify({"success": True, "message": "הפעולה אושרה בהצלחה"})
            
        except Exception as e:
            logger.error(f"Error approving swarm action: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/swarm/journeys')
    @login_required
    def swarm_journeys_api():
        """API לקבלת מסלולי משתמשים"""
        try:
            page = request.args.get('page', 1, type=int)
            per_page = request.args.get('per_page', 20, type=int)
            
            journeys_query = UserJourney.query.order_by(desc(UserJourney.updated_at))
            journeys_paginated = journeys_query.paginate(
                page=page, per_page=per_page, error_out=False
            )
            
            journeys_data = []
            for journey in journeys_paginated.items:
                journeys_data.append({
                    "id": journey.id,
                    "actor_id": journey.actor_id,
                    "actor_type": journey.actor_type,
                    "current_stage": journey.current_stage,
                    "engagement_score": journey.engagement_score,
                    "conversion_probability": journey.conversion_probability,
                    "last_interaction_at": journey.last_interaction_at.isoformat() if journey.last_interaction_at else None,
                    "created_at": journey.created_at.isoformat(),
                    "updated_at": journey.updated_at.isoformat()
                })
            
            return jsonify({
                "journeys": journeys_data,
                "pagination": {
                    "page": page,
                    "pages": journeys_paginated.pages,
                    "per_page": per_page,
                    "total": journeys_paginated.total
                }
            })
            
        except Exception as e:
            logger.error(f"Error getting user journeys: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    logger.info("🎛️ Swarm control routes registered successfully")