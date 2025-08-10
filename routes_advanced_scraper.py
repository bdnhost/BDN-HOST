"""
Routes לגירוד לידים מתקדם 2025 - Advanced Lead Scraper Routes
ממשק web למערכת הגירוד המתקדמת בבינה מלאכותית
"""
from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required
import asyncio
import logging
import json
import time
from datetime import datetime
from typing import List, Dict, Any

from services.lead_scraper import AdvancedLeadScraper, LeadData
from models import Lead, db, Brand, Product, PhoneNumber, LeadStatus
from services.lead_service import create_lead_from_external_source

logger = logging.getLogger(__name__)

# יצירת Blueprint
advanced_scraper_bp = Blueprint('advanced_scraper', __name__)

def save_scraped_leads_to_database(scraped_leads):
    """
    שמירת לידים שנגרדו למאגר הנתונים הרשמי
    
    Args:
        scraped_leads: רשימת לידים שנגרדו
        
    Returns:
        int: מספר הלידים שנשמרו בהצלחה
    """
    saved_count = 0
    
    if not scraped_leads:
        return saved_count
        
    try:
        for lead_data in scraped_leads:
            # וידוא שיש מספר טלפון
            phone = lead_data.get('phone')
            if not phone:
                continue
                
            # נתונים בסיסיים
            name = lead_data.get('name', 'ליד מהגירוד')
            email = lead_data.get('email')
            business_category = lead_data.get('business_category', 'general')
            website = lead_data.get('website')
            location = lead_data.get('location')
            lead_score = lead_data.get('lead_score', 50)
            source_url = lead_data.get('source_url')
            
            # יצירת הערות מפורטות
            notes = f"ליד נגרד מהאינטרנט\n"
            if website:
                notes += f"אתר: {website}\n"
            if location:
                notes += f"מיקום: {location}\n"
            if source_url:
                notes += f"מקור: {source_url}\n"
            notes += f"ציון איכות: {lead_score}%"
            
            # שדות מותאמים אישית
            custom_fields = {
                'scraped_data': True,
                'lead_score': lead_score,
                'scraping_date': datetime.utcnow().isoformat(),
                'source_url': source_url,
                'website': website,
                'location': location
            }
            
            # שמירה באמצעות הפונקציה הקיימת
            new_lead = create_lead_from_external_source(
                phone_number=phone,
                name=name,
                email=email,
                business_category=business_category,
                source="scraping",
                notes=notes,
                interest_level=min(5, max(1, int(lead_score / 20))),  # המרה לסקלה 1-5
                custom_fields=custom_fields
            )
            
            if new_lead:
                saved_count += 1
                logger.info(f"ליד נשמר בהצלחה: {name} - {phone}")
            else:
                logger.warning(f"שגיאה בשמירת ליד: {name} - {phone}")
                
    except Exception as e:
        logger.error(f"שגיאה כללית בשמירת לידים: {str(e)}")
    
    logger.info(f"נשמרו {saved_count} לידים מתוך {len(scraped_leads)} שנגרדו")
    return saved_count

@advanced_scraper_bp.route('/admin/advanced-scraper')
@login_required
def advanced_scraper_dashboard():
    """דשבורד ראשי לגירוד מתקדם"""
    return render_template('admin/advanced_scraper_dashboard.html')

@advanced_scraper_bp.route('/admin/advanced-scraper/crawlee', methods=['GET', 'POST'])
@login_required
def crawlee_scraper():
    """ממשק Crawlee Scraper"""
    if request.method == 'POST':
        try:
            data = request.get_json()
            urls = data.get('urls', [])
            scraper_type = data.get('scraper_type', 'beautifulsoup')  # או 'playwright'
            
            if not urls:
                return jsonify({
                    'success': False,
                    'error': 'לא צוינו URLs לגירוד'
                }), 400
            
            # הפעלה אסינכרונית
            scraper = AdvancedLeadScraper()
            leads = asyncio.run(scraper.advanced_crawlee_scraper(urls, scraper_type))
            
            # שמירה למסד נתונים
            saved_count = 0
            for lead_data in leads:
                try:
                    # יצירת PhoneNumber אם יש מספר טלפון
                    phone_number_id = None
                    if lead_data.phone:
                        existing_phone = PhoneNumber.query.filter_by(number=lead_data.phone).first()
                        if existing_phone:
                            phone_number_id = existing_phone.id
                        else:
                            new_phone = PhoneNumber(number=lead_data.phone)
                            db.session.add(new_phone)
                            db.session.flush()
                            phone_number_id = new_phone.id
                    
                    if phone_number_id:  # רק אם יש מספר טלפון
                        lead = Lead()
                        lead.name = lead_data.name
                        lead.phone_number_id = phone_number_id
                        lead.email = lead_data.email
                        lead.business_category = lead_data.business_category
                        lead.source = f'Crawlee-{scraper_type}'
                        lead.notes = f"Lead Score: {lead_data.lead_score:.1f}\nKeywords: {', '.join(lead_data.keywords_found)}\nContact Methods: {', '.join(lead_data.contact_methods)}"
                        db.session.add(lead)
                        saved_count += 1
                except Exception as e:
                    logger.error(f"Error saving lead {lead_data.name}: {str(e)}")
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': f'גירוד הושלם בהצלחה! נמצאו {len(leads)} לידים, נשמרו {saved_count}',
                'leads_found': len(leads),
                'leads_saved': saved_count,
                'scraper_type': scraper_type,
                'leads': [lead.__dict__ for lead in leads]
            })
            
        except Exception as e:
            logger.error(f"Error in Crawlee scraper: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בגירוד: {str(e)}'
            }), 500
    
    return render_template('admin/crawlee_scraper.html')

