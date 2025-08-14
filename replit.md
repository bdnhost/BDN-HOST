# SMS AI Dashboard

## Overview
The SMS AI Dashboard is a comprehensive system designed to manage SMS messaging, analyze messages using AI, and provide automated responses across multiple business categories. It integrates with SMS providers for message handling and offers a web-based dashboard for message management, campaign orchestration, and customer relationship management. The system aims to automate customer communication, improve lead management, and provide businesses with insights into their messaging data, with a vision for high availability and scalability across various business domains.

## User Preferences
Preferred communication style: Simple, everyday language.
Design preference: Modern Glass Morphism design system-wide. User requested full application redesign with Glass Morphism theme, responsive design, and modern interactions similar to the Smart Lead Generator interface. System-wide implementation completed January 2025.
Documentation preference: Comprehensive and detailed documentation with full module descriptions, capabilities, and Hebrew interface elements as requested January 2025. Complete system mapping performed January 2025 to include all 40+ modules and components in documentation.
Data Integrity Requirement: User explicitly requires authentic data only - no mock, placeholder, or demo data should be generated. Lead scraper must find real contact details or return no results. Updated August 2025 after user feedback on demo data issue. CRITICAL UPDATE (August 2025): User discovered system was generating fake leads with made-up company names, phone numbers, and emails. System completely redesigned to perform ONLY real web scraping from Israeli business websites. No synthetic data generation allowed under any circumstances.

Advanced AI Prompting: System upgraded (August 2025) with sophisticated multi-layered prompts optimized specifically for Claude 3.5 Sonnet's advanced Hebrew capabilities. Includes business context awareness, emotional intelligence, conversation memory integration, message type detection, and strategic response optimization for maximum SMS effectiveness within 160-character constraints.

Product-Integrated AI Responses (August 2025): Revolutionary upgrade integrating actual product catalog data into AI responses. System now queries the Product database to find relevant offerings based on customer messages and generates specific, accurate responses mentioning real products, prices, and services instead of generic templates. Includes intelligent product relevance scoring and SMS-optimized summaries.

## System Architecture

### Core Design
The system is built on a multi-tenant architecture supporting various business categories. It prioritizes real-time interactions, AI-driven analysis, and robust campaign management. The architecture emphasizes clear separation of concerns between backend services, frontend presentation, and external integrations. A comprehensive print standards system ensures consistent professional formatting for documents. The application uses Jerusalem timezone (Asia/Jerusalem) exclusively.

### Backend
- **Framework**: Flask (Python) with SQLAlchemy ORM.
- **Database**: PostgreSQL (with SQLite for development).
- **Authentication**: Flask-Login for user sessions, custom API key validation for external integrations.
- **Real-time**: Server-Sent Events (SSE) for live notifications and updates, complemented by a reliable polling system.

### Frontend
- **Template Engine**: Jinja2 with modern Glass Morphism design system.
- **Styling**: Advanced CSS with Glass Morphism theme, gradient backgrounds, backdrop blur effects, and responsive grid layouts.
- **Interactivity**: Modern JavaScript with ripple effects, animations, toast notifications, and enhanced form interactions.
- **Design System**: Comprehensive modern-glass-theme.css with CSS variables, responsive breakpoints, and accessibility features.

### AI Integration
- **Multi-Provider Architecture**: Advanced AI system supporting multiple LLM providers (DeepSeek, OpenRouter).
- **AI Provider Manager**: Sophisticated provider orchestration with automatic fallback and performance tracking.
- **Enhanced LLM Service**: Advanced message analysis with multi-stage processing and intelligent model selection.
- **Model Selection**: Dynamic model selection based on task type, quality, and cost optimization, including custom model input.
- **Response Optimization**: Multi-layered response optimization with business-specific enhancements.
- **Capabilities**: Intent recognition, auto-response generation, business category detection, emotional state analysis, decision stage detection, and advanced trigger mapping.
- **Autonomous Content Generation**: System for analyzing messages, identifying content gaps, and generating new content.

