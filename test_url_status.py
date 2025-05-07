#!/usr/bin/env python
"""Test URL status and accessibility."""

import requests
import logging
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# List of URLs to test
URLS = [
    "https://ai-message-analytics-yaaqovb.replit.app/",
    "https://ai-message-analytics-yaaqovb.replit.app/sms",
    "https://ai-message-analytics-yaaqovb.replit.app/sms4free",
    "https://ai-message-analytics-yaaqovb.replit.app/webhook/sms",
    "https://ai-message-analytics-yaaqovb.replit.app/webhook/sms4free",
    "https://ai-message-analytics-yaaqovb.replit.app/webhooks/sms4free/direct",
]

def test_urls():
    """Test each URL and report on its status."""
    results = []
    
    for url in URLS:
        try:
            logger.info(f"Testing GET on {url}")
            response = requests.get(url, timeout=10)
            status = response.status_code
            logger.info(f"URL: {url} - Status: {status}")
            
            results.append({
                "url": url,
                "status": status,
                "success": 200 <= status < 300,
                "response_size": len(response.content),
                "content_type": response.headers.get('Content-Type')
            })
        except Exception as e:
            logger.error(f"Error testing {url}: {str(e)}")
            results.append({
                "url": url,
                "error": str(e)
            })
    
    return results

if __name__ == "__main__":
    logger.info("Starting URL status tests")
    results = test_urls()
    
    # Display summary
    logger.info("\n\n=== TEST RESULTS SUMMARY ===")
    success_count = 0
    error_count = 0
    
    for result in results:
        if 'error' in result:
            logger.info(f"{result['url']} - ERROR: {result['error']}")
            error_count += 1
        else:
            status = "SUCCESS" if result['success'] else "FAILED"
            content_type = result.get('content_type', 'Unknown')
            success_count += 1 if result['success'] else 0
            logger.info(f"{result['url']} - {status} - Status: {result['status']} - Content-Type: {content_type}")
    
    logger.info(f"\nTested {len(results)} URLs: {success_count} successful, {error_count} errors.")