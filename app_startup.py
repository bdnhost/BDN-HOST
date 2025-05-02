#!/usr/bin/env python

"""
Application startup script with database validation.

This script ensures the database schema is correct before starting the application.
It integrates the schema validator to detect and fix issues automatically.
"""

import os
import sys
import logging
from app import app
from db_schema_validator import validate_schema

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def start_with_verified_schema(auto_fix=True):
    """
    Verify database schema before starting the application.
    
    Args:
        auto_fix (bool): Whether to automatically fix schema issues
        
    Returns:
        bool: True if schema is valid and app can start, False otherwise
    """
    logger.info("Verifying database schema before application startup...")
    
    try:
        # Run schema validation
        schema_valid = validate_schema(auto_fix=auto_fix)
        
        if not schema_valid:
            if auto_fix:
                logger.error("Failed to automatically fix database schema issues. Application will not start.")
            else:
                logger.error("Database schema issues detected. Run with --fix to automatically fix them.")
            return False
            
        logger.info("Database schema validation successful! Application is ready to start.")
        return True
        
    except Exception as e:
        logger.exception(f"Error during schema validation: {str(e)}")
        return False


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Application startup with schema validation')
    parser.add_argument('--no-auto-fix', action='store_true', help='Disable automatic schema fixes')
    parser.add_argument('--no-validate', action='store_true', help='Skip schema validation entirely')
    
    args = parser.parse_args()
    
    # Validate schema unless explicitly disabled
    if not args.no_validate:
        success = start_with_verified_schema(auto_fix=not args.no_auto_fix)
        if not success:
            sys.exit(1)
            
    # Continue with application startup
    logger.info("Starting application...")
