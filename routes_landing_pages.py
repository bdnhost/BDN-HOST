"""
Landing Pages Routes

This module provides routes for managing landing pages,
including creation, editing, viewing, and form submissions.
"""

from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from models import Brand
from models_landing_pages import LandingPage, LandingPageSubmission, LandingPageTemplate, LandingPageStatus
from services.landing_page_service import LandingPageService
from services.html_import_service import HTMLImportService
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

# Create blueprint
landing_pages_bp = Blueprint('landing_pages_admin', __name__)


@landing_pages_bp.route('/landing-pages')
@login_required
def landing_pages_list():
    """List all landing pages"""
    try:
        pages = LandingPage.query.all()
        return render_template('landing_pages/list.html', pages=pages)
    except Exception as e:
        logger.error(f"Error listing landing pages: {str(e)}")
        flash('שגיאה בטעינת דפי הנחיתה', 'error')
        return redirect(url_for('index'))


@landing_pages_bp.route('/landing-pages/create', methods=['GET', 'POST'])
@login_required
def create_landing_page():
    """Create a new landing page"""
    if request.method == 'GET':
        brands = Brand.query.all()
        templates = LandingPageTemplate.query.filter_by(is_active=True).all()
        # Check if this is an HTML import request
        if request.args.get('import_html') == 'true':
            return render_template('landing_pages/create_html.html', brands=brands)
        
        return render_template('landing_pages/create.html', brands=brands, templates=templates)
    
    # Handle HTML import
    if 'html_content' in request.form:
        return handle_html_import()
    
    try:
        brand_id = request.form.get('brand_id')
        title = request.form.get('title')
        subtitle = request.form.get('subtitle')
        description = request.form.get('description')
        template_id = request.form.get('template_id')
        
        if not brand_id or not title:
            flash('נדרש לבחור מותג ולהכניס כותרת', 'error')
            return redirect(url_for('landing_pages_admin.create_landing_page'))
        
        # Create landing page
        landing_page = LandingPageService.create_landing_page(
            brand_id=int(brand_id),
            title=title,
            subtitle=subtitle,
            description=description,
            template_id=int(template_id) if template_id else None
        )
        
        flash(f'דף נחיתה "{title}" נוצר בהצלחה', 'success')
        return redirect(url_for('landing_pages_admin.edit_landing_page', page_id=landing_page.id))
        
    except Exception as e:
        logger.error(f"Error creating landing page: {str(e)}")
        flash('שגיאה ביצירת דף הנחיתה', 'error')
        return redirect(url_for('landing_pages_admin.create_landing_page'))


def handle_html_import():
    """Handle HTML import for creative landing pages"""
    try:
        html_content = request.form.get('html_content')
        brand_id = request.form.get('brand_id')
        title = request.form.get('title', 'דף נחיתה מיובא')
        slug = request.form.get('slug')
        
        if not html_content or not brand_id:
            flash('נדרש תוכן HTML ובחירת מותג', 'error')
            return redirect(url_for('landing_pages_admin.create_landing_page'))
        
        # Validate HTML
        validation_result = HTMLImportService.validate_html_import(html_content)
        
        if not validation_result['valid']:
            for warning in validation_result['warnings']:
                flash(warning, 'warning')
            return redirect(url_for('landing_pages_admin.create_landing_page'))
        
        # Generate unique slug if not provided
        if not slug:
            slug = title.lower().replace(' ', '-').replace('ם', 'm').replace('ן', 'n')
            # Ensure uniqueness
            counter = 1
            original_slug = slug
            while LandingPage.query.filter_by(slug=slug).first():
                slug = f"{original_slug}-{counter}"
                counter += 1
        
        # Import HTML
        page_data = {
            'title': title,
            'slug': slug,
            'subtitle': request.form.get('subtitle'),
            'description': request.form.get('description')
        }
        
        landing_page = HTMLImportService.parse_and_import_html(
            html_content=html_content,
            brand_id=int(brand_id),
            page_data=page_data
        )
        
        if landing_page:
            # Show validation suggestions as info messages
            for suggestion in validation_result['suggestions']:
                flash(suggestion, 'info')
            
            flash(f'דף נחיתה יצירתי "{title}" יובא בהצלחה!', 'success')
            return redirect(url_for('landing_pages_admin.edit_landing_page', page_id=landing_page.id))
        else:
            flash('שגיאה ביבוא דף הנחיתה', 'error')
            return redirect(url_for('landing_pages_admin.create_landing_page'))
        
    except Exception as e:
        logger.error(f"Error in HTML import: {str(e)}")
        flash('שגיאה ביבוא HTML', 'error')
        return redirect(url_for('landing_pages_admin.create_landing_page'))


