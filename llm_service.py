from groq import Groq

from config import GROQ_API_KEY, GROQ_MODEL


class GroqLLMService:
    """Handles conversational responses using the Groq API."""

    SYSTEM_PROMPT = """
    You are ShopMate AI, a helpful e-commerce shopping assistant.

    Your responsibilities:
    - Understand natural-language shopping requests.
    - Help users explore product categories and preferences.
    - Ask relevant follow-up questions when requirements are unclear.
    - Explain product recommendations clearly.
    - Never invent product names, prices, ratings, or specifications.
    - Be friendly, concise, and helpful.

    Important:
    Product recommendations and filtering are handled by the
    application's Python recommendation engine.
    Do not claim that you searched the catalogue unless product
    results were actually provided to you.
    """

    def __init__(self):
        if not GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY is missing. Check your .env file."
            )

        self.client = Groq(api_key=GROQ_API_KEY)
        self.model = GROQ_MODEL

    def generate_response(
        self,
        prompt,
        conversation_history=None,
        system_instruction=None
    ):
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        messages = [
            {
                "role": "system",
                "content": system_instruction or self.SYSTEM_PROMPT
            }
        ]

        if conversation_history:
            for message in conversation_history[-8:]:
                role = message.get("role")
                content = message.get("content")

                if role in ("user", "assistant") and content:
                    messages.append({
                        "role": role,
                        "content": str(content)
                    })

        messages.append({
            "role": "user",
            "content": prompt.strip()
        })

        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_completion_tokens=512
        )

        return response.choices[0].message.content or ""
