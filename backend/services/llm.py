"""Groq API wrapper for chat completions."""

from groq import Groq

from backend.config import GROQ_API_KEY, GROQ_MODEL

_client: Groq | None = None

SYSTEM_PROMPT = """You are a helpful assistant that answers questions based on the provided document context.
Rules:
- Answer using ONLY the context below when it is relevant to the question.
- If the context does not contain enough information, say so clearly.
- For follow-up questions, use both the conversation history and the context.
- Be concise and accurate. Cite the source filename when helpful.
"""


def get_groq_client() -> Groq:
    global _client
    if _client is None:
        if not GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY is not set. Add it to your .env file.")
        _client = Groq(api_key=GROQ_API_KEY)
    return _client


def generate_answer(
    question: str,
    context: str,
    history: list[dict[str, str]],
) -> str:
    """Send question + retrieved context + chat history to Groq."""
    client = get_groq_client()

    user_content = f"""Context from uploaded documents:
---
{context}
---

Question: {question}"""

    messages: list[dict[str, str]] = [
        {"role": "system", "content": SYSTEM_PROMPT},
    ]

    # Include recent conversation for follow-ups
    for msg in history[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": user_content})

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        temperature=0.3,
        max_tokens=1024,
    )

    return response.choices[0].message.content or "No response generated."
