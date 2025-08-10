"""
Smart Lead Generator Routes - Google Dorks Integration
מערכת יוצר לידים חכם עם תמיכה ב-Google Dorks
"""
import time
import re
import json
import requests
from datetime import datetime, timedelta
from bs4 import BeautifulSoup
from flask import Blueprint, request, jsonify, render_template
from flask_login import login_required, current_user
import logging

# Simple logger replacement
class SmartLeadLogger:
    @staticmethod
    def log_request_start(data):
        logging.info(f"Lead generation request started: {data}")
    
    @staticmethod
    def log_success(event, data=None):
        logging.info(f"SUCCESS - {event}: {data}")
    
    @staticmethod
    def log_error(event, message, data=None):
        logging.error(f"ERROR - {event}: {message} - {data}")
    
    @staticmethod
    def log_performance(event, duration, data=None):
        logging.info(f"PERFORMANCE - {event}: {duration}s - {data}")

smart_lead_bp = Blueprint('smart_lead', __name__, url_prefix='/admin')

def _execute_smart_scraping_sync(search_queries, max_results_per_query, scraping_method='httpx'):
    """ביצוע גירוד סינכרוני של לידים עם תמיכה ב-Google Dorks"""
    leads = []
    
    if scraping_method == 'google_dorks':
        # שיטת Google Dorks החדשה
        try:
            google_scraper = None
            try:
                from services.google_dorks_scraper import GoogleDorksScraper
                google_scraper = GoogleDorksScraper()
            except ImportError:
                SmartLeadLogger.log_error("GOOGLE_DORKS_UNAVAILABLE", "Google Dorks scraper not available")
                # החזרת לידים ריקים אם Google Dorks לא זמין
                return leads
            
            for query in search_queries:
                try:
                    google_leads = google_scraper.scrape_leads_by_query(query, max_results=5)
                    
                    for google_lead in google_leads:
                        from services.lead_scraper import LeadData
                        lead = LeadData(
                            name=google_lead.name,
                            phone=google_lead.phone,
                            email=google_lead.email,
                            business_category="web_development",
                            source_url=google_lead.source_url,
                            lead_score=google_lead.confidence_score * 100,
                            confidence_score=google_lead.confidence_score,
                            description=f"Google Dorks: {google_lead.file_type or 'אתר'} - {google_lead.description}",
                            industry_tags=["אמיתי", "Google Dorks", google_lead.file_type or "אתר"]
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
                    
        except ImportError:
            SmartLeadLogger.log_error("GOOGLE_DORKS_UNAVAILABLE", "Google Dorks scraper not available")
            
    else:
        # השיטה הישנה - גירוד רגיל  
        try:
            from services.lead_scraper import AdvancedLeadScraper
            scraper = AdvancedLeadScraper()
        except ImportError:
            SmartLeadLogger.log_error("LEAD_SCRAPER_UNAVAILABLE", "Lead scraper not available")
            return leads
        
        for query in search_queries:
            try:
                urls = scraper.search_relevant_urls_by_query(query, 5)
                
                for i, url in enumerate(urls[:5]):
                    try:
                        SmartLeadLogger.log_performance(f"SCRAPING_URL_{i+1}", 0, {"url": url})
                        
                        headers = {
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                        }
                        
                        response = requests.get(url, headers=headers, timeout=15)
                        
                        if response.status_code == 200:
                            soup = BeautifulSoup(response.content, 'html.parser')
                            page_text = soup.get_text()
                            
                            # חיפוש פרטי קשר ישראליים
                            phone_patterns = [
                                r'0[5-9]\d[\s\-]?\d{3}[\s\-]?\d{4}',
                                r'05\d{8}',
                                r'0[2-4]\d{7,8}',
                            ]
                            
                            phones = []
                            for pattern in phone_patterns:
                                found = re.findall(pattern, page_text)
                                phones.extend(found)
                            
                            clean_phones = []
                            for phone in phones:
                                clean = re.sub(r'[\s\-]', '', phone)
                                if len(clean) >= 9 and clean not in clean_phones:
                                    clean_phones.append(phone)
                            
                            # חיפוש אימיילים
                            email_patterns = [
                                r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.co\.il\b',
                                r'\b[A-Za-z0-9._%+-]+@gmail\.com\b',
                            ]
                            
                            emails = []
                            for pattern in email_patterns:
                                found = re.findall(pattern, page_text, re.IGNORECASE)
                                emails.extend(found)
                            
                            emails = list(set(emails))
                            
                            # שם החברה
                            title = soup.find('title')
                            company_name = title.get_text().strip()[:50] if title else f"חברה מ-{url}"
                            
                            # יצירת ליד רק אם יש פרטי קשר אמיתיים
                            if clean_phones or emails:
                                # יצירת ליד פשוט עם מילון
                                lead_data = {
                                    'name': company_name,
                                    'phone': clean_phones[0] if clean_phones else None,
                                    'email': emails[0] if emails else None,
                                    'business_category': "web_development",
                                    'source_url': url,
                                    'lead_score': 85,
                                    'confidence_score': 0.9,
                                    'description': f"ליד אמיתי נגרד מ-{url}",
                                    'industry_tags': ["אמיתי", "ישראלי", "מאומת"]
                                }
                                
                                # יצירת אובייקט LeadData או פשוט מילון
                                try:
                                    from services.lead_scraper import LeadData
                                    lead = LeadData(
                                        **lead_data
                                    )
                                    leads.append(lead)
                                except ImportError:
                                    # אם אין LeadData, ניצור אובייקט פשוט
                                    class SimpleLead:
                                        def __init__(self, **kwargs):
                                            for key, value in kwargs.items():
                                                setattr(self, key, value)
                                    
                                    lead = SimpleLead(**lead_data)
                                    leads.append(lead)
                                
                        time.sleep(1)
                        
                    except Exception as e:
                        SmartLeadLogger.log_error("SCRAPING_ERROR", str(e), {"url": url})
                        continue
                        
            except Exception as e:
                SmartLeadLogger.log_error("QUERY_ERROR", str(e), {"query": query})
                continue
    
    return leads

@smart_lead_bp.route('/api/smart-lead-generation', methods=['POST'])
@login_required
def smart_lead_generation():
    """API ליוצר לידים חכם - תיקון שגיאות JSON"""
    start_time = time.time()
    request_id = f"req_{int(time.time())}"
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'error': 'לא התקבלו נתוני JSON תקינים',
                'request_id': request_id
            }), 400
            
        search_queries = data.get('search_queries', [])
        max_results_per_query = data.get('max_results_per_query', 25)
        scraping_method = data.get('scraping_method', 'google_dorks')
        
        SmartLeadLogger.log_request_start({
            "request_id": request_id,
            "queries_count": len(search_queries),
            "max_results": max_results_per_query,
            "method": scraping_method
        })
        
        if not search_queries:
            return jsonify({
                'success': False,
                'error': 'לא צוינו שאילתות חיפוש',
                'request_id': request_id
            }), 400
        
        # ביצוע הגירוד
        try:
            leads = _execute_smart_scraping_sync(search_queries, max_results_per_query, scraping_method)
            
            # שמירה במאגר נתונים
            saved_count = 0
            if leads:
                try:
                    from services.lead_service import LeadService
                    lead_service = LeadService()
                    
                    for lead in leads:
                        try:
                            lead_service.save_lead_to_database(lead)
                            saved_count += 1
                        except Exception as save_error:
                            SmartLeadLogger.log_error("LEAD_SAVE_ERROR", str(save_error), {
                                "lead_name": lead.name,
                                "lead_phone": lead.phone
                            })
                            continue
                            
                except Exception as service_error:
                    SmartLeadLogger.log_error("LEAD_SERVICE_ERROR", str(service_error))
            
            execution_time = f"{time.time() - start_time:.2f} שניות"
            
            # הכנת תוצאות JSON
            leads_data = []
            for lead in leads[:10]:  # מגביל ל-10 תוצאות להצגה
                leads_data.append({
                    'name': lead.name,
                    'phone': lead.phone or 'לא זמין',
                    'email': lead.email or 'לא זמין',
                    'source_url': lead.source_url,
                    'lead_score': getattr(lead, 'lead_score', 0),
                    'confidence_score': getattr(lead, 'confidence_score', 0),
                    'description': getattr(lead, 'description', ''),
                    'industry_tags': getattr(lead, 'industry_tags', [])
                })
            
            SmartLeadLogger.log_success("LEAD_GENERATION_COMPLETED", {
                "total_leads": len(leads),
                "saved_leads": saved_count,
                "execution_time": execution_time,
                "method": scraping_method
            })
            
            return jsonify({
                'success': True,
                'leads': leads_data,
                'total_found': len(leads),
                'saved_to_database': saved_count,
                'execution_time': execution_time,
                'scraping_method': scraping_method,
                'request_id': request_id,
                'message': f'נמצאו {len(leads)} לידים איכותיים! {saved_count} נשמרו במאגר.'
            })
            
        except Exception as scraper_error:
            SmartLeadLogger.log_error("SCRAPER_EXECUTION_ERROR", str(scraper_error))
            return jsonify({
                'success': False,
                'error': f'שגיאה בהפעלת גירוד הלידים: {str(scraper_error)}',
                'request_id': request_id
            }), 500
        
    except Exception as e:
        SmartLeadLogger.log_error("API_ERROR", str(e), {"request_id": request_id})
        return jsonify({
            'success': False,
            'error': f'שגיאה כללית: {str(e)}',
            'request_id': request_id
        }), 500

