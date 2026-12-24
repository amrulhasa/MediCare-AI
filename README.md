# MediCare AI — Smart Pharmacy Management System

A multi-pharmacy management platform designed to help pharmacy teams manage daily operations through a unified application. MediCare AI brings together pharmacy administration, medicine inventory, sales, purchasing, customer records, prescriptions, reporting, notifications, and a statistical demand-forecasting feature.

> **Project type:** Individual software engineering practicum  
> **Status:** Under active development  
> **Architecture:** Backend-first modular monolith with a shared PostgreSQL database and pharmacy-level tenant isolation

## Overview

Pharmacies handle connected workflows: medicines are purchased and stocked, sales affect inventory, prescriptions need to be retained, and owners need reliable operational reports. MediCare AI is being developed to bring these workflows into one system while supporting multiple pharmacies on a shared application.

The backend is responsible for authentication, authorization, tenant scoping, validation, and business rules. The React frontend communicates with it through REST APIs; it does not connect directly to the database.

## Core Capabilities

| Area | What it supports |
| --- | --- |
| Pharmacy management | Pharmacy registration and approval-oriented onboarding |
| User and access management | JWT authentication and role-based access control |
| Medicine and inventory | Medicine records and batch-oriented stock management |
| Sales | Sales processing, invoice records, and stock-aware workflows |
| Purchases | Purchase management and inventory intake |
| Customers | Customer records, archive, and restore workflows |
| Suppliers | Supplier management |
| Prescriptions | Prescription records, image handling, controlled edits, and revision history |
| Reports | Sales, purchase, stock, profit, and related reporting views |
| Notifications | Notification generation for relevant pharmacy conditions |
| AI engine | Demand forecasting using a three-month moving-average baseline |

### User roles

The application defines seven roles:

- Platform administrator
- Pharmacy owner
- Manager
- Pharmacist
- Cashier
- Inventory manager
- Accountant

Access is designed around each role's operational responsibilities. The backend enforces permissions; frontend visibility is not treated as a security boundary.

## Architecture

MediCare AI uses a modular monolith rather than splitting the application into independently deployed microservices.

```mermaid
flowchart TB
    U[Pharmacy team] --> FE[React + Vite frontend]
    FE -->|REST API / JWT| BE[Django + Django REST Framework]
    BE --> AUTH[Authentication and RBAC]
    BE --> TENANT[Pharmacy tenant scoping]
    BE --> MOD[Business modules]
    MOD --> DB[(PostgreSQL)]
    AUTH --> DB
    TENANT --> DB

    subgraph Modules
      M1[Accounts and Pharmacy]
      M2[Medicines and Inventory]
      M3[Sales and Purchases]
      M4[Customers and Suppliers]
      M5[Prescriptions]
      M6[Reports and Notifications]
      M7[AI Engine]
    end

    MOD --- M1
    MOD --- M2
    MOD --- M3
    MOD --- M4
    MOD --- M5
    MOD --- M6
    MOD --- M7
```

### Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React 19, Vite, React Router, Tailwind CSS, Recharts, Lucide |
| Backend | Python, Django 6.1.3, Django REST Framework |
| Database | PostgreSQL |
| Authentication | Django REST Framework Simple JWT |
| API integration | REST APIs, Fetch API |
| AI integration | Statistical demand forecasting; Gemini integration is configured in the backend |

## AI Demand Forecasting

The current demand-prediction implementation uses a **three-month moving average** calculated from historical sales data. It provides a transparent statistical baseline for estimating medicine demand.

This is **not a trained machine-learning or deep-learning model**. Evaluating ML/DL approaches against the current baseline is a future improvement direction.

## Engineering Considerations

Some of the main engineering concerns addressed during development include:

- **Tenant isolation:** pharmacy-scoped backend querysets and permission checks help prevent cross-pharmacy data access.
- **Role-based authorization:** access is enforced by backend permissions for the seven application roles.
- **Inventory workflows:** sales and purchase operations are connected to medicine and batch-level stock records.
- **Prescription integrity:** image validation, controlled editing, and revision history support safer record management.
- **Reporting access:** report endpoints apply role-specific access rules.
- **Authentication lifecycle:** JWT access and refresh tokens are used for authenticated API requests.

