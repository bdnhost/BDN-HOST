#!/usr/bin/env python3
"""
Database migration script to update tables with missing columns
"""
import sys
import os
import logging

# Add current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import app
from database import db
from models import Message
from sqlalchemy import text


def update_database():
    """Update database tables with missing columns"""

    with app.app_context():
        try:
            print("🔄 Starting database migration...")

            # Check current database schema
            print("📋 Checking current database schema...")

            # Get current message table columns
            result = db.session.execute(text("PRAGMA table_info(message)")).fetchall()
            existing_columns = [row[1] for row in result]  # row[1] is column name
            print(f"📊 Existing message columns: {existing_columns}")

            # Check if delivery_status column exists
            if "delivery_status" not in existing_columns:
                print("➕ Adding delivery_status column...")
                db.session.execute(
                    text("ALTER TABLE message ADD COLUMN delivery_status VARCHAR(50)")
                )

            if "delivery_confirmed_at" not in existing_columns:
                print("➕ Adding delivery_confirmed_at column...")
                db.session.execute(
                    text(
                        "ALTER TABLE message ADD COLUMN delivery_confirmed_at DATETIME"
                    )
                )

            # Check current thread table columns
            result = db.session.execute(text("PRAGMA table_info(thread)")).fetchall()
            thread_existing_columns = [row[1] for row in result]

            # Check current lead table columns
            result = db.session.execute(text("PRAGMA table_info(lead)")).fetchall()
            lead_existing_columns = [row[1] for row in result]

            # Lead table missing columns
            lead_missing_columns = ["brand_id"]

            for col in lead_missing_columns:
                if col not in lead_existing_columns:
                    print(f"➕ Adding lead column: {col}")
                    if col == "brand_id":
                        col_type = "INTEGER"
                    else:
                        col_type = "TEXT"

                    db.session.execute(
                        text(f"ALTER TABLE lead ADD COLUMN {col} {col_type}")
                    )

            # Check current customer table columns
            result = db.session.execute(text("PRAGMA table_info(customer)")).fetchall()
            customer_existing_columns = [row[1] for row in result]

            # Customer table missing columns
            customer_missing_columns = ["brand_id"]

            for col in customer_missing_columns:
                if col not in customer_existing_columns:
                    print(f"➕ Adding customer column: {col}")
                    if col == "brand_id":
                        col_type = "INTEGER"
                    else:
                        col_type = "TEXT"

                    db.session.execute(
                        text(f"ALTER TABLE customer ADD COLUMN {col} {col_type}")
                    )

            # Check current price_quote table columns
            result = db.session.execute(
                text("PRAGMA table_info(price_quote)")
            ).fetchall()
            price_quote_existing_columns = [row[1] for row in result]

            # PriceQuote table missing columns
            price_quote_missing_columns = ["brand_id"]

            for col in price_quote_missing_columns:
                if col not in price_quote_existing_columns:
                    print(f"➕ Adding price_quote column: {col}")
                    if col == "brand_id":
                        col_type = "INTEGER"
                    else:
                        col_type = "TEXT"

                    db.session.execute(
                        text(f"ALTER TABLE price_quote ADD COLUMN {col} {col_type}")
                    )

            # Check current brand table columns
            result = db.session.execute(text("PRAGMA table_info(brand)")).fetchall()
            brand_existing_columns = [row[1] for row in result]

            # Brand table missing columns
            brand_missing_columns = [
                "company_name",
                "company_registration_number",
                "tax_id",
                "address_line1",
                "address_line2",
                "city",
                "postal_code",
                "country",
                "contact_fax",
                "accent_color",
                "payment_terms",
                "quote_validity_days",
                "quote_footer_text",
                "slogan",
                "about_text",
                "specialties",
                "industry",
                "target_audience",
                "brand_personality",
                "tone_of_voice",
                "keywords",
                "content_guidelines",
                "visual_style",
                "font_family",
                "image_style",
                "social_media_strategy",
                "competitor_analysis",
                "content_templates",
                "brand_values",
                "mission",
                "vision",
                "sample_content",
                "ai_description",
                "ai_instructions",
                "ai_context",
                "updated_at",
            ]

            # Order table missing columns
            try:
                result = db.session.execute(
                    text('PRAGMA table_info("order")')
                ).fetchall()
                order_existing_columns = [row[1] for row in result]

                # Order table missing columns
                order_missing_columns = [
                    "last_sms_sent",
                    "approved_at",
                    "rejected_at",
                ]

                for col in order_missing_columns:
                    if col not in order_existing_columns:
                        print(f"➕ Adding order column: {col}")
                        if col in ["last_sms_sent", "approved_at", "rejected_at"]:
                            col_type = "DATETIME"
                        else:
                            col_type = "TEXT"

                        db.session.execute(
                            text(f'ALTER TABLE "order" ADD COLUMN {col} {col_type}')
                        )

            except Exception as e:
                print(f"⚠️ Order table check failed: {e}")

            # CampaignRecipient table missing columns
            try:
                result = db.session.execute(
                    text('PRAGMA table_info("campaign_recipient")')
                ).fetchall()
                campaign_recipient_existing_columns = [row[1] for row in result]

                # CampaignRecipient table missing columns
                campaign_recipient_missing_columns = [
                    "deleted_at",
                ]

                for col in campaign_recipient_missing_columns:
                    if col not in campaign_recipient_existing_columns:
                        print(f"➕ Adding campaign_recipient column: {col}")
                        if col == "deleted_at":
                            col_type = "DATETIME"
                        else:
                            col_type = "TEXT"

                        db.session.execute(
                            text(
                                f'ALTER TABLE "campaign_recipient" ADD COLUMN {col} {col_type}'
                            )
                        )

            except Exception as e:
                print(f"⚠️ CampaignRecipient table check failed: {e}")

            for col in brand_missing_columns:
                if col not in brand_existing_columns:
                    print(f"➕ Adding brand column: {col}")
                    if col in [
                        "keywords",
                        "content_guidelines",
                        "content_templates",
                        "brand_values",
                        "mission",
                        "vision",
                        "sample_content",
                        "ai_instructions",
                        "ai_context",
                    ]:
                        col_type = "TEXT"
                    elif col in [
                        "specialties",
                        "about_text",
                        "slogan",
                        "company_name",
                        "company_registration_number",
                        "tax_id",
                        "address_line1",
                        "address_line2",
                        "city",
                        "postal_code",
                        "country",
                        "contact_fax",
                        "website_url",
                        "quote_footer_text",
                        "industry",
                        "target_audience",
                        "brand_personality",
                        "tone_of_voice",
                        "visual_style",
                        "font_family",
                        "image_style",
                        "social_media_strategy",
                        "competitor_analysis",
                        "ai_description",
                    ]:
                        col_type = "TEXT"
                    elif col in ["payment_terms"]:
                        col_type = "TEXT"
                    elif col in ["quote_validity_days"]:
                        col_type = "INTEGER"
                    elif col in ["accent_color"]:
                        col_type = "TEXT"
                    else:
                        col_type = "TEXT"

                    db.session.execute(
                        text(f"ALTER TABLE brand ADD COLUMN {col} {col_type}")
                    )

            # Thread table missing columns
            thread_missing_columns = [
                "conversation_summary",
                "conversation_stage",
                "customer_needs",
                "pending_actions",
                "previous_requests",
                "conversation_context",
                "last_ai_analysis",
                "response_history",
            ]

            for col in thread_missing_columns:
                if col not in thread_existing_columns:
                    print(f"➕ Adding thread column: {col}")
                    if col in ["conversation_summary", "conversation_stage"]:
                        col_type = "TEXT"
                    elif col in [
                        "customer_needs",
                        "pending_actions",
                        "previous_requests",
                        "conversation_context",
                        "last_ai_analysis",
                        "response_history",
                    ]:
                        col_type = "JSON"
                    else:
                        col_type = "TEXT"

                    db.session.execute(
                        text(f"ALTER TABLE thread ADD COLUMN {col} {col_type}")
                    )

            # Commit changes
            db.session.commit()
            print("✅ Database migration completed successfully!")

            # Verify changes
            result = db.session.execute(text("PRAGMA table_info(message)")).fetchall()
            final_columns = [row[1] for row in result]
            print(f"📊 Final message columns: {final_columns}")

            # Test query
            try:
                count = Message.query.count()
                print(f"🎉 Test query successful! Message count: {count}")
            except Exception as e:
                print(f"❌ Test query failed: {e}")
                raise

        except Exception as e:
            print(f"❌ Migration failed: {e}")
            db.session.rollback()
            raise


if __name__ == "__main__":
    update_database()
