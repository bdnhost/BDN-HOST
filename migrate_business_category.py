#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Migration script to add business_category field to Message table

This script adds a new column to the Message table for classifying messages
into different business domains.

Usage:
    python migrate_business_category.py
"""

import os
import logging
import psycopg2
from psycopg2 import sql
from datetime import datetime

from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

def run_migration():
    """Migrates the database schema to add business_category field to Message table"""
    logger.info("Starting migration to add business_category field to Message table")
    
    # Database connection parameters
    db_url = os.environ.get("DATABASE_URL")
    
    if not db_url:
        logger.error("DATABASE_URL environment variable not set")
        return False
    
    try:
        # Connect to the database
        logger.info("Connecting to database")
        conn = psycopg2.connect(db_url)
        cursor = conn.cursor()
        
        # Check if the business_category column already exists
        cursor.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'message' AND column_name = 'business_category'
        """)
        
        if cursor.fetchone():
            logger.info("business_category column already exists in message table")
            conn.close()
            return True
        
        # Add the business_category column if it doesn't exist
        logger.info("Adding business_category column to message table")
        cursor.execute("""
            ALTER TABLE message 
            ADD COLUMN business_category VARCHAR(50) DEFAULT 'general'
        """)
        
        # Commit the transaction
        conn.commit()
        logger.info("Migration completed successfully")
        
        # Close the database connection
        cursor.close()
        conn.close()
        
        return True
        
    except Exception as e:
        logger.error(f"Error during migration: {str(e)}")
        if 'conn' in locals() and conn:
            conn.close()
        return False


if __name__ == "__main__":
    # Run the migration
    success = run_migration()
    
    if success:
        logger.info("Migration completed successfully")
    else:
        logger.error("Migration failed")