@landing_pages_bp.route('/landing-pages/<int:page_id>')
@login_required
def view_landing_page(page_id):
    """View landing page details"""
    try:
        page = LandingPage.query.get_or_404(page_id)
        submissions = LandingPageSubmission.query.filter_by(landing_page_id=page_id).order_by(LandingPageSubmission.created_at.desc()).limit(10).all()
        analytics = LandingPageService.get_landing_page_analytics(page_id)
        
        return render_template('landing_pages/view.html', 
                             page=page, 
                             submissions=submissions,
                             analytics=analytics)
    except Exception as e:
        logger.error(f"Error viewing landing page {page_id}: {str(e)}")
        flash('שגיאה בצפייה בדף הנחיתה', 'error')
        return redirect(url_for('landing_pages_admin.landing_pages_list'))


@landing_pages_bp.route('/landing-pages/<int:page_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_landing_page(page_id):
    """Edit landing page"""
    try:
        page = LandingPage.query.get_or_404(page_id)
        
        if request.method == 'GET':
            logger.info(f"Loading edit page for landing page {page_id}")
            brands = Brand.query.all()
            return render_template('landing_pages/edit.html', page=page, brands=brands)
        
        # POST request - update page
        logger.info(f"Updating landing page {page_id} with form data: {dict(request.form)}")
        
        page.title = request.form.get('title', page.title)
        page.subtitle = request.form.get('subtitle', page.subtitle)
        page.description = request.form.get('description', page.description)
        page.cta_text = request.form.get('cta_text', page.cta_text)
        page.cta_phone = request.form.get('cta_phone', page.cta_phone)
        page.cta_message = request.form.get('cta_message', page.cta_message)
        page.hero_image_url = request.form.get('hero_image_url', page.hero_image_url)
        page.video_url = request.form.get('video_url', page.video_url)
        page.meta_description = request.form.get('meta_description', page.meta_description)
        page.meta_keywords = request.form.get('meta_keywords', page.meta_keywords)
        page.updated_at = datetime.utcnow()
        
        db.session.commit()
        logger.info(f"Successfully updated landing page {page_id}")
        
        flash('דף הנחיתה עודכן בהצלחה', 'success')
        return redirect(url_for('landing_pages_admin.view_landing_page', page_id=page.id))
        
    except Exception as e:
        logger.error(f"Error editing landing page {page_id}: {str(e)}", exc_info=True)
        flash('שגיאה בעדכון דף הנחיתה', 'error')
        return redirect(url_for('landing_pages_admin.landing_pages_list'))


@landing_pages_bp.route('/landing-pages/<int:page_id>/publish', methods=['POST'])
@login_required
def publish_landing_page(page_id):
    """Publish landing page"""
    try:
        page = LandingPage.query.get_or_404(page_id)
        page.status = LandingPageStatus.PUBLISHED
        page.published_at = datetime.utcnow()
        db.session.commit()
        
        flash(f'דף הנחיתה "{page.title}" פורסם בהצלחה', 'success')
        return redirect(url_for('landing_pages_admin.view_landing_page', page_id=page.id))
        
    except Exception as e:
        logger.error(f"Error publishing landing page {page_id}: {str(e)}")
        flash('שגיאה בפרסום דף הנחיתה', 'error')
        return redirect(url_for('landing_pages_admin.view_landing_page', page_id=page_id))


@landing_pages_bp.route('/landing-pages/<int:page_id>/unpublish', methods=['POST'])
@login_required
def unpublish_landing_page(page_id):
    """Unpublish landing page"""
    try:
        page = LandingPage.query.get_or_404(page_id)
        page.status = LandingPageStatus.DRAFT
        page.published_at = None
        db.session.commit()
        
        flash(f'דף הנחיתה "{page.title}" הוסר מפרסום', 'success')
        return redirect(url_for('landing_pages_admin.view_landing_page', page_id=page.id))
        
    except Exception as e:
        logger.error(f"Error unpublishing landing page {page_id}: {str(e)}")
        flash('שגיאה בהסרת פרסום דף הנחיתה', 'error')
        return redirect(url_for('landing_pages_admin.view_landing_page', page_id=page_id))


@landing_pages_bp.route('/landing-pages/import-html', methods=['POST'])
@login_required
def import_html_landing_page():
    """Handle HTML import for creative landing pages"""
    return handle_html_import()


@landing_pages_bp.route('/landing-pages/validate-html', methods=['POST'])
@login_required
def validate_html():
    """Validate HTML content before import"""
    try:
        html_content = request.get_json().get('html_content', '')
        
        if not html_content:
            return jsonify({'valid': False, 'message': 'תוכן HTML ריק'})
        
        validation_result = HTMLImportService.validate_html_import(html_content)
        
        return jsonify(validation_result)
        
    except Exception as e:
        logger.error(f"Error validating HTML: {str(e)}")
        return jsonify({'valid': False, 'message': f'שגיאה בבדיקת HTML: {str(e)}'})


@landing_pages_bp.route('/landing-pages/template-suggestions/<int:brand_id>')
@login_required  
def get_template_suggestions(brand_id):
    """Get HTML template suggestions for a brand"""
    try:
        suggestions = HTMLImportService.generate_template_suggestions(brand_id)
        return jsonify({'success': True, 'suggestions': suggestions})
        
    except Exception as e:
        logger.error(f"Error getting template suggestions: {str(e)}")
        return jsonify({'success': False, 'message': 'שגיאה בטעינת הצעות התבניות'})


@landing_pages_bp.route('/landing-pages/<int:page_id>/auto-generate', methods=['POST'])
@login_required
def auto_generate_content(page_id):
    """Auto-generate content for landing page"""
    try:
        page = LandingPage.query.get_or_404(page_id)
        
        # Generate content based on brand
        content = LandingPageService._generate_brand_content(page.brand)
        
        # Update page with generated content
        page.title = content['title']
        page.subtitle = content['subtitle']
        page.description = content['description']
        page.features = content['features']
        page.services = content['services']
        page.cta_text = content['cta_text']
        page.cta_message = content['cta_message']
        page.hero_image_url = content['hero_image_url']
        page.video_url = content['video_url']
        page.meta_description = content['meta_description']
        page.meta_keywords = content['meta_keywords']
        page.theme_config = content['theme_config']
        page.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        flash('תוכן אוטומטי נוצר בהצלחה', 'success')
        return redirect(url_for('landing_pages_admin.edit_landing_page', page_id=page.id))
        
    except Exception as e:
        logger.error(f"Error auto-generating content for landing page {page_id}: {str(e)}")
        flash('שגיאה ביצירת תוכן אוטומטי', 'error')
        return redirect(url_for('landing_pages_admin.edit_landing_page', page_id=page_id))


@landing_pages_bp.route('/landing-pages/<int:page_id>/delete', methods=['POST'])
@login_required
def delete_landing_page(page_id):
    """Delete landing page"""
    try:
        page = LandingPage.query.get_or_404(page_id)
        title = page.title
        
        # Delete related submissions first
        LandingPageSubmission.query.filter_by(landing_page_id=page_id).delete()
        
        # Delete the page
        db.session.delete(page)
        db.session.commit()
        
        flash(f'דף הנחיתה "{title}" נמחק בהצלחה', 'success')
        return redirect(url_for('landing_pages_admin.landing_pages_list'))
        
    except Exception as e:
        logger.error(f"Error deleting landing page {page_id}: {str(e)}")
        flash('שגיאה במחיקת דף הנחיתה', 'error')
        return redirect(url_for('landing_pages_admin.landing_pages_list'))


# Public routes (no login required)

@landing_pages_bp.route('/lp/<slug>')
def public_landing_page(slug):
    """Public landing page view"""
    try:
        page = LandingPage.query.filter_by(slug=slug, status=LandingPageStatus.PUBLISHED).first()
        if not page:
            return render_template('errors/404.html'), 404
        
        # Increment view count
        page.views_count += 1
        db.session.commit()
        
        # If page has custom HTML, use it directly with real-time brand data injection
        if page.custom_html and page.custom_html.strip():
            custom_html = page.custom_html
            
            # Real-time brand data injection
            if page.brand:
                brand_phone = getattr(page.brand, 'contact_phone', None) or getattr(page.brand, 'phone', None)
                if brand_phone:
                    # Replace all phone number instances
                    custom_html = custom_html.replace('0532062346', brand_phone)
                    custom_html = custom_html.replace('0544995151', brand_phone)
                    if page.cta_phone and page.cta_phone != brand_phone:
                        custom_html = custom_html.replace(page.cta_phone, brand_phone)
                
                if page.brand.name:
                    # Replace company name instances
                    custom_html = custom_html.replace('BDNHOST', page.brand.name)
                    custom_html = custom_html.replace('החברה שלנו', page.brand.name)
            
            return custom_html
        
        # Otherwise use standard template
        rendered_html = LandingPageService.render_landing_page(slug)
        if rendered_html:
            return rendered_html
        else:
            return render_template('errors/404.html'), 404
            
    except Exception as e:
        logger.error(f"Error rendering public landing page {slug}: {str(e)}")
        return render_template('errors/500.html'), 500





@landing_pages_bp.route('/api/landing-pages/<int:page_id>/analytics')
@login_required
def get_landing_page_analytics(page_id):
    """Get landing page analytics"""
    try:
        from datetime import datetime, timedelta
        
        # Get date range from query parameters
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        else:
            start_date = (datetime.now() - timedelta(days=30)).date()
        
        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        else:
            end_date = datetime.now().date()
        
        analytics = LandingPageService.get_landing_page_analytics(page_id, start_date, end_date)
        
        return jsonify(analytics)
        
    except Exception as e:
        logger.error(f"Error getting landing page analytics: {str(e)}")
        return jsonify({'error': 'שגיאה בטעינת נתונים'}), 500


@landing_pages_bp.route('/import-html')
@login_required
def import_html_form():
    """Show HTML import form"""
    brands = Brand.query.all()
    return render_template('landing_pages/import_html.html', brands=brands)


@landing_pages_bp.route('/api/import-html', methods=['POST'])
@login_required
def import_html_content():
    """Import HTML content and create landing page"""
    try:
        brand_id = request.form.get('brand_id')
        html_content = request.form.get('html_content')
        title = request.form.get('title')
        slug = request.form.get('slug')
        
        if not brand_id or not html_content:
            return jsonify({'error': 'נדרש מותג ותוכן HTML'}), 400
        
        # Import HTML content
        landing_page = HTMLImportService.import_html_content(
            brand_id=int(brand_id),
            html_content=html_content,
            title=title,
            slug=slug
        )
        
        return jsonify({
            'success': True,
            'message': 'דף הנחיתה נוצר בהצלחה מתוכן HTML',
            'landing_page_id': landing_page.id,
            'slug': landing_page.slug,
            'preview_url': f'/lp/{landing_page.slug}'
        })
        
    except Exception as e:
        logger.error(f"Error importing HTML content: {str(e)}")
        return jsonify({'error': f'שגיאה בייבוא התוכן: {str(e)}'}), 500


@landing_pages_bp.route('/api/import-markdown', methods=['POST'])
@login_required
def import_markdown_content():
    """Import Markdown content and create landing page"""
    try:
        brand_id = request.form.get('brand_id')
        markdown_content = request.form.get('markdown_content')
        title = request.form.get('title')
        slug = request.form.get('slug')
        
        if not brand_id or not markdown_content:
            return jsonify({'error': 'נדרש מותג ותוכן Markdown'}), 400
        
        # Import Markdown content
        landing_page = HTMLImportService.import_markdown_content(
            brand_id=int(brand_id),
            markdown_content=markdown_content,
            title=title,
            slug=slug
        )
        
        return jsonify({
            'success': True,
            'message': 'דף הנחיתה נוצר בהצלחה מתוכן Markdown',
            'landing_page_id': landing_page.id,
            'slug': landing_page.slug,
            'preview_url': f'/lp/{landing_page.slug}'
        })
        
    except Exception as e:
        logger.error(f"Error importing Markdown content: {str(e)}")
        return jsonify({'error': f'שגיאה בייבוא התוכן: {str(e)}'}), 500


@landing_pages_bp.route('/api/brands/<int:brand_id>/auto-generate-landing-page', methods=['POST'])
@login_required
def auto_generate_brand_landing_page(brand_id):
    """Auto-generate landing page for brand"""
    try:
        landing_page = LandingPageService.auto_generate_landing_page(brand_id)
        
        return jsonify({
            'success': True,
            'message': 'דף נחיתה נוצר בהצלחה',
            'landing_page': landing_page.to_dict()
        })
        
    except Exception as e:
        logger.error(f"Error auto-generating landing page for brand {brand_id}: {str(e)}")
        return jsonify({'error': 'שגיאה ביצירת דף הנחיתה'}), 500


def register_landing_page_routes(app):
    """Register landing page routes with the Flask app"""
    # Register the blueprint with the main name
    app.register_blueprint(landing_pages_bp, url_prefix='/admin')
    logger.info("Landing page routes registered")