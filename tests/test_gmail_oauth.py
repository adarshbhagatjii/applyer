import asyncio
import importlib
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.auth import get_current_user
from app.config import settings
from app.db.models import (
    ApplicationModel,
    Base,
    GmailAccountModel,
    OAuthStateModel,
    UserModel,
)
from app.db.session import get_db
from app.main import app
from app.schemas.email import EmailDraft, EmailSendResult
from app.schemas.job_info import JobInfo
from app.schemas.profile import UserProfile
from app.services.gmail_oauth import (
    GMAIL_SEND_SCOPE,
    OAUTH_SCOPES,
    GmailReconnectError,
    encrypt_refresh_token,
)


@pytest.fixture
def gmail_api(tmp_path, monkeypatch):
    database_path = tmp_path / "gmail-tests.sqlite"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{database_path}",
        poolclass=NullPool,
    )
    session_factory = async_sessionmaker(
        engine,
        expire_on_commit=False,
        autoflush=False,
    )

    async def create_database():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with session_factory() as db:
            db.add_all(
                [
                    UserModel(
                        id=1,
                        name="Owner One",
                        email="owner-one@example.com",
                        password_hash="test",
                    ),
                    UserModel(
                        id=2,
                        name="Owner Two",
                        email="owner-two@example.com",
                        password_hash="test",
                    ),
                ]
            )
            await db.commit()

    asyncio.run(create_database())
    users = {
        1: UserModel(id=1, name="Owner One", email="owner-one@example.com", password_hash="test"),
        2: UserModel(id=2, name="Owner Two", email="owner-two@example.com", password_hash="test"),
    }
    active_user = {"id": 1}

    async def override_db():
        async with session_factory() as db:
            try:
                yield db
                await db.commit()
            except Exception:
                await db.rollback()
                raise

    async def override_user():
        return users[active_user["id"]]

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user
    monkeypatch.setattr(settings, "google_client_id", "test-client")
    monkeypatch.setattr(settings, "google_client_secret", "test-secret")
    monkeypatch.setattr(
        settings,
        "google_redirect_uri",
        "http://localhost:3000/oauth/gmail",
    )
    monkeypatch.setattr(
        settings,
        "token_encryption_key",
        "fZ_AtQSw9D7S2dJQ8fR-1Hf3Wf2QeVG0Xn8oOVYlZ5A=",
    )

    try:
        yield TestClient(app), users, active_user, session_factory
    finally:
        app.dependency_overrides.clear()
        asyncio.run(engine.dispose())


def _connect(client: TestClient) -> str:
    response = client.post("/email/connect")
    assert response.status_code == 200
    url = response.json()["authorization_url"]
    query = parse_qs(urlparse(url).query)
    assert set(query["scope"][0].split()) == set(OAUTH_SCOPES)
    assert query["code_challenge_method"] == ["S256"]
    return query["state"][0]


def _mock_google_callback(monkeypatch, state: str, scopes: str | None = None):
    from app.api import routes_email

    async def exchange(code, code_verifier):
        assert code == "authorization-code"
        assert code_verifier
        return {
            "scope": scopes or f"{OAUTH_SCOPES[0]} {OAUTH_SCOPES[1]} {GMAIL_SEND_SCOPE}",
            "id_token": "mock-id-token",
            "refresh_token": "mock-refresh-token",
        }

    async def verify(_token):
        return {
            "email": "sender@gmail.com",
            "email_verified": True,
            "nonce": state,
        }

    monkeypatch.setattr(routes_email, "exchange_authorization_code", exchange)
    monkeypatch.setattr(routes_email, "verify_google_id_token", verify)


