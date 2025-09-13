"""
📊 Routes Analytics Dashboard - מערכת דשבורד אנליטיקס מתקדמת
"""
import logging
from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from flask_login import login_required
from services.analytics_service import advanced_analytics_service as analytics_service
from services.insight_engine import insight_engine
from services.swarm_orchestrator import swarm_orchestrator
from services.timezone_service import israel_now
from datetime import timedelta
import json

logger = logging.getLogger(__name__)

# יצירת Blueprint
analytics_bp = Blueprint('analytics', __name__, url_prefix='/analytics')


@analytics_bp.route('/')
@login_required
def analytics_dashboard():
    """דשבורד אנליטיקס ראשי"""
    try:
        return render_template('admin/analytics_dashboard.html')
    except Exception as e:
        logger.error(f"❌ שגיאה בטעינת דשבורד אנליטיקס: {str(e)}")
        return jsonify({'error': str(e)}), 500


@analytics_bp.route('/api/business_overview')
@login_required  
def api_business_overview():
    """API למידע עסקי כללי"""
    try:
        business_category = request.args.get('category')
        days_back = int(request.args.get('days', 30))
        
        # קבלת נתונים מתקדמים
        funnel_data = analytics_service.get_business_funnel_analytics(
            business_category, days_back
        )
        
        return jsonify({
            'success': True,
            'data': funnel_data,
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ שגיאה ב-API מידע עסקי: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/api/insights')
@login_required
def api_insights():
    """API לתובנות עסקיות חכמות"""
    try:
        business_category = request.args.get('category')
        days_back = int(request.args.get('days', 30))
        
        # יצירת תובנות מתקדמות
        insights = insight_engine.generate_business_insights(
            business_category, days_back
        )
        
        return jsonify({
            'success': True,
            'data': insights,
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ שגיאה ב-API תובנות: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/api/churn_analysis')
@login_required
def api_churn_analysis():
    """API לניתוח סיכון עזיבת לקוחות"""
    try:
        days_back = int(request.args.get('days', 30))
        
        # ניתוח סיכון עזיבה
        churn_data = insight_engine.detect_churn_risk(days_back)
        
        return jsonify({
            'success': True,
            'data': churn_data,
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ שגיאה ב-API ניתוח עזיבה: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/api/growth_opportunities')
@login_required
def api_growth_opportunities():
    """API להזדמנויות צמיחה"""
    try:
        business_category = request.args.get('category')
        days_back = int(request.args.get('days', 30))
        
        # זיהוי הזדמנויות צמיחה
        opportunities = insight_engine.identify_growth_opportunities(
            business_category, days_back
        )
        
        return jsonify({
            'success': True,
            'data': opportunities,
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ שגיאה ב-API הזדמנויות צמיחה: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/api/trend_predictions')
@login_required
def api_trend_predictions():
    """API לחיזוי מגמות עסקיות"""
    try:
        business_category = request.args.get('category')
        forecast_days = int(request.args.get('forecast_days', 14))
        
        # חיזוי מגמות
        predictions = insight_engine.predict_business_trends(
            business_category, forecast_days
        )
        
        return jsonify({
            'success': True,
            'data': predictions,
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ שגיאה ב-API חיזוי מגמות: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/api/comprehensive_report')
@login_required
def api_comprehensive_report():
    """API לדו"ח תובנות מקיף"""
    try:
        business_category = request.args.get('category')
        days_back = int(request.args.get('days', 30))
        
        # דו"ח מקיף
        report = insight_engine.generate_comprehensive_insights_report(
            business_category, days_back
        )
        
        return jsonify({
            'success': True,
            'data': report,
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ שגיאה ב-API דו\"ח מקיף: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/api/swarm_status')
@login_required
def api_swarm_status():
    """API לסטטוס מערכת Swarm"""
    try:
        # קבלת סטטוס Swarm
        swarm_status = swarm_orchestrator.get_system_status()
        
        return jsonify({
            'success': True,
            'data': swarm_status,
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ שגיאה ב-API סטטוס Swarm: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500


@analytics_bp.route('/reports')
@login_required
def reports_page():
    """עמוד דוחות מתקדמים"""
    try:
        return render_template('admin/analytics_reports.html')
    except Exception as e:
        logger.error(f"❌ שגיאה בטעינת עמוד דוחות: {str(e)}")
        return jsonify({'error': str(e)}), 500


@analytics_bp.route('/insights')
@login_required
def insights_page():
    """עמוד תובנות עסקיות"""
    try:
        return render_template('admin/analytics_insights.html')
    except Exception as e:
        logger.error(f"❌ שגיאה בטעינת עמוד תובנות: {str(e)}")
        return jsonify({'error': str(e)}), 500


# רישום ה-Blueprint
def register_analytics_routes(app):
    """רישום נתיבי האנליטיקס"""
    try:
        app.register_blueprint(analytics_bp)
        logger.info("📊 Analytics dashboard routes registered successfully")
    except Exception as e:
        logger.error(f"❌ Failed to register analytics routes: {str(e)}")
        raise