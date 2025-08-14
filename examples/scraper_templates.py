"""
תבניות קוד להוספה למגרדים קיימים
Templates for integrating existing scrapers with the Leads API
"""

import requests
import json

# תבנית 1: הוספה פשוטה למגרד קיים
def add_to_existing_scraper():
    """
    הוסף את הפונקציות האלה למגרד הקיים שלך
    """
    
    def send_lead_to_api(lead_data):
        """פונקציה פשוטה לשליחת ליד אחד"""
        api_config = {
            'url': 'http://localhost:5000/api/leads/create',
            'api_key': 'general_api_2024_secure_key'
        }
        
        headers = {
            'Content-Type': 'application/json',
            'X-API-Key': api_config['api_key']
        }
        
        try:
            response = requests.post(
                api_config['url'],
                headers=headers,
                json=lead_data,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ נוצר ליד #{result['lead_id']}: {result['lead_name']}")
                return True
            else:
                print(f"❌ שגיאה: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ שגיאת חיבור: {e}")
            return False
    
    # דוגמת שימוש במגרד הקיים שלך:
    def your_existing_scraper_function():
        # הקוד המקורי שלך...
        scraped_name = "יוסי כהן"
        scraped_phone = "0521234567"
        scraped_email = "yossi@example.com"
        
        # הוספה: שליחה למערכת הלידים
        lead_data = {
            'name': scraped_name,
            'phone': scraped_phone,
            'email': scraped_email,
            'source': 'web_scraper',
            'notes': 'נגרד מהאתר החדש'
        }
        
        send_lead_to_api(lead_data)

# תבנית 2: לשליחת מספר לידים בבת אחת
def bulk_leads_template():
    """תבנית לשליחת לידים בכמויות גדולות"""
    
    def send_bulk_leads_to_api(leads_list):
        """שליחת מספר לידים בבת אחת"""
        api_config = {
            'url': 'http://localhost:5000/api/leads/bulk',
            'api_key': 'general_api_2024_secure_key'
        }
        
        headers = {
            'Content-Type': 'application/json',
            'X-API-Key': api_config['api_key']
        }
        
        # חלוקה לקבוצות של 100
        chunk_size = 100
        total_sent = 0
        
        for i in range(0, len(leads_list), chunk_size):
            chunk = leads_list[i:i+chunk_size]
            
            payload = {'leads': chunk}
            
            try:
                response = requests.post(
                    api_config['url'],
                    headers=headers,
                    json=payload,
                    timeout=60
                )
                
                if response.status_code == 200:
                    result = response.json()
                    created = result['created_count']
                    total_sent += created
                    print(f"📦 חבילה {i//chunk_size + 1}: נשלחו {created}/{len(chunk)} לידים")
                else:
                    print(f"❌ שגיאה בחבילה {i//chunk_size + 1}: {response.text}")
                    
            except Exception as e:
                print(f"❌ שגיאה: {e}")
        
        print(f"🎉 סיכום: נשלחו {total_sent} לידים למערכת")
        return total_sent

    # דוגמת שימוש:
    def process_scraped_results(all_scraped_data):
        """עיבוד תוצאות המגרד"""
        
        leads_to_send = []
        
        for item in all_scraped_data:
            # הכנת הליד
            lead = {
                'name': item.get('business_name', ''),
                'phone': item.get('phone_number', ''),
                'email': item.get('email_address', ''),
                'source': 'business_directory_scraper',
                'notes': f"עסק מסוג {item.get('category', 'לא ידוע')}"
            }
            
            # וידוא שיש מידע מינימלי
            if lead['name'] or lead['phone'] or lead['email']:
                leads_to_send.append(lead)
        
        # שליחה
        if leads_to_send:
            send_bulk_leads_to_api(leads_to_send)

# תבנית 3: אינטגרציה עם Selenium/BeautifulSoup
def selenium_integration_template():
    """תבנית למגרדים עם Selenium או BeautifulSoup"""
    
    from selenium import webdriver
    from bs4 import BeautifulSoup
    
    def scrape_and_send_immediately():
        """גרוד ושלח מיד כל ליד"""
        
        driver = webdriver.Chrome()  # או Firefox()
        
        try:
            driver.get("https://example-business-directory.com")
            
            # חיפוש כל הכרטיסים
            business_cards = driver.find_elements_by_class_name("business-card")
            
            for card in business_cards:
                try:
                    # חילוץ מידע
                    name = card.find_element_by_class_name("business-name").text
                    phone = card.find_element_by_class_name("phone").text
                    
                    # הכנת הליד
                    lead_data = {
                        'name': name.strip(),
                        'phone': phone.strip(),
                        'source': 'selenium_scraper',
                        'notes': f'נגרד מדף העסקים ב-{driver.current_url}'
                    }
                    
                    # שליחה מיד
                    send_lead_to_api(lead_data)
                    
                except Exception as e:
                    print(f"שגיאה בכרטיס: {e}")
                    continue
        
        finally:
            driver.quit()

# תבנית 4: אינטגרציה עם pandas (לקבצי CSV/Excel)
def pandas_integration_template():
    """תבנית למגרדים שעובדים עם pandas"""
    
    import pandas as pd
    
    def process_csv_to_leads(csv_file_path):
        """עיבוד קובץ CSV ושליחה למערכת"""
        
        try:
            # קריאת הקובץ
            df = pd.read_csv(csv_file_path)
            
            leads_list = []
            
            # עיבוד כל שורה
            for index, row in df.iterrows():
                lead = {
                    'name': str(row.get('name', row.get('business_name', ''))).strip(),
                    'phone': str(row.get('phone', row.get('telephone', ''))).strip(),
                    'email': str(row.get('email', '')).strip(),
                    'source': 'csv_import',
                    'notes': f'מיובא מ-{csv_file_path} שורה {index + 1}'
                }
                
                # הוספת שדות נוספים
                for col in df.columns:
                    if col not in ['name', 'phone', 'email', 'business_name', 'telephone']:
                        if pd.notna(row[col]):
                            lead[col] = str(row[col])
                
                # וידוא שיש מידע
                if lead['name'] or lead['phone'] or lead['email']:
                    leads_list.append(lead)
            
            print(f"📄 נמצאו {len(leads_list)} לידים תקינים מתוך {len(df)} שורות")
            
            # שליחה בכמויות
            if leads_list:
                send_bulk_leads_to_api(leads_list)
            
        except Exception as e:
            print(f"❌ שגיאה בעיבוד CSV: {e}")

# תבנית 5: מגרד עם retry ו-error handling
def robust_scraper_template():
    """תבנית למגרד חזק עם טיפול בשגיאות"""
    
    import time
    from typing import Optional
    
    def send_lead_with_retry(lead_data, max_retries=3):
        """שליחת ליד עם ניסיונות חוזרים"""
        
        for attempt in range(max_retries):
            try:
                response = requests.post(
                    'http://localhost:5000/api/leads/create',
                    headers={
                        'Content-Type': 'application/json',
                        'X-API-Key': 'general_api_2024_secure_key'
                    },
                    json=lead_data,
                    timeout=30
                )
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"✅ ליד נשלח בניסיון {attempt + 1}: {result['lead_name']}")
                    return result
                else:
                    print(f"⚠️  ניסיון {attempt + 1} נכשל: {response.status_code}")
                    
            except requests.exceptions.Timeout:
                print(f"⏰ Timeout בניסיון {attempt + 1}")
            except requests.exceptions.ConnectionError:
                print(f"🔌 בעיית חיבור בניסיון {attempt + 1}")
            except Exception as e:
                print(f"❌ שגיאה בניסיון {attempt + 1}: {e}")
            
            # המתנה לפני ניסיון הבא
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # exponential backoff
        
        print(f"💥 כל הניסיונות נכשלו עבור ליד: {lead_data.get('name', 'לא ידוע')}")
        return None
    
    def robust_scraping_process():
        """תהליך מגרוד חזק"""
        
        scraped_leads = [
            # הלידים שלך כאן...
        ]
        
        successful_sends = 0
        failed_sends = 0
        
        for lead in scraped_leads:
            result = send_lead_with_retry(lead)
            if result:
                successful_sends += 1
            else:
                failed_sends += 1
            
            # המתנה בין שליחות
            time.sleep(1)
        
        print(f"📊 סיכום: {successful_sends} הצליחו, {failed_sends} נכשלו")

