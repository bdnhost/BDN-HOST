#!/usr/bin/env python

"""
Database Schema Validator

This script verifies that the database schema matches the SQLAlchemy models,
and can automatically create migrations when discrepancies are found.

This should be run as part of the deployment process or system startup.
"""

import os
import logging
import time
import sys
from app import app, db
from sqlalchemy import inspect
from migrations import run_migration_process, init_migrations
from models import Lead, Customer, Message, Campaign, Template, CampaignMessage, \
    CampaignRecipient, SentCampaignMessage, Setting, Thread, PhoneNumber, \
    Analytics, Response

# Configure logging
log_format = '%(asctime)s - %(levelname)s - %(message)s'
logging.basicConfig(level=logging.INFO, format=log_format)
logger = logging.getLogger(__name__)

# Get file handler for logging to file
logfile = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'logs', 'schema_validator.log')
os.makedirs(os.path.dirname(logfile), exist_ok=True)
file_handler = logging.FileHandler(logfile)
file_handler.setFormatter(logging.Formatter(log_format))
logger.addHandler(file_handler)

# List of all models to check
MODELS = [
    Lead, Customer, Message, Campaign, Template, CampaignMessage,
    CampaignRecipient, SentCampaignMessage, Setting, Thread, PhoneNumber,
    Analytics, Response
]


def compare_schemas():
    """
    Compare SQLAlchemy models with actual database schema.
    
    Returns:
        tuple: (is_valid, discrepancies) where:
            - is_valid (bool): True if schemas match, False otherwise
            - discrepancies (dict): Details of found discrepancies by table
    """
    with app.app_context():
        inspector = inspect(db.engine)
        discrepancies = {}
        
        # Check each model against database
        for model in MODELS:
            table_name = model.__tablename__
            logger.debug(f"Checking table: {table_name}")
            
            # Check if table exists
            if not inspector.has_table(table_name):
                discrepancies[table_name] = {'missing_table': True}
                continue
                
            # Get columns from model and database
            model_columns = {c.name: c.type for c in model.__table__.columns}
            db_columns = {c['name']: c['type'] for c in inspector.get_columns(table_name)}
            
            # Find missing columns (in db but not in model)
            missing_columns = [col for col in model_columns if col not in db_columns]
            
            # Find extra columns (in model but not in db)
            extra_columns = [col for col in db_columns if col not in model_columns]
            
            # Find type mismatches
            type_mismatches = []
            for col_name in model_columns:
                if col_name in db_columns:
                    model_type = str(model_columns[col_name])
                    db_type = str(db_columns[col_name])
                    if not db_type.startswith(model_type.split('(')[0].lower()):
                        type_mismatches.append({
                            'column': col_name,
                            'model_type': model_type,
                            'db_type': db_type
                        })
            
            # Record all discrepancies for this table
            if missing_columns or extra_columns or type_mismatches:
                discrepancies[table_name] = {
                    'missing_columns': missing_columns,
                    'extra_columns': extra_columns,
                    'type_mismatches': type_mismatches
                }
        
        return (len(discrepancies) == 0, discrepancies)


def format_discrepancies(discrepancies):
    """
    Format discrepancies into a readable string.
    
    Args:
        discrepancies (dict): Dictionary of discrepancies by table
        
    Returns:
        str: Formatted string with discrepancy details
    """
    output = ["Database schema discrepancies found:"]
    
    for table, issues in discrepancies.items():
        output.append(f"\nTable: {table}")
        
        if issues.get('missing_table', False):
            output.append("  - Table is missing in database but defined in models")
            continue
            
        if issues.get('missing_columns', []):
            cols = issues['missing_columns']
            output.append(f"  - Missing columns in database: {', '.join(cols)}")
            
        if issues.get('extra_columns', []):
            cols = issues['extra_columns']
            output.append(f"  - Extra columns in database: {', '.join(cols)}")
            
        if issues.get('type_mismatches', []):
            output.append("  - Column type mismatches:")
            for mismatch in issues['type_mismatches']:
                output.append(f"    * {mismatch['column']}: model={mismatch['model_type']}, db={mismatch['db_type']}")
    
    return "\n".join(output)


def validate_schema(auto_fix=False):
    """
    Validate database schema against models and optionally fix issues.
    
    Args:
        auto_fix (bool): Whether to automatically fix schema issues with migrations
        
    Returns:
        bool: True if schema is valid or was successfully fixed, False otherwise
    """
    logger.info("Starting database schema validation...")
    
    # Check if schema is valid
    is_valid, discrepancies = compare_schemas()
    
    if is_valid:
        logger.info("Database schema is valid! All tables and columns match the models.")
        return True
        
    # Log discrepancies
    logger.warning(format_discrepancies(discrepancies))
    
    # Auto-fix with migrations if requested
    if auto_fix:
        logger.info("Attempting to fix schema discrepancies with migrations...")
        
        # Initialize migration repository if needed
        if not init_migrations():
            logger.error("Failed to initialize migration repository. Cannot auto-fix schema.")
            return False
            
        # Create and apply migration
        message = f"auto_fix_schema_{int(time.time())}"
        success = run_migration_process(message)
        
        if success:
            logger.info("Schema discrepancies have been fixed with migrations!")
            
            # Verify fix
            is_fixed, remaining = compare_schemas()
            if is_fixed:
                logger.info("Verification successful: schema is now valid!")
                return True
            else:
                logger.warning("Some discrepancies still remain after migration:")
                logger.warning(format_discrepancies(remaining))
                return False
        else:
            logger.error("Failed to fix schema discrepancies with migrations.")
            return False
    else:
        logger.warning("Schema validation failed. Use --fix to automatically fix issues.")
        return False


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Database Schema Validator')
    parser.add_argument('--fix', action='store_true', help='Automatically fix schema issues with migrations')
    parser.add_argument('--quiet', action='store_true', help='Suppress console output')
    
    args = parser.parse_args()
    
    # Handle quiet mode
    if args.quiet:
        logger.handlers = [h for h in logger.handlers if not isinstance(h, logging.StreamHandler)]
    
    # Validate schema and exit with appropriate code
    success = validate_schema(auto_fix=args.fix)
    sys.exit(0 if success else 1)
