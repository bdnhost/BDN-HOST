import json
import logging
import secrets
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import event
from database import db, Base
from services.datetime_service import now as local_now

# הוסף את logger המחסיר
logger = logging.getLogger(__name__)


class PhoneNumber(db.Model):
    """Phone numbers that interact with the system"""

    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100))
    country_code = db.Column(db.String(5))
    created_at = db.Column(db.DateTime, default=local_now)
    is_blocked = db.Column(db.Boolean, default=False)

    def __init__(self, **kwargs):
        """Initialize phone number"""
        super(PhoneNumber, self).__init__(**kwargs)

    # Relationships
    messages_sent = db.relationship(
        "Message", backref="sender", foreign_keys="Message.sender_id"
    )
    threads = db.relationship("Thread", backref="phone_number")

    def __repr__(self):
        return f"<PhoneNumber {self.number}>"


class Thread(db.Model):
    """Conversation threads between the system and a phone number"""

    id = db.Column(db.Integer, primary_key=True)
    phone_number_id = db.Column(
        db.Integer, db.ForeignKey("phone_number.id"), nullable=False
    )
    subject = db.Column(db.String(200))
    status = db.Column(db.String(20), default="active")  # active, closed, archived
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Enhanced conversation memory fields
    conversation_summary = db.Column(
        db.Text
    )  # AI-generated summary of the conversation so far
    conversation_stage = db.Column(
        db.String(50)
    )  # initial_contact, inquiry, negotiation, closing, follow_up
    customer_needs = db.Column(db.JSON)  # Array of identified customer needs/interests
    pending_actions = db.Column(
        db.JSON
    )  # Array of actions customer is waiting for (syllabus, quote, etc.)
    previous_requests = db.Column(
        db.JSON
    )  # Track what customer already asked for to avoid repetition
    conversation_context = db.Column(db.JSON)  # Rich context data for better responses
    last_ai_analysis = db.Column(db.JSON)  # Cache the last AI analysis for context
    response_history = db.Column(
        db.JSON
    )  # Track what types of responses were already sent

    # Dynamic property fields - not actually columns in the database
    # These are used for API compatibility but not stored directly in the database
    # Use the @property decorators to provide values from other sources
    _ticket_id = None
    _business_category = None
    _summary = None

    # Relationships
    messages = db.relationship("Message", backref="thread", lazy="dynamic")

    @property
    def ticket_id(self):
        """Get ticket_id from associated messages or cached value"""
        if self._ticket_id is not None:
            return self._ticket_id

        # Try to find ticket ID from messages
        try:
            for message in (
                Message.query.filter_by(thread_id=self.id)
                .order_by(Message.sent_at.desc())
                .limit(10)
            ):
                if message.ticket_id:
                    self._ticket_id = message.ticket_id
                    return self._ticket_id
        except Exception as e:
            logging.warning(f"Error getting ticket_id from messages: {str(e)}")

        return None

    @ticket_id.setter
    def ticket_id(self, value):
        """Set the cached ticket_id value"""
        self._ticket_id = value

    @property
    def business_category(self):
        """Get business_category from associated messages or cached value"""
        if self._business_category is not None:
            return self._business_category

        # Try to find business category from messages
        try:
            for message in (
                Message.query.filter_by(thread_id=self.id)
                .order_by(Message.sent_at.desc())
                .limit(10)
            ):
                if message.business_category:
                    self._business_category = message.business_category
                    return self._business_category
        except Exception as e:
            logging.warning(f"Error getting business_category from messages: {str(e)}")

        return None

    @business_category.setter
    def business_category(self, value):
        """Set the cached business_category value"""
        self._business_category = value

    @property
    def summary(self):
        """Get the cached summary value"""
        return self._summary

    @summary.setter
    def summary(self, value):
        """Set the cached summary value"""
        self._summary = value

    def __repr__(self):
        return f"<Thread {self.id} with {self.phone_number.number}>"


class Message(db.Model):
    """Individual SMS messages"""

    id = db.Column(db.Integer, primary_key=True)
    thread_id = db.Column(db.Integer, db.ForeignKey("thread.id"), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey("phone_number.id"), nullable=False)
    content = db.Column(db.Text, nullable=False)
    direction = db.Column(db.String(10), nullable=False)  # 'inbound' or 'outbound'
    status = db.Column(
        db.String(20), default="received"
    )  # received, sent, delivered, failed
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    external_id = db.Column(db.String(100))  # ID from external SMS service
    ticket_id = db.Column(db.String(100))  # Ticket ID from external systems like N8N

    # AI analysis fields
    sentiment = db.Column(db.String(20))  # positive, negative, neutral, mixed
    intent = db.Column(db.String(50))  # question, complaint, inquiry, etc.
    secondary_intent = db.Column(db.String(50))  # additional intent
    category = db.Column(db.String(50))  # support, sales, etc.
    business_category = db.Column(
        db.String(50)
    )  # real_estate, web_development, education, general
    topics = db.Column(db.JSON)  # array of topics mentioned
    entities = db.Column(db.JSON)  # array of entities mentioned
    is_urgent = db.Column(db.Boolean, default=False)
    priority_level = db.Column(db.Integer, default=3)  # 1-5 scale
    tone = db.Column(db.String(30))  # formal, casual, angry, etc.
    language = db.Column(db.String(20))  # detected language
    response_type = db.Column(db.String(30))  # automated, template, personal_follow_up

    # N8N integration fields
    urgency = db.Column(db.String(20))  # low, medium, high, critical
    confidence = db.Column(db.Float, default=0.0)  # 0-100 confidence score
    message_metadata = db.Column(
        db.JSON
    )  # additional metadata from N8N or other sources

    # Delivery tracking fields
    delivery_status = db.Column(db.String(50))  # הגיע ליעד, לא הגיע ליעד, מספר כשר
    delivery_confirmed_at = db.Column(db.DateTime)  # When delivery status was confirmed

    # Relationships
    responses = db.relationship("Response", backref="original_message", lazy="dynamic")

    def __repr__(self):
        return f"<Message {self.id} in Thread {self.thread_id}>"


class Response(db.Model):
    """AI-generated or template responses to messages"""

    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.Integer, db.ForeignKey("message.id"), nullable=False)
    content = db.Column(db.Text, nullable=False)
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)
    sent_at = db.Column(db.DateTime)
    status = db.Column(
        db.String(20), default="generated"
    )  # generated, sent, delivered, failed
    method = db.Column(db.String(20), default="ai")  # ai, template, manual
    template_id = db.Column(db.Integer, db.ForeignKey("template.id"), nullable=True)
    external_id = db.Column(db.String(100))  # ID from external SMS service

    # Delivery tracking fields
    delivery_confirmed_at = db.Column(db.DateTime)  # When delivery status was confirmed

    @staticmethod
    def safe_create(message_id, content, **kwargs):
        """
        יצירה בטוחה של Response עם validation

        Args:
            message_id: ID של ההודעה
            content: תוכן התגובה
            **kwargs: פרמטרים נוספים

        Returns:
            Response object או None במקרה של שגיאה
        """
        try:
            # וידוא שההודעה קיימת
            if message_id:
                message = Message.query.get(message_id)
                if not message:
                    logger.error(
                        f"Message {message_id} not found for Response creation"
                    )
                    return None

            # יצירת Response
            response = Response(message_id=message_id, content=content, **kwargs)

            db.session.add(response)
            db.session.commit()

            logger.info(f"Response created successfully for message {message_id}")
            return response

        except Exception as e:
            logger.error(f"Error creating Response for message {message_id}: {e}")
            try:
                db.session.rollback()
            except:
                pass
            return None

    @staticmethod
    def safe_update(response_id, **kwargs):
        """
        עדכון בטוח של Response

        Args:
            response_id: ID של התגובה
            **kwargs: שדות לעדכון

        Returns:
            Response object או None במקרה של שגיאה
        """
        try:
            response = Response.query.get(response_id)
            if not response:
                logger.error(f"Response {response_id} not found for update")
                return None

            # עדכון השדות
            for key, value in kwargs.items():
                if hasattr(response, key):
                    setattr(response, key, value)

            db.session.commit()

            logger.info(f"Response {response_id} updated successfully")
            return response

        except Exception as e:
            logger.error(f"Error updating Response {response_id}: {e}")
            try:
                db.session.rollback()
            except:
                pass
            return None

    @staticmethod
    def safe_delete(response_id):
        """
        מחיקה בטוחה של Response

        Args:
            response_id: ID של התגובה

        Returns:
            True אם הצליח, False אחרת
        """
        try:
            response = Response.query.get(response_id)
            if not response:
                logger.warning(f"Response {response_id} not found for deletion")
                return True  # כבר לא קיים

            db.session.delete(response)
            db.session.commit()

            logger.info(f"Response {response_id} deleted successfully")
            return True

        except Exception as e:
            logger.error(f"Error deleting Response {response_id}: {e}")
            try:
                db.session.rollback()
            except:
                pass
            return False

    def __repr__(self):
        return f"<Response {self.id} to Message {self.message_id}>"


class TemplateCategory(str, Enum):
    """Enumeration for template categories"""

    REAL_ESTATE = "real_estate"
    WEB_DEVELOPMENT = "web_development"
    EDUCATION = "education"
    GENERAL = "general"
    FOLLOW_UP = "follow_up"
    REMINDER = "reminder"
    WELCOME = "welcome"
    PROMO = "promotional"
    EVENT = "event"
    THANK_YOU = "thank_you"


