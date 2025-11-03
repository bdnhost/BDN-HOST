"""
Landing Pages Routes

This module provides routes for managing landing pages,
including creation, editing, viewing, and form submissions.
"""

from flask import Blueprint, render_template, request, jsonify, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime
import logging
from app import db
from models_landing_pages import (
    LandingPage,
    LandingPageStatus,
    LandingPageSubmission,
    LandingPageTemplate,
)
from models import Brand, Lead, PhoneNumber

logger = logging.getLogger(__name__)

# Create blueprint
landing_pages_bp = Blueprint("landing_pages_admin", __name__)


@landing_pages_bp.route("/landing-pages")
@login_required
def landing_pages_list():
    """List all landing pages"""
    try:
        from models_landing_pages import LandingPage

        pages = LandingPage.query.all()
        return render_template("landing_pages/list.html", pages=pages)
    except Exception as e:
        logger.error(f"Error listing landing pages: {str(e)}")
        flash("שגיאה בטעינת דפי הנחיתה", "error")
        return redirect(url_for("index"))


@landing_pages_bp.route("/landing-pages/create", methods=["GET", "POST"])
@login_required
def create_landing_page():
    """Create a new landing page"""
    if request.method == "GET":
        from models import Brand
        from models_landing_pages import LandingPageTemplate

        brands = Brand.query.all()
        templates = LandingPageTemplate.query.filter_by(is_active=True).all()

        # Check if this is an HTML import request
        import_html_param = request.args.get("import_html")
        logger.info(
            f"CREATE LANDING PAGE - import_html parameter: '{import_html_param}'"
        )
        logger.info(
            f"CREATE LANDING PAGE - equals 'true': {import_html_param == 'true'}"
        )

        if request.args.get("import_html") == "true":
            logger.info("CREATE LANDING PAGE - Rendering HTML import template")
            return render_template("landing_pages/create_html.html", brands=brands)

        logger.info("CREATE LANDING PAGE - Rendering regular create template")
        return render_template(
            "landing_pages/create.html", brands=brands, templates=templates
        )

    # Handle HTML import
    if "html_content" in request.form:
        return handle_html_import()

    try:
        brand_id = request.form.get("brand_id")
        title = request.form.get("title")
        subtitle = request.form.get("subtitle")
        description = request.form.get("description")
        template_id = request.form.get("template_id")

        if not brand_id or not title:
            flash("נדרש לבחור מותג ולהכניס כותרת", "error")
            return redirect(url_for("landing_pages_admin.create_landing_page"))

        # Create landing page
        from services.landing_page_service import LandingPageService

        landing_page = LandingPageService.create_landing_page(
            brand_id=int(brand_id),
            title=title,
            subtitle=subtitle,
            description=description,
            template_id=int(template_id) if template_id else None,
        )

        flash(f'דף נחיתה "{title}" נוצר בהצלחה', "success")
        return redirect(
            url_for("landing_pages_admin.edit_landing_page", page_id=landing_page.id)
        )

    except Exception as e:
        logger.error(f"Error creating landing page: {str(e)}")
        flash("שגיאה ביצירת דף הנחיתה", "error")
        return redirect(url_for("landing_pages_admin.create_landing_page"))