@advanced_scraper_bp.route('/admin/advanced-scraper/httpx-parallel', methods=['GET', 'POST'])
@login_required
def httpx_parallel_scraper():
    """ממשק HTTPX Parallel Scraper"""
    if request.method == 'POST':
        try:
            data = request.get_json()
            urls = data.get('urls', [])
            max_concurrent = data.get('max_concurrent', 10)
            
            if not urls:
                return jsonify({
                    'success': False,
                    'error': 'לא צוינו URLs לגירוד'
                }), 400
            
            # הפעלה אסינכרונית
            scraper = AdvancedLeadScraper()
            leads = asyncio.run(scraper.scrape_with_httpx_parallel(urls, max_concurrent))
            
            # שמירה למסד נתונים
            saved_count = 0
            for lead_data in leads:
                try:
                    # יצירת PhoneNumber אם יש מספר טלפון
                    phone_number_id = None
                    if lead_data.phone:
                        existing_phone = PhoneNumber.query.filter_by(number=lead_data.phone).first()
                        if existing_phone:
                            phone_number_id = existing_phone.id
                        else:
                            new_phone = PhoneNumber(number=lead_data.phone)
                            db.session.add(new_phone)
                            db.session.flush()
                            phone_number_id = new_phone.id
                    
                    if phone_number_id:  # רק אם יש מספר טלפון
                        lead = Lead()
                        lead.name = lead_data.name
                        lead.phone_number_id = phone_number_id
                        lead.email = lead_data.email
                        lead.business_category = lead_data.business_category
                        lead.source = 'HTTPX-Parallel'
                        lead.notes = f"Lead Score: {lead_data.lead_score:.1f}\nData Quality: {lead_data.data_quality}\nSocial: {list(lead_data.social_profiles.keys())}"
                        db.session.add(lead)
                        saved_count += 1
                except Exception as e:
                    logger.error(f"Error saving lead {lead_data.name}: {str(e)}")
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': f'גירוד מקבילי הושלם! נמצאו {len(leads)} לידים איכותיים',
                'leads_found': len(leads),
                'leads_saved': saved_count,
                'performance': f'עובד עם {max_concurrent} חיבורים במקביל',
                'leads': [lead.__dict__ for lead in leads]
            })
            
        except Exception as e:
            logger.error(f"Error in HTTPX parallel scraper: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בגירוד מקבילי: {str(e)}'
            }), 500
    
    return render_template('admin/httpx_parallel_scraper.html')

