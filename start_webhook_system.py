#!/usr/bin/env python3
"""
Webhook System Starter

This script starts the complete webhook system with:
1. Robust webhook server
2. Supervisor for auto-restart
3. Health monitoring
4. Status reporting
"""

import os
import sys
import time
import signal
import logging
import subprocess
import argparse
from datetime import datetime

# Setup logging
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('logs/webhook_system.log', mode='a')
    ]
)
logger = logging.getLogger(__name__)

class WebhookSystemManager:
    """Manages the complete webhook system"""
    
    def __init__(self):
        self.supervisor_process = None
        self.running = False
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def start_system(self, use_supervisor=True):
        """Start the webhook system"""
        logger.info("Starting webhook system...")
        
        # Kill any existing processes
        self._cleanup_existing_processes()
        
        if use_supervisor:
            return self._start_with_supervisor()
        else:
            return self._start_direct()
    
    def _start_with_supervisor(self):
        """Start webhook system with supervisor"""
        try:
            logger.info("Starting webhook system with supervisor...")
            
            self.supervisor_process = subprocess.Popen(
                [sys.executable, 'webhook_supervisor.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=os.getcwd()
            )
            
            logger.info(f"Supervisor started with PID: {self.supervisor_process.pid}")
            
            # Wait for startup
            time.sleep(5)
            
            # Check if supervisor is running
            if self.supervisor_process.poll() is not None:
                stdout, stderr = self.supervisor_process.communicate()
                logger.error("Supervisor failed to start:")
                logger.error(f"STDOUT: {stdout.decode()}")
                logger.error(f"STDERR: {stderr.decode()}")
                return False
            
            # Test webhook server
            if self._test_webhook_server():
                logger.info("Webhook system started successfully!")
                return True
            else:
                logger.error("Webhook server not responding")
                return False
                
        except Exception as e:
            logger.error(f"Error starting webhook system: {e}")
            return False
    
    def _start_direct(self):
        """Start webhook server directly"""
        try:
            logger.info("Starting webhook server directly...")
            
            process = subprocess.Popen(
                [sys.executable, 'webhook_server_robust.py'],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=os.getcwd()
            )
            
            logger.info(f"Webhook server started with PID: {process.pid}")
            
            # Wait for startup
            time.sleep(3)
            
            # Check if process is running
            if process.poll() is not None:
                stdout, stderr = process.communicate()
                logger.error("Webhook server failed to start:")
                logger.error(f"STDOUT: {stdout.decode()}")
                logger.error(f"STDERR: {stderr.decode()}")
                return False
            
            # Test webhook server
            if self._test_webhook_server():
                logger.info("Webhook server started successfully!")
                return True
            else:
                logger.error("Webhook server not responding")
                return False
                
        except Exception as e:
            logger.error(f"Error starting webhook server: {e}")
            return False
    
    def _test_webhook_server(self):
        """Test if webhook server is responding"""
        try:
            import requests
            response = requests.get('http://localhost:5555/status', timeout=5)
            if response.status_code == 200:
                data = response.json()
                logger.info(f"Webhook server status: {data}")
                return True
            else:
                logger.error(f"Webhook server returned status {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error testing webhook server: {e}")
            return False
    
    def _cleanup_existing_processes(self):
        """Clean up any existing webhook processes"""
        try:
            logger.info("Cleaning up existing processes...")
            
            # Kill webhook server processes
            subprocess.run(['pkill', '-f', 'webhook_server_robust.py'], 
                          capture_output=True, text=True)
            
            # Kill supervisor processes
            subprocess.run(['pkill', '-f', 'webhook_supervisor.py'], 
                          capture_output=True, text=True)
            
            # Kill by port
            subprocess.run(['pkill', '-f', ':5555'], 
                          capture_output=True, text=True)
            
            time.sleep(2)
            
        except Exception as e:
            logger.warning(f"Error cleaning up processes: {e}")
    
    def stop_system(self):
        """Stop the webhook system"""
        logger.info("Stopping webhook system...")
        
        if self.supervisor_process:
            try:
                self.supervisor_process.terminate()
                self.supervisor_process.wait(timeout=5)
            except:
                self.supervisor_process.kill()
        
        self._cleanup_existing_processes()
        logger.info("Webhook system stopped")
    
    def get_status(self):
        """Get system status"""
        try:
            import requests
            response = requests.get('http://localhost:5555/status', timeout=5)
            if response.status_code == 200:
                return response.json()
            else:
                return {'status': 'error', 'message': f'HTTP {response.status_code}'}
                
        except Exception as e:
            return {'status': 'error', 'message': str(e)}
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.stop_system()
        sys.exit(0)

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='Webhook System Manager')
    parser.add_argument('action', choices=['start', 'stop', 'restart', 'status'], 
                       help='Action to perform')
    parser.add_argument('--no-supervisor', action='store_true', 
                       help='Start without supervisor')
    
    args = parser.parse_args()
    
    manager = WebhookSystemManager()
    
    if args.action == 'start':
        if manager.start_system(use_supervisor=not args.no_supervisor):
            logger.info("Webhook system is running")
            
            # Keep running if started with supervisor
            if not args.no_supervisor:
                try:
                    while True:
                        time.sleep(1)
                except KeyboardInterrupt:
                    logger.info("Stopping webhook system...")
                    manager.stop_system()
        else:
            logger.error("Failed to start webhook system")
            sys.exit(1)
    
    elif args.action == 'stop':
        manager.stop_system()
    
    elif args.action == 'restart':
        manager.stop_system()
        time.sleep(2)
        if manager.start_system(use_supervisor=not args.no_supervisor):
            logger.info("Webhook system restarted successfully")
        else:
            logger.error("Failed to restart webhook system")
            sys.exit(1)
    
    elif args.action == 'status':
        status = manager.get_status()
        print(f"Webhook System Status: {status}")

if __name__ == '__main__':
    main()