def handle_html_import():
    """Handle HTML import for creative landing pages - Simple working version"""
    try:
        from app import db
        from models_landing_pages import LandingPage, LandingPageStatus

        html_content = request.form.get("html_content")
        brand_id = request.form.get("brand_id")
        title = request.form.get("title", "דף נחיתה מיובא")
        slug = request.form.get("slug")

        logger.info(f"HTML Import - Starting import for brand {brand_id}")

        if not html_content or not brand_id:
            flash("נדרש תוכן HTML ובחירת מותג", "error")
            return redirect(url_for("landing_pages_admin.create_landing_page"))

        # Generate unique slug if not provided
        if not slug:
            import time

            slug = f"imported-page-{int(time.time())}"

        # Ensure uniqueness
        counter = 1
        original_slug = slug
        while LandingPage.query.filter_by(slug=slug).first():
            slug = f"{original_slug}-{counter}"
            counter += 1

        logger.info(f"HTML Import - Creating landing page with slug: {slug}")

        # Create landing page directly without complex services
        landing_page = LandingPage()
        landing_page.brand_id = int(brand_id)
        landing_page.slug = slug
        landing_page.title = title
        landing_page.subtitle = request.form.get("subtitle", "")
        landing_page.description = request.form.get("description", "")
        landing_page.custom_html = html_content
        landing_page.status = LandingPageStatus.DRAFT

        db.session.add(landing_page)
        db.session.commit()

        logger.info(
            f"HTML Import - Successfully created landing page ID: {landing_page.id}"
        )

        flash(f'דף נחיתה "{title}" יובא בהצלחה!', "success")
        return redirect(
            url_for("landing_pages_admin.view_landing_page", page_id=landing_page.id)
        )

    except Exception as e:
        logger.error(f"Error in HTML import: {str(e)}")
        import traceback

        logger.error(f"Full traceback: {traceback.format_exc()}")
        flash("שגיאה ביבוא דף הנחיתה", "error")
        return redirect(url_for("landing_pages_admin.create_landing_page"))


@landing_pages_bp.route("/landing-pages/<int:page_id>")
@login_required
def view_landing_page(page_id):
    """View landing page details"""
    try:
        from models_landing_pages import LandingPage, LandingPageSubmission
        from services.landing_page_service import LandingPageService

        page = LandingPage.query.get_or_404(page_id)
        submissions = (
            LandingPageSubmission.query.filter_by(landing_page_id=page_id)
            .order_by(LandingPageSubmission.created_at.desc())
            .limit(10)
            .all()
        )
        analytics = LandingPageService.get_landing_page_analytics(page_id)

        return render_template(
            "landing_pages/view.html",
            page=page,
            submissions=submissions,
            analytics=analytics,
        )
    except Exception as e:
        logger.error(f"Error viewing landing page {page_id}: {str(e)}")
        flash("שגיאה בצפייה בדף הנחיתה", "error")
        return redirect(url_for("landing_pages_admin.landing_pages_list"))


@landing_pages_bp.route("/landing-pages/<int:page_id>/edit", methods=["GET", "POST"])
@login_required
def edit_landing_page(page_id):
    """Edit landing page"""
    try:
        from models_landing_pages import LandingPage
        from models import Brand
        from app import db

        page = LandingPage.query.get_or_404(page_id)

        if request.method == "GET":
            logger.info(f"Loading edit page for landing page {page_id}")
            brands = Brand.query.all()
            return render_template("landing_pages/edit.html", page=page, brands=brands)

        # POST request - update page
        logger.info(
            f"Updating landing page {page_id} with form data: {dict(request.form)}"
        )

        page.title = request.form.get("title", page.title)
        page.subtitle = request.form.get("subtitle", page.subtitle)
        page.description = request.form.get("description", page.description)
        page.cta_text = request.form.get("cta_text", page.cta_text)
        page.cta_phone = request.form.get("cta_phone", page.cta_phone)
        page.cta_message = request.form.get("cta_message", page.cta_message)
        page.hero_image_url = request.form.get("hero_image_url", page.hero_image_url)
        page.video_url = request.form.get("video_url", page.video_url)
        page.meta_description = request.form.get(
            "meta_description", page.meta_description
        )
        page.meta_keywords = request.form.get("meta_keywords", page.meta_keywords)
        page.updated_at = datetime.utcnow()

        db.session.commit()
        logger.info(f"Successfully updated landing page {page_id}")

        flash("דף הנחיתה עודכן בהצלחה", "success")
        return redirect(
            url_for("landing_pages_admin.view_landing_page", page_id=page.id)
        )

    except Exception as e:
        logger.error(f"Error editing landing page {page_id}: {str(e)}", exc_info=True)
        flash("שגיאה בעדכון דף הנחיתה", "error")
        return redirect(url_for("landing_pages_admin.landing_pages_list"))


