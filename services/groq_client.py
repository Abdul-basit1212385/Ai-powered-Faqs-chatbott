import os
from typing import Optional

import requests


GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"


def enhance_response_with_groq(
    user_question: str,
    faq_answer: str,
    model: Optional[str] = None,
) -> str:
    """Use Groq to make FAQ responses more conversational."""
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return faq_answer

    selected_model = model or os.getenv("GROQ_MODEL", "llama3-8b-8192")
    timeout_seconds = int(os.getenv("GROQ_TIMEOUT_SECONDS", "12"))

    system_prompt = (
        "You are a helpful FAQ assistant. Rephrase FAQ answers clearly and briefly. "
        "Do not invent policy details that are not present in the original answer."
    )

    payload = {
        "model": selected_model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"User question: {user_question}\n"
                    f"Original FAQ answer: {faq_answer}\n"
                    "Return a polished final response."
                ),
            },
        ],
        "temperature": 0.3,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(
            GROQ_ENDPOINT,
            json=payload,
            headers=headers,
            timeout=timeout_seconds,
        )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"].strip()
        return content or faq_answer
    except Exception:
        return faq_answer
