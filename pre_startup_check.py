#!/usr/bin/env python

"""
A simple pre-startup database schema check.

This script is designed to run quickly and check if the database tables match
the model definitions, focusing only on the Campaign and CampaignMessage tables
which had issues in the past.

Usage:
  python pre_startup_check.py  # Check and fix schema issues
"""

import os
import sys
import logging
from sqlalchemy import inspect, text
from app import app, db
from models import Campaign, CampaignMessage

# Configure logging
log_format = '%(asctime)s - %(levelname)s - %(message)s'
logging.basicConfig(
    level=logging.INFO,
    format=log_format,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/schema_check.log')
    ]
)
logger = logging.getLogger(__name__)

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)

# Tables to check (focusing on those that had issues)
TARGET_MODELS = [Campaign, CampaignMessage]


def has_column(table, column):
    """Check if a column exists in a table"""
    with app.app_context():
        inspector = inspect(db.engine)
        columns = [c['name'] for c in inspector.get_columns(table)]
        return column in columns


def add_column(table, column, type_def):
    """Add a column to a table if it doesn't exist"""
    with app.app_context():
        if not has_column(table, column):
            try:
                # Use an SQL query to add the column
                query = f"ALTER TABLE {table} ADD COLUMN {column} {type_def}"
                db.session.execute(text(query))
                db.session.commit()
                logger.info(f"Added column {column} to {table}")
                return True
            except Exception as e:
                logger.error(f"Error adding column {column} to {table}: {str(e)}")
                return False
        else:
            logger.debug(f"Column {column} already exists in {table}")
            return True


def quick_check_schema():
    """Quick check for schema issues in problematic tables"""
    with app.app_context():
        has_issues = False
        fixed_columns = []
        not_fixed = []

        for model in TARGET_MODELS:
            table_name = model.__tablename__
            logger.info(f"Checking {table_name} table...")
            
            inspector = inspect(db.engine)
            if not inspector.has_table(table_name):
                logger.warning(f"Table {table_name} doesn't exist!")
                not_fixed.append(f"{table_name} (missing table)")
                has_issues = True
                continue
            
            # Get columns from model and database
            model_columns = {c.name: c.type for c in model.__table__.columns}
            db_columns = {c['name']: c['type'] for c in inspector.get_columns(table_name)}
            
            # Find missing columns
            for column_name, column_type in model_columns.items():
                if column_name not in db_columns:
                    logger.warning(f"Column {column_name} missing in {table_name}")
                    has_issues = True
                    
                    # Try to fix
                    type_str = str(column_type)
                    
                    # Determine SQL type
                    if 'INTEGER' in type_str.upper():
                        sql_type = 'INTEGER'
                    elif 'VARCHAR' in type_str.upper() or 'STRING' in type_str.upper():
                        if '(' in type_str:
                            length = type_str.split('(')[1].split(')')[0]
                            sql_type = f'VARCHAR({length})'
                        else:
                            sql_type = 'VARCHAR(255)'
                    elif 'DATETIME' in type_str.upper() or 'TIMESTAMP' in type_str.upper():
                        sql_type = 'TIMESTAMP'
                    elif 'BOOLEAN' in type_str.upper():
                        sql_type = 'BOOLEAN'
                    elif 'JSON' in type_str.upper():
                        sql_type = 'JSON'
                    elif 'TEXT' in type_str.upper():
                        sql_type = 'TEXT'
                    else:
                        sql_type = 'TEXT'
                    
                    # Add the column
                    success = add_column(table_name, column_name, sql_type)
                    if success:
                        fixed_columns.append(f"{table_name}.{column_name}")
                    else:
                        not_fixed.append(f"{table_name}.{column_name}")
        
        # Summary
        if not has_issues:
            logger.info("✓ All target tables and columns are present.")
            return True
        elif not not_fixed:
            logger.info(f"✓ Fixed all issues: {', '.join(fixed_columns)}")
            return True
        else:
            logger.warning(f"✗ Could not fix all issues: {', '.join(not_fixed)}")
            if fixed_columns:
                logger.info(f"✓ Fixed: {', '.join(fixed_columns)}")
            return False


if __name__ == "__main__":
    success = quick_check_schema()
    sys.exit(0 if success else 1)
