"""
נתיבים לקבלת מיילים נכנסים
ניהול תיבות דואר נכנסותและการประมวลผล
"""

import logging
from flask import Blueprint, request, jsonify, render_template, flash, redirect, url_for
from flask_login import login_required, current_user
from datetime import datetime
import base64
import json

from models import Customer, Lead, Brand, db
from models_email import (
    EmailTemplate,
    EmailCampaign,
    EmailMessage,
    EmailUnsubscribe,
    EmailSettings,
    EmailStatus,
)
from services.email_service import email_service
from services.datetime_service import now as local_now

logger = logging.getLogger(__name__)

# יצירת Blueprint
email_incoming_bp = Blueprint("email_incoming", __name__, url_prefix="/email/incoming")


@email_incoming_bp.route("/webhook", methods=["POST"])
def email_webhook():
    """
    Webhook לקבלת מיילים נכנסים
    תומך בפורמטים שונים של ספקי מיילים
    """
    try:
        logger.info("📥 Email webhook received")

        # קבלת הנתונים מה-webhook
        data = request.get_json() or request.form.to_dict()
        logger.info(f"📥 Webhook data: {data}")

        # ניסיון לחלץ את פרטי המייל מהפורמטים השונים
        email_data = extract_email_data(data)

        if not email_data:
            logger.error("❌ Failed to extract email data from webhook")
            return jsonify({"success": False, "error": "לא ניתן לחלץ נתוני מייל"}), 400

        # עיבוד המייל הנכנס
        success = process_incoming_email(email_data)

        if success:
            logger.info("✅ Email webhook processed successfully")
            return jsonify({"success": True, "message": "המייל נקלט בהצלחה"})
        else:
            logger.error("❌ Failed to process incoming email")
            return jsonify({"success": False, "error": "שגיאה בעיבוד המייל"}), 500

    except Exception as e:
        logger.error(f"❌ Error in email webhook: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500


@email_incoming_bp.route("/receive-test", methods=["POST"])
@login_required
def receive_test_email():
    """
    נקודת קצה לבדיקת קבלת מיילים
    """
    try:
        data = request.get_json()

        email_data = {
            "from_email": data.get("from_email", "test@example.com"),
            "from_name": data.get("from_name", "מבחן"),
            "to_email": data.get("to_email", "info@bdnhost.net"),
            "to_name": data.get("to_name", "BDNHOST"),
            "subject": data.get("subject", "מייל מבחן"),
            "body_text": data.get("body_text", "זוהי הודעת מבחן"),
            "body_html": data.get("body_html", ""),
            "received_at": local_now(),
            "message_id": data.get("message_id", "test-message-id"),
        }

        success = process_incoming_email(email_data)

        if success:
            return jsonify({"success": True, "message": "מייל מבחן נקלט בהצלחה"})
        else:
            return jsonify({"success": False, "error": "שגיאה בעיבוד המייל"}), 500

    except Exception as e:
        logger.error(f"❌ Error in test email receive: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500


@email_incoming_bp.route("/inbox")
@login_required
def email_inbox():
    """
    תיבת דואר נכנס
    """
    try:
        page = request.args.get("page", 1, type=int)
        per_page = 20

        # קבלת כל המיילים הנכנסים
        incoming_emails = (
            EmailMessage.query.filter(
                EmailMessage.recipient_email
                == current_user.email  # נצטרך להתאים למודל המשתמש
            )
            .order_by(EmailMessage.created_at.desc())
            .paginate(page=page, per_page=per_page, error_out=False)
        )

        return render_template("email/inbox.html", emails=incoming_emails)

    except Exception as e:
        logger.error(f"❌ Error loading email inbox: {str(e)}")
        flash(f"שגיאה בטעינת תיבת הדואר: {str(e)}", "danger")
        return render_template("email/inbox.html", emails=None)


@email_incoming_bp.route("/inbox/<int:email_id>")
@login_required
def view_email(email_id):
    """
    צפייה במייל ספציפי
    """
    try:
        email_message = EmailMessage.query.get_or_404(email_id)

        # סימון כנקרא אם הוא לא נקרא עדיין
        if email_message.status == EmailStatus.SENT:
            email_message.status = EmailStatus.OPENED
            email_message.opened_at = local_now()
            email_message.updated_at = local_now()
            db.session.commit()

        return render_template("email/view_email.html", email=email_message)

    except Exception as e:
        logger.error(f"❌ Error viewing email {email_id}: {str(e)}")
        flash(f"שגיאה בטעינת המייל: {str(e)}", "danger")
        return redirect(url_for("email_incoming.email_inbox"))


def extract_email_data(data):
    """
    חילוץ נתוני מייל מפורמטים שונים
    """
    try:
        email_data = {}

        # פורמט SendGrid Inbound Parse
        if "from" in data and "subject" in data:
            email_data["from_email"] = data.get("from")
            email_data["from_name"] = data.get("from", "").split("<")[0].strip()
            email_data["to_email"] = data.get("to", "")
            email_data["subject"] = data.get("subject", "")

            # גוף ההודעה
            email_data["body_text"] = data.get("text", "")
            email_data["body_html"] = data.get("html", "")

            # מידע נוסף
            email_data["message_id"] = data.get("message_id", "")
            email_data["received_at"] = local_now()

        # פורמט Mailgun
        elif "sender" in data and "subject" in data:
            email_data["from_email"] = data.get("sender")
            email_data["from_name"] = data.get("sender", "").split("<")[0].strip()
            email_data["to_email"] = data.get("recipient", "")
            email_data["subject"] = data.get("subject", "")

            # גוף ההודעה
            email_data["body_text"] = data.get("body-plain", "")
            email_data["body_html"] = data.get("body-html", "")

            # מידע נוסף
            email_data["message_id"] = data.get("message-id", "")
            email_data["received_at"] = local_now()

        # פורמט SMTP2GO
        elif "from_address" in data:
            email_data["from_email"] = data.get("from_address")
            email_data["from_name"] = data.get("from_name", "")
            email_data["to_email"] = data.get("to_address", "")
            email_data["subject"] = data.get("subject", "")

            # גוף ההודעה
            email_data["body_text"] = data.get("text_body", "")
            email_data["body_html"] = data.get("html_body", "")

            # מידע נוסף
            email_data["message_id"] = data.get("message_id", "")
            email_data["received_at"] = local_now()

        # פורמט בסיסי
        elif "from_email" in data:
            email_data = {
                "from_email": data.get("from_email"),
                "from_name": data.get("from_name", ""),
                "to_email": data.get("to_email", ""),
                "subject": data.get("subject", ""),
                "body_text": data.get("body_text", ""),
                "body_html": data.get("body_html", ""),
                "message_id": data.get("message_id", ""),
                "received_at": data.get("received_at", local_now()),
            }

        else:
            logger.warning(f"❌ Unknown email format: {data}")
            return None

        # ניקוי נתונים
        if email_data.get("from_email"):
            # חילוץ כתובת מייל מטקסט כמו "שם <email@domain.com>"
            import re

            email_match = re.search(r"<([^>]+)>", email_data["from_email"])
            if email_match:
                email_data["from_email"] = email_match.group(1)
            else:
                # אם אין סוגריים, נסה לחלץ כתובת מייל פשוטה
                email_simple = re.search(
                    r"[\w\.-]+@[\w\.-]+\.\w+", email_data["from_email"]
                )
                if email_simple:
                    email_data["from_email"] = email_simple.group(0)

        logger.info(f"✅ Extracted email data: {email_data}")
        return email_data

    except Exception as e:
        logger.error(f"❌ Error extracting email data: {str(e)}")
        return None


def process_incoming_email(email_data):
    """
    עיבוד מייל נכנס
    """
    try:
        logger.info(f"🔄 Processing incoming email from {email_data.get('from_email')}")

        # טיפול בתאריך
        received_at = email_data.get("received_at")
        if isinstance(received_at, str):
            # אם זה מחרוזת, נמיר ל-date object
            from datetime import datetime

            try:
                received_at = datetime.fromisoformat(received_at.replace(" ", "T"))
            except:
                received_at = local_now()
        elif not received_at:
            received_at = local_now()

        # יצירת רשומת מייל במסד הנתונים
        email_message = EmailMessage(
            recipient_email=email_data.get("to_email", ""),
            recipient_name=email_data.get("to_name", ""),
            sender_email=email_data.get("from_email", ""),
            sender_name=email_data.get("from_name", ""),
            subject=email_data.get("subject", ""),
            text_content=email_data.get("body_text", ""),
            html_content=email_data.get("body_html", ""),
            status=EmailStatus.RECEIVED,
            created_at=received_at,
        )

        db.session.add(email_message)
        db.session.commit()

        # ניסיון לקשר ללקוח או ליד קיים
        link_to_customer_or_lead(email_message)

        # ניסיון לענות אוטומטית אם יש הגדרות מתאימות
        auto_respond_if_needed(email_message)

        logger.info(f"✅ Email processed successfully: {email_message.id}")
        return True

    except Exception as e:
        logger.error(f"❌ Error processing incoming email: {str(e)}")
        db.session.rollback()
        return False


def link_to_customer_or_lead(email_message):
    """
    קישור מייל ללקוח או ליד קיים
    """
    try:
        # חיפוש לקוח לפי כתובת מייל
        customer = Customer.query.filter_by(email=email_message.sender_email).first()
        if customer:
            email_message.customer_id = customer.id
            db.session.commit()
            logger.info(f"🔗 Linked email to customer: {customer.id}")
            return

        # חיפוש ליד לפי כתובת מייל
        lead = Lead.query.filter_by(email=email_message.sender_email).first()
        if lead:
            email_message.lead_id = lead.id
            db.session.commit()
            logger.info(f"🔗 Linked email to lead: {lead.id}")
            return

        # אם לא נמצא לקוח או ליד, צור ליד חדש
        create_new_lead_from_email(email_message)

    except Exception as e:
        logger.error(f"❌ Error linking email to customer/lead: {str(e)}")


def create_new_lead_from_email(email_message):
    """
    יצירת ליד חדש ממייל נכנס
    """
    try:
        # יצירת ליד חדש
        lead = Lead(
            name=email_message.sender_name or email_message.sender_email.split("@")[0],
            email=email_message.sender_email,
            source="email_inbound",
            business_category="general",  # נצטרך לשייך לקטגוריה מתאימה
            status="new",
        )

        db.session.add(lead)
        db.session.flush()  # כדי לקבל ID

        # קישור המייל לליד
        email_message.lead_id = lead.id
        db.session.commit()

        logger.info(f"🆕 Created new lead from email: {lead.id}")

    except Exception as e:
        logger.error(f"❌ Error creating lead from email: {str(e)}")


def auto_respond_if_needed(email_message):
    """
    תגובה אוטומטית אם יש הגדרות מתאימות
    """
    try:
        # כאן נוכל להוסיף לוגיקה לתגובה אוטומטית
        # לדוגמה, אם זה מייל ראשון מלקוח פוטנציאלי

        # לעת עתה נשאיר ריק - נרחיב בהמשך
        pass

    except Exception as e:
        logger.error(f"❌ Error in auto response: {str(e)}")


def register_email_incoming_routes(app):
    """
    רישום נתיבי קבלת מיילים
    """
    try:
        app.register_blueprint(email_incoming_bp)
        logger.info("✅ Email incoming routes registered successfully")
        return True
    except Exception as e:
        logger.error(f"❌ Failed to register email incoming routes: {str(e)}")
        return False
