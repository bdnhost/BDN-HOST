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
    app_host = os.environ.get("APP_HOST", "localhost")
    app_port = os.environ.get("APP_PORT", "5000")

    print(f"APP_HOST: {app_host}")
    print(f"APP_PORT: {app_port}")

    # Test different possible domains for local development
    possible_domains = [
        f"http://{app_host}:{app_port}",
        f"http://localhost:{app_port}",
        f"http://127.0.0.1:{app_port}",
        f"http://localhost:5000",  # Default fallback
        f"http://localhost:6000",  # Alternative port
        f"http://localhost:8000",  # Alternative port
    ]

    print("\nTesting local development domains:")
    print("=" * 50)

    working_domains = []

    for domain in possible_domains:
        if not domain:
            continue

        print(f"\nTesting: {domain}")

        try:
            response = requests.get(domain, timeout=3)
            print(f"  Status: {response.status_code}")
            if response.status_code == 200:
                print(f"  ✓ WORKING DOMAIN: {domain}")
                working_domains.append(domain)
            else:
                print(f"  Response: {response.text[:100]}...")
        except Exception as e:
            print(f"  Error: {e}")

    print(f"\n✓ Working domains found: {len(working_domains)}")
    for domain in working_domains:
        print(f"  - {domain}")

    if not working_domains:
        print("\n⚠ No working domains found. Make sure the Flask app is running!")
        print("  Try: python app.py or python main.py")


if __name__ == "__main__":
    check_domain()
