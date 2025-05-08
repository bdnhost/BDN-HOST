#!/usr/bin/env python
"""
Process incoming SMS messages stored by the standalone webhook server.

This script runs periodically to check for new messages stored in the
logs/incoming_messages directory and processes them with the main application.
It can be run manually or set up as a recurring task.
"""

import os
import sys
import json
import time
import logging
from datetime import datetime, timedelta

# Configure logging
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/process_messages.log')
    ]
)
logger = logging.getLogger(__name__)

# Storage directory for incoming messages
STORAGE_DIR = 'logs/incoming_messages'
PROCESSED_DIR = os.path.join(STORAGE_DIR, 'processed')
FAILED_DIR = os.path.join(STORAGE_DIR, 'failed')

# Create directories if they don't exist
os.makedirs(STORAGE_DIR, exist_ok=True)
os.makedirs(PROCESSED_DIR, exist_ok=True)
os.makedirs(FAILED_DIR, exist_ok=True)

def process_pending_messages(max_age_minutes=60):
    """
    Process all pending messages in the storage directory.
    
    Args:
        max_age_minutes (int): Maximum age of files to process in minutes
    
    Returns:
        tuple: (processed_count, failed_count)
    """
    # Ensure we're in the correct directory context
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if os.getcwd() != script_dir:
        os.chdir(script_dir)
    
    # Get all pending message files
    message_files = [f for f in os.listdir(STORAGE_DIR) 
                    if f.endswith('.json') and os.path.isfile(os.path.join(STORAGE_DIR, f))]
    
    if not message_files:
        logger.info("No pending messages found.")
        return 0, 0
    
    logger.info(f"Found {len(message_files)} pending messages.")
    
    # Calculate cutoff time for old files
    cutoff_time = time.time() - (max_age_minutes * 60)
    
    processed_count = 0
    failed_count = 0
    
    # Load Flask app only if we have messages to process
    try:
        from app import app
        from services.integration_service import receive_external_message
        
        # Process each message
        for filename in message_files:
            file_path = os.path.join(STORAGE_DIR, filename)
            file_time = os.path.getmtime(file_path)
            
            # Skip files that are too old
            if file_time < cutoff_time:
                logger.warning(f"Skipping old file: {filename} (created {datetime.fromtimestamp(file_time)})")
                # Move to failed directory
                os.rename(file_path, os.path.join(FAILED_DIR, f"old_{filename}"))
                failed_count += 1
                continue
            
            try:
                # Load message data
                with open(file_path, 'r') as f:
                    message_data = json.load(f)
                
                # Extract message details
                sender = message_data.get('sender', '')
                message = message_data.get('message', '')
                receiver = message_data.get('receiver', '')
                timestamp = message_data.get('timestamp', datetime.now().isoformat())
                
                if not sender or not message:
                    logger.error(f"Missing required data in {filename}: sender={sender}, message={message}")
                    os.rename(file_path, os.path.join(FAILED_DIR, f"invalid_{filename}"))
                    failed_count += 1
                    continue
                
                # Process the message within the app context
                with app.app_context():
                    logger.info(f"Processing message from {sender}: {message[:50]}...")
                    
                    result = receive_external_message(
                        phone_number=sender,
                        message_content=message,
                        source="webhook_standalone",
                        metadata={
                            'webhook_timestamp': timestamp,
                            'receiver': receiver,
                            'filename': filename,
                            'processed_time': datetime.now().isoformat()
                        }
                    )
                    
                    # Check result
                    if result.get('success'):
                        logger.info(f"Successfully processed message: {filename}")
                        # Move to processed directory
                        os.rename(file_path, os.path.join(PROCESSED_DIR, filename))
                        processed_count += 1
                    else:
                        logger.error(f"Failed to process message {filename}: {result.get('error', 'Unknown error')}")
                        # Move to failed directory
                        os.rename(file_path, os.path.join(FAILED_DIR, f"failed_{filename}"))
                        failed_count += 1
                
            except Exception as e:
                logger.error(f"Error processing {filename}: {str(e)}")
                import traceback
                logger.error(traceback.format_exc())
                
                # Move to failed directory
                try:
                    os.rename(file_path, os.path.join(FAILED_DIR, f"error_{filename}"))
                except:
                    pass
                
                failed_count += 1
        
    except Exception as e:
        logger.error(f"Error initializing application context: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return 0, 0
    
    return processed_count, failed_count

def run_processor(interval=30, max_age_minutes=60):
    """
    Run the message processor continuously.
    
    Args:
        interval (int): Seconds to wait between processing cycles
        max_age_minutes (int): Maximum age of files to process in minutes
    """
    logger.info(f"Starting message processor with interval={interval}s, max_age={max_age_minutes}min")
    
    try:
        while True:
            logger.info("Checking for pending messages...")
            processed, failed = process_pending_messages(max_age_minutes=max_age_minutes)
            
            if processed or failed:
                logger.info(f"Processed {processed} messages, {failed} failed.")
            
            # Wait for next cycle
            time.sleep(interval)
    
    except KeyboardInterrupt:
        logger.info("Message processor stopped by user.")
    except Exception as e:
        logger.error(f"Message processor error: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())

if __name__ == "__main__":
    # Get options from command line
    import argparse
    
    parser = argparse.ArgumentParser(description="Process pending SMS messages.")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    parser.add_argument("--interval", type=int, default=30, help="Seconds between processing cycles")
    parser.add_argument("--max-age", type=int, default=60, help="Maximum age of files to process in minutes")
    
    args = parser.parse_args()
    
    if args.once:
        # Run once
        processed, failed = process_pending_messages(max_age_minutes=args.max_age)
        logger.info(f"Processed {processed} messages, {failed} failed.")
    else:
        # Run continuously
        run_processor(interval=args.interval, max_age_minutes=args.max_age)