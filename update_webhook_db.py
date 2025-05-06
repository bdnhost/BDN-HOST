"""Update the N8N webhook URL directly in the database."""

import os
import json
import subprocess

# New webhook URL
NEW_WEBHOOK_URL = 'https://0001-46-210-169-240.ngrok-free.app'

def update_webhook_db():
    """Update the webhook URL in the database using a SQL query."""
    # SQL to update or insert the N8N webhook URL
    sql = f"""
    INSERT INTO setting (key, value) 
    VALUES ('n8n_webhook_url', '{NEW_WEBHOOK_URL}')
    ON CONFLICT (key) DO UPDATE 
    SET value = '{NEW_WEBHOOK_URL}';
    """
    
    # Execute the SQL directly
    try:
        print("Updating N8N webhook URL in database...")
        subprocess.run(['python', '-c', f"from app import db; db.session.execute(\'{sql}\'); db.session.commit(); print('Database updated successfully')"], check=True)
        print(f"Updated N8N webhook URL to: {NEW_WEBHOOK_URL}")
    except subprocess.CalledProcessError as e:
        print(f"Failed to update database: {e}")
        
    # Update SMS webhooks in database
    webhook_config = {
        "n8n_integration": {
            "name": "N8N Integration",
            "url": NEW_WEBHOOK_URL,
            "enabled": True,
            "events": ["message_received", "message_sent", "message_analyzed"],
            "auth_type": None
        }
    }
    
    # SQL to update or insert the SMS webhooks configuration
    webhooks_sql = f"""
    INSERT INTO setting (key, value) 
    VALUES ('sms_webhooks', '{json.dumps(webhook_config).replace("'", "''")}')
    ON CONFLICT (key) DO UPDATE 
    SET value = '{json.dumps(webhook_config).replace("'", "''")}'; 
    """
    
    try:
        print("\nUpdating SMS webhooks configuration in database...")
        subprocess.run(['python', '-c', f"from app import db; db.session.execute(\'{webhooks_sql}\'); db.session.commit(); print('Webhooks configuration updated successfully')"], check=True)
        print("SMS webhooks configuration updated.")
    except subprocess.CalledProcessError as e:
        print(f"Failed to update webhooks configuration: {e}")
    
    # Also update the environment variables for this session
    os.environ['N8N_WEBHOOK_URL'] = NEW_WEBHOOK_URL
    os.environ['SMS_WEBHOOKS'] = json.dumps(webhook_config)

if __name__ == "__main__":
    update_webhook_db()
    
    print("\nWebhook URL updated successfully in the database.")
    print("\nTo make this change activate immediately, you need to restart the application.")
