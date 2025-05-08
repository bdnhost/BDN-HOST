#!/usr/bin/env python3
"""
Webhook server startup script for Replit workflow.

This script starts the webhook server and ensures it stays running.
"""

import os
import sys
import time
import logging
import subprocess
import signal

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/webhook_startup.log')
    ]
)
logger = logging.getLogger('webhook_startup')

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)

def start_webhook_server():
    """Start the webhook server process"""
    try:
        logger.info("Starting webhook server...")
        # Start the webhook server
        process = subprocess.Popen(
            [sys.executable, 'webhook_api.py'],
            stdout=open('logs/webhook_server.log', 'a'),
            stderr=subprocess.STDOUT
        )
        
        # Store the PID for later
        with open('logs/webhook_server.pid', 'w') as f:
            f.write(str(process.pid))
            
        logger.info(f"Webhook server started with PID: {process.pid}")
        return process
    except Exception as e:
        logger.error(f"Error starting webhook server: {str(e)}")
        return None

def check_process(process):
    """Check if the process is still running"""
    if process is None:
        return False
    return process.poll() is None

def main():
    """Main function to start and monitor the webhook server"""
    logger.info("Webhook server startup initiated")
    
    # Start the webhook server
    process = start_webhook_server()
    
    # Check if the server started successfully
    if not process:
        logger.error("Failed to start webhook server. Exiting.")
        sys.exit(1)
    
    # Wait for the server to initialize
    time.sleep(5)
    
    # Check if the server is running
    if not check_process(process):
        logger.error("Webhook server failed to start. Exiting.")
        sys.exit(1)
    
    # Log that the server started successfully
    logger.info("Webhook server started successfully")
    
    # Monitor the server and restart if it crashes
    try:
        while True:
            # Check if the server is still running
            if not check_process(process):
                logger.warning("Webhook server stopped. Restarting...")
                process = start_webhook_server()
                
                # If restart failed, exit
                if not process:
                    logger.error("Failed to restart webhook server. Exiting.")
                    sys.exit(1)
                    
                # Wait for the server to initialize
                time.sleep(5)
                
            # Wait before checking again
            time.sleep(30)
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt. Stopping webhook server...")
        if process and check_process(process):
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
        logger.info("Webhook server stopped")
    except Exception as e:
        logger.error(f"Error in main loop: {str(e)}")
        if process and check_process(process):
            process.terminate()
        logger.info("Webhook server stopped due to error")
        sys.exit(1)

if __name__ == "__main__":
    main()