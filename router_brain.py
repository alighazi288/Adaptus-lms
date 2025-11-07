from base_query_constructor import BaseQueryConstructor


class RouterBrain(BaseQueryConstructor):
    def __init__(self):
        self.prompt_template = """
        You are an intent-routing-bot. A user just sent a message.
        You must decide if it's a 'new_lesson' request or 'feedback' on the last lesson.

        LAST AGENT MESSAGE: "{context}"
        USER'S NEW MESSAGE: "{query}"

        - If the new message asks for a new topic (e.g., 'teach me...', 'what is...'),
          respond with ONE word: new_lesson
        - If the new message is a *reaction* to the last agent message (e.g., 'that's too long',
          'I don't get it', 'show me code'), respond with ONE word: feedback

        Respond with ONE word only:
        """

    def create_query(self, context: str, query: str) -> str:
        return self.prompt_template.format(context=context, query=query)
