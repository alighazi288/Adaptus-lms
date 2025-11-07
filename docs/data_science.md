   # Data Science Deliverables

## Memory Definition & Schema

Adaptus uses MemMachine episodes to persist both conversation history and structured learner preferences.

### Episode Types

| Episode Type | Producer | Produced For | Content Example | Purpose |
|--------------|----------|--------------|-----------------|---------|
| `message` | `user_id` (or `assistant`) | counterpart | “Teach me recursion” | Maintain chat chronology, provide semantic context |
| `profile_fact` | `assistant` | `user_id` | `learning_preference: code_examples` | Capture extracted learning styles for future lessons |
| `periodic_summary` | `assistant` | `user_id` | "Session recap: recursion basics + step-by-step tracing" | Persist rolling summaries for quick catch-up |
| `task_memory` | `assistant` | `user_id` | "Practice writing iterative Fibonacci tonight" | Track learner to-dos and study commitments |

### Stored Fields

```json
{
  "session": {
    "group_id": "demo_user",
    "agent_id": ["assistant"],
    "user_id": ["demo_user"],
    "session_id": "session_demo_user"
  },
  "producer": "assistant",
  "produced_for": "demo_user",
  "episode_type": "profile_fact",
  "episode_content": "learning_preference: code_examples",
  "metadata": {
    "timestamp": "2025-11-07T18:12:55.235460",
    "type": "profile_fact",
    "speaker": "demo_user"
  }
}
```
> `periodic_summary` and `task_memory` episodes reuse the same structure with `episode_type` and `metadata.type` changed accordingly.

## Storage & Retrieval Workflow

1. **Ingest message** – `/learn` stores each user query as `message`.
2. **Context search** – `get_memory_from_memmachine` queries MemMachine for multiple channels:
   - Conversation recall: `filter={"episode_type": "message"}` for chat context.
   - Profile recall: `filter={"episode_type": "profile_fact", "produced_for": user_id}` with a semantic fallback when filters return empty arrays.
   - Periodic summaries: `filter={"episode_type": "periodic_summary", "produced_for": user_id}` (top 3 kept for prompts).
   - Task goals: `filter={"episode_type": "task_memory", "produced_for": user_id}` (top 5 outstanding items passed forward).
3. **Normalization** – Flatten nested response arrays (`[[{...}],[],[""]]`) and extract `episode_content` strings.
4. **Preference extraction** – On feedback route, `FeedbackBrain` prompts the LLM to respond with `visual`, `code_examples`, or `concise_bullets` and stores the result as a `profile_fact`.
5. **Task logging** – When a learner request contains study-planning keywords, the raw instruction is saved as `task_memory` so later prompts can acknowledge pending goals.
6. **Periodic summarisation** – After the tutor responds, an LLM-generated recap (`maybe_store_periodic_summary`) is persisted as `periodic_summary` for catch-up prompts.
7. **Lesson prompt** – `lesson_brain.py` reads the latest preference, periodic summaries, task list, and trimmed context before generating the next lesson.

## Evaluation Plan

- **Functional checks** – Automated or manual sequence: lesson → feedback → lesson should show change in response format. Track via backend logs and final response text.
- **Memory retrieval accuracy** – For N test users, issue `GET /debug/memories/{user}` after feedback and confirm the latest `profile_fact` matches expected preference.
- **Consistency metrics** – Record timestamps and ensure the top of `all_profile_facts` aligns with most recent feedback (deduplicated while preserving order).
- **Fallback confirmation** – Simulate empty-filter scenario (cleared profile memories) to ensure semantic fallback repopulates preference list without errors.
- **Periodic recall** – after multiple lessons, call `/debug/memories/{user}` and verify the latest `periodic_summary` matches the recap stored in the UI.
- **Task acknowledgement** – Provide a task-style request ("Remind me to practice loops tonight") and confirm the task appears in the lesson prompt output and remains in `task_memory` until removed manually.

## Ethical & Privacy Considerations

- **Data minimisation** – Only store learning preferences and chat content; avoid PII beyond user ID string chosen by tester.
- **Transparency** – Interface displays confirmation when preferences are saved (“Got it! I’ve updated your preferences.”) and could be extended to show stored facts.
- **Control** – Future work: expose an endpoint or UI control to delete preferences (`DELETE /v1/memories/{uuid}`) if a learner chooses.
- **Security** – For demo, requests are sent over HTTP; production should enforce HTTPS and authenticated access to MemMachine.

## Future Enhancements

- Introduce scoring of lesson satisfaction to refine preference confidence.
- Add embeddings-based retrieval for concept-specific facts (e.g., `favorite_language`).
- Create automated test harness that asserts preference application for a suite of topics and feedback styles.

