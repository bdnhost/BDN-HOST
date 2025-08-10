"""
מערכת יוצר לידים חכם - פשוטה ומאוחדת
נתיב אחד יחיד ללא דמו או הסחות דעת
עם שכבת לוגים מתקדמת ופתרון אלגנטי לבעיות async
"""
import json
import logging
import time
import threading
import concurrent.futures
from datetime import datetime
from typing import List, Dict, Any
from functools import wraps

from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required

from services.lead_scraper import AdvancedLeadScraper, LeadData
from models import Lead, db, Brand, Product, PhoneNumber, LeadStatus
from services.lead_service import create_lead_from_external_source

# הגדרת מערכת לוגים מתקדמת
logger = logging.getLogger(__name__)
error_logger = logging.getLogger(f'{__name__}.errors')
performance_logger = logging.getLogger(f'{__name__}.performance')

class SmartLeadLogger:
    """מחלקה לניטור ולוגים מתקדמים עבור מערכת יוצר הלידים"""
    
    @staticmethod
    def log_request_start(request_data: dict):
        logger.info(f"🚀 SMART_LEAD_REQUEST_START: {json.dumps(request_data, ensure_ascii=False)}")
    
    @staticmethod
    def log_error(error_type: str, error_msg: str, context: dict = None):
        error_data = {
            "error_type": error_type,
            "error_message": error_msg,
            "context": context or {},
            "timestamp": datetime.now().isoformat()
        }
        error_logger.error(f"❌ SMART_LEAD_ERROR: {json.dumps(error_data, ensure_ascii=False)}")
    
    @staticmethod
    def log_performance(operation: str, duration: float, details: dict = None):
        perf_data = {
            "operation": operation,
            "duration_seconds": duration,
            "details": details or {},
            "timestamp": datetime.now().isoformat()
        }
        performance_logger.info(f"⚡ SMART_LEAD_PERFORMANCE: {json.dumps(perf_data, ensure_ascii=False)}")
    
    @staticmethod
    def log_success(operation: str, results: dict):
        logger.info(f"✅ SMART_LEAD_SUCCESS: {operation} - {json.dumps(results, ensure_ascii=False)}")

