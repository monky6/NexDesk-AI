# NexDesk AI – AI-Powered IT Helpdesk & Support Management System

NexDesk AI is a full-stack IT Helpdesk web application where employees get instant AI-powered troubleshooting for common technical issues and seamlessly escalate unresolved problems into tracked support tickets managed by IT administrators.

Built specifically to be **clean, practical, easy to explain in technical interviews, and production-deployable**.

---

## Architecture (3-Layer)

```
┌────────────────────────┐      HTTPS / REST + JWT      ┌────────────────────────┐
│   React.js Frontend    │ ◄──────────────────────────► │    FastAPI Backend     │
│ Vite + Tailwind + Axios│                              │  Pydantic + SQLAlchemy │
└────────────────────────┘                              └───────────┬────────────┘
                                                                    │
                                                  ┌─────────────────┴─────────────────┐
                                                  ▼                                   ▼
                                       ┌────────────────────┐              ┌────────────────────┐
                                       │ PostgreSQL (Neon)  │              │  Groq API (Llama)  │
                                       │ + Alembic          │              │ + Offline Fallback │
                                       └────────────────────┘              └────────────────────┘
```

### Key Features
- **Authentication & RBAC**: Register, Login, bcrypt password hashing, JWT Bearer auth, and strict `employee` vs `admin` access control.
- **AI IT Helpdesk Chatbot**: Multi-turn chat persisted in database, Groq Llama integration (`llama-3.3-70b-versatile`), graceful offline troubleshooting guide for 7 IT categories when no API key is configured, and **one-click escalation to support ticket** with pre-filled title, category, priority, and transcript summary.
- **Ticket Management**: Human-friendly ticket IDs (`NXD-1001`), search & multi-filter (status, category, priority), comment timeline, admin-only internal notes, resolution notes, and delete support.
- **Admin Console**: Organization KPI cards, resolution rate, Tickets by Category / Priority visual breakdowns, inline ticket status management, and Users directory with ticket volume stats.
- **Testing & Docs**: Automated Pytest suite with isolated in-memory database, Swagger UI at `/docs`, Postman v2.1 collection, and [INTERVIEW_GUIDE.md](./INTERVIEW_GUIDE.md).

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| Frontend | React.js, Vite, JavaScript ES6+, Tailwind CSS, React Router DOM, Axios, Lucide React |
| Backend | Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, PyJWT, bcrypt, httpx |
| Database | PostgreSQL (Neon in prod; SQLite fallback locally), Alembic migrations |
| AI | Groq API (`llama-3.3-70b-versatile` configurable via `GROQ_MODEL`) |
| Testing | Pytest, FastAPI TestClient, Postman |
| Deployment | GitHub, Vercel (frontend), Render (backend), Neon (PostgreSQL) |

---

## Demo Credentials (after running `python -m app.seed`)

| Role | Email | Password |
| --- | --- | --- |
| IT Admin | `admin@nexdesk.ai` | `Admin@123` |
| Employee | `employee@nexdesk.ai` | `Employee@123` |
| Employee | `ananya@nexdesk.ai` | `Employee@123` |

---

## Local Setup

### 1. Backend Setup (`FastAPI`)

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Install dependencies:
pip install -r requirements.txt

# Copy environment variables:
copy .env.example .env
# (Optional) Add your free Groq API key from https://console.groq.com/keys
# If left empty, NexDesk AI automatically uses its built-in offline IT troubleshooting guide!

# Apply database migration & seed sample data:
alembic upgrade head
python -m app.seed

# Start FastAPI server:
uvicorn app.main:app --reload
```

Backend runs at:
- API: `http://127.0.0.1:8000`
- Interactive Swagger Docs: `http://127.0.0.1:8000/docs`

### 2. Frontend Setup (`React + Vite`)

> Requires **Node.js 18+ LTS** (`https://nodejs.org`).

```bash
cd frontend
npm install
copy .env.example .env
npm run dev
```

