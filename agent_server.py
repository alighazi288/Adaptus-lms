import os
import requests
import logging
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

# --- 1. IMPORT YOUR BRAINS ---
from lesson_brain import LessonBrain
from feedback_brain import FeedbackBrain
from router_brain import RouterBrain

# --- 2. IMPORT LLM CLIENTS ---
from openai import OpenAI
from anthropic import Anthropic
import google.generativeai as genai

# --- 3. CONFIGURATION ---
MEMORY_BACKEND_URL = os.getenv("MEMORY_BACKEND_URL", "http://localhost:8080")
app = FastAPI(title="Adaptive LMS Server")

# --- 4. ADD CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- 5. INITIALIZE BRAINS & CLIENTS ---
lesson_brain = LessonBrain()
feedback_brain = FeedbackBrain()
router_brain = RouterBrain()

openai_client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
anthropic_client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
genai.configure(api_key=os.environ.get("GOOGLE_API_KEY"))

# Set up basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TASK_KEYWORDS = [
    "remind",
    "assignment",
    "deadline",
    "task",
    "todo",
    "practice",
    "exercise",
    "review",
    "plan",
    "schedule",
    "goal",
    "study",
    "prepare",
]


# ---
# HELPER: Lightweight feedback heuristic
# ---
def _is_feedback_like(query: str) -> bool:
    q = (query or "").strip().lower()
    if not q:
        return False

    feedback_markers = [
        "too much",
        "too long",
        "too short",
        "more code",
        "less code",
        "show me code",
        "prefer",
        "better if",
        "can you make",
        "simplify",
        "slow it down",
        "speed it up",
        "make it shorter",
        "make it longer",
        "i don't get",
        "i didnt get",
        "this is confusing",
    ]

    return any(marker in q for marker in feedback_markers)


def _looks_like_task_request(query: str) -> bool:
    q = (query or "").strip().lower()
    if not q:
        return False

    return any(keyword in q for keyword in TASK_KEYWORDS)