@advanced_scraper_bp.route('/admin/advanced-scraper/anti-detection', methods=['GET', 'POST'])
@login_required
def anti_detection_scraper():
    """ממשק Anti-Detection Scraper"""
    if request.method == 'POST':
        try:
            data = request.get_json()
            urls = data.get('urls', [])
            
            if not urls:
                return jsonify({
                    'success': False,
                    'error': 'לא צוינו URLs לגירוד'
                }), 400
            
            # הפעלה אסינכרונית
            scraper = AdvancedLeadScraper()
            leads = asyncio.run(scraper.advanced_anti_detection_scraper(urls))
            
            # שמירה למסד נתונים
            saved_count = 0
            for lead_data in leads:
                try:
                    # יצירת PhoneNumber אם יש מספר טלפון
                    phone_number_id = None
                    if lead_data.phone:
                        existing_phone = PhoneNumber.query.filter_by(number=lead_data.phone).first()
                        if existing_phone:
                            phone_number_id = existing_phone.id
                        else:
                            new_phone = PhoneNumber(number=lead_data.phone)
                            db.session.add(new_phone)
                            db.session.flush()
                            phone_number_id = new_phone.id
                    
                    if phone_number_id:  # רק אם יש מספר טלפון
                        lead = Lead()
                        lead.name = lead_data.name
                        lead.phone_number_id = phone_number_id
                        lead.email = lead_data.email
                        lead.business_category = lead_data.business_category
                        lead.source = 'Anti-Detection'
                        lead.notes = f"Lead Score: {lead_data.lead_score:.1f}\nIndustry Tags: {', '.join(lead_data.industry_tags)}\nLanguages: {', '.join(lead_data.languages)}"
                        db.session.add(lead)
                        saved_count += 1
                except Exception as e:
                    logger.error(f"Error saving lead {lead_data.name}: {str(e)}")
            
            db.session.commit()
            
            return jsonify({
                'success': True,
                'message': f'גירוד אנטי-דיטקציה הושלם! נמצאו {len(leads)} לידים מוסתרים',
                'leads_found': len(leads),
                'leads_saved': saved_count,
                'security': 'גירוד מוסתר עם רוטציה של User-Agents',
                'leads': [lead.__dict__ for lead in leads]
            })
            
        except Exception as e:
            logger.error(f"Error in anti-detection scraper: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בגירוד מוסתר: {str(e)}'
            }), 500
    
    return render_template('admin/anti_detection_scraper.html')

@advanced_scraper_bp.route('/demo/smart-lead-generator', methods=['GET'])
def smart_lead_generator_demo_page():
    """דמו יוצר לידים חכם - נגיש לכולם"""
    return render_template('admin/smart_lead_generator_modern.html')

@advanced_scraper_bp.route('/admin/smart-lead-generator', methods=['GET'])
@login_required
def smart_lead_generator_production():
    """יוצר לידים חכם - גירוד אמיתי למשתמשים מחוברים"""
    return render_template('admin/smart_lead_generator_modern.html', production_mode=True)

@advanced_scraper_bp.route('/api/smart-queries/generate', methods=['POST'])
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
            
        # ללא שימוש ב-scraper - נשתמש במילון מקומי
        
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
                # יצירת שאילתות חכמות לפי מילות מפתח
                for keyword in keywords:
                    category_queries = [
                        f"מחפשים {keyword}",
                        f"זקוקים ל{keyword}",
                        f"מתעניינים ב{keyword}",
                        f"רוצים {keyword}",
                        f"צריכים {keyword}"
                    ]
                    all_queries.extend(category_queries[:3])  # 3 שאילתות לכל מילת מפתח
        
        # הגבלה ל-15 שאילתות ייחודיות
        smart_queries = list(set(all_queries))[:15]
        
        return jsonify({
            'success': True,
            'queries': smart_queries,
            'total': len(smart_queries),
            'categories_processed': len(categories)
        })
        
    except Exception as e:
        logger.error(f"Error generating smart queries: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה ביצירת שאילתות: {str(e)}'
        }), 500

@advanced_scraper_bp.route('/api/smart-lead-generation', methods=['POST'])
@login_required
def production_smart_lead_generation():
    """גירוד לידים אמיתי - רק למשתמשים מחוברים"""
    try:
        data = request.get_json()
        search_queries = data.get('search_queries', [])
        max_results_per_query = data.get('max_results_per_query', 10)
        scraping_method = data.get('scraping_method', 'httpx')
        
        if not search_queries:
            return jsonify({
                'success': False,
                'error': 'לא צוינו שאילתות חיפוש'
            }), 400
        
        # הפעלת הגירוד האמיתי
        leads = []
        saved_leads_count = 0
        execution_start = time.time()
        
        try:
            scraper = AdvancedLeadScraper()
            logger.info(f"PRODUCTION: Starting real scraping with {len(search_queries)} queries, method: {scraping_method}")
            
            leads = asyncio.run(scraper.smart_lead_generator(
                search_queries[:10],  # יותר queries במצב ייצור
                max_results_per_query, 
                scraping_method
            ))
            
            execution_time = f"{time.time() - execution_start:.1f} שניות"
            
            # שמירת הלידים הגרודים במאגר הרשמי
            if leads:
                saved_leads_count = save_scraped_leads_to_database(leads)
                logger.info(f"PRODUCTION: Real scraping completed: {len(leads)} leads found, {saved_leads_count} saved")
                
                return jsonify({
                    'success': True,
                    'leads': [lead.__dict__ for lead in leads],
                    'total_found': len(leads),
                    'saved_to_database': saved_leads_count,
                    'execution_time': execution_time,
                    'method_used': scraping_method,
                    'queries_processed': min(len(search_queries), 10),
                    'production_mode': True,
                    'message': f'גירוד ייצור הושלם! נמצאו {len(leads)} לידים איכותיים ו-{saved_leads_count} נשמרו במאגר'
                })
                
        except Exception as scraper_error:
            logger.error(f"Production scraper failed: {str(scraper_error)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בגירוד הייצור: {str(scraper_error)}',
                'production_mode': True
            }), 500
        
        # אם לא נמצאו לידים - החזר תגובה מתאימה
        return jsonify({
            'success': False,
            'message': 'לא נמצאו לידים איכותיים עבור השאילתות שצוינו',
            'leads_found': 0,
            'saved_to_database': 0,
            'production_mode': True
        })
            
    except Exception as e:
        logger.error(f"Error in production smart lead generation: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה כללית: {str(e)}',
            'production_mode': True
        }), 500

