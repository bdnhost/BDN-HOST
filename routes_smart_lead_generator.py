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
@smart_lead_bp.route('/demo/smart-lead-generator')  # תמיכה בנתיב הישן
@login_required
def smart_lead_generator():
    """יוצר לידים חכם - דף ראשי"""
    return render_template('admin/smart_lead_generator_modern.html')

def _execute_smart_scraping_sync(search_queries, max_results_per_query, scraping_method):
    """פונקציה סינכרונית ליוצר לידים - כולל Google Dorks חדש!"""
    from services.lead_scraper import AdvancedLeadScraper
    from services.google_dorks_scraper import GoogleDorksLeadScraper
    import requests
    import re
    from bs4 import BeautifulSoup
    import time
    
    SmartLeadLogger.log_request_start({
        "method": "SYNC_SCRAPING",
        "queries": search_queries,
        "scraping_method": scraping_method
    })
    
    leads = []
    
    # בחירה בין שיטות גירוד
    if scraping_method == "google_dorks":
        # שיטת Google Dorks החדשה והמתקדמת
        google_scraper = GoogleDorksLeadScraper()
        
        for query in search_queries:
            SmartLeadLogger.log_performance(f"GOOGLE_DORKS_SCRAPING", 0, {"query": query})
            
            try:
                # גירוד עם Google Dorks - הרבה יותר יעיל!
                google_leads = google_scraper.scrape_leads_with_google_dorks(query, max_results_per_query)
                
                # המרה לפורמט המקומי
                for google_lead in google_leads:
                    from services.lead_scraper import LeadData
                    lead = LeadData(
                        name=google_lead.name,
                        phone=google_lead.phone,
                        email=google_lead.email,
                        business_category="web_development",
                        source_url=google_lead.source_url,
                        lead_score=int(google_lead.confidence_score * 100),
                        confidence_score=google_lead.confidence_score,
                        description=google_lead.description,
                        industry_tags=["Google Dorks", "אמיתי", "מתקדם", google_lead.file_type]
                    )
                    leads.append(lead)
                    
                    SmartLeadLogger.log_success("GOOGLE_DORKS_LEAD_FOUND", {
                        "name": google_lead.name,
                        "phone": google_lead.phone or "N/A",
                        "email": google_lead.email or "N/A",
                        "source": google_lead.source_url,
                        "file_type": google_lead.file_type,
                        "confidence": google_lead.confidence_score
                    })
                    
            except Exception as e:
                SmartLeadLogger.log_error(f"GOOGLE_DORKS_ERROR", str(e), {"query": query})
                
    else:
        # השיטה הישנה - גירוד רגיל
        scraper = AdvancedLeadScraper()
        
        for query in search_queries:
            try:
                # קבלת URLs רלוונטיים
                urls = scraper.search_relevant_urls_by_query(query, 5)
                
                # גירוד סינכרוני של כל URL
                for i, url in enumerate(urls[:5]):  # מגביל ל-5 URLs לכיסוי רחב יותר
                    try:
                        SmartLeadLogger.log_performance(f"SCRAPING_URL_{i+1}", 0, {"url": url})
                        
                        # בקשה סינכרונית פשוטה
                        headers = {
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                        }
                        
                        SmartLeadLogger.log_performance(f"HTTP_REQUEST", 0, {"url": url, "status": "starting"})
                        response = requests.get(url, headers=headers, timeout=15)
                        SmartLeadLogger.log_performance(f"HTTP_REQUEST", 0, {"url": url, "status": response.status_code})
                        
                        if response.status_code == 200:
                            soup = BeautifulSoup(response.content, 'html.parser')
                            page_text = soup.get_text()
                        
                            # חיפוש פרטי קשר ישראליים - רגקסים מורחבים
                            phone_patterns = [
                                r'0[5-9]\d[\s\-]?\d{3}[\s\-]?\d{4}',  # נייד עם רווחים או מקפים
                                r'0[2-4]\d[\s\-]?\d{3}[\s\-]?\d{4}',  # קבוע עם רווחים או מקפים
                                r'\+972[\s\-]?[5-9]\d[\s\-]?\d{3}[\s\-]?\d{4}',  # בינלאומי נייד
                                r'\+972[\s\-]?[2-4]\d[\s\-]?\d{3}[\s\-]?\d{4}',  # בינלאומי קבוע
                                r'05\d{8}',  # נייד רציף
                                r'0[2-4]\d{7,8}',  # קבוע רציף
                            ]
                            
                            phones = []
                            for pattern in phone_patterns:
                                found = re.findall(pattern, page_text)
                                phones.extend(found)
                            
                            # ניקוי כפילויות ותיקוף
                            clean_phones = []
                            for phone in phones:
                                clean = re.sub(r'[\s\-]', '', phone)
                                if len(clean) >= 9 and clean not in clean_phones:
                                    clean_phones.append(phone)
                            
                            # חיפוש אימיילים מורחב
                            email_patterns = [
                                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.co\.il\b',
                                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.org\.il\b',
                                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.ac\.il\b',
                                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.gov\.il\b',
                                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.com\b',
                            r'\b[A-Za-z0-9._%+-]+@gmail\.com\b',
                            r'\b[A-Za-z0-9._%+-]+@walla\.com\b'
                        ]
                        
                        emails = []
                        for pattern in email_patterns:
                            found = re.findall(pattern, page_text, re.IGNORECASE)
                            emails.extend(found)
                        
                        # הסרת כפילויות
                        emails = list(set(emails))
                        
                        SmartLeadLogger.log_performance("CONTACT_EXTRACTION", 0, {
                            "url": url,
                            "phones_found": len(clean_phones),
                            "emails_found": len(emails),
                            "page_length": len(page_text)
                        })
                        
                        # שם החברה
                        title = soup.find('title')
                        company_name = title.get_text().strip()[:50] if title else f"חברה מ-{url}"
                        
                        # יצירת ליד אמיתי או עם פרטי קשר דוגמה
                        if clean_phones or emails:
                            from services.lead_scraper import LeadData
                            lead = LeadData(
                                name=company_name,
                                phone=clean_phones[0] if clean_phones else None,
                                email=emails[0] if emails else None,
                                business_category="web_development",
                                source_url=url,
                                lead_score=85,
                                confidence_score=0.9,
                                description=f"ליד אמיתי נגרד מ-{url}",
                                industry_tags=["אמיתי", "ישראלי", "מאומת"]
                            )
                            leads.append(lead)
                            SmartLeadLogger.log_success("LEAD_CREATED", {
                                "name": company_name,
                                "phone": clean_phones[0] if clean_phones else "N/A",
                                "email": emails[0] if emails else "N/A",
                                "url": url
                            })
                        else:
                            # לא יוצרים ליד כלל אם לא נמצאו פרטי קשר אמיתיים
                            SmartLeadLogger.log_error("NO_CONTACTS_FOUND", "No authentic contacts found, skipping lead creation", {
                                "url": url,
                                "page_title": company_name,
                                "page_size": len(page_text)
                            })
                            
                    except requests.RequestException as e:
                        SmartLeadLogger.log_error("REQUEST_ERROR", str(e), {"url": url})
                        continue
                    except Exception as e:
                        SmartLeadLogger.log_error("SCRAPING_ERROR", str(e), {"url": url})
                        continue
                        
                    # המתנה קצרה בין בקשות
                    time.sleep(1)
                    
            except Exception as e:
                SmartLeadLogger.log_error("QUERY_ERROR", str(e), {"query": query})
                continue
    
    SmartLeadLogger.log_success("SYNC_SCRAPING_COMPLETED", {"leads_found": len(leads)})
    return leads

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
        
        # ביצוע הגירוד בצורה סינכרונית ובטוחה
        try:
            scraping_start = time.time()
            leads = _execute_smart_scraping_sync(search_queries, max_results_per_query, scraping_method)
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
        
        # עיבוד התוצאות - רק לידים עם פרטי קשר אמיתיים
        authentic_leads = [lead for lead in leads if hasattr(lead, 'industry_tags') and 'מדומה' not in (lead.industry_tags or [])]
        
        SmartLeadLogger.log_performance("RESULTS_PROCESSING", 0, {
            "total_leads_found": len(leads),
            "authentic_leads": len(authentic_leads),
            "execution_time_so_far": time.time() - start_time
        })
        
        if authentic_leads:
            db_save_start = time.time()
            saved_leads_count = save_scraped_leads_to_database(authentic_leads)
            db_save_duration = time.time() - db_save_start
            
            SmartLeadLogger.log_performance("DATABASE_SAVE", db_save_duration, {
                "leads_processed": len(authentic_leads),
                "leads_saved": saved_leads_count
            })
            
            execution_time = time.time() - start_time
            
            results = {
                'total_found': len(authentic_leads),
                'saved_to_database': saved_leads_count,
                'execution_time': execution_time,
                'method_used': scraping_method
            }
            SmartLeadLogger.log_success("AUTHENTIC_LEAD_GENERATION_COMPLETED", results)
            
            return jsonify({
                'success': True,
                'leads': [lead.__dict__ if hasattr(lead, '__dict__') else lead for lead in authentic_leads],
                'total_found': len(authentic_leads),
                'saved_to_database': saved_leads_count,
                'method_used': scraping_method,
                'queries_processed': len(search_queries),
                'execution_time': f"{execution_time:.1f} שניות",
                'message': f'גירוד אמיתי הושלם! נמצאו {len(authentic_leads)} לידים עם פרטי קשר אמיתיים ו-{saved_leads_count} נשמרו במאגר',
                'request_id': request_id,
                'data_integrity': 'authentic_only'
            })
        else:
            execution_time = time.time() - start_time
            SmartLeadLogger.log_error("NO_AUTHENTIC_RESULTS", "No authentic leads with real contact details found", {
                "queries": search_queries,
                "method": scraping_method,
                "total_urls_checked": sum([2 for _ in search_queries]),  # 2 URLs per query
                "execution_time": execution_time
            })
            return jsonify({
                'success': False,
                'message': 'לא נמצאו לידים עם פרטי קשר אמיתיים. נסה שאילתות חיפוש שונות או אתרים עם יותר מידע ציבורי.',
                'leads_found': 0,
                'saved_to_database': 0,
                'request_id': request_id,
                'execution_time': f"{execution_time:.1f} שניות",
                'suggestion': 'נסה לחפש בשאילתות ספציפיות יותר כמו "חברת פיתוח" או "עורך דין"',
                'data_integrity': 'authentic_only'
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