# ---
# HELPER: Get Memory (Production Version)
# ---
async def get_memory_from_memmachine(user_id: str, query: str):
    """
    This is the production-level helper to call MemMachine.
    It performs two separate, logical searches:
    1. A semantic search for related CHAT.
    2. A semantic search for PROFILE facts.
    """
    try:
        session_data = {"group_id": user_id, "agent_id": ["assistant"], "user_id": [user_id],
                        "session_id": f"session_{user_id}"}

        # --- 1. Store the new user message (This is correct) ---
        episode_data = {
            "session": session_data, "producer": user_id, "produced_for": "assistant", "episode_content": query,
            "episode_type": "message",
            "metadata": {"speaker": user_id, "timestamp": datetime.now().isoformat(), "type": "message"},
        }
        requests.post(f"{MEMORY_BACKEND_URL}/v1/memories", json=episode_data, timeout=10)

        # --- 2. Search 1: Get SEMANTIC (Chat) Context (This is correct) ---
        context_search_data = {
            "session": session_data,
            "query": query,
            "limit": 10,
            "filter": {"episode_type": "message"}
        }
        context_resp = requests.post(f"{MEMORY_BACKEND_URL}/v1/memories/search", json=context_search_data, timeout=10)
        context_resp.raise_for_status()
        context_results = context_resp.json().get("content", {})
        episodic_memory = context_results.get("episodic_memory", [])

        # --- 3. Search 2: Get PROFILE (Fact) Memory (*** THIS IS THE FIX ***) ---
        # We use a *semantic query* to find profile facts,
        # and a *blank filter* to let the query work.
        profile_search_data = {
            "session": session_data,
            # A blank query ensures we get structured facts regardless of embedding match quality.
            "query": "",
            "limit": 100,
            "filter": {
                "episode_type": "profile_fact",
                "produced_for": user_id,
            }
        }
        def _fetch_memory_payload(request_body):
            resp = requests.post(f"{MEMORY_BACKEND_URL}/v1/memories/search", json=request_body, timeout=10)
            logger.info(
                "memory search status=%s body=%s payload=%s",
                resp.status_code,
                resp.text[:500],  # trim noisy logs
                request_body,
            )
            resp.raise_for_status()
            return resp.json().get("content", {})

        def _normalise_memory_payload(payload):
            if isinstance(payload, list):
                return [], payload
            if isinstance(payload, dict):
                official = payload.get("profile_memory", [])
                episodic = payload.get("episodic_memory", [])
                if not episodic:
                    nested = payload.get("memories") or payload.get("results")
                    if isinstance(nested, list):
                        episodic = nested
                    elif isinstance(nested, dict):
                        episodic = nested.get("episodic_memory", [])
                        official = official or nested.get("profile_memory", [])
                return official, episodic
            return [], []

        profile_payload = _fetch_memory_payload(profile_search_data)
        official_profile_facts, our_learned_fact_episodes = _normalise_memory_payload(profile_payload)

        def _flatten_episode_batches(episodes):
            def _flatten(item):
                if isinstance(item, dict):
                    return [item]
                if isinstance(item, list):
                    flattened_inner = []
                    for sub in item:
                        flattened_inner.extend(_flatten(sub))
                    return flattened_inner
                # Ignore empty strings/None but keep other scalars for visibility
                return [item] if item else []

            if episodes is None:
                return []
            if isinstance(episodes, list):
                flat = []
                for element in episodes:
                    flat.extend(_flatten(element))
                return flat
            return _flatten(episodes)

        official_profile_facts = _flatten_episode_batches(official_profile_facts)
        our_learned_fact_episodes = _flatten_episode_batches(our_learned_fact_episodes)

        periodic_episodes = []
        task_episodes = []

        periodic_search_data = {
            "session": session_data,
            "query": "",
            "limit": 20,
            "filter": {
                "episode_type": "periodic_summary",
                "produced_for": user_id,
            },
        }
        periodic_payload = _fetch_memory_payload(periodic_search_data)
        _, periodic_episode_batches = _normalise_memory_payload(periodic_payload)
        periodic_episodes = _flatten_episode_batches(periodic_episode_batches)

        task_search_data = {
            "session": session_data,
            "query": "",
            "limit": 50,
            "filter": {
                "episode_type": "task_memory",
                "produced_for": user_id,
            },
        }
        task_payload = _fetch_memory_payload(task_search_data)
        _, task_episode_batches = _normalise_memory_payload(task_payload)
        task_episodes = _flatten_episode_batches(task_episode_batches)

        # Fallback: if the strict filter returns nothing, fall back to a semantic grab
        if not official_profile_facts and not our_learned_fact_episodes:
            fallback_search_data = {
                "session": session_data,
                "query": "learning preference",
                "limit": 50,
                "filter": {},
            }
            fallback_payload = _fetch_memory_payload(fallback_search_data)
            fallback_official, fallback_episodic = _normalise_memory_payload(fallback_payload)
            fallback_episodic = _flatten_episode_batches(fallback_episodic)
            official_profile_facts = _flatten_episode_batches(fallback_official) or official_profile_facts
            our_learned_fact_episodes = fallback_episodic or our_learned_fact_episodes

        # --- 4. Process Results (This part was always correct) ---

        # Process Profile Facts (from Search 2)
        def _extract_fact_content(item):
            if isinstance(item, dict):
                return item.get("episode_content") or item.get("content")
            return item

        our_learned_facts = []
        # This loop now filters the semantic results from Search 2
        for episode in our_learned_fact_episodes:
            if isinstance(episode, dict):
                if episode.get("episode_type") == "profile_fact":
                    our_learned_facts.append(_extract_fact_content(episode))
            else:
                # If the backend already returned raw strings, assume they are facts.
                our_learned_facts.append(_extract_fact_content(episode))

        official_fact_strings = [_extract_fact_content(f) for f in official_profile_facts]

        # Preserve insertion order while deduplicating
        all_profile_facts = [f for f in official_fact_strings + our_learned_facts if f]
        if all_profile_facts:
            deduped_profile_facts = list(dict.fromkeys(all_profile_facts))
            profile_str = "\n".join(deduped_profile_facts)
        else:
            profile_str = ""

        periodic_items = []
        for episode in periodic_episodes:
            if isinstance(episode, dict):
                if episode.get("episode_type") == "periodic_summary":
                    periodic_items.append(_extract_fact_content(episode))
            else:
                periodic_items.append(_extract_fact_content(episode))

        periodic_items = [item for item in periodic_items if item]
        periodic_str = "\n".join(periodic_items[-3:]) if periodic_items else ""

        task_items = []
        for episode in task_episodes:
            if isinstance(episode, dict):
                if episode.get("episode_type") == "task_memory":
                    task_items.append(_extract_fact_content(episode))
            else:
                task_items.append(_extract_fact_content(episode))

        task_items = [item for item in task_items if item]
        task_str = "\n".join(task_items[-5:]) if task_items else ""

        # Process Chat History (from Search 1)
        full_chat_history = []
        last_agent_message = ""
        flattened_chat_memory = _flatten_episode_batches(episodic_memory)
        for episode in reversed(flattened_chat_memory):
            if isinstance(episode, dict):
                e_content = episode.get("episode_content") or episode.get("content", "")
                e_producer = episode.get("producer") or episode.get("producer_id", "")
            else:
                e_content = str(episode)
                e_producer = user_id

            if e_producer == user_id:
                full_chat_history.append(f"User: {e_content}")
            else:
                full_chat_history.append(f"Assistant: {e_content}")
                last_agent_message = e_content

        context_str = "\n".join(full_chat_history) if full_chat_history else ""

        return profile_str, context_str, periodic_str, task_str, last_agent_message

    except Exception as e:
        logger.exception("Error in get_memory_from_memmachine")
        return "", "", "", "", ""


