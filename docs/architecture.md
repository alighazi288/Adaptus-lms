# Adaptus Architecture

## Overview

Adaptus combines a FastAPI application, a MemMachine memory backend, and a browser-based UI to deliver adaptive lessons. The architecture is intentionally modular, allowing teams to swap learning models, memory strategies, or front-end experiences without rewriting the entire stack.

```
┌────────────────────┐        ┌──────────────────────┐
│ Browser Frontend   │        │ FastAPI Backend      │
│ (index/dashboard)  │◀──────▶│ agent_server.py      │
│ dashboard.js       │        │ lesson/feedback brains│
└────────────────────┘        └──────────┬───────────┘
                                         │
                                         ▼
                               ┌─────────────────────┐
                               │ MemMachine Backend  │
                               │ /v1/memories API    │
                               └─────────────────────┘
```

### Data Flow

1. **User action** – Learner types a request or feedback in the dashboard UI.
2. **API call** – `dashboard.js` sends a `POST /learn` request with `user_id`, `query`, and chosen provider.
3. **Memory lookup** – `agent_server.py` stores the latest user message, queries MemMachine for episodic history, profile facts, periodic summaries, and outstanding tasks, flattens responses, and prepares context strings.
4. **Routing** – `RouterBrain` decides whether to request new lesson content or extract feedback.
5. **LLM orchestration** – Depending on the route, the backend calls OpenAI/Anthropic/Google via `call_llm` and/or extracts a learning preference using `FeedbackBrain`.
6. **Memory update** – New agent messages, extracted preferences, periodic session summaries, and identified learner tasks are persisted via MemMachine (`message`, `profile_fact`, `periodic_summary`, `task_memory`).
7. **Response** – The backend returns the generated lesson or confirmation to the frontend, which renders it in the chat history.

## Components

### Frontend (CS/HCI)
- `index.html` & `script.js` – onboarding experience, demo-ready auth, session storage.
- `dashboard.html` & `dashboard.js` – chat interface, provider selection, local chat history.
- `dashboard.css` – 3D themed styling, message formatting.

### Backend (CS)
- `agent_server.py` – FastAPI app exposing `/learn`, memory helpers, LLM routing.
- `lesson_brain.py` – Lesson prompt template; adapts to decoded preference.
- `feedback_brain.py` – Extracts learning preference keywords.
- `router_brain.py` – Chooses lesson vs. feedback workflow.

### Memory Layer (DS/CS)
- MemMachine `/v1/memories` – Stores episodes (`message`, `profile_fact`, `periodic_summary`, `task_memory`).
- MemMachine `/v1/memories/search` – Retrieves episodic history, profile facts, periodic summaries, and tasks with filters and fallback semantic queries.
- Flattening utilities normalize nested arrays returned by MemMachine for consistent processing.

## Deployment Notes

- Environment variables:
  - `MEMORY_BACKEND_URL` for MemMachine endpoint.
  - `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY` for provider access.
- Ports: FastAPI defaults to `8000`, static server example uses `5500`, MemMachine defaults to `8080`.
- CORS is configured to allow all origins for demo purposes; tighten in production.

## Demo Checklist

- Start MemMachine and verify `/v1/memories` is reachable.
- Launch FastAPI (`uvicorn agent_server:app --reload --port 8000`).
- Serve frontend (`python -m http.server 5500`).
- Walk through lesson → feedback → lesson flow showing adaptive behaviour.
- Use `/debug/memories/{user_id}` if verification is needed mid-demo.

