"""
Price Quote Service - שירות יצירת הצעות מחיר אוטומטיות

שירות זה מטפל ביצירת הצעות מחיר אוטומטיות על בסיס הודעות SMS
שמתקבלות מלידים ולקוחות קיימים. השירות כולל:

1. זיהוי דרישות להצעת מחיר בהודעות
2. ניתוח הבקשה וחילוץ פרטי השירות הנדרש
3. יצירת הצעת מחיר מותאמת אישית
4. שליחת לינק לצפיה בהצעה
5. מעקב אחר צפייה והגעה על הצעות

מערכת זו משתלבת עם מערכת הניתוח הקיימת ומשתמשת במודל הבינה המלאכותית
כדי להבין את כוונות הלקוח ולהציע מחיר מדויק.
"""

import json
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple, List
import secrets
import string

from models import (
    Message, Lead, Customer, PhoneNumber, 
    PriceQuote, SMSQuoteItem, Brand, db
)
from services.llm_service import LLMService
from services.sms_service import send_sms
from services.timezone_service import get_current_local_time
# מספיק להתייחס לקטגוריות עסקיות מבלי לייבא את הקובץ business_manifests

logger = logging.getLogger(__name__)


class PriceQuoteService:
    """שירות יצירת הצעות מחיר אוטומטיות"""
    
    def __init__(self):
        self.llm_service = LLMService()
        # SMS service is available as a function from services.sms_service
        
    def should_create_quote(self, message: Message) -> bool:
        """
        בדיקה מדויקת אם הודעה דורשת יצירת הצעת מחיר
        רק לבקשות מחיר מפורשות - לא לבקשות מידע כללי
        
        Args:
            message: ההודעה לבדיקה
            
        Returns:
            True אם צריך ליצור הצעת מחיר
        """
        if not message.content:
            return False
            
        content = message.content.lower()
        
        # מילות מפתח מפורשות לבקשת מחיר
        explicit_price_keywords = [
            'הצעת מחיר', 'הצעה', 'מחיר', 'עלות', 'כמה עולה',
            'תמחור', 'תמחירי', 'מחירים', 'חבילה', 'פקאג',
            'תקציב', 'מבצע', 'מחיר מיוחד', 'הנחה',
            'כמה זה', 'מה זה עולה', 'איך המחיר',
            'אתה לוקח', 'אתם לוקחים', 'איך נשלם', 'מה התמורה',
            'מה העלות', 'מה הסכום', 'כמה לשלם',
            'בכמה', 'לכמה', 'price', 'cost', 'quote', 'budget',
            'כמה יעלה', 'מה יעלה', 'תמחיר', 'תעריף'
        ]
        
        # מילות מפתח שמעידות על בקשת מידע בלבד (לא דורשות הצעת מחיר)
        info_only_keywords = [
            'מחפש', 'מחפשת', 'אני מחפש', 'אני צריך',
            'רוצה לשכור', 'רוצה לקנות', 'מעוניין ב', 'מעוניינת ב',
            'איפה יש', 'איפה אפשר', 'יש לכם', 'אתם מוכרים',
            'אתם משכירים', 'מה יש', 'מה זמין', 'מה פנוי',
            'יש דירה', 'יש דירות', 'מה המצב', 'מה קורה'
        ]
        
        # בדיקה אם זו בקשת מידע בלבד
        has_info_only = any(keyword in content for keyword in info_only_keywords)
        
        # בדיקה אם יש מילת מפתח מחיר מפורשת
        has_explicit_price = any(keyword in content for keyword in explicit_price_keywords)
        
        # אם זו בקשת מידע בלבד ללא מחיר מפורש - לא דורשת הצעת מחיר
        if has_info_only and not has_explicit_price:
            logger.info(f"זוהתה בקשת מידע בלבד (לא דורשת הצעת מחיר): {content[:50]}...")
            return False
        
        # רק אם יש בקשת מחיר מפורשת - ניצור הצעה
        if has_explicit_price:
            logger.info(f"זוהתה בקשת הצעת מחיר מפורשת: {content[:50]}...")
            return True
        
        # בדיקה לפי intent - רק לבקשות מחיר מפורשות
        if message.intent in ['price_inquiry', 'quote_request']:
            if message.business_category in ['education', 'web_development', 'real_estate', 'digital_marketing']:
                logger.info(f"זוהתה בקשת הצעת מחיר לפי intent: {message.intent}")
                return True
        
        # בדיקה מיוחדת לשירותים עם מחיר
        service_with_price = [
            'הדרכה פרטית מחיר', 'שיעור פרטי כמה עולה',
            'קורס מה זה עולה', 'בניית אתר מחיר',
            'הערכת שווי מחיר', 'שמאי מחיר'
        ]
        
        if any(keyword in content for keyword in service_with_price):
            logger.info(f"זוהתה בקשת שירות עם מחיר: {content[:50]}...")
            return True
            
        return False
    
    def analyze_quote_request(self, message: Message) -> Dict:
        """
        ניתוח בקשת הצעת מחיר והחזרת פרטים מובנים
        
        Args:
            message: ההודעה לניתוח
            
        Returns:
            מידע מנותח על הבקשה
        """
        # הכנת הפרומפט לניתוח
        business_context = ""
        if message.business_category:
            business_context = f"עסק בתחום {message.business_category or 'כללי'}"
        
        prompt = f"""
        נתח את הבקשה הבאה להצעת מחיר:
        
        הודעה: "{message.content}"
        קטגוריה עסקית: {message.business_category or 'לא מזוהה'}
        מעקב ביהבאס: {business_context}
        
        אנא זהה והחזר בפורמט JSON:
        {{
            "service_type": "סוג השירות הנדרש",
            "service_details": "פרטים ספציפיים על השירות",
            "urgency": "low/medium/high",
            "budget_indication": "אינדיקציה על תקציב אם קיימת",
            "timeline": "לוח זמנים נדרש אם קיים",
            "special_requirements": "דרישות מיוחדות",
            "quote_complexity": "simple/medium/complex",
            "estimated_response_time": "זמן תגובה מוערך בשעות"
        }}
        """
        
        try:
            analysis = self.llm_service.analyze_message(prompt)
            # אם התוצאה היא מחרוזת JSON, נפרק אותה
            if analysis and isinstance(analysis, str):
                return json.loads(analysis)
            elif analysis and isinstance(analysis, dict):
                return analysis
            else:
                return {}
        except Exception as e:
            logger.error(f"שגיאה בניתוח בקשת הצעת מחיר: {str(e)}")
            return {}
    
    def get_product_pricing(self, business_category: str, service_type: str = None) -> List[Dict]:
        """
        קבלת מחירי מוצרים מהקטלוג החדש
        
        Args:
            business_category: קטגוריית עסק
            service_type: סוג השירות (אופציונלי)
            
        Returns:
            רשימת מוצרים עם מחירים
        """
        from models import Product, Brand
        
        try:
            # מיפוי קטגוריות עסקיות למותגים
            category_brand_map = {
                'web_development': 'bdnhost',
                'education': 'הדרכות BDNHOST', 
                'real_estate': 'נדל"ן בכפר',
                'digital_marketing': 'שיווק דיגיטלי BDNHOST'
            }
            
            # חיפוש מוצרים לפי מותג
            brand_name = category_brand_map.get(business_category)
            if not brand_name:
                logger.warning(f"לא נמצא מותג עבור קטגוריה {business_category}")
                return []
                
            logger.info(f"מחפש מותג {brand_name} עבור קטגוריה {business_category}")
            brand = Brand.query.filter_by(name=brand_name).first()
            if not brand:
                logger.warning(f"לא נמצא מותג {brand_name} במסד הנתונים")
                # נבדוק אילו מותגים כן קיימים
                available_brands = [b.name for b in Brand.query.all()]
                logger.info(f"מותגים זמינים: {available_brands}")
                return []
                
            # חיפוש מוצרים פעילים של המותג
            products = Product.query.filter_by(
                brand_id=brand.id,
                is_active=True
            ).order_by(Product.price.asc()).all()
            
            product_list = []
            for product in products:
                product_info = {
                    'id': product.id,
                    'name': product.name,
                    'description': product.description or product.short_description,
                    'price': float(product.price),
                    'currency': product.currency or 'ILS',
                    'brand': brand.name,
                    'category': product.category or product.business_category,
                    'is_service': product.is_service,
                    'is_featured': product.is_featured,
                    'complexity': getattr(product, 'complexity', 'medium'),
                    'delivery_time': getattr(product, 'delivery_time', None),
                    'duration': getattr(product, 'duration', None),
                    'features': getattr(product, 'features', []),
                    'pricing_type': getattr(product, 'pricing_type', 'fixed')
                }
                product_list.append(product_info)
            
            # סינון לפי סוג השירות אם צוין
            if service_type:
                filtered_products = []
                for product in product_list:
                    if service_type.lower() in product['name'].lower() or service_type.lower() in product['description'].lower():
                        filtered_products.append(product)
                
                # אם נמצאו מוצרים מסוננים, החזר אותם
                if filtered_products:
                    return filtered_products
                    
            return product_list
            
        except Exception as e:
            logger.error(f"שגיאה בקבלת מחירי מוצרים: {str(e)}")
            return []
    
    def generate_quote_content(self, message: Message, analysis: Dict, 
                             customer_info: Optional[Dict] = None) -> Dict:
        """
        יצירת תוכן הצעת המחיר
        
        Args:
            message: ההודעה המקורית
            analysis: הניתוח של הבקשה
            customer_info: מידע על הלקוח
            
        Returns:
            תוכן הצעת המחיר
        """
        business_category = message.business_category or 'general'
        logger.info(f"יצירת הצעת מחיר עבור קטגוריה: {business_category}")
        # מידע עסקי בסיסי לכל קטגוריה
        manifest = self._get_business_info(business_category)
        
        # מציאת מוצרים רלוונטיים מהקטלוג החדש
        service_type = analysis.get('service_type', '')
        relevant_products = self.get_product_pricing(business_category, service_type)
        
        # בחירת תבנית מחיר בהתאם לקטגוריה - fallback אם אין מוצרים
        price_templates = {
            'web_development': {
                'basic_website': {'price': 2500, 'description': 'אתר בסיסי'},
                'ecommerce': {'price': 8000, 'description': 'אתר מסחר אלקטרוני'},
                'custom_app': {'price': 15000, 'description': 'אפליקציה מותאמת'},
                'ai_integration': {'price': 12000, 'description': 'שילוב בינה מלאכותית'}
            },
            'real_estate': {
                'property_management': {'price': 1500, 'description': 'ניהול נכס חודשי'},
                'sales_commission': {'price': 2.5, 'description': 'עמלת מכירה באחוזים'},
                'rental_service': {'price': 500, 'description': 'שירות השכרה'},
                'consultation': {'price': 300, 'description': 'ייעוץ נדל"ני'}
            },
            'education': {
                'private_lesson': {'price': 200, 'description': 'שיעור פרטי'},
                'course_package': {'price': 1200, 'description': 'חבילת קורס'},
                'workshop': {'price': 800, 'description': 'סדנה'},
                'consultation': {'price': 250, 'description': 'ייעוץ מקצועי'}
            }
        }
        
        # יצירת פריטי הצעת מחיר
        quote_items = []
        
        # עדיפות למוצרים מהקטלוג החדש
        if relevant_products:
            # בחירת מוצרים מתאימים לפי מילות מפתח
            message_content = message.content.lower()
            
            # רשימת מוצרים עם ציון התאמה
            product_scores = []
            for product in relevant_products:
                score = 0
                product_name = product['name'].lower()
                product_desc = product['description'].lower()
                
                # ציון התאמה למילות מפתח בהודעה - נותן עדיפות למילות מפתח ספציפיות
                
                # התאמה ספציפית לשפות תכנות ונושאים טכניים
                if 'python' in message_content.lower() and 'python' in product_name.lower():
                    score += 15  # ציון גבוה מאוד להתאמה מדויקת
                if 'javascript' in message_content.lower() and 'javascript' in product_name.lower():
                    score += 15
                if 'html' in message_content.lower() and 'html' in product_name.lower():
                    score += 15
                if 'css' in message_content.lower() and 'css' in product_name.lower():
                    score += 15
                if 'react' in message_content.lower() and 'react' in product_name.lower():
                    score += 15
                if 'מתחילים' in message_content and 'מתחילים' in product_name:
                    score += 12
                if 'מתקדמים' in message_content and 'מתקדמים' in product_name:
                    score += 12
                if 'בסיסי' in message_content and 'בסיסי' in product_name:
                    score += 10
                if 'מלא' in message_content and 'מלא' in product_name:
                    score += 8
                
                # התאמה כללית לסוגי שירותים
                if 'קורס' in message_content and 'קורס' in product_name:
                    score += 8
                if 'הדרכה' in message_content and 'הדרכה' in product_name:
                    score += 8
                if 'פרטי' in message_content and 'פרטי' in product_name:
                    score += 7
                if 'אתר' in message_content and 'אתר' in product_name:
                    score += 8
                if 'בוט' in message_content and ('בוט' in product_name or 'צאטבוט' in product_name or 'צ\'אטבוט' in product_name):
                    score += 10
                
                # נדל"ן
                if 'מכירה' in message_content and 'מכירה' in product_name:
                    score += 8
                if 'השכרה' in message_content and 'השכרה' in product_name:
                    score += 8
                if 'הערכה' in message_content and 'הערכה' in product_name:
                    score += 8
                if 'ניהול' in message_content and 'ניהול' in product_name:
                    score += 8
                if 'דירה' in message_content and 'דירה' in product_name:
                    score += 6
                if 'בית' in message_content and 'בית' in product_name:
                    score += 6
                
                # שירותים כלליים
                if 'ייעוץ' in message_content and 'ייעוץ' in product_name:
                    score += 6
                if 'יועץ' in message_content and 'יועץ' in product_name:
                    score += 6
                if 'אוטומציה' in message_content and 'אוטומציה' in product_name:
                    score += 8
                if 'מחשוב' in message_content and 'מחשוב' in product_name:
                    score += 6
                if 'בטיחות' in message_content and 'בטיחות' in product_name:
                    score += 6
                
                # עונש לחבילות יקרות כשמבקשים משהו בסיסי
                if any(basic_word in message_content for basic_word in ['מתחילים', 'בסיסי', 'פשוט']) and 'חבילת' in product_name:
                    score -= 10
                
                # דרג גם לפי תחום השירות
                if service_type:
                    if service_type.lower() in product_name or service_type.lower() in product_desc:
                        score += 8
                
                product_scores.append((product, score))
            
            # מיון לפי ציון התאמה
            product_scores.sort(key=lambda x: x[1], reverse=True)
            
            # לוג לבדיקה
            logger.info(f"בדיקת התאמת מוצרים להודעה: '{message.content}'")
            for product, score in product_scores[:3]:  # 3 הטובים ביותר
                logger.info(f"  מוצר: {product['name']} - ציון: {score}")
            
            # בחירת המוצר הכי מתאים
            if product_scores and product_scores[0][1] > 0:
                best_product = product_scores[0][0]
                logger.info(f"נבחר מוצר: {best_product['name']} (ציון: {product_scores[0][1]})")
                quote_items.append({
                    'name': best_product['name'],
                    'description': best_product['description'],
                    'quantity': 1,
                    'unit_price': best_product['price'],
                    'total_price': best_product['price'],
                    'product_id': best_product['id']
                })
            else:
                # אם אין התאמה מיוחדת, קח את הזול ביותר
                cheapest_product = min(relevant_products, key=lambda x: x['price'])
                logger.info(f"נבחר מוצר זול ביותר: {cheapest_product['name']} (אין התאמה)")
                quote_items.append({
                    'name': cheapest_product['name'],
                    'description': cheapest_product['description'],
                    'quantity': 1,
                    'unit_price': cheapest_product['price'],
                    'total_price': cheapest_product['price'],
                    'product_id': cheapest_product['id']
                })
        else:
            # fallback לתבניות קבועות
            base_templates = price_templates.get(business_category, {})
            service_type = analysis.get('service_type', '').lower()
            
            for template_key, template_data in base_templates.items():
                if any(keyword in service_type for keyword in template_key.split('_')):
                    quote_items.append({
                        'name': template_data['description'],
                        'description': f"{template_data['description']} - {analysis.get('service_details', '')}",
                        'quantity': 1,
                        'unit_price': template_data['price'],
                        'total_price': template_data['price']
                    })
                    break  # רק פריט אחד מתאים
        
        # אם לא נמצאו פריטים רלוונטיים, הוסף פריט כללי
        if not quote_items:
            quote_items.append({
                'name': analysis.get('service_type', 'שירות מותאם'),
                'description': analysis.get('service_details', 'שירות מותאם לצרכים שלך'),
                'quantity': 1,
                'unit_price': 1000,
                'total_price': 1000
            })
        
        # חישוב סה"כ לפני מס
        subtotal = sum(item['total_price'] for item in quote_items)
        
        # חישוב מס ע"מ (17%)
        tax_rate = 17.0
        tax_amount = subtotal * (tax_rate / 100.0)
        
        # חישוב סכום כולל מס
        total_with_tax = subtotal + tax_amount
        
        # הנחה ללקוח חוזר (מחושבת על הסכום לפני מס)
        discount = 0
        if customer_info and customer_info.get('is_returning_customer'):
            discount = subtotal * 0.1  # 10% הנחה ללקוח חוזר
        
        # חישוב סכום סופי (אחרי הנחה ועם מס)
        final_price = (subtotal - discount) + ((subtotal - discount) * (tax_rate / 100.0))
        
        return {
            'items': quote_items,
            'subtotal': subtotal,
            'discount': discount,
            'tax_rate': tax_rate,
            'tax_amount': tax_amount if discount == 0 else ((subtotal - discount) * (tax_rate / 100.0)),
            'total': final_price,
            'currency': 'ILS',
            'valid_until': (get_current_local_time() + timedelta(days=30)).isoformat(),
            'terms': manifest.get('terms', 'תנאי תשלום: 30 יום'),
            'business_info': manifest.get('business_info', {}),
            'special_notes': analysis.get('special_requirements', '')
        }
    
    def create_quote(self, message: Message) -> Optional[str]:
        """
        יצירת הצעת מחיר שלמה
        
        Args:
            message: ההודעה שמבקשת הצעת מחיר
            
        Returns:
            מזהה ייחודי של הצעת המחיר או None אם נכשל
        """
        try:
            # בדיקה אם צריך ליצור הצעת מחיר
            if not self.should_create_quote(message):
                return None
                
            # ניתוח הבקשה - משתמש בנתונים קיימים או ניתוח בסיסי
            analysis = {}
            if message.business_category and message.intent:
                # אם יש כבר נתוני ניתוח, השתמש בהם
                analysis = {
                    'service_type': self._extract_service_type(message.content, message.business_category),
                    'service_details': message.content,
                    'urgency': 'medium',
                    'business_category': message.business_category,
                    'intent': message.intent,
                    'quote_complexity': 'simple',
                    'estimated_response_time': '24'
                }
                logger.info(f"משתמש בניתוח קיים עבור הודעה {message.id}")
            else:
                # ניתוח מלא רק אם אין נתונים קיימים
                analysis = self.analyze_quote_request(message)
                if not analysis:
                    logger.warning(f"לא הצלחתי לנתח בקשת הצעת מחיר עבור הודעה {message.id}")
                    # יצירת ניתוח בסיסי
                    analysis = {
                        'service_type': 'שירות כללי',
                        'service_details': message.content,
                        'urgency': 'medium',
                        'business_category': message.business_category or 'general',
                        'intent': message.intent or 'price_inquiry',
                        'quote_complexity': 'simple',
                        'estimated_response_time': '24'
                    }
            
            # איתור הלקוח או הליד
            phone_number = PhoneNumber.query.get(message.sender_id)
            if not phone_number:
                logger.error(f"לא נמצא מספר טלפון עבור הודעה {message.id}")
                return None
            
            lead = Lead.query.filter_by(phone_number_id=phone_number.id).first()
            customer = Customer.query.filter_by(phone_number_id=phone_number.id).first()
            
            # הכנת מידע על הלקוח
            customer_info = {}
            if customer:
                customer_info = {
                    'name': customer.name,
                    'company': customer.company_name,
                    'is_returning_customer': True,
                    'business_category': customer.business_category
                }
            elif lead:
                customer_info = {
                    'name': lead.name,
                    'company': None,
                    'is_returning_customer': False,
                    'business_category': lead.business_category
                }
            
            # יצירת תוכן הצעת המחיר
            quote_content = self.generate_quote_content(message, analysis, customer_info)
            
            # מציאת מותג מתאים
            brand = Brand.get_brand_by_category(message.business_category)
            
            # יצירת מזהה ייחודי
            quote_id = self._generate_quote_id()
            
            # שמירת הצעת המחיר במסד הנתונים
            quote = PriceQuote(
                quote_id=quote_id,
                message_id=message.id,
                phone_number_id=phone_number.id,
                lead_id=lead.id if lead else None,
                customer_id=customer.id if customer else None,
                brand_id=brand.id if brand else None,
                business_category=message.business_category or 'web_development',
                status='draft',
                content=quote_content,
                total_amount=float(quote_content['total']),
                currency=quote_content['currency'],
                valid_until=self._parse_datetime(quote_content['valid_until']),
                created_at=get_current_local_time()
            )
            
            db.session.add(quote)
            db.session.flush()
            
            # הוספת פריטי הצעת המחיר
            for item_data in quote_content['items']:
                quote_item = SMSQuoteItem(
                    quote_id=quote.id,
                    name=item_data['name'],
                    description=item_data['description'],
                    quantity=item_data['quantity'],
                    unit_price=item_data['unit_price'],
                    total_price=item_data['total_price'],
                    product_id=item_data.get('product_id')  # שדה חדש
                )
                db.session.add(quote_item)
            
            db.session.commit()
            
            logger.info(f"נוצרה הצעת מחיר {quote_id} עבור הודעה {message.id}")
            
            # 🤖 SWARM: Publish quote_created event
            try:
                from services.swarm_event_publisher import swarm_event_publisher
                swarm_event_publisher.publish_quote_created(
                    quote_id=quote_id,
                    quote_data={
                        "customer_phone": phone_number.number,
                        "total_amount": quote.total_amount,
                        "business_category": quote.business_category,
                        "products_count": len(quote_content.get('items', [])),
                        "message_id": message.id
                    }
                )
            except Exception as e:
                logger.warning(f"Failed to publish swarm event for quote creation: {str(e)}")
            
            # NOTE: לא שולחים הודעה כאן כי היא נשלחת ב-sms_auto_response.py
            # כדי למנוע שיכפול הודעות
            logger.info(f"הצעת מחיר {quote_id} נוצרה - תגובת SMS תישלח ב-sms_auto_response.py")
            
            return quote_id
            
        except Exception as e:
            logger.error(f"שגיאה ביצירת הצעת מחיר: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            try:
                db.session.rollback()
            except:
                pass
            return None
    
    def generate_quote_link(self, quote_id: str) -> str:
        """
        יצירת לינק לצפיה בהצעת מחיר
        
        Args:
            quote_id: מזהה הצעת המחיר
            
        Returns:
            לינק לצפיה בהצעת המחיר
        """
        # יצירת לינק לצפיה בהצעת המחיר
        import os
        base_url = os.environ.get("APP_BASE_URL", "https://3a34dfb4-303b-416e-974e-c7b867296333-00-328f3yh68mqi4.spock.replit.dev")
        return f"{base_url}/quote/{quote_id}"
    
    def send_quote_notification(self, quote_id: str) -> bool:
        """
        שליחת הודעה עם לינק לצפיה בהצעת מחיר
        
        Args:
            quote_id: מזהה הצעת המחיר
            
        Returns:
            True אם ההודעה נשלחה בהצלחה
        """
        try:
            # איתור הצעת המחיר
            quote = PriceQuote.query.filter_by(quote_id=quote_id).first()
            if not quote:
                logger.error(f"לא נמצאה הצעת מחיר {quote_id}")
                return False
            
            # איתור מספר הטלפון
            phone_number = PhoneNumber.query.get(quote.phone_number_id)
            if not phone_number:
                logger.error(f"לא נמצא מספר טלפון עבור הצעת מחיר {quote_id}")
                return False
            
            # יצירת הודעה
            quote_link = self.generate_quote_link(quote_id)
            customer_name = ""
            
            if quote.customer:
                customer_name = quote.customer.name
            elif quote.lead:
                customer_name = quote.lead.name
            
            message_content = f"""
שלום {customer_name}!

הכנתי עבורך הצעת מחיר מותאמת אישית 📋

💰 סה"כ: {quote.total_amount:,.0f} {quote.currency} (כולל מס ע"מ)
⏰ תוקף ההצעה: {quote.valid_until.strftime('%d/%m/%Y')}

👀 לצפיה ואישור/דחיית ההצעה:
{quote_link}

ההצעה כוללת פירוט מלא של כל השירותים והעלויות.
המס ע"מ (17%) יתווסף לחשבון הסופי.
תוכל לאשר או לדחות את ההצעה ישירות בדף באמצעות כפתורים.

יש לך שאלות? אשמח לעזור! 😊
            """.strip()
            
            # שליחת ההודעה
            result = send_sms(
                phone_number=phone_number.number,
                message=message_content
            )
            
            # בדיקה אם ההודעה נשלחה בהצלחה
            success = result and result.get('success', False)
            
            if success:
                # עדכון סטטוס הצעת המחיר
                quote.status = 'sent'
                quote.sent_at = get_current_local_time()
                db.session.commit()
                
                logger.info(f"נשלחה הודעת הצעת מחיר {quote_id} ל-{phone_number.number}")
                return True
            else:
                logger.error(f"שגיאה בשליחת הודעת הצעת מחיר {quote_id}")
                return False
                
        except Exception as e:
            logger.error(f"שגיאה בשליחת התראת הצעת מחיר: {str(e)}")
            return False
    
    def _generate_quote_id(self) -> str:
        """יצירת מזהה ייחודי להצעת מחיר"""
        timestamp = get_current_local_time().strftime('%Y%m%d')
        random_suffix = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
        return f"Q{timestamp}-{random_suffix}"
    
    def _parse_datetime(self, date_value):
        """מתפקד בטיפול בתאריכים מפורמטים שונים"""
        from datetime import datetime, timedelta
        
        if isinstance(date_value, datetime):
            return date_value
        elif isinstance(date_value, str):
            try:
                # נסיון לפענח תאריך ISO
                if 'T' in date_value:
                    # אם יש Z בסוף, תחליף אותו
                    if date_value.endswith('Z'):
                        date_value = date_value[:-1] + '+00:00'
                    return datetime.fromisoformat(date_value)
                else:
                    # נסיון לפענח פורמט אחר
                    return datetime.fromisoformat(date_value)
            except (ValueError, TypeError):
                # אם הפענוח נכשל, החזר תאריך עכשיו + 30 יום
                return get_current_local_time() + timedelta(days=30)
        else:
            # אם זה לא תאריך וגם לא string, החזר ברירת מחדל
            return get_current_local_time() + timedelta(days=30)
    
    def get_quote_by_id(self, quote_id: str) -> Optional[PriceQuote]:
        """איתור הצעת מחיר לפי מזהה"""
        return PriceQuote.query.filter_by(quote_id=quote_id).first()
    
    def mark_quote_viewed(self, quote_id: str) -> bool:
        """סימון הצעת מחיר כנצפתה"""
        try:
            quote = self.get_quote_by_id(quote_id)
            if quote:
                quote.viewed_at = get_current_local_time()
                if quote.status == 'sent':
                    quote.status = 'viewed'
                db.session.commit()
                logger.info(f"הצעת מחיר {quote_id} נצפתה")
                return True
            return False
        except Exception as e:
            logger.error(f"שגיאה בסימון הצעת מחיר כנצפתה: {str(e)}")
            return False
    
    def _get_business_info(self, business_category: str) -> dict:
        """קבלת מידע עסקי לפי קטגוריה - משתמש במידע מותג אמיתי"""
        from models import Brand
        
        # Map business categories to brand codes
        brand_code_mapping = {
            'web_development': 'bdnhost',
            'real_estate': 'real_estate',
            'education': 'education'
        }
        
        brand_code = brand_code_mapping.get(business_category)
        brand = None
        
        if brand_code:
            brand = Brand.query.filter_by(code=brand_code, is_active=True).first()
        
        # Default fallback if no brand found
        if not brand:
            brand = Brand.query.filter_by(is_active=True).first()
        
        # Build business info based on brand data
        if brand:
            return {
                'name': brand.name or 'השירותים שלנו',
                'terms': brand.payment_terms or 'תנאי תשלום: 30 יום',
                'business_info': {
                    'phone': brand.contact_phone or '054-4995151',
                    'email': brand.contact_email,
                    'website': brand.website_url,
                    'description': brand.description or f'מתמחים ב{business_category}'
                }
            }
        else:
            # Ultimate fallback if no brands exist
            return {
                'name': 'שירותים מקצועיים',
                'terms': 'תנאי תשלום: 30 יום',
                'business_info': {'phone': '054-4995151'}
            }
    
    def _extract_service_type(self, content: str, business_category: str) -> str:
        """חילוץ סוג השירות מתוכן ההודעה"""
        content_lower = content.lower()
        
        if business_category == 'education':
            if 'הדרכה פרטית' in content_lower or 'שיעור פרטי' in content_lower:
                return 'הדרכה פרטית'
            elif 'קורס' in content_lower or 'חבילה' in content_lower:
                return 'חבילת קורס'
            elif 'סדנה' in content_lower:
                return 'סדנה'
            else:
                return 'שירותי הדרכה'
                
        elif business_category == 'web_development':
            if 'אתר' in content_lower:
                return 'פיתוח אתר'
            elif 'אפליקציה' in content_lower or 'אפ' in content_lower:
                return 'פיתוח אפליקציה'
            elif 'צאטבוט' in content_lower or 'בוט' in content_lower:
                return 'צאטבוט'
            else:
                return 'פיתוח תוכנה'
                
        elif business_category == 'real_estate':
            if 'מכירה' in content_lower:
                return 'שירותי מכירה'
            elif 'השכרה' in content_lower:
                return 'שירותי השכרה'
            elif 'הערכה' in content_lower or 'שווי' in content_lower:
                return 'הערכת שווי'
            else:
                return 'שירותי נדל"ן'
                
        return 'שירות כללי'