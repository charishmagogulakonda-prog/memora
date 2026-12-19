# Memora — Phases 1–3

Memora currently has a React + Tailwind frontend, a FastAPI backend, a SQLite database for customer/conversation/message records, and Groq-powered support responses. The Groq secret stays in the backend environment and is never sent to the browser.

## Requirements

- Node.js and npm
- Python 3.10 or later

## Run the backend (PowerShell terminal 1)

Memora keeps its single Python virtual environment at the **project root** in `.venv`. From the project root, create it once and install the backend dependencies into it:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

To start the API, change into `backend` so Python can import the `app` package, then use the same root environment's Python executable:

```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8001
```

The API uses port `8001`. On first startup, SQLAlchemy creates the SQLite file at `backend/data/memora.sqlite3`. Open `http://127.0.0.1:8001/api/v1/health` for the health response, or `http://127.0.0.1:8001/docs` for interactive API documentation.

## Configure Groq (required for live AI replies)

1. Create a Groq API key in your Groq account.
2. Open `backend/.env` and paste the key after `GROQ_API_KEY=`. This file is ignored by Git. Never put the key in `frontend/.env`, React code, screenshots, or commits.
3. Keep `GROQ_MODEL=openai/gpt-oss-20b` unless you want to configure another model currently enabled for your Groq account. The timeout defaults to 30 seconds.
4. Restart the backend after editing the environment file; configuration is loaded at process startup.

`backend/.env.example` contains variable names and a placeholder only. It is safe to commit; `backend/.env` is not.

To make a small live request and verify the key/model before using the UI, open a terminal in `backend` and run:

```powershell
..\.venv\Scripts\python.exe -m app.check_groq
```

## Run the frontend (PowerShell terminal 2)

From the project root:

```powershell
cd frontend
npm install
npm run dev
```

Open the local address printed by Vite (usually `http://localhost:5173`). The API status should show as connected. Register or select a customer, start a conversation, and send a message. Memora saves your message, sends recent conversation history to Groq, saves Groq's reply as an assistant message, and displays both. If Groq is unavailable, the customer message is still kept in SQLite and the UI shows an error. The frontend reads the API base address from `VITE_API_BASE_URL` in `frontend/.env`; it defaults to `http://127.0.0.1:8001`. Restart Vite if changing this value.

## Test

1. Start the backend and frontend in separate terminals.
2. Visit the Vite page and confirm the API status is connected.
3. Confirm Groq access using the live connection check above.
4. Register or select a customer, start a conversation, and send a message. Confirm that both the customer message and AI reply appear.
5. Refresh the browser and confirm the conversation and both messages are restored from SQLite.
6. Visit `http://127.0.0.1:8001/api/v1/health` and confirm it returns `{"status":"ok","service":"memora-api"}`.
7. In a terminal opened in `backend`, run `..\.venv\Scripts\python.exe -m pytest tests`.
8. From the project root, run `npm run --prefix frontend build` for a production frontend build.

VS Code is configured to use `.venv\Scripts\python.exe` through `.vscode/settings.json`. The same interpreter is used to install dependencies, run the API, and run tests; do not create a second virtual environment under `backend`.

## Important files

- `backend/app/database.py` creates the SQLite engine and request-scoped SQLAlchemy sessions. SQLite foreign-key checks are enabled for each connection.
- `backend/app/models/` defines the customer, conversation, and message tables and their one-to-many relationships.
- `backend/app/schemas/` validates incoming request data and shapes API responses.
- `backend/app/routers/` contains the health, customer, conversation, message, and AI chat-turn endpoints.
- `backend/app/config.py` loads Groq configuration from the backend-only `.env` file.
- `backend/app/services/ai_service.py` calls the official Groq Python SDK, applies the support prompt and timeout, and converts provider failures into safe messages.
- `backend/app/check_groq.py` makes an optional small live request for verifying Groq key/model access.
- `backend/tests/test_ai_service.py` and `backend/tests/test_database_api.py` mock Groq so automated tests do not need a real key or make paid provider calls.
- `frontend/src/api/client.js` centralizes requests to FastAPI. `frontend/src/App.jsx` contains the registration, customer list, conversation, and AI chat interface.

## API routes

- `POST /api/v1/auth/register` — create an account and return a bearer session.
- `POST /api/v1/auth/login` — verify credentials and return a bearer session.
- `GET /api/v1/auth/me` — retrieve the current account; requires a bearer token.
- `POST /api/v1/auth/logout` — revoke the current session; requires a bearer token.
- `POST /api/v1/customers` — register a customer in the signed-in account; duplicate email returns `409`.
- `GET /api/v1/customers` — list the signed-in account's customers.
- `GET /api/v1/customers/{customer_id}` — retrieve one of the signed-in account's customers; missing or inaccessible IDs return `404`.
- `POST /api/v1/conversations` — start an open conversation for an owned customer.
- `GET /api/v1/customers/{customer_id}/conversations` — list an owned customer's conversations.
- `POST /api/v1/conversations/{conversation_id}/messages` — submit message content for an owned conversation; the backend stores it as `customer`, then generates and stores an assistant reply when Groq is available.
- `GET /api/v1/conversations/{conversation_id}/messages` — retrieve saved messages for an owned conversation in chronological order.

For a customer message, `POST /api/v1/conversations/{conversation_id}/messages` now returns `customer_message`, `assistant_message`, and `ai_error`. If Groq fails after the customer message is saved, the endpoint still returns the stored customer message with `assistant_message: null` and a user-friendly `ai_error`; the UI can show the issue without losing what the customer wrote.

## Authentication

The sign-in/create-account screen uses the backend's `/api/v1/auth/register` and `/api/v1/auth/login` endpoints. Passwords are stored as scrypt hashes, bearer sessions expire after seven days, and workspace customer/conversation endpoints are scoped to the signed-in account. The first account created adopts existing unassigned customer records. The frontend stores the bearer token in browser local storage and sends it with API requests. Sign out revokes the current session.

The database file and API are local-only. Hindsight, authentication, and memory features are not implemented; those remain for later phases. Keep all future provider secrets in backend-only environment configuration.

## Requirements reserved for later phases

- Use the official Python SDK `hindsight-client`, checking its current official documentation before implementing SDK calls.
- Configure Hindsight Cloud with backend-only `HINDSIGHT_BASE_URL` and `HINDSIGHT_API_KEY` variables, and use a separate memory bank for each customer.
- Recall that customer's memories before generating a personalized response; use Hindsight reflect for deeper insights and recurring-problem analysis.
- Handle memory-service errors without losing the chat and retry failed memory updates.
- Keep Groq credentials on the backend, add role-based authorization for administrative actions, and include a dashboard Memory Insights section for remembered facts, recurring complaints, and successful solutions.
