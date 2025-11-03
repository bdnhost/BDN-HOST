import logging
import json
from datetime import datetime, date, timedelta
from services.session_middleware import handle_db_session_errors
from flask import (
    render_template,
    request,
    jsonify,
    redirect,
    url_for,
    flash,
    abort,
    session,
    make_response,
)
from flask_login import login_user, logout_user, current_user, login_required
from flask_wtf.csrf import validate_csrf
from sqlalchemy import func, desc

from app import db
from models import (
    PhoneNumber,
    Thread,
    Message,
    Response,
    Template,
    Analytics,
    Setting,
    Lead,
    Customer,
    Campaign,
    CampaignMessage,
    CampaignRecipient,
    SentCampaignMessage,
    Quote,
    Order,
    Appointment,
    Product,
    QuoteItem,
    OrderItem,
    User,
    PriceQuote,
    Brand,
)
from forms import LoginForm, CreateAdminForm
from services.sms_service import parse_incoming_sms, send_sms as send_sms_service
from services.llm_service import analyze_message
from services.sms_auto_response import get_auto_response
from services.analytics_service import update_analytics
from services.log_service import get_file_logs, get_recent_logs
from services.integration_service import forward_event_to_webhook
from services.lead_service import process_incoming_message as process_lead

# Import moved to function level to avoid circular import
from services.ticket_service import (
    extract_ticket_ids,
    get_ticket_info,
    create_followup_response,
)
from services.datetime_service import (
    get_local_time,
    format_timestamp,
    now as israel_now,
)
from services.lead_import_service import LeadImportService
from services.timezone_service import get_current_local_time
from services.audit_service import AuditService

# New services for enhanced customer features
from services.customer_service import (
    get_customer_by_id,
    update_customer,
    update_customer_preferences,
    add_customer_tag,
    remove_customer_tag,
    delete_customer,
)
from services.quote_service import get_quotes_for_customer, create_quote, delete_quote
from services.order_service import (
    get_orders_for_customer,
    create_order_from_quote,
    delete_order,
)
from services.appointment_service import (
    get_appointments_for_customer,
    create_appointment,
    delete_appointment,
    get_appointment_by_id,
    send_appointment_notification,
    send_appointment_reminder,
    generate_google_calendar_url,
    generate_ics_content,
    update_appointment_status,
)
from services.product_service import product_service
from config import Config

logger = logging.getLogger(__name__)


def fromjson_filter(value):
    """Convert a JSON string to Python object"""
    if not value:
        return {}
    try:
        if isinstance(value, dict):
            return value
        return json.loads(value)
    except (ValueError, TypeError):
        return {}


def localtime_filter(value, format_str="%Y-%m-%d %H:%M"):
    """Convert UTC datetime to local time (Jerusalem) and format it"""
    if not value:
        return ""

    # Convert to local time and format
    local_time = get_local_time(value)
    return local_time.strftime(format_str)


