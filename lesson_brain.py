from base_query_constructor import BaseQueryConstructor


class LessonBrain(BaseQueryConstructor):
    def __init__(self):
        # This prompt is much stronger and simpler
        self.prompt_template = """
        You are an adaptive tutor.
        The user's preferred learning style is: **{profile}**

        Recent session summaries:
        {periodic}

        Outstanding learner tasks/goals:
        {tasks}

        Recent conversation context:
        {context}

        User wants to learn about: **{query}**

        ---
        YOUR TASK: Generate a lesson based *strictly* on their learning style.

        - If the style is 'code_examples', your answer MUST be code-first. Provide multiple, in-depth code examples and minimal text.
        - If the style is 'visual', your answer MUST prioritize diagrams, visual analogies, or links to videos.
        - If the style is 'concise_bullets', your answer MUST be a short, scannable bulleted list.
        - If the style is 'No profile found.', provide a standard, balanced lesson (a paragraph of text and one simple example).
        ---

        Generate the lesson now:
        """

    def create_query(self, profile: str, context: str, query: str, periodic: str = "", tasks: str = "") -> str:
        # profile is a string of all saved facts, separated by newlines.
        # We find the *most recent* preference.

        profile_preference = "No profile found."
        if profile:
            # Get the last non-empty line
            all_facts = [line.strip() for line in profile.strip().split('\n') if line.strip()]
            if all_facts:
                latest_fact = all_facts[-1]
                if ":" in latest_fact:
                    _, value = latest_fact.split(":", 1)
                    profile_preference = value.strip() or profile_preference
                else:
                    profile_preference = latest_fact

        if periodic:
            periodic_lines = [line.strip() for line in periodic.strip().split('\n') if line.strip()]
            periodic_block = "\n".join(periodic_lines[-5:])
        else:
            periodic_block = "No prior session summaries available."

        if tasks:
            task_lines = [line.strip() for line in tasks.strip().split('\n') if line.strip()]
            tasks_block = "\n".join(task_lines[-5:])
        else:
            tasks_block = "No outstanding learner tasks recorded."

        if context:
            context_lines = [line.strip() for line in context.strip().split('\n') if line.strip()]
            context_block = "\n".join(context_lines[-12:])
        else:
            context_block = "No recent conversation context available."

        return self.prompt_template.format(
            query=query,
            profile=profile_preference,
            periodic=periodic_block,
            tasks=tasks_block,
            context=context_block,
        )