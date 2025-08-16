# -*- coding: utf-8 -*-
"""
Form Integration Service
שירות אינטגרציה חכמה של טפסים בדפי נחיתה מיובאים

מטרה: לזהות ולהתאים טפסים בקוד HTML למודל הלידים של המערכת
"""

import logging
import re
from typing import Dict, List, Any, Optional, Tuple
from bs4 import BeautifulSoup
from datetime import datetime
import pytz

logger = logging.getLogger(__name__)


class FormIntegrationService:
    """שירות לאינטגרציה חכמה של טפסים בדפי נחיתה"""
    
    # מיפוי שדות - מחבר בין שמות שדות נפוצים לשדות במודל Lead
    # שדות נוספים יישמרו ב-custom_fields כ-JSON
    FIELD_MAPPING = {
        # שמות שדות בעברית
        'שם': 'name',
        'שם מלא': 'name',
        'שם פרטי': 'name',
        'שם משפחה': 'name',
        'שם הפרטי': 'name',
        'שם המשפחה': 'name',
        'טלפון': 'phone',
        'פלאפון': 'phone',
        'סלולרי': 'phone',
        'מספר טלפון': 'phone',
        'מייל': 'email',
        'אימייל': 'email',
        'דואל': 'email',
        'דוא"ל': 'email',
        'כתובת מייל': 'email',
        'עסק': 'business_name',
        'חברה': 'business_name',
        'שם העסק': 'business_name',
        'שם החברה': 'business_name',
        'עיר': 'city',
        'כתובת': 'address',
        'הודעה': 'notes',
        'פרטים': 'notes',
        'פנייה': 'notes',
        'תוכן': 'notes',
        'הערות': 'notes',
        
        # שמות שדות באנגלית
        'name': 'name',
        'full_name': 'name',
        'fullname': 'name',
        'first_name': 'name',
        'last_name': 'name',
        'phone': 'phone',
        'telephone': 'phone',
        'mobile': 'phone',
        'email': 'email',
        'e-mail': 'email',
        'email_address': 'email',
        'company': 'business_name',
        'business': 'business_name',
        'company_name': 'business_name',
        'business_name': 'business_name',
        'city': 'city',
        'address': 'address',
        'message': 'notes',
        'comments': 'notes',
        'details': 'notes',
        'content': 'notes',
        'notes': 'notes',
        'inquiry': 'notes'
    }
    
    @staticmethod
    def detect_and_integrate_forms(html_content: str, landing_page_id: int) -> Tuple[str, Dict[str, Any]]:
        """
        זיהוי והתאמת טפסים ב-HTML
        
        Args:
            html_content: תוכן ה-HTML
            landing_page_id: ID של דף הנחיתה
        
        Returns:
            tuple: (HTML מותאם, מידע על הטפסים שהתגלו)
        """
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            forms = soup.find_all('form')
            
            integration_info = {
                'forms_found': len(forms),
                'forms_integrated': 0,
                'forms_details': []
            }
            
            for i, form in enumerate(forms):
                form_info = FormIntegrationService._analyze_form(form, i)
                
                if form_info['has_lead_fields']:
                    # התאמת הטופס למערכת שלנו
                    FormIntegrationService._adapt_form_to_system(
                        form, landing_page_id, form_info
                    )
                    integration_info['forms_integrated'] += 1
                    logger.info(f"טופס #{i+1} הותאם למערכת הלידים")
                
                integration_info['forms_details'].append(form_info)
            
            return str(soup), integration_info
            
        except Exception as e:
            logger.error(f"שגיאה באינטגרציה של טפסים: {str(e)}")
            return html_content, {'error': str(e)}
    
    @staticmethod
    def _analyze_form(form, form_index: int) -> Dict[str, Any]:
        """ניתוח טופס וזיהוי שדות רלוונטיים"""
        form_info = {
            'index': form_index,
            'method': form.get('method', 'GET').upper(),
            'action': form.get('action', ''),
            'fields': [],
            'has_lead_fields': False,
            'mapped_fields': {}
        }
        
        # חיפוש כל שדות הקלט
        input_elements = form.find_all(['input', 'textarea', 'select'])
        
        for element in input_elements:
            field_info = FormIntegrationService._analyze_field(element)
            if field_info:
                form_info['fields'].append(field_info)
                
                # אם השדה רלוונטי לליד
                if field_info.get('lead_field'):
                    form_info['has_lead_fields'] = True
                    form_info['mapped_fields'][field_info['name']] = field_info['lead_field']
        
        return form_info
    
    @staticmethod
    def _analyze_field(element) -> Optional[Dict[str, Any]]:
        """ניתוח שדה בודד"""
        if element.name == 'input' and element.get('type') in ['hidden', 'submit', 'button']:
            return None
        
        field_info = {
            'tag': element.name,
            'type': element.get('type', 'text'),
            'name': element.get('name', ''),
            'id': element.get('id', ''),
            'placeholder': element.get('placeholder', ''),
            'label': '',
            'required': element.has_attr('required'),
            'lead_field': None
        }
        
        # חיפוש תווית (label) של השדה
        field_info['label'] = FormIntegrationService._find_field_label(element)
        
        # זיהוי שדה רלוונטי לליד
        field_info['lead_field'] = FormIntegrationService._map_to_lead_field(field_info)
        
        return field_info
    
    @staticmethod
    def _find_field_label(element) -> str:
        """חיפוש תווית השדה"""
        # חיפוש על פי ID
        if element.get('id'):
            label = element.find_previous('label', {'for': element.get('id')})
            if label:
                return label.get_text().strip()
        
        # חיפוש תווית קרובה
        label = element.find_previous('label')
        if label:
            return label.get_text().strip()
        
        # חיפוש טקסט קרוב
        prev_text = element.find_previous(text=True)
        if prev_text:
            text = prev_text.strip()
            if text and len(text) < 50:
                return text
        
        return ''
    
    @staticmethod
    def _map_to_lead_field(field_info: Dict[str, Any]) -> Optional[str]:
        """מיפוי שדה לשדה במודל Lead"""
        # טקסטים לבדיקה
        texts_to_check = [
            field_info.get('name', '').lower(),
            field_info.get('id', '').lower(), 
            field_info.get('placeholder', '').lower(),
            field_info.get('label', '').lower()
        ]
        
        # בדיקה לפי סוג השדה
        field_type = field_info.get('type', '').lower()
        if field_type == 'email':
            return 'email'
        if field_type == 'tel':
            return 'phone'
        
        # בדיקה לפי תוכן הטקסטים
        for text in texts_to_check:
            if not text:
                continue
                
            # בדיקה ישירה במילון המיפוי
            if text in FormIntegrationService.FIELD_MAPPING:
                return FormIntegrationService.FIELD_MAPPING[text]
            
            # בדיקה חלקית
            for key, value in FormIntegrationService.FIELD_MAPPING.items():
                if key in text or text in key:
                    return value
        
        return None
    
    @staticmethod
    def _adapt_form_to_system(form, landing_page_id: int, form_info: Dict[str, Any]):
        """התאמת טופס למערכת"""
        # שינוי method ל-POST
        form['method'] = 'POST'
        
        # שינוי action לendpoint החדש
        form['action'] = f'/landing-form/{landing_page_id}'
        
        # הוספת CSRF token (אם נדרש)
        csrf_input = BeautifulSoup('<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">', 'html.parser')
        form.insert(0, csrf_input)
        
        # הוספת שדה לזיהוי מקור הליד
        source_input = BeautifulSoup(f'<input type="hidden" name="lead_source" value="landing_page_{landing_page_id}">', 'html.parser')
        form.insert(1, source_input)
        
        # הוספת שדה למידע על המיפוי
        mapping_input = BeautifulSoup(f'<input type="hidden" name="field_mapping" value="{form_info["mapped_fields"]}">', 'html.parser')
        form.insert(2, mapping_input)
        
        logger.info(f"טופס הותאם למערכת עם {len(form_info['mapped_fields'])} שדות ממופים")


    @staticmethod
    def create_lead_from_form_data(form_data: Dict[str, Any], landing_page_id: Optional[int] = None) -> Optional[Any]:
        """יצירת ליד מנתוני טופס"""
        try:
            from app import db, app
            
            # Import within app context to avoid circular imports
            with app.app_context():
                from models import PhoneNumber, Lead
                from services.datetime_service import now as local_now
                
                logger.info(f"יצירת ליד מנתוני טופס: {list(form_data.keys())}")
                
                # חילוץ נתונים בסיסיים
                name = form_data.get('name', '').strip() or form_data.get('fullName', '').strip() or form_data.get('full_name', '').strip()
                phone = form_data.get('phone', '').strip() or form_data.get('telephone', '').strip() or form_data.get('mobile', '').strip()
                email = form_data.get('email', '').strip() or None
                notes = form_data.get('notes', '').strip() or form_data.get('message', '').strip() or None
                business_category = form_data.get('business_category', 'general')
                source = form_data.get('source', 'landing_page')
                interest_level = int(form_data.get('interest_level', 3))
                
                # נקה מספר טלפון
                if phone:
                    phone = FormIntegrationService._clean_phone_number(phone)
                
                # וידוא שיש לפחות שם וטלפון
                if not name or not phone:
                    logger.error("שם או טלפון חסרים בנתוני הטופס")
                    return None
                
                # יצירת/חיפוש מספר טלפון
                phone_obj = PhoneNumber.query.filter_by(number=phone).first()
                if not phone_obj:
                    phone_obj = PhoneNumber(
                        number=phone,
                        name=name,
                        country_code='+972',
                        created_at=local_now()
                    )
                    db.session.add(phone_obj)
                    db.session.flush()  # Get the ID
                
                # בדיקה אם כבר קיים ליד עם הטלפון הזה
                existing_lead = Lead.query.filter_by(phone_number_id=phone_obj.id).first()
                if existing_lead:
                    logger.info(f"ליד קיים עבור טלפון {phone} - מעדכן פרטים")
                    # עדכן פרטים קיימים
                    if name:
                        existing_lead.name = name
                    if email:
                        existing_lead.email = email
                    if notes:
                        existing_lead.notes = notes
                    existing_lead.updated_at = local_now()
                    db.session.commit()
                    return existing_lead
                
                # יצירת ליד חדש
                new_lead = Lead(
                    phone_number_id=phone_obj.id,
                    name=name,
                    email=email,
                    business_category=business_category,
                    source=source,
                    status='new',
                    interest_level=interest_level,
                    notes=notes,
                    assigned_to='מערכת אוטומטית',
                    created_at=local_now()
                )
                
                # הוספת שדות נוספים ל-custom_fields
                standard_fields = {
                    'name', 'phone', 'email', 'business_category', 'source', 
                    'status', 'interest_level', 'notes', 'assigned_to', 
                    'landing_page_id', 'page_id', 'fullName', 'full_name',
                    'telephone', 'mobile', 'message'
                }
                
                custom_data = {}
                for key, value in form_data.items():
                    if key not in standard_fields and value:
                        custom_data[key] = value
                
                if custom_data:
                    new_lead.custom_fields = custom_data
                
                # שמירה במסד הנתונים
                db.session.add(new_lead)
                db.session.commit()
                
                logger.info(f"נוצר ליד חדש #{new_lead.id} מדף נחיתה - {name}")
                return new_lead
                
        except Exception as e:
            logger.error(f"שגיאה ביצירת ליד מטופס: {str(e)}")
            import traceback
            traceback.print_exc()
            try:
                if 'db' in locals():
                    db.session.rollback()
            except:
                pass
            return None
                        custom_data[key] = value
                
                if custom_data:
                new_lead.custom_fields = custom_fields
            
            # שמירה במסד הנתונים
            db.session.add(new_lead)
            db.session.commit()
            
            logger.info(f"נוצר ליד חדש #{new_lead.id} מדף נחיתה #{landing_page_id} - {name}")
            return new_lead
            
        except Exception as e:
            logger.error(f"שגיאה ביצירת ליד מטופס: {str(e)}")
            if 'db' in locals():
                db.session.rollback()
            return None