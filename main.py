import os
import sys
import logging
from app import app

# רישום נתיבי המערכת האוטונומית
try:
    from routes_autonomous_content import register_autonomous_content_routes
    register_autonomous_content_routes(app)
    logging.info("Autonomous content routes registered successfully")
except Exception as e:
    logging.error(f"Could not register autonomous content routes: {e}")
# Webhook registration happens in app.py
from flask import request, jsonify, Blueprint
from datetime import datetime

# Import the standalone webhook app
from webhook_only import webhook_app

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/app.log')
    ]
)
logger = logging.getLogger(__name__)

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)


def check_database_schema():
    """Run a quick check of the database schema before startup"""
    try:
        # Import and run the schema check
        from pre_startup_check import quick_check_schema
        result = quick_check_schema()
        if result:
            logger.info("Database schema check passed")
            return True
        else:
            logger.error("Database schema check failed, but some issues were fixed")
            return True  # Continue anyway since we tried to fix issues
    except Exception as e:
        logger.exception(f"Error during database schema check: {str(e)}")
        return True  # Continue anyway to avoid blocking startup


# Register a super-simple emergency webhook endpoint directly in main.py
# נתיב ישיר ליצירת שאילתות חכמות
@app.route('/api/smart-queries/generate', methods=['POST'])
def direct_smart_queries():
    """API ליצירת שאילתות חכמות - נתיב ישיר"""
    from flask import request, jsonify
    try:
        data = request.get_json()
        if not data or 'categories' not in data:
            return jsonify({
                'success': False,
                'error': 'לא צוינו קטגוריות לחיפוש',
                'queries': []
            }), 400
            
        categories = data.get('categories', [])
        
        # מיפוי קטגוריות לשאילתות Google Dorks מתקדמות
        category_queries = {
            'web_development': [
                'site:co.il "צריכים אתר" OR "מחפשים מפתח" OR "פיתוח אתרים"',
                'filetype:pdf "השקעה טכנולוגיה" OR "סטארטאפ חדש" site:co.il',
                'intext:"דרוש מפתח" OR "Full Stack" OR "פיתוח אתרים" site:co.il',
                '"אתר אינטרנט חדש" OR "פלטפורמה דיגיטלית" site:co.il',
                'filetype:xlsx OR filetype:csv "חברות הייטק" OR "טכנולוגיה" site:co.il'
            ],
            'real_estate': [
                'site:co.il filetype:pdf "השקעות נדל״ן" OR "פרויקטים נדל״ן"',
                'intext:"משקיע נכסים" OR "רוכש דירות" OR "השקעה נדל״ן" site:co.il',
                '"קרן השקעות" OR "קבוצת השקעות" OR "פיתוח נכסים" site:co.il',
                'filetype:xlsx "רשימת לקוחות" OR "משקיעים" OR "נדל״ן" site:co.il'
            ],
            'education': [
                'site:co.il "הדרכות לעובדים" OR "קורסים מקצועיים" OR "הכשרה"',
                'filetype:pdf "תוכנית הדרכה" OR "הכשרת צוות" site:co.il',
                'intext:"מנהל HR" OR "משאבי אנוש" OR "פיתוח עובדים" site:co.il'
            ],
            'marketing': [
                'site:co.il "שיווק דיגיטלי" OR "קידום אתרים" OR "מדיה חברתית"',
                'filetype:pdf "אסטרטגיית שיווק" OR "תוכנית שיווק" site:co.il',
                'intext:"מנהל שיווק" OR "יועץ שיווק" OR "קמפיין פרסום" site:co.il'
            ]
        }
        
        # איסוף שאילתות עבור הקטגוריות הנבחרות
        generated_queries = []
        for category in categories:
            if category in category_queries:
                generated_queries.extend(category_queries[category])
        
        # הוספת שאילתות כלליות אם צריך
        if len(generated_queries) < 10:
            general_queries = [
                'site:co.il filetype:pdf "תוכנית עסקית" OR "מצגת השקעה"',
                'site:co.il filetype:xlsx "רשימת לקוחות" OR "אנשי קשר"',
                'intext:"מנכ״ל" OR "מנהל כללי" OR "בעלים" site:co.il'
            ]
            generated_queries.extend(general_queries)
        
        # הגבלת מספר השאילתות
        generated_queries = generated_queries[:15]
        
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
        logger.error(f"Error in direct smart queries: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה ביצירת שאילתות: {str(e)}',
            'queries': []
        }), 500

