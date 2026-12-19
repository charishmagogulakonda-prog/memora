from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, inspect, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Conversation, Customer


@pytest.fixture
def test_session_factory() -> Generator[sessionmaker[Session], None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection: object, connection_record: object) -> None:
        del connection_record
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    yield factory
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def client(test_session_factory: sessionmaker[Session]) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        db = test_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    auth_response = test_client.post(
        "/api/v1/auth/register",
        json={"name": "Test Account", "email": "test-account@example.com", "password": "test-password-123"},
    )
    assert auth_response.status_code == 201
    test_client.headers.update({"Authorization": f"Bearer {auth_response.json()['access_token']}"})
    yield test_client
    test_client.close()
    app.dependency_overrides.clear()


def test_customer_creation_and_retrieval(client: TestClient) -> None:
    created = client.post(
        "/api/v1/customers",
        json={"name": "  Taylor Reed ", "email": "TAYLOR@example.com"},
    )

    assert created.status_code == 201
    customer = created.json()
    assert customer["name"] == "Taylor Reed"
    assert customer["email"] == "taylor@example.com"
    assert customer["hindsight_bank_id"] is None
    assert client.get("/api/v1/customers").json() == [customer]
    assert client.get(f"/api/v1/customers/{customer['id']}").json() == customer


def test_duplicate_customer_email_is_rejected(client: TestClient) -> None:
    payload = {"name": "Taylor Reed", "email": "taylor@example.com"}
    assert client.post("/api/v1/customers", json=payload).status_code == 201
    assert client.post("/api/v1/customers", json=payload).status_code == 409


def test_conversation_messages_and_relationships(
    client: TestClient,
    test_session_factory: sessionmaker[Session],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    received_history: list[dict[str, str]] = []

    def fake_reply(history: list[dict[str, str]]) -> str:
        received_history.extend(history)
        return "I can help check your order status."

    monkeypatch.setattr(
        "app.routers.conversations.generate_support_response",
        fake_reply,
    )
    customer_response = client.post(
        "/api/v1/customers",
        json={"name": "Jamie", "email": "jamie@example.com"},
    )
    customer_id = customer_response.json()["id"]

    conversation_response = client.post(
        "/api/v1/conversations",
        json={"customer_id": customer_id},
    )
    assert conversation_response.status_code == 201
    conversation = conversation_response.json()
    conversation_id = conversation["id"]
    assert conversation["status"] == "open"
    assert client.get(f"/api/v1/customers/{customer_id}/conversations").json() == [conversation]

    posted_turn = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "My order has not arrived."},
    )
    assert posted_turn.status_code == 201
    turn = posted_turn.json()
    customer_message = turn["customer_message"]
    assistant_message = turn["assistant_message"]
    assert customer_message["sender"] == "customer"
    assert customer_message["content"] == "My order has not arrived."
    assert assistant_message["sender"] == "assistant"
    assert assistant_message["content"] == "I can help check your order status."
    assert received_history[-1] == {
        "role": "user",
        "content": "My order has not arrived.",
    }
    assert client.get(f"/api/v1/conversations/{conversation_id}/messages").json() == [
        customer_message,
        assistant_message,
    ]

    with test_session_factory() as db:
        customer = db.get(Customer, customer_id)
        assert customer is not None
        assert len(customer.conversations) == 1
        assert customer.conversations[0].id == conversation_id
        assert customer.conversations[0].customer.id == customer_id
        assert len(customer.conversations[0].messages) == 2
        assert customer.conversations[0].messages[0].conversation.id == conversation_id


def test_invalid_customer_and_conversation_ids_return_404(client: TestClient) -> None:
    assert client.get("/api/v1/customers/999").status_code == 404
    assert client.post("/api/v1/conversations", json={"customer_id": 999}).status_code == 404
    assert client.get("/api/v1/customers/999/conversations").status_code == 404
    assert client.post(
        "/api/v1/conversations/999/messages",
        json={"content": "Hello"},
    ).status_code == 404
    assert client.get("/api/v1/conversations/999/messages").status_code == 404


