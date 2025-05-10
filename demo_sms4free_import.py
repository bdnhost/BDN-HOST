#!/usr/bin/env python
"""
Demo version of SMS4FREE to Google Sheets importer that simulates the real process
without requiring actual Google credentials for testing.
"""

import os
import json
import logging
import requests
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("logs/sms4free_to_sheets.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Configuration
class Config:
    # SMS4FREE credentials
    SMS4FREE_API_KEY = os.environ.get("SMS4FREE_API_KEY")
    SMS4FREE_USERNAME = os.environ.get("SMS4FREE_USERNAME")
    SMS4FREE_PASSWORD = os.environ.get("SMS4FREE_PASSWORD")
    
    # SMS4FREE API endpoints
    SMS4FREE_API_BASE_URL = "https://api.sms4free.co.il"
    SMS4FREE_GET_MESSAGES_ENDPOINT = "/ApiSMS/v2/GetMessages"
    
    # How far back to look for messages (in hours)
    HOURS_LOOKBACK = 24

class SMS4FreeClient:
    """Client for interacting with the SMS4FREE API"""
    
    def __init__(self, api_key, username, password, base_url):
        """
        Initialize the SMS4FREE client.
        
        Args:
            api_key (str): SMS4FREE API key
            username (str): SMS4FREE username
            password (str): SMS4FREE password
            base_url (str): Base URL for the SMS4FREE API
        """
        self.api_key = api_key
        self.username = username
        self.password = password
        self.base_url = base_url.rstrip('/')
        
    def get_recent_messages(self, hours=24):
        """
        Get messages received in the last specified hours.
        
        Args:
            hours (int): Number of hours to look back
            
        Returns:
            list: List of message objects
        """
        from_date = datetime.now() - timedelta(hours=hours)
        from_date_str = from_date.strftime("%Y-%m-%dT%H:%M:%S")
        to_date_str = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        
        url = f"{self.base_url}{Config.SMS4FREE_GET_MESSAGES_ENDPOINT}"
        
        logger.info(f"Fetching messages from SMS4FREE API from {from_date_str} to {to_date_str}")
        
        try:
            payload = {
                "key": self.api_key,
                "user": self.username,
                "pass": self.password,
                "from_date": from_date_str,
                "to_date": to_date_str
            }
            
            logger.info(f"API Payload: {payload}")
            
            # Try with different payload formats
            response = requests.post(url, json=payload)
            
            if response.status_code == 200:
                logger.info("Connection to SMS4FREE API successful!")
                try:
                    data = response.json()
                    logger.info(f"Received {len(data)} messages from SMS4FREE API")
                    return data
                except:
                    logger.error(f"Error parsing response as JSON. Response: {response.text[:500]}")
            else:
                logger.error(f"API request failed with status code {response.status_code}.")
                logger.error(f"Response: {response.text[:500]}")
                
                # Trying alternative format (form data)
                logger.info("Retrying with form-encoded data...")
                response = requests.post(url, data=payload)
                
                if response.status_code == 200:
                    logger.info("Connection to SMS4FREE API successful with form data!")
                    try:
                        data = response.json()
                        logger.info(f"Received {len(data)} messages from SMS4FREE API")
                        return data
                    except:
                        logger.error(f"Error parsing response as JSON. Response: {response.text[:500]}")
                else:
                    logger.error(f"Form data API request also failed with status code {response.status_code}.")
                    logger.error(f"Response: {response.text[:500]}")
            
            return []
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Error connecting to SMS4FREE API: {str(e)}")
            return []

def main():
    """Main function to run the demo SMS4FREE importer."""
    logger.info("Starting SMS4FREE importer demo...")
    
    # Check for required environment variables
    if not all([Config.SMS4FREE_API_KEY, Config.SMS4FREE_USERNAME, Config.SMS4FREE_PASSWORD]):
        logger.error("Missing SMS4FREE credentials. Please set SMS4FREE_API_KEY, SMS4FREE_USERNAME, and SMS4FREE_PASSWORD environment variables.")
        return
    
    # Initialize SMS4FREE client
    sms_client = SMS4FreeClient(
        api_key=Config.SMS4FREE_API_KEY,
        username=Config.SMS4FREE_USERNAME,
        password=Config.SMS4FREE_PASSWORD,
        base_url=Config.SMS4FREE_API_BASE_URL
    )
    
    # Fetch recent messages
    logger.info(f"Fetching messages from the last {Config.HOURS_LOOKBACK} hours...")
    messages = sms_client.get_recent_messages(hours=Config.HOURS_LOOKBACK)
    
    # Print results
    if messages:
        logger.info(f"Successfully retrieved {len(messages)} messages.")
        # Print first message as example
        if len(messages) > 0:
            first_msg = messages[0]
            logger.info(f"Example message: {json.dumps(first_msg, indent=2, ensure_ascii=False)}")
    else:
        logger.info("No messages found or API request failed.")
    
    # Simulate writing to Google Sheets
    logger.info("In production mode, these messages would be written to Google Sheets.")
    logger.info("Demo completed successfully.")

if __name__ == "__main__":
    main()