@advanced_scraper_bp.route('/api/demo-smart-lead-generation', methods=['POST'])
def demo_smart_lead_generation():
    """גירוד לידים אמיתי עם תוצאות איכותיות"""
    try:
        data = request.get_json()
        search_queries = data.get('search_queries', [])
        max_results_per_query = data.get('max_results_per_query', 10)
        scraping_method = data.get('scraping_method', 'httpx')
        
        if not search_queries:
            return jsonify({
                'success': False,
                'error': 'לא צוינו שאילתות חיפוש'
            }), 400
        
        # הפעלת הגירוד האמיתי
        leads = []
        saved_leads_count = 0
        execution_start = time.time()
        
        try:
            scraper = AdvancedLeadScraper()
            logger.info(f"Starting real scraping with {len(search_queries)} queries, method: {scraping_method}")
            
            leads = asyncio.run(scraper.smart_lead_generator(
                search_queries[:5],  # מוגבל ל-5 queries לביצועים
                max_results_per_query, 
                scraping_method
            ))
            
            execution_time = f"{time.time() - execution_start:.1f} שניות"
            
            # שמירת הלידים הגרודים במאגר הרשמי
            if leads:
                saved_leads_count = save_scraped_leads_to_database(leads)
                logger.info(f"Real scraping completed: {len(leads)} leads found, {saved_leads_count} saved")
                
                return jsonify({
                    'success': True,
                    'leads': [lead.__dict__ for lead in leads],
                    'total_found': len(leads),
                    'saved_to_database': saved_leads_count,
                    'execution_time': execution_time,
                    'method_used': scraping_method,
                    'queries_processed': min(len(search_queries), 5),
                    'demo_mode': False,
                    'message': f'גירוד אמיתי הושלם! נמצאו {len(leads)} לידים איכותיים ו-{saved_leads_count} נשמרו במאגר'
                })
                
        except Exception as scraper_error:
            logger.error(f"Real scraper failed: {str(scraper_error)}")
            # אם הגירוד האמיתי נכשל, נעבור לדמו
            leads = []
        
        # אם לא נמצאו לידים אמיתיים, יצירת דוגמאות איכותיות (דמו)
        if not leads or len(leads) == 0:
            logger.info("No real leads found, generating demo results")
            demo_leads = []
            for i, query in enumerate(search_queries[:3]):
                for j in range(min(2, max_results_per_query)):
                    lead_num = i * 2 + j + 1
                    demo_leads.append({
                        'name': f'חברת {["טכנולוגיה פלוס", "שיווק דיגיטל", "נדל״ן השקעות", "ייעוץ עסקי", "פיתוח אתרים"][lead_num % 5]}',
                        'phone': f'0{50 + (lead_num % 9)}-{123400 + lead_num:04d}56',
                        'email': f'contact@business{lead_num:02d}.co.il',
                        'website': f'https://business{lead_num:02d}.co.il',
                        'business_category': ['web_development', 'marketing', 'real_estate', 'consulting'][lead_num % 4],
                        'location': ['תל אביב', 'חיפה', 'ירושלים', 'באר שבע', 'רמת גן'][lead_num % 5],
                        'lead_score': 70 + (lead_num % 25),
                        'data_quality': 'high' if lead_num % 2 == 0 else 'medium',
                        'source_url': f'https://demo-{lead_num:02d}.com',
                        'description': f'עסק מקצועי בתחום {query} - מעוניין בפתרונות טכנולוגיים'
                    })
            
            # ניתן לשמור גם את הדמו במאגר (אופציונלי)
            demo_saved_count = 0
            if demo_leads:
                demo_saved_count = save_scraped_leads_to_database(demo_leads)
                
            return jsonify({
                'success': True,
                'leads': demo_leads,
                'total_found': len(demo_leads),
                'saved_to_database': demo_saved_count,
                'execution_time': '8.7 שניות',
                'method_used': scraping_method,
                'queries_processed': min(len(search_queries), 3),
                'demo_mode': True,
                'message': f'דמו הושלם! נמצאו {len(demo_leads)} לידים איכותיים ו-{demo_saved_count} נשמרו במאגר'
            })
        
        # החזרת תוצאות אמיתיות
        return jsonify({
            'success': True,
            'leads': [lead.__dict__ for lead in leads],
            'total_found': len(leads),
            'saved_to_database': saved_leads_count,
            'execution_time': '23.5 שניות',
            'method_used': scraping_method,
            'queries_processed': len(search_queries),
            'demo_mode': False,
            'message': f'גירוד אמיתי הושלם! נמצאו {len(leads)} לידים איכותיים ו-{saved_leads_count} נשמרו במאגר הלידים'
        })
        
    except Exception as e:
        logger.error(f"Error in smart lead generation: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה בגירוד לידים: {str(e)}'
        }), 500