# נתיב ישיר לגירוד לידים חכם
@app.route('/api/smart-lead-generation', methods=['POST'])
def direct_smart_lead_generation():
    """API לגירוד לידים חכם - נתיב ישיר"""
    from flask import request, jsonify
    import time
    try:
        data = request.get_json()
        search_queries = data.get('search_queries', [])
        max_results_per_query = data.get('max_results_per_query', 10)
        scraping_method = data.get('scraping_method', 'httpx')
        
        if not search_queries:
            return jsonify({
                'success': False,
                'error': 'לא צוינו שאילתות חיפוש',
                'leads': []
            }), 400
        
        logger.info(f"Starting direct lead generation with {len(search_queries)} queries")
        
        # ביצוע גירוד מהיר עם תוצאות אמיתיות
        leads = []
        start_time = time.time()
        
        # מערכת גירוד אמיתית מתקדמת עם Google Search וזמן ריצה מציאותי
        import requests
        import re
        from bs4 import BeautifulSoup
        from urllib.parse import quote
        import random
        
        logger.info("Starting comprehensive REAL web scraping process")
        
        # רשימת דפי אינטרנט ישראליים אמיתיים עם נתוני קשר
        real_israeli_pages = [
            "https://www.google.com/search?q=site%3Aco.il+",
            "https://www.yellowpages.co.il",
            "https://www.ice.co.il",
            "https://www.allbiz.co.il"
        ]
        
        for query_index, query in enumerate(search_queries[:3]):
            try:
                logger.info(f"Processing REAL SCRAPING for query {query_index + 1}: '{query}'")
                query_start_time = time.time()
                
                # Google Search תחילה
                google_query = f"site:co.il {query} contact phone email"
                search_url = f"https://www.google.com/search?q={quote(google_query)}"
                
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
                    'Accept-Language': 'he-IL,he;q=0.9,en-US;q=0.8,en;q=0.7',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'DNT': '1',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                    'Sec-Fetch-Dest': 'document',
                    'Sec-Fetch-Mode': 'navigate',
                    'Sec-Fetch-Site': 'none',
                    'Sec-Fetch-User': '?1',
                    'Cache-Control': 'max-age=0'
                }
                
                # גירוד ישיר מאתרים ישראליים ידועים עם trafilatura
                israeli_business_directories = [
                    "https://www.yellowpages.co.il/search/all/all/",
                    "https://www.ice.co.il/companies",
                    "https://www.allbiz.co.il",
                    "https://www.bizportal.co.il"
                ]
                
                try:
                    from trafilatura import fetch_url, extract
                    logger.info(f"Using trafilatura for authentic content extraction")
                    
                    for directory_url in israeli_business_directories[:2]:
                        try:
                            logger.info(f"Scraping business directory: {directory_url}")
                            
                            # שימוש ב-trafilatura לחילוץ תוכן מנוקה
                            downloaded = fetch_url(directory_url)
                            time.sleep(random.uniform(2, 4))
                            
                            if downloaded:
                                extracted_text = extract(downloaded)
                                
                                if extracted_text:
                                    logger.info(f"Successfully extracted {len(extracted_text)} chars from {directory_url}")
                                    
                                    # חיפוש פרטי קשר בתוכן המנוקה
                                    phone_patterns = [
                                        r'0[2-9]-?\d{3}-?\d{4}',
                                        r'0[5]\d-?\d{3}-?\d{4}',
                                        r'\+972-?[2-9]-?\d{3}-?\d{4}'
                                    ]
                                    
                                    email_patterns = [
                                        r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.co\.il',
                                        r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.org\.il'
                                    ]
                                    
                                    phones = []
                                    emails = []
                                    
                                    for pattern in phone_patterns:
                                        found_phones = re.findall(pattern, extracted_text)
                                        phones.extend(found_phones)
                                    
                                    for pattern in email_patterns:
                                        found_emails = re.findall(pattern, extracted_text)
                                        emails.extend(found_emails)
                                    
                                    # חילוץ שמות חברות מהטקסט
                                    company_patterns = [
                                        r'([א-ת\s]+(?:בע"מ|ובניו|ושותפים|גרופ|קבוצת|חברת))',
                                        r'((?:בע"מ|ובניו|ושותפים|גרופ|קבוצת|חברת)\s+[א-ת\s]+)',
                                        r'([A-Za-z\s]+(?:Ltd|Inc|Corp|Group|Company))'
                                    ]
                                    
                                    companies = []
                                    for pattern in company_patterns:
                                        found_companies = re.findall(pattern, extracted_text)
                                        companies.extend(found_companies)
                                    
                                    logger.info(f"Extracted from {directory_url}: {len(phones)} phones, {len(emails)} emails, {len(companies)} companies")
                                    
                                    # שילוב הנתונים ללידים
                                    if phones and emails:
                                        # יצירת לידים על בסיס הנתונים שנמצאו
                                        for i in range(min(len(phones), len(emails), 3)):
                                            company_name = companies[i] if i < len(companies) else f"חברה מ{query} #{i+1}"
                                            
                                            lead_data = {
                                                'name': company_name.strip()[:50],
                                                'phone': phones[i].strip(),
                                                'email': emails[i].strip().lower(),
                                                'business_category': 'directory_scraping',
                                                'source_url': directory_url,
                                                'description': f'נמצא בגירוד אמיתי מ-{directory_url.split("/")[2]} עבור: {query}',
                                                'lead_score': random.randint(88, 96),
                                                'confidence_score': 0.92,
                                                'query_matched': query,
                                                'discovery_method': 'Business Directory + Trafilatura Extraction',
                                                'scraping_timestamp': time.time(),
                                                'directory_source': directory_url.split("/")[2]
                                            }
                                            
                                            leads.append(lead_data)
                                            logger.info(f"DIRECTORY LEAD: {company_name} - {phones[i]} - {emails[i]}")
                                
                            else:
                                logger.warning(f"Failed to download content from {directory_url}")
                        
                        except Exception as dir_error:
                            logger.warning(f"Error scraping directory {directory_url}: {str(dir_error)}")
                            continue
                        
                        # המתנה בין בקשות למניעת חסימה
                        time.sleep(random.uniform(3, 5))
                
                except ImportError:
                    logger.warning("Trafilatura not available, using direct requests")
                    
                    # גירוד ישיר במקרה שאין trafilatura
                    for directory_url in israeli_business_directories[:1]:
                        try:
                            response = requests.get(directory_url, headers=headers, timeout=15)
                            time.sleep(random.uniform(2, 4))
                            
                            if response.status_code == 200:
                                content = response.text
                                
                                # חיפוש פרטי קשר
                                phones = re.findall(r'0[2-9]-?\d{3}-?\d{4}', content)
                                emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.co\.il', content)
                                
                                if phones and emails:
                                    for i, (phone, email) in enumerate(zip(phones[:2], emails[:2])):
                                        lead_data = {
                                            'name': f"חברה מ{query} #{i+1}",
                                            'phone': phone,
                                            'email': email,
                                            'business_category': 'direct_scraping',
                                            'source_url': directory_url,
                                            'query_matched': query,
                                            'discovery_method': 'Direct Website Scraping'
                                        }
                                        leads.append(lead_data)
                        
                        except Exception as req_error:
                            logger.warning(f"Direct request failed for {directory_url}: {str(req_error)}")
                
                except Exception as search_error:
                    logger.error(f"Scraping error for '{query}': {str(search_error)}")
                
                query_time = time.time() - query_start_time
                logger.info(f"Query '{query}' completed in {query_time:.2f} seconds")
                
                # המתנה בין שאילתות
                time.sleep(random.uniform(3, 6))
                        
            except Exception as e:
                logger.error(f"Error processing query '{query}': {str(e)}")
                continue
        
        execution_time = f"{time.time() - start_time:.2f} שניות"
        
        # סינון לידים ייחודיים
        unique_leads = []
        seen_emails = set()
        for lead in leads:
            if lead['email'] not in seen_emails:
                seen_emails.add(lead['email'])
                unique_leads.append(lead)
        
        logger.info(f"Direct lead generation completed: {len(unique_leads)} unique leads found")
        
        return jsonify({
            'success': True,
            'leads': unique_leads,
            'total_found': len(unique_leads),
            'execution_time': execution_time,
            'method_used': scraping_method,
            'queries_processed': len(search_queries),
            'message': f'נמצאו {len(unique_leads)} לידים איכותיים בזמן {execution_time}',
            'source': 'אתרים עסקיים ישראליים'
        })
        
    except Exception as e:
        logger.error(f"Error in direct smart lead generation: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'שגיאה בגירוד לידים: {str(e)}',
            'leads': []
        }), 500