class Template(db.Model):
    """SMS templates for quick responses"""

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50))
    business_category = db.Column(
        db.String(50), default="general"
    )  # Maps to business domains
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    is_active = db.Column(db.Boolean, default=True)
    variables = db.Column(db.JSON)  # Store variable definitions for template
    is_campaign_template = db.Column(
        db.Boolean, default=False
    )  # Marks templates for campaigns
    template_type = db.Column(db.String(50), default="sms")  # sms, email, etc.
    max_message_length = db.Column(db.Integer, default=160)  # Max chars for SMS
    description = db.Column(db.Text)  # Description for campaign templates

    # Relationships
    responses = db.relationship("Response", backref="template")

    def render(self, context=None):
        """
        Render the template with the provided context variables

        Args:
            context (dict): Variable replacements for the template

        Returns:
            str: The rendered template with variables replaced
        """
        if not context:
            return self.content

        result = self.content

        # Replace each variable in the template
        for var_name, var_value in context.items():
            placeholder = "{{" + var_name + "}}"
            result = result.replace(placeholder, str(var_value))

        return result

    def detect_variables(self):
        """
        Auto-detect variables used in the template

        Returns:
            list: List of variable names found in the template
        """
        import re

        # Find all patterns like {{variable_name}}
        pattern = r"\{\{([\w\d_]+)\}\}"
        matches = re.findall(pattern, self.content)
        return list(set(matches))  # Return unique variable names

    def update_variables(self):
        """Update the variables field based on template content"""
        detected_vars = self.detect_variables()

        # Create a dictionary of variable names with empty descriptions
        variables_dict = {}

        # If we already had variables, preserve their descriptions
        if self.variables:
            existing_vars = self.variables
            for var in detected_vars:
                # Keep existing description if present
                if var in existing_vars:
                    variables_dict[var] = existing_vars[var]
                else:
                    variables_dict[var] = ""
        else:
            # No existing variables, create new empty descriptions
            for var in detected_vars:
                variables_dict[var] = ""

        self.variables = variables_dict

    def is_valid_for_max_length(self, context=None):
        """
        Check if rendered template exceeds max_message_length

        Args:
            context (dict): Context variables for rendering

        Returns:
            bool: True if within length limit
        """
        rendered = self.render(context)
        return len(rendered) <= self.max_message_length

    def truncate_for_sms(self, context=None):
        """
        Truncate rendered message to fit SMS length limit

        Args:
            context (dict): Context variables for rendering

        Returns:
            str: Truncated message with ellipsis
        """
        rendered = self.render(context)
        if len(rendered) <= self.max_message_length:
            return rendered
        else:
            return rendered[: self.max_message_length - 3] + "..."

    def __repr__(self):
        return f"<Template {self.name} ({self.category})>"


class Setting(db.Model):
    """System settings and configuration"""

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text)
    description = db.Column(db.String(255))

    def __repr__(self):
        return f"<Setting {self.key}>"


