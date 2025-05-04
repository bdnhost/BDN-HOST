from main import app
from app import db
from sqlalchemy import text
from sqlalchemy.dialects import postgresql
import sqlalchemy as sa
from sqlalchemy import inspect

# Add new columns to the customer table
def run_migration():
    connection = db.engine.connect()
    try:
        # Check if columns exist before adding
        inspector = inspect(db.engine)
        existing_columns = {column['name'] for column in inspector.get_columns('customer')}
        
        # Add columns that don't exist
        if 'custom_fields' not in existing_columns:
            connection.execute(text("ALTER TABLE customer ADD COLUMN custom_fields JSONB"))
            print("Added custom_fields column")
            
        if 'tags' not in existing_columns:
            connection.execute(text("ALTER TABLE customer ADD COLUMN tags JSONB"))
            print("Added tags column")
            
        if 'preferences' not in existing_columns:
            connection.execute(text("ALTER TABLE customer ADD COLUMN preferences JSONB"))
            print("Added preferences column")
            
        if 'language_preference' not in existing_columns:
            connection.execute(text("ALTER TABLE customer ADD COLUMN language_preference VARCHAR(10) DEFAULT 'he'"))
            print("Added language_preference column")
            
        if 'referral_source' not in existing_columns:
            connection.execute(text("ALTER TABLE customer ADD COLUMN referral_source VARCHAR(100)"))
            print("Added referral_source column")
            
        if 'birthday' not in existing_columns:
            connection.execute(text("ALTER TABLE customer ADD COLUMN birthday DATE"))
            print("Added birthday column")
            
        if 'status' not in existing_columns:
            connection.execute(text("ALTER TABLE customer ADD COLUMN status VARCHAR(20) DEFAULT 'active'"))
            print("Added status column")
            
        if 'last_contact' not in existing_columns:
            connection.execute(text("ALTER TABLE customer ADD COLUMN last_contact TIMESTAMP"))
            print("Added last_contact column")
            
        connection.commit()
        print("Migration completed successfully!")
    except Exception as e:
        connection.rollback()
        print(f"Migration failed: {str(e)}")
    finally:
        connection.close()

if __name__ == '__main__':
    with app.app_context():
        run_migration()
