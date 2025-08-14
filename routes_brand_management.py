#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ניהול מותגים ממשק Admin
קשרי מותגים, הקצאות אוטומטיות וידניות, דוחות ואנליטיקה
"""

from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func
from datetime import datetime

from models import db, Brand, Lead, Customer, Campaign
from services.brand_assignment_service import brand_assignment_service

# יצירת Blueprint
brand_management_bp = Blueprint('brand_management', __name__)


@brand_management_bp.route('/admin/brand-management')
@login_required
def brand_management_dashboard():
    """דף ראשי לניהול מותגים"""
    try:
        # קבלת סטטיסטיקות מותגים
        stats = brand_assignment_service.get_brand_statistics()
        
        # קבלת רשימת המותגים
        brands = Brand.query.all()
        
        # ספירת רשומות ללא מותג
        unassigned_leads = Lead.query.filter(Lead.brand_id.is_(None)).count()
        unassigned_customers = Customer.query.filter(Customer.brand_id.is_(None)).count()
        unassigned_campaigns = Campaign.query.filter(Campaign.brand_id.is_(None)).count()
        
        return render_template('admin/brand_management.html',
                             stats=stats,
                             brands=brands,
                             unassigned={
                                 'leads': unassigned_leads,
                                 'customers': unassigned_customers,
                                 'campaigns': unassigned_campaigns
                             })
        
    except Exception as e:
        flash(f'שגיאה בטעינת נתוני מותגים: {str(e)}', 'error')
        return render_template('admin/brand_management.html', stats={}, brands=[], unassigned={})


@brand_management_bp.route('/admin/brand-assignments/<entity_type>')
@login_required
def brand_assignments_list(entity_type):
    """רשימת רשומות לפי סוג ומותג"""
    try:
        if entity_type not in ['leads', 'customers', 'campaigns']:
            flash('סוג ישות לא תקין', 'error')
            return redirect(url_for('brand_management.brand_management_dashboard'))
        
        brand_id = request.args.get('brand_id', type=int)
        show_unassigned = request.args.get('unassigned', 'false') == 'true'
        
        if entity_type == 'leads':
            query = Lead.query
            if show_unassigned:
                entities = query.filter(Lead.brand_id.is_(None)).all()
            elif brand_id:
                entities = query.filter(Lead.brand_id == brand_id).all()
            else:
                entities = query.all()
        
        elif entity_type == 'customers':
            query = Customer.query
            if show_unassigned:
                entities = query.filter(Customer.brand_id.is_(None)).all()
            elif brand_id:
                entities = query.filter(Customer.brand_id == brand_id).all()
            else:
                entities = query.all()
        
        elif entity_type == 'campaigns':
            query = Campaign.query
            if show_unassigned:
                entities = query.filter(Campaign.brand_id.is_(None)).all()
            elif brand_id:
                entities = query.filter(Campaign.brand_id == brand_id).all()
            else:
                entities = query.all()
        
        brands = Brand.query.all()
        selected_brand = Brand.query.get(brand_id) if brand_id else None
        
        return render_template('admin/brand_assignments_list.html',
                             entity_type=entity_type,
                             entities=entities,
                             brands=brands,
                             selected_brand=selected_brand,
                             show_unassigned=show_unassigned)
        
    except Exception as e:
        flash(f'שגיאה בטעינת נתונים: {str(e)}', 'error')
        return redirect(url_for('brand_management.brand_management_dashboard'))


@brand_management_bp.route('/admin/assign-brand', methods=['POST'])
@login_required
def assign_brand():
    """הקצאת מותג לרשומות נבחרות"""
    try:
        entity_type = request.form.get('entity_type')
        entity_ids = request.form.getlist('entity_ids')
        brand_id = request.form.get('brand_id', type=int)
        
        if not entity_type or not entity_ids or not brand_id:
            flash('נתונים חסרים לביצוע ההקצאה', 'error')
            return redirect(request.referrer or url_for('brand_management.brand_management_dashboard'))
        
        # המרת IDs למספרים
        entity_ids = [int(eid) for eid in entity_ids if eid.isdigit()]
        
        if not entity_ids:
            flash('לא נבחרו רשומות תקינות', 'error')
            return redirect(request.referrer or url_for('brand_management.brand_management_dashboard'))
        
        # ביצוע ההקצאה
        result = brand_assignment_service.batch_assign_brands(entity_type, entity_ids, brand_id)
        
        if result['success']:
            flash(f'הוקצה מותג "{result["brand_name"]}" ל-{result["updated_count"]} רשומות', 'success')
            if result['failed_ids']:
                flash(f'נכשלו {len(result["failed_ids"])} רשומות: {result["failed_ids"]}', 'warning')
        else:
            flash(f'שגיאה בהקצאת מותג: {result["error"]}', 'error')
        
        return redirect(request.referrer or url_for('brand_management.brand_management_dashboard'))
        
    except Exception as e:
        flash(f'שגיאה בהקצאת מותג: {str(e)}', 'error')
        return redirect(request.referrer or url_for('brand_management.brand_management_dashboard'))


@brand_management_bp.route('/admin/auto-assign-brands', methods=['POST'])
@login_required
def auto_assign_brands():
    """הקצאה אוטומטית של מותגים לכל הרשומות ללא מותג"""
    try:
        entity_type = request.form.get('entity_type', 'all')
        override_existing = request.form.get('override_existing') == 'on'
        
        success_counts = {'leads': 0, 'customers': 0, 'campaigns': 0}
        
        if entity_type in ['all', 'leads']:
            # הקצאה אוטומטית ללידים
            leads = Lead.query.filter(Lead.brand_id.is_(None) if not override_existing else True).all()
            for lead in leads:
                if brand_assignment_service.auto_assign_lead_brand(lead, override_existing):
                    success_counts['leads'] += 1
        
        if entity_type in ['all', 'customers']:
            # הקצאה אוטומטית ללקוחות
            customers = Customer.query.filter(Customer.brand_id.is_(None) if not override_existing else True).all()
            for customer in customers:
                if brand_assignment_service.auto_assign_customer_brand(customer, override_existing):
                    success_counts['customers'] += 1
        
        if entity_type in ['all', 'campaigns']:
            # הקצאה אוטומטית לקמפיינים
            campaigns = Campaign.query.filter(Campaign.brand_id.is_(None) if not override_existing else True).all()
            for campaign in campaigns:
                if brand_assignment_service.auto_assign_campaign_brand(campaign, override_existing):
                    success_counts['campaigns'] += 1
        
        total_assigned = sum(success_counts.values())
        
        if total_assigned > 0:
            message_parts = []
            for entity_type_name, count in success_counts.items():
                if count > 0:
                    type_names = {'leads': 'לידים', 'customers': 'לקוחות', 'campaigns': 'קמפיינים'}
                    message_parts.append(f'{count} {type_names[entity_type_name]}')
            
            flash(f'הקצאה אוטומטית הושלמה: {", ".join(message_parts)}', 'success')
        else:
            flash('לא נמצאו רשומות שצריכות הקצאת מותג', 'info')
        
        return redirect(url_for('brand_management.brand_management_dashboard'))
        
    except Exception as e:
        flash(f'שגיאה בהקצאה אוטומטית: {str(e)}', 'error')
        return redirect(url_for('brand_management.brand_management_dashboard'))


@brand_management_bp.route('/api/brand-stats')
@login_required
def api_brand_stats():
    """API לקבלת סטטיסטיקות מותגים"""
    try:
        stats = brand_assignment_service.get_brand_statistics()
        return jsonify({'success': True, 'stats': stats})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@brand_management_bp.route('/api/refresh-brand-cache', methods=['POST'])
@login_required
def api_refresh_brand_cache():
    """API לרענון cache המותגים"""
    try:
        brand_assignment_service.refresh_cache()
        return jsonify({'success': True, 'message': 'Cache מותגים רוענן בהצלחה'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# רישום הנתיבים
def register_brand_management_routes(app):
    """רישום נתיבי ניהול מותגים"""
    try:
        app.register_blueprint(brand_management_bp)
        return True
    except Exception as e:
        print(f"שגיאה ברישום נתיבי ניהול מותגים: {str(e)}")
        return False