@landing_pages_bp.route("/landing-pages/<int:page_id>/publish", methods=["POST"])
@login_required
def publish_landing_page(page_id):
    """Publish landing page"""
    try:
        from models_landing_pages import LandingPage, LandingPageStatus
        from app import db

        page = LandingPage.query.get_or_404(page_id)
        page.status = LandingPageStatus.PUBLISHED
        page.published_at = datetime.utcnow()
        db.session.commit()

        flash(f'דף הנחיתה "{page.title}" פורסם בהצלחה', "success")
        return redirect(
            url_for("landing_pages_admin.view_landing_page", page_id=page.id)
        )

    except Exception as e:
        logger.error(f"Error publishing landing page {page_id}: {str(e)}")
        flash("שגיאה בפרסום דף הנחיתה", "error")
        return redirect(
            url_for("landing_pages_admin.view_landing_page", page_id=page_id)
        )


@landing_pages_bp.route("/landing-pages/<int:page_id>/unpublish", methods=["POST"])
@login_required
def unpublish_landing_page(page_id):
    """Unpublish landing page"""
    try:
        page = LandingPage.query.get_or_404(page_id)
        page.status = LandingPageStatus.DRAFT
        page.published_at = None
        db.session.commit()

        flash(f'דף הנחיתה "{page.title}" הוסר מפרסום', "success")
        return redirect(
            url_for("landing_pages_admin.view_landing_page", page_id=page.id)
        )

    except Exception as e:
        logger.error(f"Error unpublishing landing page {page_id}: {str(e)}")
        flash("שגיאה בהסרת פרסום דף הנחיתה", "error")
        return redirect(
            url_for("landing_pages_admin.view_landing_page", page_id=page_id)
        )


@landing_pages_bp.route("/landing-pages/import-html", methods=["POST"])
@login_required
def import_html_landing_page():
    """Handle HTML import for creative landing pages"""
    return handle_html_import()


@landing_pages_bp.route("/landing-pages/validate-html", methods=["POST"])
@login_required
def validate_html():
    """Validate HTML content before import"""
    try:
        html_content = request.get_json().get("html_content", "")

        if not html_content:
            return jsonify({"valid": False, "message": "תוכן HTML ריק"})

        from services.html_import_service import HTMLImportService

        validation_result = HTMLImportService.validate_html_import(html_content)

        return jsonify(validation_result)

    except Exception as e:
        logger.error(f"Error validating HTML: {str(e)}")
        return jsonify({"valid": False, "message": f"שגיאה בבדיקת HTML: {str(e)}"})


@landing_pages_bp.route("/landing-pages/template-suggestions/<int:brand_id>")
@login_required
def get_template_suggestions(brand_id):
    """Get HTML template suggestions for a brand"""
    try:
        from services.html_import_service import HTMLImportService

        suggestions = HTMLImportService.generate_template_suggestions(brand_id)
        return jsonify({"success": True, "suggestions": suggestions})

    except Exception as e:
        logger.error(f"Error getting template suggestions: {str(e)}")
        return jsonify({"success": False, "message": "שגיאה בטעינת הצעות התבניות"})


