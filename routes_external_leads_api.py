"""
External Leads API Routes
נתיבי API לקבלת לידים ממקורות חיצוניים
"""

import logging
from datetime import datetime
from flask import Blueprint, request, jsonify, abort
from functools import wraps
import hashlib
import hmac
import json
from typing import Dict, Any, Optional

from models import Lead, PhoneNumber, Customer, Brand, db
from services.datetime_service import now as local_now

logger = logging.getLogger(__name__)

# Create blueprint
external_leads_api = Blueprint('external_leads_api', __name__)

# API Keys for authentication (in production, store these securely)
API_KEYS = {
    'facebook_leads': 'fb_leads_2024_secure_key',
    'google_ads': 'ga_leads_2024_secure_key', 
    'website_forms': 'web_forms_2024_secure_key',
    'landing_pages': 'lp_forms_2024_secure_key',
    'general': 'general_api_2024_secure_key'
}

def require_api_key(f):
    """Decorator לוידוא API key"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key') or request.args.get('api_key')
        
        if not api_key:
            logger.warning("API request without key")
            return jsonify({'error': 'API key required', 'success': False}), 401
            
        if api_key not in API_KEYS.values():
            logger.warning(f"Invalid API key attempted: {api_key[:10]}...")
            return jsonify({'error': 'Invalid API key', 'success': False}), 401
            
        return f(*args, **kwargs)
    return decorated_function

def validate_lead_data(data: Dict[str, Any]) -> tuple[bool, str]:
    """וידוא נתוני ליד"""
    required_fields = ['source']  # מקור הוא שדה חובה
    
    # וידוא שדות חובה
    for field in required_fields:
        if field not in data or not data[field]:
            return False, f"Missing required field: {field}"
    
    # וידוא שיש לפחות שם או טלפון או אימייל
    if not any([data.get('name'), data.get('phone'), data.get('email')]):
        return False, "At least one of: name, phone, or email is required"
    
    # וידוא פורמט טלפון (אם קיים)
    phone = data.get('phone', '').strip()
    if phone and not phone.replace('+', '').replace('-', '').replace(' ', '').isdigit():
        return False, "Invalid phone number format"
    
    # וידוא פורמט אימייל (בסיסי)
    email = data.get('email', '').strip()
    if email and '@' not in email:
        return False, "Invalid email format"
    
    return True, ""

def create_lead_from_api_data(data: Dict[str, Any]) -> Optional[Lead]:
    """יצירת ליד מנתוני API"""
    try:
        # חילוץ נתונים
        name = data.get('name', '').strip()
        phone = data.get('phone', '').strip()
        email = data.get('email', '').strip()
        source = data.get('source', '').strip()
        notes = data.get('notes') or data.get('message') or data.get('description', '')
        
        # מידע נוסף
        business_category = data.get('business_category', 'external_api')
        status = data.get('status', 'new')
        brand_name = data.get('brand') or data.get('brand_name', '')
        
        # חיפוש מותג
        brand_id = None
        if brand_name:
            brand = Brand.query.filter_by(name=brand_name).first()
            if brand:
                brand_id = brand.id
        elif data.get('brand_id'):
            try:
                brand_id = int(data.get('brand_id'))
            except (ValueError, TypeError):
                brand_id = None
        
        # טיפול במספר טלפון
        phone_obj = None
        if phone:
            # ניקוי מספר טלפון
            clean_phone = phone.replace('+', '').replace('-', '').replace(' ', '')
            
            # חיפוש או יצירת מספר טלפון
            phone_obj = PhoneNumber.query.filter_by(number=clean_phone).first()
            if not phone_obj:
                phone_obj = PhoneNumber(
                    number=clean_phone,
                    created_at=local_now()
                )
                db.session.add(phone_obj)
                db.session.flush()
        
        # יצירת הליד
        lead_name = name or (f"ליד מ-{source}" if source else "ליד חיצוני")
        new_lead = Lead()
        new_lead.name = lead_name
        new_lead.phone_number_id = phone_obj.id if phone_obj else None
        new_lead.email = email if email else None
        new_lead.source = source
        new_lead.business_category = business_category
        new_lead.status = status
        new_lead.notes = notes if notes else None
        new_lead.brand_id = brand_id
        new_lead.created_at = local_now()
        
        # הוספת שדות נוספים
        custom_fields = {}
        for key, value in data.items():
            if key not in ['name', 'phone', 'email', 'source', 'notes', 'message', 
                          'description', 'business_category', 'status', 'brand', 
                          'brand_name', 'brand_id']:
                custom_fields[key] = value
        
        if custom_fields:
            new_lead.custom_fields = custom_fields
        
        # שמירה במסד הנתונים
        db.session.add(new_lead)
        db.session.commit()
        
        logger.info(f"נוצר ליד חדש #{new_lead.id} מAPI חיצוני - מקור: {source}")
        return new_lead
        
    except Exception as e:
        logger.error(f"שגיאה ביצירת ליד מAPI: {str(e)}")
        if 'db' in locals():
            db.session.rollback()
        return None

@external_leads_api.route('/api/leads/create', methods=['POST'])
@require_api_key
def create_external_lead():
    """יצירת ליד חדש מAPI חיצוני"""
    try:
        # קבלת נתונים
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form.to_dict()
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data provided'
            }), 400
        
        logger.info(f"External API lead request: {list(data.keys())}")
        
        # וידוא נתונים
        is_valid, error_msg = validate_lead_data(data)
        if not is_valid:
            return jsonify({
                'success': False,
                'error': error_msg
            }), 400
        
        # יצירת הליד
        new_lead = create_lead_from_api_data(data)
        
        if new_lead:
            return jsonify({
                'success': True,
                'message': 'Lead created successfully',
                'lead_id': new_lead.id,
                'lead_name': new_lead.name,
                'source': new_lead.source
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to create lead'
            }), 500
            
    except Exception as e:
        logger.error(f"External API error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@external_leads_api.route('/api/leads/bulk', methods=['POST'])
@require_api_key
def create_bulk_leads():
    """יצירת מספר לידים בבת אחת"""
    try:
        if not request.is_json:
            return jsonify({
                'success': False,
                'error': 'JSON data required for bulk operations'
            }), 400
        
        data = request.get_json()
        leads_data = data.get('leads', [])
        
        if not leads_data or not isinstance(leads_data, list):
            return jsonify({
                'success': False,
                'error': 'Array of leads required'
            }), 400
        
        if len(leads_data) > 100:  # הגבלת כמות
            return jsonify({
                'success': False,
                'error': 'Maximum 100 leads per batch'
            }), 400
        
        created_leads = []
        failed_leads = []
        
        for i, lead_data in enumerate(leads_data):
            # וידוא נתונים
            is_valid, error_msg = validate_lead_data(lead_data)
            if not is_valid:
                failed_leads.append({
                    'index': i,
                    'error': error_msg,
                    'data': lead_data
                })
                continue
            
            # יצירת הליד
            new_lead = create_lead_from_api_data(lead_data)
            if new_lead:
                created_leads.append({
                    'index': i,
                    'lead_id': new_lead.id,
                    'name': new_lead.name,
                    'source': new_lead.source
                })
            else:
                failed_leads.append({
                    'index': i,
                    'error': 'Failed to create lead',
                    'data': lead_data
                })
        
        return jsonify({
            'success': True,
            'message': f'Processed {len(leads_data)} leads',
            'created_count': len(created_leads),
            'failed_count': len(failed_leads),
            'created_leads': created_leads,
            'failed_leads': failed_leads
        })
        
    except Exception as e:
        logger.error(f"Bulk API error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

@external_leads_api.route('/api/leads/status', methods=['GET'])
@require_api_key
def api_status():
    """סטטוס API"""
    try:
        # סטטיסטיקות בסיסיות
        total_leads = Lead.query.count()
        external_leads = Lead.query.filter(
            Lead.source.like('%api%') | 
            Lead.business_category.like('%external%')
        ).count()
        
        return jsonify({
            'success': True,
            'status': 'active',
            'version': '1.0',
            'endpoints': [
                '/api/leads/create',
                '/api/leads/bulk',
                '/api/leads/status'
            ],
            'statistics': {
                'total_leads': total_leads,
                'external_api_leads': external_leads
            },
            'supported_sources': [
                'facebook_leads',
                'google_ads', 
                'website_forms',
                'landing_pages',
                'crm_import',
                'social_media',
                'email_campaigns',
                'referrals'
            ]
        })
        
    except Exception as e:
        logger.error(f"API status error: {str(e)}")
        return jsonify({
            'success': False,
            'error': 'Internal server error'
        }), 500

def register_external_leads_api(app):
    """רישום נתיבי API חיצוני"""
    try:
        app.register_blueprint(external_leads_api)
        logger.info("External leads API routes registered successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to register external leads API routes: {str(e)}")
        return False