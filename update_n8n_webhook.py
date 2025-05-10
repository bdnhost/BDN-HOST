import logging
import os
from app import app, db
from sqlalchemy import text

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def update_n8n_webhook_url():
    """Update N8N webhook URL in the database"""
    
    webhook_url = "https://c95a-2a02-14f-171-d418-c976-1390-2b35-2659.ngrok-free.app/webhook/sms-test"
    
    with app.app_context():
        try:
            # Update the single URL setting
            db.session.execute(
                text("UPDATE setting SET value = :url WHERE key = 'n8n_webhook_url'"),
                {"url": webhook_url}
            )
            
            # Get current webhooks config
            result = db.session.execute(text("SELECT value FROM setting WHERE key = 'sms_webhooks'"))
            row = result.fetchone()
            
            if row:
                import json
                try:
                    webhooks_config = json.loads(row[0])
                except:
                    webhooks_config = {}
            else:
                webhooks_config = {}
            
            # Update the webhook config
            webhooks_config['n8n_integration'] = {
                "name": "N8N Integration", 
                "url": webhook_url, 
                "enabled": True,
                "events": ["message_received", "message_sent", "message_analyzed"],
                "auth_type": None
            }
            
            # Save back to database
            db.session.execute(
                text("UPDATE setting SET value = :config WHERE key = 'sms_webhooks'"),
                {"config": json.dumps(webhooks_config)}
            )
            
            # Commit the changes
            db.session.commit()
            
            logger.info(f"N8N webhook URL updated to: {webhook_url}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating N8N webhook URL: {str(e)}")
            return False

if __name__ == "__main__":
    result = update_n8n_webhook_url()
    print(f"Update webhook result: {result}")