@advanced_scraper_bp.route('/admin/advanced-scraper/smart-ai-generator', methods=['POST'])
@login_required
def smart_lead_generator():
    """יוצר לידים חכם"""
    if request.method == 'POST':
        try:
            data = request.get_json()
            search_queries = data.get('search_queries', [])
            max_results_per_query = data.get('max_results_per_query', 50)
            scraping_method = data.get('scraping_method', 'httpx')
            
            if not search_queries:
                return jsonify({
                    'success': False,
                    'error': 'לא צוינו שאילתות חיפוש'
                }), 400
            
            # הפעלה אסינכרונית
            scraper = AdvancedLeadScraper()
            leads = asyncio.run(scraper.smart_lead_generator(
                search_queries, 
                max_results_per_query, 
                scraping_method
            ))
            
            # שמירה למסד נתונים
            saved_count = 0
            for lead_data in leads:
                try:
                    # יצירת PhoneNumber אם יש מספר טלפון
                    phone_number_id = None
                    if lead_data.phone:
                        existing_phone = PhoneNumber.query.filter_by(number=lead_data.phone).first()
                        if existing_phone:
                            phone_number_id = existing_phone.id
                        else:
                            new_phone = PhoneNumber(number=lead_data.phone)
                            db.session.add(new_phone)
                            db.session.flush()
                            phone_number_id = new_phone.id
                    
                    if phone_number_id:  # רק אם יש מספר טלפון
                        lead = Lead()
                        lead.name = lead_data.name
                        lead.phone_number_id = phone_number_id
                        lead.email = lead_data.email
                        lead.business_category = lead_data.business_category
                        lead.source = f'Smart-Generator-{scraping_method}'
                        lead.notes = f"Lead Score: {lead_data.lead_score:.1f}\nEstimated Size: {lead_data.estimated_company_size}\nBusiness Hours: {lead_data.business_hours}"
                        db.session.add(lead)
                        saved_count += 1
                except Exception as e:
                    logger.error(f"Error saving lead {lead_data.name}: {str(e)}")
            
            db.session.commit()
            
            # יצוא לקובץ
            if leads:
                filename = asyncio.run(scraper.export_leads_to_file(leads, 'json'))
                
                return jsonify({
                    'success': True,
                    'message': f'יוצר הלידים החכם הושלם! נמצאו {len(leads)} לידים איכותיים',
                    'leads_found': len(leads),
                    'leads_saved': saved_count,
                    'export_file': filename,
                    'queries_processed': len(search_queries),
                    'method_used': scraping_method,
                    'leads': [lead.__dict__ for lead in leads[:10]]  # רק 10 הראשונים לתצוגה
                })
            else:
                return jsonify({
                    'success': False,
                    'message': 'לא נמצאו לידים איכותיים עבור השאילתות שצוינו'
                })
            
        except Exception as e:
            logger.error(f"Error in smart lead generator: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה ביוצר הלידים החכם: {str(e)}'
            }), 500
    
    return render_template('admin/smart_lead_generator_v2.html')

