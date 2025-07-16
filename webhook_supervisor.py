#!/usr/bin/env python3
"""
Webhook Server Supervisor

This script supervises the webhook server and restarts it if it crashes.
It provides:
1. Auto-restart on failure
2. Health monitoring
3. Process management
4. Status reporting
"""

import os
import sys
import time
import signal
import logging
import subprocess
import threading
import requests
from datetime import datetime, timedelta

# Configuration
CONFIG = {
    'WEBHOOK_SCRIPT': 'webhook_server_robust.py',
    'CHECK_INTERVAL': 30,  # seconds
    'RESTART_DELAY': 5,    # seconds
    'MAX_RESTARTS': 10,    # per hour
    'HEALTH_URL': 'http://localhost:5555/health',
    'LOG_FILE': 'logs/webhook_supervisor.log'
}

# Setup logging
os.makedirs('logs', exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(CONFIG['LOG_FILE'], mode='a')
    ]
)
logger = logging.getLogger(__name__)

class WebhookSupervisor:
    """Supervisor for webhook server process"""
    
    def __init__(self):
        self.process = None
        self.running = False
        self.restart_count = 0
        self.restart_times = []
        self.start_time = datetime.now()
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def start(self):
        """Start supervising the webhook server"""
        logger.info("Starting webhook supervisor...")
        self.running = True
        
        # Start monitoring thread
        monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        monitor_thread.start()
        
        # Start the webhook server
        self._start_webhook_server()
        
        # Keep main thread alive
        try:
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Supervisor stopped by user")
        finally:
            self.shutdown()
    
    def _start_webhook_server(self):
        """Start the webhook server process"""
        try:
            if self.process and self.process.poll() is None:
                logger.info("Webhook server already running")
                return
            
            logger.info("Starting webhook server...")
            
            # Kill any existing process
            self._kill_existing_processes()
            
            # Start new process
            self.process = subprocess.Popen(
                [sys.executable, CONFIG['WEBHOOK_SCRIPT']],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=os.getcwd()
            )
            
            logger.info(f"Webhook server started with PID: {self.process.pid}")
            
            # Wait a bit for startup
            time.sleep(3)
            
            # Check if process is still running
            if self.process.poll() is not None:
                stdout, stderr = self.process.communicate()
                logger.error(f"Webhook server failed to start:")
                logger.error(f"STDOUT: {stdout.decode()}")
                logger.error(f"STDERR: {stderr.decode()}")
                return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error starting webhook server: {e}")
            return False
    
    def _kill_existing_processes(self):
        """Kill any existing webhook server processes"""
        try:
            # Kill by process name
            subprocess.run(['pkill', '-f', CONFIG['WEBHOOK_SCRIPT']], 
                          capture_output=True, text=True)
            
            # Kill by port
            subprocess.run(['pkill', '-f', ':5555'], 
                          capture_output=True, text=True)
            
            time.sleep(1)
            
        except Exception as e:
            logger.warning(f"Error killing existing processes: {e}")
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while self.running:
            try:
                # Check if process is running
                if not self.process or self.process.poll() is not None:
                    logger.warning("Webhook server process not running, restarting...")
                    self._restart_server()
                    continue
                
                # Check health endpoint
                if not self._check_health():
                    logger.warning("Webhook server health check failed, restarting...")
                    self._restart_server()
                    continue
                
                # Clean up old restart times
                self._cleanup_restart_times()
                
                time.sleep(CONFIG['CHECK_INTERVAL'])
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                time.sleep(5)
    
    def _check_health(self):
        """Check if webhook server is healthy"""
        try:
            response = requests.get(CONFIG['HEALTH_URL'], timeout=5)
            if response.status_code == 200:
                data = response.json()
                return data.get('healthy', False)
            else:
                logger.warning(f"Health check returned status {response.status_code}")
                return False
                
        except Exception as e:
            logger.warning(f"Health check failed: {e}")
            return False
    
    def _restart_server(self):
        """Restart the webhook server"""
        try:
            # Check restart limits
            if not self._can_restart():
                logger.error("Too many restarts, stopping supervisor")
                self.running = False
                return
            
            # Stop current process
            if self.process:
                try:
                    self.process.terminate()
                    self.process.wait(timeout=5)
                except:
                    self.process.kill()
            
            # Wait before restart
            time.sleep(CONFIG['RESTART_DELAY'])
            
            # Start new process
            if self._start_webhook_server():
                self.restart_count += 1
                self.restart_times.append(datetime.now())
                logger.info(f"Webhook server restarted (restart #{self.restart_count})")
            else:
                logger.error("Failed to restart webhook server")
                
        except Exception as e:
            logger.error(f"Error restarting server: {e}")
    
    def _can_restart(self):
        """Check if we can restart (not too many restarts)"""
        now = datetime.now()
        recent_restarts = [t for t in self.restart_times if now - t < timedelta(hours=1)]
        return len(recent_restarts) < CONFIG['MAX_RESTARTS']
    
    def _cleanup_restart_times(self):
        """Clean up old restart times"""
        now = datetime.now()
        self.restart_times = [t for t in self.restart_times if now - t < timedelta(hours=1)]
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.shutdown()
        sys.exit(0)
    
    def shutdown(self):
        """Shutdown supervisor"""
        logger.info("Shutting down supervisor...")
        self.running = False
        
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except:
                self.process.kill()
        
        logger.info("Supervisor shutdown complete")
    
    def get_status(self):
        """Get supervisor status"""
        return {
            'running': self.running,
            'start_time': self.start_time.isoformat(),
            'restart_count': self.restart_count,
            'process_pid': self.process.pid if self.process else None,
            'process_running': self.process and self.process.poll() is None
        }

def main():
    """Main entry point"""
    try:
        supervisor = WebhookSupervisor()
        supervisor.start()
    except KeyboardInterrupt:
        logger.info("Supervisor stopped by user")
    except Exception as e:
        logger.error(f"Supervisor error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()