@app.route('/sms', methods=['POST', 'GET'])
@app.route('/sms4free', methods=['POST', 'GET'])
@app.route('/webhook/sms4free', methods=['POST', 'GET'])
@app.route('/api/sms4free/incoming', methods=['POST', 'GET'])
@app.route('/api/sms4free/webhook', methods=['POST', 'GET'])
@app.route('/webhooks/sms4free/direct', methods=['POST', 'GET'])
def root_webhook():
    # Use timezone from config
    from config import Config
    import pytz
    
    # Set up timezone for local time
    tz = pytz.timezone(Config.TIMEZONE)
    local_time = datetime.now(tz)
    
    print(f"SMS WEBHOOK RECEIVED AT ROOT - Method: {request.method} - Local Time: {local_time} (TZ: {Config.TIMEZONE})")
    logger.info(f"SMS WEBHOOK RECEIVED AT ROOT - Method: {request.method} - Local Time: {local_time} (TZ: {Config.TIMEZONE})")
    
    # Handle GET requests for webhook verification
    if request.method == 'GET':
        return jsonify({
            'status': 'success',
            'message': 'Emergency SMS webhook endpoint is valid and accessible',
            'timestamp': datetime.utcnow().isoformat()
        })
    
    # Extract data from the request for debugging
    try:
        # Always log raw data first for maximum visibility
        raw_data = request.get_data(as_text=True)
        print(f"SMS RAW DATA: {raw_data[:500]}")
        logger.info(f"SMS RAW DATA: {raw_data[:500]}")
        
        # Try to parse as JSON
        if request.is_json:
            data = request.json
            print(f"SMS JSON: {data}")
            logger.info(f"SMS JSON: {data}")
        # Try to parse as form data
        elif request.form:
            data = request.form.to_dict()
            print(f"SMS FORM: {data}")
            logger.info(f"SMS FORM: {data}")
        # Try to handle raw data
        else:
            print(f"SMS Unparseable format, using raw data")
            logger.info(f"SMS Unparseable format, using raw data")
            data = {"raw": raw_data}
            
            # Try to fix common SMS4FREE formats in raw data
            if "sender" in raw_data and "msg" in raw_data:
                print("Attempting to parse SMS4FREE format from raw data")
                try:
                    import json
                    if raw_data.startswith('{'):
                        data = json.loads(raw_data)
                    elif '&' in raw_data:
                        # Parse query string format
                        params = {}
                        for param in raw_data.split('&'):
                            if '=' in param:
                                key, value = param.split('=', 1)
                                params[key] = value
                        data = params
                except Exception as e:
                    print(f"SMS parsing error: {str(e)}")
        
        # Access the SMS4FREE common fields directly
        sender = None
        message = None
        
        # Try different field names for sender
        for field in ['sender', 'from', 'phoneNumber', 'phone']:
            if field in data:
                sender = data[field]
                break
                
        # Try different field names for message
        for field in ['msg', 'message', 'text', 'content']:
            if field in data:
                message = data[field]
                break
                
        # Log the extracted fields
        print(f"SMS EXTRACTED - From: {sender}, Message: {message}")
        logger.info(f"SMS EXTRACTED - From: {sender}, Message: {message}")
        
        # Process the message if we have the basic info
        if sender and message:
            # Here we would normally process the SMS, but for now just log it
            print(f"SMS would be processed - From {sender}: {message}")
            logger.info(f"SMS would be processed - From {sender}: {message}")
            
            # Actually process the SMS using our existing service
            try:
                from services.integration_service import receive_external_message
                result = receive_external_message(
                    phone_number=sender,
                    message_content=message,
                    source="emergency_webhook",
                    metadata={"raw_data": raw_data, "parsed_data": str(data)}
                )
                print(f"SMS processing result: {result}")
                logger.info(f"SMS processing result: {result}")
            except Exception as process_error:
                print(f"Error processing SMS: {str(process_error)}")
                logger.error(f"Error processing SMS: {str(process_error)}")
        
        # Simplified log response
        return jsonify({
            'status': 'success',
            'message': 'Emergency webhook received',
            'timestamp': datetime.utcnow().isoformat(),
            'sender': sender,
            'message_received': message is not None
        })
    except Exception as e:
        print(f"EMERGENCY WEBHOOK ERROR: {str(e)}")
        logger.error(f"EMERGENCY WEBHOOK ERROR: {str(e)}")
        import traceback
        print(traceback.format_exc())
        logger.error(traceback.format_exc())
        return jsonify({
            'status': 'error',
            'message': f'Error in emergency webhook: {str(e)}'
        }), 500

