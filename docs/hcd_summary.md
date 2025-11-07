# Human-Centered Design Summary

## Target User & Context

- **Primary persona:** Undergraduate computing student (ages 18–24) balancing coursework, labs, and internships.
- **Environment:** Busy schedule, toggling between laptop/desktop, often learning from online notes or recorded lectures.
- **Pain points:**
  - Overwhelmed by dense text explanations while reviewing technical concepts.
  - Needs rapid feedback on preferred learning modalities (code-first vs. visuals).
  - Struggles to keep track of prior conversations across study sessions.

## Goals & Frustrations (Guided Prompts)

- “Who is the user?” – Student seeking succinct, adaptive learning support for CS coursework.
- “What are their goals?” – Quickly understand topics (e.g., Python dictionaries) using the learning style that fits their cognitive preference.
- “How does memory awareness improve their experience?” – Remembered preferences reduce repetitive explanations, enabling faster comprehension.
- “What does a typical interaction look like?” –
  1. User asks for a lesson (`Teach me about recursion`).
  2. Receives standard lesson.
  3. Provides feedback (`Too much text; show me code`).
  4. Follow-up lesson arrives formatted with code snippets.
- “How can we make the interface inviting and engaging?” – 3D card onboarding, chat bubbles, persistent session state, clear provider selection.

## User Journey Snapshot

| Phase | User Action | System Response | Memory Impact |
|-------|-------------|-----------------|---------------|
| Onboarding | Logs in via 3D card UI | Redirect to dashboard, prompts for new chat | Session metadata cached locally |
| Inquiry | Requests lesson | Backend fetches history + generates response | Latest question stored as `message` |
| Feedback | Provides preference feedback | Backend extracts preference via LLM | Stores `profile_fact` (e.g., `learning_preference: code_examples`) |
| Follow-up | Requests another lesson | Lesson prompt injects saved preference | Demonstrates adaptive behaviour |

## Interface Considerations

- **Visual hierarchy:** Dark background with gradient text for brand identity; chat bubbles clearly distinguish user vs. tutor messages.
- **Accessibility:** High-contrast text, keyboard-friendly inputs (auto-focus, button labels).
- **Trust signals:** Provider dropdown indicates which LLM is active; feedback confirmation message (“Got it! I’ve updated your preferences.”).

## Supporting Artefacts

- `dashboard.html` screenshots (see `docs/screenshots/` placeholder) illustrate bubble list, new chat button, and provider picker.
- README demo flow outlines how memory-aware behaviour can be shown live.

## Future Design Exploration

- Collect explicit ratings post-lesson to refine preference detection.
- Provide timeline view of saved preferences so users can audit or edit them.
- Offer onboarding tips explaining how the system learns from feedback.

