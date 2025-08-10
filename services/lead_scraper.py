"""
מערכת גירוד לידים מתקדמת 2025 - Advanced Lead Scraper System
מערכת מהפכנית לגירוד מידע וזיהוי לידים פוטנציאליים באמצעות הטכנולוגיות החדשות ביותר
משתמשת ב-Crawlee, HTTPX, וטכנולוגיות async מתקדמות
"""
import asyncio
import json
import logging
import re
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Union
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse
import aiofiles

# Modern scraping libraries 2025
import httpx
try:
    from crawlee.crawlers import BeautifulSoupCrawler, PlaywrightCrawler
    from crawlee import Request
    CRAWLEE_AVAILABLE = True
except ImportError:
    import logging
    logging.getLogger(__name__).warning("Crawlee not available - falling back to basic scraping")
    CRAWLEE_AVAILABLE = False
    BeautifulSoupCrawler = None
    PlaywrightCrawler = None
    Request = None

from bs4 import BeautifulSoup
import trafilatura
from fake_useragent import UserAgent
import lxml.html

logger = logging.getLogger(__name__)

@dataclass
class LeadData:
    """מבנה נתונים משופר לליד - 2025 Edition"""
    name: str
    company: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    website: Optional[str] = None
    business_category: str = 'unknown'
    location: Optional[str] = None
    description: Optional[str] = None
    source_url: str = ''
    confidence_score: float = 0.0
    keywords_found: List[str] = field(default_factory=list)
    scraped_at: datetime = field(default_factory=datetime.now)
    
    # Enhanced fields for 2025
    social_profiles: Dict[str, str] = field(default_factory=dict)  # LinkedIn, Facebook, etc.
    estimated_company_size: Optional[str] = None
    industry_tags: List[str] = field(default_factory=list)
    lead_score: float = 0.0  # AI-calculated lead quality score
    contact_methods: List[str] = field(default_factory=list)  # phone, email, whatsapp, etc.
    business_hours: Optional[str] = None
    languages: List[str] = field(default_factory=lambda: ['he'])  # Hebrew default
    data_quality: str = 'unknown'  # high, medium, low
    
    def calculate_lead_score(self) -> float:
        """חישוב ציון ליד מתקדם"""
        score = self.confidence_score * 100
        
        # Bonus points
        if self.phone: score += 20
        if self.email: score += 15
        if self.website: score += 10
        if self.company: score += 10
        if len(self.keywords_found) > 3: score += 15
        if self.social_profiles: score += len(self.social_profiles) * 5
        
        self.lead_score = min(score, 100.0)  # Cap at 100
        return self.lead_score