@landing_pages_bp.route("/landing-pages/<int:page_id>/auto-generate", methods=["POST"])
@login_required
def auto_generate_content(page_id):
    """Auto-generate content for landing page"""
    try:
        page = LandingPage.query.get_or_404(page_id)

        # Generate content based on brand
        from services.landing_page_service import LandingPageService

        content = LandingPageService._generate_brand_content(page.brand)

        # Update page with generated content
        page.title = content["title"]
        page.subtitle = content["subtitle"]
        page.description = content["description"]
        page.features = content["features"]
        page.services = content["services"]
        page.cta_text = content["cta_text"]
        page.cta_message = content["cta_message"]
        page.hero_image_url = content["hero_image_url"]
        page.video_url = content["video_url"]
        page.meta_description = content["meta_description"]
        page.meta_keywords = content["meta_keywords"]
        page.theme_config = content["theme_config"]
        page.updated_at = datetime.utcnow()

        db.session.commit()

        flash("תוכן אוטומטי נוצר בהצלחה", "success")
        return redirect(
            url_for("landing_pages_admin.edit_landing_page", page_id=page.id)
        )

    except Exception as e:
        logger.error(
            f"Error auto-generating content for landing page {page_id}: {str(e)}"
        )
        flash("שגיאה ביצירת תוכן אוטומטי", "error")
        return redirect(
            url_for("landing_pages_admin.edit_landing_page", page_id=page_id)
        )


@landing_pages_bp.route("/landing-pages/<int:page_id>/delete", methods=["POST"])
@login_required
def delete_landing_page(page_id):
    """Delete landing page"""
    try:
        from models_landing_pages import LandingPage, LandingPageSubmission
        from app import db

        page = LandingPage.query.get_or_404(page_id)
        title = page.title

        # Delete related submissions first
        LandingPageSubmission.query.filter_by(landing_page_id=page_id).delete()

        # Delete the page
        db.session.delete(page)
        db.session.commit()

        flash(f'דף הנחיתה "{title}" נמחק בהצלחה', "success")
        return redirect(url_for("landing_pages_admin.landing_pages_list"))

    except Exception as e:
        logger.error(f"Error deleting landing page {page_id}: {str(e)}")
        flash("שגיאה במחיקת דף הנחיתה", "error")
        return redirect(url_for("landing_pages_admin.landing_pages_list"))


# Public routes (no login required)


@landing_pages_bp.route("/lp/<slug>")
def public_landing_page(slug):
    """Public landing page view"""
    try:
        from services.landing_page_service import LandingPageService

        page = LandingPage.query.filter_by(
            slug=slug, status=LandingPageStatus.PUBLISHED
        ).first()
        if not page:
            return render_template("errors/404.html"), 404

        # Increment view count
        page.views_count += 1
        db.session.commit()

        # If page has custom HTML, use it directly with real-time brand data injection
        if page.custom_html and page.custom_html.strip():
            custom_html = page.custom_html

            # Replace dynamic page ID placeholder with actual page ID
            custom_html = custom_html.replace("DYNAMIC_PAGE_ID", str(page.id))

            # Real-time brand data injection
            if page.brand:
                brand_phone = getattr(page.brand, "contact_phone", None) or getattr(
                    page.brand, "phone", None
                )
                if brand_phone:
                    # Replace all phone number instances
                    custom_html = custom_html.replace("0532062346", brand_phone)
                    custom_html = custom_html.replace("0544995151", brand_phone)
                    if page.cta_phone and page.cta_phone != brand_phone:
                        custom_html = custom_html.replace(page.cta_phone, brand_phone)

                if page.brand.name:
                    # Replace company name instances
                    custom_html = custom_html.replace("BDNHOST", page.brand.name)
                    custom_html = custom_html.replace("החברה שלנו", page.brand.name)

            return custom_html

        # Otherwise use standard template
        rendered_html = LandingPageService.render_landing_page(slug)
        if rendered_html:
            return rendered_html
        else:
            return render_template("errors/404.html"), 404

    except Exception as e:
        logger.error(f"Error rendering public landing page {slug}: {str(e)}")
        return render_template("errors/500.html"), 500


