#!/usr/bin/env python3
"""
Run the application with custom Gunicorn settings optimized for SSE
"""

import os
import sys
import subprocess

# Directory where this script is located
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))

def main():
    # Build command
    cmd = [
        'gunicorn',
        '--config=gunicorn_config.py',  # Use our custom config
        'main:app'
    ]
    
    print(f"Starting server with command: {' '.join(cmd)}")
    
    # Execute gunicorn with our settings
    process = subprocess.Popen(
        cmd,
        cwd=CURRENT_DIR,
        stdout=sys.stdout,
        stderr=sys.stderr
    )
    
    # Wait for the process to complete
    return process.wait()

if __name__ == "__main__":
    sys.exit(main())
