"""
🔍 שירות Audit Logging - מעקב אחר פעולות משתמשים קריטיות
מערכת מקיפה לרישום, מעקב ובקרה של כל הפעולות החשובות במערכת
"""
import logging
import time
import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional, List, Union
from flask import request, g
from flask_login import current_user

from app import db
from models import AuditLog

logger = logging.getLogger(__name__)


class AuditService:
    """שירות מרכזי לניהול audit logging"""
    
    @staticmethod
    def log_action(
        action: str,
        table_name: str,
        record_id: int,
        entity_type: Optional[str] = None,
        old_data: Optional[Dict[str, Any]] = None,
        new_data: Optional[Dict[str, Any]] = None,
        changes_summary: Optional[str] = None,
        success: bool = True,
        error_message: Optional[str] = None,
        execution_time_ms: Optional[int] = None,
        user_id: Optional[int] = None,
        user_email: Optional[str] = None
    ) -> Optional[AuditLog]:
        """
        רישום פעולה ב-audit log
        
        Args:
            action: סוג הפעולה (soft_delete, undo_delete, create, update, etc.)
            table_name: שם הטבלה
            record_id: ID של הרשומה
            entity_type: סוג הישות (campaign_recipient, lead, etc.)
            old_data: מידע לפני השינוי
            new_data: מידע אחרי השינוי
            changes_summary: תיאור השינויים
            success: האם הפעולה הצליחה
            error_message: הודעת שגיאה אם יש
            execution_time_ms: זמן ביצוע במילישניות
            user_id: ID משתמש (אם לא מועבר, ינסה לקחת מcurrent_user)
            user_email: אימייל משתמש (אם לא מועבר, ינסה לקחת מcurrent_user)
        
        Returns:
            AuditLog: האובייקט שנוצר
        """
        try:
            # קבלת פרטי משתמש אם לא הועברו
            if not user_id and not user_email:
                try:
                    if current_user and current_user.is_authenticated:
                        user_id = current_user.id
                        user_email = current_user.email
                except Exception:
                    # אם יש בעיה עם current_user, נמשיך בלי
                    pass
            
            # קבלת פרטי request
            ip_address = None
            user_agent = None
            request_method = None
            request_url = None
            
            try:
                if request:
                    ip_address = AuditService._get_real_ip()
                    user_agent = request.user_agent.string if request.user_agent else None
                    request_method = request.method
                    request_url = request.url
            except Exception as e:
                logger.warning(f"Could not get request details for audit log: {e}")
            
            # יצירת רשומת audit
            audit_log = AuditLog()
            audit_log.user_id = user_id
            audit_log.user_email = user_email or 'system'
            audit_log.action = action
            audit_log.table_name = table_name
            audit_log.record_id = record_id
            audit_log.entity_type = entity_type
            audit_log.old_data = old_data
            audit_log.new_data = new_data
            audit_log.changes_summary = changes_summary
            audit_log.ip_address = ip_address
            audit_log.user_agent = user_agent
            audit_log.request_method = request_method
            audit_log.request_url = request_url
            audit_log.success = success
            audit_log.error_message = error_message
            audit_log.execution_time_ms = execution_time_ms
            audit_log.timestamp = datetime.utcnow()
            
            db.session.add(audit_log)
            db.session.commit()
            
            logger.info(f"Audit log created: {action} on {table_name}:{record_id} by {user_email}")
            return audit_log
            
        except Exception as e:
            logger.error(f"Failed to create audit log: {e}")
            try:
                db.session.rollback()
            except:
                pass
            return None
    
    @staticmethod
    def log_soft_delete(
        table_name: str,
        record_id: int,
        entity_type: str,
        entity_data: Dict[str, Any],
        execution_time_ms: Optional[int] = None
    ) -> Optional[AuditLog]:
        """רישום מחיקה רכה"""
        changes_summary = f"Soft deleted {entity_type} (ID: {record_id})"
        
        return AuditService.log_action(
            action='soft_delete',
            table_name=table_name,
            record_id=record_id,
            entity_type=entity_type,
            old_data=entity_data,
            new_data={'deleted_at': datetime.utcnow().isoformat()},
            changes_summary=changes_summary,
            execution_time_ms=execution_time_ms
        )
    
    @staticmethod
    def log_undo_delete(
        table_name: str,
        record_id: int,
        entity_type: str,
        entity_data: Dict[str, Any],
        execution_time_ms: Optional[int] = None
    ) -> Optional[AuditLog]:
        """רישום ביטול מחיקה"""
        changes_summary = f"Restored {entity_type} (ID: {record_id}) from soft delete"
        
        return AuditService.log_action(
            action='undo_delete',
            table_name=table_name,
            record_id=record_id,
            entity_type=entity_type,
            old_data={'deleted_at': 'not null'},
            new_data={'deleted_at': None},
            changes_summary=changes_summary,
            execution_time_ms=execution_time_ms
        )
    
    @staticmethod
    def log_failed_action(
        action: str,
        table_name: str,
        record_id: int,
        error_message: str,
        entity_type: Optional[str] = None,
        execution_time_ms: Optional[int] = None
    ) -> Optional[AuditLog]:
        """רישום פעולה שנכשלה"""
        changes_summary = f"Failed {action} on {entity_type or table_name} (ID: {record_id})"
        
        return AuditService.log_action(
            action=action,
            table_name=table_name,
            record_id=record_id,
            entity_type=entity_type,
            success=False,
            error_message=error_message,
            changes_summary=changes_summary,
            execution_time_ms=execution_time_ms
        )
    
    @staticmethod
    def _get_real_ip() -> str:
        """קבלת IP אמיתי של המשתמש (תוך התחשבות ב-proxy)"""
        try:
            # רוטב עדיפויות לקבלת IP אמיתי
            headers_to_check = [
                'HTTP_X_FORWARDED_FOR',
                'HTTP_X_REAL_IP',
                'HTTP_X_FORWARDED',
                'HTTP_X_CLUSTER_CLIENT_IP',
                'HTTP_FORWARDED_FOR',
                'HTTP_FORWARDED',
                'REMOTE_ADDR'
            ]
            
            for header in headers_to_check:
                ip = request.environ.get(header)
                if ip:
                    # במקרה של multiple IPs, קח את הראשון
                    if ',' in ip:
                        ip = ip.split(',')[0].strip()
                    return ip
            
            return request.remote_addr or 'unknown'
            
        except Exception:
            return 'unknown'
    
    @staticmethod
    def get_audit_logs(
        table_name: Optional[str] = None,
        action: Optional[str] = None,
        user_id: Optional[int] = None,
        record_id: Optional[int] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[AuditLog]:
        """קבלת audit logs עם פילטרים"""
        try:
            query = AuditLog.query
            
            if table_name:
                query = query.filter(AuditLog.table_name == table_name)
            if action:
                query = query.filter(AuditLog.action == action)
            if user_id:
                query = query.filter(AuditLog.user_id == user_id)
            if record_id:
                query = query.filter(AuditLog.record_id == record_id)
            
            return query.order_by(AuditLog.timestamp.desc()).offset(offset).limit(limit).all()
            
        except Exception as e:
            logger.error(f"Failed to get audit logs: {e}")
            return []
    
    @staticmethod
    def get_user_activity_summary(user_id: int, days: int = 30) -> Dict[str, Any]:
        """סיכום פעילות משתמש"""
        try:
            from datetime import timedelta
            since_date = datetime.utcnow() - timedelta(days=days)
            
            logs = AuditLog.query.filter(
                AuditLog.user_id == user_id,
                AuditLog.timestamp >= since_date
            ).all()
            
            # חישוב סטטיסטיקות
            total_actions = len(logs)
            successful_actions = len([log for log in logs if log.success])
            failed_actions = total_actions - successful_actions
            
            actions_by_type = {}
            for log in logs:
                action = log.action
                if action not in actions_by_type:
                    actions_by_type[action] = 0
                actions_by_type[action] += 1
            
            return {
                'user_id': user_id,
                'period_days': days,
                'total_actions': total_actions,
                'successful_actions': successful_actions,
                'failed_actions': failed_actions,
                'success_rate': round((successful_actions / total_actions * 100) if total_actions > 0 else 0, 2),
                'actions_by_type': actions_by_type,
                'most_recent_action': logs[0].timestamp.isoformat() if logs else None
            }
            
        except Exception as e:
            logger.error(f"Failed to get user activity summary: {e}")
            return {}


# Decorator לrישום אוטומטי של פעולות
def audit_action(action: str, table_name: str, entity_type: Optional[str] = None):
    """
    Decorator לרישום אוטומטי של פעולות
    
    Usage:
    @audit_action('update_customer', 'customers', 'customer')
    def update_customer_function():
        pass
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                execution_time = int((time.time() - start_time) * 1000)
                
                # ניסיון לחלץ record_id מהתוצאה או מהפרמטרים
                record_id = None
                if hasattr(result, 'id'):
                    record_id = result.id
                elif 'id' in kwargs:
                    record_id = kwargs['id']
                elif args and hasattr(args[0], 'id'):
                    record_id = args[0].id
                
                if record_id:
                    AuditService.log_action(
                        action=action,
                        table_name=table_name,
                        record_id=record_id,
                        entity_type=entity_type,
                        execution_time_ms=execution_time
                    )
                
                return result
                
            except Exception as e:
                execution_time = int((time.time() - start_time) * 1000)
                
                # רישום כישלון
                record_id = kwargs.get('id') or (args[0].id if args and hasattr(args[0], 'id') else 0)
                
                AuditService.log_failed_action(
                    action=action,
                    table_name=table_name,
                    record_id=record_id,
                    error_message=str(e),
                    entity_type=entity_type,
                    execution_time_ms=execution_time
                )
                
                raise  # העלה שוב את השגיאה
        
        return wrapper
    return decorator


# Export
__all__ = ['AuditService', 'audit_action']