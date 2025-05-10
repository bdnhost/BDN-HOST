#!/usr/bin/env python
"""
SMS4FREE to Google Sheets Importer

Script to fetch SMS messages from SMS4FREE API and save them to a Google Sheets document.
This script can be run manually or scheduled to run periodically.

Requirements:
- SMS4FREE API credentials (API key, username, password)
- Google Sheets API credentials and access to a spreadsheet
"""

import os
import json
import time
import logging
import requests
from datetime import datetime, timedelta
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pytz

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
    SMS4FREE_GET_MESSAGES_ENDPOINT = "/Api/SMS/v2/GetMessages"
    
    # Google Sheets configuration
    # Path to the credentials file for Google Sheets API
    GOOGLE_CREDENTIALS_PATH = "google_credentials.json"
    # ID of the Google Sheets document to write to
    SPREADSHEET_ID = "1_IQbVZIvvoYxy2HRHQIuSoKzg8FdlNopzQXwDEbLfv4"
    # Name of the sheet in the spreadsheet
    SHEET_NAME = "גיליון1"
    
    # Timezone configuration
    TIMEZONE = pytz.timezone("Asia/Jerusalem")
    
    # How far back to look for messages (in hours)
    HOURS_LOOKBACK = 24
    
    # Delay between API calls (in seconds) to avoid rate limiting
    API_CALL_DELAY = 1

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
        
        payload = {
            "ApiKey": self.api_key,
            "Username": self.username,
            "Password": self.password,
            "FromDate": from_date_str,
            "ToDate": to_date_str
        }
        
        logger.info(f"Fetching messages from SMS4FREE API from {from_date_str} to {to_date_str}")
        
        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Received {len(data)} messages from SMS4FREE API")
            
            return data
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching messages from SMS4FREE: {str(e)}")
            if response:
                logger.error(f"Response: {response.text}")
            return []

class GoogleSheetsClient:
    """Client for interacting with Google Sheets"""
    
    def __init__(self, credentials_path, spreadsheet_id, sheet_name):
        """
        Initialize the Google Sheets client.
        
        Args:
            credentials_path (str): Path to the Google credentials JSON file
            spreadsheet_id (str): ID of the spreadsheet to interact with
            sheet_name (str): Name of the sheet to work with
        """
        self.credentials_path = credentials_path
        self.spreadsheet_id = spreadsheet_id
        self.sheet_name = sheet_name
        self.client = None
        self.sheet = None
        
        # Initialize connection
        self._initialize_connection()
    
    def _initialize_connection(self):
        """Initialize connection to Google Sheets."""
        try:
            # Scope for Google Sheets API
            scope = [
                'https://spreadsheets.google.com/feeds',
                'https://www.googleapis.com/auth/drive'
            ]
            
            # Check if credentials file exists
            if not os.path.exists(self.credentials_path):
                logger.error(f"Credentials file not found at {self.credentials_path}")
                return False
                
            # Authenticate
            credentials = ServiceAccountCredentials.from_json_keyfile_name(
                self.credentials_path, scope
            )
            
            # Create client
            self.client = gspread.authorize(credentials)
            
            # Open spreadsheet and select sheet
            self.spreadsheet = self.client.open_by_key(self.spreadsheet_id)
            
            # Try to get the sheet by name
            try:
                self.sheet = self.spreadsheet.worksheet(self.sheet_name)
            except gspread.exceptions.WorksheetNotFound:
                # If sheet doesn't exist, create it
                logger.info(f"Sheet '{self.sheet_name}' not found, creating it")
                self.sheet = self.spreadsheet.add_worksheet(
                    title=self.sheet_name, rows=100, cols=10
                )
                
                # Initialize headers
                self.sheet.append_row([
                    "sender", "message", "status", "message_id", 
                    "received_at", "ticket_id", "imported_at"
                ])
            
            logger.info(f"Successfully connected to Google Sheets: {self.spreadsheet_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Google Sheets connection: {str(e)}")
            return False
    
    def _refresh_connection(self):
        """Refresh the connection if needed."""
        if not self.client:
            return self._initialize_connection()
        return True
    
    def find_message_by_content_and_sender(self, sender, message):
        """
        Check if a message with the same content and sender already exists.
        
        Args:
            sender (str): The phone number of the sender
            message (str): The content of the message
            
        Returns:
            bool: True if the message exists, False otherwise
        """
        try:
            if not self._refresh_connection():
                return False
                
            # Get all rows
            rows = self.sheet.get_all_records()
            
            # Check if message exists
            for row in rows:
                if row.get('sender') == sender and row.get('message') == message:
                    return True
                    
            return False
            
        except Exception as e:
            logger.error(f"Error checking for existing message: {str(e)}")
            return False
    
    def add_message(self, sender, message, received_at):
        """
        Add a new message to the sheet.
        
        Args:
            sender (str): The phone number of the sender
            message (str): The content of the message
            received_at (str): When the message was received
            
        Returns:
            int: The row number where the message was added, or -1 if failed
        """
        try:
            if not self._refresh_connection():
                return -1
                
            # Check if message already exists
            if self.find_message_by_content_and_sender(sender, message):
                logger.info(f"Message already exists: {sender} - {message[:30]}...")
                return -1
                
            # Add the new row
            row = [
                sender,          # sender
                message,         # message
                "new",           # status
                "",              # message_id (will be filled by the webhook)
                received_at,     # received_at
                "",              # ticket_id (will be filled by the webhook)
                ""               # imported_at (will be filled by the webhook)
            ]
            
            self.sheet.append_row(row)
            
            # Get the row number (to return)
            rows = self.sheet.get_all_records()
            row_num = len(rows) + 1  # +1 for header row
            
            logger.info(f"Added new message to row {row_num}: {sender} - {message[:30]}...")
            
            return row_num
            
        except Exception as e:
            logger.error(f"Error adding message: {str(e)}")
            return -1

