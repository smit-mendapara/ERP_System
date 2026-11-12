# K–12 School ERP System

A modular, scalable, and secure School Enterprise Resource Planning (ERP) system designed for a single educational institution supporting the complete K–12 education lifecycle (Kindergarten through Class 12).

## Tech Stack

- **Backend**: Python 3.13+, Django 6.1+, Django REST Framework, PostgreSQL 18+
- **Frontend**: React 19+, Vite, Tailwind CSS, TanStack Query, React Router, Axios, React Hook Form, Zod, Recharts
- **Architecture**: Modular Monolith

## Repository Structure

```text
ERP_System/
├── backend/
│   ├── apps/               # Domain-oriented Django applications
│   ├── config/             # Project settings, URLs, WSGI/ASGI
│   │   └── settings/       # base.py, development.py, production.py
│   ├── requirements/       # base.txt, development.txt, production.txt
│   ├── manage.py
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── app/            # App entry, router & providers
│   │   ├── components/     # UI, layouts, feedback
│   │   ├── features/       # Business domain slices
│   │   └── services/       # Centralized API client & HTTP interceptors
│   ├── package.json
│   └── vite.config.js
└── docs/                   # System design, SRS, architecture, and roadmap
```

## Quick Start (Development)

### Backend

1. Navigate to `backend`:
   ```powershell
   cd backend
   .\.venv\Scripts\Activate.ps1
   ```
2. Copy environment file and configure credentials:
   ```powershell
   cp .env.example .env
   ```
3. Run Django development server:
   ```powershell
   python manage.py runserver
   ```

### Frontend

1. Navigate to `frontend`:
   ```powershell
   cd frontend
   npm install
   ```
2. Run Vite development server:
   ```powershell
   npm run dev
   ```
3. Run frontend production build:
   ```powershell
   npm run build
   ```

## Running Tests

### Backend Tests
From the `backend` directory:
```powershell
# Run with pytest:
.\.venv\Scripts\pytest.exe

# Or with manage.py:
python manage.py test
```

## Documentation

Full architectural and design specifications are maintained in the [`docs/`](./docs/) directory.