# ---
# HELPER: Add Profile Fact (FIXED)
# ---
async def add_profile_fact(user_id: str, fact: str):
    """
    Add a structured profile fact for the given user so it will be found
    by later session/profile searches.
    """
    try:
        session_data = {
            "group_id": user_id,
            "agent_id": ["assistant"],
            "user_id": [user_id],
            "session_id": f"session_{user_id}"
        }

        # Normalize the fact so the lesson prompt can reliably parse it later
        # e.g., store as: learning_preference: visual
        normalized = fact.strip()
        # If the brain returned a single keyword, store a labelled fact:
        if not normalized.startswith("learning_preference"):
            episode_content = f"learning_preference: {normalized}"
        else:
            episode_content = normalized

        episode_data = {
            "session": session_data,
            "producer": "assistant",  # assistant created the fact
            "produced_for": user_id,  # THIS IS IMPORTANT: store it for the user
            "episode_content": episode_content,
            "episode_type": "profile_fact",
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "type": "profile_fact",
                # speaker should be the user because it's a user preference,
                # but we keep assistant as producer for traceability.
                "speaker": user_id
            },
        }

        resp = requests.post(f"{MEMORY_BACKEND_URL}/v1/memories", json=episode_data, timeout=10)
        # Log response for debugging if something breaks
        logger.info("add_profile_fact saved. status=%s body=%s", resp.status_code, resp.text)
        resp.raise_for_status()
        return True

    except Exception as e:
        logger.exception("Error in add_profile_fact")
        return False


# ---
# HELPER: Add Agent Message (FIXED)
# ---
async def add_agent_message(user_id: str, message: str):
    try:
        session_data = {"group_id": user_id, "agent_id": ["assistant"], "user_id": [user_id],
                        "session_id": f"session_{user_id}"}
        episode_data = {
            "session": session_data, "producer": "assistant", "produced_for": user_id,
            "episode_content": message,
            "episode_type": "message",
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "type": "message",
                "speaker": "assistant"  # <-- THE FIX
            },
        }
        resp = requests.post(f"{MEMORY_BACKEND_URL}/v1/memories", json=episode_data, timeout=10)
        resp.raise_for_status()
        return True
    except Exception as e:
        logger.exception("Error in add_agent_message")
        return False


async def add_periodic_summary(user_id: str, summary: str):
    try:
        session_data = {"group_id": user_id, "agent_id": ["assistant"], "user_id": [user_id],
                        "session_id": f"session_{user_id}"}
        episode_data = {
            "session": session_data,
            "producer": "assistant",
            "produced_for": user_id,
            "episode_content": summary,
            "episode_type": "periodic_summary",
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "type": "periodic_summary",
                "speaker": "assistant",
            },
        }
        resp = requests.post(f"{MEMORY_BACKEND_URL}/v1/memories", json=episode_data, timeout=10)
        resp.raise_for_status()
        return True
    except Exception:
        logger.exception("Error in add_periodic_summary")
        return False


async def add_task_memory(user_id: str, task_text: str):
    try:
        session_data = {"group_id": user_id, "agent_id": ["assistant"], "user_id": [user_id],
                        "session_id": f"session_{user_id}"}
        episode_data = {
            "session": session_data,
            "producer": "assistant",
            "produced_for": user_id,
            "episode_content": task_text,
            "episode_type": "task_memory",
            "metadata": {
                "timestamp": datetime.now().isoformat(),
                "type": "task_memory",
                "speaker": "assistant",
            },
        }
        resp = requests.post(f"{MEMORY_BACKEND_URL}/v1/memories", json=episode_data, timeout=10)
        resp.raise_for_status()
        return True
    except Exception:
        logger.exception("Error in add_task_memory")
        return False


