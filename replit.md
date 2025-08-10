# SMS AI Dashboard

## Overview

The SMS AI Dashboard is a comprehensive system designed to manage SMS messaging, analyze messages using AI, and provide automated responses across multiple business categories. It integrates with SMS providers for message handling and offers a web-based dashboard for message management, campaign orchestration, and customer relationship management. The system aims to automate customer communication, improve lead management, and provide businesses with insights into their messaging data, with a vision for high availability and scalability across various business domains.

## User Preferences

Preferred communication style: Simple, everyday language.

## Recent Changes

### AI Module Expansion with OpenRouter Integration (August 10, 2025)
- **AI Architecture Overhaul**: Successfully implemented comprehensive AI provider management system
- **OpenRouter Integration**: Added OpenRouter as additional LLM provider with access to Claude, GPT, Gemini models
- **Enhanced AI Service**: Created enhanced_llm_service.py with advanced message analysis and response generation
- **AI Provider Manager**: Built ai_provider_manager.py for multi-provider orchestration and fallback handling
- **Admin Interface**: Created complete AI settings management interface (/admin/ai-settings)
- **Model Selection**: Implemented model selection capabilities with performance tracking and cost optimization
- **Response Optimizer**: Enhanced response optimization with business-specific improvements
- **Provider Management**: Added provider toggling, model availability settings, and real-time testing
- **Performance Analytics**: Built comprehensive performance tracking for AI models and providers
- **Error Handling**: Implemented robust error handling with fallback mechanisms across all AI components
- **System Integration**: Successfully integrated new AI architecture into main application without breaking existing functionality

### Timezone Standardization and Quote Management Enhancement (August 10, 2025)
- **Timezone Fix**: Standardized entire application to use Jerusalem timezone (Asia/Jerusalem) exclusively
- **Timezone Service**: Enhanced datetime service with proper pytz integration and DST handling
- **UTC Replacement**: Replaced all `datetime.utcnow()` usage with `israel_now()` across the codebase
- **Time Display**: Fixed inconsistent time formatting issues shown in dashboard
- **Quote Management**: Fixed customer-facing quote approval/rejection links to display professional response pages instead of raw JSON
- **Multi-Route Support**: Added support for multiple quote viewing routes: `/quote/<id>`, `/quotes/quote/<id>`, and `/admin/quote/<id>`
- **Brand Mapping**: Resolved brand mapping issues by implementing proper category-to-brand-code mapping
- **Field References**: Fixed Customer model field references and datetime comparison errors
- **CRM Enhancement**: Enhanced CRM experience with professional quote response templates
- **Domain Correction**: Corrected website domain from `bdnhost.com` to `bdnhost.net` across all brand configurations and database records

### Bach-Inspired Data Orchestration Migration Completed (August 10, 2025)
- Successfully completed comprehensive data orchestration migration using Bach-inspired systematic analysis
- Fixed all 52 broken PriceQuote records and migrated to modern Quote format with perfect customer relationships
- Achieved perfect orchestration: 61 total quotes, 109 quote items, all with valid customer connections
- Implemented CRM best practices: automatic lead-to-customer conversion, conversation tracking, product catalog integrity
- Cleaned up legacy data structures (PriceQuote, SMSQuoteItem) after successful migration
- System now has unified quote management with enhanced data integrity and customer relationship management

### Application Startup Fix (August 10, 2025)
- Fixed LoginForm missing 'remember' field error that was causing application crashes
- Updated notification polling system to handle unauthenticated users gracefully
- Resolved notification API endpoints to return proper responses for non-authenticated users
- Reduced console noise from notification polling when user not logged in
- Application now runs stably on port 5000 with proper login system
- Webhook system operational on port 5555
- User successfully logged in and system fully operational

