import asyncio

from cryptography.fernet import Fernet
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.api import routes_settings
from app.auth import get_current_user
from app.config import settings
from app.db.models import Base, GmailAccountModel, UserApiKeyModel, UserModel
from app.db.session import get_db
from app.services.user_settings import (
    UserRuntimeConfig,
    current_runtime_config,
    use_runtime_config,
)


def _client_for_users(tmp_path, monkeypatch):
    async def setup():
        engine = create_async_engine(
            f"sqlite+aiosqlite:///{tmp_path / 'user-settings.sqlite'}",
            poolclass=NullPool,
        )
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        async with factory() as db:
            first = UserModel(name="First", email="first@example.com", password_hash="hash")
            second = UserModel(name="Second", email="second@example.com", password_hash="hash")
            db.add_all([first, second])
            await db.flush()
            await db.commit()
        return engine, factory, first, second

    engine, factory, first, second = asyncio.run(setup())
    active_user = {"user": first}

    async def override_db():
        async with factory() as db:
            yield db
            await db.commit()

    api = FastAPI()
    api.include_router(routes_settings.router)
    api.dependency_overrides[get_db] = override_db
    api.dependency_overrides[get_current_user] = lambda: active_user["user"]
    monkeypatch.setattr(settings, "token_encryption_key", Fernet.generate_key().decode())
    monkeypatch.setattr(settings, "allow_live_send", False)
    return TestClient(api), active_user, first, second, engine, factory


def test_settings_are_isolated_and_saved_api_keys_are_encrypted_and_masked(
    tmp_path, monkeypatch
):
    client, active_user, first, second, engine, factory = _client_for_users(
        tmp_path, monkeypatch
    )
    secret = "sk-user-one-secret-1234"
    try:
        with client:
            initial = client.get("/settings").json()
            assert initial["llm_provider"] == "groq"
            assert initial["dry_run"] is True

            updated = client.put(
                "/settings",
                json={
                    "dry_run": True,
                    "free_llm": True,
                    "rapid_ocr": True,
                    "llm_provider": "openai",
                    "model_name": "gpt-test",
                    "vision_model_name": "gpt-vision-test",
                    "temperature": 0.6,
                },
            )
            assert updated.status_code == 200
            assert client.put("/settings/api-key", json={"api_key": secret}).json() == {
                "provider": "openai",
                "api_key_last4": "1234",
            }

            visible = client.get("/settings").json()
            assert visible["api_key_last4"] == "1234"
            assert visible["saved_api_keys"] == {"openai": "1234"}
            assert secret not in str(visible)

            async def read_saved_key():
                async with factory() as db:
                    saved = await db.scalar(
                        select(UserApiKeyModel).where(
                            UserApiKeyModel.user_id == first.id,
                            UserApiKeyModel.provider == "openai",
                        )
                    )
                    assert saved is not None
                    assert saved.encrypted_key != secret
                    assert secret not in saved.encrypted_key

            asyncio.run(read_saved_key())

            active_user["user"] = second
            second_settings = client.get("/settings").json()
            assert second_settings["llm_provider"] == "groq"
            assert second_settings["free_llm"] is False
            assert second_settings["saved_api_keys"] == {}
            assert secret not in str(second_settings)
    finally:
        asyncio.run(engine.dispose())


def test_unsaved_api_key_is_request_scoped_and_never_persisted(tmp_path, monkeypatch):
    client, active_user, first, _, engine, factory = _client_for_users(
        tmp_path, monkeypatch
    )
    key = "temporary-provider-key"

    class FakeLLM:
        async def ainvoke(self, _prompt):
            assert current_runtime_config().api_key == key
            return "OK"

    monkeypatch.setattr(routes_settings, "get_llm", lambda *args, **kwargs: FakeLLM())
    try:
        with client:
            client.put(
                "/settings",
                json={
                    "llm_provider": "openai",
                    "model_name": "gpt-test",
                    "temperature": 0.5,
                    "dry_run": True,
                    "free_llm": False,
                    "rapid_ocr": False,
                },
            )
            response = client.post(
                "/settings/test-llm",
                headers={"X-LLM-API-Key": key},
            )
            assert response.status_code == 200
            assert key not in response.text

            async def ensure_not_saved():
                async with factory() as db:
                    rows = list((await db.scalars(select(UserApiKeyModel))).all())
                    assert rows == []

            asyncio.run(ensure_not_saved())
    finally:
        asyncio.run(engine.dispose())