Frontend runs at `http://localhost:5173` (API requests proxy to `http://127.0.0.1:8000`).

### 3. Running Tests

```bash
cd backend
pytest -v
```

---

## Deployment Guide (Free Tier)

### Step 1: Database — Neon PostgreSQL
1. Create a free account at [neon.tech](https://neon.tech) and create a project named `nexdesk-ai`.
2. Copy the **Connection String** (starts with `postgresql://...sslmode=require`).

### Step 2: Backend — Render
1. Push this repository to GitHub.
2. In [render.com](https://render.com), click **New → Blueprint** and select this repo (it reads `render.yaml`), **OR** create a **Web Service** with:
   - Root Directory: `backend`
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `alembic upgrade head && python -m app.seed && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. Set Environment Variables in Render:
   - `DATABASE_URL` = your Neon PostgreSQL URL
   - `GROQ_API_KEY` = your Groq API key
   - `GROQ_MODEL` = `llama-3.3-70b-versatile`
   - `CORS_ORIGINS` = your Vercel frontend URL (e.g., `https://nexdesk-ai.vercel.app`)

### Step 3: Frontend — Vercel
1. In [vercel.com](https://vercel.com), import your GitHub repository.
2. Configure:
   - Root Directory: `frontend`
   - Framework Preset: `Vite`
   - Build Command: `npm run build`
   - Output Directory: `dist`
3. Add Environment Variable:
   - `VITE_API_BASE_URL` = your Render backend URL (e.g., `https://nexdesk-ai-backend.onrender.com`)
4. Deploy! (`frontend/vercel.json` handles React Router SPA refreshes automatically.)

---

## API Overview

| Method | Endpoint | Access | Description |
| --- | --- | --- | --- |
| `GET` | `/api/health` | Public | Health check & AI provider status |
| `POST` | `/api/auth/register` | Public | Register employee & return JWT |
| `POST` | `/api/auth/login` | Public | Authenticate & return JWT |
| `GET` | `/api/auth/me` | Auth | Current user profile |
| `GET` | `/api/auth/dashboard` | Auth | Employee KPIs & recent tickets |
| `POST` | `/api/chat/message` | Auth | Send prompt to Groq AI chatbot |
| `GET` | `/api/chat/sessions` | Auth | List user's chat sessions |
| `GET` | `/api/chat/sessions/{id}` | Owner/Admin | Load chat message history |
| `DELETE` | `/api/chat/sessions/{id}` | Owner/Admin | Delete chat session |
| `GET` | `/api/tickets` | Auth | List tickets (filtered; RBAC scoped) |
| `POST` | `/api/tickets` | Auth | Create ticket (optionally from chat) |
| `GET` | `/api/tickets/{id}` | Owner/Admin | Ticket detail + visible comments |
| `PATCH` | `/api/tickets/{id}` | Owner/Admin | Update ticket status/priority/notes |
| `DELETE` | `/api/tickets/{id}` | Owner/Admin | Delete ticket |
| `POST` | `/api/tickets/{id}/comments` | Owner/Admin | Add comment (or internal IT note) |
| `GET` | `/api/admin/dashboard` | Admin | Helpdesk analytics & breakdowns |
| `GET` | `/api/admin/users` | Admin | Users list with ticket counts |

---

## Resume Bullet Points (Ready to Customize)
- Built **NexDesk AI**, a full-stack IT Helpdesk & Support Management System using **React.js, Tailwind CSS, FastAPI, PostgreSQL, and Groq Llama API**, reducing manual L1 troubleshooting via an AI assistant with one-click ticket escalation.
- Implemented **JWT authentication, bcrypt password hashing, and Role-Based Access Control (RBAC)** separating employee and admin workflows with internal IT notes and real-time analytics.
- Designed relational schemas with **SQLAlchemy ORM & Alembic migrations**, added automated **Pytest** API tests, and configured deployment across **Vercel, Render, and Neon PostgreSQL**.
