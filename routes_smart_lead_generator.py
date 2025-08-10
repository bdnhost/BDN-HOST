"""
מערכת יוצר לידים חכם - פשוטה ומאוחדת
נתיב אחד יחיד ללא דמו או הסחות דעת
"""
import asyncio
import json
import logging
import time
from datetime import datetime
from typing import List, Dict, Any

from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required

from services.lead_scraper import AdvancedLeadScraper, LeadData
from models import Lead, db, Brand, Product, PhoneNumber, LeadStatus
from services.lead_service import create_lead_from_external_source

logger = logging.getLogger(__name__)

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

@smart_lead_bp.route('/api/smart-lead-generation', methods=['POST'])
@login_required
def smart_lead_generation():
    """API ליוצר לידים חכם"""
    start_time = time.time()
    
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
        
        logger.info(f"Starting smart lead generation with {len(search_queries)} queries, method: {scraping_method}")
        
        # הפעלת יוצר לידים
        try:
            scraper = AdvancedLeadScraper()
            leads = asyncio.run(scraper.smart_lead_generator(
                search_queries, 
                max_results_per_query, 
                scraping_method
            ))
        except Exception as scraper_error:
            logger.error(f"Scraper execution failed: {str(scraper_error)}")
            return jsonify({
                'success': False,
                'error': f'שגיאה בהפעלת גירוד הלידים: {str(scraper_error)}',
                'details': 'נכשל בביצוע הגירוד'
            }), 500
        
        if leads:
            # שמירה למאגר נתונים
            saved_leads_count = save_scraped_leads_to_database(leads)
            
            execution_time = time.time() - start_time
            
            return jsonify({
                'success': True,
                'leads': [lead.__dict__ if hasattr(lead, '__dict__') else lead for lead in leads],
                'total_found': len(leads),
                'saved_to_database': saved_leads_count,
                'method_used': scraping_method,
                'queries_processed': len(search_queries),
                'execution_time': f"{execution_time:.1f} שניות",
                'message': f'גירוד הושלם! נמצאו {len(leads)} לידים איכותיים ו-{saved_leads_count} נשמרו במאגר'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'לא נמצאו לידים איכותיים עבור השאילתות שצוינו',
                'leads_found': 0,
                'saved_to_database': 0
            })
            
    except Exception as e:
        logger.error(f"Error in smart lead generation: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה בגירוד לידים: {str(e)}'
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