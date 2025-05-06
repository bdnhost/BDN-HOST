# Architecture Overview - SMS AI Dashboard

## 1. Overview

The SMS AI Dashboard is a Flask-based web application designed to manage SMS communications with customers and leads. It integrates AI capabilities for message analysis, automated responses, and campaign management. The system provides functionality for handling real estate listings, web development services, and training/education offerings.

The application is structured as a monolithic web service with a focus on backend functionality, database interactions, and API integrations. It uses a relational database for persistent storage and provides both web interfaces and API endpoints for interaction.

## 2. System Architecture

### 2.1 Overall Architecture

The SMS AI Dashboard follows a traditional server-side web application architecture:

- **Backend**: Python Flask application serving as both API and web server
- **Database**: PostgreSQL for data persistence (with SQLite fallback for development)
- **ORM**: SQLAlchemy for database interactions
- **Authentication**: Flask-Login for user authentication
- **Web Interface**: Server-side rendered templates with Bootstrap

### 2.2 Deployment Architecture

The application is containerized and deployed using Replit's infrastructure:

- The application is configured to run with Gunicorn as the WSGI server
- PostgreSQL is used as the primary database in production
- The deployment is configured for auto-scaling

## 3. Key Components

### 3.1 Core Application Components

1. **Flask Application (`app.py`)**: 
   - Initializes the Flask application and its extensions
   - Configures the database connection
   - Sets up the login manager for user authentication

2. **Models (`models.py`)**:
   - Defines SQLAlchemy models for data persistence
   - Includes entities like PhoneNumber, Thread, Message, Lead, Customer, Campaign, etc.
   - Uses inheritance and relationships to model the business domain

3. **Routes (`routes.py`, `integration_routes.py`)**:
   - Defines web and API endpoints
   - Handles request processing and response generation
   - Implements business logic for the application

4. **Configuration (`config.py`)**:
   - Centralizes application configuration
   - Uses environment variables for sensitive information
   - Defines defaults for development settings

### 3.2 Business Domain Components

1. **Messaging System**:
   - Manages SMS messages sent and received
   - Organizes messages into threads
   - Supports message analysis and automated responses

2. **Campaign Management**:
   - Allows creation and management of marketing campaigns
   - Supports different campaign types based on business categories
   - Handles recipient management and message scheduling

3. **Customer Relationship Management**:
   - Manages leads and customers
   - Tracks interactions and engagement
   - Supports lead conversion and categorization

4. **Business Category Integration**:
   - Specialized handling for different business domains:
     - Real Estate (property listings, alerts)
     - Web Development 
     - Training/Education

### 3.3 Services

The application is organized around service modules that implement specific functionality:

1. **SMS Service**: Handles sending and receiving SMS messages
2. **LLM Service**: Integrates with AI models for message analysis
3. **Analytics Service**: Tracks and reports on system usage and performance
4. **Integration Service**: Manages webhooks and external API interactions
5. **Campaign Service**: Handles campaign operations and scheduling
6. **Lead Service**: Manages lead processing and conversion
7. **Customer Service**: Handles customer data management

## 4. Data Model

### 4.1 Core Entities

1. **User**: Application users with authentication capabilities
2. **PhoneNumber**: Phone numbers that interact with the system
3. **Thread**: Conversation threads between the system and phone numbers
4. **Message**: Individual SMS messages with content and metadata
5. **Lead**: Potential customers captured from various sources
6. **Customer**: Converted leads with additional relationship data
7. **Campaign**: Marketing campaigns for specific audiences
8. **Template**: Message templates for consistent communication
9. **Setting**: System-wide configuration settings

### 4.2 Relationships

- Threads are associated with PhoneNumbers
- Messages belong to Threads
- Leads and Customers are associated with PhoneNumbers
- Campaigns have multiple CampaignMessages and CampaignRecipients
- CampaignRecipients can be either Leads or Customers

### 4.3 Database Schema Management

The application includes tools for database schema management:

- Migration scripts for schema changes
- Schema validation on startup
- Automatic schema fixes for common issues

## 5. API & Integration Points

### 5.1 External APIs

The system integrates with several external services:

1. **Twilio**: For SMS sending/receiving
2. **SMS4Free**: Alternative SMS provider
3. **DeepSeek LLM API**: AI model for message analysis

### 5.2 Webhooks

The system supports webhooks for event notifications:

- Message received events
- Message sent events
- Message analyzed events

### 5.3 Client Integration APIs

The application provides API endpoints for client integrations:

1. **Lead Creation API**: For creating new leads from external sources
2. **Property Alerts API**: For registering real estate property alerts
3. **SMS Chat API**: For sending/receiving messages from external interfaces

## 6. Security & Authentication

### 6.1 User Authentication

- Uses Flask-Login for user session management
- Implements login forms with CSRF protection
- Supports password hashing for secure storage

### 6.2 API Authentication

- Implements API key-based authentication
- Supports permission-based access control for API endpoints
- Includes key management utilities

### 6.3 Environment Security

- Uses environment variables for sensitive configuration
- Implements database connection pooling with security features
- Supports HTTPS through proxy configuration

## 7. Testing & Validation

The repository includes various test and validation scripts:

- Database schema validation scripts
- API endpoint testing scripts
- Campaign validation utilities

## 8. Deployment Strategy

The application is deployed on Replit's infrastructure:

- Uses Gunicorn as the WSGI server
- Configured for auto-scaling
- Uses PostgreSQL for production data storage
- Implements database connection pooling for efficiency
- Runs pre-startup validation to ensure database schema integrity

## 9. Architectural Decisions

### 9.1 Monolithic Architecture

**Decision**: Implement the application as a monolithic service rather than microservices.

**Rationale**: 
- Simplifies development and deployment
- Reduces operational complexity
- Appropriate for the current scale of the application
- Allows for future decomposition if needed

### 9.2 Server-Side Rendering

**Decision**: Use server-side rendering with templates rather than a SPA frontend.

**Rationale**:
- Simplifies the technology stack
- Provides faster initial page loads
- Reduces client-side complexity
- Appropriate for the admin-focused UI

### 9.3 SQLAlchemy ORM

**Decision**: Use SQLAlchemy ORM for database interactions.

**Rationale**:
- Provides database agnosticism
- Simplifies data model changes
- Supports complex queries with Python syntax
- Integrates well with Flask

### 9.4 AI Integration Strategy

**Decision**: Integrate AI capabilities through API calls rather than embedded models.

**Rationale**:
- Reduces application resource requirements
- Allows for easier model updates
- Provides flexibility in model selection
- Simplifies deployment architecture