def test_gmail_callback_stores_encrypted_token_and_consumes_state(gmail_api, monkeypatch):
    client, _, active_user, session_factory = gmail_api
    state = _connect(client)
    _mock_google_callback(monkeypatch, state)

    response = client.post(
        "/email/callback",
        json={"state": state, "code": "authorization-code"},
    )
    assert response.status_code == 200
    assert response.json() == {"connected": True, "email": "sender@gmail.com"}
    assert client.get("/email/status").json() == {
        "connected": True,
        "email": "sender@gmail.com",
    }
    active_user["id"] = 2
    assert client.get("/email/status").json() == {"connected": False, "email": None}
    active_user["id"] = 1

    async def check_storage():
        async with session_factory() as db:
            account = (await db.execute(select(GmailAccountModel))).scalar_one()
            saved_state = await db.get(OAuthStateModel, state)
            return account.encrypted_refresh_token, saved_state

    encrypted_token, saved_state = asyncio.run(check_storage())
    assert encrypted_token != "mock-refresh-token"
    assert saved_state is None

    replay = client.post(
        "/email/callback",
        json={"state": state, "code": "authorization-code"},
    )
    assert replay.status_code == 400


def test_gmail_callback_rejects_missing_expired_and_other_user_state(gmail_api):
    client, _, active_user, session_factory = gmail_api
    assert client.post("/email/callback", json={"state": "missing", "code": "x"}).status_code == 400
    state = _connect(client)
    active_user["id"] = 2
    assert client.post(
        "/email/callback",
        json={"state": state, "code": "authorization-code"},
    ).status_code == 403
    assert client.get("/email/status").json() == {"connected": False, "email": None}
    active_user["id"] = 1

    async def expire_state():
        async with session_factory() as db:
            row = await db.get(OAuthStateModel, state)
            row.expires_at = datetime.utcnow() - timedelta(seconds=1)
            await db.commit()

    asyncio.run(expire_state())
    expired = client.post(
        "/email/callback",
        json={"state": state, "code": "authorization-code"},
    )
    assert expired.status_code == 400


def test_google_denial_consumes_state(gmail_api):
    client, _, _, _ = gmail_api
    state = _connect(client)
    response = client.post(
        "/email/callback",
        json={"state": state, "error": "access_denied"},
    )
    assert response.status_code == 400
    assert response.json()["detail"] == "Gmail authorization was denied."


def test_gmail_callback_rejects_denied_send_scope(gmail_api, monkeypatch):
    client, _, _, session_factory = gmail_api
    state = _connect(client)
    _mock_google_callback(monkeypatch, state, scopes="openid")
    response = client.post(
        "/email/callback",
        json={"state": state, "code": "authorization-code"},
    )
    assert response.status_code == 400
    assert "permission was not granted" in response.json()["detail"]

    async def has_account():
        async with session_factory() as db:
            return (await db.execute(select(GmailAccountModel))).scalar_one_or_none()

    assert asyncio.run(has_account()) is None


def test_gmail_disconnect_revokes_then_deletes_user_account(gmail_api, monkeypatch):
    client, _, _, session_factory = gmail_api
    token = "stored-refresh-token"

    async def add_account():
        async with session_factory() as db:
            db.add(
                GmailAccountModel(
                    user_id=1,
                    email="sender@gmail.com",
                    encrypted_refresh_token=encrypt_refresh_token(token),
                )
            )
            await db.commit()

    asyncio.run(add_account())
    from app.api import routes_email

    revoked = []

    async def revoke(refresh_token):
        revoked.append(refresh_token)

    monkeypatch.setattr(routes_email, "revoke_google_token", revoke)
    response = client.delete("/email/disconnect")
    assert response.status_code == 200
    assert response.json() == {"connected": False}
    assert revoked == [token]
    assert client.get("/email/status").json() == {"connected": False, "email": None}


