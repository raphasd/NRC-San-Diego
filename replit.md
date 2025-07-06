# Pizza Restaurant Management System

## Overview

This is a comprehensive Pizza Restaurant Management System built with Flask, designed to handle all aspects of restaurant operations including inventory management, recipe control, sales tracking, customer management, and financial reporting. The system features role-based access control with admin and regular user permissions.

## System Architecture

The application follows a modular Flask architecture with blueprints for different functional areas:

- **Backend**: Flask web framework with SQLAlchemy ORM
- **Database**: SQLite (development) with PostgreSQL support (production)
- **Frontend**: Bootstrap-based responsive UI with Chart.js for data visualization
- **Authentication**: Flask-Login with role-based access control
- **Forms**: WTForms with CSRF protection

## Key Components

### 1. Authentication & Authorization
- User registration/login system with Flask-Login
- Role-based access control (Admin vs Regular users)
- CSRF protection with Flask-WTF
- Admin-only sections for sensitive operations

### 2. Inventory Management
- Category-based inventory organization
- Stock level tracking with low-stock alerts
- Cost per unit tracking for financial analysis
- Par level management for reorder points

### 3. Recipe Management
- Recipe creation with ingredient lists
- Cost calculation based on ingredient quantities
- Recipe editing and deletion capabilities
- Ingredient usage tracking

### 4. Sales Management
- Point-of-sale functionality
- Customer association with sales
- Product-based sales with quantities
- Delivery region management with fees
- Receipt generation and printing

### 5. Customer Management
- Customer database with contact information
- Address and delivery region tracking
- Sales history per customer
- Birthday tracking for marketing

### 6. Financial Tracking
- Sales revenue tracking
- Expense management
- Profit/loss reporting
- Date-range filtering for financial reports

### 7. Waste Control
- Waste logging with reasons
- Cost impact tracking
- Waste analysis and reporting

### 8. Reporting System
- Dashboard with key metrics
- Sales reports with charts
- Inventory valuation reports
- Waste analysis reports
- Profit/loss statements

### 9. WhatsApp Bot Integration
- Autonomous order processing via WhatsApp
- Natural conversation flow for order collection
- Automatic client registration and management
- Real-time product menu display
- Delivery region selection with fees
- Payment method handling
- Order confirmation and receipt generation
- Integration with existing sales system

## Data Flow

1. **User Authentication**: Users log in and are redirected based on their role
2. **Inventory Flow**: Items are added to inventory → Used in recipes → Tracked for waste
3. **Sales Flow**: Customers place orders → Products are sold → Revenue is tracked
4. **Reporting Flow**: All transactions feed into dashboard and detailed reports

## External Dependencies

- **Flask**: Web framework and extensions (SQLAlchemy, Login, WTF)
- **Bootstrap**: Frontend CSS framework for responsive design
- **Chart.js**: JavaScript charting library for data visualization
- **Font Awesome**: Icon library for UI elements
- **Gunicorn**: WSGI HTTP Server for production deployment
- **PostgreSQL**: Production database (psycopg2-binary driver)

## Deployment Strategy

- **Development**: SQLite database with Flask development server
- **Production**: PostgreSQL database with Gunicorn WSGI server
- **Hosting**: Configured for Replit deployment with autoscale
- **Environment**: Python 3.11 with Nix package management
- **Process**: Gunicorn serves the Flask app on port 5000

### Configuration Files
- `.replit`: Replit configuration for deployment and development
- `pyproject.toml`: Python dependencies and project metadata
- `main.py`: Application entry point for production

### Database Models
- Users with role-based permissions
- Inventory items with categories and stock tracking
- Recipes with ingredient relationships
- Sales with customer and product associations
- Delivery regions with fee structures
- Financial tracking for expenses and revenue

The system is designed for scalability and maintainability, with clear separation of concerns and comprehensive error handling throughout.

## Changelog
- July 6, 2025: Added autonomous WhatsApp Bot integration for automatic order processing
- June 15, 2025: Initial setup

## User Preferences

Preferred communication style: Simple, everyday language.