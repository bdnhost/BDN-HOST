#!/usr/bin/env python

"""
Database migration manager using Flask-Migrate and Alembic.

This file provides tools to manage database migrations easily.
It ensures that changes to models are properly synced to the database schema.
"""

import os
import logging
from app import app, db
from flask_migrate import Migrate, MigrateCommand, init, migrate, upgrade

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize Flask-Migrate
migrate = Migrate(app, db)

# Migration directory path
MIGRATIONS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'migrations')


def init_migrations():
    """Initialize migration repository if it doesn't already exist"""
    with app.app_context():
        if not os.path.exists(MIGRATIONS_DIR):
            logger.info("Initializing migrations repository...")
            try:
                init(directory=MIGRATIONS_DIR)
                logger.info("Migration repository initialized successfully!")
                return True
            except Exception as e:
                logger.error(f"Failed to initialize migration repository: {str(e)}")
                return False
        else:
            logger.info("Migration repository already exists.")
            return True


def create_migration(message=None):
    """Create a new migration based on model changes"""
    with app.app_context():
        try:
            migrate_kwargs = {"directory": MIGRATIONS_DIR}
            if message:
                migrate_kwargs["message"] = message
                
            logger.info(f"Creating migration{' with message: ' + message if message else ''}...")
            migrate(**migrate_kwargs)
            logger.info("Migration created successfully!")
            return True
        except Exception as e:
            logger.error(f"Failed to create migration: {str(e)}")
            return False


def apply_migrations():
    """Apply all pending migrations"""
    with app.app_context():
        try:
            logger.info("Applying pending migrations...")
            upgrade(directory=MIGRATIONS_DIR)
            logger.info("Migrations applied successfully!")
            return True
        except Exception as e:
            logger.error(f"Failed to apply migrations: {str(e)}")
            return False


def run_migration_process(message=None):
    """Run the complete migration process: init, create, and apply"""
    # Initialize if needed
    if not init_migrations():
        return False
        
    # Create migration
    if not create_migration(message):
        return False
        
    # Apply migration
    if not apply_migrations():
        return False
        
    logger.info("Migration process completed successfully!")
    return True


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='Database migration manager')
    parser.add_argument('--message', '-m', help='Migration message')
    parser.add_argument('--init-only', action='store_true', help='Only initialize the migration repository')
    parser.add_argument('--create-only', action='store_true', help='Only create a migration without applying it')
    parser.add_argument('--apply-only', action='store_true', help='Only apply pending migrations')
    
    args = parser.parse_args()
    
    if args.init_only:
        init_migrations()
    elif args.create_only:
        if init_migrations():
            create_migration(args.message)
    elif args.apply_only:
        if init_migrations():
            apply_migrations()
    else:
        run_migration_process(args.message)
