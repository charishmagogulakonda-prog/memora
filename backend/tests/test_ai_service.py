from types import SimpleNamespace

import httpx
import pytest
from groq import APITimeoutError

from app.services import ai_service
from app.services.ai_service import AIServiceError, AIServiceNotConfiguredError


def test_groq_chat_completion_uses_sdk_model_and_recent_history(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ai_service,
        "settings",
        SimpleNamespace(
            groq_api_key="test-key",
            groq_model="openai/gpt-oss-20b",
            groq_timeout_seconds=8.0,
        ),
    )
    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **_kwargs: SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content="  How can I help?  "))]
                )
            )
        )
    )
    client_options: dict[str, object] = {}
    request_options: dict[str, object] = {}

    def fake_groq(**kwargs: object) -> SimpleNamespace:
        client_options.update(kwargs)
        return fake_client

    def fake_create(**kwargs: object) -> SimpleNamespace:
        request_options.update(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="  How can I help?  "))]
        )

    fake_client.chat.completions.create = fake_create
    monkeypatch.setattr(ai_service, "Groq", fake_groq)

    reply = ai_service.generate_support_response(
        [{"role": "user", "content": "My package is late."}]
    )

    assert reply == "How can I help?"
    assert client_options == {"api_key": "test-key", "timeout": 8.0, "max_retries": 0}
    assert request_options["model"] == "openai/gpt-oss-20b"
    messages = request_options["messages"]
    assert messages[0]["role"] == "system"
    assert messages[-1] == {"role": "user", "content": "My package is late."}


def test_groq_service_requires_a_configured_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ai_service,
        "settings",
        SimpleNamespace(groq_api_key=None, groq_model="openai/gpt-oss-20b", groq_timeout_seconds=30),
    )

    with pytest.raises(AIServiceNotConfiguredError, match="GROQ_API_KEY"):
        ai_service.generate_support_response([])


def test_groq_timeout_returns_a_clear_retryable_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ai_service,
        "settings",
        SimpleNamespace(groq_api_key="test-key", groq_model="openai/gpt-oss-20b", groq_timeout_seconds=1),
    )

    class TimeoutClient:
        def __init__(self, **_kwargs: object) -> None:
            self.chat = SimpleNamespace(
                completions=SimpleNamespace(
                    create=lambda **_options: (_ for _ in ()).throw(
                        APITimeoutError(request=httpx.Request("POST", "https://api.groq.com"))
                    )
                )
            )

    monkeypatch.setattr(ai_service, "Groq", TimeoutClient)

    with pytest.raises(AIServiceError, match="took too long"):
        ai_service.generate_support_response([])


def test_groq_empty_completion_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        ai_service,
        "settings",
        SimpleNamespace(groq_api_key="test-key", groq_model="openai/gpt-oss-20b", groq_timeout_seconds=1),
    )
    monkeypatch.setattr(
        ai_service,
        "Groq",
        lambda **_kwargs: SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **_options: SimpleNamespace(choices=[])))
        ),
    )

    with pytest.raises(AIServiceError, match="returned no response"):
        ai_service.generate_support_response([])
