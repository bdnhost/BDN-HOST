"""
דוגמה: איך לחבר מגרד רשת ל-API הלידים שלנו
Web Scraper Integration with SMS AI Dashboard API
"""

import requests
import json
import time
from typing import List, Dict, Optional
import logging
from datetime import datetime

# הגדרת לוגים
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class LeadAPIConnector:
    """מחלקה לחיבור עם API הלידים"""
    
    def __init__(self, api_url: str, api_key: str):
        self.api_url = api_url.rstrip('/')
        self.api_key = api_key
        self.headers = {
            'Content-Type': 'application/json',
            'X-API-Key': api_key
        }
        
    def send_single_lead(self, lead_data: Dict) -> Optional[Dict]:
        """שליחת ליד בודד ל-API"""
        try:
            response = requests.post(
                f"{self.api_url}/api/leads/create",
                headers=self.headers,
                json=lead_data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                logger.info(f"✅ נוצר ליד #{result.get('lead_id')} - {result.get('lead_name')}")
                return result
            else:
                logger.error(f"❌ שגיאה בשליחת ליד: {response.status_code} - {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"❌ שגיאת חיבור: {str(e)}")
            return None
    
    def send_bulk_leads(self, leads_list: List[Dict]) -> Dict:
        """שליחת מספר לידים בבת אחת"""
        # חלוקה לקבוצות של 100 (הגבלת ה-API)
        chunk_size = 100
        total_created = 0
        total_failed = 0
        
        for i in range(0, len(leads_list), chunk_size):
            chunk = leads_list[i:i+chunk_size]
            
            try:
                response = requests.post(
                    f"{self.api_url}/api/leads/bulk",
                    headers=self.headers,
                    json={'leads': chunk},
                    timeout=60
                )
                
                if response.status_code == 200:
                    result = response.json()
                    created_count = result.get('created_count', 0)
                    failed_count = result.get('failed_count', 0)
                    
                    total_created += created_count
                    total_failed += failed_count
                    
                    logger.info(f"📦 חבילה {i//chunk_size + 1}: נוצרו {created_count}/{len(chunk)} לידים")
                    
                    # הצגת שגיאות אם יש
                    if result.get('failed_leads'):
                        for failed_lead in result['failed_leads'][:3]:  # הצגת 3 ראשונות
                            logger.warning(f"   ⚠️  שגיאה בליד: {failed_lead.get('error')}")
                else:
                    logger.error(f"❌ שגיאה בשליחת חבילה: {response.status_code}")
                    total_failed += len(chunk)
                    
            except Exception as e:
                logger.error(f"❌ שגיאה בשליחת חבילה: {str(e)}")
                total_failed += len(chunk)
            
            # המתנה קצרה בין חבילות
            time.sleep(1)
        
        summary = {
            'total_processed': len(leads_list),
            'total_created': total_created,
            'total_failed': total_failed,
            'success_rate': f"{(total_created/len(leads_list)*100):.1f}%" if leads_list else "0%"
        }
        
        logger.info(f"📊 סיכום: {summary}")
        return summary
    
    def check_api_status(self) -> bool:
        """בדיקת זמינות ה-API"""
        try:
            response = requests.get(
                f"{self.api_url}/api/leads/status",
                headers=self.headers,
                timeout=10
            )
            
            if response.status_code == 200:
                status = response.json()
                logger.info(f"🟢 API פעיל - סה\"כ לידים במערכת: {status.get('statistics', {}).get('total_leads', 0)}")
                return True
            else:
                logger.error(f"🔴 API לא זמין: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"🔴 שגיאה בבדיקת API: {str(e)}")
            return False

def clean_and_validate_lead(raw_lead_data: Dict) -> Optional[Dict]:
    """ניקוי ווידוא נתוני ליד לפני שליחה"""
    
    # חילוץ שדות בסיסיים
    name = str(raw_lead_data.get('name', '')).strip()
    phone = str(raw_lead_data.get('phone', '')).strip()
    email = str(raw_lead_data.get('email', '')).strip()
    
    # ניקוי מספר טלפון
    if phone:
        phone = phone.replace('-', '').replace(' ', '').replace('(', '').replace(')', '')
        if phone.startswith('972'):
            phone = '0' + phone[3:]
        elif phone.startswith('+972'):
            phone = '0' + phone[4:]
    
    # וידוא שיש לפחות מידע אחד
    if not (name or phone or email):
        logger.warning("⚠️  ליד נדחה - אין מידע בסיסי")
        return None
    
    # וידוא פורמט אימייל בסיסי
    if email and '@' not in email:
        email = ''
    
    # יצירת האובייקט המנוקה
    clean_lead = {
        'name': name or 'ליד ממגרד',
        'source': 'web_scraper',
        'notes': f'נגרד מ-{raw_lead_data.get("source_url", "אתר לא ידוע")} בתאריך {datetime.now().strftime("%d/%m/%Y %H:%M")}'
    }
    
    # הוספת שדות אופציונליים רק אם קיימים
    if phone:
        clean_lead['phone'] = phone
    if email:
        clean_lead['email'] = email
    
    # שדות נוספים מהמגרד
    additional_fields = {}
    for key, value in raw_lead_data.items():
        if key not in ['name', 'phone', 'email'] and value:
            additional_fields[key] = str(value)
    
    # הוספת שדות נוספים
    clean_lead.update(additional_fields)
    
    return clean_lead

def main_scraper_integration():
    """דוגמה ראשית לחיבור מגרד עם API"""
    
    # הגדרות חיבור
    API_URL = "http://localhost:5000"  # החלף עם כתובת השרת שלך
    API_KEY = "general_api_2024_secure_key"  # החלף עם המפתח שלך
    
    # יצירת מחבר API
    api_connector = LeadAPIConnector(API_URL, API_KEY)
    
    # בדיקת זמינות API
    if not api_connector.check_api_status():
        logger.error("🛑 API לא זמין - מפסיק")
        return
    
    # דוגמת נתונים ממגרד (כך זה בא מהמגרד שלך)
    scraped_leads_raw = [
        {
            'name': 'דוד כהן',
            'phone': '052-123-4567',
            'email': 'david@example.com',
            'company': 'כהן בע"מ',
            'website': 'https://cohen-ltd.co.il',
            'source_url': 'https://yad2.co.il/business/david-cohen',
            'business_type': 'שירותי אינטרנט',
            'location': 'תל אביב'
        },
        {
            'name': 'מרים לוי',
            'phone': '050-987-6543',
            'email': '',  # אימייל ריק - יעבוד
            'company': 'עיצובי מרים',
            'source_url': 'https://facebook.com/miryam-design',
            'business_type': 'עיצוב גרפי'
        },
        {
            'name': '',  # שם ריק
            'phone': '054-555-1234',
            'email': 'info@mystery-business.com',
            'company': 'עסק מסתורי',
            'source_url': 'https://mystery.co.il'
        }
    ]
    
    logger.info(f"🚀 מתחיל עיבוד {len(scraped_leads_raw)} לידים מהמגרד...")
    
    # ניקוי ווידוא נתונים
    clean_leads = []
    for raw_lead in scraped_leads_raw:
        clean_lead = clean_and_validate_lead(raw_lead)
        if clean_lead:
            clean_leads.append(clean_lead)
    
    logger.info(f"✅ נוקו {len(clean_leads)} לידים מתוך {len(scraped_leads_raw)}")
    
    # שליחה ל-API
    if clean_leads:
        if len(clean_leads) == 1:
            # ליד בודד
            api_connector.send_single_lead(clean_leads[0])
        else:
            # מספר לידים
            api_connector.send_bulk_leads(clean_leads)
    else:
        logger.warning("⚠️  אין לידים תקינים לשליחה")

# דוגמה מתקדמת - אינטגרציה עם מגרד קיים
class YourExistingScraper:
    """דוגמה למגרד הקיים שלך"""
    
    def __init__(self):
        self.api_connector = None
        
    def connect_to_leads_api(self, api_url: str, api_key: str):
        """חיבור למערכת הלידים"""
        self.api_connector = LeadAPIConnector(api_url, api_key)
        return self.api_connector.check_api_status()
    
    def scrape_business_directory(self, url: str) -> List[Dict]:
        """מגרד ספריית עסקים (דוגמה)"""
        
        # כאן הקוד הקיים שלך למגרד...
        # לדוגמה:
        scraped_data = [
            {
                'name': 'אבי דוד',
                'phone': '03-1234567',
                'email': 'avi@davidsons.co.il',
                'address': 'רחוב הרצל 15, תל אביב',
                'business_category': 'מסעדות',
                'source_url': url,
                'scraped_at': datetime.now().isoformat()
            }
            # עוד לידים...
        ]
        
        return scraped_data
    
    def process_and_send_leads(self, scraped_data: List[Dict]):
        """עיבוד ושליחת לידים"""
        if not self.api_connector:
            logger.error("❌ לא מחובר ל-API")
            return
        
        # ניקוי נתונים
        clean_leads = []
        for raw_data in scraped_data:
            clean_lead = clean_and_validate_lead(raw_data)
            if clean_lead:
                clean_leads.append(clean_lead)
        
        # שליחה
        if clean_leads:
            return self.api_connector.send_bulk_leads(clean_leads)
        else:
            logger.warning("⚠️  אין לידים תקינים")
            return None

# דוגמה לשימוש המגרד המתקדם
def advanced_scraper_example():
    """דוגמה מתקדמת לשימוש"""
    
    scraper = YourExistingScraper()
    
    # חיבור ל-API
    if scraper.connect_to_leads_api("http://localhost:5000", "general_api_2024_secure_key"):
        logger.info("🔗 מחובר בהצלחה ל-API")
        
        # גרוד נתונים
        scraped_data = scraper.scrape_business_directory("https://example-directory.co.il")
        
        # עבד ושלח
        result = scraper.process_and_send_leads(scraped_data)
        
        if result:
            logger.info(f"🎉 הושלם! {result['total_created']} לידים נוצרו במערכת")
    else:
        logger.error("❌ לא ניתן להתחבר ל-API")

if __name__ == "__main__":
    print("🕷️  SMS AI Dashboard - Web Scraper Integration")
    print("=" * 50)
    
    # הרצת דוגמה בסיסית
    print("\n1. דוגמה בסיסית:")
    main_scraper_integration()
    
    print("\n" + "=" * 50)
    
    # הרצת דוגמה מתקדמת
    print("\n2. דוגמה מתקדמת:")
    advanced_scraper_example()