async def maybe_store_task_memory(user_id: str, query: str):
    if not _looks_like_task_request(query):
        return

    task_text = query.strip()
    if not task_text:
        return

    await add_task_memory(user_id, task_text)


async def maybe_store_periodic_summary(user_id: str, context: str, ai_lesson: str):
    summary_prompt = """
    You are a learning assistant creating a short session summary (max 3 bullet points).
    Summarize the key concepts the tutor just covered so the learner can review later.
    If there is not enough information, respond with "skip".

    Recent conversation context:
    {context}

    Latest lesson response:
    {lesson}
    """

    clipped_context = "\n".join((context or "").split("\n")[-10:])
    prompt = summary_prompt.format(context=clipped_context, lesson=ai_lesson)
    summary = await call_llm(prompt, "openai")
    summary_text = (summary or "").strip()

    if not summary_text or summary_text.lower() == "skip":
        return

    await add_periodic_summary(user_id, summary_text)


# ---
# HELPER: Call LLM
# ---
async def call_llm(prompt: str, provider: str, query_for_anthropic: str = "Go"):
    try:
        if provider == "openai":
            chat_completion = openai_client.chat.completions.create(
                messages=[{"role": "system", "content": prompt}], model="gpt-4o-mini-2024-07-18",
            )
            return chat_completion.choices[0].message.content
        elif provider == "anthropic":
            message = anthropic_client.messages.create(
                model="claude-3-haiku-20240307", max_tokens=1000,
                system=prompt, messages=[{"role": "user", "content": query_for_anthropic}]
            )
            return message.content[0].text
        elif provider == "google":
            model = genai.GenerativeModel('gemini-1.5-flash')
            response = model.generate_content(prompt)
            return response.text
    except Exception as e:
        logger.exception(f"Error calling {provider}")
        raise HTTPException(status_code=500, detail=f"Error calling LLM: {str(e)}")


# ---
# ENDPOINT: /learn (With Error Checking)
# ---
@app.post("/learn")
async def learn_topic(user_id: str, query: str, provider: str = "openai"):
    # 1. Get memory (returns 3 values now)
    profile, context, periodic_summary, task_memory, last_agent_message = await get_memory_from_memmachine(user_id, query)

    # 2. Route Intent (using last_agent_message)
    if last_agent_message.strip():
        route_prompt = router_brain.create_query(context=last_agent_message, query=query)
        route = await call_llm(route_prompt, "openai")
        route = (route or "").strip().lower()
    else:
        route = "new_lesson"

    if "feedback" in route and not _is_feedback_like(query):
        route = "new_lesson"
    elif route not in ("new_lesson", "feedback"):
        route = "new_lesson"

    # 3. Execute Route
    if "feedback" in route:
        feedback_prompt = feedback_brain.create_query(query=query)
        extracted_fact = await call_llm(feedback_prompt, "openai")
        extracted_fact = extracted_fact.strip()

        # Check if saving the fact actually worked
        success = await add_profile_fact(user_id, extracted_fact)

        if success:
            return {"status": "success", "response": "Got it! I've updated your preferences."}
        else:
            return {"status": "error", "response": "Sorry, I had trouble saving that preference."}

    else:  # "new_lesson"
        await maybe_store_task_memory(user_id, query)

        lesson_prompt = lesson_brain.create_query(
            profile=profile,
            context=context,
            periodic=periodic_summary,
            tasks=task_memory,
            query=query,
        )
        ai_lesson = await call_llm(lesson_prompt, provider)
        # Store agent response for next time (fire and forget is ok here)
        await add_agent_message(user_id, ai_lesson)
        await maybe_store_periodic_summary(user_id, context, ai_lesson)
        return {"status": "success", "response": ai_lesson, "provider": provider}


@app.get("/debug/memories/{user_id}")
def debug_memories(user_id: str):
    session_data = {"group_id": user_id, "agent_id": ["assistant"], "user_id": [user_id],
                    "session_id": f"session_{user_id}"}
    data = {"session": session_data, "query": "", "limit": 200, "filter": {}}
    resp = requests.post(f"{MEMORY_BACKEND_URL}/v1/memories/search", json=data, timeout=10)
    return {"status": resp.status_code, "body": resp.json()}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