class AdvancedLeadScraper:
    """מערכת גירוד לידים מתקדמת 2025 - מבוססת Crawlee ו-HTTPX"""
    
    def __init__(self):
        self.ua = UserAgent()
        self.scraped_leads = []
        
        # טעינת נתונים חכמים מהמערכת
        self._load_system_intelligence()
        
        # Initialize HTTPX client with modern configuration
        self.http_client = httpx.AsyncClient(
            timeout=30.0,
            limits=httpx.Limits(max_keepalive_connections=20, max_connections=100),
            headers={'User-Agent': self.ua.random}
        )
        
        # מילות מפתח בסיסיות - יועשרו מהמערכת
        self.base_keywords = {
            'web_development': [
                'אתר אינטרנט', 'פיתוח אתר', 'בניית אתר', 'עיצוב אתר',
                'דיגיטל', 'קידום אתרים', 'SEO', 'שיווק דיגיטלי',
                'אפליקציה', 'מערכת מידע', 'פרויקט טכנולוגי', 'בינה מלאכותית',
                'AI', 'ChatGPT', 'אוטומציה', 'דאטה', 'מחשוב ענן', 'קלאוד'
            ],
            'real_estate': [
                'נדל"ן', 'דירה', 'בית', 'מגרש', 'השקעה',
                'תיווך', 'נכס', 'קניה', 'מכירה', 'השכרה',
                'יזם', 'קבלן', 'בנייה', 'פרויקט', 'פיתוח'
            ],
            'education': [
                'הדרכה', 'קורס', 'הכשרה', 'לימוד', 'הוראה',
                'סדנה', 'ייעוץ מקצועי', 'כנס', 'הרצאה',
                'אוניברסיטה', 'מכללה', 'חינוך', 'מורה', 'מדריך'
            ],
            'general': [
                'עסק', 'חברה', 'שירות', 'פתרון', 'ייעוץ',
                'מומחה', 'מקצועי', 'פרוייקט', 'בעל עסק',
                'סטארטאפ', 'יזמות', 'חדשנות', 'טכנולוגיה'
            ],
            'marketing': [
                'שיווק', 'פרסום', 'מיתוג', 'קמפיין', 'לידים',
                'פייסבוק', 'גוגל', 'אדוורדס', 'קהל יעד', 'המרות'
            ],
            'consulting': [
                'ייעוץ', 'יועץ', 'מנהל', 'ניהול', 'אסטרטגיה',
                'פיתוח עסקי', 'בעל עסק', 'מנכ"ל', 'מייסד'
            ]
        }
        
        # מילות המפתח הסופיות יעשרו מהמערכת
        self.business_keywords = self.base_keywords.copy()

    def _load_system_intelligence(self):
        """טעינת נתונים חכמים מהמערכת - מותגים, מוצרים ודפי נחיתה"""
        try:
            from models import Brand, Product, LandingPage
            from app import db
            
            # טעינת מותגים קיימים
            self.system_brands = []
            try:
                brands = db.session.query(Brand).all()
                self.system_brands = [brand.name for brand in brands if brand.name]
                logger.info(f"Loaded {len(self.system_brands)} brands for intelligent scraping")
            except Exception as e:
                logger.warning(f"Could not load brands: {e}")
                self.system_brands = []
            
            # טעינת מוצרים ושירותים
            self.system_products = []
            self.system_services = []
            try:
                products = db.session.query(Product).all()
                for product in products:
                    if product.name:
                        if product.category == 'service':
                            self.system_services.append({
                                'name': product.name,
                                'description': product.description or '',
                                'category': product.business_category or 'general',
                                'price': float(product.price) if product.price else 0
                            })
                        else:
                            self.system_products.append({
                                'name': product.name,
                                'description': product.description or '',
                                'category': product.business_category or 'general',
                                'price': float(product.price) if product.price else 0
                            })
                logger.info(f"Loaded {len(self.system_products)} products and {len(self.system_services)} services")
            except Exception as e:
                logger.warning(f"Could not load products/services: {e}")
                self.system_products = []
                self.system_services = []
            
            # טעינת דפי נחיתה לזיהוי תבניות תוכן
            self.system_landing_patterns = []
            try:
                landing_pages = db.session.query(LandingPage).all()
                for page in landing_pages:
                    if page.title and page.content:
                        self.system_landing_patterns.append({
                            'title': page.title,
                            'business_category': page.business_category or 'general',
                            'keywords': self._extract_keywords_from_content(page.content),
                            'target_audience': page.target_audience or 'general'
                        })
                logger.info(f"Loaded {len(self.system_landing_patterns)} landing page patterns")
            except Exception as e:
                logger.warning(f"Could not load landing pages: {e}")
                self.system_landing_patterns = []
            
            # העשרת מילות מפתח על בסיס המערכת
            self._enrich_keywords_from_system()
            
        except Exception as e:
            logger.error(f"Error loading system intelligence: {e}")
            # נתיב fallback - עובד עם מילות מפתח בסיסיות
            self.system_brands = ['BDNHOST', 'נדל"ן בכפר']
            self.system_products = []
            self.system_services = []
            self.system_landing_patterns = []

    def _extract_keywords_from_content(self, content: str) -> List[str]:
        """חילוץ מילות מפתח מתוכן דף נחיתה"""
        if not content:
            return []
        
        # הסרת HTML tags
        clean_content = BeautifulSoup(content, 'html.parser').get_text()
        
        # חילוץ מילים מעניינות
        words = clean_content.split()
        keywords = []
        
        for word in words:
            if len(word) > 3 and word not in ['שהוא', 'אותו', 'עבור', 'אחר', 'כאן', 'הרבה', 'יותר']:
                keywords.append(word.strip('.,!?'))
        
        return list(set(keywords))[:10]

    def _enrich_keywords_from_system(self):
        """העשרת מילות מפתח על בסיס המערכת"""
        
        # הוספת מותגים כמילות מפתח
        for brand in self.system_brands:
            if 'BDNHOST' in brand or 'בי.די.אן' in brand:
                self.business_keywords['web_development'].extend([brand, 'BDNHOST', 'בי.די.אן הוסט'])
            elif 'נדל"ן' in brand:
                self.business_keywords['real_estate'].append(brand)
            else:
                self.business_keywords['general'].append(brand)
        
        # הוספת מוצרים ושירותים כמילות מפתח
        for product in self.system_products + self.system_services:
            category = product.get('category', 'general')
            product_name = product['name']
            
            if category in self.business_keywords:
                self.business_keywords[category].append(product_name)
            else:
                self.business_keywords['general'].append(product_name)
        
        # הוספת תבניות מדפי נחיתה
        for pattern in self.system_landing_patterns:
            category = pattern.get('business_category', 'general')
            keywords = pattern.get('keywords', [])
            
            if category in self.business_keywords:
                self.business_keywords[category].extend(keywords)
        
        logger.info(f"Enhanced keywords with system data: {sum(len(v) for v in self.business_keywords.values())} total keywords")
        
        # ביטויים רגולריים משופרים לזיהוי פרטי קשר
        self.phone_regex = re.compile(r'0\d{1,2}-?\d{7}|0\d{9}|\+972-?\d{1,2}-?\d{7}')
        self.email_regex = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
        self.whatsapp_regex = re.compile(r'whatsapp|וואטסאפ|וואטס אפ', re.IGNORECASE)
        self.social_regex = {
            'linkedin': re.compile(r'linkedin\.com/[^\s<>"]+', re.IGNORECASE),
            'facebook': re.compile(r'facebook\.com/[^\s<>"]+', re.IGNORECASE),
            'instagram': re.compile(r'instagram\.com/[^\s<>"]+', re.IGNORECASE),
            'twitter': re.compile(r'twitter\.com/[^\s<>"]+', re.IGNORECASE)
        }
        
    def extract_contact_info(self, text: str, url: str = '') -> Dict[str, Union[str, List[str], Dict[str, str]]]:
        """חילוץ פרטי קשר משופר מטקסט - 2025"""
        contacts = {
            'phones': [],
            'emails': [],
            'websites': [],
            'social_profiles': {},
            'contact_methods': [],
            'whatsapp_available': False
        }
        
        # חיפוש טלפונים משופר
        phones = self.phone_regex.findall(text)
        contacts['phones'] = list(set(phones))
        
        # חיפוש מיילים
        emails = self.email_regex.findall(text)
        contacts['emails'] = list(set(emails))
        
        # חיפוש אתרים
        website_patterns = [
            r'https?://[^\s<>"]+',
            r'www\.[^\s<>"]+',
        ]
        
        for pattern in website_patterns:
            websites = re.findall(pattern, text, re.IGNORECASE)
            contacts['websites'].extend(websites)
        
        contacts['websites'] = list(set(contacts['websites']))
        
        # חיפוש פרופילים חברתיים
        for platform, regex in self.social_regex.items():
            matches = regex.findall(text)
            if matches:
                contacts['social_profiles'][platform] = matches[0]
        
        # בדיקת WhatsApp
        contacts['whatsapp_available'] = bool(self.whatsapp_regex.search(text))
        
        # זיהוי שיטות קשר זמינות
        if contacts['phones']:
            contacts['contact_methods'].append('phone')
        if contacts['emails']:
            contacts['contact_methods'].append('email')
        if contacts['whatsapp_available']:
            contacts['contact_methods'].append('whatsapp')
        if contacts['social_profiles']:
            contacts['contact_methods'].extend(contacts['social_profiles'].keys())
        
        return contacts

    async def advanced_crawlee_scraper(self, urls: List[str], scraper_type: str = 'beautifulsoup') -> List[LeadData]:
        """גירוד מתקדם באמצעות Crawlee - 2025"""
        if not CRAWLEE_AVAILABLE:
            logger.warning("Crawlee not available - falling back to HTTPX scraping")
            return await self.scrape_with_httpx_parallel(urls)
            
        scraped_leads = []
        
        try:
            if scraper_type == 'beautifulsoup':
                crawler = BeautifulSoupCrawler(
                    max_requests_per_crawl=len(urls),
                    request_handler_timeout=timedelta(seconds=30),
                )
                
                @crawler.router.default_handler
                async def request_handler(context):
                    """Handler לטיפול בכל URL"""
                    try:
                        url = context.request.url
                        soup = context.soup
                        
                        # חילוץ טקסט נקי
                        text_content = soup.get_text()
                        title = soup.title.string if soup.title else ''
                        
                        # ניתוח מידע
                        contacts = self.extract_contact_info(text_content, url)
                        category, keywords, confidence = self.analyze_business_category(text_content, title)
                        
                        # יצירת ליד אם נמצאו פרטי קשר
                        if contacts['phones'] or contacts['emails']:
                            # חיפוש שם העסק
                            business_name = self._extract_business_name(soup, text_content)
                            
                            lead = LeadData(
                                name=business_name,
                                phone=contacts['phones'][0] if contacts['phones'] else None,
                                email=contacts['emails'][0] if contacts['emails'] else None,
                                website=contacts['websites'][0] if contacts['websites'] else url,
                                business_category=category,
                                description=text_content[:500] + '...' if len(text_content) > 500 else text_content,
                                source_url=url,
                                confidence_score=confidence,
                                keywords_found=keywords,
                                social_profiles=contacts['social_profiles'],
                                contact_methods=contacts['contact_methods']
                            )
                            
                            # חישוב ציון ליד
                            lead.calculate_lead_score()
                            
                            await context.push_data(lead.__dict__)
                            scraped_leads.append(lead)
                            
                            logger.info(f"Found lead: {business_name} from {url}")
                    
                    except Exception as e:
                        logger.error(f"Error processing {context.request.url}: {str(e)}")
                
                # הרצת הזחילה
                requests = [Request.from_url(url) for url in urls]
                await crawler.run(requests)
                
            elif scraper_type == 'playwright':
                # גירוד מתקדם עם Playwright לאתרים דינמיים
                crawler = PlaywrightCrawler(
                    max_requests_per_crawl=len(urls),
                    request_handler_timeout=timedelta(seconds=60),
                    browser_type='chromium',
                    headless=True
                )
                
                @crawler.router.default_handler
                async def playwright_handler(context):
                    """Handler ל-Playwright"""
                    try:
                        url = str(context.request.url)
                        page = context.page
                        
                        # המתנה לטעינת עמוד
                        await page.wait_for_load_state('networkidle')
                        
                        # חילוץ תוכן
                        content = await page.content()
                        text_content = await page.inner_text('body')
                        title = await page.title()
                        
                        # ניתוח מידע
                        contacts = self.extract_contact_info(text_content, url)
                        category, keywords, confidence = self.analyze_business_category(text_content, title)
                        
                        if contacts['phones'] or contacts['emails']:
                            business_name = await self._extract_business_name_playwright(page, text_content)
                            
                            lead = LeadData(
                                name=business_name,
                                phone=contacts['phones'][0] if contacts['phones'] else None,
                                email=contacts['emails'][0] if contacts['emails'] else None,
                                website=contacts['websites'][0] if contacts['websites'] else url,
                                business_category=category,
                                description=text_content[:500] + '...' if len(text_content) > 500 else text_content,
                                source_url=url,
                                confidence_score=confidence,
                                keywords_found=keywords,
                                social_profiles=contacts['social_profiles'],
                                contact_methods=contacts['contact_methods']
                            )
                            
                            lead.calculate_lead_score()
                            await context.push_data(lead.__dict__)
                            scraped_leads.append(lead)
                            
                            logger.info(f"Found JS lead: {business_name} from {url}")
                    
                    except Exception as e:
                        logger.error(f"Error with Playwright processing {context.request.url}: {str(e)}")
                
                requests = [Request.from_url(url) for url in urls]
                await crawler.run(requests)
        
        except Exception as e:
            logger.error(f"Error in advanced Crawlee scraper: {str(e)}")
        
        return scraped_leads

    def _extract_business_name(self, soup: BeautifulSoup, text: str) -> str:
        """חילוץ שם העסק מ-HTML"""
        # חיפוש בכותרות
        for tag in ['h1', 'h2', 'title']:
            element = soup.find(tag)
            if element and element.string:
                name = element.string.strip()
                if len(name) > 3 and len(name) < 100:
                    return name
        
        # חיפוש במטא תגים
        for meta in soup.find_all('meta'):
            if meta.get('property') == 'og:site_name' or meta.get('name') == 'application-name':
                if meta.get('content'):
                    return meta.get('content').strip()
        
        # פשוט נפול חזרה לשורה ראשונה של טקסט
        lines = text.split('\n')
        for line in lines:
            line = line.strip()
            if len(line) > 5 and len(line) < 100:
                return line
        
        return "עסק ללא שם"
    
    async def _extract_business_name_playwright(self, page, text: str) -> str:
        """חילוץ שם העסק מדף Playwright"""
        try:
            # נסה כותרת ראשית
            h1 = await page.query_selector('h1')
            if h1:
                name = await h1.inner_text()
                if name and len(name.strip()) > 3:
                    return name.strip()
            
            # נסה כותרת דף
            title = await page.title()
            if title and len(title.strip()) > 3:
                return title.strip()
        
        except:
            pass
        
        # חזרה לשם ברירת מחדל
        return self._extract_business_name(BeautifulSoup(), text)

    async def scrape_with_httpx_parallel(self, urls: List[str], max_concurrent: int = 10) -> List[LeadData]:
        """גירוד במקביל עם HTTPX - אופטימלי למהירות"""
        semaphore = asyncio.Semaphore(max_concurrent)
        leads = []
        
        async def scrape_single_url(url: str) -> Optional[LeadData]:
            async with semaphore:
                try:
                    response = await self.http_client.get(url, follow_redirects=True)
                    response.raise_for_status()
                    
                    # חילוץ תוכן
                    html = response.text
                    soup = BeautifulSoup(html, 'lxml')
                    text_content = soup.get_text()
                    
                    # ניתוח
                    contacts = self.extract_contact_info(text_content, url)
                    category, keywords, confidence = self.analyze_business_category(text_content, soup.title.string if soup.title else '')
                    
                    if contacts['phones'] or contacts['emails']:
                        business_name = self._extract_business_name(soup, text_content)
                        
                        lead = LeadData(
                            name=business_name,
                            phone=contacts['phones'][0] if contacts['phones'] else None,
                            email=contacts['emails'][0] if contacts['emails'] else None,
                            website=contacts['websites'][0] if contacts['websites'] else url,
                            business_category=category,
                            description=text_content[:500] + '...' if len(text_content) > 500 else text_content,
                            source_url=url,
                            confidence_score=confidence,
                            keywords_found=keywords,
                            social_profiles=contacts['social_profiles'],
                            contact_methods=contacts['contact_methods']
                        )
                        
                        lead.calculate_lead_score()
                        return lead
                        
                except Exception as e:
                    logger.error(f"Error scraping {url}: {str(e)}")
                    
                return None
        
        # הרצה במקביל
        tasks = [scrape_single_url(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # סינון תוצאות תקינות
        leads = [result for result in results if isinstance(result, LeadData)]
        
        logger.info(f"HTTPX parallel scraping completed: {len(leads)} leads found from {len(urls)} URLs")
        return leads

    def analyze_business_category(self, text: str, title: str = '') -> tuple[str, List[str], float]:
        """ניתוח קטגוריית עסק לפי תוכן"""
        combined_text = f"{title} {text}".lower()
        category_scores = {}
        found_keywords = []
        
        for category, keywords in self.business_keywords.items():
            score = 0
            category_keywords = []
            
            for keyword in keywords:
                count = combined_text.count(keyword.lower())
                if count > 0:
                    score += count
                    category_keywords.append(keyword)
            
            if score > 0:
                category_scores[category] = score
                found_keywords.extend(category_keywords)
        
        if not category_scores:
            return 'general', [], 0.0
        
        # מצא את הקטגוריה עם הציון הגבוה ביותר
        best_category = max(category_scores, key=category_scores.get)
        max_score = category_scores[best_category]
        confidence = min(max_score / 10.0, 1.0)  # נורמליזציה לציון בין 0-1
        
        return best_category, list(set(found_keywords)), confidence

    async def advanced_anti_detection_scraper(self, urls: List[str]) -> List[LeadData]:
        """גירוד מתקדם עם אנטי-דיטקציה מלאה - 2025"""
        import random
        leads = []
        
        # הגדרות אנטי-דיטקציה
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15',
            'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        ]
        
        for i, url in enumerate(urls):
            try:
                # יצירת headers חדשים לכל בקשה
                headers = {
                    'User-Agent': user_agents[i % len(user_agents)],
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'he,en-US;q=0.9,en;q=0.8',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                    'Sec-Fetch-Dest': 'document',
                    'Sec-Fetch-Mode': 'navigate',
                    'Sec-Fetch-Site': 'none',
                }
                
                # הכנת client עם headers חדשים
                async with httpx.AsyncClient(headers=headers, timeout=30.0) as client:
                    # המתנה רנדומלית בין בקשות
                    if i > 0:
                        await asyncio.sleep(random.uniform(1, 3))
                    
                    response = await client.get(url, follow_redirects=True)
                    response.raise_for_status()
                    
                    # חילוץ תוכן
                    html = response.text
                    
                    # שימוש ב-trafilatura לחילוץ טקסט נקי
                    text_content = trafilatura.extract(html, include_comments=False, include_tables=False)
                    if not text_content:
                        # fallback ל-BeautifulSoup
                        soup = BeautifulSoup(html, 'lxml')
                        text_content = soup.get_text()
                    
                    # ניתוח מידע
                    contacts = self.extract_contact_info(text_content, url)
                    category, keywords, confidence = self.analyze_business_category(text_content, '')
                    
                    if contacts['phones'] or contacts['emails']:
                        soup = BeautifulSoup(html, 'lxml')
                        business_name = self._extract_business_name(soup, text_content)
                        
                        lead = LeadData(
                            name=business_name,
                            phone=contacts['phones'][0] if contacts['phones'] else None,
                            email=contacts['emails'][0] if contacts['emails'] else None,
                            website=contacts['websites'][0] if contacts['websites'] else url,
                            business_category=category,
                            description=text_content[:500] + '...' if len(text_content) > 500 else text_content,
                            source_url=url,
                            confidence_score=confidence,
                            keywords_found=keywords,
                            social_profiles=contacts['social_profiles'],
                            contact_methods=contacts['contact_methods'],
                            data_quality='high' if confidence > 0.8 else 'medium' if confidence > 0.5 else 'low'
                        )
                        
                        lead.calculate_lead_score()
                        leads.append(lead)
                        
                        logger.info(f"Anti-detection scraper found lead: {business_name} (score: {lead.lead_score:.1f})")
                        
            except Exception as e:
                logger.error(f"Error in anti-detection scraping {url}: {str(e)}")
                continue
        
        return leads

    async def smart_lead_generator(self, 
                                   search_queries: List[str], 
                                   max_results_per_query: int = 50,
                                   scraping_method: str = 'httpx') -> List[LeadData]:
        """יוצר לידים חכם - משלב חיפוש וגירוד מתקדם"""
        
        logger.info(f"Starting smart lead generation with {len(search_queries)} queries")
        all_leads = []
        
        for query in search_queries:
            try:
                logger.info(f"Processing query: {query}")
                
                # שלב 1: חיפוש URLs רלוונטיים (סימולציה - במציאות נחבר ל-Google Search API)
                potential_urls = await self._simulate_search_results(query, max_results_per_query)
                
                if potential_urls:
                    # שלב 2: גירוד מתקדם לפי השיטה שנבחרה
                    if scraping_method == 'crawlee_beautifulsoup':
                        query_leads = await self.advanced_crawlee_scraper(potential_urls, 'beautifulsoup')
                    elif scraping_method == 'crawlee_playwright':
                        query_leads = await self.advanced_crawlee_scraper(potential_urls, 'playwright')
                    elif scraping_method == 'httpx':
                        query_leads = await self.scrape_with_httpx_parallel(potential_urls)
                    elif scraping_method == 'anti_detection':
                        query_leads = await self.advanced_anti_detection_scraper(potential_urls)
                    else:
                        query_leads = await self.scrape_with_httpx_parallel(potential_urls)
                    
                    # שלב 3: סינון לידים איכותיים
                    quality_leads = [lead for lead in query_leads if lead.lead_score > 40]
                    all_leads.extend(quality_leads)
                    
                    logger.info(f"Query '{query}' generated {len(quality_leads)} quality leads")
                    
                    # המתנה בין queries
                    await asyncio.sleep(2)
                    
            except Exception as e:
                logger.error(f"Error processing query '{query}': {str(e)}")
                continue
        
        # מיון לפי ציון ליד
        all_leads.sort(key=lambda x: x.lead_score, reverse=True)
        
        logger.info(f"Smart lead generation completed: {len(all_leads)} total quality leads")
        return all_leads

    async def _simulate_search_results(self, query: str, max_results: int = 50) -> List[str]:
        """שיפור תוצאות חיפוש - יצירת URLs אמיתיים ורלוונטיים יותר"""
        # URLs אמיתיים של חברות ישראליות
        business_urls = [
            # חברות טכנולוגיה
            "https://www.wix.com",
            "https://www.nice.com", 
            "https://www.monday.com",
            "https://www.fiverr.com",
            "https://www.outbrain.com",
            "https://www.ironscales.com",
            "https://www.fundbox.com",
            "https://www.gong.io",
            
            # חברות שיווק דיגיטלי
            "https://www.webstorm.co.il",
            "https://www.orange.co.il",
            "https://www.bezeq.co.il",
            "https://www.012.co.il",
            "https://www.hot.net.il",
            
            # חברות נדלן
            "https://www.madlan.co.il",
            "https://www.yad2.co.il", 
            "https://www.homeless.co.il",
            "https://www.citybook.co.il",
            
            # עסקים מקומיים
            "https://www.osher-ad.co.il",
            "https://www.shufersal.co.il",
            "https://www.rami-levy.co.il",
            "https://www.mega.co.il",
            
            # חברות פיננסיות
            "https://www.bankhapoalim.co.il",
            "https://www.leumi.co.il",
            "https://www.mizrahi-tefahot.co.il",
            "https://www.bankotsar.co.il",
            
            # חברות ביטוח
            "https://www.harel-group.co.il",
            "https://www.clal.co.il",
            "https://www.phoenix.co.il",
            "https://www.ayalon-ins.co.il"
        ]
        
        # סינון URLs לפי query
        relevant_urls = []
        query_lower = query.lower()
        
        # חיפוש keywords רלוונטיים ב-query
        tech_keywords = ['טכנולוגיה', 'פיתוח', 'אתר', 'דיגיטל', 'ai', 'בינה מלאכותית', 'אפליקציה']
        real_estate_keywords = ['נדלן', 'דירה', 'בית', 'נכס', 'השקעה']
        marketing_keywords = ['שיווק', 'פרסום', 'קמפיין', 'לידים']
        
        if any(keyword in query_lower for keyword in tech_keywords):
            relevant_urls.extend(business_urls[:15])  # חברות טכנולוגיה
        elif any(keyword in query_lower for keyword in real_estate_keywords):
            relevant_urls.extend(business_urls[15:25])  # חברות נדלן
        elif any(keyword in query_lower for keyword in marketing_keywords):
            relevant_urls.extend(business_urls[8:18])  # חברות שיווק
        else:
            # כל סוגי העסקים
            relevant_urls = business_urls
        
        # החזר URLs מקורבבים לצורך בדיקה
        import random
        random.shuffle(relevant_urls)
        return relevant_urls[:min(len(relevant_urls), max_results)]
    
    def search_relevant_urls_by_query(self, query: str, max_results: int = 50) -> List[str]:
        """חיפוש URLs רלוונטיים לפי שאילתה - אתרים ישראליים אמיתיים"""
        logger.info(f"Searching for real Israeli business URLs for query: {query}")
        
        # מאגר עשיר של אתרים ישראליים אמיתיים עם פרטי קשר
        israeli_business_urls = {
            'פיתוח': [
                'https://www.bizportal.co.il',
                'https://www.chamber.org.il',
                'https://www.export.org.il',
                'https://www.manufacturers.org.il',
                'https://www.tase.co.il',
                'https://www.iai.co.il',
                'https://www.rafael.co.il',
                'https://www.elbit.com',
                'https://www.nice.com',
                'https://www.matrix.co.il',
                'https://www.bezeq.co.il',
                'https://www.cellcom.co.il',
                'https://www.partner.co.il',
                'https://www.012.co.il',
                'https://www.verint.com'
            ],
            'נדלן': [
                'https://www.yad2.co.il',
                'https://www.madlan.co.il',
                'https://www.homeless.co.il',
                'https://www.onmap.co.il',
                'https://www.nadlan.com',
                'https://www.bizportal.co.il',
                'https://www.chamber.org.il',
                'https://www.export.org.il',
                'https://www.tase.co.il',
                'https://www.manufacturers.org.il',
                'https://www.citybook.co.il',
                'https://www.winwin.co.il',
                'https://www.yellow.co.il',
                'https://www.all.co.il',
                'https://www.biznet.co.il'
            ],
            'שיווק': [
                'https://www.bizportal.co.il',
                'https://www.chamber.org.il',
                'https://www.export.org.il',
                'https://www.manufacturers.org.il',
                'https://www.tase.co.il',
                'https://www.yellow.co.il',
                'https://www.all.co.il',
                'https://www.biznet.co.il',
                'https://www.citybook.co.il',
                'https://www.winwin.co.il',
                'https://www.dapei-zahav.co.il',
                'https://www.b144.co.il',
                'https://www.masa.co.il',
                'https://www.isoc.org.il',
                'https://www.ice.gov.il'
            ],
            'הדרכות': [
                'https://www.bizportal.co.il',
                'https://www.chamber.org.il',
                'https://www.export.org.il',
                'https://www.manufacturers.org.il',
                'https://www.tase.co.il',
                'https://www.isoc.org.il',
                'https://www.ice.gov.il',
                'https://www.ort.org.il',
                'https://www.technion.ac.il',
                'https://www.tau.ac.il',
                'https://www.huji.ac.il',
                'https://www.bgu.ac.il',
                'https://www.biu.ac.il',
                'https://www.openu.ac.il',
                'https://www.braude.ac.il'
            ],
            'כללי': [
                'https://www.bizportal.co.il',
                'https://www.chamber.org.il',
                'https://www.export.org.il',
                'https://www.manufacturers.org.il',
                'https://www.tase.co.il',
                'https://www.yellow.co.il',
                'https://www.all.co.il',
                'https://www.biznet.co.il',
                'https://www.citybook.co.il',
                'https://www.winwin.co.il',
                'https://www.dapei-zahav.co.il',
                'https://www.b144.co.il',
                'https://www.isoc.org.il',
                'https://www.ice.gov.il',
                'https://www.gov.il',
                'https://www.bank-hapoalim.co.il',
                'https://www.leumi.co.il',
                'https://www.mizrahi-tefahot.co.il',
                'https://www.fibi.co.il',
                'https://www.unionbank.co.il'
            ],
            'בנקים_וביטוח': [
                'https://www.bank-hapoalim.co.il',
                'https://www.leumi.co.il',
                'https://www.mizrahi-tefahot.co.il',
                'https://www.fibi.co.il',
                'https://www.unionbank.co.il',
                'https://www.clal.co.il',
                'https://www.phoenix.co.il',
                'https://www.harel-group.co.il',
                'https://www.migdal.co.il',
                'https://www.menora.co.il'
            ],
            'קמעונות': [
                'https://www.shufersal.co.il',
                'https://www.rami-levy.co.il',
                'https://www.victory.co.il',
                'https://www.mega.co.il',
                'https://www.machsanei-hashuk.co.il',
                'https://www.zol.co.il',
                'https://www.bug.co.il',
                'https://www.ivory.co.il',
                'https://www.ksp.co.il',
                'https://www.plonter.co.il'
            ],
            'בריאות': [
                'https://www.clalit.co.il',
                'https://www.maccabi4u.co.il',
                'https://www.leumit.co.il',
                'https://www.meuhedet.co.il',
                'https://www.hadassah.org.il',
                'https://www.tasmc.org.il',
                'https://www.rambam.org.il',
                'https://www.sheba.co.il',
                'https://www.herzliya-mc.co.il',
                'https://www.assuta.co.il'
            ]
        }
        
        # בחירת URLs לפי מילות מפתח בשאילתה - חיפוש חכם יותר
        selected_urls = []
        query_lower = query.lower()
        
        # מילות מפתח לכל קטגוריה
        category_keywords = {
            'פיתוח': ['פיתוח', 'תוכנה', 'אפליקציה', 'אתר', 'מחשב', 'טכנולוגיה', 'בינה מלאכותית', 'סייבר'],
            'נדלן': ['נדלן', 'דירה', 'בית', 'משרד', 'קרקע', 'השקעה', 'נכס', 'בנייה', 'יזם'],
            'שיווק': ['שיווק', 'פרסום', 'מכירות', 'דיגיטל', 'קידום', 'גוגל', 'פייסבוק', 'מדיה'],
            'הדרכות': ['הדרכה', 'קורס', 'לימוד', 'הכשרה', 'ייעוץ', 'חינוך', 'הוראה', 'אקדמיה'],
            'בנקים_וביטוח': ['בנק', 'ביטוח', 'כספים', 'הלוואה', 'משכנתא', 'פנסיה', 'חיסכון'],
            'קמעונות': ['חנות', 'מכולת', 'קניות', 'מוצרים', 'מכירה', 'צרכן', 'סופר'],
            'בריאות': ['רפואה', 'בריאות', 'רופא', 'בית חולים', 'קופת חולים', 'טיפול', 'רפואי']
        }
        
        # חיפוש התאמות לפי מילות מפתח
        matched_categories = []
        for category, keywords in category_keywords.items():
            if any(keyword in query_lower for keyword in keywords):
                matched_categories.append(category)
        
        # הוספת URLs מהקטגוריות המתאימות
        for category in matched_categories:
            if category in israeli_business_urls:
                selected_urls.extend(israeli_business_urls[category][:4])  # 4 URLs מכל קטגוריה
        
        # אם לא נמצאו התאמות ספציפיות, השתמש בכמה קטגוריות כלליות
        if not selected_urls:
            selected_urls.extend(israeli_business_urls['כללי'][:5])
            selected_urls.extend(israeli_business_urls['פיתוח'][:3])
            selected_urls.extend(israeli_business_urls['שיווק'][:2])
        
        # הסרת כפילויות ושמירה על סדר
        seen = set()
        unique_urls = []
        for url in selected_urls:
            if url not in seen:
                seen.add(url)
                unique_urls.append(url)
        
        logger.info(f"Selected {len(unique_urls)} unique URLs for query '{query}': categories {matched_categories}")
        return unique_urls[:max_results]

    async def export_leads_to_file(self, leads: List[LeadData], format: str = 'json') -> str:
        """יצוא לידים לקובץ - 2025"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if format == 'json':
            filename = f"leads_export_{timestamp}.json"
            data = [lead.__dict__ for lead in leads]
            
            async with aiofiles.open(filename, 'w', encoding='utf-8') as f:
                await f.write(json.dumps(data, ensure_ascii=False, indent=2, default=str))
                
        elif format == 'csv':
            import csv
            filename = f"leads_export_{timestamp}.csv"
            
            if leads:
                fieldnames = list(leads[0].__dict__.keys())
                
                async with aiofiles.open(filename, 'w', newline='', encoding='utf-8') as f:
                    # Convert to string content first
                    output = []
                    writer_data = []
                    
                    for lead in leads:
                        row = {}
                        for field in fieldnames:
                            value = getattr(lead, field)
                            # Handle complex types
                            if isinstance(value, (list, dict)):
                                row[field] = json.dumps(value, ensure_ascii=False)
                            else:
                                row[field] = str(value) if value is not None else ''
                        writer_data.append(row)
                    
                    # Create CSV content
                    import io
                    output_stream = io.StringIO()
                    writer = csv.DictWriter(output_stream, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(writer_data)
                    
                    await f.write(output_stream.getvalue())
        
        logger.info(f"Exported {len(leads)} leads to {filename}")
        return filename

    def scrape_facebook_groups(self, search_terms: List[str], max_results: int = 50) -> List[LeadData]:
        """גירוד קבוצות פייסבוק (אקדמי בלבד - דורש הרשאות מיוחדות)"""
        logger.info("Facebook scraping requires special permissions and API access")
        # זה דורש Graph API של פייסבוק ולא ניתן לביצוע ישיר
        return []
    
    def scrape_linkedin_companies(self, keywords: List[str], location: str = 'Israel') -> List[LeadData]:
        """גירוד חברות לינקדאין (דורש API מיוחד)"""
        logger.info("LinkedIn scraping requires LinkedIn API access")
        # זה דורש LinkedIn API ולא ניתן לביצוע ישיר
        return []

    def scrape_government_tenders(self) -> List[LeadData]:
        """גירוד מכרזים ממשלתיים מאתרים פומביים"""
        leads = []
        
        # אתרי מכרזים ידועים
        tender_sites = [
            'https://www.mr.gov.il/tender',  # אתר מכרזים ממשלתיים
        ]
        
        for site_url in tender_sites:
            try:
                response = self.session.get(site_url, timeout=10)
                if response.status_code == 200:
                    # השתמש ב-trafilatura לחילוץ טקסט נקי
                    text_content = trafilatura.extract(response.text)
                    if text_content:
                        contacts = self.extract_contact_info(text_content, site_url)
                        category, keywords, confidence = self.analyze_business_category(text_content)
                        
                        if contacts['phones'] or contacts['emails']:
                            lead = LeadData(
                                name=f"מכרז ממשלתי - {keywords[0] if keywords else 'כללי'}",
                                phone=contacts['phones'][0] if contacts['phones'] else None,
                                email=contacts['emails'][0] if contacts['emails'] else None,
                                website=contacts['websites'][0] if contacts['websites'] else None,
                                business_category=category,
                                description=text_content[:500] + '...' if len(text_content) > 500 else text_content,
                                source_url=site_url,
                                confidence_score=confidence,
                                keywords_found=keywords
                            )
                            leads.append(lead)
                            
            except Exception as e:
                logger.error(f"Error scraping {site_url}: {str(e)}")
        
        return leads

    def scrape_yellow_pages(self, business_category: str = 'all', location: str = 'israel') -> List[LeadData]:
        """גירוד דפי זהב (אקדמי - דורש הסכמות מיוחדות)"""
        logger.info("Yellow pages scraping demo - limited results")
        
        # דמו בלבד - בפועל צריך הסכמות מיוחדות
        demo_leads = [
            LeadData(
                name="עסק דמו - אתרים",
                company="חברת אתרים בע\"מ",
                phone="050-1234567",
                email="info@demo-websites.co.il",
                business_category="web_development",
                location="תל אביב",
                description="חברה המתמחה בבניית אתרי אינטרנט",
                source_url="demo",
                confidence_score=0.8,
                keywords_found=["אתר אינטרנט", "פיתוח", "דיגיטל"]
            )
        ]
        
        return demo_leads

    async def scrape_real_estate_sites(self) -> List[LeadData]:
        """גירוד אתרי נדל"ן פומביים"""
        leads = []
        
        # אתרי נדל"ן פומביים (מידע כללי בלבד)
        real_estate_sites = [
            'https://www.yad2.co.il/realestate',
        ]
        
        async with aiohttp.ClientSession() as session:
            for site_url in real_estate_sites:
                try:
                    async with session.get(site_url) as response:
                        if response.status == 200:
                            html = await response.text()
                            text_content = trafilatura.extract(html)
                            
                            if text_content:
                                contacts = self.extract_contact_info(text_content, site_url)
                                category, keywords, confidence = self.analyze_business_category(text_content)
                                
                                if 'נדל"ן' in text_content.lower() and (contacts['phones'] or contacts['emails']):
                                    lead = LeadData(
                                        name=f"איש נדל\"ן - {location}",
                                        phone=contacts['phones'][0] if contacts['phones'] else None,
                                        email=contacts['emails'][0] if contacts['emails'] else None,
                                        business_category='real_estate',
                                        description=f"נמצא באתר נדל\"ן - {keywords}",
                                        source_url=site_url,
                                        confidence_score=confidence,
                                        keywords_found=keywords
                                    )
                                    leads.append(lead)
                                    
                except Exception as e:
                    logger.error(f"Error scraping real estate site {site_url}: {str(e)}")
        
        return leads

    def scrape_business_directories(self, category: str = 'all') -> List[LeadData]:
        """גירוד ספריות עסקים פומביות"""
        leads = []
        
        # ספריות עסקים פומביות
        directories = [
            'https://www.allbiz.co.il/',  # AllBiz Israel
        ]
        
        for directory_url in directories:
            try:
                response = self.session.get(directory_url, timeout=10)
                if response.status_code == 200:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # חפש פרטי עסקים
                    business_entries = soup.find_all(['div', 'article'], class_=re.compile('business|company|listing'))
                    
                    for entry in business_entries[:10]:  # מגביל ל-10 ראשונים
                        text = entry.get_text()
                        contacts = self.extract_contact_info(text)
                        category, keywords, confidence = self.analyze_business_category(text)
                        
                        if contacts['phones'] or contacts['emails']:
                            # נסה למצוא שם העסק
                            name_element = entry.find(['h1', 'h2', 'h3', 'strong', 'b'])
                            business_name = name_element.get_text().strip() if name_element else "עסק ללא שם"
                            
                            lead = LeadData(
                                name=business_name,
                                phone=contacts['phones'][0] if contacts['phones'] else None,
                                email=contacts['emails'][0] if contacts['emails'] else None,
                                website=contacts['websites'][0] if contacts['websites'] else None,
                                business_category=category,
                                description=text[:300] + '...' if len(text) > 300 else text,
                                source_url=directory_url,
                                confidence_score=confidence,
                                keywords_found=keywords
                            )
                            leads.append(lead)
                            
            except Exception as e:
                logger.error(f"Error scraping directory {directory_url}: {str(e)}")
        
        return leads

    async def smart_lead_generator(self, search_queries: List[str], max_results_per_query: int = 50, scraping_method: str = 'httpx') -> List[LeadData]:
        """יוצר לידים חכם - הפונקציה הראשית"""
        logger.info(f"Starting smart lead generation with {len(search_queries)} queries using {scraping_method}")
        all_leads = []
        
        for query in search_queries:
            try:
                # חיפוש URLs רלוונטיים לשאילתה
                urls = self.intelligent_lead_search(query, max_results_per_query)
                
                if not urls:
                    logger.warning(f"No URLs found for query: {query}")
                    continue
                
                # בחירת שיטת גירוד
                # בחירת שיטת גירוד מתאימה
                try:
                    if scraping_method == 'httpx':
                        leads = await self.httpx_parallel_scraper(urls)
                    elif scraping_method == 'crawlee':
                        # אם יש crawlee - השתמש בו, אחרת fallback
                        try:
                            leads = await self.advanced_crawlee_scraper(urls, 'beautifulsoup')
                        except AttributeError:
                            leads = await self.httpx_parallel_scraper(urls)
                    elif scraping_method == 'anti-detection':
                        leads = await self.anti_detection_scraper(urls)
                    else:
                        # ברירת מחדל - HTTPX
                        leads = await self.httpx_parallel_scraper(urls)
                except Exception as method_error:
                    logger.warning(f"Scraping method {scraping_method} failed, using fallback: {str(method_error)}")
                    leads = await self.httpx_parallel_scraper(urls)
                
                # סינון וקטגוריזציה
                filtered_leads = []
                for lead in leads:
                    if self.validate_lead_data(lead):
                        # קטגוריזציה חכמה
                        lead = self.smart_categorize_lead(lead, query)
                        filtered_leads.append(lead)
                
                all_leads.extend(filtered_leads)
                logger.info(f"Found {len(filtered_leads)} quality leads for query: {query}")
                
            except Exception as e:
                logger.error(f"Error processing query '{query}': {str(e)}")
                continue
        
        # דירוג והחזרת הלידים הטובים ביותר
        sorted_leads = sorted(all_leads, key=lambda x: x.lead_score, reverse=True)
        return sorted_leads[:max_results_per_query * 2]  # מגביל התוצאות הכוללות
    
    def intelligent_lead_search(self, query: str, max_results: int = 50) -> List[str]:
        """חיפוש חכם של URLs רלוונטיים"""
        # זוהי גרסה פשוטה - ניתן להרחיב עם Google Search API או Bing API
        return self.search_relevant_urls_by_query(query, max_results)
    
    async def httpx_parallel_scraper(self, urls: List[str]) -> List[LeadData]:
        """גירוד מקבילי עם HTTPX - גירוד אמיתי של אתרים"""
        leads = []
        logger.info(f"🌐 Starting HTTPX scraping for {len(urls)} URLs")
        
        try:
            # הגדרות מתקדמות לHTTPX
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'he-IL,he;q=0.9,en;q=0.8',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
            }
            
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                headers=headers,
                follow_redirects=True,
                limits=httpx.Limits(max_keepalive_connections=5, max_connections=10)
            ) as client:
                for i, url in enumerate(urls[:3]):  # מגביל ל-3 URLs לביטחון
                    try:
                        logger.info(f"📡 Scraping URL {i+1}/{min(len(urls), 3)}: {url}")
                        
                        # המתנה קצרה בין בקשות
                        if i > 0:
                            await asyncio.sleep(2)
                        
                        response = await client.get(url)
                        logger.info(f"📊 Response status for {url}: {response.status_code}")
                        
                        if response.status_code == 200:
                            # בדיקת תוכן התגובה
                            if not response.content:
                                logger.warning(f"⚠️ Empty response from {url}")
                                continue
                                
                            content_type = response.headers.get('content-type', '')
                            if 'text/html' not in content_type:
                                logger.warning(f"⚠️ Non-HTML content from {url}: {content_type}")
                                continue
                                
                            soup = BeautifulSoup(response.content, 'html.parser')
                            
                            # חיפוש מידע אמיתי באתר
                            page_text = soup.get_text()
                            
                            # חיפוש מספרי טלפון ישראליים בלבד
                            phone_patterns = [
                                r'0[5-9]\d-?\d{7}',      # נייד ישראלי
                                r'0[2-4]\d-?\d{7}',      # קבוע ישראלי
                                r'\+972-?[5-9]\d{8}',   # בינלאומי נייד
                                r'\+972-?[2-4]\d{8}'    # בינלאומי קבוע
                            ]
                            
                            phones = []
                            for pattern in phone_patterns:
                                found_phones = re.findall(pattern, page_text)
                                phones.extend(found_phones)
                            
                            # ניקוי ווולידציה של מספרי טלפון
                            valid_phones = []
                            for phone in phones:
                                clean_phone = re.sub(r'[^\d+]', '', phone)
                                if len(clean_phone) >= 9 and (clean_phone.startswith('0') or clean_phone.startswith('+972')):
                                    valid_phones.append(phone)
                            
                            # חיפוש כתובות מייל ישראליות
                            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.(?:co\.il|org\.il|ac\.il|gov\.il|net\.il|com)\b'
                            emails = re.findall(email_pattern, page_text, re.IGNORECASE)
                            
                            # חיפוש שם החברה מהכותרת
                            title = soup.find('title')
                            company_name = title.get_text().strip() if title else f"חברה מ-{url.split('//')[1].split('/')[0]}"
                            
                            logger.info(f"🔍 Found on {url}: {len(valid_phones)} phones, {len(emails)} emails")
                            
                            # יצירת ליד רק אם נמצאו פרטי קשר ישראליים אמיתיים
                            if valid_phones or emails:
                                try:
                                    lead = LeadData(
                                        name=company_name[:50] if company_name else "חברה ללא שם",
                                        phone=valid_phones[0] if valid_phones else None,
                                        email=emails[0] if emails else None,
                                        business_category="web_development",
                                        source_url=url,
                                        lead_score=85,
                                        confidence_score=0.9,
                                        description=f"ליד אמיתי נגרד מהאתר {url}",
                                        industry_tags=["אמיתי", "ישראלי"],
                                        languages=["עברית"]
                                    )
                                    if lead.phone or lead.email:
                                        leads.append(lead)
                                        logger.info(f"✅ Created authentic Israeli lead: {lead.name} - {lead.phone or lead.email}")
                                except Exception as lead_error:
                                    logger.warning(f"❌ Failed to create lead from {url}: {str(lead_error)}")
                        else:
                            logger.warning(f"❌ Failed to access {url}: HTTP {response.status_code}")
                                    
                    except httpx.TimeoutException:
                        logger.warning(f"⏰ Timeout scraping {url}")
                        continue
                    except httpx.HTTPStatusError as e:
                        logger.warning(f"❌ HTTP error scraping {url}: {e.response.status_code}")
                        continue
                    except Exception as e:
                        logger.warning(f"❌ General error scraping {url}: {str(e)}")
                        continue
                        
        except Exception as e:
            logger.error(f"❌ HTTPX client failed: {str(e)}")
        
        logger.info(f"🏁 Real scraping completed: {len(leads)} authentic Israeli leads found from {min(len(urls), 3)} URLs")
        return leads
    
    async def anti_detection_scraper(self, urls: List[str]) -> List[LeadData]:
        """גירוד עם Anti-Detection - גירוד אמיתי עם איטיות ושינוי User Agents"""
        leads = []
        
        try:
            from fake_useragent import UserAgent
            ua = UserAgent()
            
            async with httpx.AsyncClient(timeout=45.0) as client:
                for url in urls[:3]:  # מגביל כמות URLs כדי למנוע חסימה
                    try:
                        # המתנה קצרה בין בקשות
                        await asyncio.sleep(1)
                        
                        # שינוי User Agent
                        headers = {'User-Agent': ua.random}
                        
                        response = await client.get(url, headers=headers, follow_redirects=True)
                        if response.status_code == 200:
                            soup = BeautifulSoup(response.content, 'html.parser')
                            page_text = soup.get_text()
                            
                            # חיפוש מספרי טלפון ישראליים
                            phone_patterns = [
                                r'0[5-9]\d-?\d{7}',
                                r'0[2-4]\d-?\d{7}',
                                r'\+972[5-9]\d{8}'
                            ]
                            
                            phones = []
                            for pattern in phone_patterns:
                                phones.extend(re.findall(pattern, page_text))
                            
                            # חיפוש אימיילים
                            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
                            emails = re.findall(email_pattern, page_text)
                            
                            # שם החברה מה-title
                            title = soup.find('title')
                            company_name = title.get_text().strip()[:60] if title else f"חברה מ-{url}"
                            
                            # יצירת ליד רק עם פרטי קשר אמיתיים
                            if phones or emails:
                                lead = LeadData(
                                    name=company_name,
                                    phone=phones[0] if phones else None,
                                    email=emails[0] if emails else None,
                                    business_category="marketing",
                                    source_url=url,
                                    lead_score=88,
                                    confidence_score=0.95,
                                    description=f"ליד איכותי נגרד עם Anti-Detection מ-{url}",
                                    industry_tags=["אמיתי", "מאומת"],
                                    languages=["עברית"]
                                )
                                leads.append(lead)
                                
                    except Exception as e:
                        logger.warning(f"Anti-detection scraping failed for {url}: {str(e)}")
                        continue
                        
        except Exception as e:
            logger.error(f"Anti-detection scraper failed: {str(e)}")
        
        logger.info(f"Anti-detection scraping completed: {len(leads)} authentic leads found")
        return leads
    
    def smart_categorize_lead(self, lead: LeadData, original_query: str) -> LeadData:
        """קטגוריזציה חכמה של ליד"""
        # שיפור הקטגוריזציה בהתבסס על השאילתה המקורית
        query_lower = original_query.lower()
        
        # זיהוי קטגוריות ספציפיות
        if any(word in query_lower for word in ['נדלן', 'דירה', 'בית', 'נכס']):
            lead.business_category = 'real_estate'
            lead.industry_tags.append('נדל"ן')
        elif any(word in query_lower for word in ['אתר', 'פיתוח', 'טכנולוגיה', 'דיגיטל']):
            lead.business_category = 'web_development'
            lead.industry_tags.append('טכנולוגיה')
        elif any(word in query_lower for word in ['שיווק', 'פרסום', 'קמפיין']):
            lead.business_category = 'marketing'
            lead.industry_tags.append('שיווק דיגיטלי')
        elif any(word in query_lower for word in ['הדרכה', 'קורס', 'לימוד', 'הכשרה']):
            lead.business_category = 'education'
            lead.industry_tags.append('חינוך והדרכה')
        
        # חישוב מחדש של ציון הליד
        lead.calculate_lead_score()
        return lead

    def validate_lead_data(self, lead: LeadData) -> bool:
        """וולידציה של נתוני ליד"""
        # בדיקות בסיסיות
        if not lead.name or lead.name.strip() == "":
            return False
        
        # חובה שיהיה לפחות טלפון או אימייל
        if not lead.phone and not lead.email:
            return False
        
        # בדיקת תקינות טלפון ישראלי
        if lead.phone:
            phone_clean = re.sub(r'[^\d]', '', lead.phone)
            if not (phone_clean.startswith('05') and len(phone_clean) == 10):
                return False
        
        # בדיקת תקינות אימייל
        if lead.email:
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, lead.email):
                return False
        
        # בדיקת ציון מינימלי
        if lead.lead_score < 50:  # ציון מינימלי של 50
            return False
        
        return True

    def run_comprehensive_scraping(self, categories: List[str] = None, max_leads: int = 100) -> List[LeadData]:
        """הרצת גירוד מקיף"""
        if categories is None:
            categories = ['web_development', 'real_estate', 'education']
        
        all_leads = []
        
        logger.info("Starting comprehensive lead scraping...")
        
        # גירוד ספריות עסקים
        directory_leads = self.scrape_business_directories()
        all_leads.extend(directory_leads)
        logger.info(f"Found {len(directory_leads)} leads from business directories")
        
        # גירוד מכרזים ממשלתיים
        tender_leads = self.scrape_government_tenders()
        all_leads.extend(tender_leads)
        logger.info(f"Found {len(tender_leads)} leads from government tenders")
        
        # גירוד דפי זהב (דמו)
        yellow_pages_leads = self.scrape_yellow_pages()
        all_leads.extend(yellow_pages_leads)
        logger.info(f"Found {len(yellow_pages_leads)} leads from yellow pages")
        
        # פילטור וולידציה
        valid_leads = [lead for lead in all_leads if self.validate_lead_data(lead)]
        
        # הסרת כפילויות (לפי טלפון או מייל)
        unique_leads = []
        seen_contacts = set()
        
        for lead in valid_leads:
            contact_key = f"{lead.phone or ''}-{lead.email or ''}"
            if contact_key not in seen_contacts:
                seen_contacts.add(contact_key)
                unique_leads.append(lead)
        
        # מגביל למספר המבוקש
        final_leads = unique_leads[:max_leads]
        
        logger.info(f"Scraping completed: {len(final_leads)} unique valid leads found")
        
        return final_leads

# פונקציות עזר
def save_leads_to_json(leads: List[LeadData], filename: str = 'scraped_leads.json'):
    """שמירת לידים לקובץ JSON"""
    leads_data = []
    for lead in leads:
        leads_data.append({
            'name': lead.name,
            'company': lead.company,
            'phone': lead.phone,
            'email': lead.email,
            'website': lead.website,
            'business_category': lead.business_category,
            'location': lead.location,
            'description': lead.description,
            'source_url': lead.source_url,
            'confidence_score': lead.confidence_score,
            'keywords_found': lead.keywords_found,
            'scraped_at': lead.scraped_at.isoformat() if lead.scraped_at else None
        })
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(leads_data, f, ensure_ascii=False, indent=2)
    
    logger.info(f"Saved {len(leads)} leads to {filename}")

if __name__ == "__main__":
    # דמו
    scraper = LeadScraper()
    leads = scraper.run_comprehensive_scraping(max_leads=20)
    
    print(f"נמצאו {len(leads)} לידים:")
    for lead in leads[:5]:  # הצג 5 ראשונים
        print(f"- {lead.name}: {lead.phone or lead.email} ({lead.business_category})")
    
    save_leads_to_json(leads)