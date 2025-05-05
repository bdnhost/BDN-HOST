import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.sms_service import send_sms
from config import Config

# For testing custom sender name
if __name__ == "__main__":
    # Get values from command line or use defaults
    recipient = sys.argv[1] if len(sys.argv) > 1 else "0544995151"
    sender = sys.argv[2] if len(sys.argv) > 2 else "BDNHOST"  # Custom sender name/ID (up to 6 chars)
    message = sys.argv[3] if len(sys.argv) > 3 else "הודעת בדיקה מהמערכת - עם שם שולח מותאם אישית"
    
    # Print configuration
    print(f"SMS4FREE API URL: {Config.SMS4FREE_API_URL}")
    print(f"SMS4FREE Username: {Config.SMS4FREE_USERNAME[:3]}...")
    print(f"SMS4FREE Password: {'*' * 8}")
    print(f"Sending message to: {recipient}")
    print(f"Using custom sender ID: {sender}")
    print(f"Message content: {message}")
    
    # Send the SMS with custom sender
    result = send_sms(recipient, message, sender=sender)
    
    # Print the result
    print(f"Result: {result}")