### Advanced AI Provider Cards with Complete Model Catalog (August 10, 2025)
- **Individual Provider Configuration**: Created separate configuration cards for DeepSeek and OpenRouter with dedicated controls
- **Complete OpenRouter Model Catalog**: Added comprehensive selection of 18 premium models including:
  * Claude 3.5 Sonnet, Opus, Haiku (best for Hebrew and professional analysis)
  * GPT-4o, GPT-4 Turbo, GPT-3.5 Turbo (latest OpenAI models)
  * Gemini Pro 1.5, Flash 1.5 (Google's advanced models)
  * Llama 3.1 405B/70B/8B (Meta's open-source models)
  * Mistral Large, Nemo (European AI models)
  * Perplexity Sonar (real-time internet access)
  * Qwen 2.5 72B (multilingual specialist)
- **Advanced Parameter Control**: Each provider card includes Temperature control, Max Tokens settings, and provider-specific preferences
- **Model Selection Interface**: Dynamic model selection dropdowns with detailed specifications (cost, capabilities, strengths)
- **Real-time Configuration**: Immediate updates without page refresh, proper API routing, and comprehensive error handling
- **Provider Status Management**: Visual status indicators, enable/disable controls, and API key configuration modals
- **Fixed API Key Integration**: Resolved modal functionality and API endpoint routing for secure key storage

### Custom Model Support Enhancement (August 10, 2025)
- **Custom Model Input Feature**: Added ability for users to specify custom OpenRouter models not in predefined list
- **Dynamic Model Testing**: Users can now test any OpenRouter model by entering its full model ID (e.g., anthropic/claude-3-opus-20240229)
- **Enhanced Model Selection Interface**: Added "מודל מותאם אישית" option with dedicated input field for custom model IDs
- **Intelligent Model Validation**: System automatically creates ModelConfig objects for custom models and validates against OpenRouter API
- **Real-time Custom Model Testing**: Custom models are tested with proper error handling and clear success/failure feedback
- **Extended Model Coverage**: Beyond 18 predefined models, users can now access any model available on OpenRouter platform
- **Model Type Detection**: System differentiates between catalog models and custom models with appropriate handling

### OpenRouter as Default AI Provider (August 10, 2025)
- **OpenRouter Set as Default**: Configured OpenRouter as the primary AI provider across the entire system
- **Provider Priority Updated**: Changed fallback order - OpenRouter (priority 0) over DeepSeek (priority 1)  
- **Configuration Updates**: Updated config.py DEFAULT_AI_PROVIDER to "openrouter"
- **Model Selection Priority**: Claude 3.5 Sonnet is now the default model for all AI operations
- **Enhanced System Integration**: All message analysis and response generation defaults to OpenRouter
- **Complete Model Catalog**: 18+ premium models accessible: Claude 3.5 Sonnet (מומלץ), GPT-4o, Gemini Pro 1.5, Llama 3.1 405B/70B/8B, Mistral Large, Perplexity Sonar, Qwen 2.5 72B + Custom models
- **Provider Cards Enhancement**: Individual configuration cards with advanced parameter control
- **Real-time Configuration**: Immediate updates, proper API routing, comprehensive error handling

### Brand Management Enhancement (August 10, 2025)
- Added delete brand functionality with confirmation dialog and server-side route
- Fixed brand field consistency across all management pages (view, edit, manage)
- Enhanced JSON import/export with comprehensive field support including AI settings
- **FIXED: Brand import error resolved** - removed unnecessary conditions and ServiceCategory dependencies
- Simplified brand import logic with direct field assignment instead of complex mapping
- Resolved JSON import errors with proper duplicate handling and clear error messages
- Added support for all brand fields: keywords, brand values, specialties, brand personality, tone, vision, mission

### Dashboard Teasers Synchronization Fix (August 10, 2025)
- **FIXED: Dashboard teasers now display real data** instead of zeros
- "התקבלו" now shows 105 incoming messages (was 0)
- "נשלחו" now shows 151 outgoing messages (was 0)
- "לקוחות" now shows 6 actual customers instead of 195 phone numbers
- Investigated "אנשי קשר" vs "customers" distinction and corrected display
- Dashboard analytics now use total message counts instead of daily-only analytics

## System Architecture

### Core Design
The system is built on a multi-tenant architecture supporting various business categories. It prioritizes real-time interactions, AI-driven analysis, and robust campaign management. The architecture emphasizes clear separation of concerns between backend services, frontend presentation, and external integrations. A comprehensive print standards system ensures consistent professional formatting for documents.

### Backend
- **Framework**: Flask (Python) with SQLAlchemy ORM.
- **Database**: PostgreSQL (with SQLite for development).
- **Authentication**: Flask-Login for user sessions, custom API key validation for external integrations.
- **Real-time**: Server-Sent Events (SSE) for live notifications and updates, complemented by a reliable polling system for Replit compatibility.

### Frontend
- **Template Engine**: Jinja2.
- **Styling**: Bootstrap-based responsive design.
- **Interactivity**: JavaScript with jQuery for dynamic content and real-time updates via SSE/polling.

### AI Integration
- **Multi-Provider Architecture**: Advanced AI system supporting multiple LLM providers (DeepSeek, OpenRouter)
- **OpenRouter Integration**: Access to Claude 3.5 Sonnet, GPT-4, Gemini Pro, and other premium models
- **Enhanced LLM Service**: Advanced message analysis with multi-stage processing and intelligent model selection
- **AI Provider Manager**: Sophisticated provider orchestration with automatic fallback and performance tracking
- **Model Selection**: Dynamic model selection based on task type, quality requirements, and cost optimization
- **Response Optimization**: Multi-layered response optimization with business-specific enhancements
- **Performance Analytics**: Real-time performance tracking, success rates, and cost monitoring
- **Admin Interface**: Complete AI management interface for provider configuration and model testing
- **Capabilities**: Intent recognition, auto-response generation, business category detection, emotional state analysis, decision stage detection, and advanced trigger mapping with 200+ specific triggers per business domain

### Key Components
- **Message System**: Manages core SMS messages, threads, phone numbers, and AI-generated responses.
- **Customer Management**: Profiles, lead tracking, and message templates.
- **Campaign System**: Orchestrates marketing campaigns, manages recipients, and tracks delivery.
- **Business Categories**: Supports Web Development (BDNHOST), Real Estate (נדל"ן בכפר), Training/Education (הדרכות BDNHOST), and Digital Marketing (שיווק דיגיטלי BDNHOST).
- **Product Catalog**: A comprehensive catalog across all business domains integrated with an AI-powered product selection algorithm.
- **Unsubscribe Management**: Automated system for detecting, processing, and responding to opt-out requests across languages.
- **Quote Management System**: Unified quote management with precise AI-driven quotes, dynamic product selection, tax calculation, customer relationship tracking, and comprehensive approval workflows. Successfully migrated from legacy PriceQuote system to modern Quote architecture.
- **Orders Module**: Full lifecycle management for orders, including SMS notifications, approval workflows, and print capabilities.
- **Payment Processing**: Comprehensive system for invoices, supporting PayPal integration and bank transfers with status management.
- **Dynamic Branding**: Replaces hardcoded branding with dynamic brand information based on business category for consistent communication and visual identity.

### Data Flow
- **Incoming Messages**: Received via webhooks, stored, AI-analyzed, potentially generating leads and auto-responses, and triggering real-time notifications.
- **Outgoing Messages**: Generated from templates or campaigns, sent via SMS providers, with delivery tracking.
- **Campaign Management**: Creation, scheduling, recipient segmentation, delivery tracking, and response handling.
- **N8N Integration**: All incoming messages can be forwarded to N8N for advanced AI analysis, message coding, priority management, lead automation, and automated responses, with synchronization back to the system.

## External Dependencies

### SMS Providers
- **SMS4FREE**: Primary SMS gateway (Israeli provider).
- **Twilio**: Secondary SMS provider.

### AI Services
- **DeepSeek API**: Large Language Model for message analysis and response generation.
- **Custom NLP**: For intent recognition and entity extraction.

### Integration Services
- **Google Sheets**: For data import/export.
- **N8N**: Workflow automation platform for advanced message processing and automation.
- **Webhook Endpoints**: For external system integrations.

### Payment Gateways
- **PayPal**: For online payment processing.

### Development & Production Tools
- **Flask-Migrate**: Database migration management.
- **Gunicorn**: WSGI server for production deployments.
- **Supervisor**: Process management.
- **Logging**: Comprehensive logging system.