from groq import Groq

from app.core.config import settings

MODEL = "openai/gpt-oss-120b"

_client = Groq(api_key=settings.groq_api_key)


def ask_llm(system: str, user: str, temperature: float = 0.0) -> str:
    """Send one prompt to Groq and return the text reply."""
    resp = _client.chat.completions.create(
        model=MODEL,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return resp.choices[0].message.content.strip()