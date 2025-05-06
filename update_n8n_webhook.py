"""Update N8N webhook URL with the new ngrok address."""

import os
import logging
from datetime import datetime

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def update_n8n_webhook_url():
    """Update the N8N webhook URL in the database and environment."""
    try:
        from models import Setting
        from app import db
        
        # New webhook URL
        new_webhook_url = 'https://0001-46-210-169-240.ngrok-free.app'
        
        # Update in database
        n8n_setting = Setting.query.filter_by(key='n8n_webhook_url').first()
        if n8n_setting:
            old_url = n8n_setting.value
            n8n_setting.value = new_webhook_url
            logger.info(f"Updated N8N webhook URL in database from '{old_url}' to '{new_webhook_url}'")
        else:
            n8n_setting = Setting(key='n8n_webhook_url', value=new_webhook_url)
            db.session.add(n8n_setting)
            logger.info(f"Added new N8N webhook URL setting to database: '{new_webhook_url}'")
            
        # Also update in n8n_integration setting if it exists
        webhook_setting = Setting.query.filter_by(key='sms_webhooks').first()
        if webhook_setting and webhook_setting.value:
            import json
            try:
                webhooks = json.loads(webhook_setting.value)
                if "n8n_integration" in webhooks:
                    old_url = webhooks["n8n_integration"].get("url", "None")
                    webhooks["n8n_integration"]["url"] = new_webhook_url
                    webhook_setting.value = json.dumps(webhooks)
                    logger.info(f"Updated N8N webhook URL in webhook settings from '{old_url}' to '{new_webhook_url}'")
            except json.JSONDecodeError:
                logger.error("Invalid JSON in sms_webhooks setting value")
        
        # Commit changes to database
        db.session.commit()
        
        # Also update environment variable for current process
        os.environ['N8N_WEBHOOK_URL'] = new_webhook_url
        logger.info(f"Updated N8N_WEBHOOK_URL environment variable to '{new_webhook_url}'")
        
        return {
            "success": True,
            "webhook_url": new_webhook_url,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error updating N8N webhook URL: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    try:
        print("Updating N8N webhook URL...")
        result = update_n8n_webhook_url()
        if result["success"]:
            print(f"Successfully updated N8N webhook URL to: {result['webhook_url']}")
        else:
            print(f"Failed to update N8N webhook URL: {result['error']}")
    except Exception as e:
        print(f"Error: {str(e)}")
