#!/usr/bin/env python

"""
Database maintenance tools.

This script provides utilities for database schema management and maintenance.
It can be run directly from the command line to check or fix schema issues.

Usage:
  python scripts/db_tools.py check     # Check for schema issues
  python scripts/db_tools.py fix       # Check and fix schema issues
  python scripts/db_tools.py export    # Export database schema to JSON
  python scripts/db_tools.py list      # List all models and their tables
"""

import os
import sys
import json
import logging
import argparse
from datetime import datetime
from sqlalchemy import inspect, text

# Add the parent directory to the path so we can import from the main app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import app, db
from models import Lead, Customer, Message, Campaign, Template, CampaignMessage, \
    CampaignRecipient, SentCampaignMessage, Setting, Thread, PhoneNumber, \
    Analytics, Response

# Configure logging
log_format = '%(asctime)s - %(levelname)s - %(message)s'
logging.basicConfig(
    level=logging.INFO,
    format=log_format,
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/db_tools.log')
    ]
)
logger = logging.getLogger(__name__)

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)

# Supported models
MODELS = [
    Lead, Customer, Message, Campaign, Template, CampaignMessage,
    CampaignRecipient, SentCampaignMessage, Setting, Thread, PhoneNumber,
    Analytics, Response
]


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
                logger.info(f"✓ Added column {column} to {table}")
                return True
            except Exception as e:
                logger.error(f"✗ Error adding column {column} to {table}: {str(e)}")
                return False
        else:
            logger.info(f"✓ Column {column} already exists in {table}")
            return True


def get_missing_columns(model):
    """Check if all columns in a model exist in the database"""
    with app.app_context():
        table_name = model.__tablename__
        missing_columns = []
        
        # Check if the table exists first
        inspector = inspect(db.engine)
        if not inspector.has_table(table_name):
            return "TABLE_MISSING"
        
        # Get actual columns in the database
        db_columns = {c['name'] for c in inspector.get_columns(table_name)}
        
        # Get expected columns from the model
        for column in model.__table__.columns:
            column_name = column.name
            if column_name not in db_columns:
                missing_columns.append((column_name, column.type))
        
        return missing_columns


def get_sql_type_for_column(column_type):
    """Convert SQLAlchemy column type to SQL type definition"""
    type_str = str(column_type)
    
    if 'INTEGER' in type_str.upper():
        return 'INTEGER'
    elif 'VARCHAR' in type_str.upper() or 'STRING' in type_str.upper():
        # Extract length if specified or use a default
        if '(' in type_str:
            length = type_str.split('(')[1].split(')')[0]
            return f'VARCHAR({length})'
        else:
            return 'VARCHAR(255)'
    elif 'DATETIME' in type_str.upper() or 'TIMESTAMP' in type_str.upper():
        return 'TIMESTAMP'
    elif 'BOOLEAN' in type_str.upper():
        return 'BOOLEAN'
    elif 'JSON' in type_str.upper():
        return 'JSON'
    elif 'TEXT' in type_str.upper():
        return 'TEXT'
    elif 'FLOAT' in type_str.upper() or 'REAL' in type_str.upper() or 'NUMERIC' in type_str.upper():
        return 'FLOAT'
    else:
        # Default to TEXT for unknown types
        logger.warning(f"Unknown column type {type_str}, defaulting to TEXT")
        return 'TEXT'


def check_schema(model, fix=False):
    """Check schema for a model and optionally fix issues"""
    with app.app_context():
        table_name = model.__tablename__
        logger.info(f"Checking {table_name} table...")
        
        missing_columns = get_missing_columns(model)
        
        if missing_columns == "TABLE_MISSING":
            logger.warning(f"✗ Table {table_name} doesn't exist in the database!")
            return False
            
        if not missing_columns:
            logger.info(f"✓ All columns in {table_name} are present.")
            return True
            
        # Log missing columns
        column_names = ", ".join([col[0] for col in missing_columns])
        logger.warning(f"✗ Missing columns in {table_name}: {column_names}")
        
        # Fix if requested
        if fix:
            logger.info(f"Fixing missing columns in {table_name}...")
            all_fixed = True
            
            for column_name, column_type in missing_columns:
                sql_type = get_sql_type_for_column(column_type)
                success = add_column(table_name, column_name, sql_type)
                if not success:
                    all_fixed = False
            
            return all_fixed
        
        return False