### Key Components
- **Message System**: Manages SMS messages, threads, phone numbers, and AI-generated responses.
- **Customer Management**: Profiles, lead tracking, and message templates.
- **Campaign System**: Orchestrates marketing campaigns, manages recipients, and tracks delivery.
- **Business Categories**: Supports Web Development (BDNHOST), Real Estate (נדל"ן בכפר), Training/Education (הדרכות BDNHOST), and Digital Marketing (שיווק דיגיטלי BDNHOST), with dynamic branding.
- **Product Catalog**: Comprehensive catalog with AI-powered product selection.
- **Unsubscribe Management**: Automated system for opt-out requests.
- **Quote Management System**: Unified AI-driven quote management with dynamic product selection, tax calculation, and approval workflows.
- **Orders Module**: Full lifecycle management for orders, including SMS notifications and approval workflows.
- **Payment Processing**: System for invoices, supporting PayPal and bank transfers.
- **Advanced Lead Scraping System (2025)**: Revolutionary AI-powered lead generation system using Crawlee, HTTPX, anti-detection techniques, and modern web scraping technologies with intelligent targeting based on existing system data (brands, products, landing pages) and AI-powered lead scoring with automated campaign suggestions. **NEW: Full integration with lead database** - scraped leads are automatically saved to the official lead management system with smart categorization, quality scoring, and detailed source tracking. **LATEST: Google Dorks Integration (August 2025)** - Advanced Google search engine scraping using sophisticated Dork queries, AI-powered query generation, and intelligent contact extraction from Excel/PDF files and websites with authentic data only policy enforced. **BREAKTHROUGH UPDATE (August 2025)**: Integrated advanced scraping engines including PhantomBuster + AI Assistant, Bardeen AI Agent (4.9/5 rating), TexAu workflow automation, and Apify Actor-based AI scraping. System now includes comprehensive business query database with 200+ specialized search terms across 14 categories including technology training, AI implementation, digital marketing, management roles, business sectors, geographic targeting, and advanced workflow automation.
- **Telegram Bot Integration (January 2025)**: Complete remote control system via Telegram bot (@SMSKOBIBOT), allowing system monitoring, lead management, scraping control, and AI analysis from anywhere. Features Hebrew interface, inline keyboards, real-time system status updates, and seamless integration with the main Flask application. **Status: FULLY OPERATIONAL** - Simple working bot (simple_working_bot.py) with comprehensive Hebrew menu system, enhanced callback handling, and admin settings panel at /admin/telegram-settings. Bot supports both interactive buttons (mobile) and text commands (desktop) for maximum compatibility.
- **Enhanced Conversation Memory System (August 2025)**: Revolutionary conversation tracking system that eliminates generic SMS responses by maintaining comprehensive conversation context. Features automatic conversation stage detection, customer needs tracking, pending actions management, repeated question detection, and smart response generation. System includes 8 new database fields for conversation tracking and integrates seamlessly with existing AI response generation to provide contextual, progressive conversations instead of repetitive generic messages. **Status: FULLY IMPLEMENTED** - Complete with migration, service layer, and integration into SMS auto-response workflow.
- **Quote Confirmation SMS Error Handling Fix (August 2025)**: Resolved critical issue where customers received failure notifications even when quotes were successfully accepted. Enhanced SMS error handling in quote acceptance/rejection process to properly validate SMS sending results before displaying success messages to customers. **Status: FIXED** - Quote processing now correctly handles SMS sending responses and prevents conflicting success/failure messages.
- **SMS Link Formatting Fix (August 2025)**: Fixed critical user experience issue where website links in SMS messages were not clickable because they lacked the "https://" prefix. Updated all SMS response templates (sms_auto_response.py, ticket_service.py), AI system prompts (routes_backup.py), and database settings to include full URLs with https:// protocol. **Status: COMPLETED** - All SMS messages now include clickable links for better customer experience and easier website access.
- **Telegram Incoming SMS Notifications Fix (August 2025)**: Fixed critical issue where Telegram notifications for incoming SMS messages were not being sent. Updated both direct_webhook_solution.py and services/integration_service.py to properly call notify_sms_received() function when SMS messages are received. **Status: FIXED** - Telegram bot now sends immediate notifications to admin chat ID 7467677359 for all incoming SMS messages with sender phone number and message content preview.
- **Landing Page HTML Import Fix (August 2025)**: Resolved critical issue where HTML import functionality was completely broken due to circular import problems and incorrect route references. Fixed circular imports in HTMLImportService and routes_landing_pages.py by moving imports inside functions, corrected form action in create_html.html template, and ensured proper route registration. **Status: FULLY FIXED** - HTML import now works completely at /admin/landing-pages/create?import_html=true with successful page creation (tested with landing page ID: 14). System can now import complete HTML pages with custom styling, JavaScript, and full responsive design.
- **Authentic Brand Contact Information Integration (August 2025)**: CRITICAL FIX - Eliminated all dummy/fake phone numbers throughout the system and integrated authentic brand contact information from database. Fixed issue where system was using fake phone number "03-1234567" in advanced scraping engines and ensured all services (SMS auto-response, price quote service, ticket service, LLM service) use real brand contact data from Brand model. **Status: COMPLETED** - System now dynamically retrieves and uses authentic contact information (phone, email, website) for each brand (BDNHOST, הדרכות, נדל"ן בכפר) instead of hardcoded dummy data.
- **Intelligent HTML Form Integration System (August 2025)**: Revolutionary new feature that automatically detects and integrates forms in imported HTML landing pages with the Lead management system. Features smart field mapping (name, phone, email, etc.) to Lead model fields, with additional form fields saved to custom_fields JSON. System includes FormIntegrationService for intelligent form analysis, HTMLImportService integration for seamless form detection during import, dedicated routes for form submission handling (/landing-form/[id]), admin analysis interface for form inspection, and API endpoints for AJAX submissions. **Status: FULLY IMPLEMENTED** - Complete solution for converting any imported HTML form into a lead generation tool with comprehensive field mapping and data preservation.
- **Direct Brand Relationships Architecture (August 2025)**: MAJOR ARCHITECTURAL UPGRADE - Implemented direct foreign key relationships between brands and all core entities (Leads, Customers, Campaigns). Added brand_id columns to all three core models with proper database constraints, performed successful data migration of all existing records (6 leads, 6 customers, 3 campaigns) with intelligent brand assignment based on business categories. Created comprehensive Brand Assignment Service with automatic assignment algorithms, AI-powered content analysis for brand matching, and batch processing capabilities. Built complete admin interface for brand relationship management with visual dashboards, bulk assignment tools, and detailed statistics. **Status: FULLY IMPLEMENTED** - All entities now have direct brand connections instead of relying on indirect business_category mapping, enabling precise brand-specific operations, targeted campaigns, and comprehensive brand analytics.

### Data Flow
- **Incoming Messages**: Received via webhooks, stored, AI-analyzed, generating leads and auto-responses, and triggering notifications.
- **Outgoing Messages**: Generated from templates or campaigns, sent via SMS providers, with delivery tracking.
- **Campaign Management**: Creation, scheduling, recipient segmentation, delivery tracking, and response handling.

## External Dependencies

### SMS Providers
- **SMS4FREE**: Primary SMS gateway.
- **Twilio**: Secondary SMS provider.

### AI Services
- **DeepSeek API**: Large Language Model.
- **OpenRouter**: Provides access to various LLMs including Claude 3.5 Sonnet, GPT-4o, Gemini Pro 1.5, Llama 3.1, Mistral Large, Perplexity Sonar, Qwen 2.5.
- **Custom NLP**: For intent recognition and entity extraction.

### Advanced Web Scraping (2025)
- **Crawlee**: Revolutionary web scraping framework (March 2025) - unified interface for HTTP and browser scraping.
- **HTTPX**: Modern HTTP client for high-performance concurrent scraping.
- **Playwright**: Browser automation for dynamic content scraping.
- **Trafilatura**: Advanced text extraction from HTML content.
- **Fake-UserAgent**: Anti-detection with rotating user agents.
- **BeautifulSoup & lxml**: HTML parsing and content extraction.

### Integration Services
- **Google Sheets**: For data import/export.
- **N8N**: Workflow automation platform for advanced message processing and automation.
- **Webhook Endpoints**: For external system integrations.

### Payment Gateways
- **PayPal**: For online payment processing.