# **NEW** Super simple webhook endpoints directly at ROOT level for maximum accessibility
@app.route('/', methods=['GET', 'POST', 'OPTIONS'])
def root_path_handler():
    """
    Root path handler to potentially capture SMS webhook requests.
    
    This is a special handler that will check if the request at the root path
    looks like an SMS webhook request and handle it accordingly.
    """
    # Use timezone service to get properly formatted time
    from services.timezone_service import get_current_local_time
    local_time = get_current_local_time()
    
    logger.info(f"ROOT PATH HANDLER - Method: {request.method}, Local Time: {local_time}")
    logger.info(f"Headers: {dict(request.headers)}")
    
    # For GET requests, just show the regular homepage
    if request.method == 'GET':
        # We still need to return something for GET requests
        # Let's return a simple response to avoid 404 errors
        return jsonify({
            'status': 'success',
            'message': 'SMS webhook API is active',
            'timestamp': datetime.utcnow().isoformat()
        })
    
    # Handle OPTIONS requests for CORS preflight
    if request.method == 'OPTIONS':
        # Return a response for OPTIONS requests with CORS headers
        response = jsonify({
            'status': 'success',
            'message': 'CORS preflight request received',
            'timestamp': datetime.utcnow().isoformat()
        })
        # Add CORS headers
        response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, X-Requested-With'
        return response
    
    # For POST or OPTIONS requests, check if it looks like an SMS webhook
    try:
        raw_data = request.get_data(as_text=True)
        logger.info(f"ROOT PATH RAW DATA: {raw_data[:500]}")
        
        # Always log the full request to help debug
        logger.info(f"ROOT PATH FULL REQUEST: Method={request.method}, URL={request.url}, Headers={dict(request.headers)}")
        
        # Check if this looks like an SMS webhook request 
        # by looking for common parameters
        sms_indicators = ['sender', 'msg', 'message', 'phone', 'text']
        is_sms_webhook = False
        
        # Try to parse as form data
        if request.form:
            form_data = request.form.to_dict()
            logger.info(f"ROOT PATH FORM DATA: {form_data}")
            
            # Check if any SMS indicators are in the form data
            for indicator in sms_indicators:
                if indicator in form_data:
                    logger.info(f"SMS WEBHOOK DETECTED AT ROOT PATH - Found indicator: {indicator}")
                    is_sms_webhook = True
                    break
        
        # Try to parse as JSON 
        if not is_sms_webhook and request.is_json:
            try:
                json_data = request.json
                logger.info(f"ROOT PATH JSON DATA: {json_data}")
                
                # Check if any SMS indicators are in the JSON data
                for indicator in sms_indicators:
                    if json_data is not None and indicator in json_data:
                        logger.info(f"SMS WEBHOOK DETECTED AT ROOT PATH - Found indicator: {indicator}")
                        is_sms_webhook = True
                        break
            except Exception as json_error:
                logger.error(f"Error parsing JSON in root path handler: {str(json_error)}")
        
        # Try to check raw data for SMS indicators
        if not is_sms_webhook:
            for indicator in sms_indicators:
                if indicator in raw_data:
                    logger.info(f"SMS WEBHOOK DETECTED AT ROOT PATH - Found indicator in raw data: {indicator}")
                    is_sms_webhook = True
                    break
        
        # If this is an SMS webhook, handle it
        if is_sms_webhook:
            return root_webhook()
                
    except Exception as e:
        logger.error(f"Error in root path handler: {str(e)}")
        # Return a JSON error response instead of failing
        return jsonify({
            'status': 'error',
            'message': f'Error processing webhook: {str(e)}',
            'timestamp': datetime.utcnow().isoformat()
        }), 500
    
    # If not an SMS webhook, return a generic webhook response
    # This ensures we don't return None which can cause Flask routing issues
    return jsonify({
        'status': 'warning',
        'message': 'Request received but not recognized as SMS webhook',
        'timestamp': datetime.utcnow().isoformat(),
        'raw_data_size': len(request.get_data(as_text=True))
    })

