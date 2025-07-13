# SMS AI Dashboard - System Architecture

## Overview

This is a comprehensive SMS AI Dashboard system designed to manage SMS messaging, analyze messages using AI, and provide automated responses across multiple business categories. The system integrates with SMS4FREE for message handling and provides a web-based dashboard for message management, campaign orchestration, and customer relationship management.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Architecture
- **Framework**: Flask (Python) with SQLAlchemy ORM
- **Database**: PostgreSQL with SQLite fallback for development
- **Authentication**: Flask-Login for user session management
- **API Authentication**: Custom API key validation system
- **Real-time Features**: Server-Sent Events (SSE) for live notifications

### Frontend Architecture
- **Template Engine**: Jinja2 with Flask
- **Styling**: Bootstrap-based responsive design
- **Real-time Updates**: JavaScript with SSE for live message updates
- **AJAX**: jQuery for dynamic content updates

### AI Integration
- **LLM Service**: DeepSeek AI API for message analysis
- **Intent Recognition**: Automated classification of message intent
- **Auto-response**: Context-aware automated responses
- **Business Category Detection**: Automatic categorization of messages

## Key Components

### Core Models
1. **Message System**
   - `Message`: Core SMS message storage with analysis fields
   - `Thread`: Conversation grouping by phone number
   - `PhoneNumber`: Contact management
   - `Response`: AI-generated responses

2. **Customer Management**
   - `Customer`: Enhanced customer profiles with preferences
   - `Lead`: Lead generation and tracking
   - `Template`: Message templates for different business categories

3. **Campaign System**
   - `Campaign`: Marketing campaign management
   - `CampaignMessage`: Campaign-specific messaging
   - `CampaignRecipient`: Target audience management
   - `SentCampaignMessage`: Delivery tracking

### Business Categories
The system supports three primary business domains:
1. **Web Development** (BDNHOST): AI application development services
2. **Real Estate** (נדל"ן בכפר): Property management and sales
3. **Training/Education**: Educational services

### SMS Integration
- **SMS4FREE API**: Primary SMS gateway for Israel
- **Twilio**: Secondary SMS provider
- **Webhook Handlers**: Multiple endpoints for incoming messages
- **Emergency Webhooks**: Standalone webhook servers for reliability

## Data Flow

### Incoming Messages
1. SMS received via SMS4FREE webhook
2. Message stored in database with metadata
3. AI analysis for intent and business category
4. Lead creation or update
5. Auto-response generation if enabled
6. Real-time notification to dashboard

### Outgoing Messages
1. Template selection or custom message creation
2. Campaign orchestration for bulk messaging
3. SMS provider API call (SMS4FREE/Twilio)
4. Delivery tracking and status updates
5. Response monitoring and analytics

### Campaign Management
1. Campaign creation with target audience
2. Message scheduling and sequencing
3. Recipient management and segmentation
4. Delivery tracking and analytics
5. Response handling and follow-up

## External Dependencies

### SMS Providers
- **SMS4FREE**: Primary SMS gateway (Israeli provider)
- **Twilio**: Secondary SMS provider for international support

### AI Services
- **DeepSeek API**: Language model for message analysis
- **Custom NLP**: Intent recognition and entity extraction

### Integration Services
- **Google Sheets**: For data import/export
- **N8N**: Workflow automation platform
- **Webhook Endpoints**: External system integrations

### Development Tools
- **Flask-Migrate**: Database migration management
- **Gunicorn**: WSGI server for production
- **Logging**: Comprehensive logging with rotation

## Deployment Strategy

### Database Management
- **Schema Validation**: Automated schema checking on startup
- **Migrations**: Flask-Migrate for database versioning
- **Backup Strategy**: Regular backups with PostgreSQL

### Production Deployment
- **WSGI Server**: Gunicorn with multiple workers
- **Process Management**: Supervisor for service management
- **Monitoring**: Comprehensive logging and error tracking
- **Scalability**: Multi-worker architecture with shared database

### Development Environment
- **Local Development**: SQLite for quick setup
- **Environment Variables**: Configuration via .env files
- **Debug Mode**: Enhanced logging and error reporting

### Key Features
1. **Multi-tenant Architecture**: Support for multiple business categories
2. **Real-time Dashboard**: Live message updates and notifications
3. **AI-Powered Analysis**: Automated message classification and response
4. **Campaign Management**: Sophisticated marketing automation
5. **Webhook Reliability**: Multiple fallback mechanisms for message delivery
6. **Comprehensive Analytics**: Message tracking and performance metrics
7. **Lead Management**: Automated lead generation and nurturing
8. **Template System**: Reusable message templates for different scenarios

The system is designed for high availability and scalability, with robust error handling and monitoring capabilities. The architecture supports both manual message management and automated campaign execution, making it suitable for businesses of various sizes.