@smart_lead_bp.route('/smart-lead-generator')
@login_required
def smart_lead_generator_page():
    """דף יוצר הלידים החכם"""
    return render_template('admin/smart_lead_generator_modern.html')

@smart_lead_bp.route('/api/smart-queries/generate', methods=['POST'])
@login_required
def generate_smart_queries():
    """API ליצירת שאילתות חכמות לפי קטגוריות"""
    try:
        data = request.get_json()
        if not data or 'categories' not in data:
            return jsonify({
                'success': False,
                'error': 'לא צוינו קטגוריות לחיפוש',
                'queries': []
            }), 400
            
        categories = data.get('categories', [])
        
        # מיפוי קטגוריות לשאילתות חכמות - Google Dorks מתקדמות
        category_queries = {
            'web_development': [
                # שאילתות חיפוש חכמות לפיתוח אתרים
                'site:co.il "צריכים אתר" OR "מחפשים מפתח" OR "פיתוח אתרים"',
                'filetype:pdf "השקעה טכנולוגיה" OR "סטארטאפ חדש" site:co.il',
                'intext:"דרוש מפתח" OR "Full Stack" OR "פיתוח אתרים" site:co.il',
                '"אתר אינטרנט חדש" OR "פלטפורמה דיגיטלית" site:co.il',
                'filetype:xlsx OR filetype:csv "חברות הייטק" OR "טכנולוגיה" site:co.il',
                '"בניית אתר" OR "עיצוב UX/UI" OR "פתרון דיגיטלי" site:co.il'
            ],
            'real_estate': [
                # שאילתות נדל"ן מתקדמות
                'site:co.il filetype:pdf "השקעות נדל״ן" OR "פרויקטים נדל״ן"',
                'intext:"משקיע נכסים" OR "רוכש דירות" OR "השקעה נדל״ן" site:co.il',
                '"קרן השקעות" OR "קבוצת השקעות" OR "פיתוח נכסים" site:co.il',
                'filetype:xlsx "רשימת לקוחות" OR "משקיעים" OR "נדל״ן" site:co.il',
                '"מתווך נכסים" OR "משרד תיווך" OR "יועץ השקעות" site:co.il',
                'site:co.il "מחפש השקעה" OR "פרויקט נדל״ן" OR "בניה וחסכון"'
            ],
            'education': [
                # שאילתות הדרכות וחינוך
                'site:co.il "הדרכות לעובדים" OR "קורסים מקצועיים" OR "הכשרה"',
                'filetype:pdf "תוכנית הדרכה" OR "הכשרת צוות" site:co.il',
                'intext:"מנהל HR" OR "משאבי אנוש" OR "פיתוח עובדים" site:co.il',
                '"סדנאות מקצועיות" OR "הדרכות ניהול" OR "קורס מנהלים" site:co.il',
                'filetype:xlsx "עובדים" OR "הדרכות" OR "קורסים" site:co.il',
                'site:co.il "השתלמות מקצועית" OR "הכשרת צוותים" OR "יועץ ארגוני"'
            ],
            'marketing': [
                # שאילתות שיווק דיגיטלי מתקדמות
                'site:co.il "שיווק דיגיטלי" OR "קידום אתרים" OR "מדיה חברתית"',
                'filetype:pdf "אסטרטגיית שיווק" OR "תוכנית שיווק" site:co.il',
                'intext:"מנהל שיווק" OR "יועץ שיווק" OR "קמפיין פרסום" site:co.il',
                '"גוגל אדס" OR "פייסבוק אדס" OR "SEM/SEO" OR "שיווק תוכן" site:co.il',
                'filetype:xlsx "לידים" OR "קמפיינים" OR "שיווק" site:co.il',
                'site:co.il "מחפש שיווק" OR "צריך פרסום" OR "יועץ דיגיטל"'
            ]
        }
        
        # שאילתות Google Dorks כלליות חכמות
        advanced_dorks = [
            'site:co.il filetype:pdf "תוכנית עסקית" OR "מצגת השקעה"',
            'site:co.il filetype:xlsx "רשימת לקוחות" OR "אנשי קשר"',
            'intext:"מנכ״ל" OR "מנהל כללי" OR "בעלים" site:co.il',
            'site:co.il "חברה חדשה" OR "סטארטאפ" OR "יזמות"',
            'filetype:csv OR filetype:xlsx "טלפון" OR "אימייל" site:co.il'
        ]
        
        # איסוף שאילתות עבור הקטגוריות הנבחרות
        generated_queries = []
        for category in categories:
            if category in category_queries:
                generated_queries.extend(category_queries[category])
        
        # הוספת Google Dorks מתקדמות אם צריך עוד שאילתות
        if len(generated_queries) < 10:
            generated_queries.extend(advanced_dorks[:5])
            
        # שאילתות כלליות נוספות אם עדיין לא מספיק
        if len(generated_queries) < 12:
            general_queries = [
                'site:co.il "מחפש ספק" OR "מחפשים שירות"',
                'site:co.il "צוות ניהול" OR "הנהלה" filetype:pdf',
                'intext:"למכירה" OR "להשקעה" OR "עסק למכירה" site:co.il'
            ]
            generated_queries.extend(general_queries)
        
        # הגבלת מספר השאילתות
        generated_queries = generated_queries[:15]
        
        SmartLeadLogger.log_success("SMART_QUERIES_GENERATED", {
            "categories": categories,
            "queries_count": len(generated_queries)
        })
        
        return jsonify({
            'success': True,
            'queries': generated_queries,
            'categories_processed': categories,
            'query_types': {
                'google_dorks': len([q for q in generated_queries if 'site:' in q or 'filetype:' in q or 'intext:' in q]),
                'regular_queries': len([q for q in generated_queries if 'site:' not in q and 'filetype:' not in q and 'intext:' not in q])
            },
            'message': f'🔥 נוצרו {len(generated_queries)} שאילתות Google Dorks מתקדמות!'
        })
        
    except Exception as e:
        SmartLeadLogger.log_error("SMART_QUERIES_ERROR", str(e))
        return jsonify({
            'success': False,
            'error': f'שגיאה ביצירת שאילתות: {str(e)}',
            'queries': []
        }), 500

def register_smart_lead_routes(app):
    """רישום נתיבי יוצר הלידים החכם"""
    app.register_blueprint(smart_lead_bp)
    SmartLeadLogger.log_success("Smart lead generator routes registered successfully")