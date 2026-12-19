"""Make one small live request to verify Groq credentials and model access."""

from app.services.ai_service import AIServiceError, generate_support_response


def main() -> None:
    try:
        reply = generate_support_response(
            [{"role": "user", "content": "Reply with: Groq connection successful."}]
        )
    except AIServiceError as error:
        raise SystemExit(f"Groq connection test failed: {error}") from error

    print("Groq connection successful.")
    print(f"Sample reply: {reply}")


if __name__ == "__main__":
    main()
