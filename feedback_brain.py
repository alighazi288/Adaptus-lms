from base_query_constructor import BaseQueryConstructor


class FeedbackBrain(BaseQueryConstructor):
    def __init__(self):
        self.prompt_template = """
        You are a learning-style analyzer. The user just gave feedback on a lesson.
        Your job is to extract the user's preferred learning style.
        Respond ONLY with ONE of these words: visual, code_examples, concise_bullets

        Example 1:
        Feedback: 'This is too much text. Do you have a video or a diagram?'
        Response: visual

        Example 2:
        Feedback: "I don't get the theory. Just show me the code."
        Response: code_examples

        Example 3:
        Feedback: "Too long. Make it a short list."
        Response: concise_bullets

        User Feedback: "{query}"
        Respond with ONE word only:
        """

    def create_query(self, query: str) -> str:
        # This brain only needs the user's query
        return self.prompt_template.format(query=query)