class User(UserMixin, db.Model):
    """Admin users for dashboard access"""

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    full_name = db.Column(db.String(100), nullable=True)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    _is_active = db.Column(
        "is_active", db.Boolean, default=True
    )  # Rename column to avoid conflict
    last_login = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def is_active(self):
        """Override UserMixin is_active property"""
        return self._is_active

    @is_active.setter
    def is_active(self, value):
        """Setter for is_active property"""
        self._is_active = value

    def set_password(self, password):
        """Set password hash from plain text password"""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify password against stored hash"""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username}>"


# =============================================================================
# Enhanced Product & Service Management Models
# =============================================================================


class Brand(db.Model):
    """מותגים עסקיים מתקדמים עם פרופיל מלא"""

    __tablename__ = "brand"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(
        db.String(20), unique=True, nullable=False
    )  # bdnhost, real_estate, education
    description = db.Column(db.Text, nullable=True)

    # פרטי חברה מלאים
    company_name = db.Column(db.String(150), nullable=True)
    company_registration_number = db.Column(db.String(50), nullable=True)
    tax_id = db.Column(db.String(50), nullable=True)

    # כתובת מלאה
    address_line1 = db.Column(db.String(200), nullable=True)
    address_line2 = db.Column(db.String(200), nullable=True)
    city = db.Column(db.String(100), nullable=True)
    postal_code = db.Column(db.String(20), nullable=True)
    country = db.Column(db.String(100), nullable=True, default="ישראל")

    # פרטי יצירת קשר
    contact_email = db.Column(db.String(100), nullable=True)
    contact_phone = db.Column(db.String(20), nullable=True)
    contact_fax = db.Column(db.String(20), nullable=True)
    website_url = db.Column(db.String(255), nullable=True)

    # עיצוב ומיתוג
    logo_url = db.Column(db.String(255), nullable=True)
    primary_color = db.Column(db.String(7), nullable=True)  # HEX color
    secondary_color = db.Column(db.String(7), nullable=True)
    accent_color = db.Column(db.String(7), nullable=True)

    # תנאי תשלום והצעה
    payment_terms = db.Column(db.Text, nullable=True)  # תנאי תשלום
    quote_validity_days = db.Column(db.Integer, default=30)  # תוקף הצעה בימים
    quote_footer_text = db.Column(db.Text, nullable=True)  # טקסט בתחתית הצעה

    # מידע נוסף
    slogan = db.Column(db.String(200), nullable=True)
    about_text = db.Column(db.Text, nullable=True)
    specialties = db.Column(db.JSON, nullable=True)  # התמחויות

    # שדות מתקדמים לפרופיל מותג מלא
    industry = db.Column(db.String(100), nullable=True)  # תעשיה
    target_audience = db.Column(db.Text, nullable=True)  # קהל יעד
    brand_personality = db.Column(db.String(200), nullable=True)  # אישיות המותג
    tone_of_voice = db.Column(db.String(200), nullable=True)  # טון קול
    keywords = db.Column(db.JSON, nullable=True)  # מילות מפתח

    # הנחיות תוכן
    content_guidelines = db.Column(
        db.JSON, nullable=True
    )  # הנחיות תוכן (do/don't lists)

    # עיצוב ויזואלי מתקדם
    visual_style = db.Column(db.JSON, nullable=True)  # סגנון ויזואלי
    font_family = db.Column(db.String(100), nullable=True)  # משפחת גופנים
    image_style = db.Column(db.String(200), nullable=True)  # סגנון תמונות

    # אסטרטגיית מדיה חברתית
    social_media_strategy = db.Column(db.JSON, nullable=True)  # אסטרטגיית מדיה חברתית

    # ניתוח מתחרים
    competitor_analysis = db.Column(db.JSON, nullable=True)  # ניתוח מתחרים

    # תבניות תוכן
    content_templates = db.Column(
        db.JSON, nullable=True
    )  # תבניות תוכן לפלטפורמות שונות

    # ערכי מותג
    brand_values = db.Column(db.JSON, nullable=True)  # ערכי המותג
    mission = db.Column(db.Text, nullable=True)  # מטרה
    vision = db.Column(db.Text, nullable=True)  # חזון

    # תוכן לדוגמה
    sample_content = db.Column(db.JSON, nullable=True)  # תוכן לדוגמה לפלטפורמות שונות

    # AI Integration Fields
    ai_description = db.Column(db.Text, nullable=True)  # תיאור מותג ל-AI
    ai_instructions = db.Column(db.Text, nullable=True)  # הוראות ל-AI
    ai_context = db.Column(db.JSON, nullable=True)  # הקשר נוסף ל-AI

    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    categories = db.relationship("ServiceCategory", backref="brand", lazy="dynamic")
    products = db.relationship("Product", backref="brand", lazy="dynamic")

    def get_full_address(self):
        """החזר כתובת מלאה"""
        address_parts = []
        if self.address_line1:
            address_parts.append(self.address_line1)
        if self.address_line2:
            address_parts.append(self.address_line2)
        if self.city:
            address_parts.append(self.city)
        if self.postal_code:
            address_parts.append(self.postal_code)
        if self.country:
            address_parts.append(self.country)
        return ", ".join(address_parts)

    def get_contact_info(self):
        """החזר מידע קשר מלא"""
        contact = {}
        if self.contact_phone:
            contact["phone"] = self.contact_phone
        if self.contact_email:
            contact["email"] = self.contact_email
        if self.contact_fax:
            contact["fax"] = self.contact_fax
        if self.website_url:
            contact["website"] = self.website_url
        return contact

    @staticmethod
    def get_brand_by_category(business_category):
        """קבל מותג לפי קטגוריה עסקית"""
        category_mapping = {
            "web_development": "bdnhost",
            "real_estate": "real_estate",
            "education": "education",
        }

        brand_code = category_mapping.get(business_category, "bdnhost")
        return Brand.query.filter_by(code=brand_code).first()

    @staticmethod
    def import_from_json(json_data):
        """יבוא מותג מנתוני JSON"""
        try:
            # Validate required fields
            if not json_data.get("name"):
                logging.error("Brand name is required")
                return None

            # מיפוי קטגוריות
            category_mapping = {
                "טכנולוגיה": "bdnhost",
                'נדל"ן': "real_estate",
                "הדרכות": "education",
                "education": "education",
                "real_estate": "real_estate",
                "web_development": "bdnhost",
            }

            # Get code from JSON or map from industry
            code = json_data.get("code")
            if not code:
                code = category_mapping.get(json_data.get("industry"), "custom_brand")

            # Create brand instance with safe field assignment
            brand = Brand()

            # Basic required fields
            brand.name = json_data.get("name")
            brand.code = code
            brand.is_active = json_data.get("is_active", True)
            brand.created_at = datetime.utcnow()
            brand.updated_at = datetime.utcnow()

            # Optional basic fields
            brand.company_name = json_data.get("company_name")
            brand.description = json_data.get("description")
            brand.slogan = json_data.get("slogan")
            brand.industry = json_data.get("industry")
            brand.target_audience = json_data.get("target_audience")

            # Handle specialties array from JSON
            if "specialties" in json_data:
                brand.specialties = json_data["specialties"]

            # Contact information
            brand.contact_phone = json_data.get("contact_phone")
            brand.contact_email = json_data.get("contact_email")
            brand.website_url = json_data.get("website_url")
            brand.logo_url = json_data.get("logo_url")

            # Address fields
            brand.address_line1 = json_data.get("address_line1")
            brand.city = json_data.get("city")
            brand.postal_code = json_data.get("postal_code")
            brand.country = json_data.get("country")

            # Business fields
            brand.payment_terms = json_data.get("payment_terms")
            brand.quote_validity_days = json_data.get("quote_validity_days", 30)

            # Handle additional JSON fields that don't have direct columns
            # Store them as extra info that can be used for reference

            # Color fields - handle both direct and visual_style format
            if "visual_style" in json_data:
                visual = json_data["visual_style"]
                if "primary_colors" in visual and visual["primary_colors"]:
                    brand.primary_color = visual["primary_colors"][0]
                if "secondary_colors" in visual and visual["secondary_colors"]:
                    brand.secondary_color = visual["secondary_colors"][0]
                if "accent_colors" in visual and visual["accent_colors"]:
                    brand.accent_color = visual["accent_colors"][0]
                if "logo_url" in visual:
                    brand.logo_url = visual["logo_url"]
            else:
                # Direct color assignment
                brand.primary_color = json_data.get("primary_color")
                brand.secondary_color = json_data.get("secondary_color")
                brand.accent_color = json_data.get("accent_color")

            # Check if brand with this code already exists before saving
            existing_brand = Brand.query.filter_by(code=brand.code).first()
            if existing_brand:
                # אם יש מותג קיים, נוסיף מספר רנדומלי לקוד
                import random

                original_code = brand.code
                attempts = 0
                while existing_brand and attempts < 10:
                    attempts += 1
                    brand.code = f"{original_code}_{random.randint(1000, 9999)}"
                    existing_brand = Brand.query.filter_by(code=brand.code).first()

                if existing_brand:
                    logging.error(
                        f"Could not find unique code for brand after {attempts} attempts"
                    )
                    return None

                logging.info(
                    f"Changed brand code from '{original_code}' to '{brand.code}' to avoid duplicate"
                )

            # Save the brand to database
            try:
                db.session.add(brand)
                db.session.commit()
                logging.info(
                    f"Successfully imported brand {brand.name} with code {brand.code}"
                )
                return brand
            except Exception as e:
                db.session.rollback()
                logging.error(f"Error saving brand to database: {str(e)}")
                logging.error(f"Brand data: name={brand.name}, code={brand.code}")
                return None

        except Exception as e:
            logging.error(f"Error importing brand from JSON: {str(e)}")
            logging.error(
                f"JSON data keys: {list(json_data.keys()) if json_data else 'None'}"
            )
            return None

    def export_to_json(self):
        """יצוא מותג לפורמט JSON"""
        return {
            "name": self.name,
            "code": self.code,
            "company_name": self.company_name,
            "description": self.description,
            "slogan": self.slogan,
            "industry": self.industry,
            "target_audience": self.target_audience,
            "value_proposition": self.value_proposition,
            "contact_phone": self.contact_phone,
            "contact_email": self.contact_email,
            "website_url": self.website_url,
            "logo_url": self.logo_url,
            "primary_color": self.primary_color,
            "secondary_color": self.secondary_color,
            "accent_color": self.accent_color,
            "address_line1": self.address_line1,
            "city": self.city,
            "postal_code": self.postal_code,
            "country": self.country,
            "payment_terms": self.payment_terms,
            "quote_validity_days": self.quote_validity_days,
            "is_active": self.is_active,
        }

    def get_ai_prompt_context(self):
        """החזר קונטקסט למודל AI"""
        context = {
            "brand_name": self.name,
            "description": self.description,
            "industry": self.industry,
            "target_audience": self.target_audience,
            "brand_personality": self.brand_personality,
            "tone_of_voice": self.tone_of_voice,
            "keywords": self.keywords or [],
            "brand_values": self.brand_values or [],
            "mission": self.mission,
            "vision": self.vision,
        }

        # הוספת הנחיות תוכן
        if self.content_guidelines:
            context["content_guidelines"] = self.content_guidelines

        # הוספת תבניות תוכן
        if self.content_templates:
            context["content_templates"] = self.content_templates

        return context

    def __repr__(self):
        return f"<Brand {self.name}>"


class ServiceCategory(db.Model):
    """קטגוריות שירותים"""

    __tablename__ = "service_category"

    id = db.Column(db.Integer, primary_key=True)
    brand_id = db.Column(db.Integer, db.ForeignKey("brand.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(50), nullable=True)  # Font Awesome icon class
    sort_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships - removed due to schema conflicts

    def __repr__(self):
        return f"<ServiceCategory {self.name}>"


class ServiceVariant(db.Model):
    """וריאציות שירות (גדלים, צבעים, אפשרויות)"""

    __tablename__ = "service_variant"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    sku = db.Column(db.String(50), unique=True, nullable=True)

    # Pricing adjustments
    price_adjustment = db.Column(db.Float, default=0)  # תוספת או הפחתה למחיר הבסיס
    adjustment_type = db.Column(db.String(20), default="amount")  # amount, percentage

    # Variant details
    attributes = db.Column(db.JSON, nullable=True)  # מאפיינים ספציפיים
    is_default = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    sort_order = db.Column(db.Integer, default=0)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_final_price(self):
        """מחזיר את המחיר הסופי עם התאמות"""
        base_price = self.product.get_current_price()
        if self.adjustment_type == "percentage":
            return base_price + (base_price * self.price_adjustment / 100)
        else:
            return base_price + self.price_adjustment

    def __repr__(self):
        return f"<ServiceVariant {self.name}>"


class APIKey(db.Model):
    """API keys for third-party integrations"""

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(64), unique=True, nullable=False, index=True)
    name = db.Column(
        db.String(100), nullable=False
    )  # Descriptive name (e.g., "Nadlan BaKfar Website")
    source = db.Column(
        db.String(50), nullable=False
    )  # Source system (e.g., "website", "mobile_app")
    type = db.Column(
        db.String(50), nullable=False, default="client"
    )  # client, admin, etc.
    permissions = db.Column(db.JSON)  # List of allowed operations
    business_category = db.Column(
        db.String(50)
    )  # If this key is restricted to a specific business category
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)  # Optional expiration date
    last_used_at = db.Column(db.DateTime, nullable=True)
    is_active = db.Column(db.Boolean, default=True)

    @staticmethod
    def generate_key(length=32):
        """Generate a secure random API key"""
        return secrets.token_hex(length)

    def __repr__(self):
        return f"<APIKey {self.id} - {self.name}>"


class Analytics(db.Model):
    """Analytics data for reporting"""

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    messages_received = db.Column(db.Integer, default=0)
    messages_sent = db.Column(db.Integer, default=0)
    ai_responses = db.Column(db.Integer, default=0)
    template_responses = db.Column(db.Integer, default=0)
    manual_responses = db.Column(db.Integer, default=0)
    average_response_time = db.Column(db.Float)  # in seconds

    def __repr__(self):
        return f"<Analytics {self.date}>"


class LeadStatus(str, Enum):
    """Enumeration for lead status"""

    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    CONVERTED = "converted"
    UNQUALIFIED = "unqualified"


class LeadTag(db.Model):
    """Tags for categorizing leads"""

    id = db.Column(db.Integer, primary_key=True)
    lead_id = db.Column(
        db.Integer, db.ForeignKey("lead.id", ondelete="CASCADE"), nullable=False
    )
    name = db.Column(db.String(50), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<LeadTag {self.name} for Lead {self.lead_id}>"


class Lead(db.Model):
    """Leads generated from incoming messages"""

    id = db.Column(db.Integer, primary_key=True)
    phone_number_id = db.Column(
        db.Integer, db.ForeignKey("phone_number.id"), nullable=False
    )
    brand_id = db.Column(
        db.Integer, db.ForeignKey("brand.id"), nullable=True
    )  # Direct brand connection
    name = db.Column(db.String(100))
    email = db.Column(db.String(100))
    business_category = db.Column(
        db.String(50)
    )  # real_estate, web_development, education, general (kept for backward compatibility)
    status = db.Column(db.String(20), default=LeadStatus.NEW)
    source = db.Column(db.String(50))  # sms, website, referral, etc.
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    converted_to_customer_id = db.Column(
        db.Integer, db.ForeignKey("customer.id"), nullable=True
    )
    assigned_to = db.Column(db.String(100))  # Person responsible for this lead
    interest_level = db.Column(db.Integer, default=3)  # 1-5 scale
    follow_up_date = db.Column(db.DateTime, nullable=True)
    custom_fields = db.Column(db.JSON)  # For any additional data

    # Relationships
    phone_number = db.relationship(
        "PhoneNumber", backref="leads", foreign_keys=[phone_number_id]
    )
    brand = db.relationship("Brand", backref="leads", foreign_keys=[brand_id])
    tags = db.relationship("LeadTag", backref="lead", cascade="all, delete-orphan")
    customer = db.relationship(
        "Customer",
        backref="original_lead",
        uselist=False,
        foreign_keys=[converted_to_customer_id],
    )
    campaign_recipients = db.relationship(
        "CampaignRecipient", backref="lead", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Lead {self.id} - {self.name or self.phone_number.number}>"


class CustomerType(str, Enum):
    """Enumeration for customer types"""

    INDIVIDUAL = "individual"
    BUSINESS = "business"
    GOVERNMENT = "government"
    EDUCATIONAL = "educational"


class Customer(db.Model):
    """Customers converted from leads"""

    id = db.Column(db.Integer, primary_key=True)
    phone_number_id = db.Column(
        db.Integer, db.ForeignKey("phone_number.id"), nullable=False
    )
    brand_id = db.Column(
        db.Integer, db.ForeignKey("brand.id"), nullable=True
    )  # Direct brand connection
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100))
    business_category = db.Column(
        db.String(50)
    )  # The primary business category they belong to (kept for backward compatibility)
    customer_type = db.Column(db.String(20), default=CustomerType.INDIVIDUAL)
    company_name = db.Column(db.String(100))
    address = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    last_contact = db.Column(db.DateTime)
    lifetime_value = db.Column(db.Float, default=0.0)  # Monetary value of customer
    status = db.Column(db.String(20), default="active")  # active, inactive, former

    # Enhanced customer fields
    notes = db.Column(db.Text, nullable=True)  # Customer notes
    custom_fields = db.Column(db.JSON, nullable=True)  # For any additional data
    tags = db.Column(
        db.JSON, nullable=True, default=list
    )  # Tags for easy customer segmentation
    preferences = db.Column(
        db.JSON, nullable=True, default=dict
    )  # Store customer preferences
    language_preference = db.Column(db.String(10), default="he")  # Preferred language
    referral_source = db.Column(db.String(100))  # How they found about the business
    birthday = db.Column(db.Date, nullable=True)  # For birthday promotions/greetings

    # Relationships
    phone_number = db.relationship(
        "PhoneNumber", backref="customers", foreign_keys=[phone_number_id]
    )
    brand = db.relationship("Brand", backref="customers", foreign_keys=[brand_id])
    campaign_interactions = db.relationship(
        "CampaignRecipient",
        backref="customer",
        foreign_keys="CampaignRecipient.customer_id",
    )
    quotes = db.relationship(
        "Quote", backref="customer", lazy="dynamic", cascade="all, delete-orphan"
    )
    orders = db.relationship(
        "Order", backref="customer", lazy="dynamic", cascade="all, delete-orphan"
    )
    appointments = db.relationship(
        "Appointment", backref="customer", lazy="dynamic", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Customer {self.id} - {self.name}>"


class QuoteStatus(str, Enum):
    """Enumeration for quote status"""

    DRAFT = "draft"
    SENT = "sent"
    VIEWED = "viewed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"


class Quote(db.Model):
    """Price quotes for customers"""

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    quote_number = db.Column(db.String(50), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    valid_until = db.Column(db.Date)  # Expiration date
    subtotal = db.Column(db.Float, default=0.0)  # Before tax/discounts
    discount_amount = db.Column(db.Float, default=0.0)
    discount_percentage = db.Column(db.Float, default=0.0)
    tax_rate = db.Column(db.Float, default=17.0)  # Israel VAT
    tax_amount = db.Column(db.Float, default=0.0)
    total = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default=QuoteStatus.DRAFT)
    notes = db.Column(db.Text)
    terms_conditions = db.Column(db.Text)
    business_category = db.Column(db.String(50))  # Which business domain
    currency = db.Column(db.String(3), default="ILS")  # ISO currency code
    custom_fields = db.Column(db.JSON)  # Additional info
    file_path = db.Column(db.String(255))  # Path to the PDF file

    # Relationships
    items = db.relationship("QuoteItem", backref="quote", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Quote {self.quote_number} - {self.total} {self.currency}>"


class QuoteItem(db.Model):
    """Individual line items on a quote"""

    id = db.Column(db.Integer, primary_key=True)
    quote_id = db.Column(db.Integer, db.ForeignKey("quote.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"))
    name = db.Column(
        db.String(200), nullable=True
    )  # Add name field - nullable for backwards compatibility
    description = db.Column(
        db.String(200), nullable=True
    )  # Make nullable for backwards compatibility
    quantity = db.Column(db.Float, default=1.0)
    unit_price = db.Column(db.Float, default=0.0)
    discount_percentage = db.Column(db.Float, default=0.0)
    item_total = db.Column(db.Float, default=0.0)
    notes = db.Column(db.Text)
    sort_order = db.Column(db.Integer, default=0)

    # Optional relationship to product
    product = db.relationship("Product", backref="quote_items")

    @property
    def total_price(self):
        """Calculate total price for this item"""
        if hasattr(self, "_total_price") and self._total_price is not None:
            return self._total_price
        subtotal = (self.unit_price or 0) * (self.quantity or 1)
        discount = subtotal * ((self.discount_percentage or 0) / 100)
        return subtotal - discount

    def __repr__(self):
        return f"<QuoteItem {self.description} - {self.quantity} x {self.unit_price}>"


class PriceQuote(db.Model):
    """Price quotes for leads and customers - SMS based quotes"""

    __tablename__ = "price_quote"

    id = db.Column(db.Integer, primary_key=True)
    quote_id = db.Column(db.String(50), unique=True, nullable=False)
    message_id = db.Column(db.Integer, db.ForeignKey("message.id"), nullable=False)
    phone_number_id = db.Column(
        db.Integer, db.ForeignKey("phone_number.id"), nullable=False
    )
    lead_id = db.Column(db.Integer, db.ForeignKey("lead.id"), nullable=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=True)
    brand_id = db.Column(db.Integer, db.ForeignKey("brand.id"), nullable=True)
    business_category = db.Column(db.String(50))
    status = db.Column(
        db.String(20), default="draft"
    )  # draft, sent, viewed, accepted, rejected, expired
    content = db.Column(db.JSON)  # Full quote content
    total_amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(10), default="ILS")
    valid_until = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sent_at = db.Column(db.DateTime)
    viewed_at = db.Column(db.DateTime)
    accepted_at = db.Column(db.DateTime)
    rejected_at = db.Column(db.DateTime)
    acceptance_notes = db.Column(db.Text)  # Notes when accepting/rejecting

    # Relationships
    sms_quote_items = db.relationship(
        "SMSQuoteItem", backref="price_quote", lazy="dynamic"
    )
    lead = db.relationship("Lead", backref="price_quotes")
    customer = db.relationship("Customer", backref="price_quotes")
    phone_number = db.relationship("PhoneNumber", backref="price_quotes")
    message = db.relationship("Message", backref="price_quotes")
    brand = db.relationship("Brand", backref="price_quotes")

    def __repr__(self):
        return f"<PriceQuote {self.quote_id}>"

    def is_expired(self):
        """Check if quote is expired"""
        return datetime.utcnow() > self.valid_until

    def get_status_display(self):
        """Get Hebrew status display"""
        status_map = {
            "draft": "טיוטה",
            "sent": "נשלחה",
            "viewed": "נצפתה",
            "accepted": "אושרה",
            "rejected": "נדחתה",
            "expired": "פגה תוקף",
        }
        return status_map.get(self.status, self.status)


class SMSQuoteItem(db.Model):
    """Individual items in SMS-based price quotes"""

    __tablename__ = "sms_quote_item"

    id = db.Column(db.Integer, primary_key=True)
    quote_id = db.Column(db.Integer, db.ForeignKey("price_quote.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    quantity = db.Column(db.Float, default=1.0)
    unit_price = db.Column(db.Float, default=0.0)
    total_price = db.Column(db.Float, default=0.0)
    sort_order = db.Column(db.Integer, default=0)
    product_id = db.Column(
        db.Integer, db.ForeignKey("product.id"), nullable=True
    )  # אופציונלי

    # Relationships
    product = db.relationship("Product", backref="sms_quote_items_rel")

    def __repr__(self):
        return f"<SMSQuoteItem {self.name} - {self.quantity} x {self.unit_price}>"


class OrderStatus(str, Enum):
    """Enumeration for order status"""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class Order(db.Model):
    """Customer orders for products or services"""

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False)
    quote_id = db.Column(
        db.Integer
    )  # Optional, if order came from a quote - can be from quote or price_quote
    order_number = db.Column(db.String(50), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    completed_at = db.Column(db.DateTime)
    subtotal = db.Column(db.Float, default=0.0)
    discount_amount = db.Column(db.Float, default=0.0)
    tax_amount = db.Column(db.Float, default=0.0)
    total = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default=OrderStatus.PENDING)
    notes = db.Column(db.Text)
    business_category = db.Column(db.String(50))  # Which business domain
    currency = db.Column(db.String(3), default="ILS")  # ISO currency code
    payment_status = db.Column(db.String(20), default="unpaid")
    payment_method = db.Column(db.String(50))
    shipping_address = db.Column(db.Text)
    custom_fields = db.Column(db.JSON)  # Additional info

    # SMS and approval functionality fields
    last_sms_sent = db.Column(db.DateTime)  # When last SMS was sent to customer
    approved_at = db.Column(db.DateTime)  # When order was approved
    rejected_at = db.Column(db.DateTime)  # When order was rejected

    # Relationships
    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan")

    @property
    def total_amount(self):
        """Compatibility property for templates expecting total_amount"""
        return self.total

    def __repr__(self):
        return f"<Order {self.order_number} - {self.status}>"


class OrderItem(db.Model):
    """Individual line items in an order"""

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"))
    description = db.Column(
        db.Text, nullable=False
    )  # שינוי מ-String(200) ל-Text לתמיכה בתיאורים ארוכים
    quantity = db.Column(db.Float, default=1.0)
    unit_price = db.Column(db.Float, default=0.0)
    discount_percentage = db.Column(db.Float, default=0.0)
    item_total = db.Column(db.Float, default=0.0)
    notes = db.Column(db.Text)
    status = db.Column(db.String(20), default="pending")  # pending, delivered, refunded

    # Optional relationship to product
    product = db.relationship("Product", backref="order_items")

    @property
    def product_name(self):
        """Compatibility property for templates expecting product_name"""
        return self.description

    @property
    def total_price(self):
        """Calculate total price for this item"""
        return self.item_total

    def __repr__(self):
        return f"<OrderItem {self.description} - {self.quantity} x {self.unit_price}>"


class AppointmentStatus(str, Enum):
    """Enumeration for appointment status"""

    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    RESCHEDULED = "rescheduled"
    NO_SHOW = "no_show"


class Appointment(db.Model):
    """Customer appointments and meetings"""

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    location = db.Column(db.String(200))  # Physical or virtual meeting place
    meeting_link = db.Column(db.String(255))  # For virtual meetings
    status = db.Column(db.String(20), default=AppointmentStatus.SCHEDULED)
    notes = db.Column(db.Text)
    reminder_sent = db.Column(db.Boolean, default=False)
    business_category = db.Column(db.String(50))  # Which business domain
    custom_fields = db.Column(db.JSON)  # Additional info
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    def __repr__(self):
        return (
            f'<Appointment {self.title} - {self.start_time.strftime("%Y-%m-%d %H:%M")}>'
        )


class ProductCategory(str, Enum):
    """Enumeration for product categories"""

    REAL_ESTATE = "real_estate"
    WEB_DEVELOPMENT = "web_development"
    EDUCATION = "education"
    CONSULTATION = "consultation"
    GENERAL = "general"


class InvoiceStatus(str, Enum):
    """Enumeration for invoice statuses"""

    DRAFT = "draft"
    SENT = "sent"
    VIEWED = "viewed"
    PAID = "paid"
    PARTIALLY_PAID = "partially_paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class PaymentStatus(str, Enum):
    """Enumeration for payment statuses"""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class PaymentMethod(str, Enum):
    """Enumeration for payment methods"""

    CASH = "cash"
    BANK_TRANSFER = "bank_transfer"
    CREDIT_CARD = "credit_card"
    PAYPAL = "paypal"
    CHECK = "check"
    OTHER = "other"


class Invoice(db.Model):
    """Customer invoices - comprehensive billing system"""

    __tablename__ = "invoice"

    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(50), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=True)
    quote_id = db.Column(db.Integer, db.ForeignKey("quote.id"), nullable=True)
    price_quote_id = db.Column(
        db.Integer, db.ForeignKey("price_quote.id"), nullable=True
    )

    # Invoice details
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    business_category = db.Column(db.String(50))

    # Dates
    created_at = db.Column(db.DateTime, default=local_now)
    updated_at = db.Column(db.DateTime, default=local_now, onupdate=local_now)
    invoice_date = db.Column(db.Date, default=lambda: local_now().date())
    due_date = db.Column(db.Date, nullable=False)
    sent_at = db.Column(db.DateTime)
    viewed_at = db.Column(db.DateTime)
    paid_at = db.Column(db.DateTime)

    # Financial details
    subtotal = db.Column(db.Float, default=0.0)
    discount_amount = db.Column(db.Float, default=0.0)
    discount_percentage = db.Column(db.Float, default=0.0)
    tax_rate = db.Column(db.Float, default=17.0)  # Israel VAT
    tax_amount = db.Column(db.Float, default=0.0)
    total = db.Column(db.Float, default=0.0)
    currency = db.Column(db.String(3), default="ILS")

    # Status and payment tracking
    status = db.Column(db.String(20), default=InvoiceStatus.DRAFT)
    payment_status = db.Column(db.String(20), default="unpaid")
    payment_method = db.Column(db.String(50))
    payment_reference = db.Column(
        db.String(100)
    )  # Bank reference, transaction ID, etc.

    # Additional info
    notes = db.Column(db.Text)
    terms_conditions = db.Column(db.Text)
    custom_fields = db.Column(db.JSON)
    file_path = db.Column(db.String(255))  # Path to generated PDF

    # SMS and notification tracking
    sms_sent = db.Column(db.Boolean, default=False)
    sms_sent_at = db.Column(db.DateTime)
    reminder_count = db.Column(db.Integer, default=0)
    last_reminder_sent = db.Column(db.DateTime)

    # Relationships
    customer = db.relationship("Customer", backref="invoices")
    order = db.relationship("Order", backref="invoices")
    quote = db.relationship("Quote", backref="invoices")
    price_quote = db.relationship("PriceQuote", backref="invoices")
    items = db.relationship(
        "InvoiceItem", backref="invoice", cascade="all, delete-orphan"
    )
    payments = db.relationship(
        "Payment", backref="invoice", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Invoice {self.invoice_number} - {self.total} {self.currency}>"

    @property
    def is_overdue(self):
        """Check if invoice is overdue"""
        from services.timezone_service import get_current_local_time

        current_date = get_current_local_time().date()
        return (
            self.status in ["sent", "viewed"]
            and self.due_date < current_date
            and self.payment_status != "paid"
        )

    @property
    def days_overdue(self):
        """Calculate days overdue"""
        if not self.is_overdue:
            return 0
        from services.timezone_service import get_current_local_time

        current_date = get_current_local_time().date()
        return (current_date - self.due_date).days

    @property
    def amount_paid(self):
        """Calculate total amount paid"""
        return sum(
            payment.amount
            for payment in self.payments
            if payment.status == PaymentStatus.COMPLETED
        )

    @property
    def amount_outstanding(self):
        """Calculate outstanding amount"""
        return max(0, self.total - self.amount_paid)


class InvoiceItem(db.Model):
    """Individual line items on an invoice"""

    __tablename__ = "invoice_item"

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoice.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=True)
    order_item_id = db.Column(db.Integer, db.ForeignKey("order_item.id"), nullable=True)
    quote_item_id = db.Column(db.Integer, db.ForeignKey("quote_item.id"), nullable=True)

    # Item details
    description = db.Column(db.String(500), nullable=False)
    quantity = db.Column(db.Float, default=1.0)
    unit_price = db.Column(db.Float, default=0.0)
    discount_percentage = db.Column(db.Float, default=0.0)
    item_total = db.Column(db.Float, default=0.0)

    # Additional details
    notes = db.Column(db.Text)
    sort_order = db.Column(db.Integer, default=0)

    # Relationships
    product = db.relationship("Product", backref="invoice_items")
    order_item = db.relationship("OrderItem", backref="invoice_items")
    quote_item = db.relationship("QuoteItem", backref="invoice_items")

    def __repr__(self):
        return f"<InvoiceItem {self.description} - {self.quantity} x {self.unit_price}>"


class Payment(db.Model):
    """Payment records for invoices"""

    __tablename__ = "payment"

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoice.id"), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False)

    # Payment details
    payment_number = db.Column(db.String(50), unique=True)
    amount = db.Column(db.Float, nullable=False)
    currency = db.Column(db.String(3), default="ILS")
    payment_method = db.Column(db.String(50), default=PaymentMethod.BANK_TRANSFER)
    payment_date = db.Column(db.DateTime, default=local_now)

    # Reference and tracking
    reference_number = db.Column(db.String(100))  # Bank reference, transaction ID
    external_transaction_id = db.Column(
        db.String(100)
    )  # Payment gateway transaction ID
    status = db.Column(db.String(20), default=PaymentStatus.PENDING)

    # Additional info
    notes = db.Column(db.Text)
    processed_by = db.Column(db.String(100))  # Who processed the payment
    created_at = db.Column(db.DateTime, default=local_now)
    updated_at = db.Column(db.DateTime, default=local_now, onupdate=local_now)

    # SMS notification tracking
    confirmation_sms_sent = db.Column(db.Boolean, default=False)
    confirmation_sms_sent_at = db.Column(db.DateTime)

    # Relationships
    customer = db.relationship("Customer", backref="payments")

    def __repr__(self):
        return f"<Payment {self.payment_number} - {self.amount} {self.currency}>"


class Product(db.Model):
    """Products and services offered to customers"""

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    short_description = db.Column(db.String(500))
    sku = db.Column(db.String(50), unique=True, nullable=True)  # Stock keeping unit

    # Enhanced pricing
    price = db.Column(db.Float, default=0.0)  # Base price
    sale_price = db.Column(db.Float)  # Optional sale price
    cost = db.Column(db.Float)  # Cost price for profit calculation
    currency = db.Column(db.String(10), default="ILS")
    pricing_type = db.Column(
        db.String(20), default="fixed"
    )  # fixed, hourly, monthly, custom

    # Product categorization
    category = db.Column(db.String(50), nullable=False)  # Uses ProductCategory enum
    business_category = db.Column(db.String(50))  # Which business domain
    brand_id = db.Column(db.Integer, db.ForeignKey("brand.id"), nullable=True)

    # Enhanced product details
    duration = db.Column(db.String(50))  # משך זמן השירות
    complexity = db.Column(db.String(20), default="medium")  # simple, medium, complex
    delivery_time = db.Column(db.String(100))  # זמן אספקה

    # Features and specifications
    features = db.Column(db.JSON)  # רשימת תכונות
    specifications = db.Column(db.JSON)  # מפרטים טכניים
    requirements = db.Column(db.JSON)  # דרישות מהלקוח

    # Tags and keywords
    tags = db.Column(db.JSON)  # תגיות לחיפוש
    keywords = db.Column(db.JSON)  # מילות מפתח

    # Status and visibility
    is_active = db.Column(db.Boolean, default=True)
    is_service = db.Column(
        db.Boolean, default=False
    )  # True for services, False for physical products
    is_featured = db.Column(db.Boolean, default=False)
    is_popular = db.Column(db.Boolean, default=False)
    sort_order = db.Column(db.Integer, default=0)

    # System fields
    tax_rate = db.Column(db.Float, default=17.0)  # Israel VAT
    notes = db.Column(db.Text)
    image_path = db.Column(db.String(255))  # Path to product image
    gallery_images = db.Column(db.JSON)  # Multiple images
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    variants = db.relationship(
        "ServiceVariant",
        backref="product",
        lazy="dynamic",
        cascade="all, delete-orphan",
    )
    # Note: SMS quote items and quote items managed through backref from their respective models

    def get_current_price(self):
        """מחזיר את המחיר הנוכחי (מחיר מבצע או מחיר בסיס)"""
        return self.sale_price if self.sale_price else self.price

    def get_discount_percentage(self):
        """מחזיר אחוז הנחה אם קיים מחיר מבצע"""
        if self.sale_price and self.price > self.sale_price:
            return round(((self.price - self.sale_price) / self.price) * 100)
        return 0

    def __repr__(self):
        return f"<Product {self.name} - {self.price}>"


class SearchQuery(db.Model):
    """מודל לשמירת שאילתות חיפוש למערכת הלידים החכמה"""

    id = db.Column(db.Integer, primary_key=True)
    query = db.Column(db.String(500), nullable=False)
    business_category = db.Column(db.String(50))
    status = db.Column(
        db.String(20), default="pending"
    )  # pending, processing, completed, failed
    results_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    execution_time = db.Column(db.Float)  # זמן ביצוע בשניות
    error_message = db.Column(db.Text)
    search_method = db.Column(
        db.String(50), default="google_dorks"
    )  # google_dorks, httpx, crawlee

    def __repr__(self):
        return f"<SearchQuery {self.query[:50]}...>"


class CampaignStatus(str, Enum):
    """Enumeration for campaign status"""

    DRAFT = "draft"
    SCHEDULED = "scheduled"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CampaignType(str, Enum):
    """Enumeration for campaign types"""

    REAL_ESTATE = "real_estate"
    WEB_DEVELOPMENT = "web_development"
    EDUCATION = "education"
    GENERAL = "general"


class Campaign(db.Model):
    """SMS marketing campaigns"""

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    brand_id = db.Column(
        db.Integer, db.ForeignKey("brand.id"), nullable=True
    )  # Direct brand connection
    campaign_type = db.Column(db.String(50), nullable=False)  # Uses CampaignType enum
    status = db.Column(db.String(20), default=CampaignStatus.DRAFT)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    scheduled_start = db.Column(db.DateTime)
    scheduled_end = db.Column(db.DateTime)
    template_id = db.Column(db.Integer, db.ForeignKey("template.id"))
    sender_number = db.Column(db.String(20), nullable=False)  # The number to send from
    audience_filter = db.Column(db.JSON)  # Rules for selecting recipients
    tracking_data = db.Column(
        db.JSON,
        default={
            "messages_sent": 0,
            "delivered": 0,
            "failed": 0,
            "responses_received": 0,
            "conversion_rate": 0,
        },
    )  # Campaign performance metrics
    frequency_type = db.Column(
        db.String(20), default="one_time"
    )  # one_time, daily, weekly, monthly
    recurring_days = db.Column(
        db.JSON
    )  # For recurring campaigns - which days to send (0-6 for weekly)
    time_of_day = db.Column(
        db.String(5)
    )  # For recurring campaigns - what time to send (HH:MM)
    max_recipients_per_batch = db.Column(db.Integer, default=100)  # Rate limiting
    min_delay_between_messages = db.Column(db.Integer, default=1)  # In seconds
    active_hours_start = db.Column(
        db.Integer, default=9
    )  # Only send between these hours (24h format)
    active_hours_end = db.Column(db.Integer, default=21)  # End hour for sending
    target_segment = db.Column(db.String(50))  # leads, customers, both
    lead_status_filter = db.Column(db.JSON)  # Filter by lead status
    interest_level_filter = db.Column(db.JSON)  # Filter by interest level (min/max)
    is_test = db.Column(db.Boolean, default=False)  # Mark test campaigns
    test_recipients = db.Column(db.JSON)  # List of test recipient numbers
    send_test_message = db.Column(
        db.Boolean, default=False
    )  # Send a test message first

    def __init__(self, **kwargs):
        """Initialize campaign with default values"""
        super(Campaign, self).__init__(**kwargs)
        if not self.tracking_data:
            self.initialize_tracking_data()

    # Relationships
    brand = db.relationship("Brand", backref="campaigns", foreign_keys=[brand_id])
    template = db.relationship("Template", backref="campaigns")
    messages = db.relationship(
        "CampaignMessage", backref="campaign", cascade="all, delete-orphan"
    )
    recipients = db.relationship(
        "CampaignRecipient", backref="campaign", cascade="all, delete-orphan"
    )

    def initialize_tracking_data(self):
        """Initialize campaign tracking metrics"""
        self.tracking_data = {
            "messages_sent": 0,
            "delivered": 0,
            "failed": 0,
            "responses_received": 0,
            "conversion_rate": 0,
            "opt_outs": 0,
            "opens": 0,  # For future tracking links
            "clicks": 0,  # For future tracking links
            "recipient_segments": {
                "leads": 0,
                "customers": 0,
                "real_estate": 0,
                "web_development": 0,
                "education": 0,
                "general": 0,
            },
            "status_history": [],
        }

    def update_status(self, new_status):
        """Update campaign status with history tracking"""
        old_status = self.status
        self.status = new_status

        # Initialize tracking data if not exists
        if not self.tracking_data:
            self.initialize_tracking_data()

        # Add status change to history
        status_history = self.tracking_data.get("status_history", [])
        status_history.append(
            {
                "from": old_status,
                "to": new_status,
                "timestamp": datetime.utcnow().isoformat(),
            }
        )
        self.tracking_data["status_history"] = status_history

    def is_in_active_hours(self):
        """Check if current time is within active sending hours"""
        now = datetime.now().hour
        return self.active_hours_start <= now < self.active_hours_end

    def filter_recipients(self, leads=None, customers=None):
        """Filter potential recipients based on audience criteria"""
        from sqlalchemy import and_, or_

        # Default to all if none provided
        if leads is None:
            leads = Lead.query.all()
        if customers is None:
            customers = Customer.query.all()

        filtered_leads = []
        filtered_customers = []

        # Process the audience filter criteria
        target = self.target_segment or "both"

        if target in ("leads", "both") and self.lead_status_filter:
            # Filter leads by status
            allowed_statuses = self.lead_status_filter
            filtered_leads = [l for l in leads if l.status in allowed_statuses]

            # Filter by interest level if specified
            if self.interest_level_filter:
                min_level = self.interest_level_filter.get("min", 1)
                max_level = self.interest_level_filter.get("max", 5)
                filtered_leads = [
                    l
                    for l in filtered_leads
                    if min_level <= l.interest_level <= max_level
                ]

            # Filter by business category if in audience_filter
            if self.audience_filter and "business_categories" in self.audience_filter:
                allowed_categories = self.audience_filter["business_categories"]
                filtered_leads = [
                    l
                    for l in filtered_leads
                    if l.business_category in allowed_categories
                ]

        if target in ("customers", "both") and customers:
            filtered_customers = customers

            # Filter by business category if specified
            if self.audience_filter and "business_categories" in self.audience_filter:
                allowed_categories = self.audience_filter["business_categories"]
                filtered_customers = [
                    c
                    for c in filtered_customers
                    if c.business_category in allowed_categories
                ]

        return {"leads": filtered_leads, "customers": filtered_customers}

    def __repr__(self):
        return f"<Campaign {self.name} ({self.status})>"


class CampaignMessageType(str, Enum):
    """Enumeration for campaign message types"""

    INITIAL = "initial"
    FOLLOW_UP = "follow_up"
    REMINDER = "reminder"
    FINAL = "final"


class CampaignMessage(db.Model):
    """Messages within a campaign sequence"""

    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaign.id"), nullable=False)
    template_id = db.Column(db.Integer, db.ForeignKey("template.id"), nullable=False)
    message_type = db.Column(db.String(20), default=CampaignMessageType.INITIAL)
    sequence_order = db.Column(db.Integer, default=0)  # Order in the sequence
    delay_hours = db.Column(
        db.Integer, default=0
    )  # Hours to wait after previous message
    condition = db.Column(db.JSON)  # Conditions for sending this message
    is_active = db.Column(db.Boolean, default=True)  # Can disable specific messages
    target_audience = db.Column(db.String(20), default="all")  # all, leads, customers
    response_required = db.Column(
        db.Boolean, default=False
    )  # Wait for response before next message
    max_retries = db.Column(
        db.Integer, default=1
    )  # Number of retry attempts if sending fails
    scheduled_time = db.Column(db.DateTime)  # Specific scheduled time override
    custom_variables = db.Column(
        db.JSON
    )  # Additional variables specific to this message
    track_link_clicks = db.Column(
        db.Boolean, default=False
    )  # Future feature for link tracking
    notes = db.Column(db.Text)  # Internal notes about this message

    def __init__(self, **kwargs):
        """Initialize campaign message"""
        super(CampaignMessage, self).__init__(**kwargs)

    # Relationships
    template = db.relationship("Template", backref="campaign_messages")
    sent_messages = db.relationship(
        "SentCampaignMessage", backref="campaign_message", cascade="all, delete-orphan"
    )

    def render_for_recipient(self, recipient):
        """Render the template for a specific recipient with all variables resolved"""
        context = {}

        # Get custom fields from recipient
        try:
            # Get custom fields from recipient if it's a JSON string or a dict
            if recipient.custom_fields:
                if isinstance(recipient.custom_fields, str):
                    try:
                        custom_fields = json.loads(recipient.custom_fields)
                        context.update(custom_fields)
                    except json.JSONDecodeError:
                        # Log error but continue
                        logging.warning(
                            f"Invalid JSON in recipient.custom_fields: {recipient.custom_fields}"
                        )
                elif isinstance(recipient.custom_fields, dict):
                    context.update(recipient.custom_fields)

            # Add custom variables from this message if it's a JSON string or a dict
            if self.custom_variables:
                if isinstance(self.custom_variables, str):
                    try:
                        custom_variables = json.loads(self.custom_variables)
                        context.update(custom_variables)
                    except json.JSONDecodeError:
                        # Log error but continue
                        logging.warning(
                            f"Invalid JSON in self.custom_variables: {self.custom_variables}"
                        )
                elif isinstance(self.custom_variables, dict):
                    context.update(self.custom_variables)
        except Exception as e:
            # Log any other errors with variable handling
            logging.error(f"Error processing template variables: {str(e)}")
            # Continue with what we have

        # Add recipient phone number
        if recipient.phone_number:
            context["phone"] = recipient.phone_number.number
            context["phone_number"] = recipient.phone_number.number

        # Add name if available
        if recipient.lead_id:
            lead = Lead.query.get(recipient.lead_id)
            if lead and lead.name:
                context["name"] = lead.name
                context["lead_name"] = lead.name

        if recipient.customer_id:
            customer = Customer.query.get(recipient.customer_id)
            if customer:
                context["name"] = customer.name
                context["customer_name"] = customer.name
                if customer.company_name:
                    context["company"] = customer.company_name

        # Use the template renderer
        return self.template.render(context)

    def is_condition_met(self, recipient):
        """Check if conditions for sending this message are met"""
        if not self.condition:
            return True

        # Process conditions based on recipient status
        condition_type = self.condition.get("type")

        if condition_type == "response_received":
            # Check if recipient has responded to previous message
            previous_message = SentCampaignMessage.query.filter_by(
                campaign_id=self.campaign_id,
                recipient_id=recipient.id,
                sequence_order=self.sequence_order - 1,
            ).first()

            return previous_message and previous_message.response_received

        elif condition_type == "custom_field":
            # Check value of a custom field
            field = self.condition.get("field")
            value = self.condition.get("value")
            operator = self.condition.get("operator", "equals")

            if not field or not recipient.custom_fields:
                return False

            field_value = recipient.custom_fields.get(field)

            if operator == "equals":
                return field_value == value
            elif operator == "not_equals":
                return field_value != value
            elif operator == "contains":
                return value in str(field_value)
            elif operator == "greater_than":
                return field_value > value
            elif operator == "less_than":
                return field_value < value

        return True

    def __repr__(self):
        return f"<CampaignMessage {self.id} for Campaign {self.campaign_id}>"


class CampaignRecipient(db.Model):
    """Recipients of a campaign"""

    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaign.id"), nullable=False)
    phone_number_id = db.Column(
        db.Integer, db.ForeignKey("phone_number.id"), nullable=False
    )
    lead_id = db.Column(db.Integer, db.ForeignKey("lead.id"), nullable=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=True)
    status = db.Column(
        db.String(20), default="pending"
    )  # pending, active, completed, opted_out
    custom_fields = db.Column(db.JSON)  # For personalized message variables
    current_sequence = db.Column(
        db.Integer, default=0
    )  # Current position in message sequence
    last_message_sent = db.Column(db.DateTime)
    next_message_scheduled = db.Column(db.DateTime)
    total_messages_sent = db.Column(db.Integer, default=0)
    total_responses = db.Column(db.Integer, default=0)
    added_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_test_recipient = db.Column(db.Boolean, default=False)  # For testing campaigns
    last_activity = db.Column(db.DateTime)  # Last message received or sent
    engagement_score = db.Column(
        db.Float, default=0.0
    )  # Measure of recipient engagement
    bounce_count = db.Column(db.Integer, default=0)  # Count of failed deliveries
    last_response_at = db.Column(db.DateTime)  # When recipient last responded
    custom_tags = db.Column(db.JSON)  # Tags for segmentation
    unsubscribed = db.Column(db.Boolean, default=False)  # If recipient has opted out
    unsubscribe_reason = db.Column(db.String(255))  # Why they opted out
    deleted_at = db.Column(db.DateTime, nullable=True)  # For soft delete functionality

    def __init__(self, **kwargs):
        """Initialize campaign recipient"""
        super(CampaignRecipient, self).__init__(**kwargs)

    # Relationships
    phone_number = db.relationship("PhoneNumber", backref="campaign_recipients")
    received_messages = db.relationship(
        "SentCampaignMessage", backref="recipient", cascade="all, delete-orphan"
    )

    def has_responded_to_last_message(self):
        """Check if recipient has responded to their last message"""
        last_message = (
            SentCampaignMessage.query.filter_by(
                recipient_id=self.id,
                sequence_order=(
                    self.current_sequence - 1 if self.current_sequence > 0 else 0
                ),
            )
            .order_by(SentCampaignMessage.sent_at.desc())
            .first()
        )

        return last_message and last_message.response_received

    def update_engagement_score(self):
        """Calculate and update engagement score based on response rate"""
        if self.total_messages_sent == 0:
            return 0.0

        # Base score on response rate
        response_rate = self.total_responses / self.total_messages_sent

        # Adjust for recency of activity
        recency_factor = 1.0
        if self.last_activity:
            days_since_activity = (datetime.utcnow() - self.last_activity).days
            # Decrease score for older activity (max 30 days)
            recency_factor = max(0.1, 1.0 - (days_since_activity / 30.0))

        # Penalize bounce rate
        bounce_factor = 1.0
        if self.bounce_count > 0:
            bounce_factor = max(
                0.2, 1.0 - (self.bounce_count / self.total_messages_sent)
            )

        # Combine factors
        self.engagement_score = (
            response_rate * recency_factor * bounce_factor * 10
        )  # Scale to 0-10
        return self.engagement_score

    def can_receive_messages(self):
        """Determine if recipient can receive more messages"""
        return (
            self.status not in ("completed", "opted_out")
            and not self.unsubscribed
            and self.bounce_count < 3  # Stop after multiple bounces
        )

    def set_opted_out(self, reason=None):
        """Mark recipient as opted out"""
        self.status = "opted_out"
        self.unsubscribed = True
        self.unsubscribe_reason = reason
        self.last_activity = datetime.utcnow()

    def __repr__(self):
        return f"<CampaignRecipient {self.id} for Campaign {self.campaign_id}>"


class SentCampaignMessage(db.Model):
    """Records of messages sent as part of campaigns"""

    id = db.Column(db.Integer, primary_key=True)
    campaign_id = db.Column(db.Integer, db.ForeignKey("campaign.id"), nullable=False)
    campaign_message_id = db.Column(
        db.Integer, db.ForeignKey("campaign_message.id"), nullable=False
    )
    recipient_id = db.Column(
        db.Integer, db.ForeignKey("campaign_recipient.id"), nullable=False
    )
    message_id = db.Column(
        db.Integer, db.ForeignKey("message.id"), nullable=True
    )  # Link to the actual SMS message
    sent_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20))  # sent, delivered, failed
    response_received = db.Column(db.Boolean, default=False)
    response_message_id = db.Column(
        db.Integer, db.ForeignKey("message.id"), nullable=True
    )  # Link to response
    sequence_order = db.Column(db.Integer)  # Track where in sequence this message is
    delivery_attempts = db.Column(db.Integer, default=1)  # Number of sending attempts
    delivered_at = db.Column(db.DateTime)  # When message was confirmed delivered
    response_time = db.Column(db.Integer)  # Time in seconds until response received
    tracking_id = db.Column(db.String(100))  # Custom tracking ID for this message
    rendered_content = db.Column(db.Text)  # Final content after template rendering
    is_test = db.Column(db.Boolean, default=False)  # If this was a test message
    message_metadata = db.Column(db.JSON)  # Additional tracking data

    # Relationships
    message = db.relationship("Message", foreign_keys=[message_id])
    response = db.relationship("Message", foreign_keys=[response_message_id])
    campaign = db.relationship("Campaign", backref="sent_campaign_messages")
    # Note: campaign_message relationship is already defined in CampaignMessage.sent_messages with backref='campaign_message'
    # Note: recipient relationship is already defined in CampaignRecipient.received_messages with backref='recipient'

    def record_response(self, response_message_id):
        """Record a response to this campaign message"""
        self.response_received = True
        self.response_message_id = response_message_id

        # Update response time
        if self.sent_at:
            response_msg = Message.query.get(response_message_id)
            if response_msg and response_msg.sent_at:
                delta = response_msg.sent_at - self.sent_at
                self.response_time = delta.total_seconds()

        # Update recipient metadata
        if self.recipient:
            self.recipient.total_responses += 1
            self.recipient.last_response_at = datetime.utcnow()
            self.recipient.last_activity = datetime.utcnow()

            # Update engagement score
            self.recipient.update_engagement_score()

    def record_delivery_status(self, status):
        """Update delivery status information"""
        self.status = status

        if status == "delivered":
            self.delivered_at = datetime.utcnow()
        elif status == "failed":
            # Increment bounce count on recipient
            if self.recipient:
                self.recipient.bounce_count += 1

        # Update campaign tracking data
        if self.campaign and status in ("delivered", "failed"):
            if not self.campaign.tracking_data:
                self.campaign.initialize_tracking_data()

            self.campaign.tracking_data[status] = (
                self.campaign.tracking_data.get(status, 0) + 1
            )

    def get_message_type(self):
        """Get the type of message from its campaign message"""
        if not self.campaign_message:
            return None
        return self.campaign_message.message_type

    def __repr__(self):
        return f"<SentCampaignMessage {self.id} for Campaign {self.campaign_id}>"


# ===================================================================
# 🤖 AI SWARM EVENT SYSTEM - מערכת אירועי נחיל AI
# ===================================================================
# מערכת לניטור ופיקוח על פעילות הנחיל החכם


class SwarmEvent(db.Model):
    """אירועי מערכת הנחיל - מעקב אחר כל פעולה חכמה"""

    __tablename__ = "swarm_events"

    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(
        db.String(50), nullable=False
    )  # message_received, lead_created, campaign_triggered, etc.
    correlation_id = db.Column(db.String(100), nullable=False)  # מזהה ייחודי לעקיבה
    entity_type = db.Column(
        db.String(30), nullable=False
    )  # Message, Lead, Campaign, etc.
    entity_id = db.Column(db.Integer, nullable=False)  # ID של הישות

    # Event metadata
    event_data = db.Column(db.JSON)  # נתוני האירוע המלאים
    source_service = db.Column(db.String(50))  # שירות המקור
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # AI Processing
    ai_processed = db.Column(db.Boolean, default=False)
    ai_analysis = db.Column(db.JSON)  # תוצאות ניתוח AI
    actions_triggered = db.Column(db.JSON)  # פעולות שהופעלו

    def __repr__(self):
        return f"<SwarmEvent {self.event_type} - {self.entity_type}:{self.entity_id}>"


class SwarmAction(db.Model):
    """פעולות שמבצע הנחיל החכם"""

    __tablename__ = "swarm_actions"

    id = db.Column(db.Integer, primary_key=True)
    action_type = db.Column(
        db.String(50), nullable=False
    )  # auto_reply, categorize_lead, trigger_campaign
    correlation_id = db.Column(db.String(100), nullable=False)

    # Action context
    triggered_by_event_id = db.Column(db.Integer, db.ForeignKey("swarm_events.id"))
    target_entity_type = db.Column(db.String(30))
    target_entity_id = db.Column(db.Integer)

    # Execution details
    status = db.Column(
        db.String(20), default="pending"
    )  # pending, executing, completed, failed
    execution_data = db.Column(db.JSON)
    result_data = db.Column(db.JSON)

    # Timing
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    executed_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)

    # Safety & approval
    requires_approval = db.Column(db.Boolean, default=False)
    approved_by = db.Column(db.String(100))
    approval_timestamp = db.Column(db.DateTime)

    def __repr__(self):
        return f"<SwarmAction {self.action_type} - {self.status}>"


class UserJourney(db.Model):
    """מעקב אחר מסלול המשתמש החכם"""

    __tablename__ = "user_journeys"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.String(50), nullable=False)  # phone number or customer ID
    actor_type = db.Column(db.String(20), default="phone_number")

    # Journey state
    current_stage = db.Column(
        db.String(50), default="initial_contact"
    )  # initial_contact, inquiry, negotiation, closing
    journey_signals = db.Column(db.JSON)  # אותות ומחווים שזוהו
    last_action = db.Column(db.String(100))
    next_recommended_action = db.Column(db.String(100))

    # Context & memory
    conversation_context = db.Column(db.JSON)
    preferences = db.Column(db.JSON)
    interaction_history = db.Column(db.JSON)

    # Analytics
    engagement_score = db.Column(db.Float, default=0.0)
    conversion_probability = db.Column(db.Float, default=0.0)

    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    last_interaction_at = db.Column(db.DateTime)

    def __repr__(self):
        return f"<UserJourney {self.actor_id} - {self.current_stage}>"


class WordPressSite(db.Model):
    """מודל לניהול אתרי WordPress המחוברים למותגים"""

    __tablename__ = "wordpress_site"

    id = db.Column(db.Integer, primary_key=True)
    brand_id = db.Column(db.Integer, db.ForeignKey("brand.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)  # "אתר BDNHOST"
    url = db.Column(db.String(500), nullable=False)  # "https://bdnhost.co.il"
    username = db.Column(db.String(100), nullable=False)
    app_password_encrypted = db.Column(db.Text, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    last_tested = db.Column(db.DateTime)

    # Relations
    brand = db.relationship("Brand", backref="wordpress_sites")

    def __repr__(self):
        return f"<WordPressSite {self.name} - {self.url}>"

    def to_dict(self, include_posts=False):
        """המרה לJSON לצרכי API"""
        result = {
            "id": self.id,
            "brand_id": self.brand_id,
            "name": self.name,
            "url": self.url,
            "username": self.username,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_tested": self.last_tested.isoformat() if self.last_tested else None,
        }

        # הוסף פוסטים רק אם נדרש במפורש
        if include_posts:
            result["posts"] = [post.to_dict() for post in self.posts]

        return result


class WordPressPost(db.Model):
    """מודל לניהול פוסטים שנוצרו דרך המערכת"""

    __tablename__ = "wordpress_post"

    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(db.Integer, db.ForeignKey("wordpress_site.id"), nullable=False)
    wp_post_id = db.Column(db.Integer)  # ID ב-WordPress (יכול להיות NULL בזמן יצירה)
    title = db.Column(db.String(500), nullable=False)
    content = db.Column(db.Text)
    status = db.Column(db.String(20), default="draft")  # draft/publish/private
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    published_at = db.Column(db.DateTime)

    # Relations
    site = db.relationship("WordPressSite", backref="posts")

    def __repr__(self):
        return f"<WordPressPost {self.title} - {self.status}>"

    def to_dict(self):
        """המרה לJSON לצרכי API"""
        return {
            "id": self.id,
            "site_id": self.site_id,
            "wp_post_id": self.wp_post_id,
            "title": self.title,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "published_at": (
                self.published_at.isoformat() if self.published_at else None
            ),
        }


class AuditLog(db.Model):
    """מערכת audit logging לפעולות משתמשים קריטיות"""

    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)

    # User & Action details
    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=True
    )  # יכול להיות NULL לפעולות מערכת
    user_email = db.Column(db.String(120))  # שמירה נוספת למקרה של מחיקת משתמש
    action = db.Column(
        db.String(50), nullable=False
    )  # soft_delete, undo_delete, create, update, etc.

    # Entity details
    table_name = db.Column(db.String(50), nullable=False)  # שם הטבלה שעליה בוצעה הפעולה
    record_id = db.Column(db.Integer, nullable=False)  # ID של הרשומה
    entity_type = db.Column(db.String(50))  # campaign_recipient, lead, customer, etc.

    # Data tracking
    old_data = db.Column(db.JSON)  # המידע לפני השינוי
    new_data = db.Column(db.JSON)  # המידע אחרי השינוי
    changes_summary = db.Column(db.Text)  # תיאור קצר של השינויים

    # Request context
    ip_address = db.Column(db.String(45))  # תמיכה ב-IPv6
    user_agent = db.Column(db.Text)
    request_method = db.Column(db.String(10))  # GET, POST, PUT, DELETE
    request_url = db.Column(db.String(500))

    # Status & Results
    success = db.Column(db.Boolean, default=True)
    error_message = db.Column(db.Text)
    execution_time_ms = db.Column(db.Integer)  # זמן ביצוע במילישניות

    # Timestamps
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relations
    user = db.relationship("User", backref="audit_logs")

    def __repr__(self):
        return f"<AuditLog {self.action} on {self.table_name}:{self.record_id} by {self.user_email}>"

    def to_dict(self):
        """המרה לJSON לצרכי API"""
        return {
            "id": self.id,
            "user_email": self.user_email,
            "action": self.action,
            "table_name": self.table_name,
            "record_id": self.record_id,
            "entity_type": self.entity_type,
            "changes_summary": self.changes_summary,
            "ip_address": self.ip_address,
            "success": self.success,
            "error_message": self.error_message,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


# Import Landing Page models from separate module
from models_landing_pages import LandingPage, LandingPageStatus, LandingPageSubmission