def format_message(message_data):
    """
    Format message data from SMS4FREE API.
    
    Args:
        message_data (dict): Message data from SMS4FREE API
        
    Returns:
        tuple: (sender, message, received_at)
    """
    try:
        # Extract message parts based on SMS4FREE format
        sender = message_data.get('From', '')
        message_content = message_data.get('Msg', '')
        
        # Parse date
        received_date = message_data.get('ReceivedDate', '')
        
        # Clean up phone number (remove country code if present)
        if sender.startswith('+'):
            sender = sender[1:]  # Remove the +
        if sender.startswith('972'):
            sender = '0' + sender[3:]  # Convert 972xxx to 0xxx
            
        return sender, message_content, received_date
        
    except Exception as e:
        logger.error(f"Error formatting message: {str(e)}")
        return '', '', ''

def main():
    """Main function to run the SMS4FREE to Google Sheets import process."""
    logger.info("Starting SMS4FREE to Google Sheets import process")
    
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
    
    # Initialize Google Sheets client
    sheets_client = GoogleSheetsClient(
        credentials_path=Config.GOOGLE_CREDENTIALS_PATH,
        spreadsheet_id=Config.SPREADSHEET_ID,
        sheet_name=Config.SHEET_NAME
    )
    
    # Fetch recent messages
    messages = sms_client.get_recent_messages(hours=Config.HOURS_LOOKBACK)
    
    # Import messages to Google Sheets
    imported_count = 0
    for message_data in messages:
        # Format message data
        sender, message_content, received_at = format_message(message_data)
        
        if not sender or not message_content:
            logger.warning(f"Skipping message with invalid data: {json.dumps(message_data)}")
            continue
        
        # Add to Google Sheets
        row_num = sheets_client.add_message(
            sender=sender,
            message=message_content,
            received_at=received_at
        )
        
        if row_num > 0:
            imported_count += 1
        
        # Delay to avoid API rate limits
        time.sleep(Config.API_CALL_DELAY)
    
    logger.info(f"Import completed. Added {imported_count} new messages.")

if __name__ == "__main__":
    main()