def safe_async_executor(func):
    """דקורטור לביצוע בטוח של פונקציות async בתוך Flask"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            # יצירת thread pool נפרד לביצוע המשימה
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(func, *args, **kwargs)
                result = future.result(timeout=300)  # timeout של 5 דקות
                return result
        except concurrent.futures.TimeoutError:
            SmartLeadLogger.log_error("TIMEOUT_ERROR", "Operation timed out after 5 minutes")
            raise Exception("פעולת הגירוד נמשכה יותר מדי זמן - נפסקה מסיבות ביטחון")
        except Exception as e:
            SmartLeadLogger.log_error("ASYNC_EXECUTION_ERROR", str(e))
            raise
    return wrapper

# יצירת Blueprint
smart_lead_bp = Blueprint('smart_lead', __name__)

def save_scraped_leads_to_database(scraped_leads):
    """שמירת לידים שנגרדו למאגר הנתונים הרשמי"""
    saved_count = 0
    
    if not scraped_leads:
        return saved_count
        
    try:
        for lead_data in scraped_leads:
            # וידוא שיש מספר טלפון
            phone = lead_data.get('phone') if isinstance(lead_data, dict) else lead_data.phone
            name = lead_data.get('name', 'לא צוין') if isinstance(lead_data, dict) else lead_data.name
            email = lead_data.get('email') if isinstance(lead_data, dict) else lead_data.email
            business_category = lead_data.get('business_category', 'other') if isinstance(lead_data, dict) else lead_data.business_category
            
            if not phone:
                continue
                
            # יצירת הליד
            new_lead = create_lead_from_external_source(
                phone_number=phone,
                name=name,
                email=email,
                business_category=business_category,
                source="smart_scraper",
                notes=f"ליד נגרד מהאינטרנט\nציון איכות: {lead_data.get('lead_score', 0) if isinstance(lead_data, dict) else getattr(lead_data, 'lead_score', 0)}%"
            )
            
            if new_lead:
                saved_count += 1
                logger.info(f"ליד נשמר בהצלחה: {name} - {phone}")
                
    except Exception as e:
        logger.error(f"שגיאה בשמירת לידים: {str(e)}")
    
    return saved_count

@smart_lead_bp.route('/admin/smart-lead-generator')
@login_required
def smart_lead_generator():
    """יוצר לידים חכם - דף ראשי"""
    return render_template('admin/smart_lead_generator_modern.html')

@safe_async_executor
def _execute_smart_scraping(search_queries, max_results_per_query, scraping_method):
    """פונקציה פנימית לביצוע הגירוד בצורה בטוחה"""
    import asyncio
    
    async def run_scraper():
        scraper = AdvancedLeadScraper()
        return await scraper.smart_lead_generator(
            search_queries, 
            max_results_per_query, 
            scraping_method
        )
    
    # הרצה בלולאה נפרדת כדי למנוע התנגשויות
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(run_scraper())
    finally:
        loop.close()

@smart_lead_bp.route('/api/smart-lead-generation', methods=['POST'])
@login_required
def smart_lead_generation():
    """API ליוצר לידים חכם - עם פתרון אלגנטי לבעיות async"""
    start_time = time.time()
    request_id = f"req_{int(time.time())}"
    
    try:
        # לוג תחילת הבקשה
        data = request.get_json()
        search_queries = data.get('search_queries', [])
        max_results_per_query = data.get('max_results_per_query', 25)
        scraping_method = data.get('scraping_method', 'httpx')
        
        request_data = {
            "request_id": request_id,
            "queries_count": len(search_queries),
            "max_results": max_results_per_query,
            "method": scraping_method
        }
        SmartLeadLogger.log_request_start(request_data)
        
        # וולידציה
        if not search_queries:
            SmartLeadLogger.log_error("VALIDATION_ERROR", "No search queries provided")
            return jsonify({
                'success': False,
                'error': 'לא צוינו שאילתות חיפוש',
                'request_id': request_id
            }), 400
        
        # ביצוע הגירוד בצורה בטוחה
        try:
            scraping_start = time.time()
            leads = _execute_smart_scraping(search_queries, max_results_per_query, scraping_method)
            scraping_duration = time.time() - scraping_start
            
            SmartLeadLogger.log_performance("SCRAPING_EXECUTION", scraping_duration, {
                "queries_count": len(search_queries),
                "leads_found": len(leads) if leads else 0,
                "method": scraping_method
            })
            
        except Exception as scraper_error:
            SmartLeadLogger.log_error("SCRAPER_EXECUTION_ERROR", str(scraper_error), {
                "queries": search_queries,
                "method": scraping_method
            })
            return jsonify({
                'success': False,
                'error': f'שגיאה בהפעלת גירוד הלידים: {str(scraper_error)}',
                'details': 'נכשל בביצוע הגירוד',
                'request_id': request_id
            }), 500
        
        # עיבוד התוצאות
        if leads:
            db_save_start = time.time()
            saved_leads_count = save_scraped_leads_to_database(leads)
            db_save_duration = time.time() - db_save_start
            
            SmartLeadLogger.log_performance("DATABASE_SAVE", db_save_duration, {
                "leads_processed": len(leads),
                "leads_saved": saved_leads_count
            })
            
            execution_time = time.time() - start_time
            
            results = {
                'total_found': len(leads),
                'saved_to_database': saved_leads_count,
                'execution_time': execution_time,
                'method_used': scraping_method
            }
            SmartLeadLogger.log_success("LEAD_GENERATION_COMPLETED", results)
            
            return jsonify({
                'success': True,
                'leads': [lead.__dict__ if hasattr(lead, '__dict__') else lead for lead in leads],
                'total_found': len(leads),
                'saved_to_database': saved_leads_count,
                'method_used': scraping_method,
                'queries_processed': len(search_queries),
                'execution_time': f"{execution_time:.1f} שניות",
                'message': f'גירוד הושלם! נמצאו {len(leads)} לידים איכותיים ו-{saved_leads_count} נשמרו במאגר',
                'request_id': request_id
            })
        else:
            SmartLeadLogger.log_error("NO_RESULTS_ERROR", "No quality leads found", {
                "queries": search_queries,
                "method": scraping_method
            })
            return jsonify({
                'success': False,
                'message': 'לא נמצאו לידים איכותיים עבור השאילתות שצוינו',
                'leads_found': 0,
                'saved_to_database': 0,
                'request_id': request_id
            })
            
    except Exception as e:
        SmartLeadLogger.log_error("GENERAL_API_ERROR", str(e), {
            "request_data": request.get_json() if request.is_json else "No JSON data"
        })
        return jsonify({
            'success': False,
            'error': f'שגיאה כללית בגירוד לידים: {str(e)}',
            'request_id': request_id
        }), 500

@smart_lead_bp.route('/api/smart-queries/generate', methods=['POST'])
def generate_smart_queries():
    """יצירת שאילתות חכמות על בסיס קטגוריות"""
    try:
        data = request.get_json()
        categories = data.get('categories', [])
        
        if not categories:
            return jsonify({
                'success': False,
                'error': 'לא צוינו קטגוריות'
            }), 400
            
        # יצירת שאילתות לפי קטגוריות
        all_queries = []
        category_keywords = {
            'web_development': ['פיתוח אתרים', 'עיצוב UI/UX', 'חנות אונליין', 'מערכות ניהול', 'אפליקציות'],
            'real_estate': ['נדלן', 'השקעות נכסים', 'ניהול נכסים', 'תיווך נדלן', 'פרויקטים נדלניים'],
            'education': ['הדרכות', 'קורסים מקצועיים', 'ייעוץ עסקי', 'הכשרות', 'סדנאות'],
            'marketing': ['שיווק דיגיטלי', 'פרסום ברשת', 'קמפיינים', 'קידום אתרים', 'ניהול מדיה חברתית']
        }
        
        for category in categories:
            if category in category_keywords:
                keywords = category_keywords[category]
                for keyword in keywords:
                    category_queries = [
                        f"מחפשים {keyword}",
                        f"זקוקים ל{keyword}",
                        f"מתעניינים ב{keyword}",
                        f"רוצים {keyword}",
                        f"צריכים {keyword}"
                    ]
                    all_queries.extend(category_queries[:2])  # מגביל ל-2 שאילתות לכל מילת מפתח
        
        return jsonify({
            'success': True,
            'queries': all_queries[:30],  # מגביל ל-30 שאילתות
            'categories_processed': len(categories)
        })
        
    except Exception as e:
        logger.error(f"Error generating smart queries: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה ביצירת שאילתות: {str(e)}'
        }), 500

def register_smart_lead_routes(app):
    """רישום נתיבי יוצר הלידים החכם"""
    app.register_blueprint(smart_lead_bp)
    logger.info("Smart lead generator routes registered successfully")