#!/usr/bin/env python
"""
Test webhook path resolution.

Test different webhook URL variants to identify which ones work.
"""

import requests
import logging
import json
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Base URLs to test
BASE_URLS = [
    "https://ai-message-analytics-yaaqovb.replit.app",
    "https://sms4bizz.top"
]

# Webhook paths to test - standard patterns for SMS webhooks
WEBHOOK_PATHS = [
    "/sms",
    "/sms4free",
    "/webhook/sms",
    "/webhook/sms4free",
    "/api/sms/webhook",
    "/api/sms4free/webhook",
    "/webhooks/sms",
    "/webhooks/sms4free",
    "/webhooks/sms4free/direct"
]

# Test data - mimicking a typical SMS payload
TEST_PAYLOAD = {
    "sender": "0544995151",
    "receiver": "0532062346",
    "msg": f"בדיקת נתיב webhook - {datetime.now().isoformat()}"
}

def test_webhook_paths():
    """Test all combinations of base URLs and webhook paths"""
    results = []
    
    # Generate all URL combinations
    for base_url in BASE_URLS:
        for path in WEBHOOK_PATHS:
            url = f"{base_url}{path}"
            
            # First test with a GET request (less likely to trigger side effects)
            logger.info(f"Testing GET on {url}")
            try:
                get_response = requests.get(url, timeout=10)
                get_success = 200 <= get_response.status_code < 300
                logger.info(f"GET {url} - Status: {get_response.status_code}")
                
                # Now test with a POST request containing test data
                logger.info(f"Testing POST on {url}")
                post_response = requests.post(url, data=TEST_PAYLOAD, timeout=10)
                post_success = 200 <= post_response.status_code < 300
                logger.info(f"POST {url} - Status: {post_response.status_code}")
                
                results.append({
                    "url": url,
                    "get_status": get_response.status_code,
                    "get_success": get_success,
                    "post_status": post_response.status_code,
                    "post_success": post_success
                })
            except Exception as e:
                logger.error(f"Error testing {url}: {str(e)}")
                results.append({
                    "url": url,
                    "error": str(e)
                })
    
    return results

if __name__ == "__main__":
    logger.info("Starting webhook path tests")
    results = test_webhook_paths()
    
    # Display summary
    logger.info("\n\n=== TEST RESULTS SUMMARY ===")
    success_count = 0
    for result in results:
        if 'error' in result:
            logger.info(f"{result['url']} - ERROR: {result['error']}")
        else:
            status = "SUCCESS" if result['post_success'] else "FAILED"
            success_count += 1 if result['post_success'] else 0
            logger.info(f"{result['url']} - {status} - GET: {result['get_status']}, POST: {result['post_status']}")
    
    logger.info(f"\nTested {len(results)} webhook paths, {success_count} successful.")
    logger.info("Webhook test complete.")