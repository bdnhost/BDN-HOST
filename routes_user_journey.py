#!/usr/bin/env python3
"""
מסלול משתמש רחב לבדיקת תקינות המערכת
"""

from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from datetime import datetime, timedelta
from services.datetime_service import now as israel_now
from app import db
from models import Message, Customer, Quote, PhoneNumber, Thread, Brand
import json

user_journey_bp = Blueprint('user_journey', __name__)

@user_journey_bp.route('/user-journey')
def user_journey_test():
    """דף מסלול משתמש לבדיקה"""
    return render_template('user_journey_test.html')

@user_journey_bp.route('/api/user-journey/simulate-sms', methods=['POST'])
def simulate_sms_reception():
    """סימולציה של קבלת SMS"""
    try:
        # יצירת הודעה לבדיקה
        test_phone = "0501234567"
        test_message = "שלום, אני מעוניין במידע על שירותי פיתוח אתרים"
        
        # חיפוש או יצירת מספר טלפון
        phone = PhoneNumber.query.filter_by(number=test_phone).first()
        if not phone:
            phone = PhoneNumber(number=test_phone, country_code='+972')
            db.session.add(phone)
            db.session.commit()
        
        # יצירת thread
        thread = Thread.query.filter_by(phone_number_id=phone.id).first()
        if not thread:
            thread = Thread(phone_number_id=phone.id, status='active', business_category='web_development')
            db.session.add(thread)
            db.session.commit()
        
        # יצירת הודעה
        message = Message(
            thread_id=thread.id,
            sender_id=phone.id,
            content=test_message,
            direction='inbound',
            status='received',
            business_category='web_development'
        )
        db.session.add(message)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message_id': message.id,
            'thread_id': thread.id,
            'phone': test_phone,
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'error': str(e)}), 500

@user_journey_bp.route('/api/user-journey/create-customer', methods=['POST'])
def create_test_customer():
    """יצירת לקוח לבדיקה"""
    try:
        test_data = {
            'name': 'לקוח בדיקה',
            'phone': '0501234567',
            'email': 'test@example.com',
            'business_category': 'web_development',
            'notes': 'לקוח שנוצר למטרת בדיקת המערכת'
        }
        
        # בדיקה אם קיים לקוח עם הטלפון
        existing_customer = Customer.query.filter_by(phone=test_data['phone']).first()
        if existing_customer:
            return jsonify({
                'status': 'exists',
                'customer_id': existing_customer.id,
                'message': 'לקוח קיים במערכת'
            })
        
        # יצירת לקוח חדש
        customer = Customer(
            name=test_data['name'],
            phone=test_data['phone'],
            email=test_data['email'],
            business_category=test_data['business_category'],
            notes=test_data['notes'],
            status='active'
        )
        
        db.session.add(customer)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'customer_id': customer.id,
            'customer_data': {
                'name': customer.name,
                'phone': customer.phone,
                'email': customer.email,
                'business_category': customer.business_category
            },
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'error': str(e)}), 500

@user_journey_bp.route('/api/user-journey/create-quote', methods=['POST'])
def create_test_quote():
    """יצירת הצעת מחיר לבדיקה"""
    try:
        # חיפוש לקוח
        customer = Customer.query.filter_by(phone='0501234567').first()
        if not customer:
            return jsonify({'status': 'error', 'error': 'לקוח לא נמצא'}), 400
        
        # יצירת הצעת מחיר
        quote = Quote(
            customer_id=customer.id,
            title='פיתוח אתר אינטרנט מקצועי',
            description='אתר רספונסיבי עם עיצוב מותאם אישית',
            total_amount=5000.0,
            currency='ILS',
            status='draft',
            valid_until=israel_now().date() + timedelta(days=30),
            business_category='web_development'
        )
        
        db.session.add(quote)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'quote_id': quote.id,
            'quote_data': {
                'title': quote.title,
                'total_amount': float(quote.total_amount),
                'currency': quote.currency,
                'status': quote.status,
                'valid_until': quote.valid_until.isoformat()
            },
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'error': str(e)}), 500

@user_journey_bp.route('/api/user-journey/test-brand-system', methods=['POST'])
def test_brand_system():
    """בדיקת מערכת המותגים"""
    try:
        from services.brand_service import get_all_brands, get_brand_by_code
        
        # קבלת כל המותגים
        brands = get_all_brands()
        
        # בדיקת מותג ספציפי
        web_dev_brand = get_brand_by_code('BDNHOST')
        
        return jsonify({
            'status': 'success',
            'total_brands': len(brands),
            'active_brands': len([b for b in brands if b.get('is_active', True)]),
            'test_brand': {
                'found': web_dev_brand is not None,
                'name': web_dev_brand.get('name') if web_dev_brand else None,
                'domain': web_dev_brand.get('domain') if web_dev_brand else None
            },
            'brands_sample': [
                {
                    'code': b.get('code'),
                    'name': b.get('name'),
                    'is_active': b.get('is_active', False)
                } for b in brands[:3]
            ],
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'error': str(e)}), 500

