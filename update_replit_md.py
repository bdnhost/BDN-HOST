#!/usr/bin/env python3
"""
עדכון קובץ replit.md עם המידע החדש על אינטגרציה עם N8N
"""

def update_replit_md():
    """עדכון הקובץ עם המידע החדש"""
    
    # תוכן החדש להוספה
    new_content = """
## N8N Integration System (Added 2024-12-13)

### Overview
A comprehensive automation system that integrates with N8N for advanced SMS message analysis and automated responses.

### Features
1. **Real-time Message Processing**: All incoming SMS messages are automatically forwarded to N8N
2. **Advanced AI Analysis**: Enhanced analysis using DeepSeek API with custom prompts
3. **Message Coding System**: Automatic generation of unique message codes (e.g., RE-H-20241213-1430-ABC)
4. **Priority Management**: Automatic detection and handling of urgent messages
5. **Lead Automation**: Automatic lead creation and updates based on message analysis
6. **Automated Responses**: AI-generated contextual responses sent automatically
7. **Full Synchronization**: All analysis results and actions are synchronized back to the system

### N8N Workflow Components
- **Webhook Trigger**: Receives messages from our system
- **Data Structuring**: Prepares message data for analysis
- **AI Analysis**: Advanced analysis using DeepSeek API
- **Message Coding**: Generates unique identifiers for tracking
- **Priority Routing**: Handles urgent messages with special workflow
- **System Updates**: Synchronizes all results back to our database
- **Lead Management**: Creates and updates leads automatically
- **Response Generation**: Creates and sends automated responses
- **Slack Notifications**: Sends alerts for urgent messages (optional)

### API Endpoints Added
- `POST /api/n8n/messages/update-analysis` - Update message analysis results
- `POST /api/n8n/leads/create-or-update` - Create or update leads
- `POST /api/n8n/messages/send-response` - Send automated responses
- `POST /api/n8n/messages/trigger-analysis` - Trigger analysis manually
- `POST /api/n8n/webhook/test` - Test webhook connectivity
- `GET /api/n8n/status` - Check N8N integration status

### Database Schema Updates
Added to Message model:
- `urgency` (String): Priority level (low/medium/high/critical)
- `confidence` (Float): Analysis confidence score (0-100)
- `message_metadata` (JSON): Additional metadata from N8N processing

### Message Code Format
Messages receive unique codes in format: `{CATEGORY}-{URGENCY}-{DATE}-{TIME}-{RANDOM}`
- Categories: RE (Real Estate), WD (Web Development), ED (Education), GN (General)
- Urgency: L (Low), M (Medium), H (High), C (Critical)
- Example: `RE-H-20241213-1430-ABC`

### Workflow Process
1. SMS message received → System processes → Forward to N8N
2. N8N performs advanced analysis → Generates message code
3. Priority check → Urgent messages get special handling
4. Update system with analysis results → Create/update lead
5. Generate automated response if needed → Send response
6. Full synchronization and logging

### Configuration Files
- `n8n_automation_workflow.json` - Complete N8N workflow configuration
- `routes_n8n_integration.py` - API endpoints for N8N integration
- `N8N_SMS_Automation_Guide.md` - Detailed setup and usage guide
- `test_n8n_integration.py` - Integration testing script

### Performance Features
- Asynchronous processing for better performance
- Retry mechanisms for failed operations
- Comprehensive error handling and logging
- Rate limiting and timeout management
- Fallback mechanisms for system reliability

This integration significantly enhances the system's automation capabilities and provides a robust platform for advanced SMS message processing and customer engagement."""

    # קריאת הקובץ הנוכחי
    with open('replit.md', 'r', encoding='utf-8') as f:
        current_content = f.read()
    
    # הוספת התוכן החדש לפני הסוף
    insert_position = current_content.rfind("The system is designed for high availability")
    if insert_position != -1:
        updated_content = (
            current_content[:insert_position] + 
            new_content + 
            "\n\n" + 
            current_content[insert_position:]
        )
    else:
        # אם לא נמצא המקום, הוסף בסוף
        updated_content = current_content + "\n" + new_content
    
    # שמירת הקובץ המעודכן
    with open('replit.md', 'w', encoding='utf-8') as f:
        f.write(updated_content)
    
    print("✅ קובץ replit.md עודכן בהצלחה עם מידע על אינטגרציה עם N8N")

if __name__ == "__main__":
    update_replit_md()