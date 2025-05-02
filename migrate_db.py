import os
import sys
import logging
import psycopg2
from psycopg2 import sql
from config import Config
from app import app, db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_migration():
    """Migrates the database schema to add new message analysis fields"""
    try:
        logger.info("Starting database migration...")
        conn = psycopg2.connect(Config.SQLALCHEMY_DATABASE_URI)
        cursor = conn.cursor()
        
        # Check if columns exist before adding them
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'message' AND column_name = 'secondary_intent'
        """)
        if not cursor.fetchone():
            logger.info("Adding secondary_intent column")
            cursor.execute("""
                ALTER TABLE message 
                ADD COLUMN secondary_intent VARCHAR(50)
            """)
        
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'message' AND column_name = 'topics'
        """)
        if not cursor.fetchone():
            logger.info("Adding topics column")
            cursor.execute("""
                ALTER TABLE message 
                ADD COLUMN topics JSONB
            """)
        
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'message' AND column_name = 'entities'
        """)
        if not cursor.fetchone():
            logger.info("Adding entities column")
            cursor.execute("""
                ALTER TABLE message 
                ADD COLUMN entities JSONB
            """)
        
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'message' AND column_name = 'priority_level'
        """)
        if not cursor.fetchone():
            logger.info("Adding priority_level column")
            cursor.execute("""
                ALTER TABLE message 
                ADD COLUMN priority_level INTEGER DEFAULT 3
            """)
        
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'message' AND column_name = 'tone'
        """)
        if not cursor.fetchone():
            logger.info("Adding tone column")
            cursor.execute("""
                ALTER TABLE message 
                ADD COLUMN tone VARCHAR(30)
            """)
        
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'message' AND column_name = 'language'
        """)
        if not cursor.fetchone():
            logger.info("Adding language column")
            cursor.execute("""
                ALTER TABLE message 
                ADD COLUMN language VARCHAR(20)
            """)
        
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'message' AND column_name = 'response_type'
        """)
        if not cursor.fetchone():
            logger.info("Adding response_type column")
            cursor.execute("""
                ALTER TABLE message 
                ADD COLUMN response_type VARCHAR(30)
            """)
            
        conn.commit()
        logger.info("Database migration completed successfully!")
        
    except Exception as e:
        logger.error(f"Error during migration: {str(e)}")
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    with app.app_context():
        run_migration()
        # Also create any missing tables defined in models
        db.create_all()
        logger.info("Database schema is now up to date.")
