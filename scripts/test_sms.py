import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.sms_service import send_sms
from config import Config

# For testing purposes
if __name__ == "__main__":
    # Get values from command line or use defaults
    recipient = sys.argv[1] if len(sys.argv) > 1 else "0544995151"
    message = sys.argv[2] if len(sys.argv) > 2 else "זוהי הודעת בדיקה מהמערכת. נשלחה בהצלחה מ-SMS Dashboard. בברכה, יעקב"
    
    # Print configuration
    print(f"SMS4FREE API URL: {Config.SMS4FREE_API_URL}")
    print(f"SMS4FREE Username: {Config.SMS4FREE_USERNAME[:3]}...")
    print(f"SMS4FREE Password: {'*' * 8}")
    print(f"Sending message to: {recipient}")
    print(f"Message content: {message}")
    
    # Send the SMS
    result = send_sms(recipient, message)
    print(f"\nResult: {result}")