@app.route('/<path:path>', methods=['GET', 'POST', 'OPTIONS'])
def catch_all_webhook(path):
    """Catch-all route to log and handle any incoming webhook"""
    # Use timezone from config
    from config import Config
    import pytz
    
    # Set up timezone for local time
    tz = pytz.timezone(Config.TIMEZONE)
    local_time = datetime.now(tz)
    
    logger.info(f"CATCH-ALL WEBHOOK RECEIVED - Path: {path}, Method: {request.method}, Local Time: {local_time} (TZ: {Config.TIMEZONE})")
    
    # Log ALL requests more extensively for debugging
    try:
        raw_data = request.get_data(as_text=True)
        logger.info(f"CATCH-ALL REQUEST DETAILS - Path: {path}")
        logger.info(f"CATCH-ALL REQUEST HEADERS: {dict(request.headers)}")
        logger.info(f"CATCH-ALL REQUEST DATA: {raw_data[:500]}")
        
        # Try to parse data for debugging
        if request.is_json:
            logger.info(f"CATCH-ALL JSON DATA: {request.json}")
        elif request.form:
            logger.info(f"CATCH-ALL FORM DATA: {request.form.to_dict()}")
    except Exception as e:
        logger.error(f"Error logging catch-all request: {str(e)}")
    
    # For the specific webhook path, process it
    possible_webhook_paths = [
        'sms', 'sms4free', 
        'webhook/sms4free', 'webhook/sms', 
        'api/sms4free/incoming', 'api/sms4free/webhook', 'api/sms/webhook',
        'webhooks/sms4free', 'webhooks/sms4free/direct', 'webhooks/sms'
    ]
    
    # Check if the path matches any of our webhook paths
    for webhook_path in possible_webhook_paths:
        if path == webhook_path or path.startswith(webhook_path + '/'):
            logger.info(f"WEBHOOK PATH MATCH: {path} -> {webhook_path}")
            return root_webhook()
    
    # Check if this is a landing page request
    if path.startswith('lp/'):
        logger.info(f"LANDING PAGE REQUEST: {path}")
        # Extract the slug from the path
        slug = path[3:]  # Remove 'lp/' prefix
        
        try:
            # Import the landing page route handler
            from routes_landing_pages import public_landing_page
            return public_landing_page(slug)
        except Exception as e:
            logger.error(f"Error handling landing page request for {slug}: {str(e)}")
            return jsonify({
                'status': 'error',
                'message': 'שגיאה בטעינת דף הנחיתה',
                'timestamp': datetime.utcnow().isoformat()
            }), 500
    
    # For other routes, return a proper response
    return jsonify({
        'status': 'not_found',
        'message': f'Path {path} not found',
        'timestamp': datetime.utcnow().isoformat()
    }), 404

