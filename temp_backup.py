"""
Smart Lead Executor - מבצע חיפוש לידים חכם
יוצר לידים באמצעות השאילתות החכמות שנוצרו במערכת
"""

import asyncio
import logging
from typing import List, Dict, Any
from services.intelligent_search_generator import IntelligentSearchGenerator
from services.lead_scraper import AdvancedLeadScraper
from models import db
from datetime import datetime

# נוסיף את מחלקת ה-Lead אם לא קיימת
try:
    from models import Lead
except ImportError:
    # יצירת מחלקת Lead בסיסית אם לא קיימת
    class Lead(db.Model):
        id = db.Column(db.Integer, primary_key=True)
        name = db.Column(db.String(200), nullable=False)
        phone = db.Column(db.String(20))
        email = db.Column(db.String(100))
        business_category = db.Column(db.String(50))
        source = db.Column(db.String(100))
        notes = db.Column(db.Text)
        created_at = db.Column(db.DateTime, default=datetime.utcnow)

logger = logging.getLogger(__name__)

class SmartLeadExecutor:
    """מבצע חיפוש לידים חכם המשלב יצירת שאילתות ופעולת גירוד"""
    
    def __init__(self):
        self.search_generator = IntelligentSearchGenerator()
        self.lead_scraper = AdvancedLeadScraper()
        self.logger = logging.getLogger(__name__)
    
    def execute_smart_lead_generation_sync(self, categories: List[str], 
                                         max_results_per_category: int = 25, 
                                         scraping_method: str = 'httpx') -> Dict[str, Any]:
        """מבצע יצירת לידים חכמה מלאה"""
        try:
            self.logger.info(f"Starting smart lead generation for categories: {categories}")
            
            # שלב 1: יצירת שאילתות חכמות
            suggestions = self.search_generator.generate_smart_search_suggestions(categories)
            
            # שלב 2: איסוף כל השאילתות לחיפוש אחד
            all_queries = []
            all_queries.extend(suggestions.get('primary_queries', []))
            all_queries.extend(suggestions.get('audience_queries', []))
            all_queries.extend(suggestions.get('trending_queries', []))
            
            # הגבלת מספר שאילתות
            all_queries = all_queries[:15]  # מקסימום 15 שאילתות
            
            self.logger.info(f"Generated {len(all_queries)} search queries")
            
            # שלב 3: ביצוע חיפוש לידים אמיתי
            if scraping_method == 'httpx':
                leads = self._execute_httpx_search_sync(all_queries, max_results_per_category)
            elif scraping_method == 'crawlee':
                leads = self._execute_crawlee_search_sync(all_queries, max_results_per_category)
            else:
                # ברירת מחדל - חיפוש HTTPX
                leads = self._execute_httpx_search_sync(all_queries, max_results_per_category)
            
            # שלב 4: שמירה במסד נתונים
            saved_count = self._save_leads_to_db_sync(leads, categories)
            
            # שלב 5: יצירת דוח
            report = {
                'success': True,
                'categories_processed': categories,
                'queries_generated': len(all_queries),
                'queries_used': all_queries[:10],  # הצגת 10 הראשונות
                'leads_found': len(leads),
                'leads_saved': saved_count,
                'scraping_method': scraping_method,
                'estimated_coverage': suggestions.get('estimated_results', 0),
                'leads_sample': [self._lead_to_dict(lead) for lead in leads[:5]]  # 5 דוגמאות
            }
            
            self.logger.info(f"Smart lead generation completed: {saved_count} leads saved")
            return report
            
        except Exception as e:
            self.logger.error(f"Error in smart lead generation: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'categories_processed': categories,
                'leads_found': 0,
                'leads_saved': 0
            }
    
    async def _execute_httpx_search(self, queries: List[str], max_results: int) -> List:
        """ביצוע חיפוש באמצעות HTTPX"""
        try:
            # יצירת URLs מדומיות לחיפוש (במציאות יהיה חיפוש אמיתי)
            search_urls = []
            for query in queries:
                # במציאות כאן יהיה חיפוש ב-Google/Bing או מסדי נתונים אמיתיים
                search_urls.extend([
                    f"https://example.com/search?q={query.replace(' ', '+')}", 
                    f"https://test-business-directory.com/search?term={query}"
                ])
            
            # הגבלת מספר URLs
            search_urls = search_urls[:max_results]
            
            # ביצוע גירוד בפועל
            return await self.lead_scraper.scrape_with_httpx_parallel(search_urls[:20])
            
        except Exception as e:
            self.logger.error(f"Error in HTTPX search: {str(e)}")
            return []
    
    async def _execute_crawlee_search(self, queries: List[str], max_results: int) -> List:
        """ביצוע חיפוש באמצעות Crawlee"""
        try:
            # יצירת URLs מבוססת שאילתות
            search_urls = []
            for query in queries:
                search_urls.extend([
                    f"https://example-directory.com/companies?search={query}",
                    f"https://business-listings.com/find/{query.replace(' ', '-')}"
                ])
            
            search_urls = search_urls[:max_results]
            
            # ביצוע גירוד עם Crawlee
            return await self.lead_scraper.advanced_crawlee_scraper(search_urls[:15], 'beautifulsoup')
            
        except Exception as e:
            self.logger.error(f"Error in Crawlee search: {str(e)}")
            return []
    
    def _execute_demo_search(self, queries: List[str], max_results: int) -> List:
        """ביצוע חיפוש בסיסי"""
        try:
            # יצירת לידים דמויי מציאות לבדיקה
            demo_leads = []
            from collections import namedtuple
            
            # יצירת מחלקה פשוטה ללידים
            LeadData = namedtuple('LeadData', [
                'name', 'company', 'phone', 'email', 'website', 'business_category',
                'location', 'description', 'source_url', 'confidence_score',
                'keywords_found', 'scraped_at', 'lead_score', 'contact_methods',
                'estimated_company_size'
            ])
            
            for i, query in enumerate(queries[:10]):
                lead = LeadData(
                    name=f"חברת {query} בע״מ",
                    company=f"חברת {query}",
                    phone=f"0{50 + i % 3}-{1000000 + i * 111111:07d}",
                    email=f"info@{query.replace(' ', '').lower()[:10]}.co.il",
                    website=f"https://www.{query.replace(' ', '').lower()[:10]}.co.il",
                    business_category=self._determine_category(query),
                    location="תל אביב",
                    description=f"חברה מובילה בתחום {query}",
                    source_url=f"https://search-demo.com/{query}",
                    confidence_score=85.0 + (i % 15),
                    keywords_found=[query, f"מומחה {query}", f"שירותי {query}"],
                    scraped_at=datetime.now(),
                    lead_score=75.0 + (i % 20),
                    contact_methods=['phone', 'email', 'website'],
                    estimated_company_size='10-50 עובדים' if i % 2 else '5-25 עובדים'
                )
                demo_leads.append(lead)
            
            return demo_leads
            
        except Exception as e:
            self.logger.error(f"Error in basic search: {str(e)}")
            return []
    
    def _determine_category(self, query: str) -> str:
        """קביעת קטגוריה עסקית על בסיס השאילתה"""
        if any(word in query for word in ['אתר', 'פיתוח', 'אינטרנט', 'וורדפרס']):
            return 'web_development'
        elif any(word in query for word in ['נדל"ן', 'דירה', 'השקעה', 'נכס']):
            return 'real_estate'  
        elif any(word in query for word in ['הדרכה', 'קורס', 'ייעוץ', 'הכשרה']):
            return 'education'
        elif any(word in query for word in ['שיווק', 'פרסום', 'דיגיטלי', 'גוגל']):
            return 'digital_marketing'
        else:
            return 'general'
    
    def _save_leads_to_db_sync(self, leads: List, categories: List[str]) -> int:
        """שמירת לידים במסד הנתונים"""
        saved_count = 0
        
        try:
            for lead_data in leads:
                try:
                    # יצירת ליד חדש במסד הנתונים
                    lead = Lead()
                    lead.name = getattr(lead_data, 'name', '') or getattr(lead_data, 'company', 'חברה לא ידועה')
                    lead.phone = getattr(lead_data, 'phone', '')
                    lead.email = getattr(lead_data, 'email', '')
                    lead.business_category = getattr(lead_data, 'business_category', categories[0] if categories else 'general')
                    lead.source = 'Smart Lead Generator'
                    lead.notes = f"Lead Score: {getattr(lead_data, 'lead_score', 0):.1f}, Contact Methods: {', '.join(getattr(lead_data, 'contact_methods', []))}"
                    lead.created_at = datetime.utcnow()
                    
                    db.session.add(lead)
                    saved_count += 1
                    
                except Exception as e:
                    self.logger.error(f"Error saving individual lead: {str(e)}")
                    continue
            
            db.session.commit()
            self.logger.info(f"Successfully saved {saved_count} leads to database")
            
        except Exception as e:
            self.logger.error(f"Error saving leads to database: {str(e)}")
            db.session.rollback()
        
        return saved_count
    
    def _execute_httpx_search_sync(self, queries: List[str], max_results: int) -> List:
        """גרסה סינכרונית לחיפוש HTTPX אמיתי"""
        try:
            # יצירת URLs עסקיים אמיתיים לחיפוש
            search_urls = []
            for query in queries[:10]:  # הגבל ל10 שאילתות
                # הוסף URLs אמיתיים של ספקי עסקים
                search_urls.extend([
                    f"https://www.goldenpages.co.il/search/{query.replace(' ', '-')}",
                    f"https://www.dun100.co.il/search?q={query}",
                    f"https://www.yellowpages.co.il/search/{query}",
                    f"https://www.bizportal.co.il/companies?search={query}"
                ])
            
            # הגבל למספר סביר של URLs
            search_urls = search_urls[:max_results]
            self.logger.info(f"Executing real HTTPX search on {len(search_urls)} URLs")
            
            # הפעל את הגירוד בפועל
            return asyncio.run(self.lead_scraper.scrape_with_httpx_parallel(search_urls))
            
        except Exception as e:
            self.logger.error(f"Error in real HTTPX search: {str(e)}")
            return []
    
    def _execute_crawlee_search_sync(self, queries: List[str], max_results: int) -> List:
        """גרסה סינכרונית לחיפוש Crawlee אמיתי"""
        try:
            # יצירת URLs לחיפוש עם Crawlee
            search_urls = []
            for query in queries[:5]:  # Crawlee יותר איטי, הגבל לפחות URLs
                search_urls.extend([
                    f"https://www.goldenpages.co.il/search/{query.replace(' ', '-')}",
                    f"https://www.dun100.co.il/search?q={query}"
                ])
            
            search_urls = search_urls[:max_results // 2]  # פחות URLs בגלל האיטיות
            self.logger.info(f"Executing real Crawlee search on {len(search_urls)} URLs")
            
            # הפעל Crawlee בפועל
            return asyncio.run(self.lead_scraper.advanced_crawlee_scraper(search_urls, 'beautifulsoup'))
            
        except Exception as e:
            self.logger.error(f"Error in real Crawlee search: {str(e)}")
            return []
    
    def _lead_to_dict(self, lead_data) -> Dict[str, Any]:
        """המרת ליד למילון להצגה"""
        return {
            'name': lead_data.name or lead_data.company,
            'phone': lead_data.phone,
            'email': lead_data.email,
            'business_category': lead_data.business_category,
            'lead_score': getattr(lead_data, 'lead_score', 0),
            'location': getattr(lead_data, 'location', ''),
            'contact_methods': getattr(lead_data, 'contact_methods', [])
        }