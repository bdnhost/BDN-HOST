import logging
import json
import os
import time
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO,
                   format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Create a log file specifically for this debug
log_file = os.path.join('logs', 'webhook_debug.log')
file_handler = logging.FileHandler(log_file)
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
logger.addHandler(file_handler)

# Log startup details
logger.info("=" * 50)
logger.info("WEBHOOK DEBUG TEST")
logger.info(f"Started at: {datetime.now().isoformat()}")
logger.info(f"Testing incoming webhook with new domain")
logger.info("=" * 50)

# Create test message
test_data = {
    'sender': '0544995151',
    'receiver': '0532062346',
    'msg': 'הודעת בדיקה לוג -קוד 9999999',
    'test_id': int(time.time()),
    'timestamp': datetime.now().isoformat()
}

# Log the test data
logger.info(f"Test webhook data: {json.dumps(test_data)}")

# Keep the log file open to make sure it saves
print(f"Debug log created at: {log_file}")
print(f"Test data written: {test_data['msg']}")
print(f"Check if a webhook message comes in soon...")
print(f"Run 'tail -f {log_file}' to watch for incoming webhooks")