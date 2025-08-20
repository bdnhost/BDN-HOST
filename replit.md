# SMS AI Dashboard

## Overview
The SMS AI Dashboard is a comprehensive system designed to manage SMS messaging, analyze messages using AI, and provide automated responses across multiple business categories. It integrates with SMS providers for message handling and offers a web-based dashboard for message management, campaign orchestration, and customer relationship management. The system aims to automate customer communication, improve lead management, and provide businesses with insights into their messaging data, with a vision for high availability and scalability across various business domains.

## User Preferences
Preferred communication style: Simple, everyday language.
Design preference: Modern Glass Morphism design system-wide. User requested full application redesign with Glass Morphism theme, responsive design, and modern interactions similar to the Smart Lead Generator interface.
Documentation preference: Comprehensive and detailed documentation with full module descriptions, capabilities, and Hebrew interface elements.
Data Integrity Requirement: User explicitly requires authentic data only - no mock, placeholder, or demo data should be generated. Lead scraper must find real contact details or return no results. System completely redesigned to perform ONLY real web scraping from Israeli business websites. No synthetic data generation allowed under any circumstances.
Advanced AI Prompting: Sophisticated multi-layered prompts optimized specifically for Claude 3.5 Sonnet's advanced Hebrew capabilities. Includes business context awareness, emotional intelligence, conversation memory integration, message type detection, and strategic response optimization for maximum SMS effectiveness within 160-character constraints.
Product-Integrated AI Responses: Revolutionary upgrade integrating actual product catalog data into AI responses. System now queries the Product database to find relevant offerings based on customer messages and generates specific, accurate responses mentioning real products, prices, and services instead of generic templates. Includes intelligent product relevance scoring and SMS-optimized summaries.
Navigation Requirements: User requires comprehensive navigation system where users can reach any desired page from anywhere in the application. All navigation links must be functional and working.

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
- **Navigation System**: Universal header with comprehensive dropdown menus across all pages, main dashboard with expandable sidebar navigation menus, mobile-responsive navigation with full-screen overlay menu, and dropdown functionality with JavaScript enhancement for smooth user experience.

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
- **Advanced Lead Categorization System**: Revolutionary AI-powered system that automatically analyzes and categorizes leads by business type, quality, priority, geographic location, and conversion potential. Features comprehensive scoring algorithms, smart recommendations, and integrated dashboard with visual analytics. **Status: FULLY IMPLEMENTED AND WORKING** - Successfully categorizes leads into business domains (real estate, web development, education) with high accuracy.
- **Product Catalog**: Comprehensive catalog with AI-powered product selection.
- **Unsubscribe Management**: Automated system for opt-out requests.
- **Quote Management System**: Unified AI-driven quote management with dynamic product selection, tax calculation, and approval workflows.
- **Orders Module**: Full lifecycle management for orders, including SMS notifications and approval workflows.
- **Payment Processing**: System for invoices, supporting PayPal and bank transfers.
- **Advanced Lead Scraping System**: AI-powered lead generation system using Crawlee, HTTPX, anti-detection techniques, and modern web scraping technologies with intelligent targeting and AI-powered lead scoring. Includes Google Dorks integration, advanced scraping engines like PhantomBuster, Bardeen AI Agent, TexAu, and Apify Actor-based AI scraping. Scraped leads are automatically saved to the official lead management system with smart categorization, quality scoring, and detailed source tracking.
- **Enhanced Telegram Bot Integration**: Completely redesigned remote control system via Telegram bot (@SMSKOBIBOT) with advanced functionality including comprehensive system monitoring, real-time lead management, campaign oversight, external API status checks, intelligent search capabilities, AI-powered text analysis, and robust error handling. Features enhanced Hebrew interface, interactive inline keyboards, authorization management, and seamless integration with the main Flask application. The bot now includes 7 core commands with full functionality for remote system administration. **Status: FIXED AND WORKING** - All SQL errors resolved, field name issues corrected, and proper database connection established.
- **Background Message Handler System**: Revolutionary 24/7 autonomous SMS processing system that operates independently from the web browser. Features automatic message detection, AI-powered response generation, background service management, and comprehensive logging. The system ensures continuous SMS communication even when the main application is not actively accessed, providing true business-grade availability. **Status: IMPLEMENTED AND ACTIVE** - Background service scripts created, process management implemented, and system integration completed.
- **Enhanced Conversation Memory System**: Revolutionary conversation tracking system that eliminates generic SMS responses by maintaining comprehensive conversation context. Features automatic conversation stage detection, customer needs tracking, pending actions management, repeated question detection, and smart response generation.
- **Intelligent HTML Form Integration System**: Automatically detects and integrates forms in imported HTML landing pages with the Lead management system. Features smart field mapping to Lead model fields, with additional form fields saved to custom_fields JSON.
- **Direct Brand Relationships Architecture**: Implemented direct foreign key relationships between brands and all core entities (Leads, Customers, Campaigns) for precise brand-specific operations, targeted campaigns, and comprehensive brand analytics.
- **External Leads API System**: Comprehensive REST API for receiving leads from third-party sources including Facebook, Google Ads, website forms, and other external systems. Features secure API key authentication, bulk lead processing (up to 100 leads per batch), data validation, custom field support, and automatic brand mapping.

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

### Advanced Web Scraping
- **Crawlee**: Revolutionary web scraping framework (March 2025) - unified interface for HTTP and browser scraping.
- **HTTPX**: Modern HTTP client for high-performance concurrent scraping.
- **Playwright**: Browser automation for dynamic content scraping.
- **Trafilatura**: Advanced text extraction from HTML content.
- **Fake-UserAgent**: Anti-detection with rotating user agents.
- **BeautifulSoup & lxml**: HTML parsing and content extraction.
- **PhantomBuster**: Advanced scraping engine.
- **Bardeen AI Agent**: Advanced scraping engine.
- **TexAu**: Workflow automation for scraping.
- **Apify Actor-based AI scraping**: Advanced scraping engine.

### Integration Services
- **Google Sheets**: For data import/export.
- **N8N**: Workflow automation platform for advanced message processing and automation.
- **Webhook Endpoints**: For external system integrations.

### Payment Gateways
- **PayPal**: For online payment processing.