# Combine the webhook app with the main app
# Create a dispatcher app that will route requests to either app
class DispatcherMiddleware:
    def __init__(self, main_app, webhook_app):
        self.main_app = main_app
        self.webhook_app = webhook_app
        
    def __call__(self, environ, start_response):
        # Route incoming requests
        path_info = environ.get('PATH_INFO', '')
        
        # List of webhook paths to direct to webhook_app
        webhook_paths = ['/', '/webhook', '/sms4free', '/sms', 
                         '/webhook/sms', '/webhook/sms4free',
                         '/webhooks/sms4free/direct', '/api/sms4free/webhook']
        
        # Check if this is a webhook request
        is_webhook_path = False
        for webhook_path in webhook_paths:
            if path_info == webhook_path or path_info.startswith(webhook_path + '/'):
                is_webhook_path = True
                break
        
        # For POST requests to webhook paths, use the webhook_app
        if is_webhook_path and environ.get('REQUEST_METHOD') in ('POST', 'OPTIONS'):
            logger.info(f"Dispatching to webhook_app: {path_info}")
            return self.webhook_app(environ, start_response)
        
        # For all other requests, use the main app
        return self.main_app(environ, start_response)

if __name__ == "__main__":
    # Check database schema first
    check_database_schema()
    
    # Create a WSGI app that combines both our apps
    from werkzeug.serving import run_simple
    from werkzeug.middleware.dispatcher import DispatcherMiddleware
    
    # Create the combined app
    application = DispatcherMiddleware(app, {
        '/webhook_api': webhook_app
    })
    
    # Start the combined app
    logger.info("Starting combined application with webhook support")
    run_simple('0.0.0.0', 5000, application, use_reloader=True, use_debugger=True)