## Testing and Validation

The following are development milestones from previous test runs, not a claim of production certification:

| Area | Recorded result |
| --- | ---: |
| Backend test suite | 486 / 486 passed |
| Customer module | 32 / 32 passed |
| Prescription module | 50 tests passed |
| Frontend | Production build completed successfully |

Test results can change as the project evolves. Run the test suite locally to verify the current checkout.

## Getting Started

### Prerequisites

- Python version compatible with Django 6.1.3
- Node.js and npm
- PostgreSQL
- Git

### 1. Clone the repository

```bash
git clone https://github.com/amrulhasa/MediCare-AI.git
cd MediCare-AI
```

### 2. Configure the backend

Create and activate a virtual environment:

**Windows PowerShell**

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
cd backend
python -m venv venv
source venv/bin/activate
```

Install the backend packages:

```bash
python -m pip install --upgrade pip
pip install "Django==6.1.3" djangorestframework djangorestframework-simplejwt django-cors-headers "psycopg[binary]" Pillow google-genai
```

Create a PostgreSQL database (the default database name is `medicare_ai`). Then create a file named `.env` inside the `backend/` directory:

```dotenv
DJANGO_SECRET_KEY=replace-with-a-long-random-secret
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=medicare_ai
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_HOST=localhost
DB_PORT=5432

FRONTEND_URL=http://localhost:5173

# Optional: required for configured Gemini-powered functionality
GEMINI_API_KEY=

# Optional: configure these if using SMTP email delivery
EMAIL_HOST=
EMAIL_PORT=587
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=noreply@medicareai.local
```

Generate a Django secret key instead of using the example value:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Do not commit your real `.env` file or expose API keys, database passwords, or secret keys.

Apply migrations and start the backend:

```bash
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

The backend development server will be available at:

`http://127.0.0.1:8000/`

### 3. Configure and run the frontend

Open a second terminal from the repository root:

```bash
cd frontend
npm install
```

The frontend defaults to `http://127.0.0.1:8000` for its API. To override it, create `frontend/.env`:

```dotenv
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the Vite development server:

```bash
npm run dev
```

The frontend will be available at the local URL printed by Vite (typically `http://localhost:5173`).

### 4. Run checks

Backend tests:

```bash
cd backend
python manage.py test
```

Frontend production build:

```bash
cd frontend
npm run build
```

Frontend lint:

```bash
npm run lint
```

## Repository Structure

```text
MediCare-AI/
├── backend/
│   ├── accounts/
│   ├── ai_engine/
│   ├── config/
│   ├── customers/
│   ├── dashboard/
│   ├── medicines/
│   ├── notifications/
│   ├── pharmacy/
│   ├── prescriptions/
│   ├── purchases/
│   ├── reports/
│   ├── sales/
│   ├── suppliers/
│   └── manage.py
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── config/
│   │   ├── context/
│   │   ├── dashboards/
│   │   └── pages/
│   ├── package.json
│   └── vite.config.js
└── .gitignore
```

## Current Scope and Future Work

MediCare AI is an evolving practicum project. Current work focuses on the core pharmacy workflows, access control, tenant isolation, and statistical demand forecasting.

Potential next steps include:

- Build and evaluate ML-based demand forecasting models against the moving-average baseline.
- Improve forecasting with better historical data coverage and time-based validation.
- Expand automated testing and deployment documentation.
- Review production configuration, monitoring, and operational security before any production deployment.

## Contributing

This repository currently documents an individual practicum project. For suggestions or technical feedback, please open a GitHub issue describing the proposed change.

## Author

**Md. Amrul Hasan Sakib**  
Computer Science and Engineering  
GitHub: [@amrulhasa](https://github.com/amrulhasa)

---

If you explore the project, feedback on its architecture, tenant-isolation approach, and forecasting roadmap is welcome.
