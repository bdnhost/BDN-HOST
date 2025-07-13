#!/usr/bin/env python3
"""
Add N8N integration columns to the message table
"""

import os
from sqlalchemy import text

# Set up database URL
os.environ['DATABASE_URL'] = os.environ.get('DATABASE_URL', 'sqlite:///sms_dashboard.db')

from app import app, db

def add_n8n_columns():
    """Add the new N8N integration columns to the message table"""
    
    with app.app_context():
        try:
            # Check current columns (PostgreSQL version)
            result = db.session.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'message' 
                ORDER BY ordinal_position
            """))
            existing_columns = [row[0] for row in result.fetchall()]
            
            print("Current message table columns:")
            for col in existing_columns:
                print(f"  - {col}")
            
            # Add missing columns
            columns_to_add = [
                ('urgency', 'VARCHAR(20)'),
                ('confidence', 'FLOAT DEFAULT 0.0'),
                ('message_metadata', 'JSON')
            ]
            
            for col_name, col_type in columns_to_add:
                if col_name not in existing_columns:
                    print(f"Adding column: {col_name} ({col_type})")
                    try:
                        db.session.execute(text(f'ALTER TABLE message ADD COLUMN {col_name} {col_type}'))
                        print(f"✅ Added {col_name} column")
                    except Exception as e:
                        print(f"❌ Error adding {col_name}: {e}")
                else:
                    print(f"✅ Column {col_name} already exists")
            
            # Commit all changes
            db.session.commit()
            print("🎉 Database schema updated successfully")
            
            # Verify the changes
            result = db.session.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'message' 
                ORDER BY ordinal_position
            """))
            new_columns = [row[0] for row in result.fetchall()]
            
            print("\nUpdated message table columns:")
            for col in new_columns:
                print(f"  - {col}")
            
        except Exception as e:
            print(f"❌ Error updating database: {e}")
            db.session.rollback()

if __name__ == "__main__":
    add_n8n_columns()