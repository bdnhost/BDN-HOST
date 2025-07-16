#!/usr/bin/env python3
"""
Check what is the correct domain for the app
"""

import os
import requests
from urllib.parse import urlparse

def check_domain():
    """Check current domain and test connectivity"""
    
    # Get environment variables
    replit_domains = os.environ.get('REPLIT_DOMAINS', '')
    print(f"REPLIT_DOMAINS: {replit_domains}")
    
    # Test different possible domains
    possible_domains = [
        'ai-message-analytics-yaaqovb.replit.app',
        'ai-message-analytics-yaaqovb.replit.dev',
        'ai-message-analytics-yaaqovb.replit.co',
        replit_domains if replit_domains else None
    ]
    
    print("\nTesting domains:")
    print("=" * 50)
    
    for domain in possible_domains:
        if not domain:
            continue
            
        # Test HTTPS
        test_url = f"https://{domain}"
        print(f"\nTesting: {test_url}")
        
        try:
            response = requests.get(test_url, timeout=5)
            print(f"  Status: {response.status_code}")
            if response.status_code == 200:
                print(f"  Content: {response.text[:100]}...")
                print(f"  ✓ WORKING DOMAIN: {domain}")
            else:
                print(f"  Response: {response.text[:100]}...")
        except Exception as e:
            print(f"  Error: {e}")
            
        # Test HTTP
        test_url = f"http://{domain}"
        print(f"  Testing HTTP: {test_url}")
        
        try:
            response = requests.get(test_url, timeout=5)
            print(f"  HTTP Status: {response.status_code}")
            if response.status_code == 200:
                print(f"  ✓ HTTP WORKING: {domain}")
        except Exception as e:
            print(f"  HTTP Error: {e}")

if __name__ == "__main__":
    check_domain()