# תבנית 6: מגרד אסינכרוני (async)
async def async_scraper_template():
    """תבנית למגרד אסינכרוני"""
    
    import aiohttp
    import asyncio
    
    async def send_lead_async(session, lead_data):
        """שליחת ליד אסינכרונית"""
        
        url = 'http://localhost:5000/api/leads/create'
        headers = {
            'Content-Type': 'application/json',
            'X-API-Key': 'general_api_2024_secure_key'
        }
        
        try:
            async with session.post(url, headers=headers, json=lead_data) as response:
                if response.status == 200:
                    result = await response.json()
                    print(f"✅ ליד נשלח: {result['lead_name']}")
                    return result
                else:
                    print(f"❌ שגיאה: {response.status}")
                    return None
                    
        except Exception as e:
            print(f"❌ שגיאה אסינכרונית: {e}")
            return None
    
    async def process_leads_async(leads_list):
        """עיבוד לידים באופן אסינכרוני"""
        
        async with aiohttp.ClientSession() as session:
            tasks = []
            
            for lead in leads_list:
                task = send_lead_async(session, lead)
                tasks.append(task)
            
            results = await asyncio.gather(*tasks)
            
            successful = sum(1 for r in results if r is not None)
            print(f"🚀 הושלם אסינכרונית: {successful}/{len(leads_list)} לידים")

# דוגמת שימוש כללית
def example_usage():
    """דוגמה כללית לשימוש"""
    
    # נתונים ממגרד (דוגמה)
    your_scraped_data = [
        {
            'business_name': 'קפה ברחוב',
            'phone_number': '03-1234567',
            'email_address': 'info@cafe-street.co.il',
            'website': 'https://cafe-street.co.il',
            'category': 'מסעדות וקפה'
        },
        {
            'business_name': 'מוסך דני',
            'phone_number': '050-9876543',
            'address': 'רחוב התעשיה 10, חולון',
            'category': 'מוסכים'
        }
    ]
    
    # המרה לפורמט הלידים שלנו
    leads_for_api = []
    
    for item in your_scraped_data:
        lead = {
            'name': item.get('business_name', ''),
            'phone': item.get('phone_number', ''),
            'email': item.get('email_address', ''),
            'source': 'my_custom_scraper',
            'business_category': item.get('category', 'general'),
            'website': item.get('website', ''),
            'notes': f"נגרד מהאתר - {item.get('category', 'עסק')}"
        }
        
        # הוספת שדות נוספים
        if item.get('address'):
            lead['address'] = item['address']
        
        leads_for_api.append(lead)
    
    # שליחה
    print("🚀 שולח לידים למערכת...")
    send_bulk_leads_to_api(leads_for_api)

if __name__ == "__main__":
    print("📋 תבניות אינטגרציה - Web Scrapers to Leads API")
    print("בחר את התבנית המתאימה למגרד שלך והעתק את הקוד הרלוונטי")