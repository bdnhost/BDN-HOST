#!/usr/bin/env python
"""Check the structure of the CampaignRecipient table"""

import sys
from app import app, db
from models import CampaignRecipient

def check_table_structure():
    """Print information about the CampaignRecipient table structure"""
    with app.app_context():
        # Inspect table columns
        columns = CampaignRecipient.__table__.columns
        print(f"CampaignRecipient table has {len(columns)} columns:")
        
        for column in columns:
            nullable = "NOT NULL" if not column.nullable else "NULL allowed"
            primary_key = "PRIMARY KEY" if column.primary_key else ""
            foreign_key = "" 
            for fk in column.foreign_keys:
                foreign_key = f"FOREIGN KEY -> {fk.target_fullname}"
            
            default = f"DEFAULT: {column.default.arg}" if column.default else ""
            
            print(f"  {column.name}: {column.type} {nullable} {primary_key} {foreign_key} {default}")

if __name__ == '__main__':
    check_table_structure()