import logging
from datetime import datetime
from sqlalchemy import MetaData, Table, Column, String, Text
from sqlalchemy.exc import OperationalError
from app import db

logger = logging.getLogger(__name__)

def has_column(table, column):
    """Check if a column exists in a table"""
    try:
        # Reflect the database to get metadata
        metadata = MetaData()
        metadata.reflect(bind=db.engine)
        reflected_table = metadata.tables.get(table)
        if reflected_table is None:
            logger.error(f"Table {table} does not exist")
            return False
        # Check if column exists in reflected table
        return column in reflected_table.columns
    except Exception as e:
        logger.error(f"Error checking column {column} in {table}: {str(e)}")
        return False

def add_column(table, column, type_def):
    """Add a column to a table if it doesn't exist"""
    if not has_column(table, column):
        try:
            with db.engine.connect() as conn:
                conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {type_def}")
                logger.info(f"Added column {column} to {table}")
                return True
        except Exception as e:
            logger.error(f"Error adding column {column} to {table}: {str(e)}")
            return False
    else:
        logger.info(f"Column {column} already exists in {table}")
        return True

def run_migration():
    """Migrates the database schema to add ticket_id field to Thread table"""
    logger.info("Running migration to add ticket_id to Thread table...")
    
    try:
        # Add ticket_id column to Thread table
        add_column('thread', 'ticket_id', 'VARCHAR(100)')
        add_column('thread', 'business_category', 'VARCHAR(50)')
        add_column('thread', 'summary', 'TEXT')
        
        # Update Thread records based on their first message
        # If the first message in a thread has a ticket_id, copy it to the thread
        with db.engine.connect() as conn:
            # Find thread IDs without ticket_ids but with messages that have ticket_ids
            update_query = """
            UPDATE thread 
            SET ticket_id = (
                SELECT message.ticket_id 
                FROM message 
                WHERE message.thread_id = thread.id 
                AND message.ticket_id IS NOT NULL 
                ORDER BY message.sent_at 
                LIMIT 1
            ) 
            WHERE thread.ticket_id IS NULL 
            AND EXISTS (
                SELECT 1 FROM message 
                WHERE message.thread_id = thread.id 
                AND message.ticket_id IS NOT NULL
            )
            """
            
            # Find thread IDs without business_category but with messages that have it
            update_business_query = """
            UPDATE thread 
            SET business_category = (
                SELECT message.business_category 
                FROM message 
                WHERE message.thread_id = thread.id 
                AND message.business_category IS NOT NULL 
                ORDER BY message.sent_at DESC 
                LIMIT 1
            ) 
            WHERE thread.business_category IS NULL 
            AND EXISTS (
                SELECT 1 FROM message 
                WHERE message.thread_id = thread.id 
                AND message.business_category IS NOT NULL
            )
            """
            
            # Execute updates
            conn.execute(update_query)
            conn.execute(update_business_query)
            
            # Generate ticket IDs for threads that don't have one
            ticket_query = """
            UPDATE thread 
            SET ticket_id = CONCAT('SMS-', id + 1000) 
            WHERE ticket_id IS NULL
            """
            conn.execute(ticket_query)
            
        logger.info("Migration successful")
        return True
        
    except Exception as e:
        logger.error(f"Migration failed: {str(e)}")
        return False

if __name__ == "__main__":
    from flask import Flask
    from app import app
    
    with app.app_context():
        run_migration()
