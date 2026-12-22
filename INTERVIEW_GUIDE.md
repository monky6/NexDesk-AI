# NexDesk AI – Capgemini Technical Interview Guide

This guide connects every key software engineering concept in **NexDesk AI** to simple, confident answers you can give during fresher interviews.

---

## 1. 60-Second Project Pitch
> "I built **NexDesk AI**, a full-stack IT Helpdesk & Support Management System. Employees often contact IT teams repeatedly for common problems like Wi-Fi drops, VPN errors, Outlook sync issues, or slow laptops. My app provides an AI troubleshooting chatbot powered by Groq's Llama model so employees can solve routine issues immediately. If the issue persists, they can escalate that conversation into a tracked support ticket in one click. Admins get a role-protected dashboard with category/priority analytics, status updates, and internal notes. I built the frontend with React, Vite, Tailwind CSS, and Axios, the backend with FastAPI, Pydantic, and SQLAlchemy, PostgreSQL with Alembic migrations, and tested the APIs with Pytest and Postman."

---

## 2. Database Design & SQL Questions
- **What tables do you have?**
  `users`, `tickets`, `ticket_comments`, `chat_sessions`, and `chat_messages`.
- **Explain the relationships:**
  - One `User` creates many `Tickets` (`1:N` via `tickets.user_id`).
  - One `User` (admin) can be assigned many `Tickets` (`1:N` via `tickets.assigned_to_id`).
  - One `Ticket` has many `TicketComments` (`1:N`, cascade delete).
  - One `User` has many `ChatSessions`, and each session has many `ChatMessages`.
  - A `Ticket` optionally links back to the `ChatSession` it was escalated from (`chat_session_id`).
- **Why use Alembic instead of `Base.metadata.create_all()`?**
  `create_all()` only creates missing tables — it won't safely alter existing columns in production. Alembic tracks versioned migrations (`0001_initial_schema.py`) so schema changes in PostgreSQL are repeatable and reversible.
- **Why add `index=True` on `email`, `ticket_number`, `status`, `category`, `priority`?**
  These columns are used frequently in `WHERE` clauses (login lookup, ticket filtering, search), so indexes speed up reads significantly.

---

## 3. Authentication & Security Questions
- **Difference between Authentication and Authorization?**
  - *Authentication* verifies **who you are** (`get_current_user` validates the JWT Bearer token).
  - *Authorization* verifies **what you are allowed to do** (`require_admin` checks `role == "admin"`, and ticket routes check ownership `ticket.user_id == current_user.id`).
- **How are passwords stored?**
  Never in plain text! I use **bcrypt** (`backend/app/security.py`), which adds a unique random salt per password and runs a deliberately slow one-way hash to protect against brute-force and rainbow-table attacks.
- **Why did you use JWT?**
  JWT (JSON Web Token) is stateless: after login, the server signs a token containing `sub` (user ID), `role`, and `exp` using `SECRET_KEY`. Axios automatically attaches `Authorization: Bearer <token>` on every API call.
- **Why is `role="employee"` hardcoded on `/api/auth/register`?**
  To prevent privilege escalation attacks — a malicious client cannot send `"role": "admin"` in the signup JSON body to become an admin.
- **How do you prevent leaking sensitive fields?**
  Pydantic response models (`UserResponse`) explicitly list safe fields and omit `password_hash`. Internal IT notes (`is_internal=True`) are filtered out on the backend before sending ticket details to employees.

---

## 4. FastAPI & REST API Questions
- **How do you choose HTTP status codes?**
  - `200 OK` – successful GET / login / PATCH
  - `201 Created` – successful register / ticket / comment creation
  - `204 No Content` – successful DELETE
  - `400 Bad Request` – invalid referenced resource
  - `401 Unauthorized` – missing, invalid, or expired JWT
  - `403 Forbidden` – authenticated, but insufficient permissions (e.g., employee opening `/api/admin/dashboard`)
  - `404 Not Found` – ticket or chat session does not exist
  - `409 Conflict` – duplicate email on registration
  - `422 Unprocessable Entity` – automatic Pydantic validation failure
- **Why use Pydantic?**
  It validates incoming JSON types, lengths, emails, and allowed enum values (`Literal[...]`) before business logic runs, and serializes outgoing data cleanly with auto-generated OpenAPI/Swagger docs at `/docs`.
- **Why use CORS middleware?**
  In production, Vercel (`https://...vercel.app`) and Render (`https://...onrender.com`) are different origins. Browsers block cross-origin API calls unless the backend explicitly allows the frontend origin via CORS headers.

---

## 5. AI Integration Questions
- **How does your Groq AI chatbot work?**
  When an employee sends a message, the backend persists it, loads the recent conversation history (last 10 messages) for context, and calls Groq's Chat Completions REST endpoint (`llama-3.3-70b-versatile`) with a focused IT helpdesk system prompt via `httpx`.
- **What happens if the Groq API fails or the API key is missing?**
  Instead of crashing with a 500 error, `ai_service.py` catches HTTP/format errors and falls back gracefully to a structured offline troubleshooting guide covering all 7 IT categories. The UI clearly labels whether the answer came from `Groq Llama AI` or `Offline Helpdesk Guide`.
- **How does chat-to-ticket escalation work?**
  The system prompt instructs the LLM to append a structured marker (`[[ESCALATE: category=... | priority=... | title=...]]`) when human IT support is needed. The backend strips that hidden tag with regex, saves the metadata on `chat_messages`, and the React UI displays a one-click **"Create Support Ticket"** card that pre-fills the ticket modal.

---

## 6. Testing Questions
- **How do you test without polluting your real database?**
  In `backend/tests/conftest.py`, I use FastAPI's `app.dependency_overrides[get_db]` to inject a fresh in-memory SQLite database (`sqlite:///:memory:`) for every test function.
- **What did you test?**
  - Auth flow (register, duplicate email 409, login, wrong password 401, protected `/me` 401)
  - Ticket CRUD, employee isolation (403 on another user's ticket), internal comment filtering, search/status filtering
  - Chat persistence, escalation detection, and regex metadata parsing
  - Admin RBAC (403 for employee, 200 analytics breakdown for admin)