def test_invalid_grant_requires_gmail_reconnection(monkeypatch):
    import app.services.gmail_oauth as gmail_oauth
    from app.schemas.email import EmailToSend

    class Response:
        status_code = 400
        is_error = True

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def post(self, url, data=None, **_kwargs):
            assert url == gmail_oauth.GOOGLE_TOKEN_URL
            assert data["grant_type"] == "refresh_token"
            return Response()

    monkeypatch.setattr(
        gmail_oauth.httpx,
        "AsyncClient",
        lambda **_kwargs: FakeClient(),
    )
    monkeypatch.setattr(settings, "google_client_id", "test-client")
    monkeypatch.setattr(settings, "google_client_secret", "test-secret")
    monkeypatch.setattr(
        settings,
        "token_encryption_key",
        "fZ_AtQSw9D7S2dJQ8fR-1Hf3Wf2QeVG0Xn8oOVYlZ5A=",
    )
    email = EmailToSend(
        to_email="hr@example.com",
        subject="Application",
        body="Hello, I am applying.",
    )
    with pytest.raises(GmailReconnectError, match="Reconnect Gmail"):
        asyncio.run(gmail_oauth.send_gmail(email, "revoked-token", "sender@gmail.com"))


def test_dry_run_never_calls_google_and_revoked_token_is_not_sent(gmail_api, monkeypatch):
    _, _, _, session_factory = gmail_api
    sender_module = importlib.import_module("app.graph.nodes.sender_node")
    logger_module = importlib.import_module("app.graph.nodes.logger_node")
    logger_node = logger_module.logger_node

    monkeypatch.setattr(sender_module, "get_session_factory", lambda: session_factory)
    monkeypatch.setattr(logger_module, "get_session_factory", lambda: session_factory)
    calls = {"dry_run": 0, "live": 0}

    async def send_dry_run(_email):
        calls["dry_run"] += 1
        return EmailSendResult(success=True, dry_run=True)

    async def send_revoked(_email, _token, email_address):
        assert email_address == "sender@gmail.com"
        calls["live"] += 1
        raise GmailReconnectError("Reconnect Gmail to send this application.")

    monkeypatch.setattr(sender_module, "send_email_direct", send_dry_run)
    monkeypatch.setattr(sender_module, "send_gmail", send_revoked)

    state = {
        "user_id": 1,
        "thread_id": "retry-thread",
        "user_profile": UserProfile(full_name="Owner", email="resume@example.com"),
        "extracted_job": JobInfo(
            company="Example Co",
            job_title="Engineer",
            hr_emails=["hr@example.com"],
        ),
        "draft_email": EmailDraft(subject="Application", body="Hello, I am applying."),
        "errors": [],
        "warnings": [],
        "should_stop": False,
    }

    monkeypatch.setattr(settings, "dry_run", True)
    monkeypatch.setattr(settings, "allow_live_send", True)
    dry_result = asyncio.run(sender_module.sender_node(dict(state)))
    assert dry_result["send_result"].dry_run is True
    assert calls == {"dry_run": 1, "live": 0}

    async def add_account():
        async with session_factory() as db:
            db.add(
                GmailAccountModel(
                    user_id=1,
                    email="sender@gmail.com",
                    encrypted_refresh_token=encrypt_refresh_token("revoked-token"),
                )
            )
            await db.commit()

    asyncio.run(add_account())
    monkeypatch.setattr(settings, "dry_run", False)
    failed_state = asyncio.run(sender_module.sender_node(dict(state)))
    assert failed_state["send_result"].success is False
    assert failed_state["stop_reason"] == "gmail_reconnect_required"
    assert failed_state["send_result"].error_message == "Reconnect Gmail to send this application."
    assert calls == {"dry_run": 1, "live": 1}

    asyncio.run(logger_node(failed_state))

    async def check_application():
        async with session_factory() as db:
            rows = (await db.execute(select(ApplicationModel))).scalars().all()
            return rows

    applications = asyncio.run(check_application())
    assert len(applications) == 1
    assert applications[0].was_sent is False
    assert applications[0].status == "failed"

    retry_state = dict(failed_state)
    retry_state["errors"] = []
    retry_state["send_result"] = EmailSendResult(
        success=True,
        message_id="sent-after-reconnect",
        dry_run=False,
    )
    asyncio.run(logger_node(retry_state))
    applications = asyncio.run(check_application())
    assert len(applications) == 1
    assert applications[0].was_sent is True
    assert applications[0].status == "sent"
