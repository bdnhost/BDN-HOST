"""Update N8N webhook URL in environment variable."""

import os
import json
import sys

def update_webhook_env():
    # Set the new webhook URL
    new_webhook_url = 'https://0001-46-210-169-240.ngrok-free.app'
    
    # Update environment variables
    os.environ['N8N_WEBHOOK_URL'] = new_webhook_url
    
    # Create JSON configuration for SMS webhooks
    webhook_config = {
        "n8n_integration": {
            "name": "N8N Integration",
            "url": new_webhook_url,
            "enabled": True,
            "events": ["message_received", "message_sent", "message_analyzed"],
            "auth_type": None
        }
    }
    
    # Set the configuration in environment variable
    os.environ['SMS_WEBHOOKS'] = json.dumps(webhook_config)
    
    print(f"Updated N8N webhook URL to: {new_webhook_url}")
    print(f"Updated SMS_WEBHOOKS environment variable with configuration for n8n_integration")
    
    return True

if __name__ == "__main__":
    try:
        update_webhook_env()
        print("\nWebhook environment updated successfully!")
        print("\nTo make this change persistent, you need to set these environment variables:")
        print("  N8N_WEBHOOK_URL=https://0001-46-210-169-240.ngrok-free.app")
        print("  SMS_WEBHOOKS='{\"n8n_integration\":{\"name\":\"N8N Integration\",\"url\":\"https://0001-46-210-169-240.ngrok-free.app\",\"enabled\":true,\"events\":[\"message_received\",\"message_sent\",\"message_analyzed\"],\"auth_type\":null}}'")
        
        # Suggest restarting the application
        print("\nYou should restart the application for changes to take effect.")
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)