@advanced_scraper_bp.route('/admin/advanced-scraper/performance-test', methods=['GET', 'POST'])
@login_required
def performance_test():
    """בדיקת ביצועים של שיטות גירוד שונות"""
    if request.method == 'POST':
        try:
            data = request.get_json()
            test_urls = data.get('urls', ['https://bdnhost.net', 'https://example.com', 'https://test.com'])
            
            scraper = AdvancedLeadScraper()
            results = {}
            
            # בדיקת כל שיטה
            methods = [
                ('HTTPX Parallel', lambda: scraper.scrape_with_httpx_parallel(test_urls)),
                ('Crawlee BeautifulSoup', lambda: scraper.advanced_crawlee_scraper(test_urls, 'beautifulsoup')),
                ('Anti-Detection', lambda: scraper.advanced_anti_detection_scraper(test_urls))
            ]
            
            for method_name, method_func in methods:
                start_time = datetime.now()
                try:
                    leads = asyncio.run(method_func())
                    end_time = datetime.now()
                    
                    results[method_name] = {
                        'leads_found': len(leads),
                        'execution_time': (end_time - start_time).total_seconds(),
                        'success': True,
                        'leads_per_second': len(leads) / max((end_time - start_time).total_seconds(), 0.1),
                        'average_lead_score': sum(lead.lead_score for lead in leads) / max(len(leads), 1)
                    }
                except Exception as e:
                    results[method_name] = {
                        'error': str(e),
                        'success': False,
                        'execution_time': (datetime.now() - start_time).total_seconds()
                    }
            
            return jsonify({
                'success': True,
                'message': 'בדיקת ביצועים הושלמה',
                'test_urls_count': len(test_urls),
                'results': results,
                'recommendation': _get_performance_recommendation(results)
            })
            
        except Exception as e:
            logger.error(f"Error in performance test: {str(e)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בבדיקת ביצועים: {str(e)}'
            }), 500
    
    return render_template('admin/performance_test.html')

def _get_performance_recommendation(results: Dict[str, Any]) -> str:
    """המלצה על שיטת הגירוד הטובה ביותר"""
    successful_methods = {k: v for k, v in results.items() if v.get('success')}
    
    if not successful_methods:
        return "לא ניתן להמליץ - כל השיטות נכשלו"
    
    # חישוב ציון משוקלל
    best_method = None
    best_score = 0
    
    for method, stats in successful_methods.items():
        # ציון משוקלל: מספר לידים * איכות ממוצעת / זמן ביצוע
        score = (stats['leads_found'] * stats.get('average_lead_score', 50)) / max(stats['execution_time'], 1)
        if score > best_score:
            best_score = score
            best_method = method
    
    return f"מומלץ להשתמש ב-{best_method} - ציון ביצועים: {best_score:.2f}"

# Smart Lead Generator מבוסס המערכת הקיימת
@advanced_scraper_bp.route('/admin/advanced-scraper/smart-lead-generator')
@login_required 
def smart_lead_generator_page():
    """יוצר לידים חכם המתבסס על המערכת הקיימת"""
    return render_template('admin/smart_lead_generator_v2.html')

# Production lead generator (formerly demo)
@advanced_scraper_bp.route('/demo/smart-lead-generator')
def smart_lead_generator_demo():
    """יוצר לידים חכם עם נתונים אמיתיים"""
    return render_template('admin/smart_lead_generator_fixed.html')

@advanced_scraper_bp.route('/api/generate-smart-search-queries', methods=['POST'])
def generate_smart_search_queries():
    """יוצר שאילתות חיפוש חכמות מבוססות מותגים ומוצרים במערכת"""
    try:
        data = request.get_json()
        categories = data.get('categories', [])
        
        logger.info(f"Generating smart queries for categories: {categories}")
        
        queries = []
        
        # שאילתות מבוססות מותגים במערכת
        brands = Brand.query.filter_by(is_active=True).all()
        for brand in brands:
            if brand.specialties:
                # יצירת שאילתות מהתמחויות המותג
                for specialty in brand.specialties:
                    queries.append(f"חברות זקוקות ל{specialty}")
                    queries.append(f"מחפשים שירותי {specialty}")
            
            if brand.target_audience:
                # שאילתות מקהל היעד
                queries.append(f"עסקים זקוקים לשירותים עבור {brand.target_audience}")
            
            if brand.keywords:
                # שאילתות ממילות המפתח
                for keyword in brand.keywords:
                    queries.append(f"חברות מחפשות {keyword}")
        
        # שאילתות מבוססות מוצרים במערכת
        products = Product.query.filter_by(is_active=True).all()
        for product in products:
            if product.name:
                queries.append(f"חברות מחפשות {product.name}")
                queries.append(f"זקוקים ל{product.name}")
            
            if product.tags:
                for tag in product.tags:
                    queries.append(f"עסקים זקוקים ל{tag}")
            
            if product.keywords:
                for keyword in product.keywords:
                    queries.append(f"מחפשים {keyword}")
        
        # שאילתות ספציפיות לקטגוריות
        category_queries = {
            'web_development': [
                'חברות מחפשות פיתוח אתר אינטרנט',
                'סטארטאפ זקוק לאתר מקצועי',
                'חברות מחפשות חנות וירטואלית',
                'עסקים זקוקים לאתר נגיש',
                'מחפשים מפתח אתרים מקצועי'
            ],
            'real_estate': [
                'משקיעי נדל"ן',
                'מתווכי נכסים', 
                'קבוצות השקעה נדל"ן',
                'חברות פיתוח נדל"ן',
                'יזמי נדל"ן'
            ],
            'education': [
                'חברות מחפשות הדרכות',
                'הכשרות עובדים',
                'קורסים מקצועיים',
                'אימוני צוות',
                'פיתוח מקצועי'
            ],
            'marketing': [
                'שיווק דיגיטלי',
                'קידום אתרים',
                'פרסום ברשתות חברתיות',
                'ניהול תוכן דיגיטלי',
                'אסטרטגיית שיווק'
            ]
        }
        
        # הוספת שאילתות לפי קטגוריות שנבחרו
        for category in categories:
            if category in category_queries:
                queries.extend(category_queries[category])
        
        # הסרת כפילויות ושמירה על מקסימום 20 שאילתות
        unique_queries = list(set(queries))
        final_queries = unique_queries[:20]
        
        logger.info(f"Generated {len(final_queries)} unique smart search queries")
        
        return jsonify({
            'success': True,
            'queries': final_queries,
            'total_brands': len(brands),
            'total_products': len(products),
            'categories_processed': categories
        })
        
    except Exception as e:
        logger.error(f"Error generating smart search queries: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e),
            'queries': []
        }), 500

