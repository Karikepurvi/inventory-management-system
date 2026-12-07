# Inventory Management System

A backend-driven Inventory and Order Management System built with **Python, FastAPI, and PostgreSQL**. The application helps businesses manage products, inventory, orders, customers, suppliers, purchase orders, returns, and business reports through REST APIs.

## Features

### 1. Authentication and Authorization
- User registration and login
- JWT-based authentication
- Argon2 password hashing
- Role-Based Access Control (RBAC)
- Admin and Staff roles
- Protected API endpoints

### 2. Product Management
- Create, view, update, and delete products
- Search products
- Pagination
- Duplicate SKU validation

### 3. Inventory Management
- Stock-in and stock-out operations
- Real-time stock quantity updates
- Inventory movement history
- Insufficient-stock validation
- Low-stock notifications

### 4. Order Management
- Create orders with multiple products
- Automatic stock deduction
- Order status management
- Order cancellation with stock restoration

### 5. Customer Management
- Create, view, update, and delete customers
- Search and pagination
- Duplicate email validation

### 6. Supplier Management
- Supplier CRUD operations
- Search and pagination
- Duplicate email validation

### 7. Purchase Order Management
- Create purchase orders
- Approve or cancel purchase orders
- Receive approved purchase orders
- Automatic inventory updates upon receiving stock

### 8. Returns Management
- Create customer return requests
- Validate return quantities
- Admin approval and rejection
- Restore stock when returns are approved

### 9. Reports and Analytics
- Dashboard summary
- Inventory valuation
- Low-stock report
- Sales report
- Purchase report

### 10. Additional Features
- Audit logging
- Notifications
- Automated tests
- API documentation through Swagger UI

## System Architecture

```mermaid
flowchart TD
    A[Client / Swagger UI] --> B[FastAPI Application]

    B --> C[Authentication & JWT]
    C --> D[Role-Based Access Control]

    D --> E[API Modules]

    E --> F[Products]
    E --> G[Inventory]
    E --> H[Orders]
    E --> I[Customers & Suppliers]
    E --> J[Purchase Orders]
    E --> K[Returns]
    E --> L[Reports]
    E --> M[Audit Logs & Notifications]

    F --> N[SQLAlchemy ORM]
    G --> N
    H --> N
    I --> N
    J --> N
    K --> N
    L --> N
    M --> N

    N --> O[(PostgreSQL Database)]
```

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | REST API development |
| PostgreSQL | Relational database |
| SQLAlchemy | ORM and database operations |
| Alembic | Database migrations |
| Pydantic | Request and response validation |
| JWT | Authentication |
| Argon2 | Password hashing |
| Pytest | Automated testing |
| Uvicorn | ASGI server |
| Docker Compose | Database environment |

## Project Structure

```text
inventory-management/
│
├── backend/
│   ├── app/
│   │   ├── modules/
│   │   │   ├── users/
│   │   │   ├── products/
│   │   │   ├── inventory/
│   │   │   ├── orders/
│   │   │   ├── customers/
│   │   │   ├── suppliers/
│   │   │   ├── purchase_orders/
│   │   │   ├── returns/
│   │   │   ├── reports/
│   │   │   ├── audit/
│   │   │   └── notifications/
│   │   │
│   │   ├── tests/
│   │   ├── database/
│   │   └── main.py
│   │
│   ├── migrations/
│   ├── alembic.ini
│   ├── docker-compose.yml
│   ├── requirements.txt
│   └── .env
│
└── README.md
```

## Installation and Setup

### Prerequisites

- Python 3.11 or later (use a version compatible with the pinned dependencies)
- PostgreSQL
- Docker Desktop and Docker Compose
- Git

### 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd inventory-management
```

### 2. Create and Activate Virtual Environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file inside the backend directory.

Configure the following variables using your own local database credentials:

```env
DATABASE_URL=postgresql+psycopg2://<username>:<password>@localhost:5432/<database_name>

TEST_DATABASE_URL=postgresql+psycopg2://<username>:<password>@localhost:5432/inventory_test_db

SECRET_KEY=<your_secure_random_secret>
```

**Important:** Never commit `.env`, database passwords, JWT secrets, or other credentials to GitHub.

### 5. Start PostgreSQL

If using the project's Docker Compose configuration:

```bash
docker compose up -d
```

### 6. Apply Database Migrations

```bash
alembic upgrade head
```

### 7. Start the FastAPI Server

```bash
uvicorn app.main:app --reload
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

## API Documentation

FastAPI provides interactive Swagger documentation.

Open:

```text
http://127.0.0.1:8000/docs
```

Use Swagger UI to register, log in, authorize requests, and test the API endpoints.

## Main API Modules

| Module | Base endpoint |
|---|---|
| Authentication | `/api/auth/` |
| Products | `/api/products/` |
| Inventory | `/api/inventory/` |
| Orders | `/api/orders/` |
| Customers | `/api/customers/` |
| Suppliers | `/api/suppliers/` |
| Purchase Orders | `/api/purchase-orders/` |
| Returns | `/api/returns/` |
| Reports | `/api/reports/` |
| Audit Logs | `/api/audit/` |
| Notifications | `/api/notifications/` |

Refer to Swagger UI for individual operations, request schemas, and response formats.

## Role-Based Access Control

The application supports two roles:

| Feature | Admin | Staff |
|---|---|---|
| Authentication | Yes | Yes |
| View products | Yes | Yes |
| Manage products | Yes | Yes |
| Adjust inventory | Yes | Restricted |
| Create orders | Yes | Yes |
| Manage customers and suppliers | Yes | Restricted |
| Manage purchase orders | Yes | Restricted |
| Approve returns | Yes | Restricted |
| Access reports | Yes | Restricted |
| Access audit logs | Yes | Restricted |

Access restrictions are enforced by backend authorization checks.

## Running Automated Tests

Run tests from the backend directory:

```bash
python -m pytest -v
```

Run tests with coverage:

```bash
python -m pytest --cov=app.modules --cov-report=term-missing
```

The test suite covers authentication, authorization, CRUD operations, inventory movements, order workflows, purchase orders, returns, reporting, audit logs, and notifications.

**Test database safety:** Automated tests must run against the separate `inventory_test_db` database. The test configuration includes a database-name safety check to prevent accidental execution against another database.

## Security Considerations

- Passwords are hashed using Argon2.
- Authentication uses JWT access tokens.
- Access tokens expire after 30 minutes.
- Protected endpoints require authentication.
- Admin-only operations use role-based authorization.
- Environment secrets are stored outside source code.
- Database transactions protect important inventory and order operations.

## Future Enhancements

- React.js frontend with Tailwind CSS
- Improved dashboard visualizations
- Cloud deployment
- CI/CD pipeline
- Production logging and monitoring

## Author

Developed as a hands-on software module development project using Python, FastAPI, PostgreSQL, and modern backend engineering practices.