def test_invalid_customer_and_message_payloads_are_rejected(client: TestClient) -> None:
    assert client.post(
        "/api/v1/customers",
        json={"name": " ", "email": "not-an-email"},
    ).status_code == 422

    customer = client.post(
        "/api/v1/customers",
        json={"name": "Morgan", "email": "morgan@example.com"},
    ).json()
    conversation = client.post(
        "/api/v1/conversations",
        json={"customer_id": customer["id"]},
    ).json()
    assert client.post(
        f"/api/v1/conversations/{conversation['id']}/messages",
        json={"content": "  "},
    ).status_code == 422


def test_conversation_and_messages_survive_database_reopen(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "app.routers.conversations.generate_support_response",
        lambda _history: "This is the saved AI reply.",
    )
    database_path = tmp_path / "persisted.sqlite3"
    database_url = f"sqlite:///{database_path.as_posix()}"
    first_engine = create_engine(
        database_url,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(first_engine, "connect")
    def enable_foreign_keys(connection: object, connection_record: object) -> None:
        del connection_record
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=first_engine)
    first_factory = sessionmaker(bind=first_engine, autoflush=False, expire_on_commit=False)

    def first_db_session() -> Generator[Session, None, None]:
        db = first_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = first_db_session
    try:
        with TestClient(app) as test_client:
            auth_response = test_client.post(
                "/api/v1/auth/register",
                json={"name": "Persisted Account", "email": "persisted-account@example.com", "password": "test-password-123"},
            )
            test_client.headers.update({"Authorization": f"Bearer {auth_response.json()['access_token']}"})
            customer = test_client.post(
                "/api/v1/customers",
                json={"name": "Persisted Customer", "email": "persisted@example.com"},
            ).json()
            conversation = test_client.post(
                "/api/v1/conversations",
                json={"customer_id": customer["id"]},
            ).json()
            turn = test_client.post(
                f"/api/v1/conversations/{conversation['id']}/messages",
                json={"content": "This should still be here after restart."},
            ).json()
            assert turn["assistant_message"]["content"] == "This is the saved AI reply."
    finally:
        app.dependency_overrides.clear()
        first_engine.dispose()

    reopened_engine = create_engine(database_url, connect_args={"check_same_thread": False})
    try:
        reopened_factory = sessionmaker(bind=reopened_engine, autoflush=False, expire_on_commit=False)
        with reopened_factory() as db:
            saved_conversation = db.scalar(
                select(Conversation).where(Conversation.id == conversation["id"])
            )
            assert saved_conversation is not None
            assert saved_conversation.customer_id == customer["id"]
            assert len(saved_conversation.messages) == 2
            assert saved_conversation.messages[0].content == "This should still be here after restart."
            assert saved_conversation.messages[1].sender == "assistant"
            assert saved_conversation.messages[1].content == "This is the saved AI reply."
    finally:
        reopened_engine.dispose()


