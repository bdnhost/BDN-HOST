#!/usr/bin/env python3
"""
סקריפט התחלה למערכת טיפול עצמאי בהודעות ברקע
Background Message Handler Startup Script

סקריפט זה מתחיל את מערכת הטיפול העצמאי בהודעות SMS ברקע
ודואג שהיא תפעל כ-daemon עצמאי.
"""

import os
import sys
import subprocess
import signal
import time
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger('background_starter')

class BackgroundHandlerManager:
    def __init__(self):
        self.pid_file = "logs/background_handler.pid"
        self.log_file = "logs/background_handler.log"
        self.process = None
        
        # Create logs directory
        Path("logs").mkdir(exist_ok=True)
    
    def is_running(self) -> bool:
        """בדוק אם המערכת כבר פועלת"""
        if not os.path.exists(self.pid_file):
            return False
        
        try:
            with open(self.pid_file, 'r') as f:
                pid = int(f.read().strip())
            
            # Check if process is still running
            os.kill(pid, 0)
            return True
        except (OSError, ValueError, ProcessLookupError):
            # Process is not running or PID file is corrupted
            self.cleanup_pid_file()
            return False
    
    def cleanup_pid_file(self):
        """נקה קובץ PID אם הוא קיים"""
        if os.path.exists(self.pid_file):
            os.remove(self.pid_file)
    
    def start_handler(self):
        """התחל את מטפל הרקע"""
        if self.is_running():
            logger.info("✅ Background handler is already running")
            return True
        
        try:
            logger.info("🚀 Starting background message handler...")
            
            # Start the background handler as a subprocess
            cmd = [sys.executable, "background_message_handler.py"]
            
            with open(self.log_file, 'w') as log:
                self.process = subprocess.Popen(
                    cmd,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    preexec_fn=os.setsid  # Create new process group
                )
            
            # Save PID to file
            with open(self.pid_file, 'w') as f:
                f.write(str(self.process.pid))
            
            logger.info(f"✅ Background handler started with PID {self.process.pid}")
            logger.info(f"📋 Logs are being written to {self.log_file}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Failed to start background handler: {e}")
            return False
    
    def stop_handler(self):
        """עצור את מטפל הרקע"""
        if not self.is_running():
            logger.info("ℹ️ Background handler is not running")
            return True
        
        try:
            with open(self.pid_file, 'r') as f:
                pid = int(f.read().strip())
            
            logger.info(f"🛑 Stopping background handler (PID: {pid})...")
            
            # Send SIGTERM first
            os.kill(pid, signal.SIGTERM)
            
            # Wait for graceful shutdown
            for i in range(10):
                try:
                    os.kill(pid, 0)
                    time.sleep(1)
                except ProcessLookupError:
                    # Process has stopped
                    break
            else:
                # Force kill if still running
                logger.warning("⚠️ Forcing shutdown with SIGKILL")
                os.kill(pid, signal.SIGKILL)
            
            self.cleanup_pid_file()
            logger.info("✅ Background handler stopped successfully")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error stopping background handler: {e}")
            return False
    
    def restart_handler(self):
        """הפעל מחדש את מטפל הרקע"""
        logger.info("🔄 Restarting background handler...")
        self.stop_handler()
        time.sleep(2)
        return self.start_handler()
    
    def status(self):
        """הצג מצב המטפל"""
        if self.is_running():
            with open(self.pid_file, 'r') as f:
                pid = f.read().strip()
            logger.info(f"✅ Background handler is running (PID: {pid})")
            logger.info(f"📋 Log file: {self.log_file}")
        else:
            logger.info("❌ Background handler is not running")

def main():
    if len(sys.argv) < 2:
        print("Usage: python start_background_handler.py [start|stop|restart|status]")
        sys.exit(1)
    
    manager = BackgroundHandlerManager()
    command = sys.argv[1].lower()
    
    if command == "start":
        if manager.start_handler():
            print("✅ Background handler started successfully")
        else:
            print("❌ Failed to start background handler")
            sys.exit(1)
    
    elif command == "stop":
        if manager.stop_handler():
            print("✅ Background handler stopped successfully")
        else:
            print("❌ Failed to stop background handler")
            sys.exit(1)
    
    elif command == "restart":
        if manager.restart_handler():
            print("✅ Background handler restarted successfully")
        else:
            print("❌ Failed to restart background handler")
            sys.exit(1)
    
    elif command == "status":
        manager.status()
    
    else:
        print("Invalid command. Use: start|stop|restart|status")
        sys.exit(1)

if __name__ == "__main__":
    main()