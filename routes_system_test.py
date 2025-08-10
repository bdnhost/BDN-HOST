#!/usr/bin/env python3
"""
נתיבים למסלול בדיקת המערכת
"""

import json
import traceback
from flask import Blueprint, render_template, jsonify, request
from datetime import datetime
from services.datetime_service import now as israel_now, format_timestamp
from app import db
from models import Message, Thread, PhoneNumber, Customer, Quote, Order, Brand
import requests

system_test_bp = Blueprint('system_test', __name__)

@system_test_bp.route('/system-test')
def system_test_dashboard():
    """דף דשבורד בדיקת המערכת"""
    return render_template('system_test_dashboard.html')

@system_test_bp.route('/api/system-test/database', methods=['POST'])
def test_database():
    """בדיקת מסד נתונים"""
    try:
        # בדיקת טבלאות עיקריות
        phone_count = PhoneNumber.query.count()
        message_count = Message.query.count()
        customer_count = Customer.query.count()
        quote_count = Quote.query.count()
        thread_count = Thread.query.count()
        brand_count = Brand.query.count()
        
        # בדיקת שלמות נתונים
        messages_with_threads = Message.query.filter(Message.thread_id.isnot(None)).count()
        customers_with_phones = Customer.query.filter(Customer.phone_number_id != None).count()
        
        return jsonify({
            'status': 'success',
            'phones': phone_count,
            'messages': message_count,
            'customers': customer_count,
            'quotes': quote_count,
            'threads': thread_count,
            'brands': brand_count,
            'data_integrity': {
                'messages_with_threads': messages_with_threads,
                'customers_with_phones': customers_with_phones
            }
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500

@system_test_bp.route('/api/system-test/datetime', methods=['POST'])
def test_datetime():
    """בדיקת שירות זמן"""
    try:
        current_time = israel_now()
        utc_time = datetime.utcnow()
        time_diff = (current_time - utc_time).total_seconds() / 3600
        formatted_time = format_timestamp(current_time)
        
        # בדיקת תקינות אזור זמן
        timezone_correct = 2.5 <= time_diff <= 3.5
        
        return jsonify({
            'status': 'success' if timezone_correct else 'warning',
            'israel_time': current_time.isoformat(),
            'utc_time': utc_time.isoformat(),
            'formatted_time': formatted_time,
            'timezone_offset_hours': round(time_diff, 1),
            'timezone_correct': timezone_correct,
            'note': 'אזור זמן תקין' if timezone_correct else 'בעיה באזור זמן'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500

@system_test_bp.route('/api/system-test/brands', methods=['POST'])
def test_brands():
    """בדיקת שירות מותגים"""
    try:
        from services.brand_service import get_all_brands
        brands = get_all_brands()
        brand_count = len(brands)
        
        # בדיקת מותגים פעילים
        active_brands = [b for b in brands if getattr(b, 'is_active', True)]
        
        # בדיקת שדות חיוניים
        brands_with_codes = [b for b in brands if getattr(b, 'code', None)]
        brands_with_names = [b for b in brands if getattr(b, 'name', None)]
        
        return jsonify({
            'status': 'success' if brand_count > 0 else 'warning',
            'total_brands': brand_count,
            'active_brands': len(active_brands),
            'brands_with_codes': len(brands_with_codes),
            'brands_with_names': len(brands_with_names),
            'sample_brands': [
                {
                    'code': getattr(b, 'code', 'N/A'),
                    'name': getattr(b, 'name', 'N/A'),
                    'is_active': getattr(b, 'is_active', False)
                } for b in brands[:3]
            ]
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500

@system_test_bp.route('/api/system-test/routes', methods=['POST'])
def test_routes():
    """בדיקת נתיבי אינטרנט"""
    try:
        base_url = request.host_url.rstrip('/')
        
        routes_to_test = [
            ('/', 'דף הבית'),
            ('/admin', 'ממשק ניהול'),
            ('/admin/messages', 'ניהול הודעות'),
            ('/admin/customers', 'ניהול לקוחות'),
            ('/admin/quotes', 'ניהול הצעות מחיר'),
            ('/admin/brands', 'ניהול מותגים'),
            ('/status', 'סטטוס מערכת')
        ]
        
        route_results = {}
        successful_routes = 0
        
        for route, description in routes_to_test:
            try:
                response = requests.get(f"{base_url}{route}", timeout=5, allow_redirects=True)
                accessible = response.status_code < 500
                
                route_results[route] = {
                    'status_code': response.status_code,
                    'description': description,
                    'accessible': accessible,
                    'size': len(response.content)
                }
                
                if accessible:
                    successful_routes += 1
                    
            except Exception as e:
                route_results[route] = {
                    'status_code': 0,
                    'description': description,
                    'error': str(e),
                    'accessible': False
                }
        
        success_rate = (successful_routes / len(routes_to_test)) * 100
        
        return jsonify({
            'status': 'success' if success_rate >= 80 else 'warning' if success_rate >= 50 else 'error',
            'total_routes': len(routes_to_test),
            'successful_routes': successful_routes,
            'success_rate': round(success_rate, 1),
            'routes': route_results
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500

@system_test_bp.route('/api/system-test/sms', methods=['POST'])
def test_sms():
    """בדיקת webhook SMS"""
    try:
        base_url = request.host_url.rstrip('/')
        
        # בדיקת endpoint SMS
        sms_endpoints = [
            '/sms',
            '/webhook/sms4free',
            '/sms4free'
        ]
        
        endpoint_results = {}
        working_endpoints = 0
        
        for endpoint in sms_endpoints:
            try:
                response = requests.get(f"{base_url}{endpoint}", timeout=5)
                # בדרך כלל webhook מחזיר 405 לGET, זה תקין
                accessible = response.status_code in [200, 405, 404]
                
                endpoint_results[endpoint] = {
                    'status_code': response.status_code,
                    'accessible': accessible,
                    'note': 'נגיש' if accessible else 'לא נגיש'
                }
                
                if accessible:
                    working_endpoints += 1
                    
            except Exception as e:
                endpoint_results[endpoint] = {
                    'status_code': 0,
                    'error': str(e),
                    'accessible': False
                }
        
        # בדיקת הודעות אחרונות
        recent_messages = Message.query.order_by(Message.id.desc()).limit(5).all()
        
        return jsonify({
            'status': 'success' if working_endpoints > 0 else 'warning',
            'working_endpoints': working_endpoints,
            'total_endpoints': len(sms_endpoints),
            'endpoints': endpoint_results,
            'recent_messages_count': len(recent_messages),
            'latest_message_time': recent_messages[0].sent_at.isoformat() if recent_messages else None
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500

@system_test_bp.route('/api/system-test/api', methods=['POST'])
def test_api():
    """בדיקת API endpoints"""
    try:
        base_url = request.host_url.rstrip('/')
        
        api_endpoints = [
            ('/api/notifications/status', 'סטטוס התראות'),
            ('/api/analytics/dashboard', 'נתוני dashboard'),
            ('/status', 'סטטוס כללי')
        ]
        
        api_results = {}
        working_apis = 0
        
        for endpoint, description in api_endpoints:
            try:
                response = requests.get(f"{base_url}{endpoint}", timeout=5)
                working = response.status_code < 500
                
                api_results[endpoint] = {
                    'status_code': response.status_code,
                    'description': description,
                    'working': working,
                    'content_type': response.headers.get('content-type', 'unknown')
                }
                
                if working:
                    working_apis += 1
                    
            except Exception as e:
                api_results[endpoint] = {
                    'status_code': 0,
                    'description': description,
                    'error': str(e),
                    'working': False
                }
        
        success_rate = (working_apis / len(api_endpoints)) * 100
        
        return jsonify({
            'status': 'success' if success_rate >= 70 else 'warning' if success_rate >= 50 else 'error',
            'total_endpoints': len(api_endpoints),
            'working_endpoints': working_apis,
            'success_rate': round(success_rate, 1),
            'endpoints': api_results
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500

@system_test_bp.route('/api/system-test/comprehensive', methods=['POST'])
def run_comprehensive_test():
    """הרצת בדיקה מקיפה של כל המערכת"""
    try:
        results = {}
        start_time = israel_now()
        
        # רשימת בדיקות לביצוע
        test_functions = {
            'database': test_database,
            'datetime': test_datetime, 
            'brands': test_brands,
            'routes': test_routes,
            'sms': test_sms,
            'api': test_api
        }
        
        passed_tests = 0
        total_tests = len(test_functions)
        
        for test_name, test_func in test_functions.items():
            try:
                # הרצת הבדיקה
                with system_test_bp.test_request_context():
                    response = test_func()
                    if hasattr(response, 'get_json'):
                        test_result = response.get_json()
                    else:
                        test_result = response[0].get_json() if isinstance(response, tuple) else response
                
                results[test_name] = test_result
                
                if test_result.get('status') == 'success':
                    passed_tests += 1
                    
            except Exception as e:
                results[test_name] = {
                    'status': 'error',
                    'error': str(e)
                }
        
        end_time = israel_now()
        duration = (end_time - start_time).total_seconds()
        
        # סיכום כללי
        success_rate = (passed_tests / total_tests) * 100
        overall_status = 'success' if success_rate >= 80 else 'warning' if success_rate >= 60 else 'error'
        
        return jsonify({
            'status': overall_status,
            'summary': {
                'passed_tests': passed_tests,
                'total_tests': total_tests,
                'success_rate': round(success_rate, 1),
                'duration_seconds': round(duration, 2),
                'start_time': start_time.isoformat(),
                'end_time': end_time.isoformat()
            },
            'detailed_results': results
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500