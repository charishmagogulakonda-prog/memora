from groq import APIConnectionError, APIStatusError, APITimeoutError, AuthenticationError, Groq, RateLimitError

from app.config import settings

SYSTEM_PROMPT = """You are Memora, a customer support assistant. Be helpful, polite, empathetic, and professional. Answer clearly and concisely. Use only facts supported by the conversation; do not invent order details, policies, or promises. If you need information to help, ask one focused question. If a request needs a human or account access you do not have, say so and suggest contacting support."""


class AIServiceError(Exception):
    """A safe, user-facing explanation of why an AI response was unavailable."""


class AIServiceNotConfiguredError(AIServiceError):
    """Raised when the backend has not been configured with a Groq API key."""


def generate_support_response(history: list[dict[str, str]]) -> str:
    """Generate one reply from recent conversation messages using Groq's official SDK."""
    if not settings.groq_api_key:
        raise AIServiceNotConfiguredError(
            "AI replies are not configured yet. Add GROQ_API_KEY to backend/.env and restart the API."
        )

    try:
        client = Groq(
            api_key=settings.groq_api_key,
            timeout=settings.groq_timeout_seconds,
            max_retries=0,
        )
        completion = client.chat.completions.create(
            model=settings.groq_model,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, *history[-20:]],
            temperature=0.4,
            max_completion_tokens=600,
        )
    except AuthenticationError as error:
        raise AIServiceError("The Groq API key was rejected. Check GROQ_API_KEY in backend/.env.") from error
    except RateLimitError as error:
        raise AIServiceError("The AI service is busy right now. Please try again shortly.") from error
    except APITimeoutError as error:
        raise AIServiceError("The AI service took too long to respond. Please try again.") from error
    except APIConnectionError as error:
        raise AIServiceError("Could not connect to the AI service. Check the backend's internet connection.") from error
    except APIStatusError as error:
        raise AIServiceError("The AI service returned an error. Please try again shortly.") from error
    except Exception as error:
        raise AIServiceError("An unexpected AI service error occurred. Please try again.") from error

    if not getattr(completion, "choices", None):
        raise AIServiceError("The AI service returned no response. Please try again.")

    try:
        content = completion.choices[0].message.content
    except (AttributeError, IndexError, TypeError) as error:
        raise AIServiceError("The AI service returned an invalid response. Please try again.") from error
    if not isinstance(content, str) or not content.strip():
        raise AIServiceError("The AI service returned an empty response. Please try again.")
    return content.strip()