@landing_pages_bp.route("/api/landing-pages/<int:page_id>/analytics")
@login_required
def get_landing_page_analytics(page_id):
    """Get landing page analytics"""
    try:
        from datetime import datetime, timedelta

        # Get date range from query parameters
        start_date = request.args.get("start_date")
        end_date = request.args.get("end_date")

        if start_date:
            start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
        else:
            start_date = (datetime.now() - timedelta(days=30)).date()

        if end_date:
            end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
        else:
            end_date = datetime.now().date()

        from services.landing_page_service import LandingPageService

        analytics = LandingPageService.get_landing_page_analytics(
            page_id, start_date, end_date
        )

        return jsonify(analytics)

    except Exception as e:
        logger.error(f"Error getting landing page analytics: {str(e)}")
        return jsonify({"error": "שגיאה בטעינת נתונים"}), 500


@landing_pages_bp.route("/import-html")
@login_required
def import_html_form():
    """Show HTML import form"""
    brands = Brand.query.all()
    return render_template("landing_pages/import_html.html", brands=brands)


@landing_pages_bp.route("/api/import-html", methods=["POST"])
@login_required
def import_html_content():
    """Import HTML content and create landing page"""
    try:
        brand_id = request.form.get("brand_id")
        html_content = request.form.get("html_content")
        title = request.form.get("title")
        slug = request.form.get("slug")

        if not brand_id or not html_content:
            return jsonify({"error": "נדרש מותג ותוכן HTML"}), 400

        # Import HTML content
        from services.html_import_service import HTMLImportService

        landing_page = HTMLImportService.import_html_content(
            brand_id=int(brand_id), html_content=html_content, title=title, slug=slug
        )

        return jsonify(
            {
                "success": True,
                "message": "דף הנחיתה נוצר בהצלחה מתוכן HTML",
                "landing_page_id": landing_page.id,
                "slug": landing_page.slug,
                "preview_url": f"/lp/{landing_page.slug}",
            }
        )

    except Exception as e:
        logger.error(f"Error importing HTML content: {str(e)}")
        return jsonify({"error": f"שגיאה בייבוא התוכן: {str(e)}"}), 500


@landing_pages_bp.route("/api/import-markdown", methods=["POST"])
@login_required
def import_markdown_content():
    """Import Markdown content and create landing page"""
    try:
        brand_id = request.form.get("brand_id")
        markdown_content = request.form.get("markdown_content")
        title = request.form.get("title")
        slug = request.form.get("slug")

        if not brand_id or not markdown_content:
            return jsonify({"error": "נדרש מותג ותוכן Markdown"}), 400

        # Import Markdown content
        from services.html_import_service import HTMLImportService

        landing_page = HTMLImportService.import_markdown_content(
            brand_id=int(brand_id),
            markdown_content=markdown_content,
            title=title,
            slug=slug,
        )

        return jsonify(
            {
                "success": True,
                "message": "דף הנחיתה נוצר בהצלחה מתוכן Markdown",
                "landing_page_id": landing_page.id,
                "slug": landing_page.slug,
                "preview_url": f"/lp/{landing_page.slug}",
            }
        )

    except Exception as e:
        logger.error(f"Error importing Markdown content: {str(e)}")
        return jsonify({"error": f"שגיאה בייבוא התוכן: {str(e)}"}), 500


@landing_pages_bp.route(
    "/api/brands/<int:brand_id>/auto-generate-landing-page", methods=["POST"]
)
@login_required
def auto_generate_brand_landing_page(brand_id):
    """Auto-generate landing page for brand"""
    try:
        from services.landing_page_service import LandingPageService

        landing_page = LandingPageService.auto_generate_landing_page(brand_id)

        return jsonify(
            {
                "success": True,
                "message": "דף נחיתה נוצר בהצלחה",
                "landing_page": landing_page.to_dict(),
            }
        )

    except Exception as e:
        logger.error(
            f"Error auto-generating landing page for brand {brand_id}: {str(e)}"
        )
        return jsonify({"error": "שגיאה ביצירת דף הנחיתה"}), 500


# Public API routes (no authentication required)


