"""
שירות מייל מתקדם עם SMTP
ניהול שליחת מיילים, תבניות וקמפיינים באמצעות שרת SMTP
"""

import logging
import os
import secrets
import smtplib
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr
from flask import current_app

# SendGrid support - blueprint:python_sendgrid integration
try:
    from sendgrid import SendGridAPIClient
    from sendgrid.helpers.mail import Mail, Email, To, Content

    SENDGRID_AVAILABLE = True
except ImportError:
    SENDGRID_AVAILABLE = False

# HTTP-based SendGrid implementation for Replit
import requests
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
from services.datetime_service import now as local_now

logger = logging.getLogger(__name__)


class EmailService:
    """שירות מייל מתקדם עם SMTP"""

    def __init__(self):
        self.smtp_settings = None
        self.sendgrid_api_key = None
        self.settings = None
        self._init_email_service()

    def _init_email_service(self):
        """אתחול שירותי מייל - SendGrid או SMTP"""
        try:
            # בדיקה ראשונה - האם יש SendGrid API Key?
            self.sendgrid_api_key = os.environ.get("SENDGRID_API_KEY")
            if self.sendgrid_api_key and SENDGRID_AVAILABLE:
                logger.info("✅ SendGrid API detected and available")
                return
            elif self.sendgrid_api_key and not SENDGRID_AVAILABLE:
                logger.warning("⚠️ SendGrid API key found but package not installed")

            # קבלת הגדרות מהמסד
            self.settings = EmailSettings.get_settings()

            # בדיקה אם יש הגדרות SMTP במסד הנתונים
            if (
                self.settings
                and self.settings.smtp_server
                and self.settings.smtp_server.strip()
                and self.settings.smtp_server != "localhost"
            ):

                # שימוש בהגדרות מהמסד
                self.smtp_settings = {
                    "smtp_server": self.settings.smtp_server,
                    "smtp_port": self.settings.smtp_port or 587,
                    "smtp_username": self.settings.smtp_username or "yaaqovb@gmail.com",
                    "smtp_password": self.settings.smtp_password or "",
                    "use_tls": (
                        self.settings.smtp_use_tls
                        if self.settings.smtp_use_tls is not None
                        else True
                    ),
                    "from_email": self.settings.smtp_from_email or "yaaqovb@gmail.com",
                    "from_name": self.settings.smtp_from_name or "BDNHOST",
                }
                logger.info(
                    f"SMTP settings loaded from database: {self.smtp_settings['smtp_server']}:{self.smtp_settings['smtp_port']}"
                )

            elif (
                os.environ.get("SMTP_SERVER")
                and os.environ.get("SMTP_SERVER").strip() != "localhost"
            ):
                # שימוש במשתני סביבה אם הם מוגדרים
                self.smtp_settings = {
                    "smtp_server": os.environ.get("SMTP_SERVER"),
                    "smtp_port": int(os.environ.get("SMTP_PORT", "587")),
                    "smtp_username": os.environ.get(
                        "SMTP_USERNAME", "yaaqovb@gmail.com"
                    ),
                    "smtp_password": os.environ.get("SMTP_PASSWORD", ""),
                    "use_tls": os.environ.get("SMTP_USE_TLS", "True").lower() == "true",
                    "from_email": "yaaqovb@gmail.com",
                    "from_name": "BDNHOST",
                }
                logger.info(
                    f"SMTP settings loaded from environment: {self.smtp_settings['smtp_server']}:{self.smtp_settings['smtp_port']}"
                )

            else:
                # אין הגדרות SMTP תקינות
                logger.warning(
                    "No valid SMTP configuration found - email service will be disabled"
                )
                self.smtp_settings = None
                return

            logger.info("SMTP settings initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize email service: {str(e)}")
            self.smtp_settings = None
            self.sendgrid_api_key = None

    def is_available(self) -> bool:
        """בדיקה אם שירות המייל זמין"""
        # בדיקה ראשונה - SendGrid HTTP API (אם יש API key)
        if self.sendgrid_api_key:
            return True

        # בדיקה שנייה - SMTP (אם SendGrid לא זמין)
        if self.smtp_settings is None:
            return False

        # בדיקה מהירה של חיבור לשרת SMTP
        try:
            import socket

            with socket.create_connection(
                (self.smtp_settings["smtp_server"], self.smtp_settings["smtp_port"]),
                timeout=3,
            ):
                pass
            return True
        except:
            logger.warning(
                f"SMTP server {self.smtp_settings['smtp_server']}:{self.smtp_settings['smtp_port']} is not accessible"
            )
            return False

    def send_email(
        self,
        recipient_email: str,
        subject: str,
        html_content: str = None,
        text_content: str = None,
        sender_name: str = None,
        sender_email: str = None,
        recipient_name: str = None,
        customer_id: int = None,
        lead_id: int = None,
        brand_id: int = None,
        campaign_id: int = None,
    ) -> Tuple[bool, str]:
        """
        שליחת מייל בודד באמצעות SendGrid או SMTP

        Returns:
            Tuple[bool, str]: (success, message/error)
        """
        # בדיקה אם יש SendGrid - תמיד נשתמש ב-HTTP API (SMTP חסום ב-Replit)
        if self.sendgrid_api_key or (
            self.smtp_settings
            and self.smtp_settings.get("smtp_server") == "smtp.sendgrid.net"
            and self.smtp_settings.get("smtp_username") == "apikey"
        ):
            # השתמש ב-SendGrid HTTP API (SMTP חסום ב-Replit)
            return self._send_via_sendgrid_http(
                recipient_email,
                subject,
                html_content,
                text_content,
                sender_name,
                sender_email,
                recipient_name,
                customer_id,
                lead_id,
                brand_id,
                campaign_id,
            )

        # אחרת, השתמש ב-SMTP
        if self.sendgrid_api_key and not SENDGRID_AVAILABLE:
            logger.warning(
                "SendGrid API key found but package not installed - using SMTP fallback"
            )

        # בדיקה אם SMTP זמין
        if not self.smtp_settings:
            return (
                False,
                "שירות המייל לא זמין - יש להגדיר שרת SMTP תקין או להתקין חבילת SendGrid.",
            )

        # בדיקת חיבור SMTP
        try:
            import socket

            with socket.create_connection(
                (self.smtp_settings["smtp_server"], self.smtp_settings["smtp_port"]),
                timeout=3,
            ):
                pass
        except:
            return (
                False,
                f"שרת SMTP {self.smtp_settings['smtp_server']}:{self.smtp_settings['smtp_port']} לא נגיש. ייתכן שReplit חוסם חיבורי SMTP יוצאים.",
            )

        # בדיקת ביטול הרשמה
        if EmailUnsubscribe.is_unsubscribed(recipient_email):
            logger.info(f"Email {recipient_email} is unsubscribed - skipping")
            return False, "הכתובת מבוטלת מההרשמה"

        try:
            # הגדרות שולח
            if not sender_name:
                sender_name = self.smtp_settings["from_name"]
            if not sender_email:
                sender_email = self.smtp_settings["from_email"]

            # יצירת המייל
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = formataddr((sender_name, sender_email))
            msg["To"] = formataddr((recipient_name or "", recipient_email))

            # הוספת תוכן
            if text_content:
                part1 = MIMEText(text_content, "plain", "utf-8")
                msg.attach(part1)

            if html_content:
                part2 = MIMEText(html_content, "html", "utf-8")
                msg.attach(part2)

            if not html_content and not text_content:
                return False, "חסר תוכן למייל"

            # יצירת tracking ID
            tracking_id = f"email_{secrets.token_urlsafe(16)}"

            # שמירת המייל במסד הנתונים לפני השליחה
            email_message = EmailMessage(
                campaign_id=campaign_id,
                brand_id=brand_id,
                recipient_email=recipient_email,
                recipient_name=recipient_name or "",
                customer_id=customer_id,
                lead_id=lead_id,
                sender_name=sender_name,
                sender_email=sender_email,
                subject=subject,
                html_content=html_content,
                text_content=text_content,
                tracking_id=tracking_id,
                status=EmailStatus.PENDING,
            )

            db.session.add(email_message)
            db.session.flush()  # כדי לקבל ID

            # שליחה באמצעות SMTP
            try:
                # בחירת סוג החיבור לפי הפורט
                if self.smtp_settings["smtp_port"] == 465:
                    # SSL connection for port 465
                    with smtplib.SMTP_SSL(
                        self.smtp_settings["smtp_server"],
                        self.smtp_settings["smtp_port"],
                    ) as server:
                        # אימות אם יש סיסמה
                        if self.smtp_settings["smtp_password"]:
                            server.login(
                                self.smtp_settings["smtp_username"],
                                self.smtp_settings["smtp_password"],
                            )

                        # שליחת המייל
                        server.send_message(msg)
                else:
                    # TLS connection for ports 587/25
                    with smtplib.SMTP(
                        self.smtp_settings["smtp_server"],
                        self.smtp_settings["smtp_port"],
                    ) as server:
                        if self.smtp_settings["use_tls"]:
                            server.starttls()

                        # אימות אם יש סיסמה
                        if self.smtp_settings["smtp_password"]:
                            server.login(
                                self.smtp_settings["smtp_username"],
                                self.smtp_settings["smtp_password"],
                            )

                        # שליחת המייל
                        server.send_message(msg)

                # סימון כנשלח
                email_message.mark_as_sent()
                db.session.commit()

                logger.info(f"Email sent successfully to {recipient_email} via SMTP")
                return True, f"המייל נשלח בהצלחה ל-{recipient_email}"

            except smtplib.SMTPException as smtp_error:
                # סימון כנכשל
                email_message.mark_as_failed(f"SMTP error: {str(smtp_error)}")
                db.session.commit()

                logger.error(f"SMTP error: {str(smtp_error)}")
                return False, f"שגיאת SMTP: {str(smtp_error)}"

        except Exception as e:
            if "email_message" in locals():
                email_message.mark_as_failed(str(e))
                db.session.commit()

            logger.error(f"Email sending failed: {str(e)}")
            return False, f"שגיאה בשליחת המייל: {str(e)}"

    def _send_via_sendgrid(
        self,
        recipient_email: str,
        subject: str,
        html_content: str = None,
        text_content: str = None,
        sender_name: str = None,
        sender_email: str = None,
        recipient_name: str = None,
        customer_id: int = None,
        lead_id: int = None,
        brand_id: int = None,
        campaign_id: int = None,
    ) -> Tuple[bool, str]:
        """שליחת מייל דרך SendGrid API - blueprint:python_sendgrid integration"""

        # בדיקת ביטול הרשמה
        if EmailUnsubscribe.is_unsubscribed(recipient_email):
            logger.info(f"Email {recipient_email} is unsubscribed - skipping")
            return False, "הכתובת מבוטלת מההרשמה"

        try:
            # הגדרות ברירת מחדל
            if not sender_name:
                sender_name = "BDNHOST"
            if not sender_email:
                sender_email = "info@bdnhost.net"

            # שליחה דרך HTTP API (יציב יותר מהחבילה)
            import requests
            import json

            url = "https://api.sendgrid.com/v3/mail/send"
            headers = {
                "Authorization": f"Bearer {self.sendgrid_api_key}",
                "Content-Type": "application/json",
            }

            # יצירת תוכן המייל
            content = []
            if text_content:
                content.append({"type": "text/plain", "value": text_content})
            if html_content:
                content.append({"type": "text/html", "value": html_content})
            if not content:  # אם אין תוכן, השתמש בנושא
                content.append({"type": "text/plain", "value": subject})

            data = {
                "personalizations": [
                    {
                        "to": [
                            {
                                "email": recipient_email,
                                "name": recipient_name or recipient_email,
                            }
                        ]
                    }
                ],
                "from": {"email": sender_email, "name": sender_name},
                "subject": subject,
                "content": content,
            }

            # רישום המייל במסד הנתונים
            email_message = EmailMessage(
                recipient_email=recipient_email,
                recipient_name=recipient_name,
                subject=subject,
                html_content=html_content,
                text_content=text_content,
                sender_email=sender_email,
                sender_name=sender_name,
                customer_id=customer_id,
                lead_id=lead_id,
                brand_id=brand_id,
                campaign_id=campaign_id,
                status=EmailStatus.PENDING,
                provider="sendgrid",
            )
            db.session.add(email_message)
            db.session.commit()

            # שליחת המייל
            response = requests.post(url, headers=headers, json=data)

            if response.status_code == 202:  # SendGrid success code
                email_message.mark_as_sent()
                db.session.commit()
                logger.info(f"✅ SendGrid email sent successfully to {recipient_email}")
                return True, f"מייל נשלח בהצלחה ל-{recipient_email} דרך SendGrid"
            else:
                error_msg = f"SendGrid error: {response.status_code} - {response.text}"
                email_message.mark_as_failed(error_msg)
                db.session.commit()
                logger.error(error_msg)
                return False, f"שגיאה בשליחת מייל: {response.status_code}"

        except Exception as e:
            if "email_message" in locals():
                email_message.mark_as_failed(str(e))
                db.session.commit()
            logger.error(f"SendGrid error: {str(e)}")
            return False, f"שגיאה בשליחת מייל דרך SendGrid: {str(e)}"

    def send_template_email(
        self,
        recipient_email: str,
        template_id: int,
        variables: Dict[str, str] = None,
        recipient_name: str = None,
        customer_id: int = None,
        lead_id: int = None,
        campaign_id: int = None,
    ) -> Tuple[bool, str]:
        """
        שליחת מייל על בסיס תבנית

        Returns:
            Tuple[bool, str]: (success, message/error)
        """
        try:
            # קבלת התבנית
            template = EmailTemplate.query.get(template_id)
            if not template:
                return False, "תבנית המייל לא נמצאה"

            if not template.is_active:
                return False, "התבנית לא פעילה"

            # הכנת המשתנים
            if not variables:
                variables = {}

            # הוספת משתנים בסיסיים
            variables.setdefault("recipient_name", recipient_name or "לקוח יקר")
            variables.setdefault("company_name", "BDNHOST")
            variables.setdefault("current_date", local_now().strftime("%d/%m/%Y"))

            # רינדור התוכן
            subject = template.render_subject(variables)
            html_content = template.render_content(variables, "html")
            text_content = template.render_content(variables, "text")

            # שליחה
            return self.send_email(
                recipient_email=recipient_email,
                subject=subject,
                html_content=html_content,
                text_content=text_content,
                recipient_name=recipient_name,
                customer_id=customer_id,
                lead_id=lead_id,
                brand_id=template.brand_id,
                campaign_id=campaign_id,
            )

        except Exception as e:
            logger.error(f"Template email sending failed: {str(e)}")
            return False, f"שגיאה בשליחת מייל מתבנית: {str(e)}"

    def send_to_customer(
        self, customer_id: int, template_id: int, variables: Dict[str, str] = None
    ) -> Tuple[bool, str]:
        """שליחת מייל ללקוח על בסיס תבנית"""
        try:
            customer = Customer.query.get(customer_id)
            if not customer:
                return False, "לקוח לא נמצא"

            if not customer.email:
                return False, "אין כתובת מייל ללקוח"

            # הוספת נתוני לקוח למשתנים
            if not variables:
                variables = {}

            variables.update(
                {
                    "customer_name": customer.name or "לקוח יקר",
                    "customer_email": customer.email,
                    "customer_phone": (
                        customer.phone_number.number if customer.phone_number else ""
                    ),
                    "customer_company": customer.company_name or "",
                    "customer_category": customer.business_category or "",
                }
            )

            return self.send_template_email(
                recipient_email=customer.email,
                template_id=template_id,
                variables=variables,
                recipient_name=customer.name,
                customer_id=customer.id,
            )

        except Exception as e:
            logger.error(f"Customer email sending failed: {str(e)}")
            return False, f"שגיאה בשליחת מייל ללקוח: {str(e)}"

    def send_to_lead(
        self, lead_id: int, template_id: int, variables: Dict[str, str] = None
    ) -> Tuple[bool, str]:
        """שליחת מייל לליד על בסיס תבנית"""
        try:
            lead = Lead.query.get(lead_id)
            if not lead:
                return False, "ליד לא נמצא"

            if not lead.email:
                return False, "אין כתובת מייל לליד"

            # הוספת נתוני ליד למשתנים
            if not variables:
                variables = {}

            variables.update(
                {
                    "lead_name": lead.name or "לקוח פוטנציאלי",
                    "lead_email": lead.email,
                    "lead_phone": lead.phone_number.number if lead.phone_number else "",
                    "lead_source": lead.source or "",
                    "lead_category": lead.business_category or "",
                }
            )

            return self.send_template_email(
                recipient_email=lead.email,
                template_id=template_id,
                variables=variables,
                recipient_name=lead.name,
                lead_id=lead.id,
            )

        except Exception as e:
            logger.error(f"Lead email sending failed: {str(e)}")
            return False, f"שגיאה בשליחת מייל לליד: {str(e)}"

    def _send_via_sendgrid_http(
        self,
        recipient_email: str,
        subject: str,
        html_content: str = None,
        text_content: str = None,
        sender_name: str = None,
        sender_email: str = None,
        recipient_name: str = None,
        customer_id: int = None,
        lead_id: int = None,
        brand_id: int = None,
        campaign_id: int = None,
    ) -> Tuple[bool, str]:
        """
        שליחת מייל באמצעות SendGrid API עם HTTP requests
        """
        try:
            # הגדרות ברירת מחדל
            if not sender_name:
                sender_name = "BDNHOST"
            if not sender_email:
                sender_email = "info@bdnhost.net"

            # בניית הודעת המייל לSendGrid API
            email_data = {
                "personalizations": [
                    {
                        "to": [
                            {"email": recipient_email, "name": recipient_name or ""}
                        ],
                        "subject": subject,
                    }
                ],
                "from": {"email": sender_email, "name": sender_name},
                "content": [],
            }

            # הוספת תוכן טקסט פשוט
            if text_content:
                email_data["content"].append(
                    {"type": "text/plain", "value": text_content}
                )

            # הוספת תוכן HTML
            if html_content:
                email_data["content"].append(
                    {"type": "text/html", "value": html_content}
                )

            if not email_data["content"]:
                return False, "חסר תוכן למייל"

            # בדיקת ביטול הרשמה
            if EmailUnsubscribe.is_unsubscribed(recipient_email):
                logger.info(f"Email {recipient_email} is unsubscribed - skipping")
                return False, "הכתובת מבוטלת מההרשמה"

            # יצירת tracking ID
            import secrets

            tracking_id = f"email_http_{secrets.token_urlsafe(16)}"

            # שמירת המייל במסד הנתונים לפני השליחה
            email_message = EmailMessage(
                campaign_id=campaign_id,
                brand_id=brand_id,
                recipient_email=recipient_email,
                recipient_name=recipient_name or "",
                customer_id=customer_id,
                lead_id=lead_id,
                sender_name=sender_name,
                sender_email=sender_email,
                subject=subject,
                html_content=html_content or "",
                text_content=text_content or "",
                status=EmailStatus.PENDING,
                tracking_id=tracking_id,
            )

            db.session.add(email_message)
            db.session.commit()

            # שליחת הבקשה ל-SendGrid API
            headers = {
                "Authorization": f"Bearer {self.sendgrid_api_key}",
                "Content-Type": "application/json",
            }

            response = requests.post(
                "https://api.sendgrid.com/v3/mail/send",
                headers=headers,
                json=email_data,
                timeout=30,
            )

            if response.status_code == 202:  # SendGrid returns 202 for success
                # עדכון סטטוס להצלחה
                email_message.status = EmailStatus.SENT
                email_message.sent_at = local_now()
                db.session.commit()

                logger.info(
                    f"Email sent successfully via SendGrid HTTP to {recipient_email}"
                )
                return True, "המייל נשלח בהצלחה"
            else:
                # שגיאה בשליחה
                error_msg = f"SendGrid HTTP Error: {response.status_code}"
                try:
                    # נסה לקרוא את התגובה כ-JSON
                    error_data = response.json()
                    if "errors" in error_data:
                        error_msg += f" - {error_data['errors']}"
                except:
                    # אם זה לא JSON, נסה לקרוא כטקסט
                    try:
                        error_msg += (
                            f" - {response.text[:200]}..."  # רק 200 תווים ראשונים
                        )
                    except:
                        error_msg += f" - Response: {response.status_code}"

                email_message.status = EmailStatus.FAILED
                email_message.error_message = error_msg
                db.session.commit()

                logger.error(f"SendGrid HTTP sending failed: {error_msg}")
                return False, f"שגיאה בשליחה: {error_msg}"

        except Exception as e:
            logger.error(f"SendGrid HTTP sending error: {str(e)}")
            try:
                if "email_message" in locals():
                    email_message.status = EmailStatus.FAILED
                    email_message.error_message = str(e)
                    db.session.commit()
            except:
                pass
            return False, f"שגיאה בשליחת מייל: {str(e)}"

    def create_welcome_template(self, brand_id: int = None) -> EmailTemplate:
        """יצירת תבנית ברוכים הבאים"""
        template = EmailTemplate(
            name="ברוכים הבאים - BDNHOST",
            subject="ברוכים הבאים ל-{company_name}!",
            html_content="""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
                <div style="text-align: center; margin-bottom: 30px;">
                    <h1 style="color: #2c5282;">ברוכים הבאים!</h1>
                </div>
                
                <p>שלום {recipient_name},</p>
                
                <p>תודה שבחרת להתחבר אלינו! אנחנו שמחים שאתה כאן.</p>
                
                <div style="background-color: #f7fafc; padding: 20px; border-radius: 8px; margin: 20px 0;">
                    <h3 style="color: #2c5282; margin-top: 0;">השירותים שלנו:</h3>
                    <ul>
                        <li>פיתוח אתרים מקצועיים</li>
                        <li>שיווק דיגיטלי</li>
                        <li>הדרכות טכנולוגיות</li>
                        <li>ייעוץ עסקי</li>
                    </ul>
                </div>
                
                <p>אנחנו זמינים לכל שאלה או בקשה:</p>
                <ul>
                    <li>📧 <a href="mailto:info@bdnhost.net">info@bdnhost.net</a></li>
                    <li>📱 <a href="tel:+972544995151">054-499-5151</a></li>
                    <li>🌐 <a href="https://sms4bizz.top">אתר האינטרנט שלנו</a></li>
                </ul>
                
                <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
                
                <p style="font-size: 14px; color: #718096; text-align: center;">
                    BDNHOST - הפתרונות הטכנולוגיים שלך<br>
                    {current_date}
                </p>
                
                <p style="font-size: 12px; color: #a0aec0; text-align: center;">
                    לא רוצה לקבל מיילים אלו? <a href="#">הסר הרשמה</a>
                </p>
            </div>
            """,
            text_content="""
            ברוכים הבאים!
            
            שלום {recipient_name},
            
            תודה שבחרת להתחבר אלינו! אנחנו שמחים שאתה כאן.
            
            השירותים שלנו:
            • פיתוח אתרים מקצועיים
            • שיווק דיגיטלי  
            • הדרכות טכנולוגיות
            • ייעוץ עסקי
            
            אנחנו זמינים לכל שאלה:
            מייל: info@bdnhost.net
            טלפון: 054-499-5151
            אתר: https://sms4bizz.top
            
            BDNHOST - הפתרונות הטכנולוגיים שלך
            {current_date}
            """,
            category="welcome",
            description="מייל ברוכים הבאים לחברי חדשים",
            brand_id=brand_id,
            available_variables=[
                {
                    "name": "recipient_name",
                    "description": "שם הנמען",
                    "default_value": "לקוח יקר",
                },
                {
                    "name": "company_name",
                    "description": "שם החברה",
                    "default_value": "BDNHOST",
                },
                {
                    "name": "current_date",
                    "description": "תאריך נוכחי",
                    "default_value": "",
                },
            ],
        )

        db.session.add(template)
        db.session.commit()

        logger.info(f"Created welcome email template #{template.id}")
        return template

    def create_follow_up_template(self, brand_id: int = None) -> EmailTemplate:
        """יצירת תבנית מעקב"""
        template = EmailTemplate(
            name="מעקב לליד חדש",
            subject="המשך השיחה שלנו - {company_name}",
            html_content="""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
                <div style="text-align: center; margin-bottom: 30px;">
                    <h2 style="color: #2c5282;">המשך השיחה שלנו</h2>
                </div>
                
                <p>שלום {recipient_name},</p>
                
                <p>רציתי להמשיך את השיחה שלנו מהיום ולוודא שאני יכול לעזור לך עם הצרכים שלך.</p>
                
                <div style="background-color: #e6fffa; border-left: 4px solid #38b2ac; padding: 15px; margin: 20px 0;">
                    <h4 style="margin-top: 0; color: #2c7a7b;">מה אנחנו יכולים לעשות בשבילך:</h4>
                    <p style="margin-bottom: 0;">נשמח לספק לך הצעת מחיר מותאמת אישית ולענות על כל השאלות שלך.</p>
                </div>
                
                <p>האם תרצה לקבוע שיחת ייעוץ ראשונית חינם? היא יכולה לכלול:</p>
                <ul>
                    <li>ניתוח הצרכים שלך</li>
                    <li>הצעת פתרון מותאם</li>
                    <li>הסבר על התהליך</li>
                    <li>הצעת מחיר ראשונית</li>
                </ul>
                
                <div style="text-align: center; margin: 30px 0;">
                    <a href="tel:+972544995151" style="background-color: #3182ce; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">
                        📞 צור קשר עכשיו
                    </a>
                </div>
                
                <p>או תכתב לי חזרה למייל הזה עם השאלות שלך.</p>
                
                <p>בהמתנה לשמוע ממך,<br>
                צוות BDNHOST</p>
                
                <hr style="margin: 30px 0; border: none; border-top: 1px solid #e2e8f0;">
                
                <p style="font-size: 12px; color: #a0aec0; text-align: center;">
                    לא רוצה לקבל מיילים אלו? <a href="#">הסר הרשמה</a>
                </p>
            </div>
            """,
            text_content="""
            המשך השיחה שלנו
            
            שלום {recipient_name},
            
            רציתי להמשיך את השיחה שלנו מהיום ולוודא שאני יכול לעזור לך עם הצרכים שלך.
            
            מה אנחנו יכולים לעשות בשבילך:
            נשמח לספק לך הצעת מחיר מותאמת אישית ולענות על כל השאלות שלך.
            
            האם תרצה לקבוע שיחת ייעוץ ראשונית חינם?
            • ניתוח הצרכים שלך
            • הצעת פתרון מותאם
            • הסבר על התהליך
            • הצעת מחיר ראשונית
            
            צור קשר:
            טלפון: 054-499-5151
            מייל: info@bdnhost.net
            
            או תכתב לי חזרה למייל הזה עם השאלות שלך.
            
            בהמתנה לשמוע ממך,
            צוות BDNHOST
            """,
            category="follow_up",
            description="מייל מעקב אחרי יצירת ליד חדש",
            brand_id=brand_id,
            available_variables=[
                {
                    "name": "recipient_name",
                    "description": "שם הנמען",
                    "default_value": "לקוח יקר",
                },
                {
                    "name": "company_name",
                    "description": "שם החברה",
                    "default_value": "BDNHOST",
                },
            ],
        )

        db.session.add(template)
        db.session.commit()

        logger.info(f"Created follow-up email template #{template.id}")
        return template

    def get_email_statistics(self, days: int = 7) -> Dict:
        """סטטיסטיקות מייל לתקופה נתונה"""
        try:
            start_date = local_now() - timedelta(days=days)

            # שאילתות בסיסיות
            total_sent = EmailMessage.query.filter(
                EmailMessage.sent_at >= start_date
            ).count()

            total_delivered = EmailMessage.query.filter(
                EmailMessage.delivered_at >= start_date
            ).count()

            total_opened = EmailMessage.query.filter(
                EmailMessage.opened_at >= start_date
            ).count()

            total_clicked = EmailMessage.query.filter(
                EmailMessage.first_clicked_at >= start_date
            ).count()

            total_bounced = EmailMessage.query.filter(
                EmailMessage.bounced_at >= start_date
            ).count()

            # חישוב שיעורים
            open_rate = (
                round((total_opened / total_delivered) * 100, 2)
                if total_delivered > 0
                else 0
            )
            click_rate = (
                round((total_clicked / total_delivered) * 100, 2)
                if total_delivered > 0
                else 0
            )
            bounce_rate = (
                round((total_bounced / total_sent) * 100, 2) if total_sent > 0 else 0
            )

            return {
                "period_days": days,
                "total_sent": total_sent,
                "total_delivered": total_delivered,
                "total_opened": total_opened,
                "total_clicked": total_clicked,
                "total_bounced": total_bounced,
                "open_rate": open_rate,
                "click_rate": click_rate,
                "bounce_rate": bounce_rate,
                "delivery_rate": (
                    round((total_delivered / total_sent) * 100, 2)
                    if total_sent > 0
                    else 0
                ),
            }

        except Exception as e:
            logger.error(f"Error getting email statistics: {str(e)}")
            return {
                "error": str(e),
                "period_days": days,
                "total_sent": 0,
                "total_delivered": 0,
                "total_opened": 0,
                "total_clicked": 0,
                "total_bounced": 0,
                "open_rate": 0,
                "click_rate": 0,
                "bounce_rate": 0,
                "delivery_rate": 0,
            }


# יצירת instance גלובלי
email_service = EmailService()