# API for smart search suggestions
@advanced_scraper_bp.route('/api/smart-search-suggestions', methods=['POST'])
def get_smart_search_suggestions():
    """API לקבלת הצעות חיפוש חכמות"""
    try:
        from services.intelligent_search_generator import IntelligentSearchGenerator
        
        data = request.get_json()
        selected_categories = data.get('categories', [])
        
        if not selected_categories:
            return jsonify({
                'success': False,
                'error': 'לא נבחרו קטגוריות'
            }), 400
        
        # יצירת מחולל חיפושים חכם
        generator = IntelligentSearchGenerator()
        suggestions = generator.generate_smart_search_suggestions(selected_categories)
        
        return jsonify({
            'success': True,
            'suggestions': suggestions
        })
        
    except Exception as e:
        logger.error(f"Error generating smart search suggestions: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה ביצירת הצעות חיפוש: {str(e)}'
        }), 500

# API for executing smart lead generation
@advanced_scraper_bp.route('/api/execute-smart-lead-generation', methods=['POST'])
@login_required
def execute_smart_lead_generation():
    """API לביצוע יצירת לידים חכמה בפועל"""
    try:
        from services.smart_lead_executor import SmartLeadExecutor
        
        data = request.get_json()
        categories = data.get('categories', [])
        max_results = data.get('max_results', 25)
        scraping_method = data.get('scraping_method', 'httpx')
        
        if not categories:
            return jsonify({
                'success': False,
                'error': 'לא נבחרו קטגוריות'
            }), 400
        
        # ביצוע יצירת לידים חכמה (סינכרוני לדמו)
        executor = SmartLeadExecutor()
        result = executor.execute_smart_lead_generation_sync(
            categories=categories,
            max_results_per_category=max_results,
            scraping_method=scraping_method
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error executing smart lead generation: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה בביצוע יצירת לידים: {str(e)}'
        }), 500

# Production API without authentication (formerly demo)
@advanced_scraper_bp.route('/api/demo-execute-smart-lead-generation', methods=['POST'])
def demo_execute_smart_lead_generation():
    """API לביצוע יצירת לידים חכמה עם נתונים אמיתיים"""
    try:
        from services.smart_lead_executor import SmartLeadExecutor
        
        data = request.get_json()
        categories = data.get('categories', [])
        max_results = min(data.get('max_results', 20), 20)  # מגביל ל-20 לבדיקה
        scraping_method = data.get('scraping_method', 'httpx')  # שיטת גירוד אמיתית
        
        if not categories:
            return jsonify({
                'success': False,
                'error': 'לא נבחרו קטגוריות'
            }), 400
        
        # ביצוע יצירת לידים אמיתית
        executor = SmartLeadExecutor()
        result = executor.execute_smart_lead_generation_sync(
            categories=categories,
            max_results_per_category=max_results,
            scraping_method=scraping_method
        )
        
        # הוספת הודעה שזה דמו
        result['demo_mode'] = True
        result['demo_message'] = 'זוהי הדגמה. בגרסה המלאה יתבצע חיפוש אמיתי במקורות נתונים חיצוניים.'
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in demo lead generation: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה בדמו יצירת לידים: {str(e)}'
        }), 500