def check_all_schemas(fix=False):
    """Check schemas for all models and optionally fix issues"""
    with app.app_context():
        logger.info("Checking database schema for all models...")
        
        all_valid = True
        fixed_tables = []
        unfixed_tables = []
        
        for model in MODELS:
            table_name = model.__tablename__
            
            # Check and optionally fix
            if fix:
                success = check_schema(model, fix=True)
                if success:
                    fixed_tables.append(table_name)
                else:
                    unfixed_tables.append(table_name)
                    all_valid = False
            else:
                valid = check_schema(model, fix=False)
                if not valid:
                    all_valid = False
        
        # Summary
        if all_valid:
            logger.info("\n✓ Schema check completed successfully! All tables and columns match the models.")
        elif fix:
            if unfixed_tables:
                logger.warning(f"\n✗ Schema check completed with issues. Could not fix all tables: {', '.join(unfixed_tables)}")
                logger.info(f"Fixed tables: {', '.join(fixed_tables)}")
            else:
                logger.info("\n✓ Schema check completed successfully! All issues were fixed.")
        else:
            logger.warning("\n✗ Schema check completed with issues. Run with 'fix' to attempt repairs.")
        
        return all_valid


def export_schema():
    """Export database schema to a JSON file"""
    with app.app_context():
        schema = {}
        inspector = inspect(db.engine)
        
        # Get all table names from the database
        table_names = inspector.get_table_names()
        
        for table_name in table_names:
            # Get columns
            columns = []
            for column in inspector.get_columns(table_name):
                columns.append({
                    "name": column["name"],
                    "type": str(column["type"]),
                    "nullable": column["nullable"],
                    "default": str(column["default"]) if column["default"] is not None else None,
                    "autoincrement": column.get("autoincrement", "auto")
                })
            
            # Get primary keys
            pk = inspector.get_pk_constraint(table_name)
            
            # Get foreign keys
            fks = []
            for fk in inspector.get_foreign_keys(table_name):
                fks.append({
                    "referred_table": fk["referred_table"],
                    "referred_columns": fk["referred_columns"],
                    "constrained_columns": fk["constrained_columns"]
                })
            
            # Get indexes
            indexes = []
            for idx in inspector.get_indexes(table_name):
                indexes.append({
                    "name": idx["name"],
                    "columns": idx["column_names"],
                    "unique": idx["unique"]
                })
            
            # Add to schema
            schema[table_name] = {
                "columns": columns,
                "primary_key": pk.get("constrained_columns", []),
                "foreign_keys": fks,
                "indexes": indexes
            }
        
        # Save to file
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"schema_export_{timestamp}.json"
        os.makedirs("schema_exports", exist_ok=True)
        filepath = os.path.join("schema_exports", filename)
        
        with open(filepath, "w") as f:
            json.dump(schema, f, indent=2)
        
        logger.info(f"Schema exported to {filepath}")
        return filepath


def list_models():
    """List all models and their tables with column information"""
    with app.app_context():
        logger.info("Available models and their tables:")
        
        for model in MODELS:
            table_name = model.__tablename__
            logger.info(f"\n{model.__name__} ({table_name})")
            
            # Check if table exists in database
            inspector = inspect(db.engine)
            if not inspector.has_table(table_name):
                logger.warning(f"  ✗ Table does not exist in database")
                continue
            
            # Get columns from model
            model_columns = {c.name: str(c.type) for c in model.__table__.columns}
            
            # Get columns from database
            db_columns = {c['name']: str(c['type']) for c in inspector.get_columns(table_name)}
            
            # Compare and display
            all_column_names = sorted(set(list(model_columns.keys()) + list(db_columns.keys())))
            
            logger.info("  Columns:")
            for column_name in all_column_names:
                in_model = column_name in model_columns
                in_db = column_name in db_columns
                
                if in_model and in_db:
                    logger.info(f"    ✓ {column_name}: {model_columns[column_name]}")
                elif in_model and not in_db:
                    logger.warning(f"    ✗ {column_name}: {model_columns[column_name]} (missing in DB)")
                elif not in_model and in_db:
                    logger.warning(f"    ? {column_name}: {db_columns[column_name]} (not in model)")


def main():
    """Main entry point for the script"""
    parser = argparse.ArgumentParser(
        description="Database maintenance tools for schema management."
    )
    
    # Define commands
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Check command
    check_parser = subparsers.add_parser("check", help="Check database schema")
    
    # Fix command
    fix_parser = subparsers.add_parser("fix", help="Fix database schema issues")
    
    # Export command
    export_parser = subparsers.add_parser("export", help="Export database schema to JSON")
    
    # List command
    list_parser = subparsers.add_parser("list", help="List all models and their tables")
    
    args = parser.parse_args()
    
    if args.command == "check":
        check_all_schemas(fix=False)
    elif args.command == "fix":
        check_all_schemas(fix=True)
    elif args.command == "export":
        export_schema()
    elif args.command == "list":
        list_models()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
