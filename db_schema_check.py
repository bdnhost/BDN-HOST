#!/usr/bin/env python

"""
Simple database schema checker.

This script checks if the database schema matches the SQLAlchemy models
and provides detailed output on missing columns or tables.
"""

import os
import logging
import sys
from app import app, db
from sqlalchemy import inspect, text
from models import Lead, Customer, Message, Campaign, Template, CampaignMessage, \
    CampaignRecipient, SentCampaignMessage, Setting, Thread, PhoneNumber, \
    Analytics, Response

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('logs/schema_check.log')
    ]
)
logger = logging.getLogger(__name__)

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)

# List of all models to check
MODELS = [
    Lead, Customer, Message, Campaign, Template, CampaignMessage,
    CampaignRecipient, SentCampaignMessage, Setting, Thread, PhoneNumber,
    Analytics, Response
]


def has_column(table, column):
    """Check if a column exists in a table"""
    inspector = inspect(db.engine)
    columns = [c['name'] for c in inspector.get_columns(table)]
    return column in columns


def add_column(table, column, type_def):
    """Add a column to a table if it doesn't exist"""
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
        logger.info(f"Column {column} already exists in {table}")
        return True


def check_model_columns(model):
    """Check if all columns in a model exist in the database"""
    table_name = model.__tablename__
    missing_columns = []
    
    for column in model.__table__.columns:
        column_name = column.name
        if not has_column(table_name, column_name):
            missing_columns.append((column_name, column.type))
    
    return missing_columns


def fix_missing_columns(model, missing_columns):
    """Fix missing columns for a model"""
    table_name = model.__tablename__
    fix_results = []
    
    for column_name, column_type in missing_columns:
        # Determine the SQL type definition based on the SQLAlchemy type
        type_str = str(column_type)
        if 'INTEGER' in type_str.upper():
            sql_type = 'INTEGER'
        elif 'VARCHAR' in type_str.upper() or 'STRING' in type_str.upper():
            # Extract length if specified or use a default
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
            # Default to TEXT for unknown types
            sql_type = 'TEXT'
            logger.warning(f"Unknown column type {type_str} for {column_name}, defaulting to TEXT")
        
        # Add the column
        success = add_column(table_name, column_name, sql_type)
        fix_results.append((column_name, success))
    
    return fix_results


def check_and_fix_schema(auto_fix=False):
    """Check schema for all models and fix issues if requested"""
    with app.app_context():
        all_issues = {}
        all_fixes = {}
        
        for model in MODELS:
            table_name = model.__tablename__
            logger.info(f"Checking {table_name} table...")
            
            # Check if the table exists
            inspector = inspect(db.engine)
            if not inspector.has_table(table_name):
                logger.warning(f"Table {table_name} doesn't exist! It needs to be created.")
                all_issues[table_name] = "TABLE_MISSING"
                continue
            
            # Check columns
            missing_columns = check_model_columns(model)
            if missing_columns:
                column_names = ", ".join([col[0] for col in missing_columns])
                logger.warning(f"Missing columns in {table_name}: {column_names}")
                all_issues[table_name] = missing_columns
                
                # Auto-fix if requested
                if auto_fix:
                    logger.info(f"Fixing missing columns in {table_name}...")
                    fix_results = fix_missing_columns(model, missing_columns)
                    all_fixes[table_name] = fix_results
                    
                    # Log results
                    for column, success in fix_results:
                        if success:
                            logger.info(f"  ✓ Fixed column {column}")
                        else:
                            logger.error(f"  ✗ Failed to fix column {column}")
            else:
                logger.info(f"All columns in {table_name} are present.")
        
        # Summary
        if not all_issues:
            logger.info("\nNo schema issues found! All tables and columns match the models.")
            return True
        elif auto_fix and not any(issue == "TABLE_MISSING" for issue in all_issues.values()):
            # Check if we have any issues that weren't fixed
            unfixed_issues = False
            for table in all_issues:
                if table in all_fixes:
                    if any(not success for _, success in all_fixes[table]):
                        unfixed_issues = True
                else:
                    unfixed_issues = True
            
            if not unfixed_issues:
                logger.info("\nAll schema issues were successfully fixed!")
                return True
            else:
                logger.warning("\nSome schema issues could not be fixed automatically.")
                return False
        else:
            if auto_fix:
                logger.warning("\nSome schema issues could not be fixed automatically.")
            else:
                logger.warning("\nSchema issues found! Run with --fix to attempt automatic fixes.")
            return False


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Database Schema Checker')
    parser.add_argument('--fix', action='store_true', help='Automatically fix schema issues')
    parser.add_argument('--quiet', action='store_true', help='Suppress console output')
    
    args = parser.parse_args()
    
    # Handle quiet mode
    if args.quiet:
        logger.handlers = [h for h in logger.handlers if not isinstance(h, logging.StreamHandler)]
    
    # Run the check
    success = check_and_fix_schema(auto_fix=args.fix)
    sys.exit(0 if success else 1)
