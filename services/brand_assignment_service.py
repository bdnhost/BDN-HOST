#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
שירות הקצאת מותגים אוטומטית וידנית
מנהל את הקצאת המותגים ללידים, לקוחות וקמפיינים
"""

import logging
from typing import Optional, List, Dict, Any, Union
from datetime import datetime

from models import Brand, Lead, Customer, Campaign, db
from services.enhanced_llm_service import EnhancedLLMService

logger = logging.getLogger(__name__)


class BrandAssignmentService:
    """
    שירות מתקדם להקצאת מותגים
    תומך בהקצאה אוטומטית, ידנית, ובחוקים מותאמים אישית
    """
    
    def __init__(self):
        self.llm_service = EnhancedLLMService()
        self._brand_mapping_cache = None
        
    def get_brand_mapping(self) -> Dict[str, int]:
        """
        קבלת מיפוי מותגים עם cache
        """
        if self._brand_mapping_cache is None:
            self._refresh_brand_mapping()
        return self._brand_mapping_cache
        
    def _refresh_brand_mapping(self):
        """עדכון cache של מיפוי המותגים"""
        try:
            brands = Brand.query.all()
            mapping = {}
            
            for brand in brands:
                # מיפוי ישיר לפי קוד
                mapping[brand.code] = brand.id
                
                # מיפויים נוספים לפי הקטגוריות העסקיות
                if brand.code == 'bdnhost':
                    mapping['web_development'] = brand.id
                    mapping['general'] = brand.id
                elif brand.code == 'education':
                    mapping['education'] = brand.id
                    mapping['training'] = brand.id
                    mapping['הדרכות'] = brand.id
                elif brand.code == 'real_estate':
                    mapping['real_estate'] = brand.id
                    mapping['נדל"ן'] = brand.id
                elif brand.code == 'digital_marketing':
                    mapping['digital_marketing'] = brand.id
                    mapping['marketing'] = brand.id
                elif brand.code == 'talgal_pools':
                    mapping['pools'] = brand.id
                    mapping['בריכות'] = brand.id
                elif brand.code.startswith('babaJACO'):
                    mapping['restaurant'] = brand.id
                    mapping['food'] = brand.id
                elif brand.code == 'shlomi_online':
                    mapping['media'] = brand.id
                    mapping['news'] = brand.id
            
            self._brand_mapping_cache = mapping
            logger.info(f"עודכן מיפוי מותגים: {len(mapping)} מיפויים")
            
        except Exception as e:
            logger.error(f"שגיאה ברענון מיפוי מותגים: {str(e)}")
            self._brand_mapping_cache = {}
    
    def get_default_brand_id(self) -> Optional[int]:
        """קבלת מותג ברירת מחדל (BDNHOST)"""
        mapping = self.get_brand_mapping()
        return mapping.get('general') or mapping.get('bdnhost')
    
    def assign_brand_by_category(self, business_category: str) -> Optional[int]:
        """
        הקצאת מותג לפי קטגוריה עסקית
        """
        if not business_category:
            return self.get_default_brand_id()
        
        mapping = self.get_brand_mapping()
        category_lower = business_category.lower().strip()
        
        # חיפוש ישיר
        if category_lower in mapping:
            return mapping[category_lower]
        
        # חיפוש חלקי
        for key, brand_id in mapping.items():
            if key in category_lower or category_lower in key:
                return mapping[key]
        
        # ברירת מחדל
        return self.get_default_brand_id()
    
    def assign_brand_by_content_ai(self, content: str, context: Dict = None) -> Optional[int]:
        """
        הקצאת מותג לפי תוכן באמצעות AI
        """
        try:
            if not content or not content.strip():
                return self.get_default_brand_id()
            
            # בניית prompt לזיהוי מותג
            brands_info = []
            brands = Brand.query.all()
            
            for brand in brands:
                brands_info.append({
                    'id': brand.id,
                    'name': brand.name,
                    'code': brand.code,
                    'description': brand.description or '',
                    'specialties': brand.specialties or []
                })
            
            prompt = f"""
            נתון להלן תוכן הודעה מלקוח וכן רשימת המותגים הזמינים.
            עליך לזהות איזה מותג הכי מתאים לתוכן.
            
            תוכן ההודעה:
            "{content}"
            
            מותגים זמינים:
            {brands_info}
            
            החזר רק את מספר הID של המותג המתאים ביותר (מספר בלבד).
            אם לא בטוח, החזר 1 (BDNHOST).
            """
            
            response = self.llm_service.analyze_message_content(
                message_content=content,
                custom_prompt=prompt
            )
            
            if response and response.get('success'):
                analysis = response.get('analysis', {})
                if 'brand_id' in analysis:
                    return int(analysis['brand_id'])
                
                # ניסיון לחלץ מספר מהתגובה
                response_text = str(analysis.get('response', ''))
                import re
                numbers = re.findall(r'\d+', response_text)
                if numbers:
                    brand_id = int(numbers[0])
                    # וידוא שהמותג קיים
                    if Brand.query.get(brand_id):
                        return brand_id
            
        except Exception as e:
            logger.error(f"שגיאה בהקצאת מותג באמצעות AI: {str(e)}")
        
        return self.get_default_brand_id()
    
    def assign_brand_by_source(self, source: str, source_data: Dict = None) -> Optional[int]:
        """
        הקצאת מותג לפי מקור הליד
        """
        if not source:
            return self.get_default_brand_id()
        
        # אם זה מגיע מדף נחיתה
        if source == 'landing_page' and source_data and 'landing_page_id' in source_data:
            try:
                from models import LandingPage
                landing_page = LandingPage.query.get(source_data['landing_page_id'])
                if landing_page and landing_page.brand_id:
                    return landing_page.brand_id
            except Exception as e:
                logger.error(f"שגיאה בקבלת מותג מדף נחיתה: {str(e)}")
        
        # אם זה מגיע מטופס
        if source == 'form' and source_data and 'form_brand_id' in source_data:
            return source_data['form_brand_id']
        
        # ברירת מחדל לפי מקור
        source_mapping = {
            'sms': self.get_default_brand_id(),
            'website': self.get_default_brand_id(),
            'referral': self.get_default_brand_id()
        }
        
        return source_mapping.get(source, self.get_default_brand_id())
    
    def auto_assign_lead_brand(self, lead: Lead, override_existing: bool = False) -> bool:
        """
        הקצאה אוטומטית של מותג לליד
        """
        try:
            # אם כבר יש מותג ולא רוצים לדרוס
            if lead.brand_id and not override_existing:
                logger.info(f"לליד #{lead.id} כבר יש מותג #{lead.brand_id}")
                return True
            
            brand_id = None
            
            # שלב 1: לפי מקור
            if lead.source and hasattr(lead, 'source_data'):
                brand_id = self.assign_brand_by_source(lead.source, lead.source_data)
            
            # שלב 2: לפי קטגוריה עסקית
            if not brand_id and lead.business_category:
                brand_id = self.assign_brand_by_category(lead.business_category)
            
            # שלב 3: לפי תוכן הודעות (אם יש)
            if not brand_id and lead.notes:
                brand_id = self.assign_brand_by_content_ai(lead.notes)
            
            # שלב 4: ברירת מחדל
            if not brand_id:
                brand_id = self.get_default_brand_id()
            
            if brand_id:
                lead.brand_id = brand_id
                lead.updated_at = datetime.utcnow()
                db.session.commit()
                
                logger.info(f"הוקצה מותג #{brand_id} לליד #{lead.id}")
                return True
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"שגיאה בהקצאה אוטומטית לליד #{lead.id}: {str(e)}")
        
        return False
    
    def auto_assign_customer_brand(self, customer: Customer, override_existing: bool = False) -> bool:
        """
        הקצאה אוטומטית של מותג ללקוח
        """
        try:
            # אם כבר יש מותג ולא רוצים לדרוס
            if customer.brand_id and not override_existing:
                logger.info(f"ללקוח #{customer.id} כבר יש מותג #{customer.brand_id}")
                return True
            
            brand_id = None
            
            # שלב 1: לפי הליד המקורי (אם קיים)
            original_lead = Lead.query.filter_by(converted_to_customer_id=customer.id).first()
            if original_lead and original_lead.brand_id:
                brand_id = original_lead.brand_id
            
            # שלב 2: לפי קטגוריה עסקית
            if not brand_id and customer.business_category:
                brand_id = self.assign_brand_by_category(customer.business_category)
            
            # שלב 3: ברירת מחדל
            if not brand_id:
                brand_id = self.get_default_brand_id()
            
            if brand_id:
                customer.brand_id = brand_id
                customer.updated_at = datetime.utcnow()
                db.session.commit()
                
                logger.info(f"הוקצה מותג #{brand_id} ללקוח #{customer.id}")
                return True
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"שגיאה בהקצאה אוטומטית ללקוח #{customer.id}: {str(e)}")
        
        return False
    
    def auto_assign_campaign_brand(self, campaign: Campaign, override_existing: bool = False) -> bool:
        """
        הקצאה אוטומטית של מותג לקמפיין
        """
        try:
            # אם כבר יש מותג ולא רוצים לדרוס
            if campaign.brand_id and not override_existing:
                logger.info(f"לקמפיין #{campaign.id} כבר יש מותג #{campaign.brand_id}")
                return True
            
            brand_id = None
            
            # שלב 1: לפי סוג הקמפיין
            if campaign.campaign_type:
                brand_id = self.assign_brand_by_category(campaign.campaign_type)
            
            # שלב 2: לפי תיאור הקמפיין
            if not brand_id and campaign.description:
                brand_id = self.assign_brand_by_content_ai(campaign.description)
            
            # שלב 3: לפי שם הקמפיין
            if not brand_id and campaign.name:
                brand_id = self.assign_brand_by_content_ai(campaign.name)
            
            # שלב 4: ברירת מחדל
            if not brand_id:
                brand_id = self.get_default_brand_id()
            
            if brand_id:
                campaign.brand_id = brand_id
                campaign.updated_at = datetime.utcnow()
                db.session.commit()
                
                logger.info(f"הוקצה מותג #{brand_id} לקמפיין #{campaign.id}")
                return True
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"שגיאה בהקצאה אוטומטית לקמפיין #{campaign.id}: {str(e)}")
        
        return False
    
    def batch_assign_brands(self, entity_type: str, entity_ids: List[int], brand_id: int) -> Dict[str, Any]:
        """
        הקצאה מרובה של מותג לרשימת רשומות
        """
        try:
            # בדיקת תקינות המותג
            brand = Brand.query.get(brand_id)
            if not brand:
                return {'success': False, 'error': 'מותג לא נמצא'}
            
            success_count = 0
            failed_ids = []
            
            if entity_type == 'leads':
                entities = Lead.query.filter(Lead.id.in_(entity_ids)).all()
            elif entity_type == 'customers':
                entities = Customer.query.filter(Customer.id.in_(entity_ids)).all()
            elif entity_type == 'campaigns':
                entities = Campaign.query.filter(Campaign.id.in_(entity_ids)).all()
            else:
                return {'success': False, 'error': 'סוג ישות לא תקין'}
            
            for entity in entities:
                try:
                    entity.brand_id = brand_id
                    entity.updated_at = datetime.utcnow()
                    success_count += 1
                except Exception as e:
                    failed_ids.append(entity.id)
                    logger.error(f"שגיאה בעדכון ישות #{entity.id}: {str(e)}")
            
            db.session.commit()
            
            return {
                'success': True,
                'updated_count': success_count,
                'failed_ids': failed_ids,
                'brand_name': brand.name
            }
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"שגיאה בהקצאה מרובה: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def get_brand_statistics(self) -> Dict[str, Any]:
        """
        קבלת סטטיסטיקות מותגים
        """
        try:
            stats = {}
            
            # סטטיסטיקות לידים
            lead_stats = db.session.execute("""
                SELECT b.name as brand_name, b.code as brand_code, COUNT(l.id) as count
                FROM brand b
                LEFT JOIN lead l ON b.id = l.brand_id
                GROUP BY b.id, b.name, b.code
                ORDER BY count DESC
            """).fetchall()
            
            # סטטיסטיקות לקוחות
            customer_stats = db.session.execute("""
                SELECT b.name as brand_name, b.code as brand_code, COUNT(c.id) as count
                FROM brand b
                LEFT JOIN customer c ON b.id = c.brand_id
                GROUP BY b.id, b.name, b.code
                ORDER BY count DESC
            """).fetchall()
            
            # סטטיסטיקות קמפיינים
            campaign_stats = db.session.execute("""
                SELECT b.name as brand_name, b.code as brand_code, COUNT(camp.id) as count
                FROM brand b
                LEFT JOIN campaign camp ON b.id = camp.brand_id
                GROUP BY b.id, b.name, b.code
                ORDER BY count DESC
            """).fetchall()
            
            stats = {
                'leads': [{'brand': row[0], 'code': row[1], 'count': row[2]} for row in lead_stats],
                'customers': [{'brand': row[0], 'code': row[1], 'count': row[2]} for row in customer_stats],
                'campaigns': [{'brand': row[0], 'code': row[1], 'count': row[2]} for row in campaign_stats]
            }
            
            return stats
            
        except Exception as e:
            logger.error(f"שגיאה בקבלת סטטיסטיקות מותגים: {str(e)}")
            return {}
    
    def refresh_cache(self):
        """רענון cache"""
        self._brand_mapping_cache = None
        self._refresh_brand_mapping()


# יצירת instance גלובלי
brand_assignment_service = BrandAssignmentService()