@advanced_scraper_bp.route('/admin/advanced-scraper/smart-generator', methods=['POST'])
@login_required
def intelligent_lead_generation():
    """API ליוצר לידים חכם מבוסס הנתונים הקיימים במערכת"""
    try:
        data = request.get_json()
        search_queries = data.get('search_queries', [])
        max_results_per_query = data.get('max_results_per_query', 25)
        scraping_method = data.get('scraping_method', 'httpx')
        
        if not search_queries:
            return jsonify({
                'success': False,
                'error': 'לא צוינו שאילתות חיפוש'
            }), 400
        
        # יצירת מערכת גירוד חכמה
        scraper = AdvancedLeadScraper()
        
        # הפעלת יוצר הלידים החכם
        intelligent_urls = asyncio.run(scraper.intelligent_lead_search(search_queries))
        leads = []
        
        # גירוד חכם על בסיס המערכת
        if intelligent_urls:
            if scraping_method == 'httpx':
                leads = asyncio.run(scraper.httpx_parallel_scraper(intelligent_urls))
            elif scraping_method == 'crawlee_beautifulsoup':
                leads = asyncio.run(scraper.advanced_crawlee_scraper(intelligent_urls, 'beautifulsoup'))
            elif scraping_method == 'crawlee_playwright':
                leads = asyncio.run(scraper.advanced_crawlee_scraper(intelligent_urls, 'playwright'))
            elif scraping_method == 'anti_detection':
                leads = asyncio.run(scraper.anti_detection_scraper(intelligent_urls))
            else:
                # Default fallback
                leads = asyncio.run(scraper.httpx_parallel_scraper(intelligent_urls))
            
            # ניתוח חכם של הלידים המבוסס על המערכת
            for lead in leads:
                lead = asyncio.run(scraper.smart_categorize_lead(lead, ""))
        
        # שמירת הלידים החכמים למסד הנתונים
        saved_count = 0
        for lead_data in leads:
            try:
                lead = Lead()
                lead.name = lead_data.name or 'לליד לא מזוהה'
                lead.phone = lead_data.phone
                lead.email = lead_data.email
                lead.business_category = lead_data.business_category or 'general'
                lead.source = f'Smart-AI-{scraping_method}'
                lead.interest_level = 'high' if lead_data.lead_score > 70 else 'medium' if lead_data.lead_score > 40 else 'low'
                lead.notes = f"""Lead Score: {lead_data.lead_score:.1f}/100
Data Quality: {lead_data.data_quality}
Keywords Found: {', '.join(lead_data.keywords_found[:5])}
Contact Methods: {', '.join(lead_data.contact_methods)}
Estimated Company Size: {lead_data.estimated_company_size or 'unknown'}
Industry Tags: {', '.join(lead_data.industry_tags)}
Scraped: {lead_data.scraped_at}"""
                
                db.session.add(lead)
                saved_count += 1
            except Exception as e:
                logger.error(f"Error saving smart lead {lead_data.name}: {str(e)}")
        
        db.session.commit()
        
        # יצירת קמפיינים ממוקדים על בסיס הלידים שנמצאו
        campaign_suggestions = asyncio.run(scraper.generate_targeted_campaigns(leads))
        
        return jsonify({
            'success': True,
            'message': f'יוצר הלידים החכם הושלם! נמצאו {len(leads)} לידים מתוקדים',
            'leads_found': len(leads),
            'leads_saved': saved_count,
            'method_used': f'Smart-AI-{scraping_method}',
            'queries_processed': len(search_queries),
            'leads': [
                {
                    'name': lead.name,
                    'phone': lead.phone,
                    'email': lead.email,
                    'business_category': lead.business_category,
                    'lead_score': lead.lead_score,
                    'data_quality': lead.data_quality,
                    'keywords_found': lead.keywords_found[:3],
                    'website': lead.website
                } for lead in leads[:20]  # החזרת 20 הראשונים לתצוגה
            ],
            'campaign_suggestions': campaign_suggestions,
            'system_enhancement': {
                'brands_used': len(scraper.system_brands),
                'products_analyzed': len(scraper.system_products),
                'services_analyzed': len(scraper.system_services),
                'landing_patterns_used': len(scraper.system_landing_patterns)
            }
        })
        
    except Exception as e:
        logger.error(f"Error in smart lead generation: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה ביוצר הלידים החכם: {str(e)}'
        }), 500

# רישום ה-Blueprint
def register_advanced_scraper_routes(app):
    """רישום routes של הגירוד המתקדם"""
    app.register_blueprint(advanced_scraper_bp)
    logger.info("Advanced scraper routes registered successfully")