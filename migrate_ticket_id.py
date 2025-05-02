import os
import psycopg2
from psycopg2 import sql
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def run_migration():
    """Migrates the database schema to add ticket_id field to Message table"""
    try:
        # Get database connection string from environment
        conn_string = os.environ.get("DATABASE_URL")
        if not conn_string:
            raise ValueError("DATABASE_URL environment variable is required")

        logger.info("Connecting to database...")
        # Connect to database
        conn = psycopg2.connect(conn_string)
        cursor = conn.cursor()

        # Begin transaction
        conn.autocommit = False

        # Check if ticket_id column already exists
        logger.info("Checking if ticket_id column exists...")
        cursor.execute(
            """SELECT column_name FROM information_schema.columns 
               WHERE table_name = 'message' AND column_name = 'ticket_id'""")
        if cursor.fetchone() is None:
            # Add ticket_id column to message table
            logger.info("Adding ticket_id column to message table...")
            cursor.execute(
                sql.SQL("ALTER TABLE message ADD COLUMN ticket_id VARCHAR(100)")
            )
            logger.info("Column added successfully")
        else:
            logger.info("ticket_id column already exists, skipping")

        # Commit transaction
        conn.commit()
        logger.info("Migration completed successfully")

    except Exception as e:
        logger.error(f"Error during migration: {e}")
        # Roll back if there's an error
        if 'conn' in locals() and conn:
            conn.rollback()
        raise
    finally:
        # Close database connection
        if 'cursor' in locals() and cursor:
            cursor.close()
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    run_migration()