@user_journey_bp.route('/api/user-journey/test-timezone', methods=['POST'])
def test_timezone_consistency():
    """בדיקת עקביות זמנים"""
    try:
        current_time = israel_now()
        
        # יצירת רשומות עם זמנים שונים
        test_records = []
        
        # הודעה אחרונה
        latest_message = Message.query.order_by(Message.id.desc()).first()
        if latest_message:
            test_records.append({
                'type': 'message',
                'id': latest_message.id,
                'timestamp': latest_message.sent_at.isoformat(),
                'age_minutes': (current_time - latest_message.sent_at).total_seconds() / 60
            })
        
        # לקוח אחרון
        latest_customer = Customer.query.order_by(Customer.id.desc()).first()
        if latest_customer and hasattr(latest_customer, 'created_at') and latest_customer.created_at:
            test_records.append({
                'type': 'customer',
                'id': latest_customer.id,
                'timestamp': latest_customer.created_at.isoformat(),
                'age_minutes': (current_time - latest_customer.created_at).total_seconds() / 60
            })
        
        # הצעת מחיר אחרונה
        latest_quote = Quote.query.order_by(Quote.id.desc()).first()
        if latest_quote:
            test_records.append({
                'type': 'quote',
                'id': latest_quote.id,
                'timestamp': latest_quote.created_at.isoformat(),
                'age_minutes': (current_time - latest_quote.created_at).total_seconds() / 60
            })
        
        return jsonify({
            'status': 'success',
            'current_time': current_time.isoformat(),
            'timezone': 'Asia/Jerusalem',
            'test_records': test_records,
            'timezone_offset': '+03:00',  # קיץ
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'error': str(e)}), 500

@user_journey_bp.route('/api/user-journey/cleanup-test-data', methods=['POST'])
def cleanup_test_data():
    """ניקוי נתוני בדיקה"""
    try:
        cleanup_results = {}
        
        # מחיקת הודעות בדיקה
        test_messages = Message.query.filter(Message.content.contains('בדיקה')).all()
        for msg in test_messages:
            db.session.delete(msg)
        cleanup_results['messages_deleted'] = len(test_messages)
        
        # מחיקת לקוחות בדיקה
        test_customers = Customer.query.filter(Customer.name.contains('בדיקה')).all()
        for customer in test_customers:
            # מחיקת הצעות מחיר קשורות
            quotes = Quote.query.filter_by(customer_id=customer.id).all()
            for quote in quotes:
                db.session.delete(quote)
            db.session.delete(customer)
        cleanup_results['customers_deleted'] = len(test_customers)
        
        # מחיקת מספרי טלפון של בדיקה
        test_phone = PhoneNumber.query.filter_by(number='0501234567').first()
        if test_phone:
            # מחיקת threads קשורים
            threads = Thread.query.filter_by(phone_number_id=test_phone.id).all()
            for thread in threads:
                db.session.delete(thread)
            db.session.delete(test_phone)
            cleanup_results['test_phone_deleted'] = True
        
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'cleanup_results': cleanup_results,
            'timestamp': israel_now().isoformat()
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'status': 'error', 'error': str(e)}), 500

@user_journey_bp.route('/api/user-journey/full-journey', methods=['POST'])
def run_full_user_journey():
    """הרצת מסלול משתמש מלא"""
    try:
        journey_results = {}
        
        # שלב 1: סימולציה של SMS
        sms_result = simulate_sms_reception()
        if hasattr(sms_result, 'get_json'):
            journey_results['sms'] = sms_result.get_json()
        else:
            journey_results['sms'] = sms_result[0].get_json() if isinstance(sms_result, tuple) else sms_result
        
        # שלב 2: יצירת לקוח
        customer_result = create_test_customer()
        if hasattr(customer_result, 'get_json'):
            journey_results['customer'] = customer_result.get_json()
        else:
            journey_results['customer'] = customer_result[0].get_json() if isinstance(customer_result, tuple) else customer_result
        
        # שלב 3: יצירת הצעת מחיר
        quote_result = create_test_quote()
        if hasattr(quote_result, 'get_json'):
            journey_results['quote'] = quote_result.get_json()
        else:
            journey_results['quote'] = quote_result[0].get_json() if isinstance(quote_result, tuple) else quote_result
        
        # שלב 4: בדיקת מותגים
        brand_result = test_brand_system()
        if hasattr(brand_result, 'get_json'):
            journey_results['brands'] = brand_result.get_json()
        else:
            journey_results['brands'] = brand_result[0].get_json() if isinstance(brand_result, tuple) else brand_result
        
        # סיכום
        successful_steps = sum(1 for result in journey_results.values() if result.get('status') == 'success')
        total_steps = len(journey_results)
        
        return jsonify({
            'status': 'success',
            'journey_summary': {
                'successful_steps': successful_steps,
                'total_steps': total_steps,
                'success_rate': (successful_steps / total_steps) * 100,
                'completion_time': israel_now().isoformat()
            },
            'detailed_results': journey_results
        })
        
    except Exception as e:
        return jsonify({'status': 'error', 'error': str(e)}), 500