def test_disabling_dry_run_requires_gmail_and_server_gate_still_applies(
    tmp_path, monkeypatch
):
    client, _, user, _, engine, factory = _client_for_users(tmp_path, monkeypatch)
    try:
        with client:
            payload = {
                "dry_run": False,
                "free_llm": False,
                "rapid_ocr": False,
                "llm_provider": "groq",
                "model_name": "server-groq-model",
                "temperature": 0.2,
            }
            response = client.put("/settings", json=payload)
            assert response.status_code == 409

            async def add_gmail():
                async with factory() as db:
                    db.add(
                        GmailAccountModel(
                            user_id=user.id,
                            email=user.email,
                            encrypted_refresh_token="encrypted",
                        )
                    )
                    await db.commit()

            asyncio.run(add_gmail())
            response = client.put("/settings", json=payload)
            assert response.status_code == 200
            assert response.json()["dry_run"] is False
            assert response.json()["effective_dry_run"] is True

            monkeypatch.setattr(settings, "allow_live_send", True)
            assert client.get("/settings").json()["effective_dry_run"] is False
    finally:
        asyncio.run(engine.dispose())


def test_runtime_context_isolated_between_concurrent_requests():
    async def run_with(provider, model):
        config = UserRuntimeConfig(
            user_id=1 if provider == "openai" else 2,
            provider=provider,
            api_key=f"{provider}-temporary-key",
            model_name=model,
            vision_model_name=None,
            temperature=0.4,
            free_llm=False,
            rapid_ocr=False,
            dry_run=True,
        )
        with use_runtime_config(config):
            await asyncio.sleep(0)
            active = current_runtime_config()
            return active.user_id, active.provider, active.model_name, active.api_key

    async def run_concurrently():
        return await asyncio.gather(
            run_with("openai", "model-a"),
            run_with("anthropic", "model-b"),
        )
    assert asyncio.run(run_concurrently()) == [
        (1, "openai", "model-a", "openai-temporary-key"),
        (2, "anthropic", "model-b", "anthropic-temporary-key"),
    ]


def test_nvidia_provider_settings_and_llm_factory(tmp_path, monkeypatch):
    from app.utils import llm_factory

    client, _, _, _, engine, _ = _client_for_users(tmp_path, monkeypatch)
    captured = {}

    class FakeChatNVIDIA:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        async def ainvoke(self, _prompt):
            return "OK"

    monkeypatch.setattr(llm_factory, "ChatNVIDIA", FakeChatNVIDIA)
    monkeypatch.setattr(routes_settings, "get_llm", llm_factory.get_llm)
    try:
        with client:
            updated = client.put(
                "/settings",
                json={
                    "dry_run": True,
                    "free_llm": False,
                    "rapid_ocr": False,
                    "llm_provider": "nvidia",
                    "model_name": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
                    "vision_model_name": "nvidia/nemotron-3.5-super-vl-120b-a12b",
                    "temperature": 0.3,
                },
            )
            assert updated.status_code == 200
            assert updated.json()["llm_provider"] == "nvidia"
            assert (
                updated.json()["model_name"]
                == "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"
            )

            test_res = client.post(
                "/settings/test-llm",
                headers={"X-LLM-API-Key": "nvapi-temporary-test-key"},
            )
            assert test_res.status_code == 200
            assert captured["model"] == "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"
            assert captured["api_key"] == "nvapi-temporary-test-key"
            assert captured["temperature"] == 0.3
            assert captured["max_completion_tokens"] == 64
            assert captured["timeout"] >= 180
            assert captured["disable_streaming"] is True

            with use_runtime_config(
                UserRuntimeConfig(
                    user_id=1,
                    provider="nvidia",
                    api_key="nvapi-temporary-test-key",
                    model_name="nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
                    vision_model_name=None,
                    temperature=0.3,
                    free_llm=False,
                    rapid_ocr=False,
                    dry_run=True,
                )
            ):
                llm_factory.get_llm("text", max_tokens=4000)
            assert captured["max_completion_tokens"] == 8192
    finally:
        asyncio.run(engine.dispose())


def test_test_llm_uses_unsaved_provider_override_without_persisting(
    tmp_path, monkeypatch
):
    from app.utils import llm_factory

    client, _, _, _, engine, _ = _client_for_users(tmp_path, monkeypatch)
    captured = {}

    class FakeChatNVIDIA:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        async def ainvoke(self, _prompt):
            return "OK"

    monkeypatch.setattr(llm_factory, "ChatNVIDIA", FakeChatNVIDIA)
    monkeypatch.setattr(routes_settings, "get_llm", llm_factory.get_llm)
    try:
        with client:
            assert client.get("/settings").json()["llm_provider"] == "groq"

            test_res = client.post(
                "/settings/test-llm",
                json={
                    "llm_provider": "nvidia",
                    "model_name": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning",
                    "temperature": 0.3,
                },
                headers={"X-LLM-API-Key": "nvapi-unsaved-key"},
            )
            assert test_res.status_code == 200
            assert captured["model"] == "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"
            assert captured["api_key"] == "nvapi-unsaved-key"
            assert client.get("/settings").json()["llm_provider"] == "groq"
    finally:
        asyncio.run(engine.dispose())
