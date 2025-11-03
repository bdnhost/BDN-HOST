#!/usr/bin/env python3
"""
Script to add full_name column to the User table
"""

import sqlite3
import os
from pathlib import Path


def add_full_name_column():
    """Add full_name column to user table"""
    try:
        # Connect to the database
        db_path = Path("instance/sms_dashboard.db")

        if not db_path.exists():
            print(f"Database file not found at {db_path}")
            return False

        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()

        # Check if full_name column already exists
        cursor.execute("PRAGMA table_info(user)")
        columns = [column[1] for column in cursor.fetchall()]

        if "full_name" in columns:
            print("full_name column already exists in user table")
            return True

        # Add the full_name column
        cursor.execute("ALTER TABLE user ADD COLUMN full_name TEXT")
        print("Successfully added full_name column to user table")

        # Commit changes
        conn.commit()

        # Verify the column was added
        cursor.execute("PRAGMA table_info(user)")
        columns = [column[1] for column in cursor.fetchall()]

        if "full_name" in columns:
            print("✓ Column verification successful")
            return True
        else:
            print("✗ Column verification failed")
            return False

    except Exception as e:
        print(f"Error adding full_name column: {e}")
        return False

    finally:
        if "conn" in locals():
            conn.close()


if __name__ == "__main__":
    success = add_full_name_column()
    if success:
        print("Migration completed successfully!")
    else:
        print("Migration failed!")
        exit(1)
