#!/usr/bin/env python3
"""
מסלול בדיקה מקיף לכל המודולים במערכת SMS AI Dashboard
"""

import requests
import json
from datetime import datetime
from services.datetime_service import now as israel_now
from app import app, db
from models import Message, Thread, PhoneNumber, Customer, Quote, Order, Brand

class SystemHealthChecker:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
        self.results = {}
        self.failed_tests = []
        
    def test_database_connectivity(self):
        """בדיקת חיבור למסד נתונים"""
        try:
            with app.app_context():
                # בדיקת טבלאות עיקריות
                phone_count = PhoneNumber.query.count()
                message_count = Message.query.count()
                customer_count = Customer.query.count()
                quote_count = Quote.query.count()
                
                self.results['database'] = {
                    'status': 'success',
                    'phones': phone_count,
                    'messages': message_count,
                    'customers': customer_count,
                    'quotes': quote_count
                }
                return True
        except Exception as e:
            self.results['database'] = {'status': 'error', 'error': str(e)}
            self.failed_tests.append('database')
            return False
    
    def test_datetime_service(self):
        """בדיקת שירות הזמן והאזור זמן"""
        try:
            current_time = israel_now()
            utc_time = datetime.utcnow()
            time_diff = (current_time - utc_time).total_seconds() / 3600
            
            self.results['datetime'] = {
                'status': 'success',
                'israel_time': current_time.isoformat(),
                'utc_time': utc_time.isoformat(),
                'timezone_offset_hours': round(time_diff, 1),
                'timezone_correct': 2.5 <= time_diff <= 3.5
            }
            return True
        except Exception as e:
            self.results['datetime'] = {'status': 'error', 'error': str(e)}
            self.failed_tests.append('datetime')
            return False
    
    def test_brand_service(self):
        """בדיקת שירות המותגים"""
        try:
            with app.app_context():
                from services.brand_service import get_all_brands
                brands = get_all_brands()
                brand_count = len(brands)
                
                # בדיקת מותגים פעילים
                active_brands = [b for b in brands if b.get('is_active', True)]
                
                self.results['brands'] = {
                    'status': 'success',
                    'total_brands': brand_count,
                    'active_brands': len(active_brands),
                    'brand_codes': [b.get('code') for b in brands[:3]]  # דוגמאות
                }
                return True
        except Exception as e:
            self.results['brands'] = {'status': 'error', 'error': str(e)}
            self.failed_tests.append('brands')
            return False
    
    def test_web_routes(self):
        """בדיקת נתיבי האינטרנט העיקריים"""
        routes_to_test = [
            ('/', 'דף הבית'),
            ('/admin', 'ממשק ניהול'),
            ('/admin/messages', 'ניהול הודעות'),
            ('/admin/customers', 'ניהול לקוחות'),
            ('/admin/quotes', 'ניהול הצעות מחיר'),
            ('/admin/brands', 'ניהול מותגים'),
            ('/sms', 'webhook SMS'),
            ('/status', 'סטטוס מערכת')
        ]
        
        route_results = {}
        
        for route, description in routes_to_test:
            try:
                response = requests.get(f"{self.base_url}{route}", timeout=5)
                route_results[route] = {
                    'status_code': response.status_code,
                    'description': description,
                    'accessible': response.status_code < 500
                }
            except Exception as e:
                route_results[route] = {
                    'status_code': 0,
                    'description': description,
                    'error': str(e),
                    'accessible': False
                }
        
        successful_routes = sum(1 for r in route_results.values() if r.get('accessible', False))
        
        self.results['web_routes'] = {
            'status': 'success' if successful_routes >= len(routes_to_test) * 0.8 else 'warning',
            'total_routes': len(routes_to_test),
            'successful_routes': successful_routes,
            'routes': route_results
        }
        
        if successful_routes < len(routes_to_test) * 0.5:
            self.failed_tests.append('web_routes')
        
        return successful_routes >= len(routes_to_test) * 0.5
    
    def test_sms_webhook(self):
        """בדיקת webhook SMS"""
        try:
            # בדיקת זמינות endpoint
            response = requests.get(f"{self.base_url}/sms", timeout=5)
            
            self.results['sms_webhook'] = {
                'status': 'success' if response.status_code in [200, 405] else 'warning',
                'endpoint_accessible': True,
                'status_code': response.status_code,
                'note': 'Webhook endpoint is accessible (405 expected for GET)'
            }
            return True
        except Exception as e:
            self.results['sms_webhook'] = {'status': 'error', 'error': str(e)}
            self.failed_tests.append('sms_webhook')
            return False
    
    def test_api_endpoints(self):
        """בדיקת API endpoints"""
        api_endpoints = [
            ('/api/notifications/status', 'סטטוס התראות'),
            ('/api/analytics/dashboard', 'נתוני dashboard'),
            ('/webhook/sms4free', 'webhook SMS4FREE')
        ]
        
        api_results = {}
        
        for endpoint, description in api_endpoints:
            try:
                response = requests.get(f"{self.base_url}{endpoint}", timeout=5)
                api_results[endpoint] = {
                    'status_code': response.status_code,
                    'description': description,
                    'working': response.status_code < 500
                }
            except Exception as e:
                api_results[endpoint] = {
                    'status_code': 0,
                    'description': description,
                    'error': str(e),
                    'working': False
                }
        
        working_apis = sum(1 for r in api_results.values() if r.get('working', False))
        
        self.results['api_endpoints'] = {
            'status': 'success' if working_apis >= len(api_endpoints) * 0.7 else 'warning',
            'total_endpoints': len(api_endpoints),
            'working_endpoints': working_apis,
            'endpoints': api_results
        }
        
        return working_apis >= len(api_endpoints) * 0.5
    
    def run_comprehensive_check(self):
        """הרצת בדיקה מקיפה של כל המערכת"""
        print("🔍 מתחיל בדיקה מקיפה של מערכת SMS AI Dashboard")
        print("=" * 60)
        
        # רשימת בדיקות
        tests = [
            ('מסד נתונים', self.test_database_connectivity),
            ('שירות זמן', self.test_datetime_service),
            ('שירות מותגים', self.test_brand_service),
            ('נתיבי אינטרנט', self.test_web_routes),
            ('webhook SMS', self.test_sms_webhook),
            ('API endpoints', self.test_api_endpoints)
        ]
        
        passed_tests = 0
        total_tests = len(tests)
        
        for test_name, test_func in tests:
            print(f"\n🧪 בודק: {test_name}")
            try:
                if test_func():
                    print(f"✅ {test_name}: הצליח")
                    passed_tests += 1
                else:
                    print(f"⚠️  {test_name}: חלקית/בעיות")
            except Exception as e:
                print(f"❌ {test_name}: כשל - {e}")
        
        # סיכום
        print("\n" + "=" * 60)
        print("📊 סיכום בדיקת המערכת:")
        print(f"✅ בדיקות שעברו: {passed_tests}/{total_tests}")
        print(f"📈 אחוז הצלחה: {(passed_tests/total_tests)*100:.1f}%")
        
        if self.failed_tests:
            print(f"❌ בדיקות שכשלו: {', '.join(self.failed_tests)}")
        else:
            print("🎯 כל הבדיקות עברו בהצלחה!")
        
        return self.results, passed_tests, total_tests

def main():
    """פונקציה ראשית להרצת הבדיקה"""
    checker = SystemHealthChecker()
    results, passed, total = checker.run_comprehensive_check()
    
    # שמירת תוצאות לקובץ
    timestamp = israel_now().strftime("%Y%m%d_%H%M%S")
    results_file = f"system_health_report_{timestamp}.json"
    
    with open(results_file, 'w', encoding='utf-8') as f:
        json.dump({
            'timestamp': israel_now().isoformat(),
            'summary': {
                'passed_tests': passed,
                'total_tests': total,
                'success_rate': (passed/total)*100,
                'failed_tests': checker.failed_tests
            },
            'detailed_results': results
        }, f, ensure_ascii=False, indent=2)
    
    print(f"\n📄 דוח מפורט נשמר ב: {results_file}")
    return results

if __name__ == "__main__":
    main()