"""
Google Drive SMS Receiver Service

This service connects to a Google Sheets document that contains SMS messages
and imports them into the system as if they were received via webhook.
This provides an alternative method for receiving messages when webhooks are problematic.
"""

import json
import logging
import os
import time
from datetime import datetime
import threading
import gspread
from oauth2client.service_account import ServiceAccountCredentials
import pytz

from services.integration_service import receive_external_message
from config import Config

# Configure logging
logger = logging.getLogger(__name__)

# Set up Google Sheets credentials and scope
SCOPES = [
    'https://spreadsheets.google.com/feeds',
    'https://www.googleapis.com/auth/drive'
]

# Configure timezone
TIMEZONE = pytz.timezone(Config.TIMEZONE)

class GoogleDriveSMSReceiver:
    """
    Service to receive SMS messages from a Google Sheets document.
    """
    def __init__(self, credentials_path, spreadsheet_name, check_interval=60):
        """
        Initialize the Google Drive SMS receiver service.
        
        Args:
            credentials_path (str): Path to the Google service account credentials JSON file
            spreadsheet_name (str): Name of the spreadsheet containing SMS messages
            check_interval (int): Time in seconds between checks for new messages (default: 60)
        """
        self.credentials_path = credentials_path
        self.spreadsheet_name = spreadsheet_name
        self.check_interval = check_interval
        self.last_processed_row = 0
        self.is_running = False
        self.thread = None
        self.credentials = None
        self.client = None
        self.worksheet = None
        self.spreadsheet = None
        
        # Attempt to initialize connection
        self._initialize_connection()

    def _initialize_connection(self):
        """Initialize connection to Google Sheets."""
        try:
            # Check if credentials file exists
            if not os.path.exists(self.credentials_path):
                logger.error(f"Credentials file not found at {self.credentials_path}")
                return False
                
            # Load credentials
            self.credentials = ServiceAccountCredentials.from_json_keyfile_name(
                self.credentials_path, SCOPES
            )
            
            # Create client
            self.client = gspread.authorize(self.credentials)
            
            # Open spreadsheet
            self.spreadsheet = self.client.open(self.spreadsheet_name)
            
            # Get first worksheet
            self.worksheet = self.spreadsheet.sheet1
            
            logger.info(f"Successfully connected to Google Sheets: {self.spreadsheet_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize Google Sheets connection: {str(e)}")
            return False
            
    def _refresh_connection(self):
        """Refresh the connection if token expired."""
        try:
            if self.client is None or self.credentials.access_token_expired:
                logger.info("Refreshing Google Sheets connection")
                return self._initialize_connection()
            return True
        except Exception as e:
            logger.error(f"Failed to refresh connection: {str(e)}")
            return False

    def process_new_messages(self):
        """Process new messages from the spreadsheet."""
        if not self._refresh_connection():
            logger.error("Failed to establish connection to Google Sheets")
            return 0
        
        try:
            # Get all rows
            rows = self.worksheet.get_all_records()
            
            # Keep track of how many messages we process
            processed_count = 0
            
            # Process only rows we haven't seen before
            for i, row in enumerate(rows[self.last_processed_row:], start=self.last_processed_row):
                # Check if this row has required fields and is not already processed
                if ('sender' in row and 'message' in row and 
                    row.get('status', '').lower() != 'processed'):
                    
                    sender = row['sender']
                    message = row['message']
                    
                    # Skip empty messages
                    if not sender or not message:
                        continue
                    
                    # Process the message
                    logger.info(f"Processing message from Google Sheets: {sender} - {message[:30]}...")
                    
                    # Get the current time in the correct timezone
                    local_now = datetime.now(TIMEZONE)
                    local_timestamp = local_now.isoformat()
                    
                    # Call the service to handle this message
                    result = receive_external_message(
                        phone_number=sender,
                        message_content=message,
                        source="google_sheets",
                        metadata={
                            'sheet_row': i + 2,  # +2 because of header row and 0-indexing
                            'timestamp': local_timestamp,
                            'timezone': str(TIMEZONE),
                            'receiver': Config.DEFAULT_SENDER_NUMBER
                        }
                    )
                    
                    # Check if processing was successful
                    if result.get('success'):
                        # Mark as processed in the sheet
                        self.worksheet.update_cell(i + 2, self.worksheet.find('status').col, 'processed')
                        message_id = result.get('message_id')
                        self.worksheet.update_cell(i + 2, self.worksheet.find('message_id').col, message_id)
                        processed_count += 1
                    else:
                        # Mark as failed
                        self.worksheet.update_cell(i + 2, self.worksheet.find('status').col, 'failed')
                
                # Update the last processed row
                self.last_processed_row = i + 1
            
            logger.info(f"Processed {processed_count} new messages from Google Sheets")
            return processed_count
            
        except Exception as e:
            logger.error(f"Error processing messages from Google Sheets: {str(e)}")
            return 0

    def _worker(self):
        """Worker thread to continuously check for new messages."""
        logger.info("Starting Google Drive SMS Receiver service")
        
        while self.is_running:
            try:
                self.process_new_messages()
            except Exception as e:
                logger.error(f"Error in Google Drive SMS Receiver worker: {str(e)}")
                
            # Sleep before checking again
            time.sleep(self.check_interval)
            
        logger.info("Google Drive SMS Receiver service stopped")

    def start(self):
        """Start the service in a background thread."""
        if self.is_running:
            logger.warning("Google Drive SMS Receiver is already running")
            return False
            
        self.is_running = True
        self.thread = threading.Thread(target=self._worker, daemon=True)
        self.thread.start()
        logger.info("Google Drive SMS Receiver service started")
        return True

    def stop(self):
        """Stop the service."""
        if not self.is_running:
            logger.warning("Google Drive SMS Receiver is not running")
            return False
            
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=10)
        logger.info("Google Drive SMS Receiver service stopped")
        return True

# Global instance
sms_receiver = None

def initialize_drive_sms_receiver(credentials_path, spreadsheet_name, check_interval=60):
    """
    Initialize the Google Drive SMS receiver service.
    
    Args:
        credentials_path (str): Path to the Google service account credentials JSON file
        spreadsheet_name (str): Name of the spreadsheet containing SMS messages
        check_interval (int): Time in seconds between checks for new messages (default: 60)
        
    Returns:
        GoogleDriveSMSReceiver: The initialized service
    """
    global sms_receiver
    
    if sms_receiver is not None:
        logger.warning("Google Drive SMS Receiver is already initialized")
        return sms_receiver
        
    sms_receiver = GoogleDriveSMSReceiver(
        credentials_path=credentials_path,
        spreadsheet_name=spreadsheet_name,
        check_interval=check_interval
    )
    
    return sms_receiver

def get_drive_sms_receiver():
    """
    Get the current Google Drive SMS receiver instance.
    
    Returns:
        GoogleDriveSMSReceiver: The current service instance, or None if not initialized
    """
    global sms_receiver
    return sms_receiver