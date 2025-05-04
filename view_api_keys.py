#!/usr/bin/env python
"""View API keys in the system"""

from models import APIKey
from app import app

def main():
    """Print all API keys in the system"""
    with app.app_context():
        print('API Keys:')
        for key in APIKey.query.all():
            print(f'ID: {key.id}, Key: {key.key}, Name: {key.name}, Permissions: {key.permissions}')

if __name__ == '__main__':
    main()