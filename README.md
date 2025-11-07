# Adaptus – Adaptive Learning Assistant

Adaptus combines a FastAPI backend with a lightweight frontend to deliver personalised lessons. Learners provide feedback, we store their preferences in MemMachine, and future lessons adapt automatically (code examples, visual resources, concise bullets, etc.).

## Key Features

- **Adaptive tutoring** driven by `agent_server.py`
- **Preference memory** persisted via the MemMachine backend (`MEMORY_BACKEND_URL`)
- **Provider routing** for OpenAI, Anthropic, or Google responses
- **Modern frontend** (`index.html`, `dashboard.html`) with chat history bubbles and provider picker
- **Local session auth** for quick demos (stored in `localStorage` / `sessionStorage`)

## Prerequisites

- Python 3.10+ (virtualenv recommended)
- Access to a running MemMachine instance (default: `http://localhost:8080`)
- API keys set as environment variables if you plan to use hosted LLMs:
  - `OPENAI_API_KEY`
  - `ANTHROPIC_API_KEY`
  - `GOOGLE_API_KEY`

## Backend Setup

```bash
cd /Users/alig/Desktop/my_lms_agent
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt   # create this file if needed

# Optional: point to a non-local MemMachine instance
export MEMORY_BACKEND_URL="http://your-memmachine-host:8080"

uvicorn agent_server:app --reload --port 8000
```

Keep this terminal open; it will log memory search/store activity along with LLM calls.

## Frontend Setup

Serve the static files from the project root in a second terminal:

```bash
cd /Users/alig/Desktop/my_lms_agent
python -m http.server 5500
```

Now open `http://localhost:5500/index.html` in your browser.

### First-Time Demo Flow

1. Sign up (or use a previously stored account) on the landing page.
2. When redirected to `dashboard.html`, click **New Chat**.
3. Ask for a lesson: “Teach me about Python dictionaries.”
4. Give stylistic feedback: “Too much text. Give me more code.”
5. Ask again: “Teach me dictionaries again.”
6. The lesson should now follow your saved preference; check backend logs for the stored `learning_preference`.

### Provider Selection

Use the dropdown in the top-right of the dashboard to switch between `openai`, `anthropic`, and `google`. The choice persists in `localStorage`. Ensure the corresponding API key is set before calling that provider.

## Troubleshooting

- **Memory not updating:** confirm MemMachine is reachable (`MEMORY_BACKEND_URL`) and check `/debug/memories/{user_id}`.
- **CORS errors:** we allow all origins by default inside `agent_server.py`; adjust `allow_origins` as needed for production.
- **Frontend still hitting mock responses:** ensure you refreshed after pulling latest `dashboard.js` and cleared old caches.
- **Custom backend host/port:** in the browser console run `localStorage.setItem('apiBaseUrl', 'http://<host>:<port>')` and refresh.

## Role-Based Documentation

- **Architecture & integration** – `docs/architecture.md`
- **Human-centered design summary** – `docs/hcd_summary.md`
- **Memory schema & evaluation plan** – `docs/data_science.md`

## Project Structure

- `agent_server.py` – FastAPI app, memory helpers, routing LLM calls
- `lesson_brain.py`, `feedback_brain.py`, `router_brain.py` – prompt constructors
- `index.html`, `script.js`, `styles.css` – 3D login/sign-up experience
- `dashboard.html`, `dashboard.js`, `dashboard.css` – chat UI consuming the `/learn` endpoint