def test_ai_failure_keeps_customer_message_saved_and_returns_safe_error(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.services.ai_service import AIServiceError

    customer = client.post(
        "/api/v1/customers",
        json={"name": "AI Outage", "email": "ai-outage@example.com"},
    ).json()
    conversation = client.post(
        "/api/v1/conversations",
        json={"customer_id": customer["id"]},
    ).json()

    def unavailable(_history: list[dict[str, str]]) -> str:
        raise AIServiceError("The AI service is busy right now. Please try again shortly.")

    monkeypatch.setattr("app.routers.conversations.generate_support_response", unavailable)
    response = client.post(
        f"/api/v1/conversations/{conversation['id']}/messages",
        json={"content": "Please help me with a delayed delivery."},
    )

    assert response.status_code == 201
    turn = response.json()
    assert turn["customer_message"]["content"] == "Please help me with a delayed delivery."
    assert turn["assistant_message"] is None
    assert "AI service is busy" in turn["ai_error"]
    assert client.get(f"/api/v1/conversations/{conversation['id']}/messages").json() == [
        turn["customer_message"]
    ]


def test_register_login_and_workspace_isolation(client: TestClient) -> None:
    first_customer = client.post(
        "/api/v1/customers",
        json={"name": "First Customer", "email": "first-customer@example.com"},
    ).json()
    first_conversation = client.post(
        "/api/v1/conversations",
        json={"customer_id": first_customer["id"]},
    ).json()

    second_account = client.post(
        "/api/v1/auth/register",
        json={"name": "Second Account", "email": "second-account@example.com", "password": "another-password-1"},
    )
    assert second_account.status_code == 201
    second_token = second_account.json()["access_token"]

    assert client.get(
        "/api/v1/customers",
        headers={"Authorization": f"Bearer {second_token}"},
    ).json() == []
    assert client.get(
        f"/api/v1/customers/{first_customer['id']}",
        headers={"Authorization": f"Bearer {second_token}"},
    ).status_code == 404
    assert client.get(
        f"/api/v1/conversations/{first_conversation['id']}/messages",
        headers={"Authorization": f"Bearer {second_token}"},
    ).status_code == 404
    assert client.post(
        f"/api/v1/conversations/{first_conversation['id']}/messages",
        json={"content": "Not allowed"},
        headers={"Authorization": f"Bearer {second_token}"},
    ).status_code == 404

    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "SECOND-ACCOUNT@example.com", "password": "another-password-1"},
    )
    assert login_response.status_code == 200
    assert login_response.json()["account"]["email"] == "second-account@example.com"


def test_auth_rejects_duplicate_accounts_invalid_password_and_unauthenticated_api(client: TestClient) -> None:
    duplicate = client.post(
        "/api/v1/auth/register",
        json={"name": "Duplicate", "email": "test-account@example.com", "password": "password-123"},
    )
    assert duplicate.status_code == 409

    invalid_login = client.post(
        "/api/v1/auth/login",
        json={"email": "test-account@example.com", "password": "wrong-password"},
    )
    assert invalid_login.status_code == 401

    client.headers.pop("Authorization")
    assert client.get("/api/v1/customers").status_code == 401


def test_startup_adds_account_ownership_column_to_existing_database(
    tmp_path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = create_engine(
        f"sqlite:///{(tmp_path / 'legacy.sqlite3').as_posix()}",
        connect_args={"check_same_thread": False},
    )
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE customers (id INTEGER PRIMARY KEY, name VARCHAR(120) NOT NULL, "
            "email VARCHAR(254) NOT NULL UNIQUE, created_at DATETIME NOT NULL, hindsight_bank_id VARCHAR(255))"
        )
        connection.exec_driver_sql(
            "INSERT INTO customers (id, name, email, created_at) "
            "VALUES (1, 'Existing customer', 'existing@example.com', CURRENT_TIMESTAMP)"
        )

    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db() -> Generator[Session, None, None]:
        db = factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    monkeypatch.setattr("app.main.engine", engine)
    try:
        with TestClient(app) as test_client:
            assert test_client.get("/api/v1/health").status_code == 200
            account_response = test_client.post(
                "/api/v1/auth/register",
                json={"name": "First Account", "email": "first-account@example.com", "password": "test-password-123"},
            )
            assert account_response.status_code == 201
            customer_response = test_client.get(
                "/api/v1/customers",
                headers={"Authorization": f"Bearer {account_response.json()['access_token']}"},
            )
            assert customer_response.status_code == 200
            assert [customer["email"] for customer in customer_response.json()] == ["existing@example.com"]
    finally:
        app.dependency_overrides.pop(get_db, None)

    columns = {column["name"] for column in inspect(engine).get_columns("customers")}
    assert "account_id" in columns
    with engine.connect() as connection:
        assert connection.exec_driver_sql(
            "SELECT name, account_id FROM customers WHERE id = 1"
        ).one() == ("Existing customer", 1)
    engine.dispose()