@landing_pages_bp.route("/api/landing-pages/<int:page_id>/submit", methods=["POST"])
def submit_landing_page_form(page_id):
    """Handle form submissions from public landing pages"""
    try:
        # Get landing page
        page = LandingPage.query.get_or_404(page_id)

        # Extract form data
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        message = request.form.get("message", "").strip()

        # Validate required fields
        if not name or not email or not message:
            return (
                jsonify({"success": False, "error": 'נדרש למלא שם, דוא"ל והודעה'}),
                400,
            )

        # Create submission record first (this should always succeed)
        from models_landing_pages import LandingPageSubmission

        submission = LandingPageSubmission(
            landing_page_id=page_id,
            name=name,
            email=email,
            phone=phone,
            message=message,
            ip_address=request.environ.get("REMOTE_ADDR"),
            user_agent=request.headers.get("User-Agent"),
        )

        db.session.add(submission)

        # Commit submission first to ensure it's saved
        db.session.commit()

        # Try to create a lead record for CRM integration
        lead_created = False
        try:
            from models import Lead, PhoneNumber

            # Check if phone number exists
            phone_record = None
            if phone:
                phone_record = PhoneNumber.query.filter_by(number=phone).first()
                if not phone_record:
                    phone_record = PhoneNumber(number=phone)
                    db.session.add(phone_record)
                    db.session.flush()

            # Create lead only if we have a phone number
            if phone_record:
                # Get business category as string
                business_cat = "general"
                if page.brand and hasattr(page.brand, "category"):
                    business_cat = (
                        str(page.brand.category) if page.brand.category else "general"
                    )

                lead = Lead(
                    phone_number_id=phone_record.id,
                    brand_id=(
                        page.brand_id if page.brand_id else None
                    ),  # Connect to correct brand
                    name=name,
                    email=email,
                    business_category=business_cat,
                    notes=f"פנייה מדף נחיתה: {page.title}\n\n{message}",
                    source="landing_page",
                    status="new",
                    interest_level=1,
                )

                db.session.add(lead)
                db.session.flush()  # Get the lead ID

                # Link submission to lead
                submission.lead_id = lead.id
                submission.processed = True

                db.session.commit()
                lead_created = True

                logger.info(
                    f"Created lead #{lead.id} for landing page submission: {name} ({email})"
                )
            else:
                logger.warning(
                    f"No phone number provided for lead creation: {name} ({email})"
                )

        except Exception as lead_error:
            logger.warning(
                f"Could not create lead from landing page submission: {str(lead_error)}"
            )
            import traceback

            logger.error(traceback.format_exc())
            # Don't rollback here - submission is already saved
            try:
                db.session.rollback()  # Only rollback the lead attempt
            except:
                pass  # Ignore rollback errors

        logger.info(
            f"New landing page submission from {name} ({email}) on page {page.title}"
        )

        success_message = "תודה! פנייתך התקבלה בהצלחה ונחזור אליך בקרוב"
        if lead_created:
            success_message += " הפנייה שלך נרשמה במערכת הלידים שלנו."

        return jsonify({"success": True, "message": success_message})

    except Exception as e:
        logger.error(f"Error handling landing page form submission: {str(e)}")
        import traceback

        logger.error(traceback.format_exc())

        # Only rollback if we haven't committed submission yet
        try:
            db.session.rollback()
        except:
            pass

        return (
            jsonify({"success": False, "error": "שגיאה בשליחת הפנייה. אנא נסה שנית"}),
            500,
        )


def register_landing_page_routes(app):
    """Register landing page routes with the Flask app"""
    # Register the blueprint with the main name for admin routes
    app.register_blueprint(landing_pages_bp, url_prefix="/admin")

    # Register public API routes without prefix
    public_bp = Blueprint("landing_pages_public", __name__)

    @public_bp.route("/api/landing-pages/<int:page_id>/submit", methods=["POST"])
    def submit_form(page_id):
        return submit_landing_page_form(page_id)

    app.register_blueprint(public_bp)
    logger.info("Landing page routes registered")
