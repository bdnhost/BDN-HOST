# -*- coding: utf-8 -*-
"""
WordPress Management Routes - נתיבי ניהול אתרי WordPress
מספק ממשק לניהול אתרי WordPress המחוברים למותגים
"""

import logging
from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required

from app import db
from models import WordPressSite, WordPressPost, Brand
from services.wordpress_service import wordpress_service

logger = logging.getLogger(__name__)

# יצירת Blueprint
wordpress_bp = Blueprint('wordpress', __name__, url_prefix='/wordpress')


@wordpress_bp.route('/')
@login_required
def wordpress_dashboard():
    """דף ראשי לניהול WordPress"""
    try:
        # קבלת כל המותגים עם אתרי WordPress
        brands = Brand.query.all()
        wordpress_sites = WordPressSite.query.all()
        total_posts = WordPressPost.query.count()
        
        # סטטיסטיקות כלליות
        stats = {
            'total_brands': len(brands),
            'total_sites': len(wordpress_sites),
            'active_sites': sum(1 for site in wordpress_sites if site.is_active),
            'total_posts': total_posts
        }
        
        return render_template('wordpress/dashboard.html', 
                             brands=brands,
                             wordpress_sites=wordpress_sites,
                             stats=stats)
                             
    except Exception as e:
        logger.error(f'שגיאה בטעינת דשבורד WordPress: {str(e)}')
        flash(f'שגיאה בטעינת דשבורד: {str(e)}', 'error')
        return redirect(url_for('dashboard'))


@wordpress_bp.route('/brands/<int:brand_id>')
@login_required
def brand_wordpress_management(brand_id):
    """ניהול אתרי WordPress למותג"""
    try:
        brand = Brand.query.get_or_404(brand_id)
        wordpress_sites = WordPressSite.query.filter_by(brand_id=brand_id).all()
        
        # סטטיסטיקות בסיסיות
        total_posts = 0
        for site in wordpress_sites:
            total_posts += len(site.posts)
        
        stats = {
            'total_sites': len(wordpress_sites),
            'active_sites': sum(1 for site in wordpress_sites if site.is_active),
            'total_posts': total_posts
        }
        
        return render_template('wordpress/brand_management.html', 
                             brand=brand,
                             wordpress_sites=wordpress_sites,
                             stats=stats)
                             
    except Exception as e:
        logger.error(f'שגיאה בטעינת אתרי WordPress למותג {brand_id}: {str(e)}')
        flash(f'שגיאה בטעינת אתרי WordPress: {str(e)}', 'error')
        return redirect(url_for('view_brand', brand_id=brand_id))


@wordpress_bp.route('/sites/<int:site_id>')
@login_required
def site_details(site_id):
    """פרטי אתר WordPress"""
    try:
        site = WordPressSite.query.get_or_404(site_id)
        posts = WordPressPost.query.filter_by(site_id=site_id)\
                                  .order_by(WordPressPost.created_at.desc())\
                                  .limit(20).all()
        
        return render_template('wordpress/site_details.html', 
                             site=site,
                             posts=posts)
                             
    except Exception as e:
        logger.error(f'שגיאה בטעינת פרטי אתר {site_id}: {str(e)}')
        flash(f'שגיאה בטעינת פרטי האתר: {str(e)}', 'error')
        return redirect(url_for('wordpress.brand_wordpress_management', brand_id=1))


# ===== API ROUTES =====

@wordpress_bp.route('/api/test-connection', methods=['POST'])
@login_required
def test_connection():
    """בדיקת חיבור לאתר WordPress"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'נתונים חסרים'}), 400
        
        result = wordpress_service.test_connection(
            data.get('url', ''),
            data.get('username', ''),
            data.get('app_password', '')
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f'שגיאה בבדיקת חיבור WordPress: {str(e)}')
        return jsonify({'success': False, 'error': f'שגיאה: {str(e)}'}), 500


@wordpress_bp.route('/api/sites', methods=['POST'])
@login_required
def create_site():
    """יצירת אתר WordPress חדש"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'נתונים חסרים'}), 400
        
        # בדיקת שדות חובה
        required_fields = ['brand_id', 'name', 'url', 'username', 'app_password']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'success': False, 'error': f'שדה {field} חסר'}), 400
        
        result = wordpress_service.create_site(
            data.get('brand_id'),
            data.get('name'),
            data.get('url'),
            data.get('username'),
            data.get('app_password')
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f'שגיאה ביצירת אתר WordPress: {str(e)}')
        return jsonify({'success': False, 'error': f'שגיאה: {str(e)}'}), 500


@wordpress_bp.route('/api/posts', methods=['POST'])
@login_required
def create_post():
    """יצירת פוסט WordPress"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'success': False, 'error': 'נתונים חסרים'}), 400
        
        # בדיקת שדות חובה
        if not data.get('site_id') or not data.get('title'):
            return jsonify({'success': False, 'error': 'מזהה אתר וכותרת הם שדות חובה'}), 400
        
        result = wordpress_service.create_post(
            data.get('site_id'),
            data.get('title'),
            data.get('content', ''),
            data.get('status', 'draft')
        )
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f'שגיאה ביצירת פוסט WordPress: {str(e)}')
        return jsonify({'success': False, 'error': f'שגיאה: {str(e)}'}), 500


@wordpress_bp.route('/api/sites/<int:site_id>/posts')
@login_required
def get_site_posts(site_id):
    """קבלת פוסטים של אתר"""
    try:
        result = wordpress_service.get_site_posts(site_id, limit=20)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f'שגיאה בקבלת פוסטים לאתר {site_id}: {str(e)}')
        return jsonify({'success': False, 'error': f'שגיאה: {str(e)}'}), 500


@wordpress_bp.route('/api/sites/<int:site_id>/toggle-status', methods=['POST'])
@login_required
def toggle_site_status(site_id):
    """שינוי סטטוס אתר WordPress"""
    try:
        data = request.get_json()
        is_active = data.get('is_active', True) if data else True
        
        result = wordpress_service.update_site_status(site_id, is_active)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f'שגיאה בשינוי סטטוס אתר {site_id}: {str(e)}')
        return jsonify({'success': False, 'error': f'שגיאה: {str(e)}'}), 500


@wordpress_bp.route('/api/sites/<int:site_id>')
@login_required
def get_site_info(site_id):
    """קבלת פרטי אתר"""
    try:
        site = WordPressSite.query.get_or_404(site_id)
        return jsonify({
            'success': True,
            'site': site.to_dict()
        })
        
    except Exception as e:
        logger.error(f'שגיאה בקבלת פרטי אתר {site_id}: {str(e)}')
        return jsonify({'success': False, 'error': f'שגיאה: {str(e)}'}), 500


def register_wordpress_routes(app):
    """רישום נתיבי WordPress במערכת"""
    try:
        app.register_blueprint(wordpress_bp)
        logger.info("WordPress routes registered successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to register WordPress routes: {str(e)}")
        return False