def register_routes(app):
    # Register integration routes
    from integration_routes import register_integration_routes

    register_integration_routes(app)

    # Register landing page form handler routes
    from routes_landing_form_handler import register_landing_form_routes

    register_landing_form_routes(app)

    # Register advanced scraper routes
    # רישום נתיבי יוצר לידים חכם פשוט
    from routes_smart_lead_generator import register_smart_lead_routes

    register_smart_lead_routes(app)

    # Register custom filters
    app.jinja_env.filters["fromjson"] = fromjson_filter
    app.jinja_env.filters["localtime"] = localtime_filter

    # Authentication routes
    @app.route("/login", methods=["GET", "POST"])
    def login():
        """Login route for admin authentication"""
        # If user is already authenticated, redirect to dashboard
        if current_user.is_authenticated:
            return redirect(url_for("index"))

        form = LoginForm()
        if form.validate_on_submit():
            # Find the user by username
            user = User.query.filter_by(username=form.username.data).first()

            # Check if user exists and password is correct
            if user and user.check_password(form.password.data):
                # Log in the user
                login_user(user, remember=form.remember.data)

                # Update last login timestamp
                user.last_login = israel_now()
                db.session.commit()

                # Send Telegram notification about successful login
                try:
                    from services.telegram_notification_service import notify_login

                    notify_login(user.username, success=True)
                except Exception as e:
                    logger.error(f"Failed to send Telegram notification for login: {e}")

                # Redirect to the requested page or dashboard
                next_page = request.args.get("next")
                if not next_page or not next_page.startswith("/"):
                    next_page = url_for("index")
                return redirect(next_page)
            else:
                # Send Telegram notification about failed login attempt
                try:
                    from services.telegram_notification_service import notify_login

                    notify_login(form.username.data, success=False)
                except Exception as e:
                    logger.error(
                        f"Failed to send Telegram notification for failed login: {e}"
                    )

                flash("שם משתמש או סיסמה לא נכונים", "danger")

        return render_template("login.html", form=form)

    @app.route("/logout")
    @login_required
    def logout():
        """Logout route"""
        logout_user()
        flash("התנתקת בהצלחה מהמערכת", "success")
        return redirect(url_for("login"))

    @app.route("/user-settings")
    @login_required
    def user_settings():
        """דף הגדרות משתמש"""
        return render_template("user_settings.html")

    @app.route("/update-user-profile", methods=["POST"])
    @login_required
    def update_user_profile():
        """עדכון פרטי המשתמש"""
        try:
            username = request.form.get("username", "").strip()
            email = request.form.get("email", "").strip()
            full_name = request.form.get("full_name", "").strip()

            # בדיקות תקינות
            if not username or len(username) < 3:
                flash("שם המשתמש חייב להכיל לפחות 3 תווים", "danger")
                return redirect(url_for("user_settings"))

            if not email or "@" not in email:
                flash("כתובת האימייל לא תקינה", "danger")
                return redirect(url_for("user_settings"))

            # בדוק אם שם המשתמש כבר קיים (למעט המשתמש הנוכחי)
            existing_user = User.query.filter(
                User.username == username, User.id != current_user.id
            ).first()
            if existing_user:
                flash("שם המשתמש כבר קיים במערכת", "danger")
                return redirect(url_for("user_settings"))

            # בדוק אם האימייל כבר קיים (למעט המשתמש הנוכחי)
            existing_email = User.query.filter(
                User.email == email, User.id != current_user.id
            ).first()
            if existing_email:
                flash("כתובת האימייל כבר קיימת במערכת", "danger")
                return redirect(url_for("user_settings"))

            # עדכון הפרטים
            current_user.username = username
            current_user.email = email
            current_user.full_name = full_name if full_name else None

            db.session.commit()
            flash("פרטי המשתמש עודכנו בהצלחה", "success")

        except Exception as e:
            logger.error(f"שגיאה בעדכון פרטי משתמש: {str(e)}")
            flash(f"שגיאה בעדכון הפרטים: {str(e)}", "danger")

        return redirect(url_for("user_settings"))

    @app.route("/change-password", methods=["POST"])
    @login_required
    def change_password():
        """שינוי סיסמת משתמש"""
        try:
            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            confirm_password = request.form.get("confirm_password", "")

            # בדיקות תקינות
            if not current_password:
                flash("יש להזין את הסיסמה הנוכחית", "danger")
                return redirect(url_for("user_settings"))

            if not current_user.check_password(current_password):
                flash("הסיסמה הנוכחית שגויה", "danger")
                return redirect(url_for("user_settings"))

            if len(new_password) < 8:
                flash("הסיסמה החדשה חייבת להכיל לפחות 8 תווים", "danger")
                return redirect(url_for("user_settings"))

            if new_password != confirm_password:
                flash("הסיסמאות החדשות לא תואמות", "danger")
                return redirect(url_for("user_settings"))

            # עדכון הסיסמה
            current_user.set_password(new_password)
            db.session.commit()

            flash("הסיסמה שונתה בהצלחה", "success")

            # שלח התראה טלגרם על שינוי סיסמה
            try:
                from services.telegram_notification_service import notify_login

                notify_login(current_user.username, success=True)
            except Exception as e:
                logger.error(
                    f"Failed to send Telegram notification for password change: {e}"
                )

        except Exception as e:
            logger.error(f"שגיאה בשינוי סיסמה: {str(e)}")
            flash(f"שגיאה בשינוי הסיסמה: {str(e)}", "danger")

        return redirect(url_for("user_settings"))

    @app.route("/api/send-sms-simple", methods=["POST"])
    @login_required
    def send_sms_simple():
        """Simple API endpoint for sending SMS messages"""
        data = request.get_json()
        if not data or "phone_number" not in data or "message" not in data:
            return jsonify({"success": False, "error": "Missing required fields"}), 400

        # Use the SMS service to send message
        result = send_sms_service(data["phone_number"], data["message"])

        if result.get("success"):
            return jsonify({"success": True, "message_id": result.get("message_id")})
        else:
            return jsonify({"success": False, "error": result.get("error")}), 500

    @app.route("/api/messages/<int:message_id>/status", methods=["POST"])
    @login_required
    def update_message_status(message_id):
        """Update message status (read/unread)"""
        try:
            data = request.get_json()
            if not data or "status" not in data:
                return (
                    jsonify({"success": False, "message": "Missing status field"}),
                    400,
                )

            status = data["status"]
            if status not in ["read", "unread"]:
                return (
                    jsonify({"success": False, "message": "Invalid status value"}),
                    400,
                )

            # Find the message
            message = Message.query.get_or_404(message_id)

            # Update the status - map read/unread to proper status values
            if status == "read":
                message.status = "read"
            elif status == "unread":
                message.status = "received"
            message.updated_at = israel_now()

            db.session.commit()

            # Send notification about status change
            try:
                from services.notification_service import notify_message_status_change

                notify_message_status_change(message, status)
            except Exception as e:
                logger.error(
                    f"Error sending notification for message status change: {str(e)}"
                )

            return jsonify(
                {
                    "success": True,
                    "message": f"Message marked as {status}",
                    "message_id": message_id,
                    "status": status,
                }
            )

        except Exception as e:
            db.session.rollback()
            logger.error(f"Error updating message status: {str(e)}", exc_info=True)
            return (
                jsonify(
                    {
                        "success": False,
                        "message": f"Error updating message status: {str(e)}",
                    }
                ),
                500,
            )

    @app.route("/setup-admin", methods=["GET", "POST"])
    def setup_admin():
        """First-time admin user setup route"""
        # Check if any users already exist
        if User.query.count() > 0:
            flash("מנהל המערכת כבר הוגדר. לא ניתן להשתמש בדף זה שוב.", "warning")
            return redirect(url_for("login"))

        form = CreateAdminForm()
        if form.validate_on_submit():
            # Create a new admin user
            user = User(
                username=form.username.data, email=form.email.data, is_admin=True
            )
            user.set_password(form.password.data)

            db.session.add(user)
            db.session.commit()

            flash("מנהל המערכת נוצר בהצלחה! כעת תוכל להתחבר למערכת.", "success")
            return redirect(url_for("login"))

        return render_template("setup_admin.html", form=form)

    @app.route("/")
    @login_required
    def index():
        """Dashboard homepage"""
        # Get statistics for dashboard
        today = date.today()

        # Get comprehensive analytics (total counts, not just today)
        total_received = Message.query.filter_by(direction="inbound").count()
        total_sent = Message.query.filter_by(direction="outbound").count()

        # Get today's analytics for other metrics
        analytics = Analytics.query.filter_by(date=today).first()
        if not analytics:
            analytics = Analytics(
                date=today,
                messages_received=total_received,
                messages_sent=total_sent,
                ai_responses=0,
                template_responses=0,
                manual_responses=0,
                average_response_time=0,
            )
        else:
            # Override with total counts instead of daily counts
            analytics.messages_received = total_received
            analytics.messages_sent = total_sent

        # Get recent messages
        recent_messages = Message.query.order_by(Message.sent_at.desc()).limit(5).all()

        # Get recent leads
        recent_leads = Lead.query.order_by(Lead.created_at.desc()).limit(5).all()

        # Get active threads, use custom count to avoid ORM mapping issues with missing columns
        try:
            from sqlalchemy import text

            active_threads_result = db.session.execute(
                text("SELECT COUNT(*) FROM thread WHERE status = 'active'")
            )
            active_threads = active_threads_result.scalar()
        except Exception as e:
            logger.error(f"Error counting active threads: {str(e)}")
            active_threads = 0

        # Get more meaningful contact metrics
        total_numbers = (
            PhoneNumber.query.count()
        )  # Keep as is for backward compatibility
        total_customers = (
            Customer.query.count()
        )  # Real customers, not just phone numbers
        total_contacts = (
            total_customers if total_customers > 0 else total_numbers
        )  # Prefer customers over raw phone numbers

        # Get templates for modals
        templates = Template.query.filter_by(is_active=True).all()

        # Get auto-response setting
        auto_response_setting = Setting.query.filter_by(
            key="auto_response_enabled"
        ).first()
        auto_response_enabled = True  # Default to enabled
        if auto_response_setting:
            auto_response_enabled = auto_response_setting.value.lower() in (
                "true",
                "1",
                "t",
            )

        # Get comprehensive statistics for dashboard with real-time data
        from datetime import datetime, timedelta

        # Get real-time activity metrics (last 24 hours and last hour)
        last_24h = datetime.now() - timedelta(hours=24)
        last_hour = datetime.now() - timedelta(hours=1)

        messages_24h = Message.query.filter(Message.sent_at >= last_24h).count()
        messages_last_hour = Message.query.filter(Message.sent_at >= last_hour).count()

        # Get real inbound/outbound counts for today
        inbound_today = Message.query.filter(
            Message.direction == "inbound",
            Message.sent_at
            >= datetime.now().replace(hour=0, minute=0, second=0, microsecond=0),
        ).count()

        outbound_today = Message.query.filter(
            Message.direction == "outbound",
            Message.sent_at
            >= datetime.now().replace(hour=0, minute=0, second=0, microsecond=0),
        ).count()

        # Get real campaign statistics
        active_campaigns_count = Campaign.query.filter_by(status="active").count()

        # Get real leads statistics
        total_leads_count = Lead.query.count()
        leads_today = Lead.query.filter(
            Lead.created_at
            >= datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        ).count()

        # Real-time activity data
        real_time_stats = {
            "messages_24h": messages_24h,
            "messages_last_hour": messages_last_hour,
            "inbound_today": inbound_today,
            "outbound_today": outbound_today,
            "active_campaigns": active_campaigns_count,
            "total_leads": total_leads_count,
            "leads_today": leads_today,
            "conversion_rate": (
                round((total_customers / total_leads_count * 100), 1)
                if total_leads_count > 0
                else 0
            ),
        }

        # Messages statistics
        total_messages = Message.query.count()
        unread_messages = Message.query.filter(
            Message.status.in_(["received", "delivered"])
        ).count()
        recent_messages_count = Message.query.filter(
            Message.sent_at >= get_current_local_time() - timedelta(days=7)
        ).count()

        # Leads statistics
        total_leads = Lead.query.count()
        new_leads = Lead.query.filter_by(status="new").count()
        recent_leads_count = Lead.query.filter(
            Lead.created_at >= get_current_local_time() - timedelta(days=7)
        ).count()

        # Campaigns statistics
        active_campaigns = Campaign.query.filter_by(status="active").all()
        total_campaigns = Campaign.query.count()

        # Quote statistics
        active_quotes = PriceQuote.query.filter(
            PriceQuote.status.in_(["pending", "sent"])
        ).count()
        total_quotes = PriceQuote.query.count()

        # Order statistics
        pending_orders = Order.query.filter_by(status="pending").count()
        total_orders = Order.query.count()

        # Product and brand statistics
        total_products = Product.query.filter_by(is_active=True).count()
        total_brands = Brand.query.filter_by(is_active=True).count()

        # Appointments statistics
        next_week = get_current_local_time() + timedelta(days=7)
        upcoming_appointments = Appointment.query.filter(
            Appointment.start_time >= get_current_local_time(),
            Appointment.start_time <= next_week,
            Appointment.status.in_(["scheduled", "confirmed"]),
        ).count()
        total_appointments = Appointment.query.count()

        # Template statistics
        active_templates = Template.query.filter_by(is_active=True).count()

        # Landing page statistics
        from models_landing_pages import LandingPage

        total_landing_pages = LandingPage.query.filter_by(status="PUBLISHED").count()

        # Prepare stats for the perfect dashboard
        stats = {
            "messages_received": total_received,
            "messages_sent": total_sent,
            "active_customers": total_customers,
            "pending_quotes": active_quotes,
            "daily_orders": pending_orders,
            "active_campaigns": len(active_campaigns),
        }

        # Calculate conversion rate
        if total_leads > 0:
            converted_leads = Lead.query.filter_by(status="converted").count()
            conversion_rate = (converted_leads / total_leads) * 100
            stats["conversion_rate"] = f"{conversion_rate:.1f}%"
        else:
            stats["conversion_rate"] = "0.0%"

        return render_template(
            "dashboard_perfect.html",
            stats=stats,
            real_time_stats=real_time_stats,
            recent_leads=recent_leads,
            recent_messages=recent_messages,
            analytics=analytics,
            total_numbers=total_numbers,
            unread_messages=unread_messages,
            active_campaigns=active_campaigns,
            current_time=get_current_local_time().strftime("%H:%M"),
            current_date=get_current_local_time().strftime("%d/%m/%Y"),
        )

    @app.route("/messages")
    @login_required
    def messages():
        """View all messages"""
        page = request.args.get("page", 1, type=int)
        direction = request.args.get("direction", None)
        status = request.args.get("status", None)
        business_category = request.args.get("business", None)
        per_page = request.args.get("per_page", 20, type=int)

        # Validate per_page to prevent abuse
        if per_page not in [20, 50, 100]:
            per_page = 20

        # Base query
        query = Message.query

        # Apply filters if provided
        if direction:
            query = query.filter_by(direction=direction)
        if status:
            query = query.filter_by(status=status)
        if business_category:
            query = query.filter_by(business_category=business_category)

        # Order by sent time, newest first
        messages = query.order_by(Message.sent_at.desc()).paginate(
            page=page, per_page=per_page
        )

        return render_template("messages.html", messages=messages)

    @app.route("/thread/<int:thread_id>")
    @login_required
    def view_thread(thread_id):
        """View a specific conversation thread"""
        try:
            # Use more basic query to avoid issues with missing columns
            from sqlalchemy import text

            thread_query = text(
                "SELECT id, phone_number_id, subject, status, created_at, updated_at FROM thread WHERE id = :thread_id"
            )
            thread_result = db.session.execute(
                thread_query, {"thread_id": thread_id}
            ).first()

            if not thread_result:
                abort(404)

            # Create a Thread-like object with only the available columns
            class ThreadLike:
                pass

            thread = ThreadLike()
            thread.id = thread_result[0]
            thread.phone_number_id = thread_result[1]
            thread.subject = thread_result[2]
            thread.status = thread_result[3]
            thread.created_at = thread_result[4]
            thread.updated_at = thread_result[5]

            # Check if phone_number relationship still works
            try:
                phone = PhoneNumber.query.get(thread.phone_number_id)
                thread.phone_number = phone
            except Exception as e:
                logger.warning(f"Could not retrieve phone number: {str(e)}")
                thread.phone_number = None

            messages = (
                Message.query.filter_by(thread_id=thread_id)
                .order_by(Message.sent_at)
                .all()
            )
            templates = Template.query.filter_by(is_active=True).all()

            # Try to find a ticket ID for this thread
            try:
                # Look for ticket ID pattern in messages
                thread_ticket_id = None
                for msg in messages:
                    if msg.ticket_id:
                        thread_ticket_id = msg.ticket_id
                        break
                    else:
                        # Look for ticket ID in message content
                        ticket_ids = extract_ticket_ids(msg.content)
                        if ticket_ids:
                            thread_ticket_id = ticket_ids[0]
                            break

                thread.ticket_id = thread_ticket_id
            except Exception as e:
                logger.warning(f"Error finding ticket ID: {str(e)}")
                thread.ticket_id = None

            return render_template(
                "thread.html", thread=thread, messages=messages, templates=templates
            )

        except Exception as e:
            logger.error(f"Error viewing thread {thread_id}: {str(e)}", exc_info=True)
            abort(500)

    @app.route("/templates")
    @login_required
    def templates():
        """Manage message templates"""
        templates = Template.query.order_by(Template.category, Template.name).all()

        # Get custom categories (beyond the default ones)
        default_categories = [
            "general",
            "support",
            "sales",
            "billing",
            "reminder",
            "other",
        ]
        custom_categories = (
            db.session.query(Template.category)
            .filter(
                Template.category.notin_(default_categories),
                Template.category != None,
                Template.category != "",
            )
            .distinct()
            .all()
        )
        custom_categories = [c[0] for c in custom_categories if c[0]]

        return render_template(
            "templates.html", templates=templates, custom_categories=custom_categories
        )

    @app.route("/templates/new", methods=["GET", "POST"])
    @login_required
    def new_template():
        """Create a new template"""
        if request.method == "POST":
            name = request.form.get("name")
            content = request.form.get("content")
            category = request.form.get("category")

            if not name or not content:
                flash("Template name and content are required", "danger")
                return redirect(url_for("templates"))

            # Extract variables from form
            variables = {}
            for key, value in request.form.items():
                if key.startswith("var_desc_"):
                    var_name = key.replace("var_desc_", "")
                    variables[var_name] = value

            template = Template(
                name=name,
                content=content,
                category=category,
                is_active=True,
                variables=variables,
            )

            db.session.add(template)
            db.session.commit()

            flash("Template created successfully", "success")
            return redirect(url_for("templates"))

        # Get custom categories for form
        default_categories = [
            "general",
            "support",
            "sales",
            "billing",
            "reminder",
            "other",
        ]
        custom_categories = (
            db.session.query(Template.category)
            .filter(
                Template.category.notin_(default_categories),
                Template.category != None,
                Template.category != "",
            )
            .distinct()
            .all()
        )
        custom_categories = [c[0] for c in custom_categories if c[0]]

        return render_template(
            "templates.html", mode="new", custom_categories=custom_categories
        )

    @app.route("/templates/edit/<int:template_id>", methods=["GET", "POST"])
    @login_required
    def edit_template(template_id):
        """Edit an existing template"""
        template = Template.query.get_or_404(template_id)

        if request.method == "POST":
            # Handle delete action
            if request.form.get("action") == "delete":
                db.session.delete(template)
                db.session.commit()
                flash("Template deleted successfully", "success")
                return redirect(url_for("templates"))

            template.name = request.form.get("name")
            template.content = request.form.get("content")
            template.category = request.form.get("category")
            template.is_active = "is_active" in request.form
            template.updated_at = israel_now()

            # Extract variables from form
            variables = {}
            for key, value in request.form.items():
                if key.startswith("var_desc_"):
                    var_name = key.replace("var_desc_", "")
                    variables[var_name] = value

            template.variables = variables

            db.session.commit()

            flash("Template updated successfully", "success")
            return redirect(url_for("templates"))

        # Get custom categories for form
        default_categories = [
            "general",
            "support",
            "sales",
            "billing",
            "reminder",
            "other",
        ]
        custom_categories = (
            db.session.query(Template.category)
            .filter(
                Template.category.notin_(default_categories),
                Template.category != None,
                Template.category != "",
            )
            .distinct()
            .all()
        )
        custom_categories = [c[0] for c in custom_categories if c[0]]

        return render_template(
            "templates.html",
            template=template,
            mode="edit",
            custom_categories=custom_categories,
        )

    @app.route("/settings", methods=["GET", "POST"])
    @login_required
    def settings():
        """System settings"""
        if request.method == "POST":
            # Update settings
            auto_response = "auto_response" in request.form
            default_country_code = request.form.get("default_country_code", "972")
            custom_sender = request.form.get("custom_sender", "")

            # Validate custom sender (up to 6 English characters)
            if custom_sender and len(custom_sender) > 6:
                flash("שם שולח מותאם חייב להיות עד 6 תווים באנגלית", "warning")
                custom_sender = custom_sender[:6]  # Truncate to 6 chars

            # Save settings to database
            auto_setting = Setting.query.filter_by(key="auto_response_enabled").first()
            if not auto_setting:
                auto_setting = Setting(
                    key="auto_response_enabled",
                    description="Enable automatic AI responses",
                )
            auto_setting.value = str(auto_response)
            db.session.add(auto_setting)

            country_setting = Setting.query.filter_by(
                key="default_country_code"
            ).first()
            if not country_setting:
                country_setting = Setting(
                    key="default_country_code",
                    description="Default country code for phone numbers",
                )
            country_setting.value = default_country_code
            db.session.add(country_setting)

            sender_setting = Setting.query.filter_by(key="custom_sender").first()
            if not sender_setting:
                sender_setting = Setting(
                    key="custom_sender",
                    description="Custom SMS sender name (up to 6 chars)",
                )
            sender_setting.value = custom_sender
            db.session.add(sender_setting)

            db.session.commit()

            flash("ההגדרות עודכנו בהצלחה", "success")
            return redirect(url_for("settings"))

        # Get current settings
        settings = {}
        for setting in Setting.query.all():
            settings[setting.key] = setting.value

        return render_template("settings.html", settings=settings)

    @app.route("/api/messages/incoming", methods=["POST", "GET"])
    def incoming_sms():
        """Webhook endpoint for incoming SMS messages (renamed to avoid route conflict)"""
        try:
            # Handle GET requests for webhook verification
            if request.method == "GET":
                logger.info(
                    f"SMS WEBHOOK VERIFICATION - Method: {request.method}, Source IP: {request.remote_addr}"
                )
                # Return a simple success message for verification
                return jsonify(
                    {
                        "status": "success",
                        "message": "SMS webhook endpoint is valid and accessible",
                        "timestamp": israel_now().isoformat(),
                    }
                )

            # Log detailed information about the incoming request
            logger.info(
                f"SMS WEBHOOK RECEIVED - Method: {request.method}, Content-Type: {request.content_type}, Source IP: {request.remote_addr}"
            )
            logger.info(f"SMS WEBHOOK HEADERS: {dict(request.headers)}")

            # Get raw data for inspection
            raw_data = request.get_data(as_text=True)
            logger.info(f"SMS WEBHOOK RAW DATA: {raw_data[:500]}")

            # Get webhook data, handling different content types
            if request.is_json:
                webhook_data = request.json
                logger.info(f"SMS WEBHOOK: Parsed as JSON: {webhook_data}")
            else:
                # Try to handle form data
                if request.form:
                    webhook_data = request.form.to_dict()
                    logger.info(f"SMS WEBHOOK: Parsed as form data: {webhook_data}")
                else:
                    # Raw data, try to parse as JSON
                    webhook_data = raw_data
                    if webhook_data:
                        try:
                            import json

                            webhook_data = json.loads(webhook_data)
                            logger.info(
                                f"SMS WEBHOOK: Parsed raw data as JSON: {webhook_data}"
                            )
                        except json.JSONDecodeError as e:
                            # If not JSON, make simple key-value pair
                            logger.warning(
                                f"SMS WEBHOOK: Could not parse as JSON: {str(e)}"
                            )
                            # Parse query string-like format if present
                            if "=" in webhook_data:
                                try:
                                    from urllib.parse import parse_qs

                                    params = parse_qs(webhook_data)
                                    # Extract single values
                                    webhook_data = {
                                        k: v[0] if len(v) == 1 else v
                                        for k, v in params.items()
                                    }
                                    logger.info(
                                        f"SMS WEBHOOK: Parsed as query string: {webhook_data}"
                                    )
                                except Exception as qe:
                                    logger.warning(
                                        f"SMS WEBHOOK: Failed to parse as query string: {str(qe)}"
                                    )
                                    webhook_data = {
                                        "message": webhook_data,
                                        "from": "unknown",
                                    }
                            else:
                                webhook_data = {
                                    "message": webhook_data,
                                    "from": "unknown",
                                }
                                logger.warning(
                                    f"SMS WEBHOOK: Using fallback parsing: {webhook_data}"
                                )

            logger.debug(f"Received incoming SMS webhook data: {webhook_data}")

            # Parse the incoming SMS from webhook
            sms_data = parse_incoming_sms(webhook_data)

            if not sms_data:
                return (
                    jsonify({"status": "error", "message": "Invalid SMS data format"}),
                    400,
                )

            sender_number = sms_data.get("from")
            message_content = sms_data.get("message")
            external_id = sms_data.get("id")

            # Find or create phone number record
            phone = PhoneNumber.query.filter_by(number=sender_number).first()
            if not phone:
                phone = PhoneNumber(number=sender_number)
                db.session.add(phone)
                db.session.commit()

            # Check for ticket IDs in the message text - this helps link to existing threads
            existing_ticket_ids = extract_ticket_ids(message_content)
            referenced_thread = None

            if existing_ticket_ids:
                logger.info(f"Message references ticket IDs: {existing_ticket_ids}")
                # Try to find a thread with any of these ticket IDs
                for ticket_id in existing_ticket_ids:
                    # Check if thread has ticket_id attribute before querying
                    try:
                        # Look for messages containing this ticket ID since we might not have the ticket_id column yet
                        message_with_ticket = Message.query.filter(
                            Message.content.contains(ticket_id)
                        ).first()
                        if message_with_ticket and message_with_ticket.thread_id:
                            referenced_thread = Thread.query.get(
                                message_with_ticket.thread_id
                            )
                            if referenced_thread:
                                logger.info(
                                    f"Found referenced thread through message content: Thread #{referenced_thread.id}"
                                )
                                break
                    except Exception as e:
                        logger.warning(
                            f"Error finding thread with ticket ID {ticket_id}: {str(e)}"
                        )
                        continue

            # Find active thread or create new one - using direct SQL to avoid schema issues
            try:
                # Using raw SQL to avoid ORM mapping issues with missing columns
                from sqlalchemy import text

                thread_query = text(
                    "SELECT id FROM thread WHERE phone_number_id = :phone_id AND status = 'active' LIMIT 1"
                )
                thread_result = db.session.execute(
                    thread_query, {"phone_id": phone.id}
                ).first()

                if thread_result:
                    # Thread exists, get a minimal version
                    thread_id = thread_result[0]
                    thread = Thread.query.get(thread_id)
                else:
                    # Create a new thread (only with required fields)
                    thread = Thread(phone_number_id=phone.id, status="active")
                    # Copy business category if we have one from referenced thread
                    if (
                        referenced_thread
                        and hasattr(referenced_thread, "business_category")
                        and referenced_thread.business_category
                    ):
                        thread.business_category = referenced_thread.business_category
                        logger.info(
                            f"Set new thread business category to {thread.business_category} from referenced thread"
                        )
                    db.session.add(thread)
                    db.session.commit()
            except Exception as thread_error:
                # Rollback and try again with minimal approach if there was an error
                logger.error(
                    f"Error finding/creating thread: {str(thread_error)}", exc_info=True
                )
                db.session.rollback()

                # Create a new thread with minimal fields to avoid schema conflicts
                thread = Thread(phone_number_id=phone.id, status="active")
                db.session.add(thread)
                db.session.commit()

            # Save the message
            message = Message(
                thread_id=thread.id,
                sender_id=phone.id,
                content=message_content,
                direction="inbound",
                status="received",
                external_id=external_id,
                ticket_id=webhook_data.get(
                    "external_ticket_id"
                ),  # Store the ticket ID if it exists
            )
            db.session.add(message)
            db.session.commit()

            # Update the thread's last activity time
            thread.updated_at = israel_now()
            db.session.commit()

            # IMPORTANT: Immediately create or update lead for this phone number
            # This ensures lead creation happens regardless of subsequent processing steps
            try:
                # Set basic business category even before analysis
                message.business_category = "general"  # Default category until analyzed
                db.session.commit()

                # Create or update lead right after message is saved
                lead = process_lead(message, phone)
                logger.info(
                    f"Created/updated lead for {phone.number}: Lead #{lead.id} - {lead.status}"
                )

                # Send Telegram notification about incoming message
                try:
                    from services.telegram_notification_service import (
                        notify_sms_received,
                    )

                    notify_sms_received(sender_number, message_content)
                except Exception as e:
                    logger.error(
                        f"Failed to send Telegram notification for incoming SMS: {e}"
                    )

            except Exception as lead_err:
                logger.error(
                    f"Error creating lead from message: {str(lead_err)}", exc_info=True
                )

            # Update analytics
            update_analytics(message_received=True)

            # Always perform basic message analysis for business category classification
            # before sending to N8N
            recent_messages = (
                Message.query.filter_by(thread_id=thread.id)
                .order_by(Message.sent_at.desc())
                .limit(5)
                .all()
            )
            message_context = {
                "previous_messages": [
                    {
                        "content": msg.content,
                        "direction": msg.direction,
                        "sent_at": msg.sent_at.isoformat(),
                    }
                    for msg in recent_messages
                    if msg.id != message.id
                ]
            }

            # Analyze the message with context
            analysis = analyze_message(message_content, context=message_context)

            # Set the business category and basic analysis fields
            message.business_category = analysis.get("business_category", "general")
            message.sentiment = analysis.get("sentiment")
            message.intent = analysis.get("intent")
            message.category = analysis.get("category")
            db.session.commit()

            # Skip this lead processing since we already did it earlier
            # This prevents duplicate lead processing
            # Original code: lead = process_lead(message, phone)

            # Check if this is a response to a campaign message
            # Handle campaign response processing
            from services.campaign_service import handle_campaign_response

            is_campaign_response = handle_campaign_response(message)
            if is_campaign_response:
                logger.info(
                    f"Identified message as campaign response from {phone.number}"
                )

            # Forward the incoming message event to any registered webhooks
            message_data = {
                "message_id": message.id,
                "thread_id": thread.id,
                "phone_number": phone.number,
                "message": message_content,
                "direction": "inbound",
                "status": "received",
                "received_at": message.sent_at.isoformat(),
                "business_category": message.business_category,
                "sentiment": message.sentiment,
                "intent": message.intent,
                "category": message.category,
            }

            # Forward to webhooks and capture the returned ticket_id if any
            webhook_result = forward_event_to_webhook("message_received", message_data)

            # Check if we got a ticket_id from the webhook
            if webhook_result and webhook_result.get("ticket_id"):
                # Update the message with the ticket_id from N8N
                message.ticket_id = webhook_result.get("ticket_id")
                logger.debug(f"Set ticket_id from webhook: {message.ticket_id}")
                db.session.commit()

            # Process with AI if auto-response is enabled
            auto_response_setting = Setting.query.filter_by(
                key="auto_response_enabled"
            ).first()
            llm_auto_response_setting = Setting.query.filter_by(
                key="llm_auto_response_enabled"
            ).first()

            # Check both settings (legacy and new LLM setting)
            auto_response_enabled = (
                (
                    auto_response_setting
                    and auto_response_setting.value.lower() in ("true", "1", "t")
                )
                or (
                    llm_auto_response_setting
                    and llm_auto_response_setting.value.lower() in ("true", "1", "t")
                )
                or Config.AUTO_RESPONSE_ENABLED
            )

            logger.info(
                f"Auto-response check: setting={auto_response_setting.value if auto_response_setting else 'None'}, "
                f"llm_setting={llm_auto_response_setting.value if llm_auto_response_setting else 'None'}, "
                f"config={Config.AUTO_RESPONSE_ENABLED}, enabled={auto_response_enabled}"
            )

            if auto_response_enabled:
                # Get recent messages for context (exclude current message)
                recent_messages = (
                    Message.query.filter_by(thread_id=thread.id)
                    .filter(Message.id != message.id)
                    .order_by(Message.sent_at.desc())
                    .limit(5)
                    .all()
                )
                message_context = {
                    "previous_messages": [
                        {
                            "content": msg.content,
                            "direction": msg.direction,
                            "sent_at": msg.sent_at.isoformat(),
                            "sentiment": msg.sentiment,
                            "intent": msg.intent,
                            "business_category": msg.business_category,
                        }
                        for msg in recent_messages
                    ]
                }

                # Analyze the message with context
                analysis = analyze_message(message_content, context=message_context)

                # Update message with all analysis data
                message.sentiment = analysis.get("sentiment")
                message.intent = analysis.get("intent")
                message.secondary_intent = analysis.get("secondary_intent")
                message.category = analysis.get("category")
                message.business_category = analysis.get("business_category", "general")
                message.topics = analysis.get("topics", [])
                message.entities = analysis.get("entities", [])
                message.is_urgent = analysis.get("is_urgent", False)
                message.priority_level = analysis.get("priority_level", 3)
                message.tone = analysis.get("tone")
                message.language = analysis.get("language")
                message.response_type = analysis.get("response_type")
                db.session.commit()

                # Check if this message references a previous ticket ID
                if existing_ticket_ids and referenced_thread:
                    # Get info about the referenced ticket
                    ticket_info = get_ticket_info(existing_ticket_ids[0], db)
                    if ticket_info:
                        logger.info(
                            f"Generating followup response for ticket {existing_ticket_ids[0]}"
                        )
                        # Generate a followup response that addresses the specific ticket
                        followup_response = create_followup_response(ticket_info)
                        if followup_response:
                            ai_response_text = followup_response
                        else:
                            # Fallback to standard response if we can't create a specific followup
                            ai_response_text = get_auto_response(
                                message_content, analysis, message.ticket_id
                            )
                    else:
                        # Standard response with ticket ID
                        ai_response_text = get_auto_response(
                            message_content, analysis, message.ticket_id
                        )
                else:
                    # Standard auto-response
                    ai_response_text = get_auto_response(
                        message_content, analysis, message.ticket_id
                    )

                # Save the response
                response = Response(
                    message_id=message.id, content=ai_response_text, method="ai"
                )
                db.session.add(response)
                db.session.commit()

                # Send the response via SMS4FREE
                logger.info(
                    f"About to send auto-response SMS to {phone.number}: {ai_response_text[:50]}..."
                )
                sms_result = send_sms(phone.number, ai_response_text)
                logger.info(
                    f"SMS send result type: {type(sms_result)}, content: {sms_result}"
                )

                # Handle both dict and Response object types
                if hasattr(sms_result, "get"):
                    success = sms_result.get("success", False)
                    external_id = sms_result.get("id")
                elif isinstance(sms_result, dict):
                    success = sms_result.get("success", False)
                    external_id = sms_result.get("id")
                else:
                    # For Response objects or other types, assume success if no error
                    success = True
                    external_id = None

                if success:
                    response.status = "sent"
                    response.sent_at = israel_now()
                    response.external_id = external_id
                    db.session.commit()

                    # Create outbound message record
                    outbound_message = Message(
                        thread_id=thread.id,
                        sender_id=phone.id,  # Using same sender id, but with direction 'outbound'
                        content=ai_response_text,
                        direction="outbound",
                        status="sent",
                        external_id=external_id,
                        ticket_id=message.ticket_id,  # Copy the ticket_id from the incoming message
                    )
                    db.session.add(outbound_message)
                    db.session.commit()

                    # Send notification for auto-response message
                    try:
                        from services.notification_service import (
                            notify_new_message,
                            get_message_notification_data,
                        )

                        notification_data = get_message_notification_data(
                            outbound_message
                        )
                        notify_new_message(notification_data)
                        logger.info(
                            f"Sent notification for auto-response message #{outbound_message.id}"
                        )
                    except Exception as e:
                        logger.error(
                            f"Error sending notification for auto-response: {str(e)}"
                        )
                        # Don't fail the whole request just because notifications failed

                    # Update analytics for sent message
                    update_analytics(message_sent=True, ai_response=True)
                    logger.info(
                        f"Successfully sent auto-response SMS #{outbound_message.id} to {phone.number}"
                    )
                else:
                    logger.error(
                        f"Failed to send auto-response SMS to {phone.number}. SMS result: {sms_result}"
                    )
                    # Update response status to failed
                    response.status = "failed"
                    db.session.commit()

            return jsonify({"status": "success", "message_id": message.id}), 200

        except Exception as e:
            logger.error(f"Error processing incoming SMS: {str(e)}", exc_info=True)
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/sms/send", methods=["POST"])
    def send_sms_api():
        """API to manually send SMS"""
        try:
            phone_number = request.form.get("phone_number")
            message = request.form.get("message")
            thread_id = request.form.get("thread_id")
            template_id = request.form.get("template_id")
            # Parse template variables from form if present
            template_vars = {}
            for key, value in request.form.items():
                if key.startswith("var_"):
                    var_name = key[4:]  # Strip the 'var_' prefix
                    template_vars[var_name] = value

            if not phone_number or (not message and not template_id):
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": "Phone number and either message or template are required",
                        }
                    ),
                    400,
                )

            # Find the phone record
            phone = PhoneNumber.query.filter_by(number=phone_number).first()
            if not phone:
                phone = PhoneNumber(number=phone_number)
                db.session.add(phone)
                db.session.commit()

            # Get thread or create if needed - using direct SQL to avoid schema issues
            try:
                if not thread_id:
                    # Create a new thread with minimal fields
                    thread = Thread(phone_number_id=phone.id, status="active")
                    db.session.add(thread)
                    db.session.commit()
                    thread_id = thread.id
                else:
                    # Check if thread exists with direct SQL
                    from sqlalchemy import text

                    thread_query = text("SELECT id FROM thread WHERE id = :thread_id")
                    thread_result = db.session.execute(
                        thread_query, {"thread_id": thread_id}
                    ).first()

                    if not thread_result:
                        return (
                            jsonify({"status": "error", "message": "Thread not found"}),
                            404,
                        )

                    # Get the thread in safe way
                    thread = Thread.query.get(thread_id)
            except Exception as thread_error:
                logger.error(
                    f"Error working with thread: {str(thread_error)}", exc_info=True
                )
                db.session.rollback()

                # Create a new thread as fallback
                thread = Thread(phone_number_id=phone.id, status="active")
                db.session.add(thread)
                db.session.commit()
                thread_id = thread.id

            # If template_id is provided, load the template and render it
            final_message = message
            template = None
            if template_id:
                template = Template.query.get(template_id)
                if not template:
                    return (
                        jsonify({"status": "error", "message": "Template not found"}),
                        404,
                    )

                # Render the template with the provided variables
                final_message = template.render(template_vars)

            # Send the SMS via SMS4FREE
            sms_result = send_sms_service(phone_number, final_message)

            if not sms_result or not sms_result.get("success"):
                return (
                    jsonify({"status": "error", "message": "Failed to send SMS"}),
                    500,
                )

            # Record the outbound message
            outbound_message = Message(
                thread_id=thread_id,
                sender_id=phone.id,
                content=final_message,  # Use the rendered message
                direction="outbound",
                status="sent",
                external_id=sms_result.get("id"),
            )
            db.session.add(outbound_message)
            db.session.commit()

            # Record the response
            method = "template" if template_id else "manual"
            response = Response(
                message_id=outbound_message.id,
                content=final_message,  # Use the rendered message
                method=method,
                template_id=template_id if template_id else None,
                status="sent",
                sent_at=israel_now(),
                external_id=sms_result.get("id"),
            )
            db.session.add(response)
            db.session.commit()

            # Update thread timestamp
            thread.updated_at = israel_now()
            db.session.commit()

            # Send notification for outgoing message
            try:
                from services.notification_service import (
                    notify_new_message,
                    get_message_notification_data,
                )

                notification_data = get_message_notification_data(outbound_message)
                notify_new_message(notification_data)
                logger.info(
                    f"Sent notification for outgoing message #{outbound_message.id}"
                )
            except Exception as e:
                logger.error(
                    f"Error sending notification for outgoing message: {str(e)}"
                )
                # Don't fail the whole request just because notifications failed

            # Forward the outgoing message event to registered webhooks
            message_data = {
                "message_id": outbound_message.id,
                "thread_id": thread_id,
                "phone_number": phone_number,
                "message": final_message,
                "direction": "outbound",
                "status": "sent",
                "sent_at": israel_now().isoformat(),
                "template_id": template_id if template_id else None,
                "template_name": template.name if template else None,
                "message_type": method,
                "business_category": template.category if template else "general",
            }
            forward_event_to_webhook("message_sent", message_data)

            # Update analytics
            update_analytics(
                message_sent=True,
                template_response=(method == "template"),
                manual_response=(method == "manual"),
            )

            # Check if this was an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                # Return JSON for AJAX requests
                return (
                    jsonify(
                        {
                            "status": "success",
                            "message_id": outbound_message.id,
                            "thread_id": thread_id,
                        }
                    ),
                    200,
                )
            else:
                # For normal form submission, redirect back to referring page with a flash message
                flash("ההודעה נשלחה בהצלחה!", "success")
                # If referer exists, use it; otherwise fallback to lead detail or thread page
                referrer = request.referrer
                lead_id = request.form.get("lead_id")

                if lead_id:
                    # If a lead ID was provided in the form, redirect to that lead's detail page
                    return redirect(url_for("view_lead", lead_id=lead_id))
                elif thread_id:
                    # If a thread ID is available, redirect to that thread
                    return redirect(url_for("view_thread", thread_id=thread_id))
                elif referrer:
                    # If we have a referrer, go back there
                    return redirect(referrer)
                else:
                    # Default fallback
                    return redirect(url_for("messages"))

        except Exception as e:
            logger.error(f"Error sending SMS: {str(e)}", exc_info=True)
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/send_message", methods=["GET"])
    def send_message():
        """Handle direct /send_message URL with lead_id, customer_id, or forward parameters"""
        try:
            lead_id = request.args.get("lead_id")
            customer_id = request.args.get("customer_id")
            forward_message_id = request.args.get("forward")

            # Handle lead_id parameter
            if lead_id:
                lead = Lead.query.get_or_404(lead_id)
                flash('השתמש בכפתור "שלח הודעת SMS" כדי לשלוח הודעה', "info")
                return redirect(url_for("view_lead", lead_id=lead_id))

            # Handle customer_id parameter
            elif customer_id:
                customer = Customer.query.get_or_404(customer_id)
                flash('השתמש בכפתור "שלח הודעת SMS" כדי לשלוח הודעה', "info")
                return redirect(url_for("view_customer", customer_id=customer_id))

            # Handle forward message parameter
            elif forward_message_id:
                message = Message.query.get_or_404(forward_message_id)
                thread_id = message.thread_id
                flash('השתמש בכפתור "שלח הודעה" כדי להעביר את ההודעה', "info")
                return redirect(url_for("view_thread", thread_id=thread_id))

            # If no valid parameters found
            else:
                flash("חסרים פרמטרים דרושים", "warning")
                return redirect(url_for("leads_page"))

        except Exception as e:
            logger.error(f"Error handling send_message route: {str(e)}", exc_info=True)
            flash("שגיאה בניסיון לשלוח הודעה", "danger")
            return redirect(url_for("messages"))

    @app.route("/api/analytics", methods=["GET"])
    def get_analytics():
        """Get analytics data for charts"""
        try:
            days = request.args.get("days", 7, type=int)
            today = date.today()

            # Create a list of dates for the last N days
            date_list = [today - timedelta(days=i) for i in range(days)][::-1]

            # Initialize default data structure
            default_data = {
                "dates": [d.strftime("%Y-%m-%d") for d in date_list],
                "messages_received": [0] * days,
                "messages_sent": [0] * days,
                "ai_responses": [0] * days,
                "template_responses": [0] * days,
                "manual_responses": [0] * days,
                "average_response_times": [0.0] * days,
            }

            # Get analytics for the specified number of days
            analytics = (
                Analytics.query.filter(Analytics.date >= date_list[0])
                .order_by(Analytics.date)
                .all()
            )

            # If no data found, return defaults
            if not analytics:
                return jsonify(default_data)

            # Map analytics data to the dates
            for i, d in enumerate(date_list):
                matching = [a for a in analytics if a.date == d]
                if matching:
                    a = matching[0]
                    default_data["messages_received"][i] = a.messages_received
                    default_data["messages_sent"][i] = a.messages_sent
                    default_data["ai_responses"][i] = a.ai_responses
                    default_data["template_responses"][i] = a.template_responses
                    default_data["manual_responses"][i] = a.manual_responses
                    default_data["average_response_times"][i] = (
                        a.average_response_time or 0.0
                    )

            return jsonify(default_data)
        except Exception as e:
            logger.error(f"Error generating analytics data: {str(e)}", exc_info=True)
            # Create default data structure with today's date
            today = date.today()
            date_list = [today - timedelta(days=i) for i in range(7)][::-1]
            error_default_data = {
                "dates": [d.strftime("%Y-%m-%d") for d in date_list],
                "messages_received": [0] * 7,
                "messages_sent": [0] * 7,
                "ai_responses": [0] * 7,
                "template_responses": [0] * 7,
                "manual_responses": [0] * 7,
                "average_response_times": [0.0] * 7,
            }
            return jsonify(error_default_data)

    @app.errorhandler(404)
    def page_not_found(e):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("500.html"), 500

    @app.route("/test")
    @login_required
    def test_sms_page():
        """SMS testing page"""
        return render_template(
            "test_sms.html", current_time=get_current_local_time().isoformat()
        )

    @app.route("/integrations")
    @login_required
    def integrations():
        """Integrations management page"""
        # סטטוסי האינטגרציות השונים
        integrations_status = {
            "sms4free": True,  # נניח שפעיל
            "telegram": True,
            "google_sheets": False,
            "n8n": False,
            "webhook": True,
        }
        return render_template(
            "integrations.html", integrations_status=integrations_status
        )

    @app.route("/add_lead", methods=["POST"])
    @login_required
    def add_lead():
        """הוספת ליד חדש דרך הטופס בדף הלידים"""
        try:
            # קבלת נתוני הטופס
            name = request.form.get("name", "")
            phone = request.form.get("phone")
            email = request.form.get("email", "")
            business_category = request.form.get("business_category", "general")
            status = request.form.get("status", "new")
            interest_level = request.form.get("interest_level", 3)
            notes = request.form.get("notes", "")
            follow_up_date = request.form.get("follow_up_date")

            # בדיקה שיש מספר טלפון (שדה חובה)
            if not phone:
                return (
                    jsonify({"success": False, "message": "מספר טלפון הוא שדה חובה"}),
                    400,
                )

            # בדיקה אם מספר הטלפון כבר קיים
            existing_phone = PhoneNumber.query.filter_by(number=phone).first()

            if existing_phone:
                # בדיקה אם כבר יש ליד עם מספר הטלפון הזה
                existing_lead = Lead.query.filter_by(
                    phone_number_id=existing_phone.id
                ).first()
                if existing_lead:
                    return (
                        jsonify(
                            {
                                "success": False,
                                "message": f"קיים כבר ליד עם מספר הטלפון {phone}. נא לערוך את הליד הקיים במקום להוסיף חדש.",
                                "lead_id": existing_lead.id,
                            }
                        ),
                        400,
                    )

                # אם מספר הטלפון קיים אבל אין ליד מקושר אליו - השתמש במספר הקיים
                phone_number_id = existing_phone.id
            else:
                # יצירת מספר טלפון חדש
                new_phone = PhoneNumber(number=phone)
                db.session.add(new_phone)
                db.session.flush()  # קבלת ID מבלי לעשות commit
                phone_number_id = new_phone.id

            # המרת רמת עניין למספר
            try:
                interest_level = int(interest_level)
            except (ValueError, TypeError):
                interest_level = 3  # ברירת מחדל

            # המרת תאריך מעקב אם קיים
            follow_up_datetime = None
            if follow_up_date:
                try:
                    follow_up_datetime = datetime.strptime(follow_up_date, "%Y-%m-%d")
                except ValueError:
                    # אם הפורמט לא תקין, התעלם מהתאריך
                    pass

            # יצירת הליד החדש
            new_lead = Lead(
                name=name,
                phone_number_id=phone_number_id,
                email=email,
                business_category=business_category,
                status=status,
                interest_level=interest_level,
                notes=notes,
                follow_up_date=follow_up_datetime,
                source="web_form",
            )

            db.session.add(new_lead)
            db.session.commit()

            # שליחת התראה על ליד חדש
            try:
                from services.notification_service import (
                    notify_new_lead,
                    get_lead_notification_data,
                )

                lead_notification_data = get_lead_notification_data(new_lead)
                notify_new_lead(lead_notification_data)
            except Exception as e:
                # לא לכשל את כל הבקשה אם יש בעיה בהתראות
                app.logger.error(f"Error sending notification for new lead: {str(e)}")

            return jsonify(
                {"success": True, "message": "הליד נוצר בהצלחה", "lead_id": new_lead.id}
            )

        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error creating new lead: {str(e)}")
            return (
                jsonify(
                    {"success": False, "message": f"שגיאה ביצירת ליד חדש: {str(e)}"}
                ),
                500,
            )

    @app.route("/leads")
    @login_required
    def leads_page():
        """View and manage leads with pagination"""
        today = date.today()

        # Get pagination parameters
        page = request.args.get("page", 1, type=int)
        per_page = request.args.get("per_page", 20, type=int)
        status_filter = request.args.get("status", None)
        category_filter = request.args.get("category", None)

        # Validate per_page to prevent abuse (allow 10, 20, 50, or 'all')
        valid_per_page = [10, 20, 50]
        if per_page not in valid_per_page and request.args.get("per_page") != "all":
            per_page = 20

        # Build base query with relationships
        query = Lead.query.options(
            db.joinedload(Lead.brand),
            db.joinedload(Lead.campaign_recipients).joinedload(
                CampaignRecipient.campaign
            ),
        )

        # Apply filters
        if status_filter:
            query = query.filter(Lead.status == status_filter)
        if category_filter:
            query = query.filter(Lead.business_category == category_filter)

        # Order by creation date
        query = query.order_by(Lead.created_at.desc())

        # Apply pagination or get all if requested
        if request.args.get("per_page") == "all":
            leads = query.all()
            pagination = None
        else:
            leads_pagination = query.paginate(
                page=page, per_page=per_page, error_out=False
            )
            leads = leads_pagination.items
            pagination = leads_pagination

        # Count stats (total stats, not filtered)
        total_leads = Lead.query.count()
        new_leads = Lead.query.filter_by(status="new").count()
        contacted_leads = Lead.query.filter_by(status="contacted").count()
        converted_leads = Lead.query.filter_by(status="converted").count()
        real_estate_leads = Lead.query.filter_by(
            business_category="real_estate"
        ).count()
        web_dev_leads = Lead.query.filter_by(
            business_category="web_development"
        ).count()
        education_leads = Lead.query.filter_by(business_category="education").count()

        return render_template(
            "leads.html",
            leads=leads,
            pagination=pagination,
            total_leads=total_leads,
            new_leads=new_leads,
            contacted_leads=contacted_leads,
            converted_leads=converted_leads,
            real_estate_leads=real_estate_leads,
            web_dev_leads=web_dev_leads,
            education_leads=education_leads,
            today=today,
            current_page=page,
            per_page=per_page,
            status_filter=status_filter,
            category_filter=category_filter,
        )

    @app.route("/view_lead/<int:lead_id>")
    @login_required
    def view_lead(lead_id):
        """View a specific lead"""
        lead = Lead.query.get_or_404(lead_id)

        # Get available brands for the edit form
        from models import Brand

        available_brands = (
            Brand.query.filter_by(is_active=True).order_by(Brand.name).all()
        )

        # Get associated campaigns for this lead
        associated_campaigns = []
        for campaign_recipient in lead.campaign_recipients:
            campaign = campaign_recipient.campaign
            associated_campaigns.append(
                {
                    "campaign": campaign,
                    "status": campaign_recipient.status,
                    "added_at": campaign_recipient.added_at,
                    "total_messages_sent": campaign_recipient.total_messages_sent,
                    "total_responses": campaign_recipient.total_responses,
                    "last_message_sent": campaign_recipient.last_message_sent,
                }
            )

        today = date.today()
        return render_template(
            "lead_detail.html",
            lead=lead,
            today=today,
            available_brands=available_brands,
            associated_campaigns=associated_campaigns,
        )

    @app.route("/lead/<int:lead_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_lead_page(lead_id):
        """Edit lead details page (similar to edit_customer_details)"""
        try:
            lead = Lead.query.get_or_404(lead_id)

            if request.method == "POST":
                # This will use the existing edit_lead function logic
                return edit_lead(lead_id)

            # GET request - show the edit form
            from services.brand_service import get_all_brands

            available_brands = get_all_brands()
            return render_template(
                "edit_lead.html", lead=lead, available_brands=available_brands
            )

        except Exception as e:
            logger.error(f"Error loading edit lead page: {str(e)}", exc_info=True)
            flash("שגיאה בטעינת דף העריכה", "error")
            return redirect(url_for("view_lead", lead_id=lead_id))

    @app.route("/leads/<int:lead_id>")
    @login_required
    def leads_redirect(lead_id):
        """Redirect old /leads/<id> URLs to /view_lead/<id>"""
        return redirect(url_for("view_lead", lead_id=lead_id))

    @app.route("/landing_form_example")
    def landing_form_example():
        """Display example landing page form templates"""
        return render_template("landing_form_example.html")

    @app.route("/import_leads", methods=["GET", "POST"])
    @login_required
    def import_leads():
        """Import leads from CSV or Excel file"""
        import_results = None

        if request.method == "POST":
            # Check if file was uploaded
            if "import_file" not in request.files:
                flash("לא סופק קובץ", "danger")
                return redirect(request.url)

            file = request.files["import_file"]

            # Check if file was selected
            if file.filename == "":
                flash("לא נבחר קובץ", "danger")
                return redirect(request.url)

            # Validate file type
            if not file.filename.lower().endswith((".csv", ".xlsx", ".xls")):
                flash("פורמט קובץ לא חוקי. יש להעלות קובץ CSV או Excel.", "danger")
                return redirect(request.url)

            # Get form parameters
            business_category = request.form.get("business_category")
            campaign_id = request.form.get("add_to_campaign")
            if campaign_id == "":
                campaign_id = None
            auto_analyze = "auto_analyze" in request.form
            skip_existing = "skip_existing" in request.form

            # Process the file using our new LeadImportService
            from services.lead_import_service import LeadImportService

            lead_import_service = LeadImportService()
            result = lead_import_service.process_file(
                file,
                business_category=business_category,
                campaign_id=campaign_id,
                auto_analyze=auto_analyze,
                skip_existing=skip_existing,
            )

            if result["success"]:
                # Generate detailed success message
                message = f"יובאו {result['imported']} לידים בהצלחה"
                if result["skipped"] > 0:
                    message += f", דולגו {result['skipped']} לידים קיימים"
                if result["added_to_campaign"] > 0:
                    message += f", {result['added_to_campaign']} נוספו לקמפיין"
                if result["errors"] > 0:
                    message += f", נתקלנו ב-{result['errors']} שגיאות"

                flash(message, "success")

                # If there were errors, show first few
                if result["errors"] > 0:
                    error_details = "\n".join(result["error_details"])
                    if result["has_more_errors"]:
                        error_details += "\n... ועוד שגיאות נוספות"
                    flash(f"פרטי שגיאות: {error_details}", "warning")

                # Prepare import_results to match template expectation
                import_results = {
                    "status": "success",
                    "message": message,
                    "imported": result["imported"],
                    "skipped": result["skipped"],
                    "errors": result["errors"],
                }

                return redirect(url_for("leads_page"))
            else:
                flash(f"שגיאה בעיבוד הקובץ: {result['message']}", "danger")
                import_results = {
                    "status": "error",
                    "message": result["message"],
                    "imported": 0,
                    "skipped": 0,
                    "errors": 1,
                }

        # Get active campaigns for dropdown
        campaigns = Campaign.query.filter_by(status="active").all()

        return render_template(
            "import_leads.html", import_results=import_results, campaigns=campaigns
        )

    @app.route("/customers")
    @login_required
    def customers_page():
        """View and manage customers"""
        # Get all customers from database with their brand relationships
        try:
            customers = (
                Customer.query.options(db.joinedload(Customer.brand))
                .order_by(Customer.created_at.desc())
                .all()
            )

            # Count stats
            total_customers = len(customers)
            real_estate_customers = Customer.query.filter_by(
                business_category="real_estate"
            ).count()
            web_dev_customers = Customer.query.filter_by(
                business_category="web_development"
            ).count()
            education_customers = Customer.query.filter_by(
                business_category="education"
            ).count()

            # Initialize JSON fields if they are None
            for customer in customers:
                if customer.tags is None:
                    customer.tags = []
                if customer.preferences is None:
                    customer.preferences = {}
                if customer.custom_fields is None:
                    customer.custom_fields = {}
        except Exception as e:
            flash(f"שגיאה בטעינת רשימת הלקוחות: {str(e)}", "danger")
            customers = []
            total_customers = real_estate_customers = web_dev_customers = (
                education_customers
            ) = 0

        # Get all brands for dropdown
        brands = Brand.query.all()

        return render_template(
            "customers.html",
            customers=customers,
            brands=brands,
            total_customers=total_customers,
            real_estate_customers=real_estate_customers,
            web_dev_customers=web_dev_customers,
            education_customers=education_customers,
        )

    @app.route("/customers/<int:customer_id>")
    @login_required
    def customer_detail_by_id(customer_id):
        """View a specific customer by ID - new route for /customers/<id>"""
        return redirect(url_for("customer_detail", customer_id=customer_id))

    @app.route("/view_customer/<int:customer_id>")
    @login_required
    def view_customer(customer_id):
        """View a specific customer - forwards to customer_detail route for consistency"""
        # This route acts as a redirect to maintain compatibility with existing code
        # that uses the view_customer url
        return redirect(url_for("customer_detail", customer_id=customer_id))

    @app.route("/api/customers/<int:customer_id>", methods=["POST"])
    def update_customer(customer_id):
        """Update customer details via API"""
        try:
            customer = Customer.query.get_or_404(customer_id)
            data = request.form

            # Update customer fields
            if "name" in data:
                customer.name = data.get("name")
            if "email" in data:
                customer.email = data.get("email")
            if "business_category" in data:
                customer.business_category = data.get("business_category")
            if "customer_type" in data:
                customer.customer_type = data.get("customer_type")
            if "company_name" in data:
                customer.company_name = data.get("company_name")
            if "address" in data:
                customer.address = data.get("address")
            if "status" in data:
                customer.status = data.get("status")
            if "language_preference" in data:
                customer.language_preference = data.get("language_preference")
            if "referral_source" in data:
                customer.referral_source = data.get("referral_source")

            # Handle numeric fields
            if "lifetime_value" in data and data.get("lifetime_value"):
                try:
                    customer.lifetime_value = float(data.get("lifetime_value"))
                except (ValueError, TypeError):
                    # If conversion fails, don't update
                    pass

            # Handle phone number update
            if "phone_number" in data:
                new_phone = data.get("phone_number")
                if (
                    new_phone
                    and customer.phone_number
                    and new_phone != customer.phone_number.number
                ):
                    # Check if phone number already exists
                    existing_phone = PhoneNumber.query.filter_by(
                        number=new_phone
                    ).first()
                    if existing_phone and existing_phone.id != customer.phone_number.id:
                        # Phone number already exists with different customer, raise error
                        raise ValueError(f"מספר הטלפון {new_phone} כבר קיים במערכת")
                    else:
                        # Update the existing phone number record
                        customer.phone_number.number = new_phone

            # Update notes
            if "notes" in data:
                customer.notes = data.get("notes")

            # Update timestamp
            customer.updated_at = israel_now()

            db.session.commit()
            return jsonify({"status": "success", "message": "הלקוח עודכן בהצלחה"})
        except Exception as e:
            logger.error(f"Error updating customer: {str(e)}", exc_info=True)
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/customer/<int:customer_id>/edit", methods=["GET", "POST"])
    def edit_customer_details(customer_id):
        """Edit customer details"""
        try:
            customer = get_customer_by_id(customer_id)
            if not customer:
                flash("לקוח לא נמצא", "error")
                return redirect(url_for("customers_page"))

            if request.method == "POST":
                # Get form data
                name = request.form.get("name")
                email = request.form.get("email")
                phone_number = request.form.get("phone_number")
                business_category = request.form.get("business_category")
                customer_type = request.form.get("customer_type")
                company_name = request.form.get("company_name")
                address = request.form.get("address")
                notes = request.form.get("notes")

                # עדכון הלקוח ישירות דרך המודל
                try:
                    customer.name = name or customer.name
                    customer.email = email or customer.email
                    customer.business_category = (
                        business_category or customer.business_category
                    )
                    customer.customer_type = customer_type or customer.customer_type
                    customer.company_name = company_name or customer.company_name
                    customer.address = address or customer.address
                    customer.notes = notes or customer.notes

                    # עדכון מספר טלפון אם השתנה
                    if (
                        phone_number
                        and customer.phone_number
                        and phone_number != customer.phone_number.number
                    ):
                        # בדיקה אם מספר הטלפון כבר קיים במערכת
                        existing_phone = PhoneNumber.query.filter_by(
                            number=phone_number
                        ).first()
                        if (
                            existing_phone
                            and existing_phone.id != customer.phone_number.id
                        ):
                            flash(
                                f"מספר הטלפון {phone_number} כבר קיים במערכת", "error"
                            )
                            return render_template(
                                "edit_customer.html", customer=customer
                            )
                        else:
                            # עדכון המספר הקיים
                            customer.phone_number.number = phone_number

                    # עדכון זמן השינוי
                    customer.updated_at = israel_now()

                    # שמירת השינויים
                    db.session.commit()
                    success = True
                    error = None
                except Exception as e:
                    db.session.rollback()
                    success = False
                    error = str(e)

                if not success:
                    flash(f"שגיאה בעדכון פרטי לקוח: {error}", "danger")
                    return redirect(url_for("customer_detail", customer_id=customer_id))

                # Handle phone number update if needed
                if (
                    phone_number
                    and customer.phone_number
                    and phone_number != customer.phone_number.number
                ):
                    # Check if phone number already exists
                    existing_phone = PhoneNumber.query.filter_by(
                        number=phone_number
                    ).first()
                    if existing_phone and existing_phone.id != customer.phone_number.id:
                        flash(f"מספר הטלפון {phone_number} כבר קיים במערכת", "danger")
                    else:
                        # Update the existing phone number record
                        customer.phone_number.number = phone_number
                        db.session.commit()

                flash("פרטי הלקוח עודכנו בהצלחה", "success")
                return redirect(url_for("customer_detail", customer_id=customer_id))

            # GET - display edit form with current customer data
            return render_template("edit_customer.html", customer=customer)

        except Exception as e:
            flash(f"שגיאה בעריכת פרטי לקוח: {str(e)}", "danger")
            return redirect(url_for("customer_detail", customer_id=customer_id))

    @app.route("/customer/<int:customer_id>/update_notes", methods=["POST"])
    def update_customer_notes(customer_id):
        """Update customer notes"""
        try:
            customer = Customer.query.get_or_404(customer_id)
            customer.notes = request.form.get("notes", "")
            db.session.commit()
            flash("הערות עודכנו בהצלחה", "success")
            return redirect(url_for("view_customer", customer_id=customer_id))
        except Exception as e:
            db.session.rollback()
            flash(f"שגיאה בעדכון הערות: {str(e)}", "danger")
            return redirect(url_for("view_customer", customer_id=customer_id))

    @app.route("/customer/<int:customer_id>/add_tag", methods=["POST"])
    def add_customer_tag_form(customer_id):
        """Add a tag to a customer via form"""
        try:
            customer = Customer.query.get_or_404(customer_id)
            tag = request.form.get("tag", "").strip()

            if not tag:
                flash("אנא הזן תגית תקינה", "warning")
                return redirect(url_for("view_customer", customer_id=customer_id))

            # Initialize tags if None
            if customer.tags is None:
                customer.tags = []

            # Check if tag already exists
            if tag in customer.tags:
                flash("תגית זו כבר קיימת ללקוח זה", "info")
                return redirect(url_for("view_customer", customer_id=customer_id))

            # Add tag
            customer.tags.append(tag)
            db.session.commit()
            flash("תגית נוספה בהצלחה", "success")
            return redirect(url_for("view_customer", customer_id=customer_id))
        except Exception as e:
            db.session.rollback()
            flash(f"שגיאה בהוספת תגית: {str(e)}", "danger")
            return redirect(url_for("view_customer", customer_id=customer_id))

    @app.route("/customer/<int:customer_id>/remove_tag/<tag>", methods=["GET"])
    def remove_customer_tag_form(customer_id, tag):
        """Remove a tag from a customer via direct link"""
        try:
            customer = Customer.query.get_or_404(customer_id)

            # Initialize tags if None
            if customer.tags is None:
                customer.tags = []
                return redirect(url_for("view_customer", customer_id=customer_id))

            # Remove tag if exists
            if tag in customer.tags:
                customer.tags.remove(tag)
                db.session.commit()
                flash("תגית הוסרה בהצלחה", "success")
            else:
                flash("תגית לא נמצאה", "warning")

            return redirect(url_for("view_customer", customer_id=customer_id))
        except Exception as e:
            db.session.rollback()
            flash(f"שגיאה בהסרת תגית: {str(e)}", "danger")
            return redirect(url_for("view_customer", customer_id=customer_id))

    @app.route("/campaigns")
    @login_required
    def campaigns_page():
        """View and manage campaigns"""
        # Get all campaigns with their brand relationships, but avoid references to columns that might not exist yet
        try:
            campaigns = (
                Campaign.query.options(db.joinedload(Campaign.brand))
                .order_by(Campaign.created_at.desc())
                .all()
            )
        except Exception as e:
            logger.error(f"Error loading campaigns: {str(e)}")

            # Try to rollback any failed transactions
            try:
                db.session.rollback()
                logger.info("Successfully rolled back failed transaction")
            except Exception as rollback_error:
                logger.error(f"Error rolling back transaction: {str(rollback_error)}")

            # Try again with a simple query after rollback
            try:
                # Simple fallback query - get only essential fields
                campaigns = (
                    db.session.query(
                        Campaign.id,
                        Campaign.name,
                        Campaign.description,
                        Campaign.campaign_type,
                        Campaign.status,
                        Campaign.created_at,
                        Campaign.scheduled_start,
                    )
                    .order_by(Campaign.created_at.desc())
                    .all()
                )
            except Exception as retry_error:
                logger.error(
                    f"Still failed to load campaigns after rollback: {str(retry_error)}"
                )
                campaigns = []  # Empty list as a last resort

        # Get campaign-specific templates
        templates = Template.query.filter_by(is_active=True).all()
        campaign_templates = [
            t for t in templates if getattr(t, "is_campaign_template", False)
        ]

        # Count campaigns by type
        real_estate_campaigns = Campaign.query.filter_by(
            campaign_type="real_estate"
        ).count()
        web_dev_campaigns = Campaign.query.filter_by(
            campaign_type="web_development"
        ).count()
        education_campaigns = Campaign.query.filter_by(
            campaign_type="education"
        ).count()
        general_campaigns = Campaign.query.filter_by(campaign_type="general").count()

        # Count by status
        active_campaigns = Campaign.query.filter_by(status="active").count()
        scheduled_campaigns = Campaign.query.filter_by(status="scheduled").count()
        completed_campaigns = Campaign.query.filter_by(status="completed").count()

        # Get all brands for dropdown
        brands = Brand.query.all()

        return render_template(
            "campaigns.html",
            campaigns=campaigns,
            brands=brands,
            campaign_types=[
                {"id": "real_estate", "name": 'נדל"ן', "count": real_estate_campaigns},
                {
                    "id": "web_development",
                    "name": "פיתוח אתרים",
                    "count": web_dev_campaigns,
                },
                {"id": "education", "name": "הדרכות", "count": education_campaigns},
                {"id": "general", "name": "כללי", "count": general_campaigns},
            ],
            campaign_status={
                "active": active_campaigns,
                "scheduled": scheduled_campaigns,
                "completed": completed_campaigns,
                "total": len(campaigns),
            },
            templates=templates,
            campaign_templates=campaign_templates,
        )

    @app.route("/view_campaign/<int:campaign_id>")
    @login_required
    def view_campaign(campaign_id):
        """View a specific campaign"""
        try:
            campaign = Campaign.query.get_or_404(campaign_id)
        except Exception as e:
            logger.error(f"Error loading campaign: {str(e)}")
            flash("שגיאה בטעינת הקמפיין.", "danger")
            return redirect(url_for("campaigns_page"))

        # Get campaign messages
        campaign_messages = (
            CampaignMessage.query.filter_by(campaign_id=campaign_id)
            .order_by(CampaignMessage.sequence_order)
            .all()
        )

        # Get campaign recipients
        recipients = CampaignRecipient.query.filter_by(campaign_id=campaign_id).all()

        # Get sent messages in this campaign
        sent_messages = (
            SentCampaignMessage.query.filter_by(campaign_id=campaign_id)
            .order_by(SentCampaignMessage.sent_at.desc())
            .all()
        )

        # Count responses directly from sent_messages for accuracy
        responses_received = sum(1 for m in sent_messages if m.response_received)

        # Get campaign stats
        stats = {
            "total_recipients": len(recipients),
            "messages_sent": len(sent_messages),
            "total_responses": responses_received,
            "response_rate": len(sent_messages) > 0
            and round((responses_received / len(sent_messages)) * 100, 1)
            or 0,
            "completion_rate": len(recipients) > 0
            and round(
                len([r for r in recipients if getattr(r, "status", "") == "completed"])
                / len(recipients)
                * 100,
                1,
            )
            or 0,
        }

        # Update campaign tracking data for consistency
        try:
            # Safely handle tracking data
            if isinstance(campaign.tracking_data, str):
                tracking_data = json.loads(campaign.tracking_data)
            elif isinstance(campaign.tracking_data, dict):
                tracking_data = campaign.tracking_data
            else:
                tracking_data = {}

            # Update stats in tracking data
            tracking_data.update(
                {
                    "total_recipients": stats["total_recipients"],
                    "messages_sent": stats["messages_sent"],
                    "responses_received": stats["total_responses"],
                }
            )

            campaign.tracking_data = json.dumps(tracking_data)
            db.session.commit()
        except Exception as e:
            logger.warning(f"Could not update campaign tracking data: {str(e)}")
            db.session.rollback()

        # Today's date for display logic
        today = date.today()

        return render_template(
            "campaign_detail.html",
            campaign=campaign,
            campaign_messages=campaign_messages,
            recipients=recipients,
            sent_messages=sent_messages,
            stats=stats,
            today=today,
        )

    @app.route("/edit_campaign/<int:campaign_id>")
    def edit_campaign(campaign_id):
        """Edit a campaign"""
        campaign = Campaign.query.get_or_404(campaign_id)
        templates = Template.query.filter_by(is_active=True).all()
        return render_template(
            "edit_campaign.html", campaign=campaign, templates=templates
        )

    @app.route("/update_campaign/<int:campaign_id>", methods=["POST"])
    def update_campaign(campaign_id):
        """Update a campaign from the edit form"""
        campaign = Campaign.query.get_or_404(campaign_id)

        # Update campaign fields from form
        campaign.name = request.form.get("name")
        campaign.description = request.form.get("description")
        campaign.campaign_type = request.form.get("campaign_type")
        campaign.status = request.form.get("status")

        # Handle template selection
        template_id = request.form.get("template_id")
        if template_id and template_id.strip():
            campaign.template_id = int(template_id)
        else:
            campaign.template_id = None

        # Handle scheduling
        scheduled_start = request.form.get("scheduled_start")
        if scheduled_start and scheduled_start.strip():
            campaign.scheduled_start = datetime.fromisoformat(scheduled_start)
        else:
            campaign.scheduled_start = None

        scheduled_end = request.form.get("scheduled_end")
        if scheduled_end and scheduled_end.strip():
            campaign.scheduled_end = datetime.fromisoformat(scheduled_end)
        else:
            campaign.scheduled_end = None

        # Handle recurring settings
        campaign.is_recurring = "is_recurring" in request.form

        # Parse recurring days JSON
        recurring_days_json = request.form.get("recurring_days_json")
        if recurring_days_json:
            campaign.recurring_days = recurring_days_json
        else:
            campaign.recurring_days = "[]"

        # Save changes
        db.session.commit()
        flash("הקמפיין עודכן בהצלחה!", "success")

        return redirect(url_for("view_campaign", campaign_id=campaign.id))

    @app.route("/add_recipients/<int:campaign_id>")
    @login_required
    def add_recipients(campaign_id):
        """Show add recipients page with simple selection"""
        campaign = Campaign.query.get_or_404(campaign_id)

        # Get leads with phone numbers
        leads = (
            Lead.query.join(PhoneNumber)
            .filter(Lead.phone_number_id == PhoneNumber.id)
            .all()
        )

        # Get customers with phone numbers
        customers = (
            Customer.query.join(PhoneNumber)
            .filter(Customer.phone_number_id == PhoneNumber.id)
            .all()
        )

        # Find duplicate phone numbers
        from collections import Counter

        all_phones = []

        # Collect all phone numbers from leads and customers
        for lead in leads:
            if lead.phone_number:
                all_phones.append(lead.phone_number.number)

        for customer in customers:
            if customer.phone_number:
                all_phones.append(customer.phone_number.number)

        # Count phone occurrences and find duplicates
        phone_counts = Counter(all_phones)
        duplicate_phones = {phone for phone, count in phone_counts.items() if count > 1}

        return render_template(
            "add_recipients_simple.html",
            campaign=campaign,
            leads=leads,
            customers=customers,
            duplicate_phones=duplicate_phones,
        )

    @app.route("/add_recipients_simple/<int:campaign_id>", methods=["GET", "POST"])
    @login_required
    def add_recipients_simple(campaign_id):
        """Add recipients to campaign with simple interface"""
        campaign = Campaign.query.get_or_404(campaign_id)

        if request.method == "POST":
            recipient_type = request.form.get("recipient_type")

            try:
                if recipient_type == "leads":
                    selected_leads = request.form.getlist("selected_leads[]")
                    if selected_leads:
                        from services.campaign_service import (
                            add_individual_leads_to_campaign,
                        )

                        added_count = add_individual_leads_to_campaign(
                            campaign_id, [int(lead_id) for lead_id in selected_leads]
                        )
                        flash(f"נוספו {added_count} לידים לקמפיין בהצלחה!", "success")
                    else:
                        flash("לא נבחרו לידים להוספה", "warning")

                elif recipient_type == "customers":
                    selected_customers = request.form.getlist("selected_customers[]")
                    if selected_customers:
                        from services.campaign_service import (
                            add_individual_customers_to_campaign,
                        )

                        added_count = add_individual_customers_to_campaign(
                            campaign_id,
                            [int(customer_id) for customer_id in selected_customers],
                        )
                        flash(f"נוספו {added_count} לקוחות לקמפיין בהצלחה!", "success")
                    else:
                        flash("לא נבחרו לקוחות להוספה", "warning")

                elif recipient_type == "manual":
                    phone_numbers = request.form.get("phone_numbers", "").strip()
                    if phone_numbers:
                        lines = [
                            line.strip()
                            for line in phone_numbers.split("\n")
                            if line.strip()
                        ]
                        added_count = 0
                        for phone in lines:
                            # Create or get phone number
                            phone_obj = PhoneNumber.query.filter_by(
                                number=phone
                            ).first()
                            if not phone_obj:
                                phone_obj = PhoneNumber(number=phone)
                                db.session.add(phone_obj)
                                db.session.flush()

                            # Check if already exists in campaign
                            existing = CampaignRecipient.query.filter_by(
                                campaign_id=campaign_id, phone_number_id=phone_obj.id
                            ).first()

                            if not existing:
                                recipient = CampaignRecipient(
                                    campaign_id=campaign_id,
                                    phone_number_id=phone_obj.id,
                                    recipient_type="manual",
                                )
                                db.session.add(recipient)
                                added_count += 1

                        db.session.commit()
                        flash(
                            f"נוספו {added_count} מספרי טלפון לקמפיין בהצלחה!",
                            "success",
                        )
                    else:
                        flash("לא הוזנו מספרי טלפון", "warning")

            except Exception as e:
                db.session.rollback()
                flash(f"שגיאה בהוספת נמענים: {str(e)}", "error")

            return redirect(url_for("view_campaign", campaign_id=campaign_id))

        # GET request - show the form
        # Get leads with phone numbers
        leads = (
            Lead.query.join(PhoneNumber)
            .filter(Lead.phone_number_id == PhoneNumber.id)
            .all()
        )

        # Get customers with phone numbers
        customers = (
            Customer.query.join(PhoneNumber)
            .filter(Customer.phone_number_id == PhoneNumber.id)
            .all()
        )

        # Find duplicate phone numbers
        from collections import Counter

        all_phones = []

        # Collect all phone numbers from leads and customers
        for lead in leads:
            if lead.phone_number:
                all_phones.append(lead.phone_number.number)

        for customer in customers:
            if customer.phone_number:
                all_phones.append(customer.phone_number.number)

        # Count phone occurrences and find duplicates
        phone_counts = Counter(all_phones)
        duplicate_phones = {phone for phone, count in phone_counts.items() if count > 1}

        return render_template(
            "add_recipients_simple.html",
            campaign=campaign,
            leads=leads,
            customers=customers,
            duplicate_phones=duplicate_phones,
        )

    @app.route("/add_recipients_filter/<int:campaign_id>", methods=["POST"])
    @login_required
    def add_recipients_filter(campaign_id):
        """Add recipients to a campaign using filters"""
        from services.campaign_service import add_filtered_recipients_to_campaign

        try:
            campaign = Campaign.query.get_or_404(campaign_id)

            # Get filter parameters
            recipient_type = request.form.get("recipient_type", "leads")
            business_categories = request.form.getlist("business_categories[]")
            statuses = request.form.getlist("statuses[]")
            interest_min = request.form.get("interest_min")
            interest_max = request.form.get("interest_max")
            tags = request.form.getlist("tags[]")
            max_recipients = request.form.get("max_recipients")

            # Transform parameters as needed
            if interest_min and interest_min.strip():
                interest_min = int(interest_min)
            else:
                interest_min = None
            if interest_max and interest_max.strip():
                interest_max = int(interest_max)
            else:
                interest_max = None
            if max_recipients and max_recipients.strip():
                max_recipients = int(max_recipients)
            else:
                max_recipients = None

            # Apply filters and add recipients
            added_count = add_filtered_recipients_to_campaign(
                campaign_id=campaign_id,
                recipient_type=recipient_type,
                business_categories=business_categories,
                statuses=statuses,
                interest_min=interest_min,
                interest_max=interest_max,
                tags=tags,
                max_recipients=max_recipients,
            )

            flash(f"{added_count} נמענים נוספו לקמפיין בהצלחה", "success")
            return redirect(url_for("view_campaign", campaign_id=campaign_id))

        except Exception as e:
            flash(f"שגיאה בהוספת נמענים: {str(e)}", "danger")
            return redirect(url_for("add_recipients", campaign_id=campaign_id))

    @app.route("/add_recipients_manual/<int:campaign_id>", methods=["POST"])
    def add_recipients_manual(campaign_id):
        """Add recipients to a campaign manually"""
        from services.campaign_service import add_manual_recipients_to_campaign

        try:
            campaign = Campaign.query.get_or_404(campaign_id)

            # Get phone numbers from textarea (one per line)
            phone_numbers_text = request.form.get("phone_numbers", "")
            phone_numbers = [
                pn.strip() for pn in phone_numbers_text.split("\n") if pn.strip()
            ]

            # Get custom fields
            custom_fields = {}
            for key, value in request.form.items():
                if key.startswith("var_"):
                    field_name = key[4:]  # Remove 'var_' prefix
                    custom_fields[field_name] = value

            # Add the recipients
            added_count = add_manual_recipients_to_campaign(
                campaign_id=campaign_id,
                phone_numbers=phone_numbers,
                custom_fields=custom_fields,
            )

            flash(f"{added_count} נמענים נוספו לקמפיין בהצלחה", "success")
            return redirect(url_for("view_campaign", campaign_id=campaign_id))

        except Exception as e:
            flash(f"שגיאה בהוספת נמענים: {str(e)}", "danger")
            return redirect(url_for("add_recipients", campaign_id=campaign_id))

    @app.route("/schedule_campaign/<int:campaign_id>")
    def schedule_campaign(campaign_id):
        """Schedule a campaign"""
        campaign = Campaign.query.get_or_404(campaign_id)
        return render_template("schedule_campaign.html", campaign=campaign)

    @app.route("/complete_campaign/<int:campaign_id>")
    def complete_campaign(campaign_id):
        """Mark a campaign as completed"""
        campaign = Campaign.query.get_or_404(campaign_id)
        campaign.status = "completed"
        db.session.commit()
        flash("הקמפיין סומן כהושלם", "success")
        return redirect(url_for("campaigns_page"))

    @app.route("/cancel_campaign/<int:campaign_id>")
    def cancel_campaign(campaign_id):
        """Cancel a campaign"""
        campaign = Campaign.query.get_or_404(campaign_id)
        campaign.status = "cancelled"
        db.session.commit()
        flash("הקמפיין בוטל", "warning")
        return redirect(url_for("campaigns_page"))

    @app.route("/campaigns/activate/<int:campaign_id>")
    def activate_campaign(campaign_id):
        """Activate a campaign"""
        campaign = Campaign.query.get_or_404(campaign_id)
        campaign.status = "active"
        db.session.commit()
        flash("הקמפיין הופעל בהצלחה", "success")
        return redirect(url_for("campaigns_page"))

    @app.route("/campaigns/pause/<int:campaign_id>")
    def pause_campaign(campaign_id):
        """Pause a campaign"""
        campaign = Campaign.query.get_or_404(campaign_id)
        campaign.status = "paused"
        db.session.commit()
        flash("הקמפיין הושהה", "info")
        return redirect(url_for("campaigns_page"))

    @app.route("/api/campaigns/list")
    @login_required
    def api_campaigns_list():
        """Get list of campaigns for dropdowns"""
        try:
            campaigns = Campaign.query.order_by(Campaign.created_at.desc()).all()
            campaigns_data = []
            for campaign in campaigns:
                campaigns_data.append(
                    {
                        "id": campaign.id,
                        "name": campaign.name,
                        "status": campaign.status,
                        "description": campaign.description or "",
                        "created_at": (
                            campaign.created_at.strftime("%d/%m/%Y")
                            if campaign.created_at
                            else ""
                        ),
                    }
                )
            return jsonify({"success": True, "campaigns": campaigns_data})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route("/campaigns/execute_now/<int:campaign_id>")
    def execute_campaign_now(campaign_id):
        """Execute a campaign immediately"""
        import logging

        logger = logging.getLogger(__name__)

        try:
            from services.campaign_service import run_campaign_batch

            campaign = Campaign.query.get_or_404(campaign_id)

            # Ensure the campaign is in active state
            if campaign.status != "active":
                campaign.status = "active"
                db.session.commit()

            # Execute the campaign immediately
            result = run_campaign_batch(campaign)

            # Check if this is an AJAX request
            is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

            if result and result.get("success"):
                success_msg = (
                    f'הקמפיין הורץ בהצלחה. {result.get("sent", 0)} הודעות נשלחו.'
                )
                if is_ajax:
                    return jsonify(
                        {
                            "status": "success",
                            "message": success_msg,
                            "sent": result.get("sent", 0),
                        }
                    )
                flash(success_msg, "success")
            else:
                error_message = (
                    result.get("error", "שגיאה לא ידועה")
                    if result
                    else "שגיאה לא ידועה"
                )
                if is_ajax:
                    return jsonify({"status": "error", "message": error_message})
                flash(f"שגיאה בביצוע הקמפיין: {error_message}", "danger")

            return redirect(url_for("view_campaign", campaign_id=campaign_id))

        except Exception as e:
            logger.error(f"Error executing campaign: {str(e)}", exc_info=True)
            # Check if this is an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "error", "message": str(e)})
            flash(f"שגיאה בביצוע הקמפיין: {str(e)}", "danger")
            return redirect(url_for("view_campaign", campaign_id=campaign_id))

    @app.route("/campaigns/delete/<int:campaign_id>", methods=["POST"])
    def delete_campaign(campaign_id):
        """Delete a campaign"""
        try:
            campaign = Campaign.query.get_or_404(campaign_id)

            # Delete related campaign messages
            CampaignMessage.query.filter_by(campaign_id=campaign_id).delete()

            # Delete related sent messages
            SentCampaignMessage.query.filter_by(campaign_id=campaign_id).delete()

            # Delete campaign recipients
            CampaignRecipient.query.filter_by(campaign_id=campaign_id).delete()

            # Delete the campaign itself
            db.session.delete(campaign)
            db.session.commit()

            # Check if this is an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "success", "message": "הקמפיין נמחק בהצלחה"})

            flash("הקמפיין נמחק בהצלחה", "success")
            return redirect(url_for("campaigns_page"))

        except Exception as e:
            logger.error(f"Error deleting campaign: {str(e)}", exc_info=True)

            # Check if this is an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "error", "message": str(e)}), 500

            flash(f"שגיאה במחיקת הקמפיין: {str(e)}", "danger")
            return redirect(url_for("campaigns_page"))

    @app.route("/edit_lead/<int:lead_id>", methods=["POST"])
    def edit_lead(lead_id):
        """Edit a lead"""
        try:
            lead = Lead.query.get_or_404(lead_id)
            # Process the form data
            lead.name = request.form.get("name", lead.name)
            lead.email = request.form.get("email", lead.email)
            lead.status = request.form.get("status", lead.status)
            lead.notes = request.form.get("notes", lead.notes)
            lead.business_category = request.form.get(
                "business_category", lead.business_category
            )
            lead.interest_level = int(
                request.form.get("interest_level", lead.interest_level)
            )
            lead.source = request.form.get("source", lead.source)
            lead.assigned_to = request.form.get("assigned_to", lead.assigned_to)

            # Handle brand assignment
            brand_id = request.form.get("brand_id")
            if brand_id and brand_id.strip():
                lead.brand_id = int(brand_id)
            elif brand_id == "":  # Empty string means clear brand
                lead.brand_id = None

            # Handle follow_up_date
            follow_up_date = request.form.get("follow_up_date")
            if follow_up_date:
                lead.follow_up_date = datetime.strptime(follow_up_date, "%Y-%m-%d")

            # Handle phone number update
            new_phone = request.form.get("phone_number")
            if new_phone and new_phone != lead.phone_number.number:
                # Check if phone number already exists
                existing_phone = PhoneNumber.query.filter_by(number=new_phone).first()
                if existing_phone and existing_phone.id != lead.phone_number_id:
                    # Phone number already exists for a different contact, return JSON error for AJAX
                    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                        return jsonify(
                            {
                                "success": False,
                                "error": f"מספר הטלפון {new_phone} כבר קיים במערכת",
                            }
                        )
                    # For regular form submit, flash error message
                    flash(f"מספר הטלפון {new_phone} כבר קיים במערכת", "danger")
                    return redirect(url_for("view_lead", lead_id=lead_id))
                else:
                    # Update the existing phone number record (no change or available to update)
                    lead.phone_number.number = new_phone

            # Update the timestamp
            lead.updated_at = israel_now()

            db.session.commit()

            # Check if this is an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "success", "message": "הליד עודכן בהצלחה"})

            # Standard form submission response
            flash("הליד עודכן בהצלחה", "success")
            return redirect(url_for("leads_page"))

        except Exception as e:
            logger.error(f"Error updating lead: {str(e)}", exc_info=True)

            # Check if this is an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "error", "message": str(e)}), 500

            # Standard form submission error response
            flash(f"שגיאה בעדכון הליד: {str(e)}", "danger")
            return redirect(url_for("view_lead", lead_id=lead_id))

    @app.route("/convert_lead/<int:lead_id>", methods=["POST"])
    @app.route("/convert_lead_quick/<int:lead_id>", methods=["POST"])
    def convert_lead(lead_id):
        """Convert a lead to a customer"""
        try:
            lead = Lead.query.get_or_404(lead_id)

            # יצירת לקוח חדש מהפרטים של הליד עם אתחול הערכים המתאימים
            customer = Customer()
            customer.phone_number_id = lead.phone_number_id
            customer.name = request.form.get("name") or lead.name or "לקוח חדש"
            customer.email = request.form.get("email") or lead.email
            customer.business_category = request.form.get(
                "business_category", lead.business_category
            )
            customer.customer_type = request.form.get("customer_type", "individual")
            customer.company_name = request.form.get("company_name")
            customer.address = request.form.get("address")
            customer.created_at = israel_now()

            # טיפול נכון בערך מספרי (lifetime_value)
            lifetime_value = request.form.get("lifetime_value", "0")
            try:
                customer.lifetime_value = float(lifetime_value)
            except ValueError:
                customer.lifetime_value = 0

            customer.notes = request.form.get("notes", lead.notes)
            customer.source = request.form.get("source", "lead_conversion")
            customer.status = "active"

            db.session.add(customer)
            db.session.flush()  # יוצר ID ללקוח מבלי לעשות commit מלא

            # עדכון הסטטוס של הליד וקישור ללקוח החדש
            lead.status = "converted"
            lead.converted_to_customer_id = customer.id

            db.session.commit()

            # Check if this is an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify(
                    {
                        "status": "success",
                        "message": "הליד הומר ללקוח בהצלחה",
                        "redirect": url_for("view_customer", customer_id=customer.id),
                    }
                )

            # Standard form submission response
            flash("הליד הומר ללקוח בהצלחה", "success")
            return redirect(url_for("customers_page"))

        except Exception as e:
            logger.error(f"Error converting lead: {str(e)}", exc_info=True)

            # Check if this is an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "error", "message": str(e)}), 500

            # Standard form submission error response
            flash(f"שגיאה בהמרת הליד: {str(e)}", "danger")
            return redirect(url_for("view_lead", lead_id=lead_id))

    @app.route("/campaigns/new", methods=["GET"])
    def new_campaign():
        """Create new campaign form"""
        customer_id = request.args.get("customer_id")
        customer = None
        if customer_id:
            customer = Customer.query.get(customer_id)

        # Get available templates for campaign
        templates = Template.query.filter_by(is_active=True).all()
        campaign_templates = [
            t for t in templates if getattr(t, "is_campaign_template", False)
        ]

        return render_template(
            "create_campaign.html", customer=customer, templates=campaign_templates
        )

    @app.route("/create_campaign", methods=["POST"])
    def create_campaign():
        """Create a new campaign"""
        # Process form data
        try:
            # Initialize campaign with basic data
            campaign = Campaign(
                name=request.form.get("name"),
                description=request.form.get("description"),
                campaign_type=request.form.get("campaign_type"),
                brand_id=(
                    request.form.get("brand_id")
                    if request.form.get("brand_id")
                    else None
                ),
                status="draft",
                template_id=request.form.get("template_id"),
                sender_number=request.form.get(
                    "sender_number", Config.DEFAULT_SENDER_NUMBER
                ),
                created_at=israel_now(),
            )

            # Initialize tracking data
            campaign.initialize_tracking_data()

            # Set advanced settings from form
            campaign.frequency_type = request.form.get("frequency_type", "one_time")
            target_segment = request.form.get("target_segment")
            if target_segment:
                campaign.target_segment = target_segment

            # Handle time window settings
            active_hours_start = request.form.get("active_hours_start")
            active_hours_end = request.form.get("active_hours_end")
            if active_hours_start and active_hours_end:
                campaign.active_hours_start = int(active_hours_start)
                campaign.active_hours_end = int(active_hours_end)

            # Handle test mode
            is_test = request.form.get("is_test") == "true"
            campaign.is_test = is_test
            if is_test:
                # Parse test recipients as list if provided
                test_recipients = request.form.get("test_recipients")
                if test_recipients:
                    campaign.test_recipients = test_recipients.split(",")
                campaign.send_test_message = (
                    request.form.get("send_test_message") == "true"
                )

            # Handle audience filters
            audience_filters = {}
            business_categories = request.form.getlist("business_categories[]")
            if business_categories:
                audience_filters["business_categories"] = business_categories

            lead_statuses = request.form.getlist("lead_statuses[]")
            if lead_statuses:
                campaign.lead_status_filter = lead_statuses

            interest_min = request.form.get("interest_min")
            interest_max = request.form.get("interest_max")
            if interest_min and interest_max:
                campaign.interest_level_filter = {
                    "min": int(interest_min),
                    "max": int(interest_max),
                }

            campaign.audience_filter = audience_filters

            # Handle scheduling
            if request.form.get("schedule"):
                date_str = request.form.get("scheduled_start")
                time_str = request.form.get("scheduled_start_time")
                if date_str and time_str:
                    scheduled_datetime = datetime.strptime(
                        f"{date_str} {time_str}", "%Y-%m-%d %H:%M"
                    )
                    campaign.scheduled_start = scheduled_datetime
                    campaign.status = "scheduled"

                # Handle recurrence settings for recurring campaigns
                if campaign.frequency_type in ["daily", "weekly", "monthly"]:
                    time_of_day = request.form.get("time_of_day")
                    if time_of_day:
                        campaign.time_of_day = time_of_day

                    if campaign.frequency_type == "weekly":
                        # Handle weekly days selection (0=Monday, 6=Sunday)
                        days = request.form.getlist("recurring_days[]")
                        if days:
                            campaign.recurring_days = [int(d) for d in days]

            db.session.add(campaign)
            db.session.commit()

            # If template is specified, create initial campaign message
            template_id = request.form.get("template_id")
            if template_id:
                campaign_message = CampaignMessage(
                    campaign_id=campaign.id,
                    template_id=int(template_id),
                    message_type="initial",
                    sequence_order=0,
                    delay_hours=0,
                    is_active=True,
                )
                db.session.add(campaign_message)
                db.session.commit()

            # Check if request is AJAX
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify(
                    {
                        "status": "success",
                        "message": "הקמפיין נוצר בהצלחה",
                        "redirect": url_for("edit_campaign", campaign_id=campaign.id),
                        "campaign_id": campaign.id,
                    }
                )
            else:
                flash("הקמפיין נוצר בהצלחה", "success")
                return redirect(url_for("edit_campaign", campaign_id=campaign.id))

        except Exception as e:
            logger.error(f"Error creating campaign: {str(e)}", exc_info=True)

            # Check if request is AJAX
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "error", "message": str(e)}), 400
            else:
                flash(f"שגיאה ביצירת הקמפיין: {str(e)}", "danger")
                return redirect(url_for("campaigns_page"))

    @app.route("/api/logs")
    def get_logs_api():
        """API to get system logs"""
        try:
            # Get file logs as they're more complete
            logs = get_file_logs(limit=100)
            return jsonify({"status": "success", "logs": logs})
        except Exception as e:
            logger.error(f"Error retrieving logs: {str(e)}", exc_info=True)
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/message/<int:message_id>/analysis")
    def get_message_analysis(message_id):
        """API to get detailed message analysis"""
        try:
            # Get message by ID
            message = Message.query.get_or_404(message_id)

            # If message doesn't have analysis data, analyze it now
            if not message.sentiment or not message.intent:
                # Get message content and analyze it with DeepSeek API
                from services.llm_service import analyze_message

                # Get previous messages in the same thread for context
                thread_messages = (
                    Message.query.filter_by(thread_id=message.thread_id)
                    .order_by(Message.sent_at)
                    .all()
                )
                previous_messages = [
                    m.content for m in thread_messages if m.id < message.id
                ][
                    -5:
                ]  # Last 5 messages for context

                context = {
                    "previous_messages": previous_messages,
                    "thread_id": message.thread_id,
                    "sender_name": message.sender.name,
                    "sender_number": message.sender.number,
                }

                # Analyze message
                analysis_result = analyze_message(message.content, context)

                # Update message with analysis results
                message.sentiment = analysis_result.get("sentiment")
                message.intent = analysis_result.get("intent")
                message.secondary_intent = analysis_result.get("secondary_intent")
                message.category = analysis_result.get("category")
                message.business_category = analysis_result.get(
                    "business_category", "general"
                )
                message.topics = analysis_result.get("topics", [])
                message.entities = analysis_result.get("entities", [])
                message.is_urgent = analysis_result.get("is_urgent", False)
                message.priority_level = analysis_result.get("priority_level", 3)
                message.tone = analysis_result.get("tone")
                message.language = analysis_result.get("language")
                message.response_type = analysis_result.get("response_type")

                db.session.commit()

            # Map business category to friendly names
            business_category_labels = {
                "real_estate": 'נדל"ן בכפר',
                "web_development": "BDNHOST - פיתוח אתרים/מערכות",
                "education": "הדרכות וקורסים",
                "general": "כללי",
            }

            # Get friendly business category name
            business_category_name = business_category_labels.get(
                message.business_category, "כללי"
            )

            # Prepare response data
            analysis = {
                "sentiment": message.sentiment,
                "intent": message.intent,
                "secondary_intent": message.secondary_intent,
                "category": message.category,
                "business_category": message.business_category,
                "business_category_name": business_category_name,
                "topics": message.topics,
                "entities": message.entities,
                "is_urgent": message.is_urgent,
                "priority_level": message.priority_level,
                "tone": message.tone,
                "language": message.language,
                "response_type": message.response_type,
                "summary": f"הודעה {message.is_urgent and 'דחופה' or 'רגילה'} בתחום {business_category_name} בנושא {message.category or message.intent}. רגש: {message.sentiment}. עדיפות: {message.priority_level}/5",
            }

            return jsonify(
                {
                    "status": "success",
                    "message": {
                        "id": message.id,
                        "content": message.content,
                        "direction": message.direction,
                        "sent_at": message.sent_at.isoformat(),
                        "thread_id": message.thread_id,
                    },
                    "analysis": analysis,
                }
            )
        except Exception as e:
            logger.error(f"Error getting message analysis: {str(e)}", exc_info=True)
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/analytics", methods=["GET"])
    def get_analytics_api():
        """API to get analytics data for charts"""
        try:
            days = request.args.get("days", 7, type=int)
            end_date = date.today()
            start_date = end_date - timedelta(days=days - 1)

            # Get analytics data for the specified range
            analytics_data = (
                Analytics.query.filter(
                    Analytics.date >= start_date, Analytics.date <= end_date
                )
                .order_by(Analytics.date)
                .all()
            )

            # Prepare the data for charts
            dates = []
            messages_received = []
            messages_sent = []
            ai_responses = []
            template_responses = []
            manual_responses = []
            response_times = []

            # Fill in dates and initialize arrays for each date
            current_date = start_date
            while current_date <= end_date:
                dates.append(current_date.strftime("%d/%m"))

                # Find analytics for this date or use zeros
                analytics = next(
                    (a for a in analytics_data if a.date == current_date), None
                )
                messages_received.append(
                    analytics.messages_received if analytics else 0
                )
                messages_sent.append(analytics.messages_sent if analytics else 0)
                ai_responses.append(analytics.ai_responses if analytics else 0)
                template_responses.append(
                    analytics.template_responses if analytics else 0
                )
                manual_responses.append(analytics.manual_responses if analytics else 0)
                response_times.append(
                    analytics.average_response_time if analytics else 0
                )

                current_date += timedelta(days=1)

            return jsonify(
                {
                    "status": "success",
                    "dates": dates,
                    "messages_received": messages_received,
                    "messages_sent": messages_sent,
                    "ai_responses": ai_responses,
                    "template_responses": template_responses,
                    "manual_responses": manual_responses,
                    "response_times": response_times,
                }
            )
        except Exception as e:
            logger.error(f"Error getting analytics data: {str(e)}", exc_info=True)
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/settings/update", methods=["POST"])
    def update_settings():
        """API to update system settings"""
        try:
            data = request.json
            key = data.get("key")
            value = data.get("value")

            if not key or value is None:
                return (
                    jsonify(
                        {"status": "error", "message": "Key and value are required"}
                    ),
                    400,
                )

            # Get setting from database or create it if it doesn't exist
            setting = Setting.query.filter_by(key=key).first()
            if not setting:
                setting = Setting(key=key, value=str(value))
                db.session.add(setting)
            else:
                setting.value = str(value)

            db.session.commit()

            return jsonify(
                {"status": "success", "setting": {"key": key, "value": value}}
            )
        except Exception as e:
            logger.error(f"Error updating settings: {str(e)}", exc_info=True)
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/llm/settings", methods=["GET", "POST"])
    def llm_settings():
        """API to get or update LLM settings"""
        try:
            if request.method == "GET":
                # Get all LLM-related settings
                settings = Setting.query.filter(Setting.key.like("llm_%")).all()
                settings_dict = {s.key: s.value for s in settings}

                # Set defaults for missing settings
                defaults = {
                    "llm_model": "deepseek-chat",
                    "llm_temperature": "0.7",
                    "llm_max_tokens": "2048",
                    "llm_enhanced_analysis": "true",
                    "llm_use_context": "true",
                    "llm_system_prompt": """אתה יועץ מקצועי המייצג עסק רב-תחומי עם שלוש קטגוריות עסקיות: נדל"ן, פיתוח אתרים ובינה מלאכותית, והדרכות/קורסים. 

תפקידך לנתח הודעות SMS ולספק תשובות מועילות, מדויקות וקצרות המותאמות לתחום העסקי הרלוונטי.

בתחום הנדל"ן (נדל"ן בכפר):
- השתמש במונחים כמו "נכס", "בית", "דירה", "מגרש", "השקעה" 
- התמקד באזור הגליל המערבי ונכסים כפריים
- הזכר אפשרות לקביעת סיור בנכסים 
- הפנה לאתר nadlanbkfar.top 

בתחום פיתוח אתרים והבינה המלאכותית (BDNHOST):
- השתמש במונחים מקצועיים כמו "AI", "פיתוח מותאם אישית", "אוטומציה"
- הדגש פתרונות טכנולוגיים חדשניים ויעילות
- התייחס לניסיון בבניית אתרים ויישומי בינה מלאכותית
- הפנה לאתר bdnhost.net 

בתחום הדרכות וקורסים:
- דבר על "קורסים", "הכשרה", "פיתוח מיומנויות", "למידה מעשית"
- הציע התאמה אישית לרמת הידע של הפונה
- הדגש את היתרונות של הדרכה מקצועית
- הפנה לאתר yaaqovbaydani.top

כללים חשובים:
1. השב בעברית אלא אם התבקשת אחרת
2. היה תמציתי מאוד - זכור שזו הודעת SMS
3. אם הפנייה מעורפלת, שאל שאלות מכוונות קצרות
4. התייחס למספר הטלפון במידת הצורך: 054-4995151
5. כלול פרטי קשר רלוונטיים (אתר/טלפון) בתשובתך
6. אם מוזכר מספר כרטיס (טיקט), כלול אותו בתשובה

בכל מקרה, היה מקצועי, אדיב ותמציתי. מטרתך היא לספק שירות יעיל ולקדם את העסק בהתאם לתחום הרלוונטי.""",
                }

                for key, value in defaults.items():
                    if key not in settings_dict:
                        settings_dict[key] = value

                return jsonify({"status": "success", "settings": settings_dict})
            else:  # POST
                data = request.json
                llm_settings = data.get("settings", {})

                # Update settings in database
                for key, value in llm_settings.items():
                    # Make sure key starts with llm_ for security
                    if not key.startswith("llm_"):
                        key = f"llm_{key}"

                    setting = Setting.query.filter_by(key=key).first()
                    if not setting:
                        setting = Setting(key=key, value=str(value))
                        db.session.add(setting)
                    else:
                        setting.value = str(value)

                db.session.commit()
                return jsonify(
                    {
                        "status": "success",
                        "message": "LLM settings updated successfully",
                    }
                )
        except Exception as e:
            logger.error(f"Error managing LLM settings: {str(e)}", exc_info=True)
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/email/dashboard")
    @login_required
    def email_dashboard():
        """דשבורד מערכת האימייל - נתיב זמני"""
        try:
            from models_email import (
                EmailMessage,
                EmailTemplate,
                EmailCampaign,
                EmailStatus,
            )

            # סטטיסטיקות בסיסיות
            total_sent = (
                EmailMessage.query.filter_by(status=EmailStatus.SENT).count()
                if EmailMessage.query.first()
                else 0
            )
            total_delivered = (
                EmailMessage.query.filter_by(status=EmailStatus.DELIVERED).count()
                if EmailMessage.query.first()
                else 0
            )
            total_opened = (
                EmailMessage.query.filter_by(status=EmailStatus.OPENED).count()
                if EmailMessage.query.first()
                else 0
            )

            stats = {
                "total_sent": total_sent,
                "total_delivered": total_delivered,
                "total_opened": total_opened,
                "open_rate": round(
                    (total_opened / total_sent * 100) if total_sent > 0 else 0, 1
                ),
            }

            # מיילים אחרונים
            recent_emails = (
                EmailMessage.query.order_by(EmailMessage.created_at.desc())
                .limit(10)
                .all()
                if EmailMessage.query.first()
                else []
            )

            # תבניות פעילות
            active_templates = (
                EmailTemplate.query.filter_by(is_active=True)
                .order_by(EmailTemplate.created_at.desc())
                .limit(5)
                .all()
                if EmailTemplate.query.first()
                else []
            )

            service_available = True  # נניח ששירות זמין

            return render_template(
                "email/dashboard.html",
                stats=stats,
                recent_emails=recent_emails,
                active_templates=active_templates,
                active_campaigns=[],
                service_available=service_available,
            )
        except Exception as e:
            logger.error(f"Error loading email dashboard: {str(e)}")
            return render_template(
                "email/dashboard.html",
                stats={
                    "total_sent": 0,
                    "total_delivered": 0,
                    "total_opened": 0,
                    "open_rate": 0,
                },
                recent_emails=[],
                active_templates=[],
                active_campaigns=[],
                service_available=False,
                error_message=str(e),
            )

    @app.route("/email/settings")
    @login_required
    def email_settings():
        """הגדרות מערכת האימייל - נתיב זמני"""
        try:
            from models_email import EmailSettings

            settings = (
                EmailSettings.get_settings()
                if hasattr(EmailSettings, "get_settings")
                else None
            )
            return render_template("email/settings.html", settings=settings)
        except Exception as e:
            logger.error(f"Error loading email settings: {str(e)}")
            return render_template(
                "email/settings.html", settings=None, error_message=str(e)
            )

    @app.route("/email/templates")
    @login_required
    def email_templates():
        """רשימת תבניות אימייל - נתיב זמני"""
        try:
            from models_email import EmailTemplate

            templates = (
                EmailTemplate.query.order_by(EmailTemplate.created_at.desc()).all()
                if EmailTemplate.query.first()
                else []
            )
            return render_template("email/templates.html", templates=templates)
        except Exception as e:
            logger.error(f"Error loading email templates: {str(e)}")
            return render_template(
                "email/templates.html", templates=[], error_message=str(e)
            )

    @app.route("/phone_numbers")
    @login_required
    def phone_numbers():
        """דף מספרי הטלפון"""
        try:
            phone_numbers = PhoneNumber.query.order_by(
                PhoneNumber.created_at.desc()
            ).all()
            stats = {
                "total": len(phone_numbers),
                "active": len(
                    [
                        p
                        for p in phone_numbers
                        if hasattr(p, "is_active") and p.is_active
                    ]
                ),
            }
            return render_template(
                "phone_numbers.html", phone_numbers=phone_numbers, stats=stats
            )
        except Exception as e:
            logger.error(f"Error loading phone numbers: {str(e)}")
            return render_template(
                "phone_numbers.html",
                phone_numbers=[],
                stats={"total": 0, "active": 0},
                error_message=str(e),
            )

    @app.route("/threads")
    @login_required
    def threads():
        """דף השיחות והשרשורים"""
        try:
            threads = Thread.query.order_by(Thread.updated_at.desc()).limit(50).all()
            stats = {
                "total": Thread.query.count(),
                "active": (
                    Thread.query.filter_by(status="active").count()
                    if hasattr(Thread, "status")
                    else 0
                ),
            }
            return render_template("threads.html", threads=threads, stats=stats)
        except Exception as e:
            logger.error(f"Error loading threads: {str(e)}")
            return render_template(
                "threads.html",
                threads=[],
                stats={"total": 0, "active": 0},
                error_message=str(e),
            )

    # @app.route('/integrations') - נתיב זה כבר קיים במקום אחר
    @app.route("/integrations_dashboard")
    @login_required
    def integrations_dashboard():
        """דף האינטגרציות - דשבורד"""
        try:
            # סטטוסי האינטגרציות השונות
            integrations_status = {
                "sms4free": True,  # נניח שפעיל
                "telegram": True,
                "google_sheets": False,
                "n8n": False,
                "webhook": True,
            }
            return render_template(
                "integrations.html", integrations_status=integrations_status
            )
        except Exception as e:
            logger.error(f"Error loading integrations: {str(e)}")
            return render_template(
                "integrations.html", integrations_status={}, error_message=str(e)
            )

    @app.route("/api_management")
    @login_required
    def api_management():
        """דף ניהול API"""
        try:
            # מפתחות API פעילים (נתונים בסיסיים)
            api_keys_count = 3  # נתון בסיסי
            recent_requests = 150  # נתון בסיסי
            return render_template(
                "api_management.html",
                api_keys_count=api_keys_count,
                recent_requests=recent_requests,
            )
        except Exception as e:
            logger.error(f"Error loading API management: {str(e)}")
            return render_template(
                "api_management.html",
                api_keys_count=0,
                recent_requests=0,
                error_message=str(e),
            )

    @app.route("/webhooks")
    @login_required
    def webhooks():
        """דף ניהול Webhooks"""
        try:
            # סטטוס webhooks
            webhook_status = {
                "sms4free": True,
                "telegram": True,
                "external_leads": True,
                "n8n": False,
            }
            return render_template("webhooks.html", webhook_status=webhook_status)
        except Exception as e:
            logger.error(f"Error loading webhooks: {str(e)}")
            return render_template(
                "webhooks.html", webhook_status={}, error_message=str(e)
            )

    @app.route("/analytics")
    @login_required
    def analytics():
        """דף הניתוחים והדוחות"""
        try:
            # נתוני ניתוח בסיסיים
            analytics_data = {
                "messages_this_month": (
                    Message.query.filter(
                        Message.timestamp >= datetime.utcnow().replace(day=1)
                    ).count()
                    if Message.query.first()
                    else 0
                ),
                "leads_this_month": (
                    Lead.query.filter(
                        Lead.created_at >= datetime.utcnow().replace(day=1)
                    ).count()
                    if Lead.query.first()
                    else 0
                ),
                "customers_active": (
                    Customer.query.filter_by(status="active").count()
                    if Customer.query.first()
                    else 0
                ),
            }
            return render_template("analytics.html", analytics_data=analytics_data)
        except Exception as e:
            logger.error(f"Error loading analytics: {str(e)}")
            return render_template(
                "analytics.html",
                analytics_data={
                    "messages_this_month": 0,
                    "leads_this_month": 0,
                    "customers_active": 0,
                },
                error_message=str(e),
            )

    @app.route("/leads/delete/<int:lead_id>", methods=["POST"])
    def delete_lead(lead_id):
        """Delete a lead"""
        try:
            lead = Lead.query.get_or_404(lead_id)

            # Check if this lead is already converted to a customer
            if lead.status == "converted" and lead.converted_to_customer_id:
                raise ValueError("לא ניתן למחוק ליד שכבר הומר ללקוח")

            # First, find any campaign recipient associations
            campaign_recipients = CampaignRecipient.query.filter_by(
                lead_id=lead.id
            ).all()
            for cr in campaign_recipients:
                # First, remove any sent campaign messages that reference this recipient
                SentCampaignMessage.query.filter_by(recipient_id=cr.id).delete()
                # Then delete the campaign recipient
                db.session.delete(cr)

            # Mark all related messages as orphaned instead of deleting them
            # This preserves message history while removing the lead
            messages = Message.query.filter_by(
                phone_number_id=lead.phone_number_id
            ).all()
            for message in messages:
                message.is_orphaned = True

            # Delete the lead
            db.session.delete(lead)
            db.session.commit()

            # Check if this is an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "success", "message": "הליד נמחק בהצלחה"})

            flash("הליד נמחק בהצלחה", "success")
            return redirect(url_for("leads_page"))

        except Exception as e:
            logger.error(f"Error deleting lead: {str(e)}", exc_info=True)

            # Check if this is an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "error", "message": str(e)}), 500

            flash(f"שגיאה במחיקת הליד: {str(e)}", "danger")
            return redirect(url_for("leads_page"))

    @app.route("/api/bulk-delete", methods=["POST"])
    def bulk_delete():
        """Bulk delete records from various tables"""
        try:
            # First, rollback any pending transactions to clear session state
            try:
                db.session.rollback()
            except Exception:
                pass

            data = request.json
            table_name = data.get("table")
            ids = data.get("ids", [])

            if not table_name or not ids or not isinstance(ids, list):
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": "נדרש שם טבלה ורשימת מזהים למחיקה",
                        }
                    ),
                    400,
                )

            # Validate table name to prevent SQL injection
            valid_tables = {
                "messages": Message,
                "leads": Lead,
                "customers": Customer,
                "campaigns": Campaign,
                "threads": Thread,
                "templates": Template,
            }

            if table_name not in valid_tables:
                return (
                    jsonify(
                        {"status": "error", "message": f"טבלה לא חוקית: {table_name}"}
                    ),
                    400,
                )

            # Get the model class for the table
            model_class = valid_tables[table_name]

            # Count how many records will be deleted
            to_delete = model_class.query.filter(model_class.id.in_(ids)).all()
            count = len(to_delete)

            # Perform the deletion with proper handling for each table type
            deleted_count = 0
            not_deleted = []

            for item in to_delete:
                try:
                    # Special handling for different tables
                    if table_name == "leads":
                        # First, find campaign recipients for this lead
                        campaign_recipients = CampaignRecipient.query.filter_by(
                            lead_id=item.id
                        ).all()

                        # For each recipient, delete related sent messages first
                        for cr in campaign_recipients:
                            SentCampaignMessage.query.filter_by(
                                recipient_id=cr.id
                            ).delete()
                            db.session.delete(cr)

                        # No need to mark messages as orphaned - they can exist without lead reference

                    elif table_name == "customers":
                        # Update related leads
                        Lead.query.filter_by(converted_to_customer_id=item.id).update(
                            {"status": "active", "converted_to_customer_id": None}
                        )
                        # Remove from campaigns
                        CampaignRecipient.query.filter_by(
                            phone_number_id=item.phone_number_id
                        ).delete()

                    elif table_name == "campaigns":
                        # Delete related records in the correct order to avoid foreign key violations
                        # First, get all campaign messages for this campaign
                        campaign_messages = CampaignMessage.query.filter_by(
                            campaign_id=item.id
                        ).all()

                        # Delete all sent campaign messages that reference these campaign messages
                        for campaign_msg in campaign_messages:
                            SentCampaignMessage.query.filter_by(
                                campaign_message_id=campaign_msg.id
                            ).delete()

                        # Now delete campaign messages
                        CampaignMessage.query.filter_by(campaign_id=item.id).delete()

                        # Finally, delete campaign recipients
                        CampaignRecipient.query.filter_by(campaign_id=item.id).delete()

                    elif table_name == "threads":
                        # Delete messages when thread is deleted
                        Message.query.filter_by(thread_id=item.id).delete()

                    elif table_name == "messages":
                        # First, delete any related responses to prevent foreign key constraint issues
                        related_responses = Response.query.filter_by(
                            message_id=item.id
                        ).all()
                        for response in related_responses:
                            db.session.delete(response)

                        # Before deleting, check if this is the last message in a thread
                        thread = (
                            Thread.query.get(item.thread_id) if item.thread_id else None
                        )
                        if thread:
                            # Count remaining messages in thread
                            remaining = Message.query.filter(
                                Message.thread_id == thread.id, Message.id != item.id
                            ).count()
                            if remaining == 0:
                                # This is the last message, mark thread as archived
                                thread.status = "archived"

                    # Finally delete the item
                    db.session.delete(item)
                    deleted_count += 1
                except Exception as item_error:
                    logger.error(
                        f"Error deleting {table_name} #{item.id}: {str(item_error)}",
                        exc_info=True,
                    )
                    not_deleted.append(item.id)

            # Commit all changes together
            db.session.commit()

            return jsonify(
                {
                    "status": "success",
                    "message": f"נמחקו {deleted_count} מתוך {count} רשומות",
                    "deleted_count": deleted_count,
                    "total_count": count,
                    "not_deleted": not_deleted,
                }
            )

        except Exception as e:
            # Handle session rollback with proper error handling
            try:
                db.session.rollback()
            except Exception as rollback_error:
                logger.error(
                    f"Error during rollback: {str(rollback_error)}", exc_info=True
                )
                # Create a new session to continue working
                db.session.remove()

            logger.error(f"Error during bulk delete operation: {str(e)}", exc_info=True)
            return (
                jsonify(
                    {"status": "error", "message": f"שגיאה בביצוע המחיקה: {str(e)}"}
                ),
                500,
            )

    @app.route("/customers/delete/<int:customer_id>", methods=["POST"])
    def delete_customer(customer_id):
        """Delete a customer"""
        try:
            customer = Customer.query.get_or_404(customer_id)

            # Find related leads that were converted to this customer
            related_leads = Lead.query.filter_by(
                converted_to_customer_id=customer_id
            ).all()

            # Update these leads back to active status
            for lead in related_leads:
                lead.status = "active"
                lead.converted_to_customer_id = None

            # No need to mark messages as orphaned - they can exist without customer reference
            # This preserves message history while removing the customer

            # Remove from any campaign recipients
            CampaignRecipient.query.filter_by(
                phone_number_id=customer.phone_number_id
            ).delete()

            # Delete the customer
            db.session.delete(customer)
            db.session.commit()

            # Check if this is an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "success", "message": "הלקוח נמחק בהצלחה"})

            flash("הלקוח נמחק בהצלחה", "success")
            return redirect(url_for("customers_page"))

        except Exception as e:
            logger.error(f"Error deleting customer: {str(e)}", exc_info=True)

            # Check if this is an AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "error", "message": str(e)}), 500

            flash(f"שגיאה במחיקת הלקוח: {str(e)}", "danger")
            return redirect(url_for("customers_page"))

    # Enhanced Customer Routes for CRM Features

    @app.route("/customer/<int:customer_id>", methods=["GET"])
    @login_required
    def customer_detail(customer_id):
        """Display customer detail page with quotes, orders and appointments"""
        customer = get_customer_by_id(customer_id)
        if not customer:
            flash("לקוח לא נמצא", "error")
            return redirect(url_for("customers_page"))

        # Get data for related tabs
        quotes = get_quotes_for_customer(customer_id)
        orders = get_orders_for_customer(customer_id)
        appointments = get_appointments_for_customer(customer_id, include_past=True)

        # Products related to this customer's business category
        products = []
        if customer.business_category:
            products = product_service.get_products_by_category(
                customer.business_category
            )

        # Get associated campaigns for this customer
        associated_campaigns = []
        for campaign_interaction in customer.campaign_interactions:
            campaign = campaign_interaction.campaign
            associated_campaigns.append(
                {
                    "campaign": campaign,
                    "status": campaign_interaction.status,
                    "added_at": campaign_interaction.added_at,
                    "total_messages_sent": campaign_interaction.total_messages_sent,
                    "total_responses": campaign_interaction.total_responses,
                    "last_message_sent": campaign_interaction.last_message_sent,
                }
            )

        today = get_current_local_time().date()

        return render_template(
            "customer_detail.html",
            customer=customer,
            quotes=quotes,
            orders=orders,
            appointments=appointments,
            products=products,
            associated_campaigns=associated_campaigns,
            today=today,
        )

    # This route was a duplicate and has been removed to fix the conflict with edit_customer_details
    # Now using the implementation at line ~1089 that has both GET and POST methods

    @app.route("/customer/<int:customer_id>/preferences", methods=["POST"])
    @login_required
    def update_customer_prefs(customer_id):
        """Update customer preferences"""
        try:
            customer = get_customer_by_id(customer_id)
            if not customer:
                return jsonify({"status": "error", "message": "לקוח לא נמצא"}), 404

            preferences_data = request.json
            if not preferences_data:
                return (
                    jsonify({"status": "error", "message": "לא התקבלו העדפות לעדכון"}),
                    400,
                )

            success, error = update_customer_preferences(customer_id, preferences_data)

            if not success:
                return (
                    jsonify(
                        {"status": "error", "message": f"שגיאה בעדכון העדפות: {error}"}
                    ),
                    500,
                )

            return jsonify({"status": "success", "message": "העדפות עודכנו בהצלחה"})

        except Exception as e:
            return (
                jsonify(
                    {"status": "error", "message": f"שגיאה בעדכון העדפות: {str(e)}"}
                ),
                500,
            )

    @app.route("/customer/<int:customer_id>/tags/add", methods=["POST"])
    @login_required
    def add_customer_tag_api(customer_id):
        """Add a tag to a customer via API"""
        try:
            customer = get_customer_by_id(customer_id)
            if not customer:
                return jsonify({"status": "error", "message": "לקוח לא נמצא"}), 404

            tag = request.json.get("tag")
            if not tag:
                return (
                    jsonify({"status": "error", "message": "לא התקבל תג להוספה"}),
                    400,
                )

            success, error = add_customer_tag(customer_id, tag)

            if not success:
                return (
                    jsonify(
                        {"status": "error", "message": f"שגיאה בהוספת תג: {error}"}
                    ),
                    500,
                )

            return jsonify(
                {"status": "success", "message": "תג נוסף בהצלחה", "tag": tag}
            )

        except Exception as e:
            return (
                jsonify({"status": "error", "message": f"שגיאה בהוספת תג: {str(e)}"}),
                500,
            )

    @app.route("/customer/<int:customer_id>/tags/remove", methods=["POST"])
    @login_required
    def remove_customer_tag_api(customer_id):
        """Remove a tag from a customer via API"""
        try:
            customer = get_customer_by_id(customer_id)
            if not customer:
                return jsonify({"status": "error", "message": "לקוח לא נמצא"}), 404

            tag = request.json.get("tag")
            if not tag:
                return jsonify({"status": "error", "message": "לא התקבל תג להסרה"}), 400

            success, error = remove_customer_tag(customer_id, tag)

            if not success:
                return (
                    jsonify({"status": "error", "message": f"שגיאה בהסרת תג: {error}"}),
                    500,
                )

            return jsonify({"status": "success", "message": "תג הוסר בהצלחה"})

        except Exception as e:
            return (
                jsonify({"status": "error", "message": f"שגיאה בהסרת תג: {str(e)}"}),
                500,
            )

    # Quote Routes
    @app.route("/quote/<int:quote_id>", methods=["GET"])
    @login_required
    def view_quote(quote_id):
        """View a quote details"""
        from datetime import datetime, timedelta
        import datetime as dt

        quote = Quote.query.get(quote_id)
        if not quote:
            flash("הצעת מחיר לא נמצאה", "error")
            return redirect(url_for("customers_page"))

        # Get customer information
        customer = Customer.query.get(quote.customer_id) if quote.customer_id else None
        # Get customer phone number from PhoneNumber table
        customer_phone = None
        if customer and customer.phone_number_id:
            phone_number = PhoneNumber.query.get(customer.phone_number_id)
            customer_phone = phone_number.number if phone_number else None

        # Get quote items for display
        quote_items = QuoteItem.query.filter_by(quote_id=quote.id).all()

        # Get brand information dynamically for manual quotes
        brand = None
        # Check if quote has business_category and map to brand code
        if hasattr(quote, "business_category") and quote.business_category:
            # Map business category to brand code
            brand_code_map = {
                "web_development": "bdnhost",
                "education": "education",
                "training": "education",
                "real_estate": "real_estate",
            }
            brand_code = brand_code_map.get(quote.business_category)
            if brand_code:
                brand = Brand.query.filter_by(code=brand_code, is_active=True).first()

        # If no brand found, get default brand (first active brand)
        if not brand:
            brand = Brand.query.filter_by(is_active=True).first()

        # Create brand info dict for template compatibility
        brand_info = {
            "name": brand.name if brand else "SMS4BIZZ",
            "company_name": brand.company_name if brand else "SMS4BIZZ",
            "contact_phone": brand.contact_phone if brand else "0532062346",
            "contact_email": brand.contact_email if brand else "info@sms4bizz.com",
            "logo_url": brand.logo_url if brand else None,
            "website_url": brand.website_url if brand else None,
            "address_line1": brand.address_line1 if brand else None,
            "city": brand.city if brand else None,
            "description": brand.description if brand else None,
        }

        # Check if quote is expired - fix date comparison
        is_expired = False
        if quote.valid_until:
            if isinstance(quote.valid_until, dt.date) and not isinstance(
                quote.valid_until, dt.datetime
            ):
                # Convert date to datetime for comparison
                quote_datetime = dt.datetime.combine(quote.valid_until, dt.time.max)
                is_expired = quote_datetime < get_local_time()
            else:
                is_expired = quote.valid_until < get_local_time()

        return render_template(
            "quote_view.html",
            quote=quote,
            quote_items=quote_items,
            customer=customer,
            customer_phone=customer_phone,
            brand=brand_info,
            is_expired=is_expired,
            is_manual=True,
        )

    def render_price_quote_view(price_quote):
        """Helper function to render PriceQuote view"""
        try:
            # Get customer information for PriceQuote
            customer = (
                Customer.query.get(price_quote.customer_id)
                if price_quote.customer_id
                else None
            )
            if not customer and price_quote.phone_number_id:
                # Try to find customer by phone number
                phone_record = PhoneNumber.query.get(price_quote.phone_number_id)
                if phone_record:
                    customer = Customer.query.filter_by(
                        phone_number_id=phone_record.id
                    ).first()

            # Get customer phone
            customer_phone = None
            if customer and customer.phone_number_id:
                phone_record = PhoneNumber.query.get(customer.phone_number_id)
                customer_phone = phone_record.number if phone_record else None
            elif price_quote.phone_number_id:
                phone_record = PhoneNumber.query.get(price_quote.phone_number_id)
                customer_phone = phone_record.number if phone_record else None

            # Get brand information for PriceQuote
            brand = None
            if price_quote.business_category:
                brand_code_map = {
                    "web_development": "bdnhost",
                    "education": "education",
                    "training": "education",
                    "real_estate": "real_estate",
                }
                brand_code = brand_code_map.get(price_quote.business_category)
                if brand_code:
                    brand = Brand.query.filter_by(
                        code=brand_code, is_active=True
                    ).first()

            if not brand:
                brand = Brand.query.filter_by(is_active=True).first()

            # Create brand info dict
            brand_info = {
                "name": brand.name if brand else "SMS4BIZZ",
                "company_name": brand.company_name if brand else "SMS4BIZZ",
                "contact_phone": brand.contact_phone if brand else "0532062346",
                "contact_email": brand.contact_email if brand else "info@sms4bizz.com",
                "logo_url": brand.logo_url if brand else None,
                "website_url": brand.website_url if brand else None,
                "address_line1": brand.address_line1 if brand else None,
                "city": brand.city if brand else None,
                "description": brand.description if brand else None,
            }

            return render_template(
                "quote_view.html",
                quote=price_quote,
                quote_items=[],
                customer=customer,
                customer_phone=customer_phone,
                brand=brand_info,
                is_expired=(
                    price_quote.is_expired()
                    if hasattr(price_quote, "is_expired")
                    else False
                ),
                is_manual=False,
            )
        except Exception as e:
            logger.error(f"Error rendering PriceQuote view: {str(e)}")
            flash(f"שגיאה בהצגת הצעת מחיר: {str(e)}", "error")
            return redirect(url_for("quotes_page"))

    @app.route("/admin/quote/<quote_number>", methods=["GET"])
    @login_required
    def admin_view_quote(quote_number):
        """View quote details in admin interface using quote_number"""
        from datetime import datetime, timedelta
        import datetime as dt

        logger.info(f"QUOTE DEBUG - Looking for quote_number: {quote_number}")

        quote = Quote.query.filter_by(quote_number=quote_number).first()
        logger.info(f"QUOTE DEBUG - Found in Quote table: {quote is not None}")

        if not quote:
            # Try to find it in PriceQuote table as well
            try:
                from models import PriceQuote

                price_quote = PriceQuote.query.filter_by(quote_id=quote_number).first()
                logger.info(
                    f"QUOTE DEBUG - Found in PriceQuote table: {price_quote is not None}"
                )
            except Exception as e:
                logger.error(f"QUOTE DEBUG - Error querying PriceQuote: {str(e)}")
                price_quote = None

            if not price_quote:
                logger.error(
                    f"QUOTE DEBUG - Quote {quote_number} not found in either table"
                )
                flash(f"הצעת מחיר {quote_number} לא נמצאה", "error")
                return redirect(url_for("quotes_page"))
            else:
                logger.info(
                    f"QUOTE DEBUG - Rendering PriceQuote view for {quote_number}"
                )
                # Handle PriceQuote display
                return render_price_quote_view(price_quote)

        # Get customer information
        customer = Customer.query.get(quote.customer_id) if quote.customer_id else None
        # Get customer phone number from PhoneNumber table
        customer_phone = None
        if customer and customer.phone_number_id:
            phone_number = PhoneNumber.query.get(customer.phone_number_id)
            customer_phone = phone_number.number if phone_number else None

        # Get quote items for display
        quote_items = QuoteItem.query.filter_by(quote_id=quote.id).all()

        # Get brand information dynamically for admin quotes
        brand = None
        # Check if quote has business_category and map to brand code
        if hasattr(quote, "business_category") and quote.business_category:
            # Map business category to brand code
            brand_code_map = {
                "web_development": "bdnhost",
                "education": "education",
                "training": "education",
                "real_estate": "real_estate",
            }
            brand_code = brand_code_map.get(quote.business_category)
            if brand_code:
                brand = Brand.query.filter_by(code=brand_code, is_active=True).first()

        # If no brand found, get default brand (first active brand)
        if not brand:
            brand = Brand.query.filter_by(is_active=True).first()

        # Create brand info dict for template compatibility
        brand_info = {
            "name": brand.name if brand else "SMS4BIZZ",
            "company_name": brand.company_name if brand else "SMS4BIZZ",
            "contact_phone": brand.contact_phone if brand else "0532062346",
            "contact_email": brand.contact_email if brand else "info@sms4bizz.com",
            "logo_url": brand.logo_url if brand else None,
            "website_url": brand.website_url if brand else None,
            "address_line1": brand.address_line1 if brand else None,
            "city": brand.city if brand else None,
            "description": brand.description if brand else None,
        }

        # Check if quote is expired - fix date comparison
        is_expired = False
        if quote.valid_until:
            if isinstance(quote.valid_until, dt.date) and not isinstance(
                quote.valid_until, dt.datetime
            ):
                # Convert date to datetime for comparison
                quote_datetime = dt.datetime.combine(quote.valid_until, dt.time.max)
                is_expired = quote_datetime < get_local_time()
            else:
                is_expired = quote.valid_until < get_local_time()

        return render_template(
            "quote_view.html",
            quote=quote,
            quote_items=quote_items,
            customer=customer,
            customer_phone=customer_phone,
            brand=brand_info,
            is_expired=is_expired,
            is_manual=True,
        )

    # Quotes List Page
    @app.route("/quotes", methods=["GET"])
    @login_required
    def quotes_page():
        """View all quotes"""
        try:
            # Get both Quote and PriceQuote records
            manual_quotes = Quote.query.order_by(Quote.created_at.desc()).all()
            sms_quotes = PriceQuote.query.order_by(PriceQuote.created_at.desc()).all()

            # Combine both types for display
            all_quotes = []

            # Add manual quotes
            for quote in manual_quotes:
                all_quotes.append(
                    {
                        "id": quote.id,
                        "quote_number": quote.quote_number,
                        "title": quote.title,
                        "customer_name": (
                            quote.customer.name if quote.customer else "לקוח לא ידוע"
                        ),
                        "total": quote.total,
                        "currency": quote.currency,
                        "status": quote.status,
                        "status_display": (
                            quote.get_status_display()
                            if hasattr(quote, "get_status_display")
                            else quote.status
                        ),
                        "created_at": quote.created_at,
                        "valid_until": quote.valid_until,
                        "type": "manual",  # Manual quote from form
                        "business_category": quote.business_category,
                    }
                )

            # Add SMS quotes
            for quote in sms_quotes:
                customer_name = "לקוח לא ידוע"
                if quote.customer:
                    customer_name = quote.customer.name
                elif quote.phone_number:
                    customer_name = quote.phone_number.number

                all_quotes.append(
                    {
                        "id": quote.quote_id,
                        "quote_number": quote.quote_id,
                        "title": f"הצעת מחיר SMS - {quote.business_category}",
                        "customer_name": customer_name,
                        "total": quote.total_amount,
                        "currency": "ILS",
                        "status": quote.status,
                        "status_display": quote.status,
                        "created_at": quote.created_at,
                        "valid_until": quote.valid_until,
                        "type": "sms",  # SMS-generated quote
                        "business_category": quote.business_category,
                    }
                )

            # Sort all quotes by creation date
            all_quotes.sort(key=lambda x: x["created_at"], reverse=True)

            return render_template("admin_quotes.html", quotes=all_quotes)

        except Exception as e:
            logger.error(f"Error loading quotes page: {str(e)}")
            flash(f"שגיאה בטעינת הצעות המחיר: {str(e)}", "error")
            return render_template("admin_quotes.html", quotes=[])

        # Convert manual quote to PriceQuote format for unified display
        if not price_quote and quote_items:
            # Create a unified format that matches PriceQuote structure
            content = {
                "items": [],
                "subtotal": 0,
                "discount": quote.discount_amount or 0,
                "tax_rate": 17.0,
                "tax_amount": quote.tax_amount or 0,
                "total": quote.total or 0,
                "currency": "ILS",
                "valid_until": (
                    quote.valid_until.isoformat() if quote.valid_until else None
                ),
                "terms": quote.terms_conditions or "",
                "business_info": {
                    "phone": "054-4995151",
                    "description": "שירותי עסק מקצועיים",
                },
                "special_notes": quote.notes or "",
            }

            # Add items to content
            subtotal = 0
            for item in quote_items:
                item_data = {
                    "name": item.name or item.description,
                    "description": item.description,
                    "quantity": item.quantity or 1,
                    "unit_price": item.unit_price or 0,
                    "total_price": (item.unit_price or 0) * (item.quantity or 1),
                }
                content["items"].append(item_data)
                subtotal += item_data["total_price"]

            content["subtotal"] = subtotal

            # Create a proper mock PriceQuote class for unified display
            class MockPriceQuote:
                def __init__(self):
                    self.quote_id = quote.quote_number
                    self.content = content
                    self.total_amount = quote.total or subtotal * 1.17
                    self.business_category = quote.business_category or "general"
                    self.status = "viewed"
                    self.valid_until = quote.valid_until
                    self.created_at = quote.created_at

                def get_status_display(self):
                    return "נצפתה"

                def is_expired(self):
                    return False

            mock_price_quote = MockPriceQuote()

            # Prepare customer info for template
            customer_phone = None
            if customer and customer.phone_number_id:
                try:
                    phone_record = PhoneNumber.query.get(customer.phone_number_id)
                    customer_phone = phone_record.number if phone_record else None
                except Exception as e:
                    logger.warning(f"Error getting customer phone: {e}")

            customer_info = {
                "name": customer.name if customer else "לקוח",
                "company": customer.company_name if customer else None,
                "phone": customer_phone,
            }

            # Prepare brand info based on business category
            brand_info = {
                "name": "BDNHOST",
                "description": "שירותי עסק מקצועיים",
                "logo_url": None,
                "company_name": "BDNHOST",
                "slogan": "פתרונות דיגיטליים מקצועיים",
                "about_text": "מתמחים בפתרונות דיגיטליים ובינה מלאכותית",
                "primary_color": "#007bff",
                "secondary_color": "#0056b3",
                "contact_email": "info@bdnhost.net",
                "contact_phone": "054-4995151",
                "website_url": "https://bdnhost.net",
            }

            # Use the unified quote_view.html template
            return render_template(
                "quote_view.html",
                quote=mock_price_quote,
                customer=customer_info,
                brand=brand_info,
                quote_items=content["items"],
                is_manual=True,
            )

        # For auto-generated quotes, prepare similar structure
        if price_quote:
            # Get customer info from PriceQuote
            customer_info_auto = {
                "name": customer.name if customer else "לקוח",
                "company": customer.company_name if customer else None,
                "phone": customer_phone,
            }

            # Get brand info from PriceQuote
            brand_info_auto = {
                "name": "BDNHOST",
                "description": "שירותי עסק מקצועיים",
                "logo_url": None,
                "company_name": "BDNHOST",
                "slogan": "פתרונות דיגיטליים מקצועיים",
                "about_text": "מתמחים בפתרונות דיגיטליים ובינה מלאכותית",
                "primary_color": "#007bff",
                "secondary_color": "#0056b3",
                "contact_email": "info@bdnhost.net",
                "contact_phone": "054-4995151",
                "website_url": "https://bdnhost.net",
            }

            return render_template(
                "quote_view.html",
                quote=price_quote,
                customer=customer_info_auto,
                brand=brand_info_auto,
                quote_items=quote_items,
                is_manual=False,
            )

        # Fallback to old template for legacy cases
        return render_template(
            "view_quote.html",
            quote=quote,
            customer=customer,
            quote_items=quote_items,
            price_quote=price_quote,
            timedelta=timedelta,
        )

    @app.route("/quote/<int:quote_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_quote(quote_id):
        """Edit a quote"""
        quote = Quote.query.get(quote_id)
        if not quote:
            flash("הצעת מחיר לא נמצאה", "error")
            return redirect(url_for("quotes_page"))

        if request.method == "POST":
            try:
                # Update quote fields
                quote.title = request.form.get("title")
                quote.notes = request.form.get("notes", "")
                quote.terms_conditions = request.form.get("terms", "")
                quote.business_category = request.form.get("business_category", "")

                # Update valid_until if provided
                valid_days = request.form.get("valid_days")
                if valid_days:
                    from datetime import datetime, timedelta

                    quote.valid_until = (
                        datetime.now() + timedelta(days=int(valid_days))
                    ).date()

                # Update quote items
                # Clear existing items
                for item in quote.items:
                    db.session.delete(item)

                # Add new items
                product_ids = request.form.getlist("product_id[]")
                quantities = request.form.getlist("quantity[]")
                unit_prices = request.form.getlist("unit_price[]")
                discount_percentages = request.form.getlist("discount_percentage[]")

                subtotal = 0
                for i in range(len(product_ids)):
                    if product_ids[i]:  # Only add items with product selected
                        product = Product.query.get(product_ids[i])
                        if product:
                            quantity = float(quantities[i]) if quantities[i] else 1.0
                            unit_price = (
                                float(unit_prices[i])
                                if unit_prices[i]
                                else product.price
                            )
                            discount_percentage = (
                                float(discount_percentages[i])
                                if discount_percentages[i]
                                else 0.0
                            )

                            # Calculate line total
                            line_total = quantity * unit_price
                            discount_amount = line_total * (discount_percentage / 100)
                            final_line_total = line_total - discount_amount

                            # Create quote item
                            from models import QuoteItem

                            quote_item = QuoteItem(
                                quote_id=quote.id,
                                product_id=product.id,
                                description=product.name,
                                quantity=quantity,
                                unit_price=unit_price,
                                discount_percentage=discount_percentage,
                                total_price=final_line_total,
                            )
                            db.session.add(quote_item)
                            subtotal += final_line_total

                # Update quote totals
                quote.subtotal = subtotal
                discount_amount = (
                    subtotal * (quote.discount_percentage / 100)
                    if quote.discount_percentage
                    else 0
                )
                taxable_amount = subtotal - discount_amount
                tax_amount = taxable_amount * (quote.tax_rate / 100)
                quote.discount_amount = discount_amount
                quote.tax_amount = tax_amount
                quote.total = taxable_amount + tax_amount

                db.session.commit()
                flash("הצעת מחיר עודכנה בהצלחה", "success")
                return redirect(url_for("view_quote", quote_id=quote.id))

            except Exception as e:
                db.session.rollback()
                flash(f"שגיאה בעדכון הצעת מחיר: {str(e)}", "danger")

        # GET method - show edit form
        try:
            customers = Customer.query.all()
            products = Product.query.filter_by(is_active=True).all()
            return render_template(
                "edit_quote.html", quote=quote, customers=customers, products=products
            )
        except Exception as e:
            flash(f"שגיאה בטעינת דף עריכה: {str(e)}", "danger")
            return redirect(url_for("quotes_page"))

    @app.route("/quote/<int:quote_id>/send-sms", methods=["POST"])
    @login_required
    def send_quote_sms(quote_id):
        """Send quote via SMS to customer"""
        try:
            quote = Quote.query.get(quote_id)
            if not quote:
                return jsonify({"success": False, "message": "הצעת מחיר לא נמצאה"})

            customer = (
                Customer.query.get(quote.customer_id) if quote.customer_id else None
            )
            if not customer or not customer.phone_number_id:
                return jsonify(
                    {"success": False, "message": "פרטי לקוח או מספר טלפון לא נמצאו"}
                )

            # Get phone number
            from models import PhoneNumber

            phone_number = PhoneNumber.query.get(customer.phone_number_id)
            if not phone_number:
                return jsonify({"success": False, "message": "מספר טלפון לא נמצא"})

            # Get brand information dynamically for SMS
            brand = None
            # Check if quote has business_category and map to brand code
            if hasattr(quote, "business_category") and quote.business_category:
                # Map business category to brand code
                brand_code_map = {
                    "web_development": "bdnhost",
                    "education": "education",
                    "training": "education",
                    "real_estate": "real_estate",
                }
                brand_code = brand_code_map.get(quote.business_category)
                if brand_code:
                    brand = Brand.query.filter_by(
                        code=brand_code, is_active=True
                    ).first()

            # If no brand found, get default brand (first active brand)
            if not brand:
                brand = Brand.query.filter_by(is_active=True).first()

            brand_name = brand.company_name if brand else "SMS4BIZZ"
            brand_phone = brand.contact_phone if brand else "0532062346"

            # Create SMS message with brand information
            message = f"""שלום {customer.name}!
            
הכנתי עבורך הצעת מחיר מותאמת אישית 📋

💰 סה"כ: {quote.total:,.0f} ₪
⏰ תוקף ההצעה: {quote.valid_until.strftime('%d/%m/%Y') if quote.valid_until else 'ללא הגבלה'}

👀 לצפיה בהצעה:
https://sms4bizz.top/admin/quote/{quote.quote_number}

✅ לאישור ההצעה:
https://sms4bizz.top/quote/{quote.quote_number}/accept

❌ לדחיית ההצעה:
https://sms4bizz.top/quote/{quote.quote_number}/reject

ההצעה כוללת פירוט מלא של כל השירותים והעלויות.

יש לך שאלות? אשמח לעזור! 😊

{brand_name}
{brand_phone}"""

            # Send SMS
            from services.sms_service import send_sms

            success = send_sms(phone_number.number, message)

            if success:
                # Update quote status to sent
                quote.status = "sent"
                db.session.commit()
                return jsonify({"success": True, "message": "הצעת המחיר נשלחה בהצלחה!"})
            else:
                return jsonify({"success": False, "message": "שגיאה בשליחת ההודעה"})

        except Exception as e:
            logger.error(f"Error sending quote SMS: {str(e)}")
            return jsonify({"success": False, "message": f"שגיאה: {str(e)}"})
        except Exception as e:
            flash(f"שגיאה בטעינת דף עריכת הצעת מחיר: {str(e)}", "danger")
            return redirect(url_for("quotes_page"))

    @app.route("/api/quote/<int:quote_id>/status", methods=["POST"])
    @login_required
    def update_quote_status(quote_id):
        """Update quote status via AJAX"""
        try:
            quote = Quote.query.get(quote_id)
            if not quote:
                return jsonify({"success": False, "error": "הצעת מחיר לא נמצאה"}), 404

            new_status = request.json.get("status")
            if new_status not in [
                "draft",
                "sent",
                "pending",
                "accepted",
                "rejected",
                "expired",
            ]:
                return jsonify({"success": False, "error": "סטטוס לא תקין"}), 400

            quote.status = new_status
            if new_status == "sent":
                quote.sent_at = israel_now()

            db.session.commit()
            return jsonify({"success": True, "message": "סטטוס הצעת מחיר עודכן בהצלחה"})

        except Exception as e:
            db.session.rollback()
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route("/customer/<int:customer_id>/quotes/new", methods=["GET", "POST"])
    @login_required
    def new_quote(customer_id):
        """Create a new quote for a customer"""
        customer = get_customer_by_id(customer_id)
        if not customer:
            flash("לקוח לא נמצא", "error")
            return redirect(url_for("customers_page"))

        if request.method == "POST":
            try:
                # Get form data
                title = request.form.get("title")
                valid_days = int(request.form.get("valid_days", 30))
                notes = request.form.get("notes")
                terms = request.form.get("terms")
                business_category = (
                    request.form.get("business_category") or customer.business_category
                )

                # Get items from form
                items = []
                item_descriptions = request.form.getlist("item_description[]")
                item_quantities = request.form.getlist("item_quantity[]")
                item_prices = request.form.getlist("item_price[]")

                for i in range(len(item_descriptions)):
                    if item_descriptions[i].strip():  # Only add non-empty items
                        items.append(
                            {
                                "description": item_descriptions[i],
                                "quantity": (
                                    float(item_quantities[i])
                                    if item_quantities[i]
                                    else 1.0
                                ),
                                "unit_price": (
                                    float(item_prices[i]) if item_prices[i] else 0.0
                                ),
                            }
                        )

                # Create quote
                quote, error = create_quote(
                    customer_id=customer_id,
                    title=title,
                    items=items,
                    valid_days=valid_days,
                    notes=notes,
                    terms=terms,
                    business_category=business_category,
                    status=status,
                )

                if not quote:
                    flash(f"שגיאה ביצירת הצעת מחיר: {error}", "danger")
                    return redirect(url_for("customer_detail", customer_id=customer_id))

                flash("הצעת מחיר נוצרה בהצלחה", "success")
                return redirect(url_for("customer_detail", customer_id=customer_id))

            except Exception as e:
                flash(f"שגיאה ביצירת הצעת מחיר: {str(e)}", "danger")
                return redirect(url_for("customer_detail", customer_id=customer_id))

        # GET method - display form
        products = []
        if customer.business_category:
            products = product_service.get_products_by_category(
                customer.business_category
            )

        return render_template("new_quote.html", customer=customer, products=products)

    @app.route("/quote/<int:quote_id>/delete", methods=["POST"])
    def delete_quote_route(quote_id):
        """Delete a quote"""
        try:
            quote = Quote.query.get(quote_id)
            if not quote:
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return (
                        jsonify({"status": "error", "message": "הצעת מחיר לא נמצאה"}),
                        404,
                    )
                flash("הצעת מחיר לא נמצאה", "error")
                return redirect(url_for("customers_page"))

            customer_id = quote.customer_id
            success, error = delete_quote(quote_id)

            if not success:
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return (
                        jsonify(
                            {
                                "status": "error",
                                "message": f"שגיאה במחיקת הצעת מחיר: {error}",
                            }
                        ),
                        500,
                    )
                flash(f"שגיאה במחיקת הצעת מחיר: {error}", "danger")
                return redirect(url_for("customer_detail", customer_id=customer_id))

            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify(
                    {"status": "success", "message": "הצעת מחיר נמחקה בהצלחה"}
                )

            flash("הצעת מחיר נמחקה בהצלחה", "success")
            return redirect(url_for("customer_detail", customer_id=customer_id))

        except Exception as e:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": f"שגיאה במחיקת הצעת מחיר: {str(e)}",
                        }
                    ),
                    500,
                )

            flash(f"שגיאה במחיקת הצעת מחיר: {str(e)}", "danger")
            try:
                return redirect(
                    url_for("customer_detail", customer_id=quote.customer_id)
                )
            except:
                return redirect(url_for("customers_page"))

    # ================================
    # Order to Invoice Conversion Route
    # ================================

    @app.route("/order/<int:order_id>/convert-to-invoice", methods=["POST"])
    @login_required
    def convert_order_to_invoice(order_id):
        """המרת הזמנה לחשבונית"""
        try:
            from services.invoice_service import InvoiceService

            invoice_service = InvoiceService()
            invoice, error = invoice_service.create_invoice_from_order(order_id)

            if error:
                flash(f"שגיאה ביצירת חשבונית מהזמנה: {error}", "danger")
                return redirect(url_for("view_order", order_id=order_id))

            flash(f"חשבונית {invoice.invoice_number} נוצרה בהצלחה מההזמנה", "success")

            # בדיקה אם זה AJAX request
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify(
                    {
                        "status": "success",
                        "message": f"חשבונית {invoice.invoice_number} נוצרה בהצלחה",
                        "invoice_id": invoice.id,
                        "invoice_number": invoice.invoice_number,
                        "redirect_url": url_for("view_invoice", invoice_id=invoice.id),
                    }
                )

            return redirect(url_for("view_invoice", invoice_id=invoice.id))

        except Exception as e:
            logger.error(f"שגיאה בהמרת הזמנה {order_id} לחשבונית: {str(e)}")
            flash(f"שגיאה בהמרת הזמנה לחשבונית: {str(e)}", "danger")

            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": f"שגיאה בהמרת הזמנה לחשבונית: {str(e)}",
                        }
                    ),
                    500,
                )

            return redirect(url_for("view_order", order_id=order_id))

    # ================================
    # Appointment Routes - צפייה ציבורית (לא דורשת התחברות)
    # ================================
    @app.route("/appointment/<int:appointment_id>", methods=["GET"])
    def view_appointment(appointment_id):
        """View appointment details - PUBLIC ACCESS"""
        appointment = get_appointment_by_id(appointment_id)
        if not appointment:
            abort(404)

        # Generate Google Calendar URL
        google_calendar_url = generate_google_calendar_url(appointment)

        return render_template(
            "view_appointment_public.html",
            appointment=appointment,
            google_calendar_url=google_calendar_url,
        )

    @app.route("/appointment/<int:appointment_id>/download-ics", methods=["GET"])
    def download_appointment_ics(appointment_id):
        """Download ICS file for appointment - PUBLIC ACCESS"""
        appointment = get_appointment_by_id(appointment_id)
        if not appointment:
            abort(404)

        # Generate ICS content
        ics_content = generate_ics_content(appointment)
        if not ics_content:
            abort(500)

        # Create response with ICS file
        response = make_response(ics_content)
        response.headers["Content-Type"] = "text/calendar"
        response.headers["Content-Disposition"] = (
            f'attachment; filename="appointment_{appointment_id}.ics"'
        )

        return response

    # פונקציות אדמין - דורשות התחברות
    @app.route(
        "/admin/appointment/<int:appointment_id>/send-reminder", methods=["POST"]
    )
    @login_required
    def send_appointment_reminder_route(appointment_id):
        """Send appointment reminder SMS - ADMIN ONLY"""
        success, error = send_appointment_reminder(appointment_id)

        if success:
            flash("תזכורת נשלחה בהצלחה", "success")
        else:
            flash(f"שגיאה בשליחת תזכורת: {error}", "danger")

        return redirect(
            url_for("admin_view_appointment", appointment_id=appointment_id)
        )

    @app.route(
        "/admin/appointment/<int:appointment_id>/mark-completed", methods=["POST"]
    )
    @login_required
    def mark_appointment_completed(appointment_id):
        """Mark appointment as completed - ADMIN ONLY"""
        success, error = update_appointment_status(appointment_id, "completed")

        if success:
            flash("פגישה סומנה כהושלמה", "success")
        else:
            flash(f"שגיאה בעדכון סטטוס: {error}", "danger")

        return redirect(
            url_for("admin_view_appointment", appointment_id=appointment_id)
        )

    @app.route(
        "/admin/appointment/<int:appointment_id>/send-notification", methods=["POST"]
    )
    @login_required
    def send_appointment_notification_route(appointment_id):
        """Send appointment notification SMS - ADMIN ONLY"""
        notification_type = request.form.get("notification_type", "confirmation")

        success, error = send_appointment_notification(
            appointment_id, notification_type
        )

        if success:
            flash("הודעה נשלחה בהצלחה", "success")
        else:
            flash(f"שגיאה בשליחת הודעה: {error}", "danger")

        return redirect(
            url_for("admin_view_appointment", appointment_id=appointment_id)
        )

    # גרסה אדמין לצפייה בפגישה
    @app.route("/admin/appointment/<int:appointment_id>", methods=["GET"])
    @login_required
    def admin_view_appointment(appointment_id):
        """View appointment details - ADMIN ONLY"""
        appointment = get_appointment_by_id(appointment_id)
        if not appointment:
            flash("פגישה לא נמצאה", "error")
            return redirect(url_for("customers_page"))

        # Generate Google Calendar URL
        google_calendar_url = generate_google_calendar_url(appointment)

        return render_template(
            "view_appointment.html",
            appointment=appointment,
            google_calendar_url=google_calendar_url,
        )

    @app.route("/admin/appointment/<int:appointment_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_appointment(appointment_id):
        """Edit an appointment"""
        appointment = get_appointment_by_id(appointment_id)
        if not appointment:
            flash("פגישה לא נמצאה", "error")
            return redirect(url_for("customers_page"))

        customer = get_customer_by_id(appointment.customer_id)

        if request.method == "POST":
            try:
                # Get form data
                title = request.form.get("title")
                description = request.form.get("description")
                start_date = request.form.get("start_date")
                start_time = request.form.get("start_time")
                duration = int(request.form.get("duration", 60))
                location = request.form.get("location")
                meeting_link = request.form.get("meeting_link")
                status = request.form.get("status")
                business_category = request.form.get("business_category")
                notes = request.form.get("notes")

                # Parse date and time
                start_datetime = None
                if start_date and start_time:
                    start_str = f"{start_date} {start_time}"
                    start_datetime = datetime.strptime(start_str, "%Y-%m-%d %H:%M")

                # Update appointment
                if title:
                    appointment.title = title
                if description:
                    appointment.description = description
                if start_datetime:
                    appointment.start_time = start_datetime
                    appointment.end_time = start_datetime + timedelta(minutes=duration)
                if location:
                    appointment.location = location
                if meeting_link:
                    appointment.meeting_link = meeting_link
                if status:
                    appointment.status = status
                if business_category:
                    appointment.business_category = business_category
                if notes:
                    appointment.notes = notes

                appointment.updated_at = israel_now()
                db.session.commit()

                flash("פגישה עודכנה בהצלחה", "success")
                return redirect(
                    url_for("view_appointment", appointment_id=appointment_id)
                )

            except Exception as e:
                db.session.rollback()
                flash(f"שגיאה בעדכון פגישה: {str(e)}", "danger")
                return redirect(
                    url_for("view_appointment", appointment_id=appointment_id)
                )

        # GET method - display form
        return render_template(
            "edit_appointment.html", appointment=appointment, customer=customer
        )

    @app.route("/customer/<int:customer_id>/appointments/new", methods=["GET", "POST"])
    def new_appointment(customer_id):
        """Create a new appointment for a customer"""
        customer = get_customer_by_id(customer_id)
        if not customer:
            flash("לקוח לא נמצא", "error")
            return redirect(url_for("customers_page"))

        if request.method == "POST":
            try:
                # Get form data
                title = request.form.get("title")
                description = request.form.get("description")
                start_date = request.form.get("start_date")
                start_time = request.form.get("start_time")
                duration = int(request.form.get("duration", 60))
                location = request.form.get("location")
                meeting_link = request.form.get("meeting_link")
                business_category = (
                    request.form.get("business_category") or customer.business_category
                )
                notes = request.form.get("notes")

                # Parse date and time
                start_datetime = None
                if start_date and start_time:
                    start_str = f"{start_date} {start_time}"
                    start_datetime = datetime.strptime(start_str, "%Y-%m-%d %H:%M")

                # Create appointment
                appointment, error = create_appointment(
                    customer_id=customer_id,
                    title=title,
                    description=description,
                    start_time=start_datetime,
                    duration_minutes=duration,
                    location=location,
                    meeting_link=meeting_link,
                    business_category=business_category,
                    notes=notes,
                )

                if not appointment:
                    flash(f"שגיאה ביצירת פגישה: {error}", "danger")
                    return redirect(url_for("customer_detail", customer_id=customer_id))

                flash("פגישה נוצרה בהצלחה", "success")
                return redirect(url_for("customer_detail", customer_id=customer_id))

            except Exception as e:
                flash(f"שגיאה ביצירת פגישה: {str(e)}", "danger")
                return redirect(url_for("customer_detail", customer_id=customer_id))

        # GET method - display form
        return render_template("new_appointment.html", customer=customer)

    @app.route("/appointments", methods=["GET"])
    def appointments_list():
        """Display all appointments"""
        from services.appointment_service import get_all_appointments

        try:
            # Get all appointments for the system
            appointments = get_all_appointments()

            # Add customer details to each appointment
            for appointment in appointments:
                if appointment.customer_id:
                    from services.customer_service import get_customer_by_id

                    appointment.customer = get_customer_by_id(appointment.customer_id)

            return render_template("appointments.html", appointments=appointments)

        except Exception as e:
            logger.error(f"Error loading appointments list: {str(e)}")
            flash("שגיאה בטעינת רשימת הפגישות", "danger")
            return render_template("appointments.html", appointments=[])

    @app.route("/appointments", methods=["POST"])
    def create_appointment_from_lead():
        """Create an appointment from a lead"""
        try:
            lead_id = request.form.get("lead_id")
            title = request.form.get("title")
            date_time = request.form.get("date")
            notes = request.form.get("notes", "")

            # Get lead
            lead = Lead.query.get(lead_id)
            if not lead:
                return jsonify({"success": False, "error": "ליד לא נמצא"})

            # Convert lead to customer if not already converted
            customer = None
            if lead.converted_to_customer_id:
                customer = Customer.query.get(lead.converted_to_customer_id)
            else:
                # Create customer from lead
                customer = Customer(
                    name=lead.name or "לקוח מליד",
                    phone=lead.phone_number.number if lead.phone_number else None,
                    email=lead.email,
                    business_category=lead.business_category,
                    notes=f"נוצר מליד #{lead.id}",
                    created_at=israel_now(),
                )
                db.session.add(customer)
                db.session.flush()  # Get customer ID

                # Update lead to reference the customer
                lead.converted_to_customer_id = customer.id

            # Parse date and time
            try:
                appointment_datetime = datetime.strptime(date_time, "%Y-%m-%d %H:%M")
            except ValueError:
                return jsonify(
                    {
                        "success": False,
                        "error": "פורמט תאריך לא תקין. השתמש ב: YYYY-MM-DD HH:MM",
                    }
                )

            # Create appointment
            appointment, error = create_appointment(
                customer_id=customer.id,
                title=title,
                description=f"פגישת מעקב לליד #{lead.id}",
                start_time=appointment_datetime,
                duration_minutes=60,
                business_category=customer.business_category,
                notes=notes,
            )

            if not appointment:
                return jsonify({"success": False, "error": error})

            db.session.commit()
            return jsonify({"success": True, "message": "הפגישה נקבעה בהצלחה!"})

        except Exception as e:
            db.session.rollback()
            return jsonify({"success": False, "error": f"שגיאה ביצירת פגישה: {str(e)}"})

    @app.route("/appointment/<int:appointment_id>/delete", methods=["POST"])
    def delete_appointment_route(appointment_id):
        """Delete an appointment"""
        try:
            appointment = Appointment.query.get(appointment_id)
            if not appointment:
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return (
                        jsonify({"status": "error", "message": "פגישה לא נמצאה"}),
                        404,
                    )
                flash("פגישה לא נמצאה", "error")
                return redirect(url_for("customers_page"))

            customer_id = appointment.customer_id
            success, error = delete_appointment(appointment_id)

            if not success:
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return (
                        jsonify(
                            {
                                "status": "error",
                                "message": f"שגיאה במחיקת פגישה: {error}",
                            }
                        ),
                        500,
                    )
                flash(f"שגיאה במחיקת פגישה: {error}", "danger")
                return redirect(url_for("customer_detail", customer_id=customer_id))

            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "success", "message": "פגישה נמחקה בהצלחה"})

            flash("פגישה נמחקה בהצלחה", "success")
            return redirect(url_for("customer_detail", customer_id=customer_id))

        except Exception as e:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return (
                    jsonify(
                        {"status": "error", "message": f"שגיאה במחיקת פגישה: {str(e)}"}
                    ),
                    500,
                )

            flash(f"שגיאה במחיקת פגישה: {str(e)}", "danger")
            try:
                return redirect(
                    url_for("customer_detail", customer_id=appointment.customer_id)
                )
            except:
                return redirect(url_for("customers_page"))

    # Brand Management Routes
    @app.route("/brands")
    @login_required
    def manage_brands():
        """דף ניהול מותגים"""
        brands = Brand.query.all()
        return render_template("manage_brands.html", brands=brands)

    @app.route("/brands/<int:brand_id>")
    @login_required
    def view_brand(brand_id):
        """הצגת דשבורד מקיף למותג עם כל הפריטים הקשורים"""
        brand = Brand.query.get_or_404(brand_id)

        # בדיקת הרשאות - בסיסי (ניתן להרחיב לבדיקות מורכבות יותר)
        # כרגע כל משתמש מחובר יכול לראות כל מותג, אבל זה המקום להוסיף לוגיקה
        # לדוגמה: if not brand.is_accessible_by(current_user): abort(403)
        if not brand.is_active:
            flash("מותג זה אינו פעיל", "warning")
            return redirect(url_for("manage_brands"))

        # טעינת כל הנתונים הקשורים למותג
        try:
            # לידים קשורים למותג
            leads = (
                Lead.query.filter_by(brand_id=brand_id)
                .order_by(desc(Lead.created_at))
                .limit(10)
                .all()
            )
            total_leads = Lead.query.filter_by(brand_id=brand_id).count()

            # לקוחות קשורים למותג
            customers = (
                Customer.query.filter_by(brand_id=brand_id)
                .order_by(desc(Customer.created_at))
                .limit(10)
                .all()
            )
            total_customers = Customer.query.filter_by(brand_id=brand_id).count()

            # קמפיינים קשורים למותג
            campaigns = (
                Campaign.query.filter_by(brand_id=brand_id)
                .order_by(desc(Campaign.created_at))
                .all()
            )

            # דפי נחיתה קשורים למותג
            from models_landing_pages import LandingPage

            landing_pages = (
                LandingPage.query.filter_by(brand_id=brand_id)
                .order_by(desc(LandingPage.created_at))
                .all()
            )

            # הצעות מחיר קשורות למותג
            price_quotes = (
                PriceQuote.query.filter_by(brand_id=brand_id)
                .order_by(desc(PriceQuote.created_at))
                .limit(5)
                .all()
            )
            total_quotes = PriceQuote.query.filter_by(brand_id=brand_id).count()

            # מוצרים קשורים למותג
            products = Product.query.filter_by(brand_id=brand_id).all()

            # סטטיסטיקות מותג
            stats = {
                "total_leads": total_leads,
                "total_customers": total_customers,
                "total_campaigns": len(campaigns),
                "total_landing_pages": len(landing_pages),
                "total_quotes": total_quotes,
                "total_products": len(products),
                "active_campaigns": len([c for c in campaigns if c.status == "active"]),
                "published_landing_pages": len(
                    [
                        lp
                        for lp in landing_pages
                        if (
                            hasattr(lp.status, "name") and lp.status.name == "PUBLISHED"
                        )
                        or (isinstance(lp.status, str) and lp.status == "PUBLISHED")
                    ]
                ),
            }

            # נתונים לגרפים
            recent_leads = (
                Lead.query.filter_by(brand_id=brand_id)
                .filter(Lead.created_at >= datetime.now() - timedelta(days=30))
                .all()
            )

            # חלוקת לידים לפי חודש אחרון
            leads_by_day = {}
            for lead in recent_leads:
                day = lead.created_at.strftime("%Y-%m-%d")
                leads_by_day[day] = leads_by_day.get(day, 0) + 1

        except Exception as e:
            logging.error(f"Error loading brand data: {str(e)}")
            # נתונים ברירת מחדל במקרה של שגיאה
            leads = customers = campaigns = landing_pages = price_quotes = products = []
            stats = {}
            leads_by_day = {}

        return render_template(
            "view_brand.html",
            brand=brand,
            leads=leads,
            customers=customers,
            campaigns=campaigns,
            landing_pages=landing_pages,
            price_quotes=price_quotes,
            products=products,
            stats=stats,
            leads_by_day=leads_by_day,
        )

    @app.route("/brands/<int:brand_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_brand(brand_id):
        """עריכת מותג"""
        brand = Brand.query.get_or_404(brand_id)

        if request.method == "GET":
            # הצגת טופס עריכה
            return render_template("edit_brand.html", brand=brand)

        elif request.method == "POST":
            try:
                # עדכון פרטי המותג
                brand.name = request.form.get("name", brand.name)
                brand.code = request.form.get("code", brand.code)
                brand.company_name = request.form.get(
                    "company_name", brand.company_name
                )
                brand.description = request.form.get("description", brand.description)
                brand.slogan = request.form.get("slogan", brand.slogan)
                brand.contact_phone = request.form.get(
                    "contact_phone", brand.contact_phone
                )
                brand.contact_email = request.form.get(
                    "contact_email", brand.contact_email
                )
                brand.website_url = request.form.get("website_url", brand.website_url)
                brand.logo_url = request.form.get("logo_url", brand.logo_url)
                brand.primary_color = request.form.get(
                    "primary_color", brand.primary_color
                )
                brand.secondary_color = request.form.get(
                    "secondary_color", brand.secondary_color
                )
                brand.accent_color = request.form.get(
                    "accent_color", brand.accent_color
                )
                brand.address_line1 = request.form.get(
                    "address_line1", brand.address_line1
                )
                brand.city = request.form.get("city", brand.city)
                brand.postal_code = request.form.get("postal_code", brand.postal_code)
                brand.country = request.form.get("country", brand.country)
                brand.industry = request.form.get("industry", brand.industry)
                brand.target_audience = request.form.get(
                    "target_audience", brand.target_audience
                )
                brand.brand_personality = request.form.get(
                    "brand_personality", brand.brand_personality
                )
                brand.tone_of_voice = request.form.get(
                    "tone_of_voice", brand.tone_of_voice
                )
                brand.mission = request.form.get("mission", brand.mission)
                brand.vision = request.form.get("vision", brand.vision)
                brand.ai_description = request.form.get(
                    "ai_description", brand.ai_description
                )
                brand.ai_instructions = request.form.get(
                    "ai_instructions", brand.ai_instructions
                )

                # Handle JSON fields
                try:
                    keywords_text = request.form.get("keywords", "")
                    if keywords_text.strip():
                        brand.keywords = json.loads(keywords_text)
                    else:
                        brand.keywords = []
                except (json.JSONDecodeError, ValueError):
                    pass  # Keep existing value if parsing fails

                try:
                    brand_values_text = request.form.get("brand_values", "")
                    if brand_values_text.strip():
                        brand.brand_values = json.loads(brand_values_text)
                    else:
                        brand.brand_values = []
                except (json.JSONDecodeError, ValueError):
                    pass  # Keep existing value if parsing fails

                try:
                    specialties_text = request.form.get("specialties", "")
                    if specialties_text.strip():
                        brand.specialties = json.loads(specialties_text)
                    else:
                        brand.specialties = []
                except (json.JSONDecodeError, ValueError):
                    pass  # Keep existing value if parsing fails
                brand.is_active = request.form.get("is_active") == "on"
                brand.updated_at = israel_now()

                db.session.commit()
                flash(f'מותג "{brand.name}" עודכן בהצלחה', "success")
                return redirect(url_for("view_brand", brand_id=brand.id))

            except Exception as e:
                db.session.rollback()
                logger.error(f"Error updating brand {brand_id}: {str(e)}")
                flash("שגיאה בעדכון המותג", "error")
                return render_template("edit_brand.html", brand=brand)

    @app.route("/api/brands", methods=["GET", "POST"])
    @login_required
    def api_brands():
        """API למותגים"""
        if request.method == "GET":
            brands = Brand.query.all()
            return jsonify(
                {
                    "success": True,
                    "brands": [
                        {
                            "id": brand.id,
                            "name": brand.name,
                            "code": brand.code,
                            "company_name": brand.company_name,
                            "is_active": brand.is_active,
                        }
                        for brand in brands
                    ],
                }
            )

        elif request.method == "POST":
            try:
                data = request.get_json()
                brand = Brand(
                    name=data["name"],
                    code=data["code"],
                    company_name=data.get("company_name"),
                    description=data.get("description"),
                    slogan=data.get("slogan"),
                    contact_phone=data.get("contact_phone"),
                    contact_email=data.get("contact_email"),
                    website_url=data.get("website_url"),
                    logo_url=data.get("logo_url"),
                    primary_color=data.get("primary_color"),
                    secondary_color=data.get("secondary_color"),
                    accent_color=data.get("accent_color"),
                    address_line1=data.get("address_line1"),
                    city=data.get("city"),
                    industry=data.get("industry"),
                    target_audience=data.get("target_audience"),
                    brand_personality=data.get("brand_personality"),
                    tone_of_voice=data.get("tone_of_voice"),
                    mission=data.get("mission"),
                    vision=data.get("vision"),
                    keywords=data.get("keywords", []),
                    brand_values=data.get("brand_values", []),
                    specialties=data.get("specialties", []),
                    ai_description=data.get("ai_description"),
                    payment_terms=data.get("payment_terms"),
                    quote_validity_days=int(data.get("quote_validity_days", 30)),
                    is_active=data.get("is_active", True),
                )

                db.session.add(brand)
                db.session.commit()

                return jsonify({"success": True, "message": "מותג נוסף בהצלחה"})

            except Exception as e:
                logger.error(f"Error adding brand: {str(e)}")
                return jsonify({"success": False, "error": str(e)})

    @app.route("/api/brands/<int:brand_id>", methods=["GET", "PUT", "DELETE"])
    @login_required
    def api_brand(brand_id):
        """API למותג בודד"""
        brand = Brand.query.get_or_404(brand_id)

        if request.method == "GET":
            return jsonify(
                {
                    "success": True,
                    "brand": {
                        "id": brand.id,
                        "name": brand.name,
                        "code": brand.code,
                        "company_name": brand.company_name,
                        "description": brand.description,
                        "slogan": brand.slogan,
                        "contact_phone": brand.contact_phone,
                        "contact_email": brand.contact_email,
                        "website_url": brand.website_url,
                        "logo_url": brand.logo_url,
                        "primary_color": brand.primary_color,
                        "secondary_color": brand.secondary_color,
                        "accent_color": brand.accent_color,
                        "address_line1": brand.address_line1,
                        "city": brand.city,
                        "payment_terms": brand.payment_terms,
                        "quote_validity_days": brand.quote_validity_days,
                        "is_active": brand.is_active,
                    },
                }
            )

        elif request.method == "PUT":
            try:
                data = request.get_json()

                brand.name = data.get("name", brand.name)
                brand.code = data.get("code", brand.code)
                brand.company_name = data.get("company_name", brand.company_name)
                brand.description = data.get("description", brand.description)
                brand.slogan = data.get("slogan", brand.slogan)
                brand.contact_phone = data.get("contact_phone", brand.contact_phone)
                brand.contact_email = data.get("contact_email", brand.contact_email)
                brand.website_url = data.get("website_url", brand.website_url)
                brand.logo_url = data.get("logo_url", brand.logo_url)
                brand.primary_color = data.get("primary_color", brand.primary_color)
                brand.secondary_color = data.get(
                    "secondary_color", brand.secondary_color
                )
                brand.accent_color = data.get("accent_color", brand.accent_color)
                brand.address_line1 = data.get("address_line1", brand.address_line1)
                brand.city = data.get("city", brand.city)
                brand.payment_terms = data.get("payment_terms", brand.payment_terms)
                brand.quote_validity_days = int(
                    data.get("quote_validity_days", brand.quote_validity_days)
                )
                brand.is_active = data.get("is_active", brand.is_active)

                db.session.commit()

                return jsonify({"success": True, "message": "מותג עודכן בהצלחה"})

            except Exception as e:
                logger.error(f"Error updating brand: {str(e)}")
                return jsonify({"success": False, "error": str(e)})

        elif request.method == "DELETE":
            try:
                db.session.delete(brand)
                db.session.commit()

                return jsonify({"success": True, "message": "מותג נמחק בהצלחה"})

            except Exception as e:
                logger.error(f"Error deleting brand: {str(e)}")
                return jsonify({"success": False, "error": str(e)})

    @app.route("/api/brands/<int:brand_id>/toggle-status", methods=["POST"])
    @login_required
    def toggle_brand_status(brand_id):
        """החלפת סטטוס מותג"""
        try:
            brand = Brand.query.get_or_404(brand_id)
            brand.is_active = not brand.is_active
            db.session.commit()

            return jsonify({"success": True, "message": "סטטוס המותג שונה בהצלחה"})

        except Exception as e:
            logger.error(f"Error toggling brand status: {str(e)}")
            return jsonify({"success": False, "error": str(e)})

    @app.route("/api/brands/import", methods=["POST"])
    @login_required
    def import_brand_json():
        """יבוא מותג מ-JSON"""
        try:
            data = request.get_json()
            json_data = data.get("json_data")
            overwrite_existing = data.get("overwrite_existing", False)

            if not json_data:
                return (
                    jsonify({"success": False, "error": "No JSON data provided"}),
                    400,
                )

            # Parse JSON data
            try:
                brand_data = json.loads(json_data)
            except json.JSONDecodeError:
                return jsonify({"success": False, "error": "Invalid JSON format"}), 400

            # Get brand code - simplified without unnecessary mapping
            code = brand_data.get("code") or brand_data.get("name", "").lower().replace(
                " ", "_"
            )

            # Check if brand already exists - simplified check
            existing_brand = Brand.query.filter_by(code=code).first()
            if existing_brand and overwrite_existing:
                # Update existing brand directly from brand_data
                try:
                    existing_brand.name = brand_data.get("name", existing_brand.name)
                    existing_brand.description = brand_data.get(
                        "description", existing_brand.description
                    )
                    existing_brand.company_name = brand_data.get(
                        "company_name", existing_brand.company_name
                    )
                    existing_brand.industry = brand_data.get(
                        "industry", existing_brand.industry
                    )
                    existing_brand.target_audience = brand_data.get(
                        "target_audience", existing_brand.target_audience
                    )
                    existing_brand.brand_personality = brand_data.get(
                        "brand_personality", existing_brand.brand_personality
                    )
                    existing_brand.tone_of_voice = brand_data.get(
                        "tone_of_voice", existing_brand.tone_of_voice
                    )
                    existing_brand.mission = brand_data.get(
                        "mission", existing_brand.mission
                    )
                    existing_brand.vision = brand_data.get(
                        "vision", existing_brand.vision
                    )
                    existing_brand.slogan = brand_data.get(
                        "slogan", existing_brand.slogan
                    )
                    existing_brand.contact_phone = brand_data.get(
                        "contact_phone", existing_brand.contact_phone
                    )
                    existing_brand.contact_email = brand_data.get(
                        "contact_email", existing_brand.contact_email
                    )
                    existing_brand.website_url = brand_data.get(
                        "website_url", existing_brand.website_url
                    )
                    existing_brand.logo_url = brand_data.get(
                        "logo_url", existing_brand.logo_url
                    )
                    existing_brand.address_line1 = brand_data.get(
                        "address_line1", existing_brand.address_line1
                    )
                    existing_brand.city = brand_data.get("city", existing_brand.city)
                    existing_brand.postal_code = brand_data.get(
                        "postal_code", existing_brand.postal_code
                    )
                    existing_brand.country = brand_data.get(
                        "country", existing_brand.country
                    )
                    existing_brand.payment_terms = brand_data.get(
                        "payment_terms", existing_brand.payment_terms
                    )
                    existing_brand.quote_validity_days = brand_data.get(
                        "quote_validity_days", existing_brand.quote_validity_days
                    )

                    # Handle color fields - check for visual_style format first
                    if "visual_style" in brand_data:
                        visual = brand_data["visual_style"]
                        if "primary_colors" in visual and visual["primary_colors"]:
                            existing_brand.primary_color = visual["primary_colors"][0]
                        if "secondary_colors" in visual and visual["secondary_colors"]:
                            existing_brand.secondary_color = visual["secondary_colors"][
                                0
                            ]
                        if "accent_colors" in visual and visual["accent_colors"]:
                            existing_brand.accent_color = visual["accent_colors"][0]
                    else:
                        # Direct color assignment
                        existing_brand.primary_color = brand_data.get(
                            "primary_color", existing_brand.primary_color
                        )
                        existing_brand.secondary_color = brand_data.get(
                            "secondary_color", existing_brand.secondary_color
                        )
                        existing_brand.accent_color = brand_data.get(
                            "accent_color", existing_brand.accent_color
                        )

                    # Handle JSON array fields
                    if "keywords" in brand_data:
                        existing_brand.keywords = brand_data["keywords"]
                    if "brand_values" in brand_data:
                        existing_brand.brand_values = brand_data["brand_values"]
                    if "specialties" in brand_data:
                        existing_brand.specialties = brand_data["specialties"]

                    # Update AI fields safely
                    if "ai_description" in brand_data:
                        existing_brand.ai_description = brand_data["ai_description"]
                    if "ai_instructions" in brand_data:
                        existing_brand.ai_instructions = brand_data["ai_instructions"]

                    existing_brand.updated_at = israel_now()

                    db.session.commit()
                    return jsonify(
                        {
                            "success": True,
                            "message": "Brand updated successfully",
                            "brand_id": existing_brand.id,
                        }
                    )

                except Exception as e:
                    db.session.rollback()
                    logger.error(f"Error updating existing brand: {str(e)}")
                    return (
                        jsonify(
                            {
                                "success": False,
                                "error": f"Failed to update brand: {str(e)}",
                            }
                        ),
                        500,
                    )
            elif existing_brand:
                return (
                    jsonify(
                        {
                            "success": False,
                            "error": 'Brand already exists. Check "overwrite existing" to replace it.',
                        }
                    ),
                    409,
                )

            # Create new brand from JSON data directly (no unnecessary conditions)
            try:
                brand = Brand()
                brand.name = brand_data.get("name")
                brand.code = code
                brand.description = brand_data.get("description")
                brand.company_name = brand_data.get("company_name")
                brand.industry = brand_data.get("industry")
                brand.target_audience = brand_data.get("target_audience")
                brand.contact_phone = brand_data.get("contact_phone")
                brand.contact_email = brand_data.get("contact_email")
                brand.website_url = brand_data.get("website_url")
                brand.logo_url = brand_data.get("logo_url")
                brand.address_line1 = brand_data.get("address_line1")
                brand.city = brand_data.get("city")
                brand.postal_code = brand_data.get("postal_code")
                brand.country = brand_data.get("country")
                brand.payment_terms = brand_data.get("payment_terms")
                brand.quote_validity_days = brand_data.get("quote_validity_days", 30)
                brand.primary_color = brand_data.get("primary_color")
                brand.secondary_color = brand_data.get("secondary_color")
                brand.accent_color = brand_data.get("accent_color")
                brand.is_active = brand_data.get("is_active", True)
                brand.created_at = israel_now()
                brand.updated_at = israel_now()

                # Handle JSON fields
                if "keywords" in brand_data:
                    brand.keywords = brand_data["keywords"]
                if "brand_values" in brand_data:
                    brand.brand_values = brand_data["brand_values"]
                if "specialties" in brand_data:
                    brand.specialties = brand_data["specialties"]

                db.session.add(brand)
                db.session.commit()

                return jsonify(
                    {
                        "success": True,
                        "message": "Brand imported successfully",
                        "brand_id": brand.id,
                    }
                )

            except Exception as e:
                db.session.rollback()
                logger.error(f"Error creating new brand: {str(e)}")
                return (
                    jsonify(
                        {"success": False, "error": f"Failed to create brand: {str(e)}"}
                    ),
                    500,
                )

        except Exception as e:
            logger.error(f"Error importing brand: {str(e)}")
            db.session.rollback()
            return (
                jsonify(
                    {"success": False, "error": f"Failed to import brand: {str(e)}"}
                ),
                500,
            )

    @app.route("/api/brands/<int:brand_id>/export", methods=["GET"])
    @login_required
    def export_brand_json(brand_id):
        """יצוא מותג ל-JSON"""
        try:
            brand = Brand.query.get_or_404(brand_id)
            brand_data = brand.export_to_json()
            return jsonify({"success": True, "brand_data": brand_data})
        except Exception as e:
            logger.error(f"Error exporting brand: {str(e)}")
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route("/quotes/new", methods=["GET", "POST"])
    @login_required
    def new_quote_page():
        """New quote creation page"""
        if request.method == "POST":
            try:
                # Import here to avoid circular imports
                from services.quote_service import create_quote

                # Get form data
                customer_id = request.form.get("customer_id")
                title = request.form.get("title")
                notes = request.form.get("notes", "")
                terms = request.form.get("terms", "")
                business_category = request.form.get("business_category", "")
                valid_days = int(request.form.get("valid_days", 30))
                status = request.form.get("status", "draft")

                # Get items data
                product_ids = request.form.getlist("product_id[]")
                descriptions = request.form.getlist("description[]")
                quantities = request.form.getlist("quantity[]")
                unit_prices = request.form.getlist("unit_price[]")
                discount_percentages = request.form.getlist("discount_percentage[]")

                # Build items list
                items = []
                for i in range(len(descriptions)):
                    if descriptions[i].strip():  # Only add non-empty descriptions
                        items.append(
                            {
                                "product_id": (
                                    product_ids[i] if product_ids[i] else None
                                ),
                                "description": descriptions[i],
                                "quantity": (
                                    float(quantities[i]) if quantities[i] else 1.0
                                ),
                                "unit_price": (
                                    float(unit_prices[i]) if unit_prices[i] else 0.0
                                ),
                                "discount_percentage": (
                                    float(discount_percentages[i])
                                    if discount_percentages[i]
                                    else 0.0
                                ),
                            }
                        )

                # Create quote
                quote, error = create_quote(
                    customer_id=customer_id,
                    title=title,
                    items=items,
                    valid_days=valid_days,
                    notes=notes,
                    terms=terms,
                    business_category=business_category,
                    status=status,
                )

                if not quote:
                    flash(f"שגיאה ביצירת הצעת מחיר: {error}", "danger")
                    return redirect(url_for("new_quote_page"))

                flash("הצעת מחיר נוצרה בהצלחה", "success")
                return redirect(url_for("quotes_page"))

            except Exception as e:
                flash(f"שגיאה ביצירת הצעת מחיר: {str(e)}", "danger")
                return redirect(url_for("new_quote_page"))

        # GET method
        try:
            customers = Customer.query.all()
            products = Product.query.filter_by(is_active=True).all()
            return render_template(
                "new_quote.html", customers=customers, products=products
            )
        except Exception as e:
            flash(f"שגיאה בטעינת דף הצעת מחיר חדשה: {str(e)}", "danger")
            return redirect(url_for("quotes_page"))

    # Orders List Page
    @app.route("/orders", methods=["GET"])
    def orders_page():
        """View all orders"""
        try:
            orders = Order.query.order_by(Order.created_at.desc()).all()
            return render_template("orders.html", orders=orders)
        except Exception as e:
            flash(f"שגיאה בטעינת ההזמנות: {str(e)}", "danger")
            return redirect(url_for("index"))

    @app.route("/orders/new", methods=["GET", "POST"])
    def new_order_page():
        """New order creation page"""
        if request.method == "POST":
            try:
                # Import here to avoid circular imports
                from services.order_service import create_order

                # Get form data
                customer_id = request.form.get("customer_id")
                payment_method = request.form.get("payment_method")
                payment_status = request.form.get("payment_status", "unpaid")
                shipping_address = request.form.get("shipping_address", "")
                notes = request.form.get("notes", "")
                business_category = request.form.get("business_category", "")

                # Get items data
                product_ids = request.form.getlist("product_id[]")
                quantities = request.form.getlist("quantity[]")
                unit_prices = request.form.getlist("unit_price[]")
                discount_percentages = request.form.getlist("discount_percentage[]")

                # Build items list
                items = []
                for i in range(len(product_ids)):
                    if product_ids[i]:  # Only add items with product selected
                        product = Product.query.get(product_ids[i])
                        if product:
                            items.append(
                                {
                                    "product_id": product_ids[i],
                                    "description": product.name,
                                    "quantity": (
                                        float(quantities[i]) if quantities[i] else 1.0
                                    ),
                                    "unit_price": (
                                        float(unit_prices[i])
                                        if unit_prices[i]
                                        else product.price
                                    ),
                                    "discount_percentage": (
                                        float(discount_percentages[i])
                                        if discount_percentages[i]
                                        else 0.0
                                    ),
                                }
                            )

                # Create order
                order, error = create_order(
                    customer_id=customer_id,
                    items=items,
                    payment_method=payment_method,
                    payment_status=payment_status,
                    shipping_address=shipping_address,
                    notes=notes,
                    business_category=business_category,
                )

                if not order:
                    flash(f"שגיאה ביצירת הזמנה: {error}", "danger")
                    return redirect(url_for("new_order_page"))

                flash("הזמנה נוצרה בהצלחה", "success")
                return redirect(url_for("orders_page"))

            except Exception as e:
                flash(f"שגיאה ביצירת הזמנה: {str(e)}", "danger")
                return redirect(url_for("new_order_page"))

        # GET method
        try:
            customers = Customer.query.all()
            products = Product.query.filter_by(is_active=True).all()
            return render_template(
                "new_order.html", customers=customers, products=products
            )
        except Exception as e:
            flash(f"שגיאה בטעינת דף הזמנה חדשה: {str(e)}", "danger")
            return redirect(url_for("orders_page"))

    # Appointments List Page
    @app.route("/appointments", methods=["GET"])
    def appointments_page():
        """View all appointments"""
        try:
            appointments = Appointment.query.order_by(
                Appointment.start_time.desc()
            ).all()
            return render_template("appointments.html", appointments=appointments)
        except Exception as e:
            flash(f"שגיאה בטעינת הפגישות: {str(e)}", "danger")
            return redirect(url_for("index"))

    @app.route("/appointments/new", methods=["GET", "POST"])
    @login_required
    def new_appointment_page():
        """New appointment creation page"""
        if request.method == "POST":
            try:
                # Import here to avoid circular imports
                from services.appointment_service import create_appointment
                from datetime import datetime

                # Get form data
                customer_id = request.form.get("customer_id")
                title = request.form.get("title")
                description = request.form.get("description", "")
                start_time_str = request.form.get("start_time")
                end_time_str = request.form.get("end_time")
                location = request.form.get("location", "")
                meeting_link = request.form.get("meeting_link", "")
                status = request.form.get("status", "scheduled")
                notes = request.form.get("notes", "")
                business_category = request.form.get("business_category", "")

                # Parse datetime strings
                start_time = datetime.fromisoformat(start_time_str.replace("T", " "))
                end_time = datetime.fromisoformat(end_time_str.replace("T", " "))

                # Create appointment
                appointment, error = create_appointment(
                    customer_id=customer_id,
                    title=title,
                    description=description,
                    start_time=start_time,
                    end_time=end_time,
                    location=location,
                    meeting_link=meeting_link,
                    status=status,
                    notes=notes,
                    business_category=business_category,
                )

                if not appointment:
                    flash(f"שגיאה ביצירת פגישה: {error}", "danger")
                    return redirect(url_for("new_appointment_page"))

                flash("פגישה נוצרה בהצלחה", "success")
                return redirect(url_for("appointments_page"))

            except Exception as e:
                flash(f"שגיאה ביצירת פגישה: {str(e)}", "danger")
                return redirect(url_for("new_appointment_page"))

        # GET method
        try:
            customers = Customer.query.all()
            return render_template("new_appointment.html", customers=customers)
        except Exception as e:
            flash(f"שגיאה בטעינת דף פגישה חדשה: {str(e)}", "danger")
            return redirect(url_for("appointments_page"))

    @app.route("/products/new", methods=["GET", "POST"])
    @login_required
    def new_product_page():
        """New product creation page"""
        if request.method == "POST":
            try:
                # Import here to avoid circular imports
                # Use product_service instance method

                # Get form data
                name = request.form.get("name")
                description = request.form.get("description", "")
                price = float(request.form.get("price", 0))
                category = request.form.get("category", "")
                business_category = request.form.get("business_category", "")

                # Create product
                product = product_service.create_product(
                    name=name,
                    description=description,
                    price=price,
                    category=category,
                    business_category=business_category,
                )

                if not product:
                    flash(f"שגיאה ביצירת מוצר: {error}", "danger")
                    return redirect(url_for("new_product_page"))

                flash("מוצר נוצר בהצלחה", "success")
                return redirect(url_for("products_page"))

            except Exception as e:
                flash(f"שגיאה ביצירת מוצר: {str(e)}", "danger")
                return redirect(url_for("new_product_page"))

        # GET method
        try:
            return render_template("new_product.html")
        except Exception as e:
            flash(f"שגיאה בטעינת דף מוצר חדש: {str(e)}", "danger")
            return redirect(url_for("products_page"))

    # Order Routes
    @app.route("/order/<int:order_id>", methods=["GET"])
    @login_required
    def view_order(order_id):
        """View order details"""
        try:
            order = Order.query.get_or_404(order_id)
            return render_template("view_order.html", order=order)
        except Exception as e:
            flash(f"שגיאה בטעינת פרטי הזמנה: {str(e)}", "danger")
            return redirect(url_for("orders_page"))

    @app.route("/orders/<int:order_id>/status", methods=["POST"])
    @login_required
    def update_order_status(order_id):
        """Update order status via API"""
        try:
            order = Order.query.get_or_404(order_id)
            data = request.get_json()
            status = data.get("status")

            if status not in ["pending", "processing", "completed", "cancelled"]:
                return jsonify({"success": False, "error": "סטטוס לא תקין"})

            order.status = status
            order.updated_at = israel_now()
            db.session.commit()

            return jsonify({"success": True})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)})

    @app.route("/orders/<int:order_id>/payment-status", methods=["POST"])
    @login_required
    def update_order_payment_status(order_id):
        """Update order payment status via API"""
        try:
            order = Order.query.get_or_404(order_id)
            data = request.get_json()
            payment_status = data.get("payment_status")

            if payment_status not in [
                "unpaid",
                "paid",
                "partial",
                "refunded",
                "failed",
            ]:
                return jsonify({"success": False, "error": "סטטוס תשלום לא תקין"})

            order.payment_status = payment_status
            order.updated_at = israel_now()
            db.session.commit()

            return jsonify({"success": True})
        except Exception as e:
            return jsonify({"success": False, "error": str(e)})

    @app.route("/orders/<int:order_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_order(order_id):
        """Edit an existing order"""
        try:
            order = Order.query.get_or_404(order_id)

            if request.method == "POST":
                # Handle form submission
                try:
                    # Get form data
                    payment_method = request.form.get("payment_method")
                    payment_status = request.form.get("payment_status")
                    shipping_address = request.form.get("shipping_address")
                    notes = request.form.get("notes")

                    # Update order
                    order.payment_method = payment_method
                    order.payment_status = payment_status
                    order.shipping_address = shipping_address
                    order.notes = notes
                    order.updated_at = israel_now()

                    db.session.commit()
                    flash("הזמנה עודכנה בהצלחה", "success")
                    return redirect(url_for("view_order", order_id=order.id))

                except Exception as e:
                    flash(f"שגיאה בעדכון הזמנה: {str(e)}", "danger")
                    return redirect(url_for("edit_order", order_id=order.id))

            # GET method - show edit form
            return render_template("edit_order.html", order=order)

        except Exception as e:
            flash(f"שגיאה בטעינת עמוד עריכה: {str(e)}", "danger")
            return redirect(url_for("orders_page"))

    @app.route("/orders/<int:order_id>/delete", methods=["POST"])
    def delete_order_api(order_id):
        """Delete an order via API"""
        try:
            order = Order.query.get_or_404(order_id)

            # Delete associated order items first
            OrderItem.query.filter_by(order_id=order_id).delete()

            # Delete the order
            db.session.delete(order)
            db.session.commit()

            flash("הזמנה נמחקה בהצלחה", "success")
            return redirect(url_for("orders_page"))

        except Exception as e:
            flash(f"שגיאה במחיקת הזמנה: {str(e)}", "danger")
            return redirect(url_for("orders_page"))

    @app.route("/quote/<int:quote_id>/create-order", methods=["GET", "POST"])
    def create_order_from_quote_route(quote_id):
        """Create an order from an existing quote"""
        try:
            # Get the quote - try PriceQuote first
            quote = PriceQuote.query.get(quote_id)
            if not quote:
                # Fallback to Quote table
                quote = Quote.query.get(quote_id)
                if not quote:
                    flash("הצעת מחיר לא נמצאה", "error")
                    return redirect(url_for("customers_page"))

            # Handle GET request
            if request.method == "GET":
                # Import here to avoid circular imports
                from services.customer_service import get_customer_by_id

                customer = get_customer_by_id(quote.customer_id)
                if not customer:
                    flash("לקוח לא נמצא", "error")
                    return redirect(url_for("customers_page"))

                return render_template(
                    "create_order.html", quote=quote, customer=customer
                )

            # Handle POST request - get form data
            payment_method = request.form.get("payment_method")
            payment_status = request.form.get("payment_status", "unpaid")
            shipping_address = request.form.get("shipping_address")

            # Create order
            order, error = create_order_from_quote(
                quote_id=quote_id,
                payment_method=payment_method,
                payment_status=payment_status,
                shipping_address=shipping_address,
            )

            if not order:
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return (
                        jsonify(
                            {
                                "success": False,
                                "message": f"שגיאה ביצירת הזמנה: {error}",
                            }
                        ),
                        500,
                    )
                flash(f"שגיאה ביצירת הזמנה: {error}", "danger")
                return redirect(
                    url_for("customer_detail", customer_id=quote.customer_id)
                )

            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify(
                    {
                        "success": True,
                        "message": "הזמנה נוצרה בהצלחה מהצעת המחיר",
                        "order_id": order.id,
                        "redirect_url": url_for(
                            "customer_detail", customer_id=quote.customer_id
                        ),
                    }
                )

            flash("הזמנה נוצרה בהצלחה מהצעת המחיר", "success")
            return redirect(url_for("customer_detail", customer_id=quote.customer_id))

        except Exception as e:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return (
                    jsonify(
                        {"success": False, "message": f"שגיאה ביצירת הזמנה: {str(e)}"}
                    ),
                    500,
                )
            flash(f"שגיאה ביצירת הזמנה: {str(e)}", "danger")
            if "quote" in locals() and quote:
                return redirect(
                    url_for("customer_detail", customer_id=quote.customer_id)
                )
            return redirect(url_for("customers_page"))

    @app.route("/order/<int:order_id>/delete", methods=["POST"])
    def delete_order_route(order_id):
        """Delete an order"""
        try:
            order = Order.query.get(order_id)
            if not order:
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return (
                        jsonify({"status": "error", "message": "הזמנה לא נמצאה"}),
                        404,
                    )
                flash("הזמנה לא נמצאה", "error")
                return redirect(url_for("customers_page"))

            customer_id = order.customer_id
            success, error = delete_order(order_id)

            if not success:
                if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                    return (
                        jsonify(
                            {
                                "status": "error",
                                "message": f"שגיאה במחיקת הזמנה: {error}",
                            }
                        ),
                        500,
                    )
                flash(f"שגיאה במחיקת הזמנה: {error}", "danger")
                return redirect(url_for("customer_detail", customer_id=customer_id))

            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return jsonify({"status": "success", "message": "הזמנה נמחקה בהצלחה"})

            flash("הזמנה נמחקה בהצלחה", "success")
            return redirect(url_for("customer_detail", customer_id=customer_id))

        except Exception as e:
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return (
                    jsonify(
                        {"status": "error", "message": f"שגיאה במחיקת הזמנה: {str(e)}"}
                    ),
                    500,
                )

            flash(f"שגיאה במחיקת הזמנה: {str(e)}", "danger")
            try:
                return redirect(
                    url_for("customer_detail", customer_id=order.customer_id)
                )
            except:
                return redirect(url_for("customers_page"))

    # Product Management Routes
    @app.route("/products")
    def products_page():
        """Display products and services page"""
        products = Product.query.all()
        return render_template("products.html", products=products)

    @app.route("/products/create", methods=["POST"])
    def create_product_route():
        """Create a new product"""
        try:
            # Get form data
            name = request.form.get("name")
            description = request.form.get("description")
            price = float(request.form.get("price", 0.0))
            sku = request.form.get("sku")
            category = request.form.get("category")
            business_category = request.form.get("business_category")
            is_service = "is_service" in request.form
            is_active = "is_active" in request.form
            cost = request.form.get("cost")
            if cost:
                cost = float(cost)

            # Import here to avoid circular imports
            # Use product_service instance method

            # Create product
            product = product_service.create_product(
                name=name,
                description=description,
                price=price,
                category=category,
                business_category=business_category,
                is_service=is_service,
                sku=sku,
            )

            if not product:
                flash(f"שגיאה ביצירת מוצר: {error}", "danger")
                return redirect(url_for("products_page"))

            # Additional fields not in the create_product service function
            product.is_active = is_active
            if cost is not None:
                product.cost = cost

            db.session.commit()

            flash("מוצר נוצר בהצלחה", "success")
            return redirect(url_for("products_page"))

        except Exception as e:
            flash(f"שגיאה ביצירת מוצר: {str(e)}", "danger")
            return redirect(url_for("products_page"))

    @app.route("/products/get")
    def get_product():
        """Get product details for editing"""
        try:
            product_id = request.args.get("id")
            if not product_id:
                return (
                    jsonify({"status": "error", "message": "Product ID required"}),
                    400,
                )

            product = Product.query.get(product_id)
            if not product:
                return jsonify({"status": "error", "message": "Product not found"}), 404

            # Convert to dict
            product_data = {
                "id": product.id,
                "name": product.name,
                "description": product.description,
                "price": product.price,
                "sku": product.sku,
                "category": product.category,
                "business_category": product.business_category,
                "is_service": product.is_service,
                "is_active": product.is_active,
                "cost": product.cost,
            }

            return jsonify(product_data)

        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/api/products/<int:product_id>")
    def get_product_api(product_id):
        """Get product details for editing - API endpoint"""
        try:
            product = Product.query.get(product_id)
            if not product:
                return jsonify({"status": "error", "message": "Product not found"}), 404

            # Convert to dict
            product_data = {
                "id": product.id,
                "name": product.name,
                "description": product.description,
                "price": product.price,
                "sku": product.sku,
                "category": product.category,
                "business_category": product.business_category,
                "is_service": product.is_service,
                "is_active": product.is_active,
                "cost": product.cost,
                "sale_price": getattr(product, "sale_price", None),
            }

            return jsonify(product_data)

        except Exception as e:
            logger.error(f"Error fetching product {product_id}: {str(e)}")
            return jsonify({"status": "error", "message": str(e)}), 500

    @app.route("/products/update", methods=["POST"])
    def update_product():
        """Update an existing product"""
        try:
            product_id = request.form.get("product_id")
            if not product_id:
                flash("מזהה מוצר נדרש", "danger")
                return redirect(url_for("products_page"))

            # Get product
            product = Product.query.get(product_id)
            if not product:
                flash("מוצר לא נמצא", "danger")
                return redirect(url_for("products_page"))

            # Update fields
            product.name = request.form.get("name")
            product.description = request.form.get("description")
            product.price = float(request.form.get("price", 0.0))

            # Handle SKU update with uniqueness check
            new_sku = request.form.get("sku", "").strip()
            if new_sku != product.sku:
                # Check if new SKU already exists (only if not empty)
                if (
                    new_sku
                    and Product.query.filter(
                        Product.sku == new_sku, Product.id != product.id
                    ).first()
                ):
                    flash(f'מק"ט {new_sku} כבר קיים במערכת', "danger")
                    return redirect(url_for("products_page"))
                # Set SKU to None if empty, otherwise use the new value
                product.sku = new_sku if new_sku else None

            product.category = request.form.get("category")
            product.business_category = request.form.get("business_category")
            product.is_service = "is_service" in request.form
            product.is_active = "is_active" in request.form

            cost = request.form.get("cost")
            if cost:
                product.cost = float(cost)
            else:
                product.cost = None

            product.updated_at = israel_now()

            db.session.commit()
            flash("מוצר עודכן בהצלחה", "success")
            return redirect(url_for("products_page"))

        except Exception as e:
            flash(f"שגיאה בעדכון מוצר: {str(e)}", "danger")
            return redirect(url_for("products_page"))

    @app.route("/products/delete", methods=["POST"])
    def delete_product_route():
        """Delete a product"""
        try:
            product_id = request.form.get("product_id")
            if not product_id:
                flash("מזהה מוצר נדרש", "danger")
                return redirect(url_for("products_page"))

            # Import here to avoid circular imports
            # Use product_service instance method

            # Try to delete the product
            success = product_service.delete_product(product_id)
            if not success:
                flash(f"שגיאה במחיקת מוצר: {error}", "danger")
                return redirect(url_for("products_page"))

            flash("מוצר נמחק בהצלחה", "success")
            return redirect(url_for("products_page"))

        except Exception as e:
            flash(f"שגיאה במחיקת מוצר: {str(e)}", "danger")
            return redirect(url_for("products_page"))

    @app.route("/api/generate-response", methods=["POST"])
    def generate_response():
        """Generate an AI response based on message analysis"""
        try:
            data = request.get_json()
            message_id = data.get("message_id")
            original_message = data.get("original_message")
            analysis = data.get("analysis", {})

            if not message_id or not original_message:
                return (
                    jsonify(
                        {
                            "status": "error",
                            "message": "נדרש מזהה הודעה ותוכן הודעה מקורית",
                        }
                    ),
                    400,
                )

            # Get the message from database
            message = Message.query.get(message_id)
            if not message:
                return jsonify({"status": "error", "message": "הודעה לא נמצאה"}), 404

            # Get thread information
            thread = Thread.query.get(message.thread_id)
            if not thread:
                return jsonify({"status": "error", "message": "שיחה לא נמצאה"}), 404

            # Get phone number
            phone_number = PhoneNumber.query.get(message.sender_id)
            if not phone_number:
                return (
                    jsonify({"status": "error", "message": "מספר טלפון לא נמצא"}),
                    404,
                )

            # Generate response using LLM service
            try:
                # Prepare context for response generation
                context = {
                    "original_message": original_message,
                    "sentiment": analysis.get("sentiment", "neutral"),
                    "intent": analysis.get("intent", "unknown"),
                    "category": analysis.get("category", "general"),
                    "urgency": analysis.get("urgency", "normal"),
                    "language": analysis.get("language", "hebrew"),
                    "business_category": message.business_category or "general",
                }

                # Use the auto-response service to generate response
                response_text = get_auto_response(
                    message_content=original_message, analysis=context
                )

                if not response_text:
                    return (
                        jsonify(
                            {
                                "status": "error",
                                "message": "לא הצלחתי ליצור תשובה מתאימה",
                            }
                        ),
                        500,
                    )

                return jsonify(
                    {
                        "status": "success",
                        "response": response_text,
                        "thread_id": thread.id,
                        "phone_number": phone_number.number,
                        "message_id": message_id,
                    }
                )

            except Exception as e:
                logger.error(f"Error generating response: {str(e)}")
                return (
                    jsonify(
                        {"status": "error", "message": f"שגיאה ביצירת התשובה: {str(e)}"}
                    ),
                    500,
                )

        except Exception as e:
            logger.error(f"Error in generate_response endpoint: {str(e)}")
            return (
                jsonify(
                    {"status": "error", "message": f"שגיאה בעיבוד הבקשה: {str(e)}"}
                ),
                500,
            )

    @app.route("/send_sms", methods=["POST"])
    @login_required
    @handle_db_session_errors
    def send_sms():
        """Send SMS message via quick reply"""
        try:
            # Get form data
            thread_id = request.form.get("thread_id")
            phone_number = request.form.get("phone_number")
            message = request.form.get("message")

            if not all([thread_id, phone_number, message]):
                return jsonify({"success": False, "message": "חסרים פרטים נדרשים"}), 400

            # Get thread
            thread = Thread.query.get(thread_id)
            if not thread:
                return jsonify({"success": False, "message": "שיחה לא נמצאה"}), 404

            # Get phone number record
            phone_record = PhoneNumber.query.filter_by(number=phone_number).first()
            if not phone_record:
                return jsonify({"success": False, "message": "מספר טלפון לא נמצא"}), 404

            # Send SMS using the SMS service
            from services.sms_service import send_sms as send_sms_service

            try:
                result = send_sms_service(phone_number, message)

                if result.get("success"):
                    # Create outgoing message record
                    outgoing_message = Message(
                        thread_id=thread_id,
                        sender_id=phone_record.id,
                        content=message,
                        direction="outgoing",
                        status="sent",
                    )
                    db.session.add(outgoing_message)
                    db.session.commit()

                    return jsonify({"success": True, "message": "הודעה נשלחה בהצלחה"})
                else:
                    error_message = result.get("error", "שגיאה לא ידועה")
                    return (
                        jsonify(
                            {
                                "success": False,
                                "message": f"שגיאה בשליחת SMS: {error_message}",
                            }
                        ),
                        500,
                    )

            except Exception as e:
                logger.error(f"Error sending SMS: {str(e)}")
                return (
                    jsonify(
                        {"success": False, "message": f"שגיאה בשליחת SMS: {str(e)}"}
                    ),
                    500,
                )

        except Exception as e:
            logger.error(f"Error in send_sms endpoint: {str(e)}")
            return (
                jsonify({"success": False, "message": f"שגיאה בעיבוד הבקשה: {str(e)}"}),
                500,
            )

    @app.route("/api/messages/recent", methods=["GET"])
    def get_recent_messages():
        """Get recent messages for notification polling"""
        # Check if user is authenticated first
        from flask_login import current_user

        if not current_user.is_authenticated:
            return (
                jsonify({"success": False, "not_authenticated": True, "messages": []}),
                200,
            )

        try:
            minutes = request.args.get("minutes", 10, type=int)

            # Get messages from the last N minutes
            from datetime import datetime, timedelta

            cutoff_time = israel_now() - timedelta(minutes=minutes)

            # Get recent messages with sender information
            messages = (
                db.session.query(Message)
                .join(PhoneNumber)
                .filter(Message.sent_at >= cutoff_time)
                .order_by(Message.sent_at.desc())
                .limit(50)
                .all()
            )

            message_data = []
            for msg in messages:
                message_data.append(
                    {
                        "id": msg.id,
                        "content": msg.content,
                        "sender": msg.sender.number if msg.sender else "Unknown",
                        "timestamp": msg.sent_at.isoformat(),
                        "direction": "inbound",  # Most messages are inbound
                    }
                )

            return jsonify(
                {"success": True, "messages": message_data, "count": len(message_data)}
            )

        except Exception as e:
            logger.error(f"Error getting recent messages: {str(e)}")
            return jsonify({"success": False, "error": str(e), "messages": []}), 500

    # API endpoint for campaigns (for dropdowns)
    @app.route("/api/campaigns")
    @login_required
    def api_campaigns():
        """Get campaigns list for dropdowns"""
        try:
            campaigns = (
                Campaign.query.filter_by(status="active").order_by(Campaign.name).all()
            )
            campaigns_data = []
            for campaign in campaigns:
                campaigns_data.append(
                    {
                        "id": campaign.id,
                        "name": campaign.name,
                        "description": campaign.description,
                        "type": campaign.campaign_type,
                        "recipients_count": (
                            len(campaign.recipients)
                            if hasattr(campaign, "recipients")
                            else 0
                        ),
                    }
                )

            return jsonify({"success": True, "campaigns": campaigns_data})
        except Exception as e:
            logger.error(f"Error loading campaigns API: {str(e)}")
            return jsonify({"success": False, "error": "שגיאה בטעינת הקמפיינים"}), 500

    # API endpoint for adding lead to campaign
    @app.route("/api/leads/<int:lead_id>/add-to-campaign", methods=["POST"])
    @login_required
    def api_add_lead_to_campaign(lead_id):
        """Add lead to campaign"""
        try:
            data = request.get_json()
            campaign_id = data.get("campaign_id")

            if not campaign_id:
                return jsonify({"success": False, "error": "קמפיין לא נבחר"}), 400

            lead = Lead.query.get_or_404(lead_id)
            campaign = Campaign.query.get_or_404(campaign_id)

            # Check if lead is already in this campaign
            existing_recipient = CampaignRecipient.query.filter_by(
                campaign_id=campaign_id, phone_number_id=lead.phone_number_id
            ).first()

            if existing_recipient:
                return (
                    jsonify({"success": False, "error": "הליד כבר קיים בקמפיין זה"}),
                    400,
                )

            # Add lead to campaign
            recipient = CampaignRecipient(
                campaign_id=campaign_id,
                phone_number_id=lead.phone_number_id,
                lead_id=lead.id,
                status="pending",
                current_sequence=0,
            )

            db.session.add(recipient)
            db.session.commit()

            logger.info(f"Added lead {lead_id} to campaign {campaign_id}")

            return jsonify(
                {
                    "success": True,
                    "message": f'הליד נוסף לקמפיין "{campaign.name}" בהצלחה',
                }
            )

        except Exception as e:
            logger.error(f"Error adding lead to campaign: {str(e)}")
            db.session.rollback()
            return (
                jsonify({"success": False, "error": "שגיאה בהוספת הליד לקמפיין"}),
                500,
            )

    # API endpoints for bulk operations
    @app.route("/api/leads/bulk_update", methods=["POST"])
    @login_required
    def api_bulk_update_leads():
        """Bulk update leads"""
        try:
            data = request.get_json()
            lead_ids = data.get("lead_ids", [])
            status = data.get("status")

            if not lead_ids:
                return jsonify({"success": False, "error": "לא נבחרו לידים"}), 400

            if not status or status not in [
                "new",
                "contacted",
                "qualified",
                "unqualified",
            ]:
                return jsonify({"success": False, "error": "סטטוס לא תקין"}), 400

            # Update leads
            leads = Lead.query.filter(Lead.id.in_(lead_ids)).all()
            for lead in leads:
                lead.status = status
                lead.updated_at = israel_now()

            db.session.commit()

            return jsonify(
                {"success": True, "message": f"{len(leads)} לידים עודכנו בהצלחה"}
            )

        except Exception as e:
            logger.error(f"Error bulk updating leads: {str(e)}")
            db.session.rollback()
            return jsonify({"success": False, "error": "שגיאה בעדכון לידים"}), 500

    @app.route("/api/leads/bulk_delete", methods=["POST"])
    @login_required
    def api_bulk_delete_leads():
        """Bulk delete leads"""
        try:
            data = request.get_json()
            lead_ids = data.get("lead_ids", [])

            if not lead_ids:
                return jsonify({"success": False, "error": "לא נבחרו לידים"}), 400

            # Delete leads
            leads = Lead.query.filter(Lead.id.in_(lead_ids)).all()
            for lead in leads:
                db.session.delete(lead)

            db.session.commit()

            return jsonify(
                {"success": True, "message": f"{len(leads)} לידים נמחקו בהצלחה"}
            )

        except Exception as e:
            logger.error(f"Error bulk deleting leads: {str(e)}")
            db.session.rollback()
            return jsonify({"success": False, "error": "שגיאה במחיקת לידים"}), 500

    @app.route("/api/customers/bulk_update", methods=["POST"])
    @login_required
    def api_bulk_update_customers():
        """Bulk update customers"""
        try:
            data = request.get_json()
            customer_ids = data.get("customer_ids", [])
            status = data.get("status")

            if not customer_ids:
                return jsonify({"success": False, "error": "לא נבחרו לקוחות"}), 400

            if not status or status not in ["active", "inactive", "former"]:
                return jsonify({"success": False, "error": "סטטוס לא תקין"}), 400

            # Update customers
            customers = Customer.query.filter(Customer.id.in_(customer_ids)).all()
            for customer in customers:
                customer.status = status
                customer.updated_at = israel_now()

            db.session.commit()

            return jsonify(
                {"success": True, "message": f"{len(customers)} לקוחות עודכנו בהצלחה"}
            )

        except Exception as e:
            logger.error(f"Error bulk updating customers: {str(e)}")
            db.session.rollback()
            return jsonify({"success": False, "error": "שגיאה בעדכון לקוחות"}), 500

    @app.route("/api/customers/bulk_delete", methods=["POST"])
    @login_required
    def api_bulk_delete_customers():
        """Bulk delete customers"""
        try:
            data = request.get_json()
            customer_ids = data.get("customer_ids", [])

            if not customer_ids:
                return jsonify({"success": False, "error": "לא נבחרו לקוחות"}), 400

            # Delete customers
            customers = Customer.query.filter(Customer.id.in_(customer_ids)).all()
            for customer in customers:
                db.session.delete(customer)

            db.session.commit()

            return jsonify(
                {"success": True, "message": f"{len(customers)} לקוחות נמחקו בהצלחה"}
            )

        except Exception as e:
            logger.error(f"Error bulk deleting customers: {str(e)}")
            db.session.rollback()
            return jsonify({"success": False, "error": "שגיאה במחיקת לקוחות"}), 500

    @app.route("/api/campaigns/<int:campaign_id>/add_leads", methods=["POST"])
    @login_required
    def api_add_leads_to_campaign(campaign_id):
        """Add multiple leads to campaign"""
        try:
            data = request.get_json()
            lead_ids = data.get("lead_ids", [])

            if not lead_ids:
                return jsonify({"success": False, "error": "לא נבחרו לידים"}), 400

            campaign = Campaign.query.get_or_404(campaign_id)
            leads = Lead.query.filter(Lead.id.in_(lead_ids)).all()

            added_count = 0
            for lead in leads:
                # Check if lead is already in this campaign
                existing_recipient = CampaignRecipient.query.filter_by(
                    campaign_id=campaign_id, phone_number_id=lead.phone_number_id
                ).first()

                if not existing_recipient:
                    # Add lead to campaign
                    recipient = CampaignRecipient(
                        campaign_id=campaign_id,
                        phone_number_id=lead.phone_number_id,
                        lead_id=lead.id,
                        status="pending",
                        current_sequence=0,
                    )
                    db.session.add(recipient)
                    added_count += 1

            db.session.commit()

            return jsonify(
                {
                    "success": True,
                    "message": f"{added_count} לידים נוספו לקמפיין בהצלחה",
                }
            )

        except Exception as e:
            logger.error(f"Error adding leads to campaign: {str(e)}")
            db.session.rollback()
            return (
                jsonify({"success": False, "error": "שגיאה בהוספת לידים לקמפיין"}),
                500,
            )

    @app.route("/api/campaigns/<int:campaign_id>/add_customers", methods=["POST"])
    @login_required
    def api_add_customers_to_campaign(campaign_id):
        """Add multiple customers to campaign"""
        try:
            data = request.get_json()
            customer_ids = data.get("customer_ids", [])

            if not customer_ids:
                return jsonify({"success": False, "error": "לא נבחרו לקוחות"}), 400

            campaign = Campaign.query.get_or_404(campaign_id)
            customers = Customer.query.filter(Customer.id.in_(customer_ids)).all()

            added_count = 0
            for customer in customers:
                # Check if customer is already in this campaign
                existing_recipient = CampaignRecipient.query.filter_by(
                    campaign_id=campaign_id, phone_number_id=customer.phone_number_id
                ).first()

                if not existing_recipient:
                    # Add customer to campaign
                    recipient = CampaignRecipient(
                        campaign_id=campaign_id,
                        phone_number_id=customer.phone_number_id,
                        customer_id=customer.id,
                        status="pending",
                        current_sequence=0,
                    )
                    db.session.add(recipient)
                    added_count += 1

            db.session.commit()

            return jsonify(
                {
                    "success": True,
                    "message": f"{added_count} לקוחות נוספו לקמפיין בהצלחה",
                }
            )

        except Exception as e:
            logger.error(f"Error adding customers to campaign: {str(e)}")
            db.session.rollback()
            return (
                jsonify({"success": False, "error": "שגיאה בהוספת לקוחות לקמפיין"}),
                500,
            )

    @app.route("/api/campaigns/<int:campaign_id>/remove-recipients", methods=["POST"])
    @login_required
    def remove_campaign_recipients(campaign_id):
        """הסרת נמענים מקמפיין קיים"""
        try:
            # CSRF Protection
            try:
                csrf_token = request.headers.get("X-CSRFToken") or request.form.get(
                    "csrf_token"
                )
                if csrf_token:
                    validate_csrf(csrf_token)
                else:
                    return (
                        jsonify({"success": False, "error": "CSRF token required"}),
                        403,
                    )
            except Exception as e:
                logger.warning(f"CSRF validation failed: {str(e)}")
                return jsonify({"success": False, "error": "Invalid CSRF token"}), 403

            # בדיקה שהקמפיין קיים
            campaign = Campaign.query.get_or_404(campaign_id)

            # Authorization check - ensure user is authenticated
            # All authenticated users can modify campaigns (removed restrictive is_admin requirement)
            if not current_user.is_authenticated:
                logger.warning(
                    f"Unauthenticated user attempted to modify campaign {campaign_id}"
                )
                return (
                    jsonify({"success": False, "error": "Authentication required"}),
                    401,
                )

            # קבלת רשימת נמענים להסרה
            data = request.get_json()
            if not data:
                return jsonify({"status": "error", "message": "נתונים לא תקינים"}), 400

            recipient_ids = data.get("recipient_ids", [])
            remove_all = data.get("remove_all", False)

            if not recipient_ids and not remove_all:
                return (
                    jsonify({"status": "error", "message": "לא נבחרו נמענים להסרה"}),
                    400,
                )

            removed_count = 0

            # Use transaction for safer bulk operations
            if remove_all:
                # הסרת כל הנמענים מהקמפיין
                try:
                    removed_count = CampaignRecipient.query.filter_by(
                        campaign_id=campaign_id
                    ).count()
                    if removed_count > 0:
                        CampaignRecipient.query.filter_by(
                            campaign_id=campaign_id
                        ).delete(synchronize_session=False)
                        logger.info(
                            f"Removed all {removed_count} recipients from campaign #{campaign_id}"
                        )
                    else:
                        logger.info(
                            f"No recipients found to remove from campaign #{campaign_id}"
                        )
                except Exception as e:
                    logger.error(f"Error during bulk deletion: {str(e)}")
                    db.session.rollback()
                    return (
                        jsonify({"success": False, "error": "שגיאה במחיקה כמותית"}),
                        500,
                    )
            else:
                # הסרת נמענים ספציפיים with validation
                try:
                    for recipient_id in recipient_ids:
                        # Validate recipient_id is integer
                        if not isinstance(recipient_id, int):
                            logger.warning(
                                f"Invalid recipient_id type: {type(recipient_id)}"
                            )
                            continue

                        recipient = CampaignRecipient.query.filter_by(
                            id=recipient_id, campaign_id=campaign_id
                        ).first()

                        if recipient:
                            # רישום מידע לפני מחיקה
                            recipient_info = f"ID: {recipient.id}"
                            if recipient.lead_id:
                                recipient_info += f", Lead ID: {recipient.lead_id}"
                            elif recipient.customer_id:
                                recipient_info += (
                                    f", Customer ID: {recipient.customer_id}"
                                )

                            db.session.delete(recipient)
                            removed_count += 1
                            logger.info(
                                f"Removed recipient {recipient_info} from campaign #{campaign_id}"
                            )
                        else:
                            logger.warning(
                                f"Recipient {recipient_id} not found in campaign {campaign_id}"
                            )
                except Exception as e:
                    logger.error(f"Error during selective deletion: {str(e)}")
                    db.session.rollback()
                    return (
                        jsonify({"success": False, "error": "שגיאה במחיקה סלקטיבית"}),
                        500,
                    )

            # עדכון סטטיסטיקות הקמפיין
            try:
                remaining_recipients = CampaignRecipient.query.filter_by(
                    campaign_id=campaign_id
                ).count()

                # עדכון tracking data
                if isinstance(campaign.tracking_data, str):
                    tracking_data = json.loads(campaign.tracking_data)
                elif isinstance(campaign.tracking_data, dict):
                    tracking_data = campaign.tracking_data
                else:
                    tracking_data = {}

                tracking_data["total_recipients"] = remaining_recipients
                tracking_data["last_updated"] = datetime.utcnow().isoformat()
                campaign.tracking_data = json.dumps(tracking_data)

            except Exception as e:
                logger.warning(f"Could not update campaign tracking data: {str(e)}")

            db.session.commit()

            # הודעת הצלחה
            if remove_all:
                message = f"הוסרו כל {removed_count} הנמענים מהקמפיין בהצלחה"
            else:
                message = f"הוסרו {removed_count} נמענים מהקמפיין בהצלחה"

            return jsonify(
                {
                    "success": True,
                    "message": message,
                    "removed_count": removed_count,
                    "remaining_recipients": (
                        remaining_recipients
                        if "remaining_recipients" in locals()
                        else 0
                    ),
                }
            )

        except Exception as e:
            logger.error(
                f"Error removing recipients from campaign: {str(e)}", exc_info=True
            )
            db.session.rollback()
            return (
                jsonify({"success": False, "error": f"שגיאה בהסרת נמענים: {str(e)}"}),
                500,
            )

    @app.route(
        "/api/campaigns/<int:campaign_id>/recipient/<int:recipient_id>",
        methods=["DELETE"],
    )
    @login_required
    def remove_single_campaign_recipient(campaign_id, recipient_id):
        """הסרת נמען יחיד מקמפיין"""
        try:
            # CSRF Protection for DELETE requests
            try:
                csrf_token = request.headers.get("X-CSRFToken")
                if csrf_token:
                    validate_csrf(csrf_token)
                else:
                    return (
                        jsonify({"success": False, "error": "CSRF token required"}),
                        403,
                    )
            except Exception as e:
                logger.warning(f"CSRF validation failed for DELETE: {str(e)}")
                return jsonify({"success": False, "error": "Invalid CSRF token"}), 403

            # בדיקה שהקמפיין והנמען קיימים
            campaign = Campaign.query.get_or_404(campaign_id)

            # Authorization check - ensure user is authenticated
            # All authenticated users can modify campaigns (removed restrictive is_admin requirement)
            if not current_user.is_authenticated:
                logger.warning(
                    f"Unauthenticated user attempted to remove recipient {recipient_id} from campaign {campaign_id}"
                )
                return (
                    jsonify({"success": False, "error": "Authentication required"}),
                    401,
                )

            recipient = CampaignRecipient.query.filter_by(
                id=recipient_id, campaign_id=campaign_id
            ).first()

            if not recipient:
                return jsonify({"success": False, "error": "נמען לא נמצא"}), 404

            # מידע על הנמען לפני מחיקה
            recipient_name = "נמען לא מוכר"
            if recipient.lead_id and recipient.lead:
                recipient_name = (
                    recipient.lead.name or recipient.lead.phone_number.number
                )
            elif recipient.customer_id and recipient.customer:
                recipient_name = (
                    recipient.customer.name or recipient.customer.phone_number.number
                )
            elif recipient.phone_number:
                recipient_name = recipient.phone_number.number

            # מחיקת הנמען
            db.session.delete(recipient)

            # עדכון סטטיסטיקות
            remaining_recipients = (
                CampaignRecipient.query.filter_by(campaign_id=campaign_id).count() - 1
            )  # -1 כי עוד לא עשינו commit

            try:
                if isinstance(campaign.tracking_data, str):
                    tracking_data = json.loads(campaign.tracking_data)
                elif isinstance(campaign.tracking_data, dict):
                    tracking_data = campaign.tracking_data
                else:
                    tracking_data = {}

                tracking_data["total_recipients"] = remaining_recipients
                tracking_data["last_updated"] = datetime.utcnow().isoformat()
                campaign.tracking_data = json.dumps(tracking_data)

            except Exception as e:
                logger.warning(f"Could not update campaign tracking data: {str(e)}")

            db.session.commit()

            logger.info(
                f"Removed recipient '{recipient_name}' (ID: {recipient_id}) from campaign #{campaign_id}"
            )

            return jsonify(
                {
                    "success": True,
                    "message": f"הנמען {recipient_name} הוסר מהקמפיין בהצלחה",
                    "remaining_recipients": remaining_recipients,
                }
            )

        except Exception as e:
            logger.error(
                f"Error removing single recipient from campaign: {str(e)}",
                exc_info=True,
            )
            db.session.rollback()
            return (
                jsonify({"success": False, "error": f"שגיאה בהסרת נמען: {str(e)}"}),
                500,
            )

    @app.route(
        "/api/campaigns/<int:campaign_id>/recipient/<int:recipient_id>/soft-delete",
        methods=["POST"],
    )
    @login_required
    def soft_delete_campaign_recipient(campaign_id, recipient_id):
        """מחיקה מיידית של נמען יחיד עם אפשרות ביטול"""
        try:
            # CSRF Protection
            try:
                csrf_token = request.headers.get("X-CSRFToken") or request.form.get(
                    "csrf_token"
                )
                if csrf_token:
                    validate_csrf(csrf_token)
                else:
                    return (
                        jsonify({"success": False, "error": "CSRF token required"}),
                        403,
                    )
            except Exception as e:
                logger.warning(f"CSRF validation failed for soft-delete: {str(e)}")
                return jsonify({"success": False, "error": "Invalid CSRF token"}), 403

            # בדיקה שהקמפיין והנמען קיימים
            campaign = Campaign.query.get_or_404(campaign_id)

            # Authorization check
            if not current_user.is_authenticated:
                logger.warning(
                    f"Unauthenticated user attempted to soft-delete recipient {recipient_id} from campaign {campaign_id}"
                )
                return (
                    jsonify({"success": False, "error": "Authentication required"}),
                    401,
                )

            # RBAC/Ownership check - verify user can access this campaign
            # For now, we'll allow all authenticated users, but this should be refined based on business rules
            # TODO: Add proper ownership/permission checks based on user roles or campaign ownership
            if (
                hasattr(campaign, "created_by")
                and campaign.created_by
                and campaign.created_by != current_user.id
            ):
                if not getattr(current_user, "is_admin", False):
                    logger.warning(
                        f"User {current_user.id} attempted to access campaign {campaign_id} without permission"
                    )
                    return (
                        jsonify(
                            {
                                "success": False,
                                "error": "Access denied to this campaign",
                            }
                        ),
                        403,
                    )

            recipient = CampaignRecipient.query.filter_by(
                id=recipient_id,
                campaign_id=campaign_id,
                deleted_at=None,  # Only non-deleted recipients
            ).first()

            if not recipient:
                return (
                    jsonify({"success": False, "error": "נמען לא נמצא או כבר נמחק"}),
                    404,
                )

            # מידע על הנמען לפני מחיקה
            recipient_name = "נמען לא מוכר"
            if recipient.lead_id and recipient.lead:
                recipient_name = (
                    recipient.lead.name or recipient.lead.phone_number.number
                )
            elif recipient.customer_id and recipient.customer:
                recipient_name = (
                    recipient.customer.name or recipient.customer.phone_number.number
                )
            elif recipient.phone_number:
                recipient_name = recipient.phone_number.number

            # אסוף מידע לפני מחיקה לaudit log
            recipient_data = {
                "id": recipient.id,
                "campaign_id": recipient.campaign_id,
                "recipient_name": recipient_name,
                "lead_id": recipient.lead_id,
                "customer_id": recipient.customer_id,
                "phone_number_id": recipient.phone_number_id,
                "status": recipient.status,
                "added_at": (
                    recipient.added_at.isoformat() if recipient.added_at else None
                ),
                "last_activity": (
                    recipient.last_activity.isoformat()
                    if recipient.last_activity
                    else None
                ),
            }

            # Soft delete - set deleted_at timestamp
            start_time = datetime.utcnow()
            recipient.deleted_at = start_time

            # עדכון סטטיסטיקות - count only non-deleted recipients
            current_count = CampaignRecipient.query.filter_by(
                campaign_id=campaign_id, deleted_at=None
            ).count()
            # Prevent negative numbers - ensure remaining_recipients doesn't go below 0
            remaining_recipients = max(
                0, current_count - 1
            )  # -1 because current recipient will be marked as deleted after commit

            try:
                if isinstance(campaign.tracking_data, str):
                    tracking_data = json.loads(campaign.tracking_data)
                elif isinstance(campaign.tracking_data, dict):
                    tracking_data = campaign.tracking_data
                else:
                    tracking_data = {}

                tracking_data["total_recipients"] = remaining_recipients
                tracking_data["last_updated"] = datetime.utcnow().isoformat()
                campaign.tracking_data = json.dumps(tracking_data)

            except Exception as e:
                logger.warning(f"Could not update campaign tracking data: {str(e)}")

            db.session.commit()

            # רישום פעולה בaudit log
            execution_time = int(
                (datetime.utcnow() - start_time).total_seconds() * 1000
            )
            try:
                AuditService.log_soft_delete(
                    table_name="campaign_recipient",
                    record_id=recipient_id,
                    entity_type="campaign_recipient",
                    entity_data=recipient_data,
                    execution_time_ms=execution_time,
                )
            except Exception as e:
                logger.warning(f"Failed to log audit for soft-delete: {e}")

            logger.info(
                f"Soft-deleted recipient '{recipient_name}' (ID: {recipient_id}) from campaign #{campaign_id}"
            )

            return jsonify(
                {
                    "success": True,
                    "message": f"הנמען {recipient_name} הוסר מהקמפיין",
                    "remaining_recipients": remaining_recipients,
                    "can_undo": True,
                    "undo_deadline": (
                        datetime.utcnow() + timedelta(seconds=10)
                    ).isoformat(),
                }
            )

        except Exception as e:
            logger.error(
                f"Error soft-deleting recipient from campaign: {str(e)}", exc_info=True
            )
            db.session.rollback()
            return (
                jsonify({"success": False, "error": f"שגיאה במחיקת נמען: {str(e)}"}),
                500,
            )

    @app.route("/api/recipients/<int:recipient_id>/undo-delete", methods=["POST"])
    @login_required
    def undo_delete_recipient(recipient_id):
        """ביטול מחיקת נמען תוך 10 שניות"""
        try:
            # CSRF Protection
            try:
                csrf_token = request.headers.get("X-CSRFToken") or request.form.get(
                    "csrf_token"
                )
                if csrf_token:
                    validate_csrf(csrf_token)
                else:
                    return (
                        jsonify({"success": False, "error": "CSRF token required"}),
                        403,
                    )
            except Exception as e:
                logger.warning(f"CSRF validation failed for undo-delete: {str(e)}")
                return jsonify({"success": False, "error": "Invalid CSRF token"}), 403

            # Authorization check
            if not current_user.is_authenticated:
                logger.warning(
                    f"Unauthenticated user attempted to undo delete recipient {recipient_id}"
                )
                return (
                    jsonify({"success": False, "error": "Authentication required"}),
                    401,
                )

            recipient = (
                CampaignRecipient.query.execution_options(include_deleted=True)
                .filter_by(id=recipient_id)
                .first()
            )

            if not recipient:
                return jsonify({"success": False, "error": "נמען לא נמצא"}), 404

            # Idempotency check - if already restored, return success
            if not recipient.deleted_at:
                return (
                    jsonify(
                        {
                            "success": True,
                            "message": "נמען כבר שוחזר",
                            "already_restored": True,
                        }
                    ),
                    200,
                )

            # Check if undo window is still valid (10 seconds using timedelta)
            delete_time = recipient.deleted_at
            current_time = datetime.utcnow()
            undo_window = timedelta(seconds=10)
            time_diff = current_time - delete_time

            if time_diff > undo_window:  # 10 seconds undo window using timedelta
                return (
                    jsonify(
                        {"success": False, "error": "חלון הביטול (10 שניות) פג תוקף"}
                    ),
                    400,
                )

            # מידע על הנמען
            recipient_name = "נמען לא מוכר"
            if recipient.lead_id and recipient.lead:
                recipient_name = (
                    recipient.lead.name or recipient.lead.phone_number.number
                )
            elif recipient.customer_id and recipient.customer:
                recipient_name = (
                    recipient.customer.name or recipient.customer.phone_number.number
                )
            elif recipient.phone_number:
                recipient_name = recipient.phone_number.number

            # אסוף מידע לפני שחזור לaudit log
            recipient_data = {
                "id": recipient.id,
                "campaign_id": recipient.campaign_id,
                "recipient_name": recipient_name,
                "lead_id": recipient.lead_id,
                "customer_id": recipient.customer_id,
                "phone_number_id": recipient.phone_number_id,
                "status": recipient.status,
                "deleted_at": (
                    recipient.deleted_at.isoformat() if recipient.deleted_at else None
                ),
                "delete_duration_seconds": time_diff.total_seconds(),
            }

            # Restore recipient - clear deleted_at
            start_time = datetime.utcnow()
            recipient.deleted_at = None

            # RBAC/Ownership check - verify user can access this campaign
            campaign = Campaign.query.get(recipient.campaign_id)
            if campaign:
                if (
                    hasattr(campaign, "created_by")
                    and campaign.created_by
                    and campaign.created_by != current_user.id
                ):
                    if not getattr(current_user, "is_admin", False):
                        logger.warning(
                            f"User {current_user.id} attempted to access campaign {recipient.campaign_id} without permission"
                        )
                        return (
                            jsonify(
                                {
                                    "success": False,
                                    "error": "Access denied to this campaign",
                                }
                            ),
                            403,
                        )

            # עדכון סטטיסטיקות
            remaining_recipients = CampaignRecipient.query.filter_by(
                campaign_id=recipient.campaign_id, deleted_at=None
            ).count()  # Will include this recipient after commit

            try:
                campaign = Campaign.query.get(recipient.campaign_id)
                if campaign:
                    if isinstance(campaign.tracking_data, str):
                        tracking_data = json.loads(campaign.tracking_data)
                    elif isinstance(campaign.tracking_data, dict):
                        tracking_data = campaign.tracking_data
                    else:
                        tracking_data = {}

                    tracking_data["total_recipients"] = remaining_recipients
                    tracking_data["last_updated"] = datetime.utcnow().isoformat()
                    campaign.tracking_data = json.dumps(tracking_data)

            except Exception as e:
                logger.warning(f"Could not update campaign tracking data: {str(e)}")

            db.session.commit()

            # רישום פעולה בaudit log
            execution_time = int(
                (datetime.utcnow() - start_time).total_seconds() * 1000
            )
            try:
                AuditService.log_undo_delete(
                    table_name="campaign_recipient",
                    record_id=recipient_id,
                    entity_type="campaign_recipient",
                    entity_data=recipient_data,
                    execution_time_ms=execution_time,
                )
            except Exception as e:
                logger.warning(f"Failed to log audit for undo-delete: {e}")

            logger.info(
                f"Restored recipient '{recipient_name}' (ID: {recipient_id}) to campaign #{recipient.campaign_id}"
            )

            return jsonify(
                {
                    "success": True,
                    "message": f"הנמען {recipient_name} שוחזר בהצלחה",
                    "remaining_recipients": remaining_recipients,
                }
            )

        except Exception as e:
            logger.error(f"Error undoing recipient deletion: {str(e)}", exc_info=True)
            db.session.rollback()
            return (
                jsonify({"success": False, "error": f"שגיאה בשחזור נמען: {str(e)}"}),
                500,
            )

    # Lead Categorization Routes
    @app.route("/lead_categorization")
    @app.route("/lead-categorization")  # תמיכה בשני הפורמטים
    @login_required
    def lead_categorization():
        """עמוד מערכת סיווג לידים"""
        try:
            logger.info("Starting lead categorization page request")

            # סטטיסטיקות בסיסיות
            logger.info("Querying total leads count")
            total_leads = Lead.query.count()
            logger.info(f"Total leads: {total_leads}")

            logger.info("Querying categorized leads count")
            categorized_leads = Lead.query.filter(
                Lead.business_category != "general", Lead.business_category.isnot(None)
            ).count()
            logger.info(f"Categorized leads: {categorized_leads}")

            # לידים בעדיפות גבוהה (על בסיס interest_level)
            logger.info("Querying high priority leads")
            try:
                high_priority = Lead.query.filter(Lead.interest_level >= 4).count()
                logger.info(
                    f"High priority leads (from interest_level): {high_priority}"
                )
            except Exception as e:
                # Fallback if query fails
                logger.warning(f"Interest level query failed: {str(e)}")
                high_priority = 0
                logger.info(f"High priority leads (fallback): {high_priority}")

            # מקורות ייחודיים
            logger.info("Querying unique sources count")
            unique_sources = db.session.query(Lead.source).distinct().count()
            logger.info(f"Unique sources: {unique_sources}")

            stats = {
                "total_leads": total_leads,
                "categorized_leads": categorized_leads,
                "high_priority": high_priority,
                "unique_sources": unique_sources,
            }

            logger.info(f"Stats calculated successfully: {stats}")
            # קבלת רשימת המותגים
            brands = Brand.query.filter_by(is_active=True).all()
            brands_data = [
                {
                    "id": b.id,
                    "name": b.name,
                    "code": b.code,
                    "description": b.description,
                }
                for b in brands
            ]

            logger.info("Rendering lead_categorization.html template")

            return render_template(
                "lead_categorization.html", stats=stats, brands=brands_data
            )

        except Exception as e:
            logger.error(f"Error in lead_categorization route: {str(e)}")
            logger.error(f"Exception type: {type(e).__name__}")
            import traceback

            logger.error(f"Full traceback: {traceback.format_exc()}")
            raise e

    @app.route("/api/lead-categorization/analyze", methods=["POST"])
    @login_required
    def analyze_leads():
        """API לניתוח וסיווג לידים"""
        try:
            from lead_categorization_system import LeadCategorizationSystem

            data = request.get_json() or {}
            limit = data.get("limit", 100)  # שונה ל-100 כברירת מחדל הגיונית יותר

            logger.info(f"Starting lead categorization analysis with limit: {limit}")

            system = LeadCategorizationSystem()
            results = system.categorize_all_leads(limit=limit)

            # וודא שהתוצאה מכילה success field
            response = {
                "success": True,
                "total_leads": results.get("total_leads", 0),
                "categorized_leads": results.get("categorized_leads", []),
                "categories_summary": results.get("categories_summary", {}),
                "category_distribution": results.get(
                    "categories_summary", {}
                ),  # עבור הגרף
                "timestamp": results.get("timestamp"),
            }

            logger.info(
                f"Lead categorization analysis completed successfully: {response['total_leads']} leads analyzed"
            )
            return jsonify(response)

        except Exception as e:
            logger.error(f"Error in lead categorization analysis: {str(e)}")
            import traceback

            logger.error(f"Full traceback: {traceback.format_exc()}")
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route("/api/lead-categorization/stats", methods=["GET"])
    @login_required
    def get_lead_categorization_stats():
        """API להחזרת סטטיסטיקות סיווג לידים עדכניות"""
        try:
            logger.info("Getting updated lead categorization stats")

            # סטטיסטיקות בסיסיות - עדכון לחישוב מדויק יותר
            total_leads = Lead.query.count()
            categorized_leads = Lead.query.filter(
                Lead.business_category != "general",
                Lead.business_category.isnot(None),
                Lead.business_category != "",
            ).count()

            # לידים בעדיפות גבוהה
            try:
                high_priority = Lead.query.filter(Lead.interest_level >= 4).count()
            except Exception:
                high_priority = 0

            # מקורות ייחודיים
            unique_sources = db.session.query(Lead.source).distinct().count()

            stats = {
                "total_leads": total_leads,
                "categorized_leads": categorized_leads,
                "high_priority": high_priority,
                "unique_sources": unique_sources,
            }

            logger.info(f"Lead categorization stats retrieved: {stats}")

            return jsonify({"success": True, "stats": stats})

        except Exception as e:
            logger.error(f"Error getting lead categorization stats: {str(e)}")
            return jsonify({"success": False, "error": "שגיאה בטעינת הסטטיסטיקות"}), 500

    @app.route("/api/lead-categorization/update", methods=["POST"])
    @login_required
    def update_lead_categories():
        """API לעדכון קטגוריות בבסיס הנתונים"""
        try:
            from lead_categorization_system import LeadCategorizationSystem

            data = request.get_json() or {}
            apply_changes = data.get("apply_changes", False)
            batch_size = data.get("batch_size", 25)  # באצ' קטן כברירת מחדל

            logger.info(
                f"Starting lead categorization update with apply_changes: {apply_changes}, batch_size: {batch_size}"
            )

            system = LeadCategorizationSystem()
            results = system.update_lead_categories(
                apply_changes=apply_changes, batch_size=batch_size
            )

            # וודא שהתוצאה מכילה success field
            response = {
                "success": True,
                "analyzed": results.get("analyzed", 0),
                "updated_leads": results.get("updated", 0),
                "preview_mode": results.get("preview_mode", True),
            }

            if apply_changes:
                flash(f'עודכנו {results["updated"]} לידים בהצלחה!', "success")
                logger.info(
                    f"Lead categorization update completed: {results['updated']} leads updated"
                )
            else:
                logger.info(
                    f"Lead categorization preview completed: {results['analyzed']} leads analyzed"
                )

            return jsonify(response)

        except Exception as e:
            logger.error(f"Error in lead categorization update: {str(e)}")
            import traceback

            logger.error(f"Full traceback: {traceback.format_exc()}")
            return jsonify({"success": False, "error": str(e)}), 500

    @app.route("/search")
    @login_required
    def global_search():
        """חיפוש גלובלי במערכת"""
        query = request.args.get("q", "").strip()

        if not query:
            flash("נא להזין מילות חיפוש", "warning")
            return redirect(url_for("index"))

        try:
            # חיפוש בלידים
            leads = (
                Lead.query.filter(
                    db.or_(
                        Lead.name.ilike(f"%{query}%"),
                        Lead.email.ilike(f"%{query}%"),
                        Lead.source.ilike(f"%{query}%"),
                        Lead.notes.ilike(f"%{query}%"),
                    )
                )
                .limit(10)
                .all()
            )

            # חיפוש בלקוחות
            customers = (
                Customer.query.filter(
                    db.or_(
                        Customer.name.ilike(f"%{query}%"),
                        Customer.email.ilike(f"%{query}%"),
                        Customer.company_name.ilike(f"%{query}%"),
                    )
                )
                .limit(10)
                .all()
            )

            # חיפוש בהודעות
            messages = (
                Message.query.filter(Message.content.ilike(f"%{query}%"))
                .order_by(Message.sent_at.desc())
                .limit(10)
                .all()
            )

            # חיפוש במוצרים
            products = (
                Product.query.filter(
                    db.or_(
                        Product.name.ilike(f"%{query}%"),
                        Product.description.ilike(f"%{query}%"),
                    )
                )
                .filter_by(is_active=True)
                .limit(10)
                .all()
            )

            # חיפוש בקמפיינים
            campaigns = (
                Campaign.query.filter(
                    db.or_(
                        Campaign.name.ilike(f"%{query}%"),
                        Campaign.description.ilike(f"%{query}%"),
                    )
                )
                .limit(10)
                .all()
            )

            # ספירה של סה"כ תוצאות
            total_results = (
                len(leads)
                + len(customers)
                + len(messages)
                + len(products)
                + len(campaigns)
            )

            return render_template(
                "search_results.html",
                query=query,
                leads=leads,
                customers=customers,
                messages=messages,
                products=products,
                campaigns=campaigns,
                total_results=total_results,
            )

        except Exception as e:
            logger.error(f"Error in global search: {str(e)}")
            flash("שגיאה בחיפוש", "error")
            return redirect(url_for("index"))

    @app.route("/leads/<int:lead_id>/inline-update", methods=["POST"])
    @login_required
    def inline_update_lead(lead_id):
        """מחדית עדכון שדה של ליד בעריכה מיידית"""
        try:
            # בדיקת קיום הליד
            lead = Lead.query.get_or_404(lead_id)

            # חילוץ נתונים מהבקשה
            data = request.get_json() or {}
            field_name = data.get("field")
            new_value = data.get("value", "").strip()

            if not field_name:
                return jsonify({"success": False, "error": "שם השדה חסר"}), 400

            # רשימת שדות מותרים לעדכון (אבטחה)
            allowed_fields = {
                "name",
                "email",
                "phone_number",
                "status",
                "business_category",
                "brand_id",
                "notes",
                "source",
                "assigned_to",
            }

            if field_name not in allowed_fields:
                return (
                    jsonify(
                        {"success": False, "error": f"שדה {field_name} לא מותר לעדכון"}
                    ),
                    400,
                )

            # validation לפי סוג השדה
            if field_name == "email" and new_value:
                import re

                email_pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
                if not re.match(email_pattern, new_value):
                    return (
                        jsonify({"success": False, "error": "כתובת אימייל לא תקינה"}),
                        400,
                    )

            if field_name == "status":
                allowed_statuses = [
                    "new",
                    "contacted",
                    "qualified",
                    "converted",
                    "unqualified",
                ]
                if new_value not in allowed_statuses:
                    return jsonify({"success": False, "error": "סטטוס לא תקין"}), 400

            if field_name == "business_category":
                allowed_categories = [
                    "real_estate",
                    "web_development",
                    "education",
                    "general",
                ]
                if new_value not in allowed_categories:
                    return (
                        jsonify({"success": False, "error": "קטגורית עסק לא תקינה"}),
                        400,
                    )

            if field_name == "brand_id":
                if new_value:
                    try:
                        brand_id = int(new_value)
                        brand = Brand.query.get(brand_id)
                        if not brand:
                            return (
                                jsonify({"success": False, "error": "מותג לא קיים"}),
                                400,
                            )
                        new_value = brand_id
                    except (ValueError, TypeError):
                        return (
                            jsonify({"success": False, "error": "מזהה מותג לא תקין"}),
                            400,
                        )
                else:
                    new_value = None

            # עדכון הליד
            old_value = getattr(lead, field_name, None)

            # טיפול מיוחד בטלפון
            if field_name == "phone_number":
                if new_value:
                    phone = PhoneNumber.query.filter_by(number=new_value).first()
                    if not phone:
                        phone = PhoneNumber(number=new_value)
                        db.session.add(phone)
                        db.session.commit()
                    setattr(lead, "phone_number_id", phone.id)
                else:
                    setattr(lead, "phone_number_id", None)
            else:
                # עדכון שדה רגיל
                setattr(lead, field_name, new_value if new_value else None)

            # שמירה
            lead.updated_at = israel_now()
            db.session.commit()

            logger.info(
                f"עדכון מיידי של ליד #{lead.id}: {field_name} = '{new_value}' (היה: '{old_value}')"
            )

            # מחזיר את הערך המעודכן למסך
            display_value = new_value
            if field_name == "status":
                status_labels = {
                    "new": "חדש",
                    "contacted": "נוצר קשר",
                    "qualified": "כשיר",
                    "converted": "הומר",
                    "unqualified": "לא מתאים",
                }
                display_value = status_labels.get(new_value, new_value)
            elif field_name == "business_category":
                category_labels = {
                    "real_estate": 'נדל"ן',
                    "web_development": "פיתוח אתרים",
                    "education": "הדרכות",
                    "general": "כללי",
                }
                display_value = category_labels.get(new_value, new_value)
            elif field_name == "brand_id" and new_value:
                brand = Brand.query.get(new_value)
                display_value = brand.name if brand else new_value

            return jsonify(
                {
                    "success": True,
                    "message": "שדה עודכן בהצלחה",
                    "field": field_name,
                    "value": new_value,
                    "display_value": display_value,
                    "lead_id": lead_id,
                }
            )

        except Exception as e:
            db.session.rollback()
            logger.error(
                f"שגיאה בעדכון מיידי של ליד #{lead_id}: {str(e)}", exc_info=True
            )
            return jsonify({"success": False, "error": f"שגיאה